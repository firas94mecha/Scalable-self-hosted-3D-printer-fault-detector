class VisionResultInterpreter():
    def __init__(self, critical_spaghetti_confidence = 0.8, spaghetti_frame_buffer_size=5, critical_spaghetti_count=3):
        self.spaghetti_frame_buffer = []
        self.critical_spaghetti_confidence = critical_spaghetti_confidence
        self.spaghetti_frame_buffer_size = spaghetti_frame_buffer_size
        self.critical_spaghetti_count = critical_spaghetti_count
        
    def check_vision_results(self, spaghetti_confidence):
        if spaghetti_confidence >= self.critical_spaghetti_confidence:
            spaghetti_detected = True
        else:
            spaghetti_detected = False
        self.spaghetti_frame_buffer.insert(0, spaghetti_detected)
        
        if len(self.spaghetti_frame_buffer) > self.spaghetti_frame_buffer_size:
            self.spaghetti_frame_buffer.pop()
        
        if sum(self.spaghetti_frame_buffer) >= self.critical_spaghetti_count:
            return True
        
        return False
