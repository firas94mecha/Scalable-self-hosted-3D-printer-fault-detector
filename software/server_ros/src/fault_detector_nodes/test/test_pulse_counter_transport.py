# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run with the project's Python environment: python3 test_pulse_counter_transport.py.

Pure tests need no ROS or Flask; HTTP tests require Flask. ROS callback tests use
minimal message/publisher doubles and compile the actual callback bodies.
"""
import ast
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

NODES = Path(__file__).resolve().parents[1] / 'fault_detector_nodes'
RECEIVER = NODES / 'receiver' / 'receiver.py'

def source_function(path, name, class_name=None, **namespace):
    tree = ast.parse(path.read_text())
    body = tree.body
    if class_name:
        body = next(n.body for n in body if isinstance(n, ast.ClassDef) and n.name == class_name)
    fn = next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), str(path), 'exec'), namespace)
    return namespace[name]

import re
parse_count = source_function(RECEIVER, 'parse_filament_pulse_count', re=re)

class CounterTests(unittest.TestCase):
    def test_absent(self):
        self.assertIsNone(parse_count(None))
    def test_zero(self):
        self.assertEqual(parse_count('0'), 0)
    def test_uint64_max(self):
        self.assertEqual(parse_count('18446744073709551615'), 2**64-1)
    def test_invalid(self):
        for value in ['', '-1', '+1', '1.0', '1e3', ' 1', '1 ', '1,2', '１２', '18446744073709551616', '1'*100]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_count(value)

class CallbackTests(unittest.TestCase):
    def test_receiver_publishes_counter_and_boot(self):
        callback = source_function(NODES/'http_receiver.py', 'on_frame_received', 'HTTPReceiverNode',
                                   CompressedImage=SimpleNamespace, FilamentTelemetry=SimpleNamespace)
        for count in (None, 0, 2**64-1):
            with self.subTest(count=count):
                image, telemetry = Mock(), Mock()
                node = SimpleNamespace(device_to_monitor={'a':'m1'}, image_publishers={'m1':image},
                                       filament_publishers={'m1':telemetry})
                frame = SimpleNamespace(device_id='a', boot_id='b1', frame_id=1, capture_uptime_ms=23,
                                        image_bytes=b'jpeg', runout_state='present', filament_pulse_age_ms=123,
                                        filament_pulse_count=count, session_id=1, tangle_state='normal', alarm_acknowledged=False)
                callback(node, frame)
                msg = telemetry.publish.call_args.args[0]
                self.assertEqual(msg.boot_id, 'b1')
                self.assertEqual((msg.session_id, msg.session_active, msg.session_transition), (1, True, False))
                self.assertEqual(msg.filament_pulse_count_available, count is not None)
                self.assertEqual(msg.filament_pulse_count, 0 if count is None else count)
                self.assertEqual(msg.filament_pulse_age_ms, 123)
                image.publish.assert_called_once()
    def test_filament_result_and_boot_aware_duplicate_filter(self):
        from test_stuck_detection_arming import FilamentDetector
        callback = source_function(NODES/'filament_monitor.py', 'listener_callback', 'FilamentMonitorNode', FilamentResult=SimpleNamespace)
        node = SimpleNamespace(session_id=0, session_active=False, filament_detector=FilamentDetector(), publisher=Mock())
        msg = SimpleNamespace(session_id=1, session_active=True, session_transition=False,
                              frame_id=1, boot_id='old', capture_uptime_ms=1200, runout_sensor_activated='present',
                              filament_pulse_age_ms=16000, tangle_sensor_activated='normal',
                              filament_pulse_count_available=True, filament_pulse_count=17)
        callback(node, msg)
        callback(node, msg)
        self.assertEqual(node.publisher.publish.call_count, 1)
        result = node.publisher.publish.call_args.args[0]
        self.assertEqual((result.boot_id, result.filament_pulse_count_available, result.filament_pulse_count), ('old', True, 17))
        self.assertFalse(result.filament_stuck_flag_raised)  # Waiting for fresh movement.
        msg.boot_id = 'new'; msg.filament_pulse_count=0
        callback(node, msg)
        self.assertEqual(node.publisher.publish.call_count, 2)
        self.assertEqual(node.publisher.publish.call_args.args[0].boot_id, 'new')
    def test_fault_manager_preserves_numeric_frame_id(self):
        import time
        callback = source_function(NODES/'fault_manager.py', 'filament_fault_callback', 'FaultManagerNode', time=time)
        node = SimpleNamespace(session_id=0, session_active=False, invalidate_motion_check=Mock(),
                               last_processed_filament_frame=None, last_processed_filament_key=None, fault_manager=Mock())
        msg = SimpleNamespace(session_id=1, session_active=True, session_transition=False,
                              frame_id=1, boot_id='old', capture_uptime_ms=100, filament_runout_flag_raised=False,
                              filament_stuck_flag_raised=True, filament_tangle_flag_raised=False,
                              stuck_detection_state='ARMED', stuck_telemetry_available=True)
        callback(node, msg); callback(node, msg)
        self.assertEqual(node.fault_manager.check_filament_results.call_count, 1)
        msg.boot_id='new'; callback(node,msg)
        self.assertEqual(node.fault_manager.check_filament_results.call_count, 2)
        self.assertEqual(node.last_processed_filament_frame, 1)
        node.fault_manager.check_filament_results.assert_called_with(False, False, True, 100)

@unittest.skipUnless(importlib.util.find_spec('flask'), 'Flask not installed; run in project venv')
class HTTPTests(unittest.TestCase):
    def setUp(self):
        import sys
        spec = importlib.util.spec_from_file_location('pulse_transport_receiver', RECEIVER)
        module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
        self.frames=[]
        creds = Mock(); creds.authenticate.side_effect=lambda device,token: token=='good'
        self.receiver=module.HTTPReceiver({'a':'m1','b':'m2'}, self.frames.append, creds)
        self.receiver.set_monitoring_state('m1',True)
        self.client=self.receiver.app.test_client()
    def post(self, count=None, device='a', token='good', boot='b1'):
        headers={'Content-Type':'image/jpeg','X-Device-ID':device,'X-Authorization':f'Bearer {token}',
                 'X-Boot-ID':boot,'X-Frame-ID':'1','X-Capture-Uptime-Ms':'1000','X-Runout-State':'present',
                 'X-Filament-Pulse-Age-Ms':'100','X-Tangle-State':'normal','X-alarm-acknowledged':'false'}
        if count is not None: headers['X-Filament-Pulse-Count']=count
        return self.client.post('/api/v1/frames',data=b'\xff\xd8\xff\xd9',headers=headers)
    def test_legacy_and_zero_distinct(self):
        self.assertEqual(self.post().status_code,200)
        self.assertEqual(self.post('0').status_code,200)
        self.assertEqual([f.filament_pulse_count for f in self.frames],[None,0])
    def test_maximum_and_boot(self):
        self.assertEqual(self.post(str(2**64-1),boot='new').status_code,200)
        self.assertEqual((self.frames[0].boot_id,self.frames[0].filament_pulse_count),('new',2**64-1))
    def test_invalid_not_forwarded(self):
        for value in ('','-1','1.5',str(2**64),'1,2'):
            with self.subTest(value=value):
                response=self.post(value)
                self.assertEqual(response.status_code,422)
                self.assertEqual(response.json['error'],'invalid_filament_pulse_count')
        self.assertEqual(self.frames,[])
    def test_guards(self):
        self.assertEqual(self.post('1',token='bad').status_code,401)
        self.assertEqual(self.post('1',device='b').status_code,409)
        self.assertEqual(self.frames,[])
        self.receiver.set_monitoring_state('m2',True)
        self.assertEqual(self.post('7',device='b').status_code,200)
        self.assertEqual((self.frames[0].device_id,self.frames[0].filament_pulse_count),('b',7))

if __name__ == '__main__':
    unittest.main(verbosity=2)
