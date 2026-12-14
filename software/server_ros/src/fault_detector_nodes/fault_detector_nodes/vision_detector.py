# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import rclpy
from rclpy.node import Node
from fault_detector_interfaces.msg import CompressedImage, VisionResult
from fault_detector_nodes.vision import SpaghettiDetector
from std_srvs.srv import Trigger


class VisionDetectorNode(Node):
    def __init__(self):
        super().__init__("vision_detector_node")
        self.publisher = self.create_publisher(VisionResult, 'vision/result', 10)
        self.subscription = self.create_subscription(CompressedImage, 'image/compressed', self.listener_callback, 10)
        self.subscription
        self.detector = SpaghettiDetector()
        self.last_processed_frame = None
        self.ready_service = self.create_service(Trigger, "vision/ready", self.ready)

    def ready(self, request, response):
        response.success = True
        return response

    def listener_callback(self, msg):
        frame_id = msg.frame_id
        capture_uptime_ms = msg.capture_uptime_ms
        frame_body = bytes(msg.frame_body)

        if self.last_processed_frame == frame_id:
            return

        self.last_processed_frame = frame_id
        self.detector.predict(frame_body)

        msg_to_send = VisionResult()
        msg_to_send.frame_id = frame_id
        msg_to_send.spaghetti_confidence = float(self.detector.result["spaghetti_confidence"])
        msg_to_send.detection_valid = self.detector.result["detection_valid"]

        self.publisher.publish(msg_to_send)


def main(args=None):
    rclpy.init(args=args)

    vision_detector_node = VisionDetectorNode()

    rclpy.spin(vision_detector_node)

    # Destroy the node explicitly
    # (optional - otherwise it will be done automatically
    # when the garbage collector destroys the node object)
    vision_detector_node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
