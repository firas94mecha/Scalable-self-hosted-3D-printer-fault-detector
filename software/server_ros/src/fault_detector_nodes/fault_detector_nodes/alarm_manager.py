import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.node import Node
from fault_detector_interfaces.msg import FaultEvent, AlarmEnabled
from fault_detector_interfaces.srv import AcknowledgeFault, ResetFault, EspAlarmAcknowledge, GetAlarmStatus
from std_srvs.srv import SetBool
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
        self.device_to_monitor = registry
        self.monitor_to_device = {
            monitor_id: device_id
            for device_id, monitor_id in registry.items()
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
        for monitor_id in set(self.device_to_monitor.values()):
            self.fault_subscriptions[monitor_id] = self.create_subscription(FaultEvent, f'/{monitor_id}/fault/event',
                                                                            lambda msg, monitor_id=monitor_id: self.on_fault_event_receive_callback(msg, monitor_id),
                                                                            10)

            self.esp_alarm_acknowledge_servers[monitor_id] = self.create_service(EspAlarmAcknowledge,
                                                                                 f'/{monitor_id}/esp/alarm/ack',
                                                                                 lambda request, response, monitor_id=monitor_id: self.acknowledge_fault(request, response, monitor_id))
            self.fault_reset_clients[monitor_id] = self.create_client(ResetFault, f'/{monitor_id}/fault_reset')

            self.alarm_publishers[monitor_id] = self.create_publisher(AlarmEnabled, f'/{monitor_id}/alarm/enabled',
                                                                      alarm_qos)

        self.alarm_manager = AlarmManager(registry,
                                          alarm_settings=alarm_settings,
                                          reset_fault_callback=self.request_fault_reset,
                                          publish_buzzer_state_msg=self.publish_buzzer_state_msg,
                                          secrets_path=self.get_parameter("secrets_file").value)

        self.monitoring_active = {
            monitor_id: False
            for monitor_id in self.monitor_to_device
        }

        self.monitoring_gate_servers = {}

        for monitor_id in self.monitor_to_device:
            self.monitoring_gate_servers[monitor_id] = self.create_service(
                SetBool,
                f"/{monitor_id}/alarm/monitoring_gate",
                lambda request, response, mid=monitor_id:
                self.set_monitoring_gate(request, response, mid)
            )

    def on_fault_event_receive_callback(self, fault_msg, monitor_id):
        if not self.monitoring_active[monitor_id]:
            return
        frame_id = fault_msg.frame_id
        device_id = fault_msg.device_id
        fault_type = fault_msg.fault_type
        active = fault_msg.active
        self.alarm_manager.get_fault_event_msg(frame_id, device_id, fault_type, active, monitor_id)

    def acknowledge_fault(self, request, response, monitor_id):
        response.alarm_acknowledged = self.alarm_manager.deactivate_alarm(request.device_id, monitor_id,
                                                                          acknowledged=True)
        # response.message = f"acknowledge monitor's {request.device_id} fault"
        return response

    def request_fault_reset(self, monitor_id):
        reset_request = ResetFault.Request()
        # reset_request.device_id = self.device_id
        # reset_request.fault_type = fault_type
        return self.fault_reset_clients[monitor_id].call_async(reset_request)
        # future.add_done_callback(self.handle_fault_reset_response)

    # def handle_fault_reset_response(self, future):
    #     response = future.result()
    #     print(response.message)

    def publish_buzzer_state_msg(self, enable_alarm: str, monitor_id):
        msg = AlarmEnabled()
        msg.alarm_enabled = enable_alarm
        self.alarm_publishers[monitor_id].publish(msg)

    def get_alarm_status(self, request, response):
        monitor_id = request.monitor_id
        try:
            alarms_status = self.alarm_manager.get_alarm_status(monitor_id)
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
        monitor_id = request.monitor_id

        if monitor_id not in self.monitor_to_device:
            response.success = False
            response.message = f"Unknown monitor: {monitor_id}"
            return response

        device_id = self.monitor_to_device[monitor_id]

        acknowledged = self.alarm_manager.deactivate_alarm(
            device_id,
            monitor_id,
            acknowledged=True
        )

        response.success = acknowledged

        if acknowledged:
            response.message = f"Alarms acknowledged for {monitor_id}"
        else:
            response.message = f"No active alarms to acknowledge for {monitor_id}"

        return response

    def set_monitoring_gate(self, request, response, monitor_id):

        if request.data:
            self.monitoring_active[monitor_id] = True
            response.success = True
            response.message = "Alarm monitoring enabled"
            return response

        # Block incoming fault events before clearing alarms.
        self.monitoring_active[monitor_id] = False

        try:
            self.alarm_manager.get_fault_event_msg(
                frame_id=0,
                device_id=self.monitor_to_device[monitor_id],
                fault_type="ALL",
                active=False,
                monitor_id=monitor_id
            )
        except Exception as exc:
            self.get_logger().error(
                f"Failed to clear alarms for {monitor_id}: {exc}"
            )
            response.success = False
            response.message = "Alarm cleanup failed"
            return response

        response.success = True
        response.message = "Alarm monitoring disabled and alarms cleared"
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
