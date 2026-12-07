# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run in the project venv. Uses temporary data and mocked desktop prompts."""
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import test_admin_flask as baseline
from admin_graphical_auth import GraphicalAuthorizationError
from admin_graphical_routes import confirm_desktop_request


class GraphicalRoutesTests(unittest.TestCase):
    # Reuse the tested environment fixture, but not its inherited test methods.
    setUp = baseline.AdminFlaskTests.setUp
    make_ui = staticmethod(baseline.AdminFlaskTests.make_ui)
    csrf = staticmethod(baseline.AdminFlaskTests.csrf)
    post = baseline.AdminFlaskTests.post
    setup_data = baseline.AdminFlaskTests.setup_data
    configure = baseline.AdminFlaskTests.configure
    login = baseline.AdminFlaskTests.login
    assert_session = baseline.AdminFlaskTests.assert_session
    setup_url = "/api/v1/admin/setup/graphical"
    reset_url = "/api/v1/admin/password/reset"

    def setup_payload(self, password="a"):
        return {"confirmation_code": "012345", "password_enabled": True,
                "password": password, "confirmation": password}

    def reset_payload(self):
        return {"confirmation_code": "012345", "new_password": "new", "confirmation": "new"}

    def test_csrf_and_invalid_input_do_not_prompt(self):
        with patch("admin_graphical_routes.confirm_desktop_request") as prompt:
            self.assertEqual(self.client.post(self.setup_url, json=self.setup_payload()).status_code, 403)
            data = self.setup_payload(); data["confirmation"] = "wrong"
            self.assertEqual(self.post(self.client, self.setup_url, data).status_code, 400)
            data = self.setup_payload(); data["confirmation_code"] = "<bad>"
            self.assertEqual(self.post(self.client, self.setup_url, data).status_code, 400)
            self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 409)
            prompt.assert_not_called()

    def test_setup_denied(self):
        token = self.ui.admin_security.local_setup_token()
        with patch("admin_graphical_routes.confirm_desktop_request", side_effect=GraphicalAuthorizationError):
            self.assertEqual(self.post(self.client, self.setup_url, self.setup_payload()).status_code, 403)
        self.assertEqual(self.ui.admin_security.local_setup_token(), token)
        self.assert_session(self.client, False, None, True)

    def test_setup_protected(self):
        with patch("admin_graphical_routes.confirm_desktop_request") as prompt:
            response = self.post(self.client, self.setup_url, self.setup_payload())
            self.assertEqual(response.status_code, 201, response.json)
            self.assertEqual(response.json, {"status": "ok", "redirect": "/login"})
            prompt.assert_called_once_with("setup-protected", "012345")
            self.assertEqual(self.post(self.client, self.setup_url, self.setup_payload()).status_code, 409)
        self.assertEqual(self.ui.admin_account_manager.authenticate("a"), 1)
        self.assert_session(self.client, False, True)

    def test_setup_passwordless(self):
        data = {"confirmation_code": "012345", "password_enabled": False, "accept_passwordless": False}
        with patch("admin_graphical_routes.confirm_desktop_request") as prompt:
            self.assertEqual(self.post(self.client, self.setup_url, data).status_code, 400)
            prompt.assert_not_called()
            data["accept_passwordless"] = True
            response = self.post(self.client, self.setup_url, data)
            self.assertEqual(response.status_code, 201, response.json)
            self.assertEqual(response.json["redirect"], "/dashboard")
            prompt.assert_called_once_with("setup-passwordless", "012345")
        self.assert_session(self.client, True, False)
        self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 409)

    def test_reset_denied(self):
        self.configure("old")
        with patch("admin_graphical_routes.confirm_desktop_request", side_effect=GraphicalAuthorizationError):
            self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 403)
        self.assertEqual(self.ui.admin_account_manager.authenticate("old"), 1)

    def test_reset_and_revoke_sessions(self):
        self.configure("old")
        other = self.ui.app.test_client()
        self.assertEqual(self.login(other, "old").status_code, 200)
        with patch("admin_graphical_routes.confirm_desktop_request") as prompt:
            response = self.post(self.client, self.reset_url, self.reset_payload())
            self.assertEqual(response.status_code, 200, response.json)
            prompt.assert_called_once_with("reset-password", "012345")
        self.assertEqual(self.ui.admin_account_manager.authenticate("new"), 2)
        self.assertIsNone(self.ui.admin_account_manager.authenticate("old"))
        self.assert_session(other, False, True)
        self.assertEqual(other.get("/api/v1/config").status_code, 401)
        self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 429)

    def test_reset_does_not_overwrite_concurrent_change(self):
        self.configure("old")
        def other_change(*args):
            self.ui.admin_account_manager.reset_password("other")
        with patch("admin_graphical_routes.confirm_desktop_request", side_effect=other_change):
            self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 409)
        self.assertEqual(self.ui.admin_account_manager.authenticate("other"), 2)
        self.assertIsNone(self.ui.admin_account_manager.authenticate("new"))

    def test_setup_does_not_overwrite_concurrent_cli_setup(self):
        def other_setup(*args):
            self.ui.admin_security.complete_setup(self.ui.admin_security.local_setup_token(), "other")
        with patch("admin_graphical_routes.confirm_desktop_request", side_effect=other_setup):
            self.assertEqual(self.post(self.client, self.setup_url, self.setup_payload()).status_code, 409)
        self.assertEqual(self.ui.admin_account_manager.authenticate("other"), 1)

    def test_concurrent_prompt_rejected(self):
        self.configure("old")
        entered, release = Event(), Event()
        def wait_prompt(*args):
            entered.set()
            if not release.wait(10):
                raise GraphicalAuthorizationError("test timed out")
        def first():
            with self.ui.app.test_client() as client:
                return self.post(client, self.reset_url, self.reset_payload()).status_code
        with patch("admin_graphical_routes.confirm_desktop_request", side_effect=wait_prompt):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(first)
                try:
                    self.assertTrue(entered.wait(5))
                    self.assertEqual(self.post(self.client, self.reset_url, self.reset_payload()).status_code, 429)
                    self.assertEqual(self.client.get("/health").status_code, 200)
                finally:
                    release.set()
                self.assertEqual(future.result(timeout=10), 200)


class NativeConfirmationTests(unittest.TestCase):
    def test_native_cancel_never_reaches_polkit(self):
        with patch("admin_graphical_routes.subprocess.run") as run, patch("admin_graphical_routes.authorize_graphically") as auth:
            run.return_value.returncode = 1
            with self.assertRaises(GraphicalAuthorizationError):
                confirm_desktop_request("reset-password", "123456")
            auth.assert_not_called()

    def test_native_confirmation_then_polkit(self):
        with patch("admin_graphical_routes.subprocess.run") as run, patch("admin_graphical_routes.authorize_graphically") as auth:
            run.return_value.returncode = 0
            confirm_desktop_request("reset-password", "123456")
            self.assertTrue(any("123456" in arg for arg in run.call_args.args[0]))
            auth.assert_called_once_with("reset-password")


if __name__ == "__main__":
    unittest.main(verbosity=2)
