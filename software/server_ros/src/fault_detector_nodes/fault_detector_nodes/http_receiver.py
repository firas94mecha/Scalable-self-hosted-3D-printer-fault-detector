# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from fault_detector_interfaces.msg import CompressedImage, FilamentTelemetry, AlarmEnabled
from fault_detector_interfaces.srv import EspAlarmAcknowledge, GetClientStatus, GetMonitoringStatus, ResetFault
from std_srvs.srv import Trigger, SetBool
from fault_detector_nodes.receiver import HTTPReceiver
from fault_detector_nodes.management import DeviceCredentialManager
from fault_detector_nodes.http_server_lifecycle import run_supervised_http
import time
import json



class HTTPReceiverNode(Node):
    def __init__(self):
        super().__init__('http_receiver_node')

        self.declare_parameter("device_registry", "{}")
        self.declare_parameter("host", "")
        self.declare_parameter("port", 0)
        self.declare_parameter("device_credentials_file", "")

        registry_json = self.get_parameter("device_registry").value

        device_to_monitor = json.loads(registry_json)

        self.host = self.get_parameter("host").value
        self.port = self.get_parameter("port").value

        

        if not self.host or not self.port:
            raise ValueError("Missing HTTP receiver host or port")

        self.device_to_monitor = device_to_monitor

        self.image_publishers = dict()
        self.filament_publishers = dict()
        self.fault_subscriptions = dict()
        self.esp_alarm_acknowledge_clients = dict()
        self.monitoring_start_servers = dict()
        self.monitoring_start_confirmed_servers = dict()
        self.monitoring_status_servers = dict()
        self.monitoring_end_servers = dict()
        self.fault_reset_clients = dict()

        self.get_client_status_server = self.create_service(GetClientStatus,'get_client_status', self.get_client_status)

        alarm_qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,
                                       depth=1,
                                       reliability=ReliabilityPolicy.RELIABLE,
                                       durability=DurabilityPolicy.TRANSIENT_LOCAL)
        
        for monitor_id in set(device_to_monitor.values()):
            self.image_publishers[monitor_id] = self.create_publisher(CompressedImage, 
                                                                            f'/{monitor_id}/image/compressed', 10)
            self.filament_publishers[monitor_id] = self.create_publisher(FilamentTelemetry, 
                                                                               f'/{monitor_id}/filament/telemetry', 10)
            self.fault_subscriptions[monitor_id] = self.create_subscription(AlarmEnabled, 
                                                                                 f'/{monitor_id}/alarm/enabled', 
                                                                                 lambda msg, monitor_id=monitor_id: self.alarm_callback(msg, monitor_id), 
                                                                                 alarm_qos)
            self.esp_alarm_acknowledge_clients[monitor_id] = self.create_client(EspAlarmAcknowledge, 
                                                                                     f'/{monitor_id}/esp/alarm/ack')
            self.monitoring_start_servers[monitor_id] = self.create_service(
                Trigger,
                f"/{monitor_id}/monitoring/start",
                lambda request, response, mid=monitor_id: self.start_monitoring(request, response, mid)
            )

            # Separate explicit opt-in; the existing Trigger start remains guarded.
            self.monitoring_start_confirmed_servers[monitor_id] = self.create_service(
                Trigger,
                f"/{monitor_id}/monitoring/start_without_printer_control",
                lambda request, response, mid=monitor_id: self.start_monitoring(
                    request, response, mid, allow_without_printer_control=True)
            )

            self.monitoring_status_servers[monitor_id] = self.create_service(
                GetMonitoringStatus,
                f"/{monitor_id}/monitoring/status",
                lambda request, response, mid=monitor_id: self.get_monitoring_status(request, response, mid)
            )
            self.monitoring_end_servers[monitor_id] = self.create_service(
                Trigger,
                f"/{monitor_id}/monitoring/end",
                lambda request, response, mid=monitor_id: self.end_monitoring(request, response, mid)
            )
            self.fault_reset_clients[monitor_id] = self.create_client(
                ResetFault,
                f"/{monitor_id}/fault_reset"
            )
        
        device_credentials_file_path = self.get_parameter("device_credentials_file").value
        if not device_credentials_file_path:
            raise ValueError("Missing device credentials file path")
        
        credential_manager = DeviceCredentialManager(device_credentials_file_path)
        self.receiver = HTTPReceiver(
            device_to_monitor, self.on_frame_received, credential_manager=credential_manager,
            on_session_changed_callback=self.on_session_changed)
        self._end_reset_pending = {}

        self.declare_parameter("printer_monitors", "[]")

        self.printer_monitors = set(
            json.loads(self.get_parameter("printer_monitors").value)
        )

        monitor_ids = set(self.device_to_monitor.values())

        if not self.printer_monitors.issubset(monitor_ids):
            raise ValueError("Unknown monitor in printer_monitors")

        # Poll controller readiness without blocking the receiver executor.
        # A fresh positive reply is required for a normal (unconfirmed) start.
        self.printer_ready_clients = {
            mid: self.create_client(Trigger, f"/{mid}/printer/ready")
            for mid in self.printer_monitors
        }
        self._printer_ready_pending = {}
        self._printer_ready_at = {}
        self._printer_ready_timer = self.create_timer(0.5, self.poll_printer_readiness)

    PRINTER_READY_MAX_AGE = 3.0
    PRINTER_READY_REPLY_TIMEOUT = 2.0

    def poll_printer_readiness(self):
        now = time.monotonic()
        for mid, client in self.printer_ready_clients.items():
            pending = self._printer_ready_pending.get(mid)
            if pending is not None:
                future, sent_at = pending
                if future.done():
                    self._printer_ready_pending.pop(mid, None)
                    try:
                        if (now - sent_at <= self.PRINTER_READY_REPLY_TIMEOUT
                                and future.result().success):
                            self._printer_ready_at[mid] = sent_at
                        else:
                            self._printer_ready_at.pop(mid, None)
                    except Exception:
                        self._printer_ready_at.pop(mid, None)
                elif now - sent_at >= self.PRINTER_READY_REPLY_TIMEOUT:
                    self._printer_ready_pending.pop(mid, None)
                    self._printer_ready_at.pop(mid, None)
                    client.remove_pending_request(future)
                else:
                    continue
            if not client.service_is_ready():
                self._printer_ready_at.pop(mid, None)
                continue
            try:
                self._printer_ready_pending[mid] = (client.call_async(Trigger.Request()), now)
            except Exception:
                self._printer_ready_at.pop(mid, None)

    def printer_ready_to_start(self, monitor_id):
        if monitor_id not in self.printer_monitors:
            return True
        checked_at = self._printer_ready_at.get(monitor_id)
        return (checked_at is not None
                and self.printer_ready_clients[monitor_id].service_is_ready()
                and time.monotonic() - checked_at <= self.PRINTER_READY_MAX_AGE)



                    

    def on_session_changed(self, monitor_id, session_id, active):
        marker = FilamentTelemetry()
        marker.session_id = session_id
        marker.session_active = active
        marker.session_transition = True
        self.filament_publishers[monitor_id].publish(marker)

    def on_frame_received(self, received_frame):
        monitor_id = self.device_to_monitor[received_frame.device_id]
        image = CompressedImage()
        image.frame_id = received_frame.frame_id
        image.capture_uptime_ms = received_frame.capture_uptime_ms
        image.frame_body = received_frame.image_bytes
        self.image_publishers[monitor_id].publish(image)

        filament_telemetry = FilamentTelemetry()
        filament_telemetry.session_id = received_frame.session_id
        filament_telemetry.session_active = True
        filament_telemetry.session_transition = False
        filament_telemetry.frame_id = received_frame.frame_id
        filament_telemetry.boot_id = received_frame.boot_id
        filament_telemetry.filament_pulse_count_available = received_frame.filament_pulse_count is not None
        filament_telemetry.filament_pulse_count = (
            received_frame.filament_pulse_count
            if received_frame.filament_pulse_count is not None else 0
        )
        filament_telemetry.capture_uptime_ms = received_frame.capture_uptime_ms
        filament_telemetry.runout_sensor_activated = received_frame.runout_state
        filament_telemetry.filament_pulse_age_ms = received_frame.filament_pulse_age_ms
        filament_telemetry.tangle_sensor_activated = received_frame.tangle_state
        self.filament_publishers[monitor_id].publish(filament_telemetry)
        if received_frame.alarm_acknowledged:
            self.request_alarm_acknowledge(received_frame.device_id)

    def request_alarm_acknowledge(self, device_id):
        monitor_id = self.device_to_monitor[device_id]
        ack_request = EspAlarmAcknowledge.Request()
        ack_request.device_id = device_id
        future = self.esp_alarm_acknowledge_clients[monitor_id].call_async(ack_request)

    def alarm_callback(self, alarm_msg, monitor_id):
        self.receiver.alarm_enabled[monitor_id] = alarm_msg.alarm_enabled

    def get_client_status(self, request, response):
        device_id = request.device_id
        try:
            client_status = self.receiver.get_client_status(device_id)
        except KeyError:
            response.known = False
            response.status = "unknown"
            return response
        
        response.known = True
        response.status = client_status
        return response

    def start_monitoring(self, request, response, monitor_id, *, allow_without_printer_control=False):
        if monitor_id in self._end_reset_pending:
            response.success = False
            response.message = "Previous monitoring fault reset is pending; retry Start after it completes"
            return response
        printer_ready = self.printer_ready_to_start(monitor_id)
        if not printer_ready and not allow_without_printer_control:
            response.success = False
            response.message = "Printer control unavailable; confirm monitoring without printer control"
            return response
        changed = self.receiver.set_monitoring_state(monitor_id, True)

        response.success = True
        response.message = (
            f"Monitoring started for {monitor_id}"
            if changed
            else f"Monitoring already active for {monitor_id}"
        )
        if not printer_ready:
            response.message += ("; automatic printer control unavailable or unverified. "
                                 "Check the printer manually; never leave it unattended.")
            self.get_logger().warning(f"{monitor_id}: monitoring authorized without verified printer control")
        return response

    def get_monitoring_status(self, request, response, monitor_id):
        response.active, response.session_id = self.receiver.get_monitoring_session(monitor_id)
        return response

    def end_monitoring(self, request, response, monitor_id):

        # Stop accepting new frames immediately.
        changed = self.receiver.set_monitoring_state(monitor_id, False)

        # Never let an earlier End reset clear a later session.
        if monitor_id in self._end_reset_pending:
            response.success = True
            response.message = f"Monitoring stopped for {monitor_id}; fault reset pending"
            return response

        # Request fault reset.
        client = self.fault_reset_clients[monitor_id]

        if not client.service_is_ready():
            response.success = False
            response.message = (
                f"Monitoring stopped for {monitor_id}, "
                "but fault reset service is unavailable"
            )
            return response

        try:
            future = client.call_async(ResetFault.Request())
            self._end_reset_pending[monitor_id] = future

            future.add_done_callback(
                lambda future, mid=monitor_id:
                    self.handle_monitoring_reset_response(future, mid)
            )

        except Exception as exc:
            self.get_logger().error(
                f"Failed to request fault reset for {monitor_id}: {exc}"
            )

            response.success = False
            response.message = (
                f"Monitoring stopped for {monitor_id}, "
                "but fault reset request failed"
            )
            return response

        response.success = True

        response.message = (
            f"Monitoring stopped for {monitor_id}; fault reset requested"
            if changed
            else f"Monitoring already stopped for {monitor_id}; fault reset requested"
        )

        return response


    def handle_monitoring_reset_response(self, future, monitor_id):
        if self._end_reset_pending.get(monitor_id) is not future:
            return
        self._end_reset_pending.pop(monitor_id, None)

        try:
            result = future.result()

        except Exception as exc:
            self.get_logger().error(
                f"Fault reset failed for {monitor_id}: {exc}"
            )
            return

        if result.success:
            self.get_logger().info(
                f"Fault reset completed for {monitor_id}: {result.message}"
            )
        else:
            self.get_logger().error(
                f"Fault reset rejected for {monitor_id}: {result.message}"
            )

def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = HTTPReceiverNode()
        run_supervised_http(
            node.receiver.app, node.host, node.port,
            spin_once=lambda timeout: rclpy.spin_once(node, timeout_sec=timeout),
            is_running=rclpy.ok,
        )
    except (KeyboardInterrupt, ExternalShutdownException):
        # Normal ROS signal/context shutdown. The HTTP lifecycle has already
        # stopped accepting work and closed its resources before we get here.
        pass
    except Exception as exc:
        if node is not None:
            node.get_logger().error(
                f"HTTP receiver failed at {node.host}:{node.port}: {exc}"
            )
        raise
    finally:
        try:
            if node is not None:
                node.destroy_node()
        finally:
            rclpy.try_shutdown()


if __name__ == '__main__':
    main()
