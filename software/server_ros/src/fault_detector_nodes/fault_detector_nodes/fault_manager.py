# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
import time
from rclpy.node import Node
from fault_detector_interfaces.msg import VisionResult, FilamentResult, FaultEvent
from fault_detector_interfaces.srv import PrinterMotion, ResetFault, GetActiveFaults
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
        self._motion_future = None
        self._motion_sent_at = None
        self._last_stall_at = None
        self.session_id = 0
        self.session_active = False
        self._motion_timer = self.create_timer(1.0, self.expire_motion_check)

        self.user_reset_fault_server = self.create_service(ResetFault, "fault_reset", self.reset_fault)

        self.get_active_faults_server = self.create_service(GetActiveFaults, "get_active_faults", self.get_active_faults)

        self.last_processed_vision_frame = None
        self.last_processed_filament_frame = None
        self.last_processed_filament_key = None

        self.device_id = self.get_parameter("device_id").value

        self.fault_manager = FaultManager(
            critical_spaghetti_confidence=self.get_parameter("critical_spaghetti_confidence").value,
            spaghetti_frame_buffer_size=self.get_parameter("spaghetti_frame_buffer_size").value,
            critical_spaghetti_count=self.get_parameter("critical_spaghetti_count").value,
            publish_fault_event_callback=self.publish_fault_event_callback,
            send_printer_motion_check_request_callback=self.send_printer_motion_check_request_callback
        )


    def vision_fault_callback(self, vision_result_msg):
        frame_id = vision_result_msg.frame_id
        detection_valid = vision_result_msg.detection_valid
        if self.last_processed_vision_frame == frame_id or not detection_valid:
            return

        spaghetti_confidence = vision_result_msg.spaghetti_confidence
        self.last_processed_vision_frame = frame_id

        self.fault_manager.check_vision_results(spaghetti_confidence)

    MOTION_CHECK_TIMEOUT = 15.0

    def filament_fault_callback(self, msg):
        if msg.session_id == 0 or msg.session_id < self.session_id:
            return
        if msg.session_id > self.session_id:
            self.invalidate_motion_check()
            self.session_id = msg.session_id
            self.session_active = msg.session_active
            self.last_processed_filament_key = None
        elif msg.session_transition and not msg.session_active:
            self.invalidate_motion_check()
            self.session_active = False
            # End reset may arrive before the queued final filament results.
            # Clear any fault raised in that interval once the boundary arrives.
            if any(self.fault_manager.get_active_faults().values()):
                self.fault_manager.reset_active_fault_state()
        elif not self.session_active:
            return
        if msg.session_transition or not self.session_active or not msg.session_active:
            return
        frame_key = (msg.boot_id, msg.frame_id)
        if self.last_processed_filament_key == frame_key:
            return
        # A reboot or a fresh non-stall sample invalidates the previous request.
        if (self.last_processed_filament_key is not None
                and self.last_processed_filament_key[0] != msg.boot_id):
            self.invalidate_motion_check()
        self.last_processed_filament_frame = msg.frame_id
        self.last_processed_filament_key = frame_key
        stalled = (msg.filament_stuck_flag_raised and msg.stuck_telemetry_available
                   and msg.stuck_detection_state == "ARMED")
        if stalled:
            self._last_stall_at = time.monotonic()
        else:
            self.invalidate_motion_check()
        self.fault_manager.check_filament_results(msg.filament_runout_flag_raised,
                                                  msg.filament_tangle_flag_raised,
                                                  stalled, msg.capture_uptime_ms)

    def publish_fault_event_callback(self, fault: str, active):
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

    def invalidate_motion_check(self):
        future = self._motion_future
        self._motion_future = None
        self._motion_sent_at = None
        self._last_stall_at = None
        self.fault_manager.reset_pending_printer_motion_check()
        if future is not None:
            # Local invalidation is authoritative even if the request has already
            # completed or the ROS client is being torn down.
            try:
                self.printer_motion_client.remove_pending_request(future)
            except Exception as exc:
                self.get_logger().warning(f"Could not remove obsolete motion request: {exc}")

    def expire_motion_check(self):
        if (self._motion_future is not None and
                time.monotonic() - self._motion_sent_at >= self.MOTION_CHECK_TIMEOUT):
            self.invalidate_motion_check()

    def send_printer_motion_check_request_callback(self, start_time=1):
        if not self.session_active or self._last_stall_at is None:
            return False
        if not self.printer_motion_client.service_is_ready():
            self.get_logger().warning("Printer motion service unavailable")
            return False
        request = PrinterMotion.Request()
        request.start_time = start_time
        try:
            future = self.printer_motion_client.call_async(request)
        except Exception as exc:
            self.get_logger().warning(f"Printer motion request failed: {exc}")
            return False
        self._motion_future = future
        self._motion_sent_at = time.monotonic()
        future.add_done_callback(self.handle_printer_motion_response)
        return True

    def handle_printer_motion_response(self, future):
        # Identity check prevents a late reply from satisfying a newer request.
        if future is not self._motion_future:
            return
        if (not self.session_active or self._last_stall_at is None
                or time.monotonic() - self._last_stall_at >= self.MOTION_CHECK_TIMEOUT
                or time.monotonic() - self._motion_sent_at >= self.MOTION_CHECK_TIMEOUT):
            self.invalidate_motion_check()
            return
        self._motion_future = None
        self._motion_sent_at = None
        try:
            response = future.result()
        except Exception as exc:
            self.get_logger().error(f"Printer motion service request failed: {exc}")
            self.fault_manager.reset_pending_printer_motion_check()
            return
        self.fault_manager.on_printer_motion_check_response(response.printer_is_moving)

    def reset_fault(self, request, response):
        self.invalidate_motion_check()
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
