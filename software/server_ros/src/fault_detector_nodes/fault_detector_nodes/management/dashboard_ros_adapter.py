import rclpy
from rclpy.node import Node
import threading
from rclpy.executors import SingleThreadedExecutor
from fault_detector_interfaces.srv import GetClientStatus

class DashboardROSAdapter(Node):
    def __init__(self):
        super().__init__("dashboard_ros_adapter")
        self.client_status_client = self.create_client(GetClientStatus, '/get_client_status')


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
        if future is None:
            raise RuntimeError("Service is not ready")
        
        response = self.wait_for_response(self.client_status_client, future, timeout)
        
        return response


def main(args=None):
    rclpy.init(args=args)
    dashboard_ros_adapter = DashboardROSAdapter()
    ros_executor = SingleThreadedExecutor()
    ros_executor.add_node(dashboard_ros_adapter)
    thread = threading.Thread(target = ros_executor.spin)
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

if __name__=="__main__":
    main()