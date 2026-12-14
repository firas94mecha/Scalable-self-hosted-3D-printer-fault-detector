# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Flask API security and generation checks, with no live ROS or systemd."""
import unittest
from unittest.mock import Mock
from types import SimpleNamespace
import test_admin_flask as baseline

class SystemAPITests(unittest.TestCase):
    setUp=baseline.AdminFlaskTests.setUp
    make_ui=staticmethod(baseline.AdminFlaskTests.make_ui)
    csrf=staticmethod(baseline.AdminFlaskTests.csrf)
    post=baseline.AdminFlaskTests.post
    setup_data=baseline.AdminFlaskTests.setup_data
    configure=baseline.AdminFlaskTests.configure
    login=baseline.AdminFlaskTests.login
    def ready(self):
        self.configure(None)
        self.ui.config_manager.register_device('cam')
        self.ui.runtime_config=self.ui.config_manager.load()
        self.ui.system_manager.status=Mock(return_value={'state':'running','ready':True,'generation':'g1','message':'ready'})
        self.ui.ros_adapter=Mock()
    def test_auth_and_csrf(self):
        self.configure('secret')
        self.assertEqual(self.client.get('/api/v1/system/status').status_code,401)
        self.assertEqual(self.client.post('/api/v1/system/start',json={}).status_code,401)
        self.login(self.client,'secret')
        self.assertEqual(self.client.post('/api/v1/system/start',json={}).status_code,403)
    def test_generation(self):
        self.ready(); self.ui.ros_adapter.reset_faults.return_value=SimpleNamespace(success=True,message='reset')
        url='/api/v1/monitors/monitor01/faults/reset'; headers=self.csrf(self.client)
        self.assertEqual(self.client.post(url,headers=headers).status_code,409)
        self.assertEqual(self.client.post(url,headers=dict(headers,**{'X-ROS-Generation':'old'})).status_code,409)
        self.ui.ros_adapter.reset_faults.assert_not_called()
        self.assertEqual(self.client.post(url,headers=dict(headers,**{'X-ROS-Generation':'g1'})).status_code,200)
    def test_old_generation_cannot_read_new_runtime(self):
        self.ready()
        self.assertEqual(self.client.get('/api/v1/monitors/monitor01/faults',headers={'X-ROS-Generation':'old'}).status_code,409)
        self.ui.ros_adapter.get_active_faults.assert_not_called()
    def test_start_requires_heartbeat_and_saved_match(self):
        self.ready(); self.ui.ros_adapter.get_client_status.return_value=SimpleNamespace(known=True,status='stale')
        url='/api/v1/monitors/monitor01/monitoring/start'; headers=dict(self.csrf(self.client),**{'X-ROS-Generation':'g1'})
        self.assertEqual(self.client.post(url,headers=headers).status_code,409)
        self.ui.ros_adapter.start_monitoring.assert_not_called()
        self.ui.config_manager.update_monitor_alarms('monitor01',{'pc':True})
        self.assertEqual(self.client.post(url,headers=headers).status_code,409)
        self.ui.ros_adapter.start_monitoring.assert_not_called()
    def test_runtime_endpoint_not_saved(self):
        self.ready(); self.ui.config_manager.register_device('pending')
        self.assertNotIn('pending',self.client.get('/api/v1/runtime/config').json['config']['devices'])
    def test_operation_allowlist(self):
        self.configure(None); self.ui.system_manager.request=Mock()
        self.assertEqual(self.post(self.client,'/api/v1/system/other',{}).status_code,404)
        self.assertEqual(self.post(self.client,'/api/v1/system/start',{'command':'x'}).status_code,400)
        self.ui.system_manager.request.assert_not_called()
        self.assertEqual(self.post(self.client,'/api/v1/system/start',{}).status_code,202)
        self.ui.system_manager.request.assert_called_once_with('start',False)

if __name__=='__main__': unittest.main(verbosity=2)
