import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.node import Node
from fault_detector_interfaces.msg import FaultEvent, AlarmEnabled
from fault_detector_interfaces.srv import AcknowledgeFault, ResetFault, EspAlarmAcknowledge, GetAlarmStatus
from fault_detector_nodes.management import AlarmManager
import json


class AlarmManagerNode(Node):
    def __init__(self):
        super().__init__("alarm_manager")

        self.declare_parameter("device_registry", "{}")
        self.declare_parameter("alarm_settings", "{}")
        self.declare_parameter("secrets_file", "")

        registry_json = self.get_parameter("device_registry").value
        alarm_settings = json.loads(self.get_parameter("alarm_settings").value)
        registry = json.loads(registry_json)
        self.device_to_printer = registry
        self.printer_to_device = {
            printer_id: device_id
            for device_id, printer_id in registry.items()
        }

        self.fault_subscriptions = dict()
        self.esp_alarm_acknowledge_servers = dict()
        self.fault_reset_clients = dict()
        self.alarm_publishers = dict()
        self.get_alarm_status_server = self.create_service(GetAlarmStatus,'get_alarm_status', self.get_alarm_status)
        self.acknowledge_alarm_server = self.create_service(AcknowledgeFault,"acknowledge_alarm",self.acknowledge_alarm_callback)
        alarm_qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,
                               depth=1,
                               reliability=ReliabilityPolicy.RELIABLE,
                               durability=DurabilityPolicy.TRANSIENT_LOCAL)
        for printer_id in set(self.device_to_printer.values()):
            self.fault_subscriptions[printer_id] = self.create_subscription(FaultEvent, f'/{printer_id}/fault/event',
                                                                            lambda msg, printer_id=printer_id: self.on_fault_event_receive_callback(msg, printer_id),
                                                                            10)

            self.esp_alarm_acknowledge_servers[printer_id] = self.create_service(EspAlarmAcknowledge,
                                                                                 f'/{printer_id}/esp/alarm/ack',
                                                                                 lambda request, response, printer_id=printer_id: self.acknowledge_fault(request, response, printer_id))
            self.fault_reset_clients[printer_id] = self.create_client(ResetFault, f'/{printer_id}/fault_reset')

            self.alarm_publishers[printer_id] = self.create_publisher(AlarmEnabled, f'/{printer_id}/alarm/enabled',
                                                                      alarm_qos)

        self.alarm_manager = AlarmManager(registry,
                                          alarm_settings=alarm_settings,
                                          reset_fault_callback=self.request_fault_reset,
                                          publish_buzzer_state_msg=self.publish_buzzer_state_msg,
                                          secrets_path=self.get_parameter("secrets_file").value)

    def on_fault_event_receive_callback(self, fault_msg, printer_id):
        frame_id = fault_msg.frame_id
        device_id = fault_msg.device_id
        fault_type = fault_msg.fault_type
        active = fault_msg.active
        self.alarm_manager.get_fault_event_msg(frame_id, device_id, fault_type, active, printer_id)

    def acknowledge_fault(self, request, response, printer_id):
        response.alarm_acknowledged = self.alarm_manager.deactivate_alarm(request.device_id, printer_id,
                                                                          acknowledged=True)
        # response.message = f"acknowledge printer's {request.device_id} fault"
        return response

    def request_fault_reset(self, printer_id):
        reset_request = ResetFault.Request()
        # reset_request.device_id = self.device_id
        # reset_request.fault_type = fault_type
        return self.fault_reset_clients[printer_id].call_async(reset_request)
        # future.add_done_callback(self.handle_fault_reset_response)

    # def handle_fault_reset_response(self, future):
    #     response = future.result()
    #     print(response.message)

    def publish_buzzer_state_msg(self, enable_alarm: str, printer_id):
        msg = AlarmEnabled()
        msg.alarm_enabled = enable_alarm
        self.alarm_publishers[printer_id].publish(msg)

    def get_alarm_status(self, request, response):
        printer_id = request.printer_id
        try:
            alarms_status = self.alarm_manager.get_alarm_status(printer_id)
        except KeyError:
            response.known = False
            return response
        response.known = True
        response.spaghetti_alarm_active = alarms_status["active_alarms"]["spaghetti"]
        response.runout_alarm_active = alarms_status["active_alarms"]["runout"]
        response.tangle_alarm_active = alarms_status["active_alarms"]["tangle"]
        response.stuck_alarm_active = alarms_status["active_alarms"]["stuck"]
        response.acknowledged = alarms_status["acknowledged"]
        return response

    def acknowledge_alarm_callback(self, request, response):
        printer_id = request.printer_id

        if printer_id not in self.printer_to_device:
            response.success = False
            response.message = f"Unknown printer: {printer_id}"
            return response

        device_id = self.printer_to_device[printer_id]

        acknowledged = self.alarm_manager.deactivate_alarm(
            device_id,
            printer_id,
            acknowledged=True
        )

        response.success = acknowledged

        if acknowledged:
            response.message = f"Alarms acknowledged for {printer_id}"
        else:
            response.message = f"No active alarms to acknowledge for {printer_id}"

        return response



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
