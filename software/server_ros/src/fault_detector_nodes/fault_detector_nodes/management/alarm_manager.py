from fault_detector_nodes.alarms import PCAlarm, BuzzerAlarm, TelegramAlarm


class AlarmManager:
    def __init__(self, reset_fault_callback=None):

        self.active_alarms = {
            "spaghetti": False,
            "runout": False,
            "tangle": False,
            "stuck": False
        }

        self.enabled_alarms = {
            "telegram": True,
            "buzzer": False,
            "pc": True
        }

        self.reset_fault_callback = reset_fault_callback

        if self.enabled_alarms["pc"]:
            self.pc_alarm = PCAlarm()
        else:
            self.pc_alarm = None

        if self.enabled_alarms["buzzer"]:
            self.buzzer_alarm = BuzzerAlarm()
        else:
            self.buzzer_alarm = None

        if self.enabled_alarms["telegram"]:
            self.telegram_alarm = TelegramAlarm(acknowledgment_callback=self.acknowledge_fault, 
                                                reset_fault_callback=self.reset_fault_callback)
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
            self.pc_alarm.switch_on_alarm(device_id, fault_type)
        if self.buzzer_alarm is not None:
            self.buzzer_alarm.switch_on_alarm(device_id, fault_type)
        if self.telegram_alarm is not None:
            self.telegram_alarm.switch_on_alarm(device_id, fault_type)

    def deactivate_alarm(self, device_id, fault_type):
        self.active_alarms[fault_type] = False
        if self.pc_alarm is not None:
            self.pc_alarm.switch_off_alarm(device_id, fault_type)
        if self.buzzer_alarm is not None:
            self.buzzer_alarm.switch_off_alarm(device_id, fault_type)
        # if self.telegram_alarm is not None:
        #     self.telegram_alarm.switch_off_alarm(device_id, fault_type)

    def acknowledge_fault(self, device_id:str, fault_type:str):
        self.deactivate_alarm(device_id, fault_type)
        return True


        
