import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import VisionResult, FilamentResult, FaultEvent
from fault_detector_interfaces.srv import PrinterMotion
from fault_detector_nodes.vision import VisionResultInterpreter
from fault_detector_nodes.filament import FilamentResultInterpreter

class FaultManagerNode(Node):
    def __init__(self):
        super().__init__("fault_manager")
        
            self.device_id = "1" # for now
            
            self.publisher = self.create_publisher(FilamentResult, 'fault/event', 10)
            self.vision_subscribtion = self.create_subscription(VisionResult, 'vision/result', self.vision_fault_callback, 10)
            self.vision_subscribtion
            self.filament_subscribtion = self.create_subscription(FilamentResult, 'filament/result', self.filament_fault_callback, 10)
            self.filament_subscribtion
            self.printer_motion_client = self.create_client(PrinterMotion, 'printer_motion')
            self.printer_motion_check_request = PrinterMotion.Request()
            
            self.last_processed_vision_frame = None
            self.last_processed_filament_frame = None
            
            self.vision_result_interpreter = VisionResultInterpreter()
            self.filament_result_interpreter = FilamentResultInterpreter()
            
            self.fault_state = {
                'spaghetti_detected': False,
                'runout_detected': False,
                'tangle_detected': False,
                'stuck_detected': False,
            }
        
    def vision_fault_callback(self, vision_result_msg):
        frame_id = vision_result_msg.frame_id
        detection_valid = vision_result_msg.detection_valid
        if self.last_processed_vision_frame == frame_id or not detection_valid:
            return
        
        spaghetti_confidence = vision_result_msg.spaghetti_confidence    
        self.last_processed_vision_frame = frame_id
        
        self.fault_state['spaghetti_detected'] = self.vision_result_interpreter.check_vision_results(spaghetti_confidence)
        self.evaluate_fault()    
        
    def filament_fault_callback(self, filament_result_msg):
        frame_id = filament_result_msg.frame_id
        capture_uptime_ms = filament_result_msg.capture_uptime_ms
        if self.last_processed_filament_frame == frame_id:
            return
        
        filament_runout_detected = filament_result_msg.filament_runout_detected
        filament_stuck_detected = filament_result_msg.filament_stuck_detected
        filament_tangle_detected = filament_result_msg.filament_tangle_detected
        self.last_processed_filament_frame = frame_id
        
         r_detected, t_detected, s_detected = self.filament_result_interpreter.check_filament_results(filament_runout_detected,             
                                                                                                        filament_tangle_detected, 
                                                                                                        filament_stuck_detected, 
                                                                                                        capture_uptime_ms)
        self.fault_state['runout_detected'] = r_detected
        self.fault_state['tangle_detected'] = t_detected
        self.fault_state['stuck_detected'] = s_detected
        
        self.evaluate_fault()
        
    def evaluate_fault(self):
        if self.fault_state['spaghetti_detected']:
            self.handle_spaghetti_fault()
        elif self.fault_state['runout_detected']:
            self.handle_runout_fault()
        elif self.fault_state['tangle_detected']:
            self.handle_tangle_fault()
        elif self.fault_state['stuck_detected']:
            self.handle_stuck_fault()
            
    def handle_spaghetti_fault(self):
        msg = self.msg_constructor("spaghetti")
        self.publisher.publish(msg)
        
    def handle_runout_fault(self):
        msg = self.msg_constructor("runout")
        self.publisher.publish(msg)
        
    def handle_tangle_fault(self):
        msg = self.msg_constructor("tangle")
        self.publisher.publish(msg)
    def handle_stuck_fault(self):
        future = self.send_printer_motion_check_request(1)
        future.add_done_callback(self.handle_printer_motion_response)
            
        
    def msg_constructor(self, fault):
        msg = FaultEvent()
        msg.device_id = self.device_id
        msg.spaghetti_detected = False
        msg.runout_detected = False
        msg.tangle_detected = False
        msg.stuck_detected = False
        if fault == "spaghetti":
            msg.spaghetti_detected = True
        elif fault == "runout":
            msg.runout_detected = True
        elif fault == "tangle":
            msg.tangle_detected = True
        elif fault == "stuck":
            msg.stuck_detected = True
        return msg
        
    
    def send_printer_motion_check_request(self, start_time):
        self.printer_motion_check_request.start_time = start_time
        return self.printer_motion_client.call_async(self.printer_motion_check_request)
    def handle_printer_motion_response(self, future):
        response = future.Result()
        if response.printer_is_printing:
            msg = self.msg_constructor("stuck")
            self.publisher.publish(msg)
            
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
