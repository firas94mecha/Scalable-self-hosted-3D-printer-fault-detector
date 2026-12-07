# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from fault_detector_nodes.alarms import PCAlarm, TelegramAlarm
from .secrets_manager import SecretsManager
import copy


class AlarmManager:
    def __init__(self, registry,
                 alarm_settings,
                 reset_fault_callback=None,
                 publish_buzzer_state_msg=None,
                 secrets_path=None):

        self.device_to_monitor = registry

        self.monitor_active_alarm = dict()
        for monitor_id in set(self.device_to_monitor.values()):
            self.monitor_active_alarm[monitor_id] = {
                "spaghetti": False,
                "runout": False,
                "tangle": False,
                "stuck": False
            }

        self.alarm_acknowledged = {
            monitor_id: False
            for monitor_id in set(self.device_to_monitor.values())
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

    def get_fault_event_msg(self, frame_id, device_id, fault_type, active, monitor_id):
        if active:
            self.monitor_active_alarm[monitor_id][fault_type] = active
            self.alarm_acknowledged[monitor_id] = False
            self.activate_alarm(device_id, fault_type, monitor_id)
        else:
            if self.enabled_alarms[monitor_id]["telegram"]:
                self.telegram_alarm.fault_reset_externally(monitor_id, fault_type)
            self.deactivate_alarm(device_id, monitor_id)

    def activate_alarm(self, device_id, fault_type, monitor_id):
        if self.enabled_alarms[monitor_id]["pc"]:
            self.pc_alarm.switch_on_alarm(device_id, fault_type, monitor_id)

        if self.enabled_alarms[monitor_id]["buzzer"]:
            self.publish_buzzer_state_msg("ON", monitor_id)

        if self.enabled_alarms[monitor_id]["telegram"]:
            self.telegram_alarm.switch_on_alarm(monitor_id, fault_type)

    def deactivate_alarm(self, device_id, monitor_id, acknowledged=False):
        if acknowledged and not any(self.monitor_active_alarm[monitor_id].values()):
            return False
        for x in self.monitor_active_alarm[monitor_id].keys():
            self.monitor_active_alarm[monitor_id][x] = False
        if self.enabled_alarms[monitor_id]["pc"]:
            self.pc_alarm.switch_off_alarm(device_id, monitor_id)
        if self.enabled_alarms[monitor_id]["telegram"]:
            self.telegram_alarm.switch_off_alarm(monitor_id)
        if self.enabled_alarms[monitor_id]["buzzer"]:
            self.publish_buzzer_state_msg("OFF", monitor_id)
        self.alarm_acknowledged[monitor_id] = acknowledged

        return True

    def acknowledge_from_telegram(self, monitor_id):
        device_id = next(
            (
                device_id
                for device_id, assigned_monitor in self.device_to_monitor.items()
                if assigned_monitor == monitor_id
            ),
            None
        )

        if device_id is None:
            return False

        return self.deactivate_alarm(device_id, monitor_id, True)

    def get_alarm_status(self, monitor_id):
        if monitor_id not in self.monitor_active_alarm:
            raise KeyError(f"Unknown monitor: {monitor_id}")

        return {
            "active_alarms": self.monitor_active_alarm[monitor_id].copy(),
            "acknowledged": self.alarm_acknowledged[monitor_id]
        }

if __name__ == "__main__":
    manager = AlarmManager(
        registry={"monitor-client-01": "monitor01"},
        alarm_settings={
        "monitor01": {
            "pc": False,
            "telegram": False,
            "buzzer": False
            }
        }
    )
    manager.get_fault_event_msg("1","monitor-client-01", "runout",True, "monitor01")
    print(manager.alarm_acknowledged["monitor01"])
    manager.get_fault_event_msg("1", "monitor-client-01", "ALL", False, "monitor01")
    print(manager.alarm_acknowledged["monitor01"])




