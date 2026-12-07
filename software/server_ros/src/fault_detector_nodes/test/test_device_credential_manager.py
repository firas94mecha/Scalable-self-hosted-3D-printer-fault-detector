# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Offline tests; no real hardware, network or credentials required."""

import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest

try:
    # Normal ROS 2 Python package layout.
    from fault_detector_nodes.management.device_credential_manager import DeviceCredentialManager
except ModuleNotFoundError:
    # Also allow running this downloaded test beside the manager file.
    from device_credential_manager import DeviceCredentialManager


class DeviceCredentialManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "device_credentials.json"
        self.store = DeviceCredentialManager(str(self.path))

    def test_generate_verify_persist_without_plaintext(self):
        token = self.store.issue_token("printer-client-01")
        self.assertEqual(len(token), 43)
        self.assertTrue(self.store.authenticate("printer-client-01", token))
        self.assertFalse(self.store.authenticate("printer-client-02", token))
        self.assertNotIn(token, self.path.read_text(encoding="utf-8"))
        parsed = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(len(parsed["devices"]["printer-client-01"]["token_hash"]), 64)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertTrue(DeviceCredentialManager(str(self.path)).authenticate("printer-client-01", token))

    def test_cannot_create_duplicate_credential(self):
        token = self.store.issue_token("printer-client-01")
        with self.assertRaises(ValueError):
            self.store.issue_token("printer-client-01")
        self.assertTrue(self.store.authenticate("printer-client-01", token))

    def test_rotation_invalidates_old_token_immediately(self):
        old_token = self.store.issue_token("printer-client-01")
        new_token = self.store.rotate_token("printer-client-01")
        self.assertNotEqual(old_token, new_token)
        self.assertFalse(self.store.authenticate("printer-client-01", old_token))
        self.assertTrue(self.store.authenticate("printer-client-01", new_token))

    def test_revoke_and_replace(self):
        old_token = self.store.issue_token("printer-client-01")
        self.assertTrue(self.store.revoke_token("printer-client-01"))
        self.assertFalse(self.store.revoke_token("printer-client-01"))
        self.assertFalse(self.store.authenticate("printer-client-01", old_token))
        self.assertEqual(self.store.credential_status("printer-client-01"), {"configured": True, "revoked": True})
        new_token = self.store.rotate_token("printer-client-01")
        self.assertFalse(self.store.authenticate("printer-client-01", old_token))
        self.assertTrue(self.store.authenticate("printer-client-01", new_token))

    def test_clients_isolated(self):
        one = self.store.issue_token("printer-client-01")
        two = self.store.issue_token("printer-client-02")
        self.assertFalse(self.store.authenticate("printer-client-01", two))
        self.assertFalse(self.store.authenticate("printer-client-02", one))
        self.assertTrue(self.store.authenticate("printer-client-01", one))
        self.assertTrue(self.store.authenticate("printer-client-02", two))
        self.store.revoke_token("printer-client-01")
        self.assertTrue(self.store.authenticate("printer-client-02", two))

    def test_invalid_input_and_unknown_device(self):
        with self.assertRaises(ValueError):
            self.store.issue_token("bad/device")
        token = self.store.issue_token("printer-client-01")
        self.assertFalse(self.store.authenticate("bad/device", token))
        self.assertFalse(self.store.authenticate("printer-client-01", "badtoken"))
        self.assertFalse(self.store.authenticate("printer-client-01", None))
        self.assertEqual(self.store.credential_status("printer-client-02"), {"configured": False, "revoked": False})
        with self.assertRaises(KeyError):
            self.store.rotate_token("printer-client-02")

    def test_missing_or_corrupt_store_never_authenticates(self):
        with self.assertRaises(FileNotFoundError):
            self.store.authenticate("printer-client-01", "A" * 43)
        token = self.store.issue_token("printer-client-01")
        self.path.write_text("not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.store.authenticate("printer-client-01", token)
        with self.assertRaises(ValueError):
            self.store.issue_token("printer-client-02")

    @unittest.skipUnless(os.name == "posix", "Unix permission checks")
    def test_reject_world_readable_store(self):
        token = self.store.issue_token("printer-client-01")
        self.path.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.store.authenticate("printer-client-01", token)


if __name__ == "__main__":
    unittest.main()
