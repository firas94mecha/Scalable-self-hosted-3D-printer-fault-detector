"""Flask provisioning tests without real serial hardware or ROS."""
import unittest
from unittest.mock import Mock,patch
from types import SimpleNamespace
import test_admin_flask as baseline
from serial_provisioner import ProvisioningError

class ProvisioningAPITests(unittest.TestCase):
    setUp=baseline.AdminFlaskTests.setUp
    make_ui=staticmethod(baseline.AdminFlaskTests.make_ui)
    csrf=staticmethod(baseline.AdminFlaskTests.csrf)
    post=baseline.AdminFlaskTests.post
    setup_data=baseline.AdminFlaskTests.setup_data
    configure=baseline.AdminFlaskTests.configure
    def ready(self):
        self.configure(None);self.ui.config_manager.register_device('cam01');self.ui.system_manager.status=Mock(return_value={'state':'stopped','ready':False,'active_sessions':[],'unit_active':False})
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

if __name__=='__main__':unittest.main(verbosity=2)
