# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Deterministic regression tests; use simulated ROS/serial, never physical hardware."""
import importlib.util
from pathlib import Path
import sys
import threading
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# Isolate imports from the installed ROS graph. Real controller enums and Marlin
# methods are used; only ROS message classes, node and serial hardware are faked.
def load_subjects():
    fake = {}
    def module(name, **attrs):
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        fake[name] = mod
        return mod
    class Trigger:
        class Request:
            pass
    class Node:
        def __init__(self, name):
            self.params = {}
            self.logger = Mock()
        def declare_parameter(self, name, value):
            self.params[name] = 'marlin' if name == 'backend' else value
        def get_parameter(self, name):
            return types.SimpleNamespace(value=self.params[name])
        def get_namespace(self):
            return '/monitor01'
        def get_logger(self):
            return self.logger
        def create_service(self, *args):
            return Mock()
        create_subscription = create_client = create_timer = create_service
    module('rclpy'); module('rclpy.node', Node=Node)
    module('rclpy.executors', ExternalShutdownException=type('ExternalShutdownException', (Exception,), {}))
    module('rclpy.qos', **{x: Mock() for x in ('QoSProfile','ReliabilityPolicy','DurabilityPolicy','HistoryPolicy')})
    module('std_srvs'); module('std_srvs.srv', Trigger=Trigger, SetBool=object)
    module('fault_detector_interfaces')
    module('fault_detector_interfaces.msg', **{x: object for x in ('FaultEvent','CompressedImage','FilamentTelemetry','AlarmEnabled')})
    module('fault_detector_interfaces.srv', **{x: object for x in ('GetPrinterStatus','ResumePrinting','ResetFault','EspAlarmAcknowledge','GetClientStatus','GetMonitoringStatus')})
    module('fault_detector_nodes', __path__=[])
    mgmt = module('fault_detector_nodes.management', __path__=[])
    module('fault_detector_nodes.receiver', HTTPReceiver=object)
    class SerialException(OSError): pass
    class SerialTimeoutException(SerialException): pass
    serial = module('serial', Serial=Mock(side_effect=SerialException('USB absent')),
                    SerialException=SerialException, SerialTimeoutException=SerialTimeoutException)
    with patch.dict(sys.modules, fake):
        backend = load('fault_detector_nodes.management.printer_controller', ROOT/'management/printer_controller.py')
        marlin = load('fault_detector_nodes.management.marlin_controller', ROOT/'management/marlin_controller.py')
        for name in ('MockPrinterController','PrinterStatus','ConnectionStatus','PrinterControllerError','PrinterBackend'):
            setattr(mgmt, name, getattr(backend, name))
        mgmt.MarlinController = marlin.MarlinController
        mgmt.DeviceCredentialManager = object
        controller = load('fault_detector_nodes.printer_controller', ROOT/'printer_controller.py')
        load('fault_detector_nodes.http_server_lifecycle', ROOT/'http_server_lifecycle.py')
        receiver = load('fault_detector_nodes.http_receiver', ROOT/'http_receiver.py')
    return backend, marlin, controller, receiver, serial


B, M, P, R, SERIAL = load_subjects()
CS = B.ConnectionStatus
PS = B.PrinterStatus


class PrinterTests(unittest.TestCase):
    def setUp(self):
        SERIAL.Serial.reset_mock()
        self.node = P.PrinterControllerNode()
        self.node._connect_thread.join(timeout=2)
        self.assertFalse(self.node._connect_thread.is_alive())

    def tearDown(self):
        self.node.close()

    def test_missing_usb_does_not_abort_node(self):
        self.assertEqual(self.node._connection_state(), CS.DISCONNECTED)
        self.assertFalse(self.node.ready(None, types.SimpleNamespace()).success)
        response = self.node.check_printer_status(None, types.SimpleNamespace())
        self.assertEqual(response.connection_status, 'disconnected')
        self.assertFalse(response.known)

    def test_connecting_reports_unavailable_without_waiting(self):
        fake_thread = Mock()
        fake_thread.is_alive.return_value = True
        with patch.object(self.node, '_connect_thread', fake_thread):
            self.assertFalse(self.node.ready(None, types.SimpleNamespace()).success)
            self.assertEqual(self.node.check_printer_status(None, types.SimpleNamespace()).connection_status, 'connecting')
            with patch.object(self.node.printer_controller, 'get_connection_status') as status:
                self.node._maintain_connection()
                status.assert_not_called()

    def test_unsynchronized_transport_not_ready(self):
        printer = self.node.printer_controller
        with patch.object(printer, 'get_connection_status', return_value=CS.CONNECTED):
            printer._command_synchronized = False
            self.assertFalse(printer.control_ready())

    def test_disconnected_resume_rejected(self):
        with patch.object(self.node.printer_controller, 'resume_print') as resume:
            response = self.node.resume_printing_job(None, types.SimpleNamespace())
            self.assertEqual(response.outcome, 'rejected')
            resume.assert_not_called()

    def test_fault_while_disconnected_not_replayed(self):
        with patch.object(self.node.printer_controller, 'pause_print') as pause:
            self.node.on_fault_event_receive_callback(types.SimpleNamespace(active=True, fault_type='runout'))
            pause.assert_not_called()
            self.assertTrue(self.node._pause_warning)
            with patch.object(self.node.printer_controller, 'get_connection_status', return_value=CS.CONNECTED), \
                 patch.object(self.node.printer_controller, 'get_printer_status', return_value=PS.PRINTING):
                self.assertIn('not confirmed', self.node.check_printer_status(None, types.SimpleNamespace()).message)
                self.node._maintain_connection()
            pause.assert_not_called()

    def test_clear_never_pauses_or_resumes(self):
        self.node._pause_warning = True
        with patch.object(self.node.printer_controller, 'pause_print') as pause, \
             patch.object(self.node.printer_controller, 'resume_print') as resume:
            self.node.on_fault_event_receive_callback(types.SimpleNamespace(active=False, fault_type='ALL'))
            pause.assert_not_called()
            resume.assert_not_called()
        self.assertFalse(self.node._pause_warning)

    def test_retry_success_and_connection_loss(self):
        printer = self.node.printer_controller
        with patch.object(printer, 'reconnect', return_value=True) as reconnect:
            self.node._maintain_connection()
            self.node._connect_thread.join(timeout=2)
            reconnect.assert_called_once()
        with patch.object(printer, 'get_connection_status', return_value=CS.CONNECTED), \
             patch.object(printer, 'control_ready', return_value=True):
            self.assertTrue(self.node.ready(None, types.SimpleNamespace()).success)
        self.assertFalse(self.node.ready(None, types.SimpleNamespace()).success)
        self.assertTrue(self.node._connection_interrupted)

    def test_reconnect_cannot_replace_transport_during_resume(self):
        printer = self.node.printer_controller
        printer._resume_lock.acquire()
        try:
            with patch.object(printer, 'disconnect') as disconnect, patch.object(printer, 'connect') as connect:
                self.assertFalse(printer.reconnect())
                disconnect.assert_not_called()
                connect.assert_not_called()
        finally:
            printer._resume_lock.release()

    def test_reconnect_releases_resume_lock_on_error(self):
        printer = self.node.printer_controller
        with patch.object(printer, 'connect', side_effect=B.PrinterConnectionError('absent')):
            with self.assertRaises(B.PrinterConnectionError):
                printer.reconnect()
        self.assertFalse(printer._resume_lock.locked())

    def test_successful_reconnect_only_connects(self):
        printer = self.node.printer_controller
        with patch.object(printer, 'connect') as connect, patch.object(printer, 'disconnect') as disconnect, \
             patch.object(printer, 'pause_print') as pause, patch.object(printer, 'resume_print') as resume:
            self.assertTrue(printer.reconnect())
            connect.assert_called_once()
            disconnect.assert_called_once()
            pause.assert_not_called()
            resume.assert_not_called()

    def test_mock_still_operates(self):
        self.node._is_marlin = False
        self.node.printer_controller = B.MockPrinterController('monitor01')
        self.assertTrue(self.node.ready(None, types.SimpleNamespace()).success)
        self.node.on_fault_event_receive_callback(types.SimpleNamespace(active=True, fault_type='runout'))
        self.assertEqual(self.node.printer_controller.get_printer_status(), PS.PAUSED)


class ReceiverTests(unittest.TestCase):
    def setUp(self):
        cls = R.HTTPReceiverNode
        self.node = cls.__new__(cls)
        self.node.printer_monitors = {'monitor01'}
        self.client = Mock()
        self.client.service_is_ready.return_value = True
        self.node.printer_ready_clients = {'monitor01': self.client}
        self.node._printer_ready_at = {}
        self.node._printer_ready_pending = {}
        self.node._end_reset_pending = {}
        self.node.receiver = Mock()
        self.node.get_logger = Mock()

    def test_disconnected_printer_requires_confirmation_but_monitor_only_can_start(self):
        reply = self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor01')
        self.assertFalse(reply.success)
        self.node.receiver.set_monitoring_state.assert_not_called()
        reply = self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor02')
        self.assertTrue(reply.success)
        self.node.receiver.set_monitoring_state.assert_called_once_with('monitor02', True)

    def test_explicit_confirmation_allows_disconnected_start(self):
        reply = self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor01',
                                           allow_without_printer_control=True)
        self.assertTrue(reply.success)
        self.assertIn('unavailable or unverified', reply.message)
        self.node.receiver.set_monitoring_state.assert_called_once_with('monitor01', True)
        self.node.get_logger.return_value.warning.assert_called_once()

    def test_stale_readiness_requires_confirmation(self):
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node._printer_ready_at['monitor01'] = 6.0
            reply = self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor01')
            self.assertFalse(reply.success)
            self.assertEqual(reply.message, 'Printer control unavailable; confirm monitoring without printer control')
            self.node.receiver.set_monitoring_state.assert_not_called()
            self.assertTrue(self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor01',
                                                      allow_without_printer_control=True).success)

    def test_positive_fresh_reply_permits_start(self):
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node._printer_ready_at['monitor01'] = 9.0
            self.assertTrue(self.node.start_monitoring(None, types.SimpleNamespace(), 'monitor01').success)

    def test_stale_reply_rejected(self):
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node._printer_ready_at['monitor01'] = 6.0
            self.assertFalse(self.node.printer_ready_to_start('monitor01'))

    def test_false_reply_clears_previous_positive(self):
        self.node._printer_ready_at['monitor01'] = 9.0
        future = Mock()
        future.done.return_value = True
        future.result.return_value = types.SimpleNamespace(success=False)
        self.node._printer_ready_pending['monitor01'] = (future, 9.0)
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node.poll_printer_readiness()
            self.assertFalse(self.node.printer_ready_to_start('monitor01'))

    def test_positive_reply_is_timestamped_at_send_not_receive(self):
        future = Mock()
        future.done.return_value = True
        future.result.return_value = types.SimpleNamespace(success=True)
        self.node._printer_ready_pending['monitor01'] = (future, 9.0)
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node.poll_printer_readiness()
            self.assertEqual(self.node._printer_ready_at['monitor01'], 9.0)
            self.assertTrue(self.node.printer_ready_to_start('monitor01'))

    def test_late_positive_reply_is_rejected(self):
        future = Mock()
        future.done.return_value = True
        future.result.return_value = types.SimpleNamespace(success=True)
        self.node._printer_ready_pending['monitor01'] = (future, 7.0)
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node.poll_printer_readiness()
            self.assertFalse(self.node.printer_ready_to_start('monitor01'))

    def test_timeout_removes_pending_and_positive(self):
        future = Mock()
        future.done.return_value = False
        self.node._printer_ready_pending['monitor01'] = (future, 7.0)
        self.node._printer_ready_at['monitor01'] = 7.0
        with patch.object(R.time, 'monotonic', return_value=10.0):
            self.node.poll_printer_readiness()
            self.assertFalse(self.node.printer_ready_to_start('monitor01'))
        self.client.remove_pending_request.assert_called_once_with(future)


if __name__ == '__main__':
    unittest.main(verbosity=2)
