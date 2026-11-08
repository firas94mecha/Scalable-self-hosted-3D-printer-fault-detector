class FilamentDetector:
    def __init__(self, filament_motion_timeout_ms=15000):

        self.is_runout_sensor_connected = True
        self.is_motion_sensor_connected = True
        self.is_tangle_sensor_connected = True

        self.detect_runout_flag = True
        self.detect_motion_flag = True
        self.detect_tangle_flag = True

        self.allowed_runout_states = ["unknown", "present", "absent"]
        self.allowed_tangle_states = ["unknown", "normal", "tangle"]
        self.filament_motion_timeout_ms = filament_motion_timeout_ms

    def get_filament_flags(self, runout_state, filament_pulse_age_ms, tangle_state):

        if self.is_runout_sensor_connected and self.detect_runout_flag:
            if runout_state in self.allowed_runout_states:
                if runout_state == "absent":
                    runout_detected = True
                else:
                    runout_detected = False
            else:
                print("this runout state is unsupported!")

        if self.is_motion_sensor_connected and self.detect_motion_flag:
            if filament_pulse_age_ms >= self.filament_motion_timeout_ms:
                stall_detected = True
            else:
                stall_detected = False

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
    fill1 = FilamentDetector()
    # self.allowed_runout_states = ["unknown", "present", "absent"]
    fill1.get_filament_status("unknown", 0, "unknown")
