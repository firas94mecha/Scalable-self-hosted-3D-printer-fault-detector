# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Local bootstrap, Flask signing key and administrator recovery (Ubuntu)."""
import argparse
from getpass import getpass, GetPassWarning
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile
import warnings
import pwd
import subprocess

from admin_account_manager import AdminAccountManager, AccountStateError


class AdminWebSecurity:
    """Keep setup authorization and the session signing key in a private file.

    Every mutation uses the same persistent lock as AdminAccountManager.
    Do not call these methods while already holding that lock.
    """

    def __init__(self, manager: AdminAccountManager):
        self.manager = manager
        self.path = manager.path.with_name("web_security.json")
        if self.path == manager.path:
            raise ValueError("Administrator file must not be named web_security.json")

    @staticmethod
    def _validate_state(data):
        if not isinstance(data, dict) or set(data) != {
            "schema_version", "secret_key", "setup_token"
        }:
            raise ValueError("Invalid web security store")
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise ValueError("Unsupported web security schema")
        key, token = data["secret_key"], data["setup_token"]
        if not isinstance(key, str) or not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("Invalid web signing key")
        if token is not None and (
            not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token)
        ):
            raise ValueError("Invalid setup token")
        return data

    def _load(self):
        self.manager._validate_directory()
        fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            meta = os.fstat(fd)
            if not stat.S_ISREG(meta.st_mode):
                raise ValueError("Web security store must be a regular file")
            if meta.st_uid != os.geteuid() or stat.S_IMODE(meta.st_mode) & 0o077:
                raise PermissionError("Web security store must be private and user-owned")
            with os.fdopen(fd, "r", encoding="utf-8", closefd=False) as stream:
                try:
                    return self._validate_state(json.load(stream))
                except (json.JSONDecodeError, UnicodeError) as exc:
                    raise ValueError("Invalid web security store") from exc
        finally:
            os.close(fd)

    def _save(self, data):
        self._validate_state(data)
        self.manager._validate_directory()
        try:
            self._load()
        except FileNotFoundError:
            pass
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", prefix=".web-security-",
                suffix=".tmp", dir=self.path.parent, delete=False
            ) as stream:
                temporary = Path(stream.name)
                os.fchmod(stream.fileno(), 0o600)
                json.dump(data, stream, indent=4)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def _account_or_none(self):
        try:
            return self.manager._load()
        except FileNotFoundError:
            return None

    def _check_consistency(self, state, account):
        pending = state["setup_token"] is not None
        if pending and account is not None:
            raise AccountStateError("Setup state conflicts with existing administrator")
        if not pending and account is None:
            raise AccountStateError("Administrator credentials missing; refusing to reopen setup")
        return pending

    def prepare(self, legacy_password_hash=None, legacy_secret_key=None):
        """Return a persistent signing key, migrating legacy credentials if needed.

        Call before Flask starts. The private directory must already exist.
        Legacy environment values are ignored after successful migration.
        """
        with self.manager._locked():
            account = self._account_or_none()
            try:
                state = self._load()
            except FileNotFoundError:
                state = None
            if state is not None:
                self._check_consistency(state, account)
                if account is None and (legacy_password_hash or legacy_secret_key):
                    raise AccountStateError("Legacy credentials conflict with pending setup")
                return state["secret_key"]

            # Existing account: replace a missing signing key, not the account.
            if account is not None:
                state = {"schema_version": 1, "secret_key": secrets.token_hex(32),
                         "setup_token": None}
                self._save(state)
                return state["secret_key"]

            # Existing legacy installation: preserve the hash, not old cookies.
            if legacy_password_hash:
                account = {"schema_version": self.manager.SCHEMA_VERSION,
                           "password_enabled": True, "password_hash": legacy_password_hash,
                           "auth_revision": 1}
                self.manager._validate_store(account)
                state = {"schema_version": 1, "secret_key": secrets.token_hex(32),
                         "setup_token": None}
                # Write account first: if key creation fails, a retry can safely
                # create a new key for the already-protected account.
                self.manager._save(account)
                self._save(state)
                return state["secret_key"]
            if legacy_secret_key:
                raise AccountStateError("Legacy signing key exists without administrator password hash")

            state = {"schema_version": 1, "secret_key": secrets.token_hex(32),
                     "setup_token": secrets.token_urlsafe(32)}
            self._save(state)
            return state["secret_key"]

    def setup_required(self):
        """Public status only; never return the setup token or signing key."""
        with self.manager._locked():
            return self._check_consistency(self._load(), self._account_or_none())

    def local_setup_token(self):
        """For the OS-owner CLI only. Never expose this via HTTP."""
        with self.manager._locked():
            state = self._load()
            if not self._check_consistency(state, self._account_or_none()):
                raise AccountStateError("Administrator is already configured")
            return state["setup_token"]

    def complete_setup(self, token, password):
        """Authorize one-time setup; None explicitly selects passwordless mode."""
        with self.manager._locked():
            state = self._load()
            if not self._check_consistency(state, self._account_or_none()):
                raise AccountStateError("Administrator is already configured")
            if (not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", token)
                    or not secrets.compare_digest(state["setup_token"], token)):
                raise PermissionError("Invalid setup token")
            account = {"schema_version": self.manager.SCHEMA_VERSION,
                       "password_enabled": password is not None,
                       "password_hash": self.manager._hash_password(password) if password is not None else None,
                       "auth_revision": 1}
            self.manager._validate_store(account)
            # Consume authorization before writing the account. An interrupted
            # operation must fail closed, not silently authorize another setup.
            state["setup_token"] = None
            self._save(state)
            self.manager._save(account)
            
def verify_linux_password() -> None:
    """Require authentication through the Linux PAM policy."""

    uid = os.getuid()

    if uid == 0 or uid != os.geteuid():
        raise PermissionError(
            "Run recovery as the application owner"
        )

    username = pwd.getpwuid(uid).pw_name

    print(
        f"Verify your Linux account ({username}) to continue.",
        flush=True
    )

    result = subprocess.run(
        [
            "/usr/bin/su",
            "--shell", "/bin/sh",
            "--command", "/usr/bin/true",
            "--", username
        ],
        check=False
    )

    if result.returncode != 0:
        raise PermissionError(
            "Linux authentication failed"
        )


def admin_path():
    """One shared location for Flask and the local CLI."""
    return os.environ.get("FAULT_DETECTOR_ADMIN_FILE") or str(
        Path.home() / ".config" / "fault-detector" / "admin.json"
    )


def main():
    parser = argparse.ArgumentParser(description="Fault Detector local administrator security")
    parser.add_argument("command", choices=("show-setup-token", "reset-password"))
    args = parser.parse_args()
    try:
        if os.geteuid() == 0:
            raise PermissionError("Run this command as the application owner, not root")
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise RuntimeError("An interactive terminal is required")
        manager = AdminAccountManager(admin_path())
        security = AdminWebSecurity(manager)
        if args.command == "show-setup-token":
            # Requires the web backend's prepare() to have completed first.
            print("One-time setup code:", security.local_setup_token())
        else:
            verify_linux_password()

            with warnings.catch_warnings():
                warnings.simplefilter("error", GetPassWarning)
                password = getpass("New administrator password: ")
                confirmation = getpass("Confirm password: ")
            if password != confirmation:
                raise ValueError("Passwords do not match")
            manager.reset_password(password)
            print("Password reset. Previous authenticated sessions are invalidated by revision checks.")
        return 0
    except (OSError, ValueError, RuntimeError, GetPassWarning) as exc:
        # Do not echo JSON contents, tokens, hashes or passwords in error messages.
        print(f"Administrator operation failed ({type(exc).__name__}). Check account state and permissions.", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nOperation cancelled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
