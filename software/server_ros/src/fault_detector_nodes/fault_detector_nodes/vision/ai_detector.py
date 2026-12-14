# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from ultralytics import YOLO
from pathlib import Path
import numpy as np
import cv2

class SpaghettiDetector:
    def __init__(self):
        self.model = YOLO(str(Path(__file__).parent / 'best.pt'))
        self.JPEG_START = b"\xFF\xD8"
        self.JPEG_END = b"\xFF\xD9"
        self.jpeg_valid = False
        self.result = {
            "detection_valid": False,
            "spaghetti_detected": None,
            "spaghetti_confidence": None
        }

    def check_jpg(self, image: bytes):

        if not (image.startswith(self.JPEG_START) or image.endswith(self.JPEG_END)):
            print("The image file is not JPG format!")
            self.jpeg_valid = False
            self.result["detection_valid"] = False
        else:
            print("The image file is JPG format!")
            self.jpeg_valid = True

    def predict(self, image_bytes: bytes):
        self.check_jpg(image_bytes)
        if self.jpeg_valid:
            jpeg_array =  np.frombuffer(image_bytes, dtype=np.uint8)
            image = cv2.imdecode(jpeg_array, cv2.IMREAD_COLOR)
            
            results = self.model.predict(image)
            spaghetti_confidence = results[0].probs.data[1]
            self.result['detection_valid'] = True
            self.result['spaghetti_confidence'] = spaghetti_confidence



if __name__ == "__main__":
    with open(Path(__file__).parent / "test.jpg", "rb") as image_:
        image_bytes = image_.read()
    detector = SpaghettiDetector()
    detector.predict(image_bytes)
    print(detector.result)
