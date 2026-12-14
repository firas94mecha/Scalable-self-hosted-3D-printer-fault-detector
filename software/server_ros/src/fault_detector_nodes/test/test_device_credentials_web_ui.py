# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Web UI credential lifecycle tests. All file writes use temporary directories.

Run via management/run_m13_regression.sh (or add management to PYTHONPATH).

Requires Flask and the existing web_ui_manager/config_manager/secrets_manager modules.
"""

import os
from pathlib import Path
import re
import stat
import tempfile
import unittest
from unittest.mock import patch

from web_ui_manager import UIManager


class TestDeviceCredentialsWebUI(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = Path(self.temp.name)
        self.config_file = home / "config.yaml"
        self.credentials_file = home / "device_credentials.json"
        self.secrets_file = home / "secrets.yaml"
        self.secrets_file.write_text("telegram:\n  bot_token: '123:dummy'\n  chat_id: '123456'\n")
        if os.name == "posix":
            self.secrets_file.chmod(0o600)
        self.environment = patch.dict(os.environ, {
            "FAULT_DETECTOR_CONFIG_FILE": str(self.config_file),
            "FAULT_DETECTOR_SECRETS_FILE": str(self.secrets_file),
            "FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE": str(self.credentials_file),
            "FAULT_DETECTOR_ADMIN_FILE": str(home / "admin.json"),
            "FAULT_DETECTOR_WEB_SECRET_KEY": "",
            "FAULT_DETECTOR_ADMIN_PASSWORD_HASH": "",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.ui = UIManager()
        self.ui.app.config.update(TESTING=True)
        self.ui.config_manager.save({
            "schema_version": 2,
            "server": {"receiver": {"host": "127.0.0.1", "port": 8080}},
            "devices": {}, "monitors": {}, "printers": {},
        })
        self.ui.config_manager.register_device("printer-client-01")
        self.ui.config_manager.register_device("printer-client-02")
        self.client = self.ui.app.test_client()
        setup = self.client.post("/setup", json={
            "setup_token": self.ui.admin_security.local_setup_token(),
            "password_enabled": True, "password": "correct-test-password",
            "confirmation": "correct-test-password",
        }, headers=self.fresh_csrf())
        self.assertEqual(setup.status_code, 201, setup.json)
        self.client = self.ui.app.test_client()
        self.csrf_header = self.fresh_csrf()

    def fresh_csrf(self):
        return {"X-CSRF-Token": self.client.get("/csrf-token").get_json()["csrf_token"]}

    def url(self, device="printer-client-01", op=""):
        return f"/api/v1/devices/{device}/credentials{op}"

    def login(self):
        response = self.client.post("/login", json={"password": "correct-test-password"},
                                    headers=self.csrf_header)
        self.assertEqual(response.status_code, 200)
        old = self.csrf_header
        self.csrf_header = self.fresh_csrf()
        self.assertNotEqual(old, self.csrf_header)

    def post(self, url):
        return self.client.post(url, json={}, headers=self.csrf_header)

    def test_authentication_and_csrf_guard_all_writes(self):
        paths = (self.url(), self.url(op="/rotate"), self.url(op="/revoke"))
        self.assertEqual(self.client.get(self.url()).status_code, 401)
        for path in paths:
            self.assertEqual(self.post(path).status_code, 401)
        self.login()
        for path in paths:
            self.assertEqual(self.client.post(path, json={}).status_code, 403)
            self.assertEqual(self.client.post(path, json={}, headers={"X-CSRF-Token": "wrong"}).status_code, 403)
        self.assertFalse(self.credentials_file.exists(), "Unauthorized requests must not write credentials")

    def test_credential_lifecycle_and_no_secret_in_status(self):
        self.login()
        response = self.client.get(self.url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["configured"], False)
        self.assertNotIn("token", response.get_data(as_text=True))

        response = self.post(self.url())
        self.assertEqual(response.status_code, 201)
        issued_token = response.get_json()["token"]
        self.assertRegex(issued_token, r"^[A-Za-z0-9_-]{43}$")
        self.assertEqual(response.headers["Cache-Control"], "no-store, private")
        self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
        self.assertTrue(self.ui.device_credential_manager.authenticate("printer-client-01", issued_token))
        self.assertNotIn(issued_token, self.credentials_file.read_text())
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.credentials_file.stat().st_mode), 0o600)

        self.assertEqual(self.post(self.url()).status_code, 409)
        status_response = self.client.get(self.url())
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.get_json()["configured"], True)
        self.assertNotIn(issued_token, status_response.get_data(as_text=True))
        self.assertNotIn("token_hash", status_response.get_data(as_text=True))

        rotated = self.post(self.url(op="/rotate"))
        self.assertEqual(rotated.status_code, 200)
        new_token = rotated.get_json()["token"]
        self.assertNotEqual(issued_token, new_token)
        self.assertFalse(self.ui.device_credential_manager.authenticate("printer-client-01", issued_token))
        self.assertTrue(self.ui.device_credential_manager.authenticate("printer-client-01", new_token))

        revoked = self.post(self.url(op="/revoke"))
        self.assertEqual(revoked.status_code, 200)
        self.assertEqual(revoked.get_json()["status"], "revoked")
        self.assertFalse(self.ui.device_credential_manager.authenticate("printer-client-01", new_token))
        second_revoke = self.post(self.url(op="/revoke"))
        self.assertEqual(second_revoke.status_code, 200)
        self.assertEqual(second_revoke.get_json()["status"], "unchanged")
        self.assertEqual(self.client.get(self.url()).get_json()["revoked"], True)

        recovered = self.post(self.url(op="/rotate"))
        self.assertEqual(recovered.status_code, 200)
        recovery_token = recovered.get_json()["token"]
        self.assertTrue(self.ui.device_credential_manager.authenticate("printer-client-01", recovery_token))
        self.assertEqual(self.client.get(self.url()).get_json()["revoked"], False)

    def test_registry_guard_and_device_isolation(self):
        self.login()
        for method in ("GET", "POST"):
            for suffix in ("", "/rotate", "/revoke"):
                if method == "GET" and suffix:
                    continue
                url = self.url(device="not_registered", op=suffix)
                response = self.client.get(url) if method == "GET" else self.post(url)
                self.assertEqual(response.status_code, 404)
        self.assertFalse(self.credentials_file.exists())

        token1 = self.post(self.url()).get_json()["token"]
        token2 = self.post(self.url(device="printer-client-02")).get_json()["token"]
        self.assertNotEqual(token1, token2)
        self.assertEqual(self.post(self.url(device="printer-client-02", op="/revoke")).status_code, 200)
        manager = self.ui.device_credential_manager
        self.assertTrue(manager.authenticate("printer-client-01", token1))
        self.assertFalse(manager.authenticate("printer-client-02", token2))
        self.assertFalse(manager.authenticate("printer-client-01", token2))

    def test_missing_credential_is_not_rotatable_or_revocable(self):
        self.login()
        self.assertEqual(self.post(self.url(op="/rotate")).status_code, 503)  # missing store
        self.assertEqual(self.post(self.url(op="/revoke")).status_code, 503)
        self.assertFalse(self.credentials_file.exists())
        self.post(self.url(device="printer-client-02"))
        self.assertEqual(self.post(self.url(op="/rotate")).status_code, 404)
        self.assertEqual(self.post(self.url(op="/revoke")).status_code, 404)

    def test_invalid_store_fails_closed(self):
        self.login()
        self.credentials_file.write_text("{invalid json")
        if os.name == "posix":
            self.credentials_file.chmod(0o600)
        for response in (
            self.client.get(self.url()),
            self.post(self.url()),
            self.post(self.url(op="/rotate")),
            self.post(self.url(op="/revoke")),
        ):
            self.assertEqual(response.status_code, 503)
            self.assertNotIn("Traceback", response.get_data(as_text=True))
            self.assertNotIn("token_hash", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
