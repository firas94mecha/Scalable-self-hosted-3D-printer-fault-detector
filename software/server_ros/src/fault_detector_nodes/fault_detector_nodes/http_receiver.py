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
        self.image_publishers = dict()
        self.filament_publishers = dict()
        self.fault_subscriptions = dict()
        self.esp_alarm_acknowledge_clients = dict()
        alarm_qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,
                                       depth=1,
                                       reliability=ReliabilityPolicy.RELIABLE,
                                       durability=DurabilityPolicy.TRANSIENT_LOCAL)
        
        for printer_id in set(device_to_printer.values()):
            self.image_publishers[f"{printer_id}"] = self.create_publisher(CompressedImage, 
                                                                            f'/{printer_id}/image/compressed', 10)
            self.filament_publishers[f"{printer_id}"] = self.create_publisher(FilamentTelemetry, 
                                                                               f'/{printer_id}/filament/telemetry', 10)
            self.fault_subscriptions[f"{printer_id}"] = self.create_subscription(AlarmEnabled, 
                                                                                 f'/{printer_id}/alarm/enabled', 
                                                                                 lambda msg, printer_id=printer_id: self.alarm_callback(msg, printer_id), 
                                                                                 alarm_qos)
            self.esp_alarm_acknowledge_clients[f"{printer_id}"] = self.create_client(EspAlarmAcknowledge, 
                                                                                     f'/{printer_id}/esp/alarm/ack')
        

        self.receiver = HTTPReceiver(device_to_printer, self.on_frame_received)

    def on_frame_received(self, received_frame):
        printer_id = self.device_to_printer[received_frame.device_id]
        image = CompressedImage()
        image.frame_id = received_frame.frame_id
        image.capture_uptime_ms = received_frame.capture_uptime_ms
        image.frame_body = received_frame.image_bytes
        self.image_publishers[printer_id].publish(image)

        filament_telemetry = FilamentTelemetry()
        filament_telemetry.frame_id = received_frame.frame_id
        filament_telemetry.capture_uptime_ms = received_frame.capture_uptime_ms
        filament_telemetry.runout_sensor_activated = received_frame.runout_state
        filament_telemetry.filament_pulse_age_ms = received_frame.filament_pulse_age_ms
        filament_telemetry.tangle_sensor_activated = received_frame.tangle_state
        self.filament_publishers[printer_id].publish(filament_telemetry)
        if received_frame.alarm_acknowledged:
            self.request_alarm_acknowledge(received_frame.device_id)

    def request_alarm_acknowledge(self, device_id):
        printer_id = self.device_to_printer[device_id]
        ack_request = EspAlarmAcknowledge.Request()
        ack_request.device_id = device_id
        future = self.esp_alarm_acknowledge_clients[printer_id].call_async(ack_request)

    def alarm_callback(self, alarm_msg, printer_id):
        self.receiver.alarm_enabled[printer_id] = alarm_msg.alarm_enabled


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
