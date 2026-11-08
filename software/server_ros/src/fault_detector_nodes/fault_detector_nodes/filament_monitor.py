import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FilamentTelemetry, FilamentResult
from fault_detector_nodes.filament import FilamentDetector

class FilamentMonitorNode(Node):
    def __init__(self):
        super().__init__("filament_monitor")
        self.declare_parameter("filament_motion_timeout_ms", 15000)
        self.publisher = self.create_publisher(FilamentResult, 'filament/result', 10)
        self.subscription = self.create_subscription(FilamentTelemetry, 'filament/telemetry', self.listener_callback, 10)
        self.subscription

        self.filament_detector = FilamentDetector(filament_motion_timeout_ms=self.get_parameter("filament_motion_timeout_ms").value)
        self.last_processed_frame = None
        
    def listener_callback(self, msg):
        frame_id = msg.frame_id
        capture_uptime_ms = msg.capture_uptime_ms
        
        if self.last_processed_frame == frame_id:
            return
        self.last_processed_frame = frame_id
        runout_sensor_state = msg.runout_sensor_activated
        filament_pulse_age_ms = msg.filament_pulse_age_ms
        tangle_sensor_state = msg.tangle_sensor_activated
        
        runout_flag, stuck_flag, tangle_flag = self.filament_detector.get_filament_flags(runout_sensor_state, filament_pulse_age_ms, tangle_sensor_state)
        
        filament_result = FilamentResult()
        filament_result.frame_id = frame_id
        filament_result.capture_uptime_ms = capture_uptime_ms
        filament_result.filament_runout_flag_raised = runout_flag
        filament_result.filament_stuck_flag_raised = stuck_flag
        filament_result.filament_tangle_flag_raised = tangle_flag
        self.publisher.publish(filament_result)
        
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
