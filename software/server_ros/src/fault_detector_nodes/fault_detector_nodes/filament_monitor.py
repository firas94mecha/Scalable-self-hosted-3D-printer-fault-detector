# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FilamentTelemetry, FilamentResult
from fault_detector_interfaces.srv import GetMonitoringStatus
from fault_detector_nodes.filament import FilamentDetector

class FilamentMonitorNode(Node):
    def __init__(self):
        super().__init__("filament_monitor")
        self.declare_parameter("filament_motion_timeout_ms", 15000)
        self.declare_parameter("preparation_timeout_ms", 600000)
        self.publisher = self.create_publisher(FilamentResult, 'filament/result', 10)
        self.subscription = self.create_subscription(FilamentTelemetry, 'filament/telemetry', self.listener_callback, 10)
        self.subscription

        self.filament_detector = FilamentDetector(
            filament_motion_timeout_ms=self.get_parameter("filament_motion_timeout_ms").value,
            preparation_timeout_ms=self.get_parameter("preparation_timeout_ms").value)
        self.session_id = 0
        self.session_active = False
        self.status_service = self.create_service(
            GetMonitoringStatus, "filament/status", self.get_protection_status)

    def get_protection_status(self, request, response):
        # Read on demand, even if no telemetry has arrived since Start.
        status = self.filament_detector.stuck_arming.status()
        response.active = self.session_active
        response.session_id = self.session_id
        response.stuck_detection_state = status["state"]
        response.stuck_telemetry_available = status["telemetry_available"]
        response.stuck_status_reason = status["reason"]
        response.preparation_timeout_reached = status["preparation_timeout_reached"]
        return response

    def listener_callback(self, msg):
        # A newer data frame can recover a missed Start marker. An End marker
        # retires its session even if no data was ever received.
        if msg.session_id == 0 or msg.session_id < self.session_id:
            return
        arming = self.filament_detector.stuck_arming
        if msg.session_id > self.session_id:
            if self.session_active:
                arming.end_session(self.session_id)
            self.session_id = msg.session_id
            self.session_active = msg.session_active
            if self.session_active:
                arming.start_session(self.session_id)
        elif not msg.session_active and msg.session_transition:
            if self.session_active:
                arming.end_session(self.session_id)
            self.session_active = False
        elif not self.session_active:
            return  # A delayed Start/data message cannot reopen an ended session.

        result = FilamentResult()
        result.session_id = self.session_id
        result.session_active = self.session_active
        result.session_transition = msg.session_transition
        if not msg.session_transition:
            if not self.session_active or not msg.session_active:
                return
            flags = self.filament_detector.get_session_filament_flags(
                self.session_id, msg.boot_id, msg.frame_id,
                msg.runout_sensor_activated,
                msg.filament_pulse_count if msg.filament_pulse_count_available else None,
                msg.filament_pulse_age_ms, msg.tangle_sensor_activated)
            if flags is None:
                return
            result.frame_id = msg.frame_id
            result.capture_uptime_ms = msg.capture_uptime_ms
            result.boot_id = msg.boot_id
            result.filament_pulse_count_available = msg.filament_pulse_count_available
            result.filament_pulse_count = msg.filament_pulse_count
            (result.filament_runout_flag_raised, result.filament_stuck_flag_raised,
             result.filament_tangle_flag_raised) = flags
        status = arming.status()
        result.stuck_detection_state = status["state"]
        result.stuck_telemetry_available = status["telemetry_available"]
        self.publisher.publish(result)

def main(args=None):
    rclpy.init(args=args)

    filament_monitor_node = FilamentMonitorNode()

    rclpy.spin(filament_monitor_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    filament_monitor_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
