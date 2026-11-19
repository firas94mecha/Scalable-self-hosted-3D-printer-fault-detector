import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import VisionResult, FilamentResult, FaultEvent
from fault_detector_interfaces.srv import PrinterMotion, ResetFault, GetActiveFaults
from std_srvs.srv import SetBool
from fault_detector_nodes.management import FaultManager


class FaultManagerNode(Node):
    def __init__(self):
        super().__init__("fault_manager")

        self.declare_parameter("critical_spaghetti_confidence", 0.8)
        self.declare_parameter("spaghetti_frame_buffer_size", 5)
        self.declare_parameter("critical_spaghetti_count", 3)
        self.declare_parameter("device_id", "")

        self.publisher = self.create_publisher(FaultEvent, 'fault/event', 10)
        self.vision_subscription = self.create_subscription(VisionResult, 'vision/result', self.vision_fault_callback,
                                                            10)
        self.vision_subscription
        self.filament_subscription = self.create_subscription(FilamentResult, 'filament/result',
                                                              self.filament_fault_callback, 10)
        self.filament_subscription

        self.printer_motion_client = self.create_client(PrinterMotion, 'is_printer_moving')
        self.printer_motion_check_request = PrinterMotion.Request()

        self.user_reset_fault_server = self.create_service(ResetFault, "fault_reset", self.reset_fault)

        self.get_active_faults_server = self.create_service(GetActiveFaults, "get_active_faults", self.get_active_faults)

        self.last_processed_vision_frame = None
        self.last_processed_filament_frame = None

        self.device_id = self.get_parameter("device_id").value

        self.fault_manager = FaultManager(
            critical_spaghetti_confidence=self.get_parameter("critical_spaghetti_confidence").value,
            spaghetti_frame_buffer_size=self.get_parameter("spaghetti_frame_buffer_size").value,
            critical_spaghetti_count=self.get_parameter("critical_spaghetti_count").value,
            publish_fault_event_callback=self.publish_fault_event_callback,
            send_printer_motion_check_request_callback=self.send_printer_motion_check_request_callback
        )
        self.monitoring_active = False
        self.monitoring_generation = 0

        self.monitoring_gate_server = self.create_service(
            SetBool,
            "fault/monitoring_gate",
            self.set_monitoring_gate
        )

    def vision_fault_callback(self, vision_result_msg):
        if not self.monitoring_active:
            return
        frame_id = vision_result_msg.frame_id
        detection_valid = vision_result_msg.detection_valid
        if self.last_processed_vision_frame == frame_id or not detection_valid:
            return

        spaghetti_confidence = vision_result_msg.spaghetti_confidence
        self.last_processed_vision_frame = frame_id

        self.fault_manager.check_vision_results(spaghetti_confidence)

    def filament_fault_callback(self, filament_result_msg):
        if not self.monitoring_active:
            return
        print(filament_result_msg)
        frame_id = filament_result_msg.frame_id
        capture_uptime_ms = filament_result_msg.capture_uptime_ms
        if self.last_processed_filament_frame == frame_id:
            return

        filament_runout_flag_raised = filament_result_msg.filament_runout_flag_raised
        filament_stuck_flag_raised = filament_result_msg.filament_stuck_flag_raised
        filament_tangle_flag_raised = filament_result_msg.filament_tangle_flag_raised
        self.last_processed_filament_frame = frame_id

        self.fault_manager.check_filament_results(filament_runout_flag_raised,
                                                  filament_tangle_flag_raised,
                                                  filament_stuck_flag_raised,
                                                  capture_uptime_ms)

    def publish_fault_event_callback(self, fault: str, active):
        if active and not self.monitoring_active:
            return
        msg = FaultEvent()
        msg.device_id = self.device_id
        frame_id = (
            self.last_processed_vision_frame
            if fault == "spaghetti"
            else self.last_processed_filament_frame
        )
        msg.frame_id = frame_id if frame_id is not None else 0
        msg.fault_type = fault
        msg.active = active
        self.publisher.publish(msg)

    def send_printer_motion_check_request_callback(self, start_time=1):
        if not self.printer_motion_client.service_is_ready():
            self.get_logger().warning("Printer motion service unavailable")
            return False
        self.printer_motion_check_request.start_time = start_time
        future = self.printer_motion_client.call_async(self.printer_motion_check_request)
        future.add_done_callback( lambda future, generation=self.monitoring_generation: self.handle_printer_motion_response(future, generation))
        return True

    def handle_printer_motion_response(self, future, generation):
        if (
                not self.monitoring_active
                or generation != self.monitoring_generation
        ):
            return
        try:
            response = future.result()
        except Exception as exc:
            self.get_logger().error(f"Printer motion service request failed: {exc}")
            self.fault_manager.reset_pending_printer_motion_check()
            return
        self.fault_manager.on_printer_motion_check_response(response.printer_is_moving)

    def reset_fault(self, request, response):
        self.fault_manager.reset_active_fault_state()
        response.success = True
        response.message = "reseted fault"
        return response

    def get_active_faults(self, request, response):
        active_faults = self.fault_manager.get_active_faults()
        response.spaghetti_active = active_faults["spaghetti"]
        response.runout_active = active_faults["runout"]
        response.tangle_active = active_faults["tangle"]
        response.stuck_active = active_faults["stuck"]
        return response

    def set_monitoring_gate(self, request, response):
        if request.data == self.monitoring_active and request.data:
            response.success = True
            response.message = "Fault monitoring already enabled"
            return response

        self.monitoring_active = request.data
        self.monitoring_generation += 1

        if not self.monitoring_active:
            # Reuse the existing fault reset mechanism.
            self.fault_manager.reset_active_fault_state()

        self.last_processed_vision_frame = None
        self.last_processed_filament_frame = None

        response.success = True
        response.message = (
            "Fault monitoring enabled"
            if self.monitoring_active
            else "Fault monitoring disabled and faults reset"
        )
        return response


def main(args=None):
    rclpy.init(args=args)

    fault_manager_node = FaultManagerNode()

    rclpy.spin(fault_manager_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    fault_manager_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
