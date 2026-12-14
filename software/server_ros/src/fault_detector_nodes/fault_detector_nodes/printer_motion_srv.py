# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import CompressedImage, FaultEvent
from fault_detector_interfaces.srv import PrinterMotion
from fault_detector_nodes.vision import PrinterMotionDetector

class PrinterMotionService(Node):
    def __init__(self):
        super().__init__("printer_motion_service")
        
        self.image_subscribtion = self.create_subscription(CompressedImage, 'image/compressed', self.listener_callback, 10)
        self.image_subscribtion
        self.fault_subscribtion = self.create_subscription(FaultEvent, 'fault/event', self.fault_event_callback, 10)
        self.fault_subscribtion
        self.srv = self.create_service(PrinterMotion, 'is_printer_moving', self.check_printer_motion_callback)
        self.printer_motion_detector = PrinterMotionDetector()
        self.last_processed_frame = None
    
    def listener_callback(self, msg):
        frame_id = msg.frame_id
        capture_uptime_ms = msg.capture_uptime_ms
        frame_body = bytes(msg.frame_body)
        
        if self.last_processed_frame == frame_id:
            return
        
        self.last_processed_frame = frame_id
        self.printer_motion_detector.update_buffer(frame_body)
        
            
    def check_printer_motion_callback(self, request, response):
        printer_is_moving = self.printer_motion_detector.check_printer_motion()
        response.printer_is_moving = bool(printer_is_moving)
        return response

    def fault_event_callback(self, msg):
        if not msg.active:
            self.printer_motion_detector.reset_image_buffer()
        
def main():
    rclpy.init()

    printer_motion_service = PrinterMotionService()

    rclpy.spin(printer_motion_service)

    rclpy.shutdown()


if __name__ == '__main__':
    main()

