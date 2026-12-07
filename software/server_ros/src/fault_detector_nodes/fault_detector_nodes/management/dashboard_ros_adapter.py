# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
import threading
from rclpy.executors import SingleThreadedExecutor
from fault_detector_interfaces.srv import (GetClientStatus, 
                                           GetActiveFaults, 
                                           GetAlarmStatus, 
                                           AcknowledgeFault, 
                                           GetPrinterStatus, 
                                           ResetFault, 
                                           ResumePrinting,
                                           GetMonitoringStatus)
from fault_detector_interfaces.msg import CompressedImage
from std_srvs.srv import Trigger
import time
import copy


class DashboardROSAdapter(Node):
    def __init__(self, monitor_ids):
        super().__init__("dashboard_ros_adapter")
        self.client_status_client = self.create_client(GetClientStatus, '/get_client_status')
        self.monitor_ids = monitor_ids
        self.image_subscriptions = dict()
        self.latest_images = dict()
        self.printer_status_clients = dict()
        self.fault_reset_clients = dict()
        self.resume_printer_clients = dict()
        image_qos = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.BEST_EFFORT,
            durability=DurabilityPolicy.VOLATILE
        )
        self.active_faults_clients = dict()
        self.monitoring_start_clients = dict()
        self.monitoring_start_confirmed_clients = dict()
        self.monitoring_end_clients = dict()
        self.monitoring_status_clients = dict()
        self.stuck_status_clients = dict()

        for monitor_id in monitor_ids:
            self.image_subscriptions[monitor_id] = self.create_subscription(
                CompressedImage,
                f'/{monitor_id}/image/compressed',
                lambda msg, monitor_id=monitor_id: self.on_image_receive_callback(msg, monitor_id),
                image_qos
            )
            self.active_faults_clients[monitor_id] = self.create_client(GetActiveFaults,
                                                                        f'/{monitor_id}/get_active_faults')
            self.latest_images[monitor_id] = {
                "frame_id": None,
                "capture_uptime_ms": None,
                "image_bytes": None,
                "received_at": None,
                "received_monotonic": None,
            }

            self.printer_status_clients[monitor_id] = self.create_client(
                GetPrinterStatus,
                f"/{monitor_id}/printer_status"
            )

            self.fault_reset_clients[monitor_id] = self.create_client(
                ResetFault, f"/{monitor_id}/fault_reset"
            )

            self.resume_printer_clients[monitor_id] = self.create_client(
                ResumePrinting, f"/{monitor_id}/resume_printer"
            )
            self.monitoring_start_clients[monitor_id] = self.create_client(
                Trigger,
                f"/{monitor_id}/monitoring/start"
            )

            self.monitoring_start_confirmed_clients[monitor_id] = self.create_client(
                Trigger,
                f"/{monitor_id}/monitoring/start_without_printer_control"
            )

            self.monitoring_end_clients[monitor_id] = self.create_client(
                Trigger,
                f"/{monitor_id}/monitoring/end"
            )

            self.monitoring_status_clients[monitor_id] = self.create_client(
                GetMonitoringStatus,
                f"/{monitor_id}/monitoring/status"
            )
            self.stuck_status_clients[monitor_id] = self.create_client(
                GetMonitoringStatus, f"/{monitor_id}/filament/status"
            )
        self.image_lock = threading.Lock()
        self.alarm_status_client = self.create_client(GetAlarmStatus, '/get_alarm_status')
        self.acknowledge_alarm_client = self.create_client(AcknowledgeFault, '/acknowledge_alarm')

    def request_client_status(self, device_id):
        if self.client_status_client.service_is_ready():
            request = GetClientStatus.Request()
            request.device_id = device_id
            future = self.client_status_client.call_async(request)
            return future

    def wait_for_response(self, client, future, timeout=2.0):
        event = threading.Event()
        future.add_done_callback(lambda future: event.set())
        completed = event.wait(timeout=timeout)
        if not completed:
            client.remove_pending_request(future)
            raise TimeoutError("Service request timed out")

        return future.result()

    def get_client_status(self, device_id, timeout=2.0):
        if not self.client_status_client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError("Client status service unavailable")

        future = self.request_client_status(device_id)
        response = self.wait_for_response(self.client_status_client, future, timeout)

        return response

    def get_active_faults(self, monitor_id, timeout=2.0):
        if monitor_id not in self.active_faults_clients:
            raise KeyError(f"Monitor {monitor_id} is not in active_faults_clients")
        client = self.active_faults_clients[monitor_id]
        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Fault status service for monitor {monitor_id} unavailable")

        request = GetActiveFaults.Request()
        future = client.call_async(request)
        response = self.wait_for_response(client, future, timeout)

        return response

    def on_image_receive_callback(self, msg, monitor_id):
        frame_id = msg.frame_id
        capture_uptime_ms = msg.capture_uptime_ms
        frame_body = bytes(msg.frame_body)
        received_at = time.time()
        received_monotonic = time.monotonic()
        with self.image_lock:
            self.latest_images[monitor_id] = {
                "frame_id": frame_id,
                "capture_uptime_ms": capture_uptime_ms,
                "image_bytes": frame_body,
                "received_at": received_at,
                "received_monotonic": received_monotonic,
            }
        self.get_logger().info(f"Image received for {monitor_id}, frame {msg.frame_id}")

    def get_latest_image(self, monitor_id):
        with self.image_lock:
            if monitor_id not in self.latest_images:
                raise KeyError(f"Monitor {monitor_id} is not registered")
            if self.latest_images[monitor_id]["image_bytes"] is not None:
                return self.latest_images[monitor_id].copy()

    def get_alarm_status(self, monitor_id, timeout=2.0):
        if monitor_id not in self.monitor_ids:
            raise KeyError(f"Monitor {monitor_id} is unknown")

        if not self.alarm_status_client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Alarm status service for monitor {monitor_id} is unavailable")

        request = GetAlarmStatus.Request()
        request.monitor_id = monitor_id
        future = self.alarm_status_client.call_async(request)
        response = self.wait_for_response(self.alarm_status_client, future, timeout)

        return response

    def acknowledge_alarm(self, monitor_id, timeout=2.0):
        if monitor_id not in self.monitor_ids:
            raise KeyError(f"Monitor {monitor_id} is unknown")

        if not self.acknowledge_alarm_client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Alarm acknowledgement service for monitor {monitor_id} is unavailable")

        request = AcknowledgeFault.Request()
        request.monitor_id = monitor_id
        future = self.acknowledge_alarm_client.call_async(request)
        response = self.wait_for_response(self.acknowledge_alarm_client, future, timeout)

        return response

    def get_printer_status(self, monitor_id, timeout=2.0):
        if monitor_id not in self.printer_status_clients:
            raise KeyError(f"Monitor {monitor_id} is unknown")

        client = self.printer_status_clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(
                f"Printer status service for monitor {monitor_id} is unavailable"
            )

        request = GetPrinterStatus.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    def reset_faults(self, monitor_id, timeout=2.0):
        if monitor_id not in self.fault_reset_clients:
            raise KeyError(f"Unknown monitor {monitor_id}")

        client = self.fault_reset_clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Fault reset service unavailable for {monitor_id}")

        request = ResetFault.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    def resume_printer(self, monitor_id, timeout=2.0):
        if monitor_id not in self.resume_printer_clients:
            raise KeyError(f"Unknown monitor {monitor_id}")

        client = self.resume_printer_clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Printer resume service unavailable for {monitor_id}")

        request = ResumePrinting.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    def start_monitoring(self, monitor_id, timeout=2.0, *, allow_without_printer_control=False):
        clients = (self.monitoring_start_confirmed_clients if allow_without_printer_control
                   else self.monitoring_start_clients)
        if monitor_id not in clients:
            raise KeyError(f"Unknown monitor {monitor_id}")

        client = clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Monitoring start service unavailable for {monitor_id}")

        request = Trigger.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    def end_monitoring(self, monitor_id, timeout=2.0):
        if monitor_id not in self.monitoring_end_clients:
            raise KeyError(f"Unknown monitor {monitor_id}")

        client = self.monitoring_end_clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Monitoring end service unavailable for {monitor_id}")

        request = Trigger.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    def get_stuck_detection_status(self, monitor_id, timeout=0.6):
        client = self.stuck_status_clients[monitor_id]
        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Filament status service unavailable for {monitor_id}")
        future = client.call_async(GetMonitoringStatus.Request())
        return self.wait_for_response(client, future, timeout)

    def get_monitoring_status(self, monitor_id, timeout=2.0):
        if monitor_id not in self.monitoring_status_clients:
            raise KeyError(f"Unknown monitor {monitor_id}")

        client = self.monitoring_status_clients[monitor_id]

        if not client.wait_for_service(timeout_sec=timeout):
            raise RuntimeError(f"Monitoring status service unavailable for {monitor_id}")

        request = GetMonitoringStatus.Request()
        future = client.call_async(request)

        return self.wait_for_response(client, future, timeout)

    

def main(args=None):
    rclpy.init(args=args)
    dashboard_ros_adapter = DashboardROSAdapter(["monitor01", "monitor02"])
    ros_executor = SingleThreadedExecutor()
    ros_executor.add_node(dashboard_ros_adapter)
    thread = threading.Thread(target=ros_executor.spin)
    thread.start()
    try:

        print("Waiting for HTTP Receiver service...")

        ready = dashboard_ros_adapter.client_status_client.wait_for_service(
            timeout_sec=2.0
        )

        print(f"Service available: {ready}")
        future = dashboard_ros_adapter.request_client_status("printer-client-01")
        if future is None:
            raise RuntimeError("Service is not ready")

        response = dashboard_ros_adapter.wait_for_response(dashboard_ros_adapter.client_status_client, future)
        print(response.known)
        print(response.status)
        input("ROS executor running. Press Enter to stop...\n")

    except Exception as exc:
        print(f"Service request failed: {exc}")
    finally:
        ros_executor.shutdown()
        thread.join()
        dashboard_ros_adapter.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
