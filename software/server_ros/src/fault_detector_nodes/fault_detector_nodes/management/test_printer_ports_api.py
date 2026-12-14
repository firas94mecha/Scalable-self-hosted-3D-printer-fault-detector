# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Authenticated discovery API; mocks inventory, never opens hardware."""
import unittest
from unittest.mock import patch
from test_admin_flask import AdminFlaskTests

class PrinterPortsAPITests(unittest.TestCase):
    setUp=AdminFlaskTests.setUp
    make_ui=staticmethod(AdminFlaskTests.make_ui)
    csrf=staticmethod(AdminFlaskTests.csrf)
    post=AdminFlaskTests.post
    setup_data=AdminFlaskTests.setup_data
    configure=AdminFlaskTests.configure
    url='/api/v1/printer-ports'

    def test_authentication(self):
        with patch('provisioning_routes.list_printer_ports') as inventory:
            self.assertEqual(self.client.get(self.url).status_code,401)
            inventory.assert_not_called()

    def test_read_only_success_and_failure(self):
        self.configure(None)
        fixture={'ports':[], 'applied_snapshot_available':False}
        with patch('provisioning_routes.list_printer_ports',return_value=fixture) as inventory, patch('provisioning_routes.ESP32Provisioner') as probe:
            before=self.ui.config_manager.load()
            response=self.client.get(self.url)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json,fixture)
            self.assertIn('no-store',response.headers['Cache-Control'])
            inventory.assert_called_once_with(before,self.ui.runtime_config)
            self.assertEqual(before,self.ui.config_manager.load())
            probe.assert_not_called()
            inventory.side_effect=OSError('private diagnostic')
            response=self.client.get(self.url)
            self.assertEqual(response.status_code,503)
            self.assertNotIn('private diagnostic',response.get_data(as_text=True))
            self.assertEqual(self.client.post(self.url,json={}).status_code,405)

if __name__=='__main__': unittest.main(verbosity=2)
