from fault_detector_nodes.alarms import PCAlarm, BuzzerAlarm, TelegramAlarm


class AlarmManager:
    def __init__(self):

        self.active_alarms = {
            "spaghetti": False,
            "runout": False,
            "tangle": False,
            "stuck": False
        }

        self.enabled_alarms = {
            "telegram": False,
            "buzzer": False,
            "pc": False
        }

        if self.enabled_alarms["pc"]:
            self.pc_alarm = PCAlarm()
        else:
            self.pc_alarm = None

        if self.enabled_alarms["buzzer"]:
            self.buzzer_alarm = BuzzerAlarm()
        else:
            self.buzzer_alarm = None

        if self.enabled_alarms["telegram"]:
            self.telegram_alarm = TelegramAlarm()
        else:
            self.telegram_alarm = None

    def get_fault_event_msg(self, frame_id, device_id, fault_type, active):
        self.active_alarms[fault_type] = active
        if active:
            self.activate_alarm(device_id, fault_type)
        else:
            self.deactivate_alarm(device_id, fault_type)

    def activate_alarm(self, device_id, fault_type):
        if self.pc_alarm is not None:
            self.pc_alarm.activate_alarm(device_id, fault_type)
        if self.buzzer_alarm is not None:
            self.buzzer_alarm.activate_alarm(device_id, fault_type)
        if self.telegram_alarm is not None:
            self.telegram_alarm.activate_alarm(device_id, fault_type)

    def deactivate_alarm(self, device_id, fault_type):
        if self.pc_alarm is not None:
            self.pc_alarm.deactivate_alarm(device_id, fault_type)
        if self.buzzer_alarm is not None:
            self.buzzer_alarm.deactivate_alarm(device_id, fault_type)
        if self.telegram_alarm is not None:
            self.telegram_alarm.deactivate_alarm(device_id, fault_type)
