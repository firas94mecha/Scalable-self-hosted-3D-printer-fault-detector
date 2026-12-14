# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Pure-Python lifecycle tests; do not start ROS, systemd or real printers."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
import threading
from collections import Counter
from config_manager import ConfigManager
from secrets_manager import SecretsManager
from ros_system_manager import ROSSystemManager, expected_nodes, expected_services, UserUnit


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name)
        manager=ConfigManager(str(root/'config.yaml'))
        manager.save({'schema_version':2,'server':{'receiver':{'host':'127.0.0.1','port':8080}},'devices':{},'monitors':{},'printers':{}})
        manager.register_device('cam01'); manager.register_printer('p1',{'backend':'mock'}); manager.associate_printer('monitor01','p1')
        self.ui=SimpleNamespace(config_manager=manager,config_yaml_path=str(root/'config.yaml'),
            secrets_manager=SecretsManager(str(root/'secrets.yaml')),device_credential_manager=SimpleNamespace(path=root/'device_credentials.json'),
            config_lock=threading.Lock(),secrets_lock=threading.Lock(),runtime_config=None,ros_adapter=Mock())
        self.unit=Mock(); self.unit.state.return_value={'ActiveState':'inactive','LoadState':'not-found'}
        self.manager=ROSSystemManager(self.ui,self.unit)
        self.manager._replace_adapter=Mock(); self.manager._close_adapter=Mock()
        self.graph=Counter(); self.manager._graph=lambda:self.graph
        self.manager._http_ready=Mock(return_value=True)
    def activate(self):
        config=self.manager._prepare_snapshot()
        import json
        self.manager.metadata.write_text(json.dumps({'config_file':self.manager.owner,'credentials_file':str(self.manager.credentials),'invocation_id':'gen1'}))
        self.unit.state.return_value={'ActiveState':'active','InvocationID':'gen1'}
        self.graph.update(expected_nodes(config)); self.ui.ros_adapter.get_service_names_and_types.return_value=[(n,[]) for n in expected_services(config)]
        self.ui.ros_adapter.get_monitoring_status.return_value=SimpleNamespace(active=False)
        return config
    def test_expected_topology(self):
        config=self.ui.config_manager.load(); nodes=expected_nodes(config)
        self.assertIn(('printer_controller','/monitor01'),nodes); self.assertIn(('http_receiver','/'),nodes)
        self.ui.config_manager.associate_printer('monitor01',None)
        self.assertNotIn(('printer_controller','/monitor01'),expected_nodes(self.ui.config_manager.load()))
    def test_stopped_and_external(self):
        self.assertTrue(self.manager.safe_stopped()); self.graph[('http_receiver','/')]=1
        self.assertEqual(self.manager.status()['state'],'external'); self.assertFalse(self.manager.safe_stopped())
        with self.assertRaises(RuntimeError): self.manager.request('start')
    def test_applied_config_not_saved_config(self):
        config=self.activate(); self.ui.config_manager.register_device('new')
        status=self.manager.status(sessions=True)
        self.assertTrue(status['ready']); self.assertEqual(status['active_sessions'],[])
        self.assertEqual(self.ui.runtime_config,config); self.assertNotIn('new',self.ui.runtime_config['devices'])
    def test_http_and_duplicate_readiness(self):
        self.activate(); self.manager._http_ready.return_value=False
        self.assertEqual(self.manager.status()['state'],'starting'); self.assertIsNone(self.ui.runtime_config)
        self.manager._http_ready.return_value=True; self.graph[('http_receiver','/')]=2
        self.assertEqual(self.manager.status()['state'],'failed'); self.assertIsNone(self.ui.runtime_config)
    def test_missing_service(self):
        self.activate(); self.ui.ros_adapter.get_service_names_and_types.return_value=[]
        self.assertFalse(self.manager.status()['ready'])
    def test_owner_mismatch(self):
        self.activate(); self.unit.state.return_value={'ActiveState':'active','InvocationID':'different'}
        self.assertEqual(self.manager.status()['state'],'unavailable')
    def test_confirmation_for_active_or_unknown(self):
        self.activate(); self.ui.ros_adapter.get_monitoring_status.return_value=SimpleNamespace(active=True)
        with self.assertRaises(PermissionError): self.manager.request('stop')
        self.ui.ros_adapter.get_monitoring_status.side_effect=TimeoutError
        with self.assertRaises(PermissionError): self.manager.request('restart')
    def test_no_double_launch(self):
        self.activate()
        with self.assertRaises(RuntimeError): self.manager.request('start')
        self.unit.start.assert_not_called()
    def test_private_snapshot(self):
        self.manager._prepare_snapshot(); self.assertEqual(self.manager.root.stat().st_mode & 0o777,0o700)
        self.assertEqual(self.manager.snapshot.stat().st_mode & 0o777,0o600)
        self.assertFalse(self.manager.secret_snapshot.exists())
    def test_worker_start_stop_and_invocation(self):
        def start(*args):
            self.unit.state.return_value={'ActiveState':'active','InvocationID':'worker-gen'}
            config=self.ui.config_manager.load()
            self.graph.update(expected_nodes(config))
            self.ui.ros_adapter.get_service_names_and_types.return_value=[(n,[]) for n in expected_services(config)]
            self.ui.ros_adapter.get_monitoring_status.return_value=SimpleNamespace(active=False)
        def stop():
            self.graph.clear();self.unit.state.return_value={'ActiveState':'inactive'}
        self.unit.start.side_effect=start;self.unit.stop.side_effect=stop
        with patch('ros_system_manager.Path.home',return_value=Path(self.tmp.name)),patch('ros_system_manager.time.sleep'),patch.object(self.manager,'_port_free'):
            self.manager.request('start');self.manager.worker.join(5)
            self.assertFalse(self.manager.worker.is_alive());self.assertEqual(self.manager.status()['state'],'running')
            self.assertEqual(self.manager.status()['generation'],'worker-gen')
            self.manager.request('stop');self.manager.worker.join(5)
            self.assertEqual(self.manager.status()['state'],'stopped');self.unit.stop.assert_called_once()
    def test_late_discovery_after_successful_stop_recovers(self):
        self.activate()
        def stop():
            self.unit.state.return_value={'ActiveState':'inactive'}
            # DDS still reports nodes after systemd has stopped.
        self.unit.stop.side_effect=stop
        self.manager.STOP_DISCOVERY_TIMEOUT=0
        with patch('ros_system_manager.Path.home',return_value=Path(self.tmp.name)):
            self.manager.request('stop'); self.manager.worker.join(5)
        self.assertFalse(self.manager.worker.is_alive())
        self.assertTrue(self.manager._stop_verification_pending)
        self.assertEqual(self.manager.status()['state'],'external')
        self.assertFalse(self.manager.safe_stopped())
        self.graph.clear()
        self.assertEqual(self.manager.status()['state'],'stopped')
        self.assertIsNone(self.manager.error)
        self.assertTrue(self.manager.safe_stopped())

    def test_failed_stop_command_is_not_silently_cleared(self):
        self.activate()
        def stop():
            self.unit.state.return_value={'ActiveState':'inactive'}
            self.graph.clear()
            raise RuntimeError('stop command failed')
        self.unit.stop.side_effect=stop
        with patch('ros_system_manager.Path.home',return_value=Path(self.tmp.name)):
            self.manager.request('stop'); self.manager.worker.join(5)
        self.assertFalse(self.manager._stop_verification_pending)
        self.assertEqual(self.manager.status()['state'],'failed')

    def test_restart_timeout_does_not_recover_as_successful_stop(self):
        self.activate()
        self.unit.stop.side_effect=lambda: setattr(self.unit.state,'return_value',{'ActiveState':'inactive'})
        self.manager.STOP_DISCOVERY_TIMEOUT=0
        with patch('ros_system_manager.Path.home',return_value=Path(self.tmp.name)):
            self.manager.request('restart'); self.manager.worker.join(5)
        self.graph.clear()
        self.assertEqual(self.manager.status()['state'],'failed')
        self.unit.start.assert_not_called()

    def test_occupied_port_prevents_launch(self):
        with patch('ros_system_manager.Path.home',return_value=Path(self.tmp.name)),patch('ros_system_manager.time.sleep'),patch.object(self.manager,'_port_free',side_effect=OSError('occupied')):
            self.manager.request('start');self.manager.worker.join(5)
            self.assertEqual(self.manager.status()['state'],'failed');self.assertIn('bind',self.manager.status()['message']);self.unit.start.assert_not_called()
    def test_unit_fixed_command(self):
        unit=UserUnit(); unit.run=Mock(return_value=SimpleNamespace(returncode=0,stdout=''))
        with patch('ros_system_manager.shutil.which',return_value='/opt/ros/jazzy/bin/ros2'):
            unit.start(Path('/tmp/config.yaml'),Path('/tmp/secrets.yaml'),Path('/tmp/credentials.json'))
        args=unit.run.call_args.args[0]
        self.assertIn('--user',args); self.assertIn('launch.py',args); self.assertIn('config_file:=/tmp/config.yaml',args)
        self.assertNotIn('sudo',args); self.assertNotIn('sh',args)

if __name__=='__main__': unittest.main(verbosity=2)
