class FilamentResultInterpreter():
    def __init__(self, check_motion_callback=None):
        self.check_motion_callback = check_motion_callback
        
    def check_filament_results(self, filament_runout_detected, filament_tangle_detected, filament_stuck_detected, capture_uptime_ms):
        runout_detected = False
        tangle_detected = False
        stuck_detected = False
        
        if filament_runout_detected:
            runout_detected = True
        if filament_tangle_detected:
            tangle_detected = True
        if filament_stuck_detected:
            stuck_detected = True
        
        return runout_detected, tangle_detected, stuck_detected
