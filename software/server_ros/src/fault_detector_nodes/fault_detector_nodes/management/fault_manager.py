# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import copy


class FaultManager:
    def __init__(self,
                 critical_spaghetti_confidence=0.8,
                 spaghetti_frame_buffer_size=5,
                 critical_spaghetti_count=3,
                 publish_fault_event_callback=None,
                 send_printer_motion_check_request_callback=None):

        self.spaghetti_frame_buffer = []
        self.critical_spaghetti_confidence = critical_spaghetti_confidence
        self.spaghetti_frame_buffer_size = spaghetti_frame_buffer_size
        self.critical_spaghetti_count = critical_spaghetti_count
        self.printer_motion_check_pending = False

        self.publish_fault_event_callback = publish_fault_event_callback
        self.send_printer_motion_check_request_callback = send_printer_motion_check_request_callback

        self.fault_state = {
            "spaghetti": False,
            "runout": False,
            "tangle": False,
            "stuck": False,
        }

        self.active_faults = {
            "spaghetti": False,
            "runout": False,
            "tangle": False,
            "stuck": False
        }

    def check_vision_results(self, spaghetti_confidence):
        if spaghetti_confidence >= self.critical_spaghetti_confidence:
            spaghetti_detected = True
        else:
            spaghetti_detected = False

        self.spaghetti_frame_buffer.insert(0, spaghetti_detected)

        if len(self.spaghetti_frame_buffer) > self.spaghetti_frame_buffer_size:
            self.spaghetti_frame_buffer.pop()

        if sum(self.spaghetti_frame_buffer) >= self.critical_spaghetti_count:
            self.react_to_detected_fault("spaghetti")

    def check_filament_results(self, filament_runout_detected, filament_tangle_detected, filament_stuck_detected,
                               capture_uptime_ms):
        if filament_runout_detected:
            self.react_to_detected_fault("runout")

        if filament_tangle_detected:
            self.react_to_detected_fault("tangle")

        if filament_stuck_detected and not self.active_faults["stuck"] and not self.printer_motion_check_pending:
            self.printer_motion_check_pending = self.send_printer_motion_check_request_callback()
            

    def react_to_detected_fault(self, fault: str):
        self.fault_state[fault] = True
        if not self.active_faults[fault]:
            self.active_faults[fault] = True
            self.publish_fault_event_callback(fault, self.active_faults[fault])

    def on_printer_motion_check_response(self, printer_is_printing):
        if not self.printer_motion_check_pending:
            return

        self.printer_motion_check_pending = False

        if printer_is_printing:
            self.react_to_detected_fault("stuck")

    def reset_active_fault_state(self):
        for key in self.active_faults:
            self.active_faults[key] = False
            self.fault_state[key] = False
        self.spaghetti_frame_buffer = []
        self.printer_motion_check_pending = False
        self.publish_fault_event_callback("ALL", False)

    def get_active_faults(self):
        return self.active_faults.copy()

    def reset_pending_printer_motion_check(self):
        self.printer_motion_check_pending = False


