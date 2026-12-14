# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Configuration, status service and session matching without a ROS installation."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import threading
import unittest
from unittest.mock import Mock
from test_pulse_counter_transport import NODES, source_function, RECEIVER
from test_stuck_detection_arming import FilamentDetector


def load_module(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ConfigManager = load_module('config_manager', NODES/'management/config_manager.py').ConfigManager
read_stuck_protection = load_module('stuck_protection_status', NODES/'management/stuck_protection_status.py').read_stuck_protection
get_protection_status = source_function(NODES/'filament_monitor.py', 'get_protection_status', 'FilamentMonitorNode')
get_monitoring_session = source_function(RECEIVER, 'get_monitoring_session', 'HTTPReceiver')
receiver_status = source_function(NODES/'http_receiver.py', 'get_monitoring_status', 'HTTPReceiverNode')


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager = ConfigManager(Path(self.temp.name)/'config.yaml')
        self.manager.save({'schema_version':2, 'server':{'receiver':{'host':'127.0.0.1','port':8080}},
                           'devices':{}, 'monitors':{}, 'printers':{}})
        self.manager.register_device('camera-a')
        self.manager.register_device('camera-b')

    def filament(self, mid='monitor01'):
        return self.manager.load()['monitors'][mid]['detection']['filament']

    def test_default_and_independence(self):
        self.assertEqual(self.filament()['preparation_timeout_ms'],600000)
        self.assertTrue(self.manager.update_monitor_detection('monitor01',{'filament':{'preparation_timeout_ms':1234}}))
        self.assertEqual(self.filament(),{'filament_motion_timeout_ms':15000,'preparation_timeout_ms':1234})
        self.assertEqual(self.filament('monitor02')['preparation_timeout_ms'],600000)
        self.assertFalse(self.manager.update_monitor_detection('monitor01',{'filament':{'preparation_timeout_ms':1234}}))

    def test_legacy_config_remains_valid_and_unmodified(self):
        config=self.manager.load(); del config['monitors']['monitor01']['detection']['filament']['preparation_timeout_ms']
        self.manager.save(config)
        before=self.manager.config_path.read_bytes()
        self.assertEqual(self.manager.load(),config)
        self.assertEqual(self.manager.config_path.read_bytes(),before)
        self.assertNotIn('preparation_timeout_ms',self.filament())

    def test_invalid_values_rejected_without_writing(self):
        before=self.manager.config_path.read_bytes()
        for value in (True,False,0,-1,'600000',1.5,None,86400001):
            with self.subTest(value=value), self.assertRaises((ValueError,TypeError)):
                self.manager.update_monitor_detection('monitor01',{'filament':{'preparation_timeout_ms':value}})
        self.assertEqual(self.manager.config_path.read_bytes(),before)


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.detector=FilamentDetector(preparation_timeout_ms=1000)
        self.arming=self.detector.stuck_arming
        self.arming._clock=lambda:self.now
        self.node=NS(session_id=0,session_active=False,filament_detector=self.detector)
        self.adapter=Mock()
        self.adapter.get_stuck_detection_status.side_effect=lambda _:get_protection_status(self.node,None,NS())

    def start(self,sid=1):
        self.node.session_id=sid; self.node.session_active=True; self.arming.start_session(sid)
        return NS(active=True,session_id=sid)

    def read(self,session): return read_stuck_protection(self.adapter,'monitor01',session)

    def test_inactive_does_not_query_filament(self):
        self.assertEqual(self.read(NS(active=False,session_id=0))['state'],'DISABLED')
        self.adapter.get_stuck_detection_status.assert_not_called()

    def test_warning_without_frames(self):
        session=self.start()
        self.assertFalse(self.read(session)['preparation_timeout_reached'])
        self.now=1.0; status=self.read(session)
        self.assertTrue(status['preparation_timeout_reached'])
        self.assertEqual(status['state'],'WAITING_FOR_EXTRUSION')
        self.assertFalse(status['telemetry_available'])

    def test_armed_then_stale(self):
        session=self.start(); self.arming.observe(1,'boot',1,0,20000); self.arming.observe(1,'boot',2,1,1)
        self.assertEqual(self.read(session)['state'],'ARMED')
        self.assertTrue(self.read(session)['telemetry_available'])
        self.now=16
        self.assertFalse(self.read(session)['telemetry_available'])
        self.assertEqual(self.read(session)['reason'],'stale_telemetry')

    def test_legacy_firmware(self):
        session=self.start(); self.arming.observe(1,'boot',1,None,20000)
        self.assertEqual(self.read(session)['reason'],'pulse_counter_unavailable')
        self.assertFalse(self.read(session)['telemetry_available'])

    def test_mismatched_session_never_reports_armed(self):
        self.start(); self.arming.observe(1,'boot',1,0,0); self.arming.observe(1,'boot',2,1,0)
        self.assertEqual(self.read(NS(active=True,session_id=2))['reason'],'session_mismatch')
        self.assertEqual(self.read(NS(active=True,session_id=2))['state'],'UNKNOWN')

    def test_status_timeout_is_not_session_failure(self):
        self.adapter.get_stuck_detection_status.side_effect=TimeoutError()
        self.assertEqual(self.read(self.start())['reason'],'status_unavailable')
        self.assertEqual(self.read(NS(active=True,session_id=0))['reason'],'session_unverified')

    def test_receiver_snapshot(self):
        receiver=NS(monitoring_lock=threading.Lock(),monitoring_active={'monitor01':True},monitoring_session={'monitor01':7})
        receiver.get_monitoring_session=lambda mid:get_monitoring_session(receiver,mid)
        result=receiver_status(NS(receiver=receiver),None,NS(),'monitor01')
        self.assertEqual((result.active,result.session_id),(True,7))


if __name__=='__main__': unittest.main()
