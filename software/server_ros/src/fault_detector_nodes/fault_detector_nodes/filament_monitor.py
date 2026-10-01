import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FilamentTelemetry, FilamentResult
from fault_detector_nodes.filament import FilamentDetector

class FilamentMonitorNode(Node):
    def __init__(self):
        super().__init__("filament_monitor")
        self.publisher = self.create_publisher(FilamentResult, 'filament/result', 10)
        self.subscribtion = self.create_subscription(FilamentTelemetry, 'filament/telemetry', self.listener_callback, 10)
        self.subscribtion

        self.filament_detector = FilamentDetector()
        self.last_processed_frame = None
        
    def listener_callback(self, msg):
        frame_id = msg.frame_id
        capture_uptime_ms = msg.capture_uptime_ms
        
        if self.last_processed_frame == frame_id:
            return
        self.last_processed_frame = frame_id
        runout_state = msg.runout_state
        filament_pulse_age_ms = msg.filament_pulse_age_ms
        tangle_state = msg.tangle_state
        
        runout_detected, stuck_detected, tangle_detected = self.filament_detector.get_filament_status(runout_state, filament_pulse_age_ms, tangle_state)
        
        filament_result = FilamentResult()
        filament_result.frame_id = frame_id
        filament_result.capture_uptime_ms = capture_uptime_ms
        filament_result.filament_runout_detected = runout_detected
        filament_result.filament_stuck_detected = stuck_detected
        filament_result.filament_tangle_detected = tangle_detected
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
