# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fault_detector_nodes.receiver import HTTPReceiver
from fault_detector_nodes.management.device_credential_manager import DeviceCredentialManager


class TestReceiverAuthentication(unittest.TestCase):

    def setUp(self):
        # Create temporary credential storage.
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        credentials_path = Path(self.temp_dir.name) / "device_credentials.json"

        self.manager = DeviceCredentialManager(str(credentials_path))

        # Generate separate credentials for two devices.
        self.token1 = self.manager.issue_token("printer-client-01")
        self.token2 = self.manager.issue_token("printer-client-02")

        # Track frames delivered to the ROS callback.
        self.received_frames = []

        self.receiver = HTTPReceiver(
            {
                "printer-client-01": "monitor01",
                "printer-client-02": "monitor02"
            },
            self.received_frames.append,
            credential_manager=self.manager
        )

        # Frame authentication tests need active sessions under the current
        # receiver contract; valid credentials alone do not start monitoring.
        self.receiver.set_monitoring_state("monitor01", True)
        self.receiver.set_monitoring_state("monitor02", True)
        self.client = self.receiver.app.test_client()

    def make_headers(self, device_id="printer-client-01", token=None):
        if token is None:
            token = self.token1

        return {
            "X-Device-ID": device_id,
            "X-Authorization": f"Bearer {token}",
            "X-Boot-ID": "testboot",
            "X-Frame-ID": "1",
            "X-Capture-Uptime-Ms": "1000",
            "X-Runout-State": "present",
            "X-Filament-Pulse-Age-Ms": "100",
            "X-Tangle-State": "normal",
            "X-alarm-acknowledged": "false"
        }

    def send_frame(self, headers):
        jpeg = b"\xff\xd8" + b"test image" + b"\xff\xd9"

        return self.client.post(
            "/api/v1/frames",
            headers=headers,
            data=jpeg,
            content_type="image/jpeg"
        )

    def assert_rejected(self, response, expected_status):
        self.assertEqual(
            response.status_code,
            expected_status,
            response.get_json()
        )

        # Rejected frames must never reach the ROS callback.
        self.assertEqual(len(self.received_frames), 0)

        # Rejected frames must not update device activity.
        self.assertIsNone(
            self.receiver.last_received_at["printer-client-01"]
        )
        self.assertIsNone(
            self.receiver.last_received_at["printer-client-02"]
        )

    # --------------------------------------------------
    # TEST 1 — Valid authentication
    # --------------------------------------------------

    def test_valid_token(self):
        response = self.send_frame(self.make_headers())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.received_frames), 1)

        self.assertEqual(
            self.received_frames[0].device_id,
            "printer-client-01"
        )

    # --------------------------------------------------
    # TEST 2 — Missing authorization
    # --------------------------------------------------

    def test_missing_authorization(self):
        headers = self.make_headers()
        del headers["X-Authorization"]

        response = self.send_frame(headers)

        self.assert_rejected(response, 401)

    def test_legacy_authorization_header_is_rejected(self):
        headers = self.make_headers()
        headers["Authorization"] = headers.pop("X-Authorization")
        self.assert_rejected(self.send_frame(headers), 401)

    def test_valid_token_cannot_start_monitoring(self):
        self.receiver.set_monitoring_state("monitor01", False)
        self.assert_rejected(self.send_frame(self.make_headers()), 409)

    # --------------------------------------------------
    # TEST 3 — Incorrect token
    # --------------------------------------------------

    def test_invalid_token(self):
        headers = self.make_headers(token="invalid_token")

        response = self.send_frame(headers)

        self.assert_rejected(response, 401)

    # --------------------------------------------------
    # TEST 4 — Wrong authentication scheme
    # --------------------------------------------------

    def test_wrong_scheme(self):
        headers = self.make_headers()
        headers["X-Authorization"] = f"Basic {self.token1}"

        response = self.send_frame(headers)

        self.assert_rejected(response, 401)

    # --------------------------------------------------
    # TEST 5 — Token belongs to another device
    # --------------------------------------------------

    def test_wrong_device_token(self):
        headers = self.make_headers(
            device_id="printer-client-01",
            token=self.token2
        )

        response = self.send_frame(headers)

        self.assert_rejected(response, 401)

    # --------------------------------------------------
    # TEST 6 — Unknown device
    # --------------------------------------------------

    def test_unknown_device(self):
        headers = self.make_headers(
            device_id="printer-client-99"
        )

        response = self.send_frame(headers)

        self.assert_rejected(response, 401)

    # --------------------------------------------------
    # TEST 7 — Revoked token
    # --------------------------------------------------

    def test_revoked_token(self):
        self.manager.revoke_token("printer-client-01")

        response = self.send_frame(self.make_headers())

        self.assert_rejected(response, 401)

    # --------------------------------------------------
    # TEST 8 — Token rotation
    # --------------------------------------------------

    def test_token_rotation(self):
        old_token = self.token1

        new_token = self.manager.rotate_token("printer-client-01")

        # Old token must fail.
        response = self.send_frame(
            self.make_headers(token=old_token)
        )

        self.assert_rejected(response, 401)

        # New token must succeed.
        response = self.send_frame(
            self.make_headers(token=new_token)
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.received_frames), 1)

    # --------------------------------------------------
    # TEST 9 — Missing credential file
    # --------------------------------------------------

    def test_missing_credential_file(self):
        self.manager.path.unlink()

        response = self.send_frame(self.make_headers())

        self.assert_rejected(response, 503)

    # --------------------------------------------------
    # TEST 10 — Corrupted credential file
    # --------------------------------------------------

    def test_corrupted_credential_file(self):
        self.manager.path.write_text(
            "invalid JSON",
            encoding="utf-8"
        )

        response = self.send_frame(self.make_headers())

        self.assert_rejected(response, 503)

    # --------------------------------------------------
    # TEST 11 — Two devices authenticate independently
    # --------------------------------------------------

    def test_two_devices(self):
        response1 = self.send_frame(
            self.make_headers(
                device_id="printer-client-01",
                token=self.token1
            )
        )

        response2 = self.send_frame(
            self.make_headers(
                device_id="printer-client-02",
                token=self.token2
            )
        )

        self.assertEqual(response1.status_code, 200)
        self.assertEqual(response2.status_code, 200)

        self.assertEqual(len(self.received_frames), 2)

        self.assertEqual(
            self.received_frames[0].device_id,
            "printer-client-01"
        )

        self.assertEqual(
            self.received_frames[1].device_id,
            "printer-client-02"
        )


if __name__ == "__main__":
    unittest.main()
