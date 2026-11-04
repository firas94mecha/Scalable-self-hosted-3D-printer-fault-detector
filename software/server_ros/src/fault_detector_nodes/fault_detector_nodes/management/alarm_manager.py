from fault_detector_nodes.alarms import PCAlarm, TelegramAlarm


class AlarmManager:
    def __init__(self, reset_fault_callback=None, 
                 publish_buzzer_state_msg=None): 

        self.active_alarms = {
            "spaghetti": False,
            "runout": False,
            "tangle": False,
            "stuck": False
        }

        self.enabled_alarms = {
            "telegram": False,
            "buzzer": True,
            "pc": True
        }

        self.reset_fault_callback = reset_fault_callback
        self.publish_buzzer_state_msg = publish_buzzer_state_msg

        if self.enabled_alarms["pc"]:
            self.pc_alarm = PCAlarm()
        else:
            self.pc_alarm = None


        if self.enabled_alarms["telegram"]:
            self.telegram_alarm = TelegramAlarm(acknowledgment_callback=self.deactivate_alarm,
                                                reset_fault_callback=self.reset_fault_callback)
        else:
            self.telegram_alarm = None

    def get_fault_event_msg(self, frame_id, device_id, fault_type, active):
        if active:
            self.active_alarms[fault_type] = active
            self.activate_alarm(device_id, fault_type)
        else:
            for key in self.active_alarms:
                self.active_alarms[key] = False
            if self.telegram_alarm is not None:    
                self.telegram_alarm.fault_reset_externally(device_id, fault_type)


    def activate_alarm(self, device_id, fault_type):
        if self.enabled_alarms["pc"]:
            self.pc_alarm.switch_on_alarm(device_id, fault_type)

        if self.enabled_alarms["buzzer"]:
            self.publish_buzzer_state_msg("ON")

        if self.enabled_alarms["telegram"]:
            self.telegram_alarm.switch_on_alarm(device_id, fault_type)

        
  

    def deactivate_alarm(self, device_id):
        for x in self.active_alarms.keys():
            self.active_alarms[x] = False
        if self.enabled_alarms["pc"]:
            self.pc_alarm.switch_off_alarm(device_id)
        if self.enabled_alarms["telegram"]:
            self.telegram_alarm.switch_off_alarm(device_id)
        if self.enabled_alarms["buzzer"]:
            self.publish_buzzer_state_msg("OFF")

        return True



