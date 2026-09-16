class FilamentDetector:
    def __init__(self):

        self.is_runout_sensor_connected = True
        self.is_motion_sensor_connected = True
        self.is_tangle_sensor_connected = True

        self.detect_runout_flag = True
        self.detect_motion_flag = True
        self.detect_tangle_flag = True

        self.allowed_runout_states = ["unknown", "present", "absent"]
        self.allowed_motion_states = ["unknown", "moving", "stall"]
        self.allowed_tangle_states = ["unknown", "normal", "tangle"]



    def get_filament_status(self, runout_state, motion_state, tangle_state):

        if self.is_runout_sensor_connected and self.detect_runout_flag:
            if runout_state in self.allowed_runout_states:
                if runout_state == "absent":
                    runout_detected = True
                else:
                    runout_detected = False
            else:
                print("this runout state is unsupported!")

        if self.is_motion_sensor_connected and self.detect_motion_flag:
            if motion_state in self.allowed_motion_states:
                if motion_state == "stall":
                    stall_detected = True
                else:
                    stall_detected = False
            else:
                print("this motion state is unsupported!")

        if self.is_tangle_sensor_connected and self.detect_tangle_flag:
            if tangle_state in self.allowed_tangle_states:
                if tangle_state == "tangle":
                    tangle_detected = True
                else:
                    tangle_detected = False
            else:
                print("this tangle state is unsupported!")
                
        return runout_detected, stall_detected, tangle_detected

    


if __name__ == "__main__":
    fill1 = filament_detector()
    # self.allowed_runout_states = ["unknown", "present", "absent"]
    # self.allowed_motion_states = ["unknown", "moving", "stall"]
    fill1.get_filament_status("unknown", "unknown", "unknown")
