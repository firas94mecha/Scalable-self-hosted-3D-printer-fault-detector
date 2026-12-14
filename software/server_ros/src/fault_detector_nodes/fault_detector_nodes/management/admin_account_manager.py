# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from pathlib import Path
import os
import json
import stat
import tempfile
import re
import fcntl

from contextlib import contextmanager
from werkzeug.security import generate_password_hash, check_password_hash

class InvalidPasswordError(ValueError):
    """The supplied password does not match the current password."""


class AccountStateError(RuntimeError):
    """The requested operation conflicts with the current account state."""
    

class AdminAccountManager:
    SCHEMA_VERSION = 1
    MIN_PASSWORD_LENGTH = 1
    MAX_PASSWORD_LENGTH = 128
    HASH_METHOD = "scrypt:32768:8:1"
    SALT_LENGTH = 16

    HASH_PATTERN = re.compile(r"scrypt:32768:8:1\$[A-Za-z0-9]{16}\$[0-9a-f]{128}")
    LEGACY_SCRYPT_PATTERN = re.compile(r"scrypt:32768:8:1\$[A-Za-z0-9]{1,64}\$[0-9a-f]{128}")
    LEGACY_PBKDF2_PATTERN = re.compile(r"pbkdf2:sha256:([0-9]{1,7})\$[A-Za-z0-9]{1,64}\$[0-9a-f]{64}")
    
    def __init__(self, credentials_path: str):
        if not isinstance(credentials_path, str):
            raise ValueError("Credentials path must be string type")
        if len(credentials_path.strip()) == 0:
            raise ValueError("Credentials path must non-empty string")
            
        self.path = Path(credentials_path)
        
    @classmethod
    def _validate_store(cls, data: object) -> dict:

        required_fields = {
            "schema_version",
            "password_enabled",
            "password_hash",
            "auth_revision"
        }

        if not isinstance(data, dict) or set(data) != required_fields:
            raise ValueError("Invalid administrator credential store")

        if (
            type(data["schema_version"]) is not int
            or data["schema_version"] != cls.SCHEMA_VERSION
        ):
            raise ValueError("Unsupported administrator credential schema")

        if type(data["password_enabled"]) is not bool:
            raise ValueError("Invalid password_enabled value")

        password_hash = data["password_hash"]

        if data["password_enabled"]:

            if not cls._valid_password_hash(password_hash):
                raise ValueError("Invalid administrator password hash")

        elif password_hash is not None:
            raise ValueError(
                "Password hash must be None when password protection is disabled"
            )

        if (
            type(data["auth_revision"]) is not int
            or data["auth_revision"] <= 0
        ):
            raise ValueError("Invalid authentication revision")

        return data
    
    @classmethod
    def _valid_password_hash(cls, password_hash: str) -> bool:

        if not isinstance(password_hash, str):
            return False

        if cls.LEGACY_SCRYPT_PATTERN.fullmatch(password_hash):
            return True

        match = cls.LEGACY_PBKDF2_PATTERN.fullmatch(password_hash)

        if match is not None:
            iterations = int(match.group(1))

            return 100_000 <= iterations <= 2_000_000

        return False

    @classmethod
    def _validate_password(cls, password: str) -> None:

        if not isinstance(password, str):
            raise ValueError("Password must be a string")

        if len(password) < cls.MIN_PASSWORD_LENGTH:
            raise ValueError("Password is too short")

        if len(password) > cls.MAX_PASSWORD_LENGTH:
            raise ValueError("Password is too long")    
    
        
    def _validate_directory(self) -> None:
        directory = self.path.parent

        metadata = directory.lstat()

        if stat.S_ISLNK(metadata.st_mode):
            raise ValueError(
                "Credential directory must not be a symbolic link"
            )

        if not stat.S_ISDIR(metadata.st_mode):
            raise ValueError(
                "Credential directory must be a directory"
            )

        if metadata.st_uid != os.geteuid():
            raise PermissionError(
                "Credential directory has incorrect ownership"
            )

        if stat.S_IMODE(metadata.st_mode) & 0o077:
            raise PermissionError(
                "Credential directory must not be accessible "
                "by group or others"
            )
            
    def _load(self) -> dict:
        self._validate_directory()

        flags = (
            os.O_RDONLY
            | os.O_NOFOLLOW
            | os.O_NONBLOCK
        )

        fd = os.open(self.path, flags)

        try:
            metadata = os.fstat(fd)

            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError(
                    "Administrator credential store must be a regular file"
                )

            if metadata.st_uid != os.geteuid():
                raise PermissionError(
                    "Administrator credential store has incorrect ownership"
                )

            if stat.S_IMODE(metadata.st_mode) & 0o077:
                raise PermissionError(
                    "Administrator credential store must not be accessible "
                    "by group or others"
                )

            with os.fdopen(
                fd,
                "r",
                encoding="utf-8",
                closefd=False
            ) as stream:

                try:
                    data = json.load(stream)

                except (json.JSONDecodeError, UnicodeError) as exc:
                    raise ValueError(
                        "Invalid administrator credential store"
                    ) from exc

            return self._validate_store(data)

        finally:
            os.close(fd)
            
    def _save(self, data: dict) -> None:
        self._validate_store(data)
        self._validate_directory()

        # Never silently overwrite an invalid credential store.
        try:
            self._load()

        except FileNotFoundError:
            pass

        temporary = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                prefix=".admin-",
                suffix=".tmp",
                dir=self.path.parent,
                delete=False
            ) as stream:

                temporary = Path(stream.name)

                os.fchmod(stream.fileno(), 0o600)

                json.dump(
                    data,
                    stream,
                    indent=4,
                    sort_keys=True
                )

                stream.flush()
                os.fsync(stream.fileno())

            os.replace(temporary, self.path)

            directory_fd = os.open(
                self.path.parent,
                os.O_RDONLY | os.O_DIRECTORY
            )

            try:
                os.fsync(directory_fd)

            finally:
                os.close(directory_fd)

        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
                
    @contextmanager
    def _locked(self):

        self._validate_directory()

        lock_path = self.path.with_name(
            self.path.name + ".lock"
        )

        flags = (
            os.O_RDWR
            | os.O_CREAT
            | os.O_NOFOLLOW
            | os.O_NONBLOCK
            | os.O_CLOEXEC
        )

        fd = os.open(lock_path, flags, 0o600)

        try:
            metadata = os.fstat(fd)

            if not stat.S_ISREG(metadata.st_mode):
                raise ValueError(
                    "Administrator lock must be a regular file"
                )

            if metadata.st_uid != os.geteuid():
                raise PermissionError(
                    "Administrator lock has incorrect ownership"
                )

            if stat.S_IMODE(metadata.st_mode) & 0o077:
                raise PermissionError(
                    "Administrator lock must be private"
                )

            fcntl.flock(fd, fcntl.LOCK_EX)

            try:
                yield

            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)

        finally:
            os.close(fd)
            
    @classmethod
    def _hash_password(cls, password: str) -> str:

        cls._validate_password(password)

        try:
            password.encode("utf-8")

        except UnicodeError as exc:
            raise ValueError("Invalid password encoding") from exc

        return generate_password_hash(
            password,
            method=cls.HASH_METHOD,
            salt_length=cls.SALT_LENGTH
        )


    @classmethod
    def _password_matches(cls, data: dict, password: str) -> bool:

        if not data["password_enabled"]:
            return False

        try:
            cls._validate_password(password)
            password.encode("utf-8")

        except (ValueError, UnicodeError):
            return False

        return check_password_hash(
            data["password_hash"],
            password
        )
        
    def initialize(self, password: str | None) -> None:

        with self._locked():

            try:
                self._load()

            except FileNotFoundError:
                pass

            else:
                raise AccountStateError(
                    "Administrator is already configured"
                )

            password_enabled = password is not None

            password_hash = (
                self._hash_password(password)
                if password_enabled
                else None
            )

            data = {
                "schema_version": self.SCHEMA_VERSION,
                "password_enabled": password_enabled,
                "password_hash": password_hash,
                "auth_revision": 1
            }

            self._save(data)
            
    def get_status(self) -> dict:

        with self._locked():

            data = self._load()

            return {
                "configured": True,
                "password_enabled": data["password_enabled"],
                "auth_revision": data["auth_revision"]
            }
            
    def authenticate(self, password: str) -> int | None:

        with self._locked():

            data = self._load()

            if not self._password_matches(data, password):
                return None

            return data["auth_revision"]
            
    def _replace_password(
        self,
        data: dict,
        new_password: str | None
    ) -> None:

        if new_password is None:

            data["password_enabled"] = False
            data["password_hash"] = None

        else:

            password_hash = self._hash_password(new_password)

            data["password_enabled"] = True
            data["password_hash"] = password_hash

        data["auth_revision"] += 1

        self._save(data)
        
    def enable_password(self, new_password: str) -> None:

        self._validate_password(new_password)

        with self._locked():

            data = self._load()

            if data["password_enabled"]:
                raise AccountStateError(
                    "Password protection is already enabled"
                )

            self._replace_password(data, new_password)   
            
    def disable_password(self, current_password: str) -> None:

        with self._locked():

            data = self._load()

            if not data["password_enabled"]:
                raise AccountStateError(
                    "Password protection is already disabled"
                )

            if not self._password_matches(data, current_password):
                raise InvalidPasswordError(
                    "Incorrect current password"
                )

            self._replace_password(data, None)
            
    def change_password(
        self,
        current_password: str,
        new_password: str
    ) -> None:

        self._validate_password(new_password)

        with self._locked():

            data = self._load()

            if not data["password_enabled"]:
                raise AccountStateError(
                    "Password protection is disabled"
                )

            if not self._password_matches(data, current_password):
                raise InvalidPasswordError(
                    "Incorrect current password"
                )

            self._replace_password(data, new_password)  
            
    def reset_password(self, new_password: str) -> None:
        """
        Reset the administrator password through a trusted
        local recovery operation.

        Must not be exposed through an unauthenticated HTTP endpoint.
        """

        self._validate_password(new_password)

        with self._locked():

            data = self._load()

            if not data["password_enabled"]:
                raise AccountStateError(
                    "Password protection is disabled"
                )

            self._replace_password(data, new_password)
if __name__ == "__main__":

    from tempfile import TemporaryDirectory

    def expect_value_error(function, *args):
        try:
            function(*args)
        except ValueError:
            return

        raise AssertionError("Expected ValueError")

    # =====================================================
    # CONSTRUCTOR TESTS
    # =====================================================

    print("\nTesting constructor...")

    with TemporaryDirectory() as temp_dir:

        path = Path(temp_dir) / "admin.json"

        manager = AdminAccountManager(str(path))

        assert manager.path == path
        assert isinstance(manager.path, Path)
        assert not path.exists()

    for invalid_path in (
        "",
        "   ",
        None,
        123,
        [],
        {},
        Path("admin.json")
    ):
        expect_value_error(
            AdminAccountManager,
            invalid_path
        )

    print("PASS: Constructor validation")

    # =====================================================
    # PASSWORD VALIDATION TESTS
    # =====================================================

    print("\nTesting password validation...")

    valid_passwords = [
        "a",
        "1",
        " ",
        "1234",
        "My password",
        " password ",
        "пароль",
        "كلمة المرور",
        "🔐",
        "a" * 128,
        " " * 128
    ]

    for password in valid_passwords:
        AdminAccountManager._validate_password(password)

    print("PASS: Valid passwords accepted")

    invalid_passwords = [
        "",
        None,
        123,
        True,
        [],
        {},
        b"password",
        "a" * 129,
        " " * 129,
        "a" + " " * 128,
        " " * 128 + "a"
    ]

    for password in invalid_passwords:
        expect_value_error(
            AdminAccountManager._validate_password,
            password
        )

    print("PASS: Invalid passwords rejected")

    # =====================================================
    # VALID CREDENTIAL STORES
    # =====================================================

    print("\nTesting valid credential stores...")

    enabled_store = {
        "schema_version": 1,
        "password_enabled": True,
        "password_hash": generate_password_hash(
            "TestPassword",
            method=AdminAccountManager.HASH_METHOD,
            salt_length=AdminAccountManager.SALT_LENGTH
        ),
        "auth_revision": 1
    }

    disabled_store = {
        "schema_version": 1,
        "password_enabled": False,
        "password_hash": None,
        "auth_revision": 1
    }

    assert (
        AdminAccountManager._validate_store(enabled_store)
        == enabled_store
    )

    assert (
        AdminAccountManager._validate_store(disabled_store)
        == disabled_store
    )

    print("PASS: Password-protected store")
    print("PASS: Passwordless store")

    # =====================================================
    # INVALID STORE STRUCTURES
    # =====================================================

    print("\nTesting invalid store structures...")

    for invalid_store in (
        None,
        [],
        "",
        123,
        {}
    ):
        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    for key in enabled_store:
        invalid_store = enabled_store.copy()
        del invalid_store[key]

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    invalid_store = enabled_store.copy()
    invalid_store["unexpected_field"] = True

    expect_value_error(
        AdminAccountManager._validate_store,
        invalid_store
    )

    print("PASS: Invalid store structures rejected")

    # =====================================================
    # SCHEMA VERSION
    # =====================================================

    for version in (
        0,
        2,
        -1,
        True,
        False,
        "1",
        1.0,
        None
    ):
        invalid_store = enabled_store.copy()
        invalid_store["schema_version"] = version

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    print("PASS: Schema version validation")

    # =====================================================
    # PASSWORD ENABLED FLAG
    # =====================================================

    for value in (
        0,
        1,
        "True",
        "False",
        None,
        []
    ):
        invalid_store = enabled_store.copy()
        invalid_store["password_enabled"] = value

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    print("PASS: Password-enabled flag validation")

    # =====================================================
    # PASSWORD HASH
    # =====================================================

    for password_hash in (
        "",
        None,
        123,
        True,
        [],
        {}
    ):
        invalid_store = enabled_store.copy()
        invalid_store["password_hash"] = password_hash

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    for password_hash in (
        "",
        "example_hash",
        123,
        False,
        []
    ):
        invalid_store = disabled_store.copy()
        invalid_store["password_hash"] = password_hash

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    print("PASS: Password hash validation")

    # =====================================================
    # AUTHENTICATION REVISION
    # =====================================================

    for revision in (
        0,
        -1,
        -100,
        True,
        False,
        "1",
        1.0,
        None
    ):
        invalid_store = enabled_store.copy()
        invalid_store["auth_revision"] = revision

        expect_value_error(
            AdminAccountManager._validate_store,
            invalid_store
        )

    for revision in (1, 2, 100):
        valid_store = enabled_store.copy()
        valid_store["auth_revision"] = revision

        assert (
            AdminAccountManager._validate_store(valid_store)
            == valid_store
        )

    print("PASS: Authentication revision validation")

    print("\nALL ADMIN ACCOUNT VALIDATION TESTS PASSED!")
    
    from unittest.mock import patch

    def expect_exception(exception_type, function, *args):
        try:
            function(*args)

        except exception_type:
            return

        raise AssertionError(
            f"Expected {exception_type.__name__}"
        )

    print("\nTesting secure credential storage...")

    enabled_store = {
        "schema_version": 1,
        "password_enabled": True,
        "password_hash": generate_password_hash(
            "TestPassword",
            method=AdminAccountManager.HASH_METHOD,
            salt_length=AdminAccountManager.SALT_LENGTH
        ),
        "auth_revision": 1
    }

    disabled_store = {
        "schema_version": 1,
        "password_enabled": False,
        "password_hash": None,
        "auth_revision": 2
    }

    with TemporaryDirectory() as temp_dir:

        directory = Path(temp_dir)
        path = directory / "admin.json"

        manager = AdminAccountManager(str(path))

        # TEST 1 — Missing credential file
        expect_exception(
            FileNotFoundError,
            manager._load
        )

        print("PASS 1: Missing credentials rejected")

        # TEST 2 — Save credentials
        manager._save(enabled_store)

        assert path.is_file()

        print("PASS 2: Credential creation")

        # TEST 3 — File permissions
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

        print("PASS 3: Private file permissions")

        # TEST 4 — Load credentials
        assert manager._load() == enabled_store

        print("PASS 4: Credential loading")

        # TEST 5 — Persistence across instances
        another_manager = AdminAccountManager(str(path))

        assert another_manager._load() == enabled_store

        print("PASS 5: Persistent credentials")

        # TEST 6 — Replace credentials
        manager._save(disabled_store)

        assert manager._load() == disabled_store

        print("PASS 6: Credential replacement")

        # TEST 7 — Reject insecure file permissions
        path.chmod(0o644)

        expect_exception(
            PermissionError,
            manager._load
        )

        expect_exception(
            PermissionError,
            manager._save,
            enabled_store
        )

        path.chmod(0o600)

        print("PASS 7: Insecure file permissions rejected")

        # TEST 8 — Reject insecure directory permissions
        directory.chmod(0o755)

        expect_exception(
            PermissionError,
            manager._load
        )

        expect_exception(
            PermissionError,
            manager._save,
            enabled_store
        )

        directory.chmod(0o700)

        print("PASS 8: Insecure directory permissions rejected")

        # TEST 9 — Reject malformed JSON
        path.write_text(
            "{invalid json",
            encoding="utf-8"
        )

        expect_exception(
            ValueError,
            manager._load
        )

        # Corrupted credentials must not be overwritten.
        expect_exception(
            ValueError,
            manager._save,
            enabled_store
        )

        assert path.read_text(
            encoding="utf-8"
        ) == "{invalid json"

        print("PASS 9: Corrupted credentials protected")

        # TEST 10 — Reject invalid schema
        path.write_text(
            json.dumps({"invalid": True}),
            encoding="utf-8"
        )

        expect_exception(
            ValueError,
            manager._load
        )

        print("PASS 10: Invalid schema rejected")

        # TEST 11 — Reject symbolic links
        path.unlink()

        target = directory / "target.json"

        target.write_text(
            json.dumps(enabled_store),
            encoding="utf-8"
        )

        target.chmod(0o600)

        path.symlink_to(target)

        expect_exception(
            OSError,
            manager._load
        )

        expect_exception(
            OSError,
            manager._save,
            disabled_store
        )

        assert json.loads(
            target.read_text(encoding="utf-8")
        ) == enabled_store

        path.unlink()
        target.unlink()

        print("PASS 11: Symbolic links rejected")

        # TEST 12 — Reject directory instead of file
        path.mkdir()

        expect_exception(
            ValueError,
            manager._load
        )

        path.rmdir()

        print("PASS 12: Non-regular files rejected")

        # TEST 13 — Reject named pipes
        os.mkfifo(path, 0o600)

        expect_exception(
            ValueError,
            manager._load
        )

        path.unlink()

        print("PASS 13: Named pipes rejected without blocking")

        # TEST 14 — Failed replacement preserves credentials
        manager._save(enabled_store)

        with patch.object(
            os,
            "replace",
            side_effect=OSError("Simulated replacement failure")
        ):

            expect_exception(
                OSError,
                manager._save,
                disabled_store
            )

        assert manager._load() == enabled_store

        print("PASS 14: Atomic replacement failure handled")

        # TEST 15 — Temporary files cleaned up
        assert not list(directory.glob(".admin-*.tmp"))

        print("PASS 15: Temporary file cleanup")

        # TEST 16 — Missing parent directory
        missing_manager = AdminAccountManager(
            str(directory / "missing" / "admin.json")
        )

        expect_exception(
            FileNotFoundError,
            missing_manager._save,
            enabled_store
        )

        print("PASS 16: Missing parent directory rejected")

        # TEST 17 — Symbolic-link parent directory
        real_directory = directory / "real"

        real_directory.mkdir(mode=0o700)

        linked_directory = directory / "linked"
        linked_directory.symlink_to(real_directory)

        linked_manager = AdminAccountManager(
            str(linked_directory / "admin.json")
        )

        expect_exception(
            ValueError,
            linked_manager._save,
            enabled_store
        )

        print("PASS 17: Symbolic-link directory rejected")

    print("\nALL SECURE CREDENTIAL STORAGE TESTS PASSED!")
    
    print("\nTesting administrator password lifecycle...")

    with TemporaryDirectory() as temp_dir:

        path = Path(temp_dir) / "admin.json"

        manager = AdminAccountManager(str(path))

        # TEST 1 — Reject empty password initialization.
        expect_exception(
            ValueError,
            manager.initialize,
            ""
        )

        assert not path.exists()

        print("PASS 1: Empty password rejected")

        # TEST 2 — Password-protected initialization.
        manager.initialize("a")

        assert manager.get_status() == {
            "configured": True,
            "password_enabled": True,
            "auth_revision": 1
        }

        print("PASS 2: Password-protected initialization")

        # TEST 3 — Password stored securely.
        data = manager._load()

        assert data["password_hash"] != "a"

        assert manager.HASH_PATTERN.fullmatch(
            data["password_hash"]
        )

        print("PASS 3: Secure password hashing")

        # TEST 4 — Correct and incorrect passwords.
        assert manager.authenticate("a") == 1
        assert manager.authenticate("b") is None
        assert manager.authenticate("") is None
        assert manager.authenticate(None) is None
        assert manager.authenticate(123) is None

        print("PASS 4: Password authentication")

        # TEST 5 — Duplicate initialization rejected.
        expect_exception(
            AccountStateError,
            manager.initialize,
            "another-password"
        )

        expect_exception(
            AccountStateError,
            manager.initialize,
            None
        )

        print("PASS 5: Duplicate initialization rejected")

        # TEST 6 — Incorrect current password.
        expect_exception(
            InvalidPasswordError,
            manager.change_password,
            "incorrect",
            "new-password"
        )

        assert manager.authenticate("a") == 1

        print("PASS 6: Incorrect password change rejected")

        # TEST 7 — Valid password change.
        manager.change_password("a", "new-password")

        assert manager.authenticate("a") is None
        assert manager.authenticate("new-password") == 2

        print("PASS 7: Password change")

        # TEST 8 — Invalid new password.
        expect_exception(
            ValueError,
            manager.change_password,
            "new-password",
            ""
        )

        assert manager.authenticate("new-password") == 2

        print("PASS 8: Invalid new password rejected")

        # TEST 9 — Incorrect password when disabling.
        expect_exception(
            InvalidPasswordError,
            manager.disable_password,
            "incorrect"
        )

        assert manager.authenticate("new-password") == 2

        print("PASS 9: Unauthorized disable rejected")

        # TEST 10 — Disable password protection.
        manager.disable_password("new-password")

        assert manager.get_status() == {
            "configured": True,
            "password_enabled": False,
            "auth_revision": 3
        }

        assert manager._load()["password_hash"] is None

        print("PASS 10: Password protection disabled")

        # TEST 11 — Invalid operations in passwordless mode.
        expect_exception(
            AccountStateError,
            manager.disable_password,
            "new-password"
        )

        expect_exception(
            AccountStateError,
            manager.change_password,
            "new-password",
            "another-password"
        )

        expect_exception(
            AccountStateError,
            manager.reset_password,
            "another-password"
        )

        print("PASS 11: Invalid passwordless operations rejected")

        # TEST 12 — Enable password protection.
        manager.enable_password("enabled-password")

        assert manager.authenticate("enabled-password") == 4

        print("PASS 12: Password protection enabled")

        # TEST 13 — Repeated enable rejected.
        expect_exception(
            AccountStateError,
            manager.enable_password,
            "another-password"
        )

        print("PASS 13: Repeated enable rejected")

        # TEST 14 — Password recovery.
        manager.reset_password("recovered-password")

        assert manager.authenticate("enabled-password") is None
        assert manager.authenticate("recovered-password") == 5

        print("PASS 14: Local password recovery")

        # TEST 15 — Persistence across manager instances.
        another_manager = AdminAccountManager(str(path))

        assert another_manager.authenticate(
            "recovered-password"
        ) == 5

        print("PASS 15: Persistent password updates")

        # TEST 16 — Changes immediately visible across instances.
        another_manager.change_password(
            "recovered-password",
            "updated-password"
        )

        assert manager.authenticate(
            "recovered-password"
        ) is None

        assert manager.authenticate(
            "updated-password"
        ) == 6

        print("PASS 16: Cross-instance updates")

        # TEST 17 — Random salt.
        hash1 = manager._hash_password("same-password")
        hash2 = manager._hash_password("same-password")

        assert hash1 != hash2

        assert check_password_hash(hash1, "same-password")
        assert check_password_hash(hash2, "same-password")

        print("PASS 17: Independent random salts")

        # TEST 18 — Preserve password whitespace and Unicode.
        password = " пароль 🔐 "

        manager.change_password(
            "updated-password",
            password
        )

        assert manager.authenticate(password) == 7

        assert manager.authenticate(
            password.strip()
        ) is None

        print("PASS 18: Unicode and whitespace preserved")

        # TEST 19 — Lock permissions.
        lock_path = path.with_name(path.name + ".lock")

        assert lock_path.is_file()

        assert stat.S_IMODE(
            lock_path.stat().st_mode
        ) == 0o600

        print("PASS 19: Private lock permissions")

        # TEST 20 — Reject malformed password hashes.
        data = manager._load()

        data["password_hash"] = "invalid-hash"

        expect_exception(
            ValueError,
            manager._save,
            data
        )

        assert manager.authenticate(password) == 7

        print("PASS 20: Invalid password hash rejected")

    # TEST 21 — First-run passwordless configuration.
    with TemporaryDirectory() as temp_dir:

        path = Path(temp_dir) / "admin.json"

        manager = AdminAccountManager(str(path))

        manager.initialize(None)

        assert manager.get_status() == {
            "configured": True,
            "password_enabled": False,
            "auth_revision": 1
        }

        assert manager._load()["password_hash"] is None

        manager.enable_password("a")

        assert manager.authenticate("a") == 2

        print("PASS 21: Passwordless initialization")

    print("\nALL ADMINISTRATOR PASSWORD LIFECYCLE TESTS PASSED!")
