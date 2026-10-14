import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import FaultEvent
from fault_detector_interfaces.srv import AcknowledgeFault
from fault_detector_nodes.management import AlarmManager


class AlarmManagerNode(Node):
    def __init__(self):
        super().__init__("alarm_manager")
        self.fault_subscription = self.create_subscription(FaultEvent, 'fault/event', self.alarm_callback, 10)
        self.fault_subscription

        self.user_acknowledge_fault_server = self.create_service(AcknowledgeFault, "alarm_reset", self.acknowledge_fault)
        self.alarm_manager = AlarmManager(self.acknowledge_fault)

    def alarm_callback(self, fault_msg):
        frame_id = fault_msg.frame_id
        device_id = fault_msg.device_id
        fault_type = fault_msg.fault_type
        active = fault_msg.active
        self.alarm_manager.get_fault_event_msg(frame_id, device_id, fault_type, active)

    def acknowledge_fault(self, request, response):
        self.alarm_manager.acknowledge_fault(request.fault_type)
        response.success = True
        response.message = "acknowledge {request.fault_type} fault"
        return response


