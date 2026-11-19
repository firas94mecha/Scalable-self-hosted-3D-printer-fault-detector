import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FaultEvent
from fault_detector_interfaces.srv import GetPrinterStatus, ResumePrinting, ResetFault
from std_srvs.srv import SetBool
from fault_detector_nodes.management import (MockPrinterController, 
                                             PrinterStatus,
                                             ConnectionStatus, 
                                             PrinterControllerError, 
                                             PrinterBackend)
from fault_detector_nodes.management import MarlinController


class PrinterControllerNode(Node):
    def __init__(self):
        super().__init__("printer_controller")
        self.declare_parameter('backend', "mock")
        self.declare_parameter('serial_port', "")
        self.declare_parameter('baud_rate', 250000)

        self.fault_subscription = self.create_subscription(FaultEvent, 'fault/event',
                                                           self.on_fault_event_receive_callback,
                                                           10)
        self.fault_subscription

        self.printer_status_server = self.create_service(GetPrinterStatus, "printer_status",
                                                         self.check_printer_status)

        self.resume_printer_server = self.create_service(ResumePrinting, "resume_printer",
                                                         self.resume_printing_job)

        self.fault_reset_client = self.create_client(ResetFault, 'fault_reset')

        backend = self.get_parameter('backend').value
        if backend == PrinterBackend.MARLIN.value:
            self.printer_controller = MarlinController(monitor_id=self.get_namespace().strip('/'),
                                                       serial_port=self.get_parameter('serial_port').value,    #"/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
                                                       baud_rate=self.get_parameter('baud_rate').value,
                                                       on_printer_resume_callback=self.request_fault_reset)
            self.printer_controller.connect()
        elif backend == PrinterBackend.MOCK.value:
            self.printer_controller = MockPrinterController(monitor_id=self.get_namespace().strip('/'),
                                                            on_printer_resume_callback=self.request_fault_reset)
        else:
            raise PrinterControllerError("Printer unknown")

        self.monitoring_active = False

        self.monitoring_gate_server = self.create_service(
            SetBool,
            "printer/monitoring_gate",
            self.set_monitoring_gate
        )


    def on_fault_event_receive_callback(self, msg):
        if not msg.active or not self.monitoring_active:
            return

        try:
            result = self.printer_controller.pause_print()
            self.get_logger().info(f"Pause result: {result.outcome.value}, {result.message}")

        except PrinterControllerError as error:
            self.get_logger().error(f"Failed to pause printer: {error}")

    def check_printer_status(self, request, response):
        try:
            status = self.printer_controller.get_printer_status()
            connection_status = self.printer_controller.get_connection_status()
            response.known = status != PrinterStatus.UNKNOWN
            response.status = status.value
            response.connection_status = connection_status.value

            if response.known:
                response.message = "Printer status retrieved"
            else:
                response.message = "Printer status is unknown"

        except PrinterControllerError as error:
            response.known = False
            response.status = PrinterStatus.UNKNOWN.value
            response.connection_status = ConnectionStatus.UNKNOWN.value
            response.message = str(error)

        return response

    def resume_printing_job(self, request, response):
        try:
            result = self.printer_controller.resume_print()
            self.get_logger().info(f"Resume result: {result.outcome.value}, {result.message}")
            response.outcome = result.outcome.value
            response.message = result.message
        except PrinterControllerError as error:
            self.get_logger().error(f"Failed to resume printer: {error}")
            response.outcome = "Failed"
            response.message = "Failed to resume printing"

        return response

    def request_fault_reset(self):
        reset_request = ResetFault.Request()
        # reset_request.device_id = self.device_id
        # reset_request.fault_type = fault_type
        future = self.fault_reset_client.call_async(reset_request)
        # future.add_done_callback(self.handle_fault_reset_response)

    def set_monitoring_gate(self, request, response):
        self.monitoring_active = request.data

        response.success = True
        response.message = (
            "Automatic fault pause enabled"
            if self.monitoring_active
            else "Automatic fault pause disabled"
        )
        return response


def main(args=None):
    rclpy.init(args=args)

    printer_controller_node = PrinterControllerNode()

    rclpy.spin(printer_controller_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    printer_controller_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
