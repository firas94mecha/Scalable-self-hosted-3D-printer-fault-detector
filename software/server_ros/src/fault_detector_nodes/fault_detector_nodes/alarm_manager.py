import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.node import Node
from fault_detector_interfaces.msg import FaultEvent, AlarmEnabled
from fault_detector_interfaces.srv import AcknowledgeFault, ResetFault, EspAlarmAcknowledge
from fault_detector_nodes.management import AlarmManager


class AlarmManagerNode(Node):
    def __init__(self):
        super().__init__("alarm_manager")

        self.fault_subscription = self.create_subscription(FaultEvent, 'fault/event', self.on_fault_event_receive_callback, 10)
        self.fault_subscription

        # self.user_acknowledge_fault_server = self.create_service(AcknowledgeFault, "alarm_reset",
        #                                                          self.acknowledge_fault)

        self.esp_alarm_acknowledge_server = self.create_service(EspAlarmAcknowledge, "esp_alarm_ack",
                                                                         self.acknowledge_fault)
        # self.fault_reset_client = self.create_client(ResetFault, "fault_reset")

        alarm_qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,
                               depth=1,
                               reliability=ReliabilityPolicy.RELIABLE,
                               durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.publisher = self.create_publisher(AlarmEnabled, 'alarm/enabled', alarm_qos)

        self.alarm_manager = AlarmManager( #reset_fault_callback=self.request_fault_reset,
                                          publish_buzzer_state_msg=self.publish_buzzer_state_msg)

    def on_fault_event_receive_callback(self, fault_msg):
        frame_id = fault_msg.frame_id
        device_id = fault_msg.device_id
        fault_type = fault_msg.fault_type
        active = fault_msg.active
        self.alarm_manager.get_fault_event_msg(frame_id, device_id, fault_type, active)

    def acknowledge_fault(self, request, response):
        response.alarm_acknowledged = self.alarm_manager.deactivate_alarm(request.device_id,)
        # response.message = f"acknowledge printer's {request.device_id} fault"
        return response
        

    # def request_fault_reset(self, fault_type):
    #     reset_request = ResetFault.Request()
    #     reset_request.device_id = self.device_id
    #     reset_request.fault_type = fault_type
    #     future = self.fault_reset_client.call_async(reset_request)
    #     future.add_done_callback(self.handle_fault_reset_response)

    # def handle_fault_reset_response(self, future):
    #     response = future.result()
    #     print(response.message)

    def publish_buzzer_state_msg(self, enable_alarm: str):
        msg = AlarmEnabled()
        msg.alarm_enabled = enable_alarm
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)

    alarm_manager_node = AlarmManagerNode()

    rclpy.spin(alarm_manager_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    alarm_manager_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
