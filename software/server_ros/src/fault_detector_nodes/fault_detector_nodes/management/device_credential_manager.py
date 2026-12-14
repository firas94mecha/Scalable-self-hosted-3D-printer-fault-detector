# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Protected, per-device authentication credentials for the fault detector.

Store only SHA-256 hashes of independently generated, high-entropy tokens.
Designed for one writer (Flask management) and one or more readers
(HTTP receiver). Reads are performed on every verification so token
rotation/revocation takes effect without refreshing a process cache.

This module does not authorize a device ID to be created: management API
must check the ID against the registered devices in ConfigManager first.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import tempfile
import threading


class DeviceCredentialManager:
    SCHEMA_VERSION = 1
    DEVICE_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")
    TOKEN_PATTERN = re.compile(r"[A-Za-z0-9_-]{43}\Z")
    HASH_PATTERN = re.compile(r"[0-9a-f]{64}\Z")

    def __init__(self, credentials_path: str):
        if not credentials_path:
            raise ValueError("Device credentials path is required")
        self.path = Path(credentials_path)
        self._lock = threading.Lock()

    @classmethod
    def _check_device_id(cls, device_id: str) -> None:
        if not isinstance(device_id, str) or not cls.DEVICE_ID_PATTERN.fullmatch(device_id):
            raise ValueError("Invalid device ID")

    @staticmethod
    def _new_store() -> dict:
        return {"schema_version": 1, "devices": {}}

    @classmethod
    def _validate_store(cls, data: object) -> dict:
        if not isinstance(data, dict) or set(data) != {"schema_version", "devices"}:
            raise ValueError("Invalid device credential store")
        if type(data["schema_version"]) is not int or data["schema_version"] != cls.SCHEMA_VERSION:
            raise ValueError("Unsupported device credential schema")
        devices = data["devices"]
        if not isinstance(devices, dict):
            raise ValueError("Invalid device credential store")
        for device_id, record in devices.items():
            cls._check_device_id(device_id)
            if not isinstance(record, dict) or set(record) != {"token_hash", "revoked"}:
                raise ValueError("Invalid device credential record")
            if not isinstance(record["token_hash"], str) or not cls.HASH_PATTERN.fullmatch(record["token_hash"]):
                raise ValueError("Invalid device credential hash")
            if type(record["revoked"]) is not bool:
                raise ValueError("Invalid device credential revocation state")
        return data

    def _load(self, *, allow_missing: bool = False) -> dict:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.path, flags)
        except FileNotFoundError:
            if allow_missing:
                return self._new_store()
            raise

        with os.fdopen(fd, "r", encoding="utf-8") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError("Device credential store must be a regular file")
            if os.name == "posix" and (stat.S_IMODE(metadata.st_mode) & 0o077):
                raise PermissionError("Device credential store must not be accessible by group or others")
            try:
                data = json.load(stream)
            except (json.JSONDecodeError, UnicodeError) as exc:
                raise ValueError("Invalid device credential store") from exc
        return self._validate_store(data)

    def _save(self, data: dict) -> None:
        self._validate_store(data)
        # The administrator creates this directory with restrictive permissions.
        if not self.path.parent.is_dir():
            raise FileNotFoundError("Device credentials directory does not exist")

        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", prefix=".device-credentials-",
                suffix=".tmp", dir=self.path.parent, delete=False,
            ) as stream:
                temporary = Path(stream.name)
                if os.name == "posix":
                    os.fchmod(stream.fileno(), 0o600)
                json.dump(data, stream, separators=(",", ":"), sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temporary, self.path)
            if os.name == "posix":
                directory_fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("ascii")).hexdigest()

    def issue_token(self, device_id: str) -> str:
        """Generate the first token; refuse to silently replace an existing one."""
        self._check_device_id(device_id)
        with self._lock:
            data = self._load(allow_missing=True)
            if device_id in data["devices"]:
                raise ValueError("Device already has a credential; rotate explicitly")
            token = secrets.token_urlsafe(32)
            data["devices"][device_id] = {
                "token_hash": self._hash_token(token), "revoked": False,
            }
            self._save(data)
            return token

    def rotate_token(self, device_id: str) -> str:
        """Replace the current token and re-enable a revoked device."""
        self._check_device_id(device_id)
        with self._lock:
            data = self._load()
            if device_id not in data["devices"]:
                raise KeyError("No credential exists for device")
            token = secrets.token_urlsafe(32)
            data["devices"][device_id] = {
                "token_hash": self._hash_token(token), "revoked": False,
            }
            self._save(data)
            return token

    def revoke_token(self, device_id: str) -> bool:
        """Disable the credential; return whether its state changed."""
        self._check_device_id(device_id)
        with self._lock:
            data = self._load()
            if device_id not in data["devices"]:
                raise KeyError("No credential exists for device")
            if data["devices"][device_id]["revoked"]:
                return False
            data["devices"][device_id]["revoked"] = True
            self._save(data)
            return True

    def credential_status(self, device_id: str) -> dict:
        """Return non-sensitive status, never a token or its hash."""
        self._check_device_id(device_id)
        with self._lock:
            data = self._load(allow_missing=True)
            record = data["devices"].get(device_id)
            return {
                "configured": record is not None,
                "revoked": bool(record["revoked"]) if record else False,
            }

    def provision_token(self, device_id, writer, *, rotate=False):
        """Generate a token, write it to the ESP32, commit its hash after SAVE ACK.

        This uses the existing writer lock and storage schema. Do not expose the
        generated token in HTTP responses. A failure after NVS SAVE but before
        server commit requires explicit retry; no unsafe automatic rollback.
        """
        self._check_device_id(device_id)
        if type(rotate) is not bool:
            raise ValueError("Invalid credential replacement flag")
        with self._lock:
            data = self._load(allow_missing=True)
            if device_id in data["devices"] and not rotate:
                raise ValueError("Explicit credential rotation is required")
            token = secrets.token_urlsafe(32)
            writer(token)
            data["devices"][device_id] = {"token_hash": self._hash_token(token), "revoked": False}
            self._save(data)

    def credential_marker(self, device_id):
        """Internal comparison only; never expose the hash through HTTP."""
        self._check_device_id(device_id)
        with self._lock:
            record = self._load(allow_missing=True)["devices"].get(device_id)
            return record["token_hash"] if record and not record["revoked"] else None

    def authenticate(self, device_id: str, token: str) -> bool:
        """Reject unknown/revoked/incorrect tokens; store errors must fail closed.

        A missing/corrupt/unreadable credential store raises rather than
        silently permitting a request. HTTP integration will map such errors
        to an operational failure response without publishing any data.
        """
        if not isinstance(device_id, str) or not self.DEVICE_ID_PATTERN.fullmatch(device_id):
            return False
        if not isinstance(token, str) or not self.TOKEN_PATTERN.fullmatch(token):
            return False
        with self._lock:
            data = self._load()
            record = data["devices"].get(device_id)
            if record is None or record["revoked"]:
                return False
            return hmac.compare_digest(record["token_hash"], self._hash_token(token))
