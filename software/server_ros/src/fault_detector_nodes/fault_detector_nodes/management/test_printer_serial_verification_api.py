# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Flask route tests: all serial calls mocked and lifecycle lock isolated."""
import unittest
from unittest.mock import Mock, patch
from test_admin_flask import AdminFlaskTests
from provisioning_routes import provisioning_lifecycle_lock
from serial_provisioner import ProvisioningError


class PrinterSerialVerificationAPI(unittest.TestCase):
    setUp = AdminFlaskTests.setUp
    make_ui = staticmethod(AdminFlaskTests.make_ui)
    csrf = staticmethod(AdminFlaskTests.csrf)
    post = AdminFlaskTests.post
    setup_data = AdminFlaskTests.setup_data
    configure = AdminFlaskTests.configure
    url = '/api/v1/printer-ports/verify'

    def data(self):
        return {'port':'/dev/serial/by-path/test', 'device':'/dev/ttyUSB0', 'printer_id':None, 'baud_rate':250000, 'confirm_idle_printer':True}

    def ready(self):
        self.configure(None)
        self.ui.system_manager.status = Mock(return_value={'state':'stopped','ready':False,'unit_active':False,'active_sessions':[]})
        self.ui.system_manager.safe_stopped = Mock(return_value=True)
        p = patch('provisioning_routes.Path.home', return_value=self.root);p.start();self.addCleanup(p.stop)

    def test_auth_csrf_and_confirmation(self):
        with patch('provisioning_routes.verify_marlin') as verify:
            self.assertEqual(self.client.post(self.url,json=self.data()).status_code,401)
            self.ready()
            self.assertEqual(self.client.post(self.url,json=self.data()).status_code,403)
            for change in ({'confirm_idle_printer':False},{'confirm_idle_printer':'true'},{'baud_rate':True},{'baud_rate':4000001},{'baud_rate':0},{'port':''},{'printer_id':'invalid/path'},{'command':'M25'}):
                self.assertEqual(self.post(self.client,self.url,dict(self.data(),**change)).status_code,400,change)
            verify.assert_not_called()

    def test_shutdown_and_lock_guards(self):
        self.ready()
        with patch('provisioning_routes.verify_marlin') as verify:
            for state in ('running','starting','stopping','failed','external','unavailable'):
                self.ui.system_manager.status.return_value={'state':state,'unit_active':False,'active_sessions':[]}
                self.assertEqual(self.post(self.client,self.url,self.data()).status_code,409,state)
            self.ui.system_manager.status.return_value={'state':'stopped','unit_active':False,'active_sessions':None}
            self.assertEqual(self.post(self.client,self.url,self.data()).status_code,409)
            self.ui.system_manager.status.return_value={'state':'stopped','unit_active':False,'active_sessions':[]}
            self.ui.system_manager.safe_stopped.return_value=False
            self.assertEqual(self.post(self.client,self.url,self.data()).status_code,409)
            self.ui.system_manager.safe_stopped.return_value=True
            with provisioning_lifecycle_lock():
                self.assertEqual(self.post(self.client,self.url,self.data()).status_code,409)
            verify.assert_not_called()

    def test_fresh_inventory_rechecked_and_no_config_changes(self):
        self.ready()
        before=self.ui.config_manager.load()
        with patch('provisioning_routes.list_printer_ports',return_value={'ports':[]}) as inventory, patch('provisioning_routes.resolve_verification_port',return_value='/dev/ttyUSB0') as resolve, patch('provisioning_routes.verify_marlin',return_value={'firmware':'Marlin 2.1','machine_type':'Ender 3'}) as verify:
            response=self.post(self.client,self.url,self.data())
            self.assertEqual(response.status_code,200,response.json)
            self.assertTrue(response.json['verified'])
            self.assertIn('no-store',response.headers['Cache-Control'])
            inventory.assert_called_once_with(before,self.ui.runtime_config)
            resolve.assert_called_once_with({'ports':[]},self.data()['port'],self.data()['device'],None)
            verify.assert_called_once_with(self.data()['port'],self.data()['device'],250000)
            self.assertEqual(before,self.ui.config_manager.load())
            resolve.side_effect=ProvisioningError('Adapter is reserved')
            verify.reset_mock()
            self.assertEqual(self.post(self.client,self.url,self.data()).status_code,409)
            verify.assert_not_called()
            resolve.side_effect=None
            self.assertEqual(self.post(self.client,self.url,dict(self.data(),printer_id='missing')).status_code,409)
            verify.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
