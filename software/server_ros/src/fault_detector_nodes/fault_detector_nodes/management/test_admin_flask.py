# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run alongside web_ui_manager.py in the project virtual environment."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from jinja2 import DictLoader
from werkzeug.security import generate_password_hash
from web_ui_manager import UIManager


class AdminFlaskTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        env = patch.dict(os.environ, {
            "FAULT_DETECTOR_ADMIN_FILE": str(self.root / "admin.json"),
            "FAULT_DETECTOR_ADMIN_PASSWORD_HASH": "",
            "FAULT_DETECTOR_WEB_SECRET_KEY": "",
            "FAULT_DETECTOR_CONFIG_FILE": str(self.root / "config.yaml"),
            "FAULT_DETECTOR_SECRETS_FILE": str(self.root / "secrets.yaml"),
            "FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE": str(self.root / "device_credentials.json"),
        })
        env.start()
        self.addCleanup(env.stop)
        self.ui = self.make_ui()
        self.ui.config_manager.save({
            "schema_version": 2,
            "server": {"receiver": {"host": "127.0.0.1", "port": 8080}},
            "devices": {}, "monitors": {}, "printers": {},
        })
        self.client = self.ui.app.test_client()

    @staticmethod
    def make_ui():
        ui = UIManager()
        ui.app.testing = True
        # Backend tests intentionally do not depend on unfinished frontend templates.
        ui.app.jinja_loader = DictLoader({name: name for name in (
            "setup.html", "login.html", "dashboard.html", "configuration.html", "account.html"
        )})
        return ui

    @staticmethod
    def csrf(client):
        response = client.get("/csrf-token")
        assert response.status_code == 200, response.status_code
        return {"X-CSRF-Token": response.json["csrf_token"]}

    def post(self, client, path, data):
        return client.post(path, json=data, headers=self.csrf(client))

    def setup_data(self, password):
        data = {"setup_token": self.ui.admin_security.local_setup_token(),
                "password_enabled": password is not None}
        if password is not None:
            data.update(password=password, confirmation=password)
        return data

    def configure(self, password):
        response = self.post(self.client, "/setup", self.setup_data(password))
        self.assertEqual(response.status_code, 201, response.json)
        return response

    def login(self, client, password):
        return self.post(client, "/login", {"password": password})

    def assert_session(self, client, authenticated, enabled, setup=False):
        self.assertEqual(client.get("/session").json, {
            "authenticated": authenticated, "password_enabled": enabled, "setup_required": setup
        })

    def test_fresh_routes_and_health(self):
        self.assert_session(self.client, False, None, True)
        self.assertEqual(self.client.get("/health").json, {
            "application": "fault-detector", "component": "web-ui", "status": "ok"
        })
        self.assertEqual(self.client.post("/health").status_code, 405)
        for path in ("/dashboard", "/configuration", "/account", "/login"):
            self.assertEqual(self.client.get(path).location, "/setup")
        self.assertEqual(self.client.get("/setup").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/config").status_code, 401)
        self.assertEqual(self.login(self.client, "a").status_code, 409)
        self.assertNotIn("setup_token", self.client.get("/session").json)

    def test_setup_validation_and_single_use(self):
        data = self.setup_data("a")
        self.assertEqual(self.client.post("/setup", json=data).status_code, 403)
        self.assertEqual(self.post(self.client, "/setup", dict(data, setup_token="x" * 43)).status_code, 403)
        self.assertEqual(self.post(self.client, "/setup", dict(data, confirmation="b")).status_code, 400)
        self.assertEqual(self.post(self.client, "/setup", dict(data, password="", confirmation="")).status_code, 400)
        self.assertEqual(self.post(self.client, "/setup", dict(data, password_enabled=1)).status_code, 400)
        self.assertEqual(self.post(self.client, "/setup", dict(data, password_enabled=False)).status_code, 400)
        self.assertEqual(self.post(self.client, "/setup", data).status_code, 201)
        self.assertEqual(self.post(self.client, "/setup", data).status_code, 409)
        self.assert_session(self.client, False, True)
        self.assertEqual(self.client.get("/setup").location, "/login")
        self.assertEqual(self.ui.admin_account_manager.authenticate("a"), 1)

    def test_login_csrf_rotation_logout(self):
        self.configure("a")
        old = self.csrf(self.client)
        self.assertEqual(self.client.post("/login", json={"password": "a"}).status_code, 403)
        self.assertEqual(self.login(self.client, "wrong").status_code, 401)
        self.assertEqual(self.client.post("/login", json={"password": "a"}, headers=old).status_code, 200)
        self.assertNotEqual(old, self.csrf(self.client))
        self.assert_session(self.client, True, True)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)
        self.assertEqual(self.client.get("/configuration").status_code, 200)
        self.assertEqual(self.client.get("/account").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/config").status_code, 200)
        self.assertEqual(self.client.get("/login").location, "/dashboard")
        self.assertEqual(self.client.post("/logout", headers=old).status_code, 403)
        self.assertEqual(self.post(self.client, "/logout", {}).status_code, 200)
        self.assert_session(self.client, False, True)
        self.assertEqual(self.client.get("/api/v1/config").status_code, 401)

    def test_all_management_routes_reject_anonymous(self):
        self.configure("a")

        graphical_endpoints = {
            "/api/v1/admin/setup/graphical",
            "/api/v1/admin/password/reset"
        }

        with patch(
            "admin_graphical_routes.confirm_desktop_request"
        ) as prompt:

            for rule in self.ui.app.url_map.iter_rules():

                if not rule.rule.startswith("/api/v1/"):
                    continue

                path = rule.rule

                for arg in rule.arguments:
                    path = path.replace(f"<{arg}>", "test01")

                for method in rule.methods - {"OPTIONS", "HEAD"}:

                    with self.subTest(path=path, method=method):

                        response = self.client.open(
                            path,
                            method=method,
                            json={}
                        )

                        if path in graphical_endpoints:
                            self.assertEqual(response.status_code, 403)
                        else:
                            self.assertEqual(response.status_code, 401)

            prompt.assert_not_called()

        assert self.ui.admin_account_manager.authenticate("a") == 1

    def test_passwordless_and_enable(self):
        self.assertEqual(self.configure(None).json["redirect"], "/dashboard")
        other = self.ui.app.test_client()
        self.assert_session(other, True, False)
        self.assertEqual(other.get("/login").location, "/dashboard")
        self.assertEqual(other.get("/api/v1/config").status_code, 200)
        self.assertEqual(self.post(other, "/logout", {}).status_code, 409)
        old = self.csrf(other)
        url = "/api/v1/admin/password/enable"
        data = {"new_password": "a", "confirmation": "a"}
        self.assertEqual(self.client.post(url, json=data).status_code, 403)
        self.assertEqual(self.post(self.client, url, data).status_code, 200)
        self.assert_session(other, False, True)
        self.assert_session(self.client, False, True)
        self.assertEqual(other.get("/api/v1/config").status_code, 401)
        self.assertEqual(other.post("/login", json={"password": "a"}, headers=old).status_code, 403)
        self.assertEqual(self.login(other, "a").status_code, 200)

    def test_change_invalidates_all_sessions(self):
        self.configure("a")
        other = self.ui.app.test_client()
        for client in (self.client, other):
            self.assertEqual(self.login(client, "a").status_code, 200)
        url = "/api/v1/admin/password/change"
        data = {"current_password": "a", "new_password": "b", "confirmation": "b"}
        self.assertEqual(self.client.post(url, json=data).status_code, 403)
        self.assertEqual(self.post(self.client, url, dict(data, current_password="wrong")).status_code, 401)
        self.assertEqual(self.post(self.client, url, dict(data, confirmation="c")).status_code, 400)
        self.assert_session(other, True, True)
        self.assertEqual(self.post(self.client, url, data).status_code, 200)
        for client in (self.client, other):
            self.assert_session(client, False, True)
            self.assertEqual(client.get("/api/v1/config").status_code, 401)
            for page in ("/dashboard", "/configuration", "/account"):
                self.assertEqual(client.get(page).location, "/login")
        self.assertEqual(self.login(other, "a").status_code, 401)
        self.assertEqual(self.login(other, "b").status_code, 200)

    def test_disable_requires_current_password(self):
        self.configure("a")
        self.login(self.client, "a")
        url = "/api/v1/admin/password/disable"
        self.assertEqual(self.post(self.client, url, {"current_password": "wrong"}).status_code, 401)
        self.assertEqual(self.post(self.client, url, {"current_password": "a"}).json["redirect"], "/dashboard")
        self.assert_session(self.client, True, False)
        self.assert_session(self.ui.app.test_client(), True, False)
        self.assertEqual(self.ui.admin_account_manager.get_status()["auth_revision"], 2)

    def test_local_reset_invalidates_session(self):
        self.configure("a")
        self.login(self.client, "a")
        # Same manager operation as the CLI; PAM itself was tested separately.
        self.ui.admin_account_manager.reset_password("b")
        self.assertEqual(self.client.get("/api/v1/config").status_code, 401)
        self.assertEqual(self.client.get("/dashboard").location, "/login")
        self.assertEqual(self.login(self.client, "b").status_code, 200)

    def test_missing_and_corrupt_credentials_fail_closed(self):
        self.configure("a")
        self.login(self.client, "a")
        path = self.ui.admin_account_manager.path
        path.write_text("{broken", encoding="utf-8")
        for route in ("/session", "/api/v1/config", "/setup", "/login", "/dashboard"):
            self.assertEqual(self.client.get(route).status_code, 503)
        path.unlink()
        self.assertEqual(self.client.get("/setup").status_code, 503)
        self.assertEqual(self.client.get("/health").status_code, 200)
        with self.assertRaises(RuntimeError):
            self.make_ui()

    def test_migration_and_restart(self):
        # Separate pristine directory so the fresh setup state is not reused.
        migration = self.root / "migration"
        migration.mkdir(mode=0o700)
        with patch.dict(os.environ, {
            "FAULT_DETECTOR_ADMIN_FILE": str(migration / "admin.json"),
            "FAULT_DETECTOR_ADMIN_PASSWORD_HASH": generate_password_hash("legacy", method="scrypt:32768:8:1"),
            "FAULT_DETECTOR_WEB_SECRET_KEY": "old-key",
        }):
            ui = self.make_ui()
            client = ui.app.test_client()
            self.assertNotEqual(ui.app.secret_key, "old-key")
            self.assertEqual(self.login(client, "legacy").status_code, 200)
            ui.admin_account_manager.change_password("legacy", "new")
            restarted = self.make_ui()
            self.assertEqual(restarted.app.secret_key, ui.app.secret_key)
            client = restarted.app.test_client()
            self.assertEqual(self.login(client, "legacy").status_code, 401)
            self.assertEqual(self.login(client, "new").status_code, 200)
        with patch.dict(os.environ, {
            "FAULT_DETECTOR_ADMIN_FILE": str(migration / "admin.json"),
            "FAULT_DETECTOR_ADMIN_PASSWORD_HASH": "", "FAULT_DETECTOR_WEB_SECRET_KEY": ""
        }):
            restarted = self.make_ui()
            self.assertEqual(self.login(restarted.app.test_client(), "new").status_code, 200)

    def test_local_host_and_cache_headers(self):
        self.configure(None)
        self.assertEqual(self.client.get("/api/v1/config", headers={"Host": "evil.example"}).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/config", environ_overrides={"REMOTE_ADDR": "192.0.2.1"}).status_code, 403)
        response = self.client.get("/session", headers={"Host": "127.0.0.1:5000"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")

    def test_login_rate_limit(self):
        self.configure("a")
        for _ in range(5):
            self.assertEqual(self.login(self.client, "wrong").status_code, 401)
        response = self.login(self.client, "a")
        self.assertEqual(response.status_code, 429)
        self.assertIn("Retry-After", response.headers)
        # Simulate elapsed cooldown without sleeping.
        self.ui.login_blocked_until = 0.0
        self.assertEqual(self.login(self.client, "a").status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
