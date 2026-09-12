import os
try:
    import cv2  # type: ignore
except Exception:  # noqa: BLE001
    cv2 = None

try:
    import numpy as np  # type: ignore
except Exception:  # noqa: BLE001
    np = None


class PrinterMotionDetector:
    def __init__(self):

        # self.client_id = client_id

        self.is_runout_sensor_connected = True
        self.is_motion_sensor_connected = True
        self.is_tangle_sensor_connected = True

        self.detect_runout_flag = True
        self.detect_motion_flag = True
        self.detect_tangle_flag = True

        self.allowed_runout_states = ["unknown", "present", "absent"]
        self.allowed_motion_states = ["unknown", "moving", "stall"]
        self.allowed_tangle_states = ["unknown", "normal", "tangle"]

        self.filament_status = {
            "runout": "unknown",
            "motion": "unknown",
            "tangle": "unknown",
        }

        self.runout_detected = False
        self.stall_detected = False
        self.tangle_detected = False
        self.printer_is_printing = False
        self.min_motion_distance = 3

        self.pixel_difference_threshold = 12 # How much must one pixel change before I consider it changed?
        self.changed_fraction_threshold = 0.1 # What fraction of the image must change before I call it motion?

        self.images_path = path_to_image_directory  # r"/home/test-user/Fault-Detector/software/server/receiver/captures"

   
