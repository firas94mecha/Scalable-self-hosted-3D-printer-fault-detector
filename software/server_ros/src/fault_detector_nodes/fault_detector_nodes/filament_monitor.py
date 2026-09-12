import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FilamentTelemetry, FilamentResult
from fault_detector_interfaces.srv import PrinterMotion
from fault_detector_nodes.filament import FilamentDetector

class FilamentMonitorNode(Node):
    def __init__(self):
        super().__init__("filament_monitor")
        self.publisher = create_publisher(FilamentResult, 'filament/result', 10)
        self.subscribtion = self.create_subscription(FilamentTelemetry, 'filament/telemetry', self.listener_callback, 10)
        self.subscribtion
        self.filament_detector = FilamentDetector()
        self.last_processed_frame = None
        
    def listener_callback(self, msg):
        
