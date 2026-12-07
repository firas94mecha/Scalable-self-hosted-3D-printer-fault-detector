# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Flask provisioning tests without real serial hardware or ROS."""
import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace
import test_admin_flask as baseline
from serial_provisioner import ProvisioningError
from provisioning_routes import provisioning_lifecycle_lock

class ProvisioningAPITests(unittest.TestCase):
    setUp=baseline.AdminFlaskTests.setUp
    make_ui=staticmethod(baseline.AdminFlaskTests.make_ui)
    csrf=staticmethod(baseline.AdminFlaskTests.csrf)
    post=baseline.AdminFlaskTests.post
    setup_data=baseline.AdminFlaskTests.setup_data
    configure=baseline.AdminFlaskTests.configure
    def ready(self):
        self.configure(None);self.ui.config_manager.register_device('cam01');self.ui.system_manager.status=Mock(return_value={'state':'stopped','ready':False,'active_sessions':[],'unit_active':False})
        self.ui.system_manager.safe_stopped=Mock(return_value=True)
        home=patch('provisioning_routes.Path.home',return_value=self.root)
        home.start();self.addCleanup(home.stop)
    def payload(self):
        return {'port':'/dev/ttyUSB0','confirm_esp32':True,'wifi_ssid':'Test','wifi_password':'example123','open_network':False,'server_host':'10.42.0.1','server_port':18080,'expected_device_id':'','replace_identity':False,'rotate_credential':False}
    def test_csrf_and_active_session_block(self):
        self.ready();url='/api/v1/provisioning/probe';data={'port':'/dev/ttyUSB0','confirm_esp32':True}
        with patch('provisioning_routes.ESP32Provisioner') as serial:
            self.assertEqual(self.client.post(url,json=data).status_code,403)
            self.ui.system_manager.status.return_value={'state':'running','ready':True,'active_sessions':['monitor01']}
            self.assertEqual(self.post(self.client,url,data).status_code,409);serial.assert_not_called()
    def test_invalid_settings_no_serial_open(self):
        self.ready();data=dict(self.payload(),wifi_ssid='bad\nSAVE')
        with patch('provisioning_routes.ESP32Provisioner') as serial:
            self.assertEqual(self.post(self.client,'/api/v1/devices/cam01/provisioning',data).status_code,400);serial.assert_not_called()
    def test_save_and_failure_preserves_token(self):
        self.ready();url='/api/v1/devices/cam01/provisioning';data=self.payload()
        with patch('provisioning_routes.select_port',return_value='/dev/ttyUSB0'),patch('provisioning_routes.ESP32Provisioner') as serial:
            dev=serial.return_value.__enter__.return_value;dev.identify.return_value={'device_id':''};tokens=[]
            dev.save.side_effect=lambda settings,device,token:tokens.append(token)
            response=self.post(self.client,url,data);self.assertEqual(response.status_code,200,response.json);self.assertNotIn(tokens[0],str(response.json));self.assertTrue(self.ui.device_credential_manager.authenticate('cam01',tokens[0]))
            self.assertEqual(self.post(self.client,url,data).status_code,409)
            dev.save.side_effect=ProvisioningError('NVS save failed')
            self.assertEqual(self.post(self.client,url,dict(data,rotate_credential=True)).status_code,409)
            self.assertTrue(self.ui.device_credential_manager.authenticate('cam01',tokens[0]))
    def test_wrong_physical_identity(self):
        self.ready();url='/api/v1/devices/cam01/provisioning'
        with patch('provisioning_routes.select_port',return_value='/dev/ttyUSB0'),patch('provisioning_routes.ESP32Provisioner') as serial:
            dev=serial.return_value.__enter__.return_value;dev.identify.return_value={'device_id':'other'}
            self.assertEqual(self.post(self.client,url,self.payload()).status_code,409);dev.save.assert_not_called()
            self.assertEqual(self.post(self.client,url,dict(self.payload(),expected_device_id='other')).status_code,409);dev.save.assert_not_called()
    def test_verification_uses_fresh_window(self):
        self.ready();self.ui.device_credential_manager.issue_token('cam01');self.ui.runtime_config=self.ui.config_manager.load()
        self.ui.system_manager.status.return_value={'state':'running','ready':True,'generation':'gen'}
        self.ui.ros_adapter=Mock();self.ui.ros_adapter.get_client_status.return_value=SimpleNamespace(known=True,status='polling')
        with patch('provisioning_routes.time.sleep') as sleep:
            response=self.post(self.client,'/api/v1/devices/cam01/provisioning/verify',{});self.assertEqual(response.status_code,200);self.assertTrue(response.json['verified']);sleep.assert_called_once_with(21.0)
            self.ui.ros_adapter.get_client_status.return_value=SimpleNamespace(known=True,status='stale');self.assertFalse(self.post(self.client,'/api/v1/devices/cam01/provisioning/verify',{}).json['verified'])

    def reserve(self, path='/dev/ttyUSB0'):
        self.ui.config_manager.register_printer('printer01',{'backend':'marlin','connection':{'serial_port':str(path),'baud_rate':250000}})

    def test_reserved_adapter_visible_stopped_and_running(self):
        self.ready();self.reserve()
        ports=[{'port':'/dev/ttyUSB0','description':'USB Serial'},{'port':'/dev/ttyUSB1','description':'Other'}]
        with patch('provisioning_routes.discover_ports',return_value=ports):
            result=self.client.get('/api/v1/provisioning/ports')
            self.assertEqual(result.status_code,200,result.json)
            self.assertEqual(result.json['ports'][0]['reserved_by'],['printer01'])
            self.assertTrue(result.json['ports'][0]['selectable'])
            self.ui.system_manager.status.return_value={'state':'running','ready':True,'unit_active':True,'active_sessions':[]}
            rows=self.client.get('/api/v1/provisioning/ports').json['ports']
            self.assertFalse(rows[0]['selectable']);self.assertTrue(rows[1]['selectable'])

    def test_reserved_alias_and_applied_configuration(self):
        self.ready();physical=self.root/'adapter';physical.touch();alias=self.root/'alias';alias.symlink_to(physical)
        self.reserve(alias);self.ui.runtime_config=self.ui.config_manager.load()
        self.ui.config_manager.delete_printer('printer01')
        self.ui.system_manager.status.return_value={'state':'running','ready':True,'unit_active':True,'active_sessions':[]}
        with patch('provisioning_routes.discover_ports',return_value=[{'port':str(physical),'description':'USB Serial'}]):
            row=self.client.get('/api/v1/provisioning/ports').json['ports'][0]
            self.assertEqual(row['reserved_by'],['printer01']);self.assertFalse(row['selectable'])

    def test_reserved_probe_requires_confirmation_and_verified_stop(self):
        self.ready();self.reserve();url='/api/v1/provisioning/probe';data={'port':'/dev/ttyUSB0','confirm_esp32':True}
        with patch('provisioning_routes.select_port',return_value='/dev/ttyUSB0'),patch('provisioning_routes.ESP32Provisioner') as serial:
            self.assertEqual(self.post(self.client,url,data).status_code,409);serial.assert_not_called()
            self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port='true')).status_code,400);serial.assert_not_called()
            self.ui.system_manager.safe_stopped.return_value=False
            self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port=True)).status_code,409);serial.assert_not_called()
            self.ui.system_manager.safe_stopped.return_value=True
            serial.return_value.__enter__.return_value.identify.return_value={'device_id':''}
            self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port=True)).status_code,200)
            serial.assert_called_once_with('/dev/ttyUSB0')

    def test_reserved_save_rechecks_state_and_confirmation(self):
        self.ready();self.reserve();url='/api/v1/devices/cam01/provisioning';data=self.payload()
        with patch('provisioning_routes.select_port',return_value='/dev/ttyUSB0'),patch('provisioning_routes.ESP32Provisioner') as serial:
            self.assertEqual(self.post(self.client,url,data).status_code,409);serial.assert_not_called()
            for state in ('running','starting','stopping','failed','external','unavailable'):
                self.ui.system_manager.status.return_value={'state':state,'ready':False,'unit_active':state!='failed','active_sessions':[]}
                with self.subTest(state=state):
                    self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port=True)).status_code,409);serial.assert_not_called()
            self.ui.system_manager.status.return_value={'state':'stopped','ready':False,'unit_active':False,'active_sessions':[]}
            dev=serial.return_value.__enter__.return_value;dev.identify.side_effect=ProvisioningError('Unsupported firmware')
            self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port=True)).status_code,409);dev.save.assert_not_called()
            dev.identify.side_effect=None;dev.identify.return_value={'device_id':''}
            self.assertEqual(self.post(self.client,url,dict(data,confirm_reserved_port=True)).status_code,200);dev.save.assert_called_once()
            self.assertIn('printer01',self.ui.config_manager.load()['printers'])

    def test_lifecycle_lock_blocks_serial_io(self):
        self.ready();self.reserve();url='/api/v1/provisioning/probe'
        with provisioning_lifecycle_lock(),patch('provisioning_routes.ESP32Provisioner') as serial:
            response=self.post(self.client,url,{'port':'/dev/ttyUSB0','confirm_esp32':True,'confirm_reserved_port':True})
            self.assertEqual(response.status_code,409,response.json);serial.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
