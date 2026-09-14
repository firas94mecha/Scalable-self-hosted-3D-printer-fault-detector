import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import VisionResult, FilamentResult, FaultEvent
from fault_detector_interfaces.srv import PrinterMotion

class FaultManagerNode(Node):
def __init__(self):
    super().__init__("fault_manager")
        self.publisher = self.create_publisher(FilamentResult, 'fault/event', 10)
        self.vision_subscribtion = self.create_subscription(VisionResult, 'vision/result', self.vision_fault_callback, 10)
        self.vision_subscribtion
        self.filament_subscribtion = self.create_subscription(FilamentResult, 'filament/result', self.filament_fault_callback, 10)
        self.filament_subscribtion
        self.printer_motion_client = self.create_client(PrinterMotion, 'printer_motion')
        self.printer_motion_check_request = PrinterMotion.Request()
        
        self.spaghetti_frame_buffer = []
        self.spaghetti_frame_buffer_size = 5
        self.critical_spaghetti_confidence = 0.8
        self.critical_spaghetti_count = 3
        self.last_processed_vision_frame = None
        
        self.fault_state = {
            'spaghetti_detected': False,
            'runout_detected': False,
            'tangle_detected': False,
            'stuck_detected': False,
        }
        
    def vision_fault_callback(self, vision_result_msg):
        frame_id = vision_result_msg.frame_id
        spaghetti_confidence = vision_result_msg.spaghetti_confidence
        detection_valid = vision_result_msg.detection_valid
        if self.last_processed_vision_frame == frame_id or not detection_valid:
            return
            
        self.last_processed_vision_frame = frame_id
        
        if spaghetti_confidence >= self.critical_spaghetti_confidence:
            spaghetti_detected = True
        else:
            spaghetti_detected = False
        self.images_buffer.insert(0, spaghetti_detected)
        
        if len(self.spaghetti_frame_buffer) > self.spaghetti_frame_buffer_size:
            self.spaghetti_frame_buffer.pop()
        
        if sum(self.spaghetti_frame_buffer) >= self.critical_spaghetti_count:
            self.fault_state['spaghetti_detected'] = True
            # call alarm service
            
        
    def filament_fault_callback(self, filament_result_msg):
        frame_id = filament_result_msg.frame_id
        capture_uptime_ms = filament_result_msg.capture_uptime_ms
        filament_runout_detected = filament_result_msg.filament_runout_detected
        filament_stuck_detected = filament_result_msg.filament_stuck_detected
        filament_tangle_detected = filament_result_msg.filament_tangle_detected
    
    def publish_fault_state(self):
    
    def printer_motion_check_request(self, start_time):
        self.printer_motion_check_request.start_time = start_time
        return self.printer_motion_client.call_async(self.printer_motion_check_request)
    

def main(args=None):
    rclpy.init(args=args)

    fault_manager_node = FaultManagerNode()

    rclpy.spin(fault_manager_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    fault_manager_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
