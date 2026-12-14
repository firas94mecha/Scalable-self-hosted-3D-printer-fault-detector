# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Equipment removal regression (historical filename; Ubuntu/Flask).

Replaces the obsolete Windows browser harness. Uses a real authenticated Flask
client and temporary administrator, equipment, secret and credential files.
Never starts ROS or opens a physical serial port. Run via run_m13_regression.sh.
"""
import unittest
from unittest.mock import Mock
from test_admin_flask import AdminFlaskTests


class EquipmentRemovalTests(unittest.TestCase):
    setUp = AdminFlaskTests.setUp
    make_ui = staticmethod(AdminFlaskTests.make_ui)
    csrf = staticmethod(AdminFlaskTests.csrf)
    post = AdminFlaskTests.post
    setup_data = AdminFlaskTests.setup_data
    configure = AdminFlaskTests.configure
    login = AdminFlaskTests.login

    def seed(self):
        self.manager = self.ui.config_manager
        for device in ('camera01', 'camera02'):
            self.manager.register_device(device)
        for printer in ('printer01', 'printer02', 'printer03'):
            self.manager.register_printer(printer, {'backend': 'mock'})
        self.manager.associate_printer('monitor01', 'printer01')
        self.manager.associate_printer('monitor02', 'printer03')
        self.ui.system_manager.safe_stopped = Mock(return_value=True)
        self.ui.system_manager.request = Mock(side_effect=AssertionError('No lifecycle operation allowed'))

    def delete(self, kind, identifier):
        return self.client.delete(f'/api/v1/{kind}/{identifier}', headers=self.csrf(self.client))

    def test_auth_csrf_and_runtime_guard(self):
        self.seed()
        self.configure('removal-test-password')
        path = '/api/v1/devices/camera02'
        self.assertEqual(self.delete('devices', 'camera02').status_code, 401)
        self.login(self.client, 'removal-test-password')
        self.assertEqual(self.client.delete(path).status_code, 403)
        before = self.manager.load()
        self.ui.system_manager.safe_stopped.return_value = False
        self.assertEqual(self.delete('devices', 'camera02').status_code, 409)
        self.ui.system_manager.safe_stopped.side_effect = RuntimeError('unverified')
        self.assertEqual(self.delete('devices', 'camera02').status_code, 503)
        self.assertEqual(self.manager.load(), before)
        self.ui.system_manager.request.assert_not_called()

    def test_associated_printer_requires_detach(self):
        self.seed()
        self.configure(None)
        self.assertEqual(self.delete('printers', 'printer01').status_code, 409)
        response = self.client.patch('/api/v1/monitors/monitor01/printer',
                                     json={'printer_id': None}, headers=self.csrf(self.client))
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(self.delete('printers', 'printer01').status_code, 200)
        self.assertNotIn('printer01', self.manager.load()['printers'])
        self.assertEqual(self.delete('printers', 'missing').status_code, 404)

    def test_device_removal_revokes_only_target_and_keeps_printers(self):
        self.seed()
        self.configure(None)
        credentials = self.ui.device_credential_manager
        token_a = credentials.issue_token('camera01')
        token_b = credentials.issue_token('camera02')
        before = self.manager.load()
        response = self.delete('devices', 'camera02')
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(response.json['printer_preserved'], 'printer03')
        after = self.manager.load()
        self.assertNotIn('camera02', after['devices'])
        self.assertNotIn('monitor02', after['monitors'])
        self.assertEqual(after['printers'], before['printers'])
        self.assertEqual(after['monitors']['monitor01'], before['monitors']['monitor01'])
        self.assertTrue(credentials.credential_status('camera02')['revoked'])
        self.assertFalse(credentials.authenticate('camera02', token_b))
        self.assertTrue(credentials.authenticate('camera01', token_a))
        self.assertEqual(self.delete('devices', 'camera02').status_code, 404)
        self.ui.system_manager.request.assert_not_called()

    def test_revocation_failure_preserves_device(self):
        self.seed()
        self.configure(None)
        credentials = self.ui.device_credential_manager
        credentials.issue_token('camera02')
        before = self.manager.load()
        credentials.revoke_token = Mock(side_effect=OSError('simulated store failure'))
        self.assertEqual(self.delete('devices', 'camera02').status_code, 503)
        self.assertEqual(self.manager.load(), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
