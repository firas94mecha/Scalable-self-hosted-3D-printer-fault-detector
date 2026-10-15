import logging

class PCAlarm:
    def __init__(self):
        self.alarm_switched_on = False
        self.logger = logging.getLogger(__name__)

    def switch_on_alarm(self, device_id, fault_type):
        self.logger.warning("ATTENTION, a {} is detected in Printer {}".format(fault_type, device_id))
        self.alarm_switched_on = True

    def switch_off_alarm(self, device_id, fault_type):
        self.logger.warning("Warning, the {} alarm Printer {} is switched off!".format(fault_type, device_id))
        self.alarm_switched_on = False

