# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import threading

import rclpy
from rclpy.node import Node
from std_srvs.srv import Trigger
from fault_detector_interfaces.msg import FaultEvent
from fault_detector_interfaces.srv import GetPrinterStatus, ResumePrinting, ResetFault
from fault_detector_nodes.management import (MockPrinterController, PrinterStatus,
                                             ConnectionStatus, PrinterControllerError,
                                             PrinterBackend, MarlinController)


class PrinterControllerNode(Node):
    RECONNECT_INTERVAL = 5.0

    def __init__(self):
        super().__init__('printer_controller')
        self.declare_parameter('backend', 'mock')
        self.declare_parameter('serial_port', '')
        self.declare_parameter('baud_rate', 250000)
        self._connect_thread = None
        self._closing = threading.Event()
        self._was_connected = False
        self._connection_interrupted = False
        self._pause_warning = False
        self._last_connect_error = None

        self.fault_subscription = self.create_subscription(
            FaultEvent, 'fault/event', self.on_fault_event_receive_callback, 10)
        self.printer_status_server = self.create_service(
            GetPrinterStatus, 'printer_status', self.check_printer_status)
        self.resume_printer_server = self.create_service(
            ResumePrinting, 'resume_printer', self.resume_printing_job)
        self.fault_reset_client = self.create_client(ResetFault, 'fault_reset')

        backend = self.get_parameter('backend').value
        self._is_marlin = backend == PrinterBackend.MARLIN.value
        if self._is_marlin:
            self.printer_controller = MarlinController(
                monitor_id=self.get_namespace().strip('/'),
                serial_port=self.get_parameter('serial_port').value,
                baud_rate=self.get_parameter('baud_rate').value,
                on_printer_resume_callback=self.request_fault_reset)
        elif backend == PrinterBackend.MOCK.value:
            self.printer_controller = MockPrinterController(
                monitor_id=self.get_namespace().strip('/'),
                on_printer_resume_callback=self.request_fault_reset)
        else:
            raise PrinterControllerError('Printer unknown')

        # Service existence means the ROS interface is initialized. Its response
        # indicates whether this individual printer can currently be controlled.
        self.ready_service = self.create_service(Trigger, 'printer/ready', self.ready)
        if self._is_marlin:
            self.reconnect_timer = self.create_timer(self.RECONNECT_INTERVAL, self._maintain_connection)
            self._maintain_connection()

    def _connection_state(self):
        if self._connect_thread is not None and self._connect_thread.is_alive():
            return ConnectionStatus.CONNECTING
        return self.printer_controller.get_connection_status()

    def _observe_connection(self):
        state = self._connection_state()
        if state is ConnectionStatus.CONNECTED:
            self._was_connected = True
        elif self._was_connected:
            self._connection_interrupted = True
            self._was_connected = False
            self.get_logger().warning('Printer connection lost. Automatic printer protection is unavailable.')
        return state

    def _maintain_connection(self):
        if self._closing.is_set():
            return
        state = self._observe_connection()
        if state in (ConnectionStatus.CONNECTED, ConnectionStatus.CONNECTING):
            return
        # Only one connection attempt at a time; don't block the ROS executor.
        self._connect_thread = threading.Thread(target=self._connect_once, daemon=True,
                                                name='marlin-connect')
        self._connect_thread.start()

    def _connect_once(self):
        printer = self.printer_controller
        try:
            # Never reconnect the transport underneath an existing resume sequence.
            if not printer.reconnect():
                return
        except (PrinterControllerError, OSError) as exc:
            message = str(exc)
            if message != self._last_connect_error:
                self.get_logger().warning(f'Printer unavailable; will retry: {message}')
                self._last_connect_error = message
        else:
            self._last_connect_error = None
            self.get_logger().info('Marlin connected; no pause or resume commands replayed.')

    def _control_available(self):
        if self._observe_connection() is not ConnectionStatus.CONNECTED:
            return False
        # An unsynchronized Marlin command channel is not safe for a NEW session.
        return not self._is_marlin or self.printer_controller.control_ready()

    def ready(self, request, response):
        response.success = self._control_available()
        response.message = ('Printer control connection available' if response.success else
                            'Printer control unavailable; connect the printer and verify protection')
        return response

    def on_fault_event_receive_callback(self, msg):
        if not msg.active:
            if msg.fault_type == 'ALL':
                self._pause_warning = False
                self._connection_interrupted = False
            return
        if self._observe_connection() is not ConnectionStatus.CONNECTED:
            self._pause_warning = True
            self.get_logger().error('Fault detected but printer unavailable: automatic pause not sent. Check printer manually.')
            return
        try:
            result = self.printer_controller.pause_print()
            self.get_logger().info(f'Pause result: {result.outcome.value}, {result.message}')
            if result.outcome.value not in ('accepted', 'already_in_target_state'):
                self._pause_warning = True
        except PrinterControllerError as error:
            self._pause_warning = True
            self.get_logger().error(f'Failed to pause printer: {error}')

    def check_printer_status(self, request, response):
        connection = self._observe_connection()
        status = PrinterStatus.UNKNOWN
        message = 'Automatic printer protection unavailable. Check the physical printer.'
        if connection is ConnectionStatus.CONNECTED:
            try:
                status = self.printer_controller.get_printer_status()
                connection = self._observe_connection()
                if connection is not ConnectionStatus.CONNECTED:
                    status = PrinterStatus.UNKNOWN
                else:
                    message = ('Printer status retrieved' if status is not PrinterStatus.UNKNOWN else
                               'Printer state unknown; automatic printer protection cannot be verified.')
                    if not self._control_available():
                        message = 'Printer command channel not ready for a new monitoring session.'
            except PrinterControllerError:
                connection = self._observe_connection()
                message = 'Printer status unavailable; check the physical printer.'
        if self._pause_warning:
            message += ' A fault pause was not confirmed. Inspect the printer manually; no command is replayed.'
        elif self._connection_interrupted:
            message += ' Connection was interrupted. Verify the print and active faults manually.'
        response.known = (connection is ConnectionStatus.CONNECTED and status is not PrinterStatus.UNKNOWN)
        response.status = status.value
        response.connection_status = connection.value
        response.message = message
        return response

    def resume_printing_job(self, request, response):
        if self._observe_connection() is not ConnectionStatus.CONNECTED:
            response.outcome = 'rejected'
            response.message = 'Cannot resume: printer disconnected or connecting'
            return response
        try:
            result = self.printer_controller.resume_print()
            self.get_logger().info(f'Resume result: {result.outcome.value}, {result.message}')
            response.outcome = result.outcome.value
            response.message = result.message or ''
        except PrinterControllerError as error:
            self.get_logger().error(f'Failed to resume printer: {error}')
            response.outcome = 'rejected'
            response.message = 'Failed to resume printing'
        return response

    def request_fault_reset(self):
        # Do not let a startup/reconnection serial message reset fault state.
        if self._closing.is_set() or self._connection_state() is not ConnectionStatus.CONNECTED:
            return
        self.fault_reset_client.call_async(ResetFault.Request())

    def close(self):
        self._closing.set()
        if self._is_marlin:
            thread = self._connect_thread
            if thread is not None:
                thread.join(timeout=1.0)
            if thread is None or not thread.is_alive():
                try:
                    self.printer_controller.disconnect()
                except (PrinterControllerError, OSError):
                    pass
            # A still-running daemon connection attempt is terminated with the process.


def main(args=None):
    rclpy.init(args=args)
    node = PrinterControllerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
