# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Unit tests for the registered desktop test handler (no real systemd or ROS)."""
import subprocess
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from desktop_notification_test import register_desktop_notification_test


class FakeApp:
    def post(self, path):
        def register(handler):
            self.path = path
            self.handler = handler
            return handler
        return register


class DesktopTest(unittest.TestCase):
    def setUp(self):
        self.app = FakeApp()
        self.decorators = []
        def decorator(name):
            def apply(handler):
                self.decorators.append(name)
                return handler
            return apply
        register_desktop_notification_test(SimpleNamespace(app=self.app),
                                           decorator("login"), decorator("csrf"))

    def test_registration(self):
        self.assertEqual(self.app.path, "/api/v1/pc/test")
        self.assertEqual(self.decorators, ["csrf", "login"])

    @patch("desktop_notification_test.Path.is_file", return_value=True)
    @patch("desktop_notification_test.subprocess.run")
    def test_success_fixed_command(self, run, exists):
        run.return_value.returncode = 0
        data, status = self.app.handler()
        self.assertEqual((data["status"], status), ("sent", 200))
        args = run.call_args.args[0]
        self.assertEqual(args[0], "/usr/bin/systemd-run")
        self.assertIn("--user", args)
        self.assertIn("--property=RuntimeMaxSec=5s", args)
        self.assertIn("/usr/bin/notify-send", args)
        self.assertIn("--urgency=normal", args)
        self.assertNotIn("fault-detector-monitoring.service", args)
        self.assertEqual(run.call_args.kwargs["timeout"], 10)
        self.assertFalse(run.call_args.kwargs.get("shell", False))

    @patch("desktop_notification_test.Path.is_file", return_value=False)
    @patch("desktop_notification_test.subprocess.run")
    def test_missing_dependency(self, run, exists):
        data, status = self.app.handler()
        self.assertEqual(status, 503)
        self.assertIn("libnotify-bin", data["error"])
        run.assert_not_called()

    @patch("desktop_notification_test.Path.is_file", return_value=True)
    @patch("desktop_notification_test.subprocess.run")
    def test_notification_service_failure(self, run, exists):
        run.return_value.returncode = 1
        self.assertEqual(self.app.handler()[1], 503)

    @patch("desktop_notification_test.Path.is_file", return_value=True)
    @patch("desktop_notification_test.subprocess.run")
    def test_timeout_and_retry(self, run, exists):
        run.side_effect = subprocess.TimeoutExpired("systemd-run", 10)
        self.assertEqual(self.app.handler()[1], 504)
        run.side_effect = None
        run.return_value.returncode = 0
        self.assertEqual(self.app.handler()[1], 200)

    @patch("desktop_notification_test.Path.is_file", return_value=True)
    @patch("desktop_notification_test.subprocess.run", side_effect=FileNotFoundError())
    def test_systemd_unavailable(self, run, exists):
        self.assertEqual(self.app.handler()[1], 503)

    @patch("desktop_notification_test.Path.is_file", return_value=True)
    @patch("desktop_notification_test.subprocess.run")
    def test_concurrent_test_rejected(self, run, exists):
        entered, release = threading.Event(), threading.Event()
        def blocking(*args, **kwargs):
            entered.set()
            release.wait(2)
            return SimpleNamespace(returncode=0)
        run.side_effect = blocking
        thread = threading.Thread(target=self.app.handler)
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            self.assertEqual(self.app.handler()[1], 409)
        finally:
            release.set()
            thread.join(3)
        self.assertFalse(thread.is_alive())


if __name__ == "__main__":
    unittest.main()
