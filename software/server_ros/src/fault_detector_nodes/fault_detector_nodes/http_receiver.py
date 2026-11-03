import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.node import Node
from fault_detector_interfaces.msg import CompressedImage, FilamentTelemetry, AlarmEnabled
from fault_detector_interfaces.srv import EspAlarmAcknowledge
from fault_detector_nodes.receiver import HTTPReceiver
from waitress import serve
import threading


class HTTPReceiverNode(Node):
    def __init__(self, device_to_printer):
        super().__init__('http_receiver_node')
        self.device_to_printer = device_to_printer
        self.image_publisher = self.create_publisher(CompressedImage, 'image/compressed', 10)
        self.filament_publisher = self.create_publisher(FilamentTelemetry, 'filament/telemetry', 10)

        alarm_qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,
                               depth=1,
                               reliability=ReliabilityPolicy.RELIABLE,
                               durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.fault_subscription = self.create_subscription(AlarmEnabled, 'alarm/enabled', self.alarm_callback,
                                                           alarm_qos)

        self.esp_alarm_acknowledge_client = self.create_client(EspAlarmAcknowledge, "esp_alarm_ack")

        self.receiver = HTTPReceiver(self.device_to_printer, self.on_frame_received)

    def on_frame_received(self, received_frame):
        image = CompressedImage()
        image.frame_id = received_frame.frame_id
        image.capture_uptime_ms = received_frame.capture_uptime_ms
        image.frame_body = received_frame.image_bytes
        self.image_publisher.publish(image)

        filament_telemetry = FilamentTelemetry()
        filament_telemetry.frame_id = received_frame.frame_id
        filament_telemetry.capture_uptime_ms = received_frame.capture_uptime_ms
        filament_telemetry.runout_sensor_activated = received_frame.runout_state
        filament_telemetry.filament_pulse_age_ms = received_frame.filament_pulse_age_ms
        filament_telemetry.tangle_sensor_activated = received_frame.tangle_state
        self.filament_publisher.publish(filament_telemetry)
        if received_frame.alarm_acknowledged:
            self.request_alarm_acknowledge()

    def request_alarm_acknowledge(self, device_id="1"):
        ack_request = EspAlarmAcknowledge.Request()
        ack_request.device_id = device_id
        future = self.esp_alarm_acknowledge_client.call_async(ack_request)

    def alarm_callback(self, alarm_msg):
        self.receiver.alarm_enabled = alarm_msg.alarm_enabled


def main(args=None):
    rclpy.init(args=args)
    device_to_printer = {
        "printer-client-01": "printer01",
        "printer-client-02": "printer02"
    }

    http_receiver_node = HTTPReceiverNode(device_to_printer)

    thread = threading.Thread(target=serve,
                              args=(http_receiver_node.receiver.app,),
                              kwargs={"host": "0.0.0.0", "port": 8080},
                              daemon=True)
    thread.start()

    rclpy.spin(http_receiver_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    http_receiver_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
