import logging

class PCAlarm:
    def __init__(self):
        self.alarm_switched_on = False
        self.pending_faults = []
        self.logger = logging.getLogger(__name__)

    def switch_on_alarm(self, device_id, fault_type, printer_id):
        self.logger.warning(f"ATTENTION, a {fault_type} is detected in Printer {device_id}")
        self.pending_faults.append(fault_type)
        self.alarm_switched_on = True

    def switch_off_alarm(self, device_id, printer_id):
        self.logger.warning(f"Warning, the {', '.join(self.pending_faults)} alarm(s) on Printer {device_id} is switched off!")
        self.pending_faults = []
        self.alarm_switched_on = False

