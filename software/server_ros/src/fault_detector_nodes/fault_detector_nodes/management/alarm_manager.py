from fault_detector_nodes.alarms import PCAlarm, TelegramAlarm


class AlarmManager:
    def __init__(self, registry,
                 reset_fault_callback=None, 
                 publish_buzzer_state_msg=None): 

        self.device_to_printer = registry

        self.printer_active_alarm = dict()
        for printer_id in set(self.device_to_printer.values()):
            self.printer_active_alarm[printer_id] = {
                                                    "spaghetti": False,
                                                    "runout": False,
                                                    "tangle": False,
                                                    "stuck": False
                                                    }
            
        self.enabled_alarms = {
            "telegram": True,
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
            self.telegram_alarm = TelegramAlarm(acknowledgment_callback=self.acknowledge_from_telegram,
                                                reset_fault_callback=self.reset_fault_callback)
        else:
            self.telegram_alarm = None

    def get_fault_event_msg(self, frame_id, device_id, fault_type, active, printer_id):
        if active:
            self.printer_active_alarm[printer_id][fault_type] = active
            self.activate_alarm(device_id, fault_type, printer_id)
        else:
            for key in self.printer_active_alarm[printer_id]:
                self.printer_active_alarm[printer_id][key] = False
            if self.telegram_alarm is not None:    
                self.telegram_alarm.fault_reset_externally(printer_id, fault_type)


    def activate_alarm(self, device_id, fault_type, printer_id):
        if self.enabled_alarms["pc"]:
            self.pc_alarm.switch_on_alarm(device_id, fault_type, printer_id)

        if self.enabled_alarms["buzzer"]:
            self.publish_buzzer_state_msg("ON", printer_id)

        if self.enabled_alarms["telegram"]:
            self.telegram_alarm.switch_on_alarm(printer_id, fault_type)

        
  

    def deactivate_alarm(self, device_id, printer_id):
        for x in self.printer_active_alarm[printer_id].keys():
            self.printer_active_alarm[printer_id][x] = False
        if self.enabled_alarms["pc"]:
            self.pc_alarm.switch_off_alarm(device_id, printer_id)
        if self.enabled_alarms["telegram"]:
            self.telegram_alarm.switch_off_alarm(printer_id)
        if self.enabled_alarms["buzzer"]:
            self.publish_buzzer_state_msg("OFF", printer_id)

        return True

    def acknowledge_from_telegram(self, printer_id):
        device_id = next(
            (
                device_id
                for device_id, assigned_printer in self.device_to_printer.items()
                if assigned_printer == printer_id
            ),
            None
        )

        if device_id is None:
            return False

        return self.deactivate_alarm(device_id, printer_id)



