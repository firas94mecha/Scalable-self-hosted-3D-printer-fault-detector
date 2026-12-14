# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import unittest
from unittest.mock import patch
import subprocess
import admin_graphical_auth as auth


class GraphicalAuthTests(unittest.TestCase):
    def setUp(self):
        self.subject = patch.object(auth, "_process_subject", return_value="123,456,1000")
        self.subject.start()
        self.addCleanup(self.subject.stop)

    def test_success_and_fixed_action(self):
        with patch.object(auth, "_check", side_effect=[2, 0, 2]) as check:
            auth.authorize_graphically("reset-password")
        self.assertEqual([c.kwargs["interactive"] for c in check.call_args_list], [False, True, False])
        self.assertEqual(check.call_args_list[0].args[0], ["/usr/bin/pkcheck", "--action-id", auth.ACTIONS["reset-password"], "--process", "123,456,1000"])

    def test_implicit_allow_rejected(self):
        with patch.object(auth, "_check", return_value=0) as check:
            with self.assertRaises(auth.GraphicalAuthorizationError):
                auth.authorize_graphically("reset-password")
            self.assertEqual(check.call_count, 1)

    def test_denials(self):
        for code in (1, 2, 3, 126, 127):
            with self.subTest(code=code), patch.object(auth, "_check", side_effect=[2, code]):
                with self.assertRaises(auth.GraphicalAuthorizationError):
                    auth.authorize_graphically("setup-protected")

    def test_cached_result_rejected(self):
        with patch.object(auth, "_check", side_effect=[2, 0, 0]):
            with self.assertRaises(auth.GraphicalAuthorizationError):
                auth.authorize_graphically("setup-passwordless")

    def test_unknown_operation(self):
        with self.assertRaises(ValueError):
            auth.authorize_graphically("unexpected")

    def test_busy(self):
        with auth._auth_lock:
            with self.assertRaises(auth.GraphicalAuthorizationBusy):
                auth.authorize_graphically("reset-password")

    def test_timeout(self):
        with patch.object(auth.subprocess, "run", side_effect=subprocess.TimeoutExpired("pkcheck", 90)):
            with self.assertRaises(auth.GraphicalAuthorizationError):
                auth._check(["/usr/bin/pkcheck"], interactive=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
