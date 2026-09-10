import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import CompressedImage, FilamentTelemetry

class HTTPReceiver(Node):
    def __init__(self):
        super().__init__('http_publisher')
        self.image_publisher = self.create_publisher(CompressedImage, 'image/compressed', 10)
        self.filament_publisher = self.create_publisher(FilamentTelemetry, 'filament/telemetry', 10)
        
    def on_frame_received(self, received_frame):
        image = CompressedImage()
        image.frame_id = received_frame.frame_id
        image.capture_time_ms = received_frame.capture_uptime_ms
        image.frame_body = received_frame.image_bytes
        self.image_publisher.publish(image)
        
        filament_telemetry = FilamentTelemetry()
        filament_telemetry.frame_id = received_frame.frame_id
        filament_telemetry.capture_time_ms = received_frame.capture_uptime_ms
        filament_telemetry.runout_state = received_frame.runout_state
        filament_telemetry.motion_state = received_frame.motion_state
        filament_telemetry.tangle_state = received_frame.tangle_state
        self.filament_publisher.publish(filament_telemetry)
        
def main(args=None):
    rclpy.init(args=args)

    HTTP_receiver = HTTPReceiver()

    rclpy.spin(HTTP_receiver)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    minimal_publisher.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()



