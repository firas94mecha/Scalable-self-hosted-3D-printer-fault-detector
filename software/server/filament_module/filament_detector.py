import cv2
import numpy

class filament_detector:
    def __init__(self, client_id: str):

        self.client_id = None

        self.is_runout_sensor_connected = True
        self.is_motion_sensor_connected = True
        # self.is_tangle_sensor_connected = True

        self.detect_runout_flag = True
        self.detect_motion_flag = True
        # self.detect_tangle_flag = True

        self.allowed_runout_states = ["unknown", "present", "absent"]
        self.allowed_motion_states = ["unknown", "moving", "stall"]

        self.filament_status = {
            "runout": "unknown",
            "motion": "unknown"
        }

        self.runout_detected = False
        self.stall_detected = False
        self.printer_is_printing = False
        # self.tangle_detected = False

    def get_filament_status(self, runout_state, motion_state):

        if self.is_runout_sensor_connected and self.detect_runout_flag:
            if runout_state in self.allowed_runout_states:
                self.filament_status["runout"] = runout_state
                if runout_state == "absent":
                    self.runout_detected = True
                    self.sound_filament_alarm()
            else:
                print("this runout state is unsupported!")

        if self.is_motion_sensor_connected and self.detect_motion_flag:
            if motion_state in self.allowed_motion_states:
                self.filament_status["motion"] = motion_state
                self.stall_detected = True
                self.check_head_motion()
            else:
                print("this motion state is unsupported!")

    def check_head_motion(self):
        pass

    def sound_filament_alarm(self):
        pass
        
