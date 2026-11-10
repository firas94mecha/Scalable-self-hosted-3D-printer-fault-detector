from fault_detector_nodes.alarms import PCAlarm, TelegramAlarm
from .secrets_manager import SecretsManager
import copy


class AlarmManager:
    def __init__(self, registry,
                 alarm_settings,
                 reset_fault_callback=None,
                 publish_buzzer_state_msg=None,
                 secrets_path=None):

        self.device_to_printer = registry

        self.printer_active_alarm = dict()
        for printer_id in set(self.device_to_printer.values()):
            self.printer_active_alarm[printer_id] = {
                "spaghetti": False,
                "runout": False,
                "tangle": False,
                "stuck": False
            }

        self.alarm_acknowledged = {
            printer_id: False
            for printer_id in set(self.device_to_printer.values())
        }

        self.enabled_alarms = alarm_settings

        self.reset_fault_callback = reset_fault_callback
        self.publish_buzzer_state_msg = publish_buzzer_state_msg

        if any(settings["pc"] for settings in self.enabled_alarms.values()):
            self.pc_alarm = PCAlarm()
        else:
            self.pc_alarm = None

        if any(settings["telegram"] for settings in self.enabled_alarms.values()):
            if not secrets_path:
                raise ValueError("Telegram enabled but secrets_file is missing")
            telegram_credentials = SecretsManager(secrets_path).load()
            self.telegram_alarm = TelegramAlarm(
                acknowledgment_callback=self.acknowledge_from_telegram,
                reset_fault_callback=self.reset_fault_callback,
                token=telegram_credentials["token"],
                chat_id=telegram_credentials["chat_id"]
            )
        else:
            self.telegram_alarm = None

    def get_fault_event_msg(self, frame_id, device_id, fault_type, active, printer_id):
        if active:
            self.printer_active_alarm[printer_id][fault_type] = active
            self.alarm_acknowledged[printer_id] = False
            self.activate_alarm(device_id, fault_type, printer_id)
        else:
            if self.enabled_alarms[printer_id]["telegram"]:
                self.telegram_alarm.fault_reset_externally(printer_id, fault_type)
            self.deactivate_alarm(device_id, printer_id)

    def activate_alarm(self, device_id, fault_type, printer_id):
        if self.enabled_alarms[printer_id]["pc"]:
            self.pc_alarm.switch_on_alarm(device_id, fault_type, printer_id)

        if self.enabled_alarms[printer_id]["buzzer"]:
            self.publish_buzzer_state_msg("ON", printer_id)

        if self.enabled_alarms[printer_id]["telegram"]:
            self.telegram_alarm.switch_on_alarm(printer_id, fault_type)

    def deactivate_alarm(self, device_id, printer_id, acknowledged=False):
        if acknowledged and not any(self.printer_active_alarm[printer_id].values()):
            return False
        for x in self.printer_active_alarm[printer_id].keys():
            self.printer_active_alarm[printer_id][x] = False
        if self.enabled_alarms[printer_id]["pc"]:
            self.pc_alarm.switch_off_alarm(device_id, printer_id)
        if self.enabled_alarms[printer_id]["telegram"]:
            self.telegram_alarm.switch_off_alarm(printer_id)
        if self.enabled_alarms[printer_id]["buzzer"]:
            self.publish_buzzer_state_msg("OFF", printer_id)
        self.alarm_acknowledged[printer_id] = acknowledged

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

        return self.deactivate_alarm(device_id, printer_id, True)

    def get_alarm_status(self, printer_id):
        if printer_id not in self.printer_active_alarm:
            raise KeyError(f"Unknown printer: {printer_id}")

        return {
            "active_alarms": self.printer_active_alarm[printer_id].copy(),
            "acknowledged": self.alarm_acknowledged[printer_id]
        }

if __name__ == "__main__":
    manager = AlarmManager(
        registry={"printer-client-01": "printer01"},
        alarm_settings={
        "printer01": {
            "pc": False,
            "telegram": False,
            "buzzer": False
            }
        }
    )
    manager.get_fault_event_msg("1","printer-client-01", "runout",True, "printer01")
    print(manager.alarm_acknowledged["printer01"])
    manager.get_fault_event_msg("1", "printer-client-01", "ALL", False, "printer01")
    print(manager.alarm_acknowledged["printer01"])




