# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Exercise actual callback implementations with ROS-free message/future doubles."""
import ast
import time
import threading
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
import unittest
from test_pulse_counter_transport import NODES, RECEIVER, source_function, HTTPTests
from test_stuck_detection_arming import FilamentDetector


def load_class(path, name, **scope):
    tree = ast.parse(path.read_text())
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == name)
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(path), 'exec'), scope)
    return scope[name]


CoreFaultManager = load_class(NODES/'management/fault_manager.py', 'FaultManager')
FilamentNode = load_class(NODES/'filament_monitor.py', 'FilamentMonitorNode', Node=object, FilamentResult=NS)
FaultNode = load_class(NODES/'fault_manager.py', 'FaultManagerNode', Node=object, time=time,
                       PrinterMotion=NS(Request=NS), FaultEvent=NS)
ReceiverNode = load_class(NODES/'http_receiver.py', 'HTTPReceiverNode', Node=object,
                          ResetFault=NS(Request=NS), FilamentTelemetry=NS)


class Future:
    def add_done_callback(self, cb): self.callback = cb
    def result(self): return NS(printer_is_moving=True, success=True, message='ok')
    def finish(self): self.callback(self)


def sample(session=1, frame=1, count=0, age=20000, boot='b', runout='present', tangle='normal', available=True):
    return NS(session_id=session, session_active=True, session_transition=False,
              frame_id=frame, boot_id=boot, capture_uptime_ms=frame*1000,
              runout_sensor_activated=runout, tangle_sensor_activated=tangle,
              filament_pulse_age_ms=age, filament_pulse_count=count,
              filament_pulse_count_available=available)


def marker(session, active):
    return NS(session_id=session, session_active=active, session_transition=True)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        f = self.fault = FaultNode.__new__(FaultNode)
        f.session_id=0; f.session_active=False
        f.last_processed_filament_frame=None; f.last_processed_filament_key=None
        f._motion_future=None; f._motion_sent_at=None; f._last_stall_at=None
        f.printer_motion_client=Mock(); f.printer_motion_client.call_async.side_effect=lambda req: Future()
        f.get_logger=Mock(); self.events=Mock()
        f.fault_manager=CoreFaultManager(publish_fault_event_callback=self.events,
            send_printer_motion_check_request_callback=f.send_printer_motion_check_request_callback)
        m = self.monitor = FilamentNode.__new__(FilamentNode)
        m.session_id=0; m.session_active=False; m.filament_detector=FilamentDetector()
        m.publisher=Mock(); m.publisher.publish.side_effect=f.filament_fault_callback

    def send(self, msg): self.monitor.listener_callback(msg)
    def arm(self, sid=1):
        self.send(marker(sid, True)); self.send(sample(sid)); self.send(sample(sid, 2, 1, 0))
    def stall(self, sid=1, frame=3):
        self.send(sample(sid, frame, 1)); return self.fault._motion_future
    def reset(self): self.fault.reset_fault(None, NS())

    def test_preparation_does_not_query_motion(self):
        self.send(marker(1,True)); self.send(sample()); self.send(sample(frame=2))
        self.fault.printer_motion_client.call_async.assert_not_called()
        self.assertEqual(self.monitor.filament_detector.stuck_arming.status()['state'], 'WAITING_FOR_EXTRUSION')

    def test_arm_then_stall(self):
        self.arm(); future=self.stall(); self.assertIsNotNone(future); future.finish()
        self.events.assert_called_once_with('stuck',True)

    def test_other_faults_during_preparation(self):
        self.send(marker(1,True)); self.send(sample(runout='absent', tangle='tangle', available=False))
        self.assertTrue(self.fault.fault_manager.active_faults['runout'])
        self.assertTrue(self.fault.fault_manager.active_faults['tangle'])
        self.fault.printer_motion_client.call_async.assert_not_called()

    def test_duplicate_start_preserves_arming(self):
        self.arm(); self.send(marker(1,True)); self.assertIsNotNone(self.stall())

    def test_reset_preserves_arming_and_invalidates_old_future(self):
        self.arm(); old=self.stall(); self.reset(); new=self.stall(frame=4)
        old.finish(); self.assertFalse(self.fault.fault_manager.active_faults['stuck'])
        self.assertIs(self.fault._motion_future,new); new.finish()
        self.assertTrue(self.fault.fault_manager.active_faults['stuck'])

    def test_end_new_start_and_old_reply(self):
        self.arm(); old=self.stall(); self.send(marker(1,False)); self.reset(); self.arm(2); new=self.stall(2)
        old.finish(); self.assertFalse(self.fault.fault_manager.active_faults['stuck'])
        self.assertIs(self.fault._motion_future,new); new.finish()
        self.assertTrue(self.fault.fault_manager.active_faults['stuck'])

    def test_ended_session_cannot_reopen(self):
        self.arm(); self.send(marker(1,False)); self.send(marker(1,True)); self.send(sample(frame=3,count=2))
        self.assertFalse(self.monitor.session_active); self.assertFalse(self.fault.session_active)
        self.fault.printer_motion_client.call_async.assert_not_called()

    def test_new_session_waits_again(self):
        self.arm(); self.send(marker(1,False)); self.send(marker(2,True)); self.send(sample(2,count=100)); self.send(sample(2,2,100))
        self.assertEqual(self.monitor.filament_detector.stuck_arming.status()['state'],'WAITING_FOR_EXTRUSION')
        self.fault.printer_motion_client.call_async.assert_not_called()

    def test_end_without_frames(self):
        self.send(marker(1,True)); self.send(marker(1,False))
        self.assertEqual(self.monitor.filament_detector.stuck_arming.status()['state'],'DISABLED')
        self.assertFalse(self.fault.session_active)

    def test_motion_recovery_invalidates_future(self):
        self.arm(); old=self.stall(); self.send(sample(frame=4,count=2,age=0)); old.finish()
        self.assertFalse(self.fault.fault_manager.active_faults['stuck'])

    def test_missing_counter_invalidates_future(self):
        self.arm(); old=self.stall(); self.send(sample(frame=4,available=False)); old.finish()
        self.assertFalse(self.fault.fault_manager.active_faults['stuck'])

    def test_timeout_invalidates_future(self):
        self.arm(); old=self.stall(); self.fault._motion_sent_at-=16; self.fault.expire_motion_check(); old.finish()
        self.assertFalse(self.fault.fault_manager.active_faults['stuck'])
        self.assertIsNotNone(self.stall(frame=4))

    def test_stale_reply_rejected_even_without_timer(self):
        self.arm(); old=self.stall(); self.fault._last_stall_at-=16; old.finish()
        self.assertFalse(self.fault.fault_manager.active_faults['stuck'])

    def test_end_boundary_clears_fault_after_earlier_reset(self):
        self.arm(); self.reset(); self.stall().finish(); self.send(marker(1,False))
        self.assertFalse(self.fault.fault_manager.active_faults['stuck'])

    def test_end_marker_without_start_retires_session(self):
        self.send(marker(2,False)); self.send(marker(2,True)); self.send(sample(2)); self.assertFalse(self.fault.session_active)

    def test_lost_start_marker_recovered_from_data(self):
        self.send(sample()); self.send(sample(frame=2,count=1,age=0)); self.stall().finish()
        self.assertTrue(self.fault.fault_manager.active_faults['stuck'])

    def test_old_result_after_new_session_ignored(self):
        self.arm(); self.stall(); old=self.monitor.publisher.publish.call_args.args[0]
        self.send(marker(1,False)); self.reset(); self.arm(2)
        self.fault.filament_fault_callback(old)
        self.assertIsNone(self.fault._motion_future)


class ReceiverSessionTests(unittest.TestCase):
    def test_session_markers_and_independent_generations(self):
        setter=source_function(RECEIVER,'set_monitoring_state','HTTPReceiver')
        node=NS(monitoring_lock=threading.Lock(),monitoring_active={'a':False,'b':False},
                monitoring_session={'a':0,'b':0},on_session_changed_callback=Mock())
        self.assertTrue(setter(node,'a',True)); self.assertFalse(setter(node,'a',True))
        self.assertTrue(setter(node,'b',True)); self.assertTrue(setter(node,'a',False))
        self.assertTrue(setter(node,'a',True)); self.assertEqual(node.monitoring_session,{'a':2,'b':1})
        self.assertEqual([c.args for c in node.on_session_changed_callback.call_args_list], [('a',1,True),('b',1,True),('a',1,False),('a',2,True)])

    def test_pending_end_blocks_start_until_reset_response(self):
        node=ReceiverNode.__new__(ReceiverNode); node.receiver=Mock(); node.get_logger=Mock()
        node._end_reset_pending={}; node.fault_reset_clients={'a':Mock()}; node.printer_ready_to_start=Mock(return_value=True)
        future=Future(); node.fault_reset_clients['a'].call_async.return_value=future
        self.assertTrue(node.end_monitoring(None,NS(),'a').success)
        self.assertFalse(node.start_monitoring(None,NS(),'a').success)
        future.finish(); self.assertTrue(node.start_monitoring(None,NS(),'a').success)

    def test_session_marker_published_without_sensor_fields(self):
        node=ReceiverNode.__new__(ReceiverNode); node.filament_publishers={'a':Mock()}
        node.on_session_changed('a',1,True)
        msg=node.filament_publishers['a'].publish.call_args.args[0]
        self.assertEqual((msg.session_id,msg.session_active,msg.session_transition),(1,True,True))


# Real Flask tests in the user's venv. Inherit the fixture, not its test methods.
@unittest.skipUnless(__import__('importlib').util.find_spec('flask'), 'Flask not installed')
class HTTPSessionTests(unittest.TestCase):
    setUp=HTTPTests.setUp
    post=HTTPTests.post
    def test_http_frames_stamped_at_acceptance(self):
        self.assertEqual(self.post('1').status_code,200)
        self.assertEqual(self.frames[-1].session_id,1)
        self.receiver.set_monitoring_state('m1',False)
        self.assertEqual(self.post('1').status_code,409)
        self.receiver.set_monitoring_state('m1',True)
        self.assertEqual(self.post('2').status_code,200)
        self.assertEqual(self.frames[-1].session_id,2)

    def test_inflight_upload_cannot_cross_session_boundary(self):
        from flask import Request
        original= Request.get_data
        def cross_boundary(request, *args, **kwargs):
            self.receiver.set_monitoring_state('m1',False)
            self.receiver.set_monitoring_state('m1',True)
            return original(request, *args, **kwargs)
        with patch.object(Request,'get_data',cross_boundary):
            response=self.post('1')
        self.assertEqual(response.status_code,409)
        self.assertEqual(self.frames,[])
        self.assertEqual(self.post('2').status_code,200)
        self.assertEqual(self.frames[-1].session_id,2)

# Avoid unittest collecting the imported fixture a second time.
del HTTPTests

if __name__=='__main__': unittest.main(verbosity=2)
