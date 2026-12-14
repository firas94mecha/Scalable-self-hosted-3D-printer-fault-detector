# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Load, validate and atomically save fault-detector schema-v2 configuration.

Device -> monitor is mandatory and one-to-one. A monitor's physical-printer
association is optional. This module manages saved configuration only; it does
not start/stop ROS nodes or apply changes to an already-running pipeline.
"""

from pathlib import Path
import copy
import math
import os
import re
import tempfile

import yaml


class UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise ValueError(
                    f"Duplicate YAML key {key!r} at line {key_node.start_mark.line + 1}"
                )
            keys.add(key)
        return super().construct_mapping(node, deep=deep)


class PrinterConfigurationConflict(ValueError):
    """The saved printer definition changed after the editor loaded it."""


class ConfigManager:
    # Device IDs are sent over HTTP; printer IDs are saved configuration labels.
    # Monitor IDs are also used as ROS 2 namespace components (no hyphens).
    ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}")
    MONITOR_ID_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = {}
        self.schema_version = 2
        self.config_top_fields = ("schema_version", "server", "devices", "monitors", "printers")
        self.default_config_values = {
            "critical_spaghetti_confidence": 0.8,
            "spaghetti_frame_buffer_size": 5,
            "critical_spaghetti_count": 3,
            "filament_motion_timeout_ms": 15000,
            "preparation_timeout_ms": 600000,
            "telegram": False,
            "buzzer": True,
            "pc": False
        }

    def load(self):
        with self.config_path.open("r", encoding="utf-8") as file:
            data = yaml.load(file, Loader=UniqueKeyLoader)
        self.validate(data)
        self.config = copy.deepcopy(data)
        return self.get_config()

    @staticmethod
    def _mapping(value, context):
        if not isinstance(value, dict):
            raise TypeError(f"{context} must be a dictionary")

    @staticmethod
    def _fields(value, context, *, required, allowed=None):
        """Reject missing or misspelled configuration keys with useful errors."""
        if allowed is None:
            allowed = required
        missing = set(required) - value.keys()
        if missing:
            raise ValueError(f"{context} missing field(s): {', '.join(sorted(missing))}")
        unexpected = value.keys() - set(allowed)
        if unexpected:
            raise ValueError(
                f"{context} has unsupported field(s): "
                + ", ".join(sorted(repr(key) for key in unexpected))
            )

    @classmethod
    def _identifier(cls, value, context, *, monitor=False):
        pattern = cls.MONITOR_ID_PATTERN if monitor else cls.ID_PATTERN
        if not isinstance(value, str) or pattern.fullmatch(value) is None:
            kind = "ROS namespace (letters, digits, underscores; starts with a letter)" if monitor else "identifier"
            raise ValueError(f"Invalid {context}: {value!r}; expected a valid {kind} (1-64 characters)")

    @staticmethod
    def _positive_integer(value, context):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{context} must be a positive integer")

    def _validate_receiver(self, server):
        self._mapping(server, "server")
        self._fields(server, "server", required={"receiver"})
        receiver = server["receiver"]
        self._mapping(receiver, "server.receiver")
        self._fields(receiver, "server.receiver", required={"host", "port"})
        host = receiver["host"]
        if not isinstance(host, str) or not host.strip():
            raise ValueError("server.receiver.host must be a non-empty string")
        port = receiver["port"]
        self._positive_integer(port, "server.receiver.port")
        if port > 65535:
            raise ValueError("server.receiver.port must not exceed 65535")

    def _validate_printers(self, printers):
        for printer_id, printer in printers.items():
            self._identifier(printer_id, "printer ID")
            context = f"printers.{printer_id}"
            self._mapping(printer, context)
            self._fields(printer, context, required={"backend"}, allowed={"backend", "connection"})
            backend = printer["backend"]
            if backend not in ("marlin", "mock", "none"):
                raise ValueError(f"{context}.backend must be 'marlin', 'mock' or 'none'")
            if backend == "marlin":
                if "connection" not in printer:
                    raise ValueError(f"{context} requires connection settings for Marlin")
                connection = printer["connection"]
                self._mapping(connection, f"{context}.connection")
                self._fields(
                    connection,
                    f"{context}.connection",
                    required={"serial_port", "baud_rate"},
                )
                serial_port = connection["serial_port"]
                if not isinstance(serial_port, str) or not serial_port.strip():
                    raise ValueError(f"{context}.connection.serial_port must be a non-empty string")
                self._positive_integer(connection["baud_rate"], f"{context}.connection.baud_rate")
            elif "connection" in printer:
                raise ValueError(f"{context} must not have connection settings for backend '{backend}'")

    def _validate_detection(self, detection, context):
        self._mapping(detection, context)
        self._fields(detection, context, required={"spaghetti", "filament"})
        spaghetti = detection["spaghetti"]
        context_sp = f"{context}.spaghetti"
        self._mapping(spaghetti, context_sp)
        self._fields(
            spaghetti,
            context_sp,
            required={
                "critical_spaghetti_confidence",
                "spaghetti_frame_buffer_size",
                "critical_spaghetti_count",
            },
        )
        confidence = spaghetti["critical_spaghetti_confidence"]
        if type(confidence) not in (int, float) or not math.isfinite(confidence) or not 0 < confidence <= 1:
            raise ValueError(f"{context_sp}.critical_spaghetti_confidence must be finite and in (0, 1]")
        buffer_size = spaghetti["spaghetti_frame_buffer_size"]
        self._positive_integer(buffer_size, f"{context_sp}.spaghetti_frame_buffer_size")
        critical_count = spaghetti["critical_spaghetti_count"]
        self._positive_integer(critical_count, f"{context_sp}.critical_spaghetti_count")
        if critical_count > buffer_size:
            raise ValueError(f"{context_sp}.critical_spaghetti_count must not exceed spaghetti_frame_buffer_size")

        filament = detection["filament"]
        context_filament = f"{context}.filament"
        self._mapping(filament, context_filament)
        self._fields(filament, context_filament, required={"filament_motion_timeout_ms"},
                     allowed={"filament_motion_timeout_ms", "preparation_timeout_ms"})
        self._positive_integer(
            filament["filament_motion_timeout_ms"],
            f"{context_filament}.filament_motion_timeout_ms",
        )
        if "preparation_timeout_ms" in filament:
            timeout = filament["preparation_timeout_ms"]
            self._positive_integer(timeout, f"{context_filament}.preparation_timeout_ms")
            if timeout > 86400000:
                raise ValueError(f"{context_filament}.preparation_timeout_ms must not exceed 86400000 (24 hours)")

    def _validate_alarms(self, alarms, context):
        self._mapping(alarms, context)
        self._fields(alarms, context, required={"telegram", "buzzer", "pc"})
        for alarm_type in ("telegram", "buzzer", "pc"):
            if type(alarms[alarm_type]) is not bool:
                raise TypeError(f"{context}.{alarm_type} must be a boolean")

    def _validate_monitors(self, monitors, printers):
        assigned_printers = set()
        for monitor_id, monitor in monitors.items():
            self._identifier(monitor_id, "monitor ID", monitor=True)
            context = f"monitors.{monitor_id}"
            self._mapping(monitor, context)
            self._fields(monitor, context, required={"printer_id", "detection", "alarms"})
            printer_id = monitor["printer_id"]
            if printer_id is not None:
                self._identifier(printer_id, f"{context}.printer_id")
                if printer_id not in printers:
                    raise ValueError(f"{context}.printer_id references unknown printer {printer_id!r}")
                if printer_id in assigned_printers:
                    raise ValueError(f"Printer {printer_id!r} is associated with more than one monitor")
                assigned_printers.add(printer_id)
            self._validate_detection(monitor["detection"], f"{context}.detection")
            self._validate_alarms(monitor["alarms"], f"{context}.alarms")

    def _validate_devices(self, devices, monitors):
        assigned_monitors = set()
        for device_id, device in devices.items():
            self._identifier(device_id, "device ID")
            context = f"devices.{device_id}"
            self._mapping(device, context)
            self._fields(device, context, required={"monitor_id"})
            monitor_id = device["monitor_id"]
            self._identifier(monitor_id, f"{context}.monitor_id", monitor=True)
            if monitor_id not in monitors:
                raise ValueError(f"{context}.monitor_id references unknown monitor {monitor_id!r}")
            if monitor_id in assigned_monitors:
                raise ValueError(f"Monitor {monitor_id!r} is assigned to more than one device")
            assigned_monitors.add(monitor_id)
        unassigned_monitors = set(monitors) - assigned_monitors
        if unassigned_monitors:
            raise ValueError(
                "Every monitor requires exactly one device; unassigned: "
                + ", ".join(sorted(unassigned_monitors))
            )

    def validate(self, config):
        self._mapping(config, "Configuration")
        self._fields(config, "Configuration", required=set(self.config_top_fields))
        if type(config["schema_version"]) is not int:
            raise TypeError("schema_version must be an integer")
        if config["schema_version"] != self.schema_version:
            raise ValueError(
                f"Configuration schema version {config['schema_version']!r} is unsupported; "
                f"expected {self.schema_version}"
            )
        for name in ("devices", "monitors", "printers"):
            self._mapping(config[name], name)
        self._validate_receiver(config["server"])
        self._validate_printers(config["printers"])
        self._validate_monitors(config["monitors"], config["printers"])
        self._validate_devices(config["devices"], config["monitors"])

    def save(self, config):
        self.validate(config)
        yaml_text = yaml.safe_dump(config, sort_keys=False)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", suffix=".tmp",
                delete=False, dir=self.config_path.parent,
            ) as file:
                temp_path = Path(file.name)
                file.write(yaml_text)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.config_path)
            self.config = copy.deepcopy(config)
            if hasattr(os, "O_DIRECTORY"):
                directory_fd = os.open(self.config_path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def get_config(self):
        return copy.deepcopy(self.config)

    def register_device(self, device_id):
        config = self.load()
        self._check_device_id(device_id, config)
        monitor_id, new_monitor = self._create_monitor(config)
        config["devices"][device_id] = {"monitor_id": monitor_id}
        config["monitors"][monitor_id] = new_monitor

        self.save(config)

        return config


    def _check_device_id(self, device_id, config):
        self._identifier(device_id, "Device ID")
        if device_id in config["devices"]:
            raise ValueError("Device already registered")


    def _create_monitor(self, config):
        monitors = config["monitors"]
        for i in range(len(monitors)+1):
            monitor_id = f"monitor{i+1:02d}"
            if monitor_id in monitors:
                continue
            else:
                break

        new_monitor = {
            "printer_id": None,
            "detection": {
                "spaghetti": {
                    "critical_spaghetti_confidence": self.default_config_values["critical_spaghetti_confidence"],
                    "spaghetti_frame_buffer_size": self.default_config_values["spaghetti_frame_buffer_size"],
                    "critical_spaghetti_count": self.default_config_values["critical_spaghetti_count"]
                },
                "filament": {
                    "filament_motion_timeout_ms": self.default_config_values["filament_motion_timeout_ms"],
                    "preparation_timeout_ms": self.default_config_values["preparation_timeout_ms"]
                }
            },
            "alarms": {
                "telegram": self.default_config_values["telegram"],
                "buzzer": self.default_config_values["buzzer"],
                "pc": self.default_config_values["pc"]
            } 
        }
        return monitor_id, new_monitor

    def associate_printer(self, monitor_id, printer_id):
        # Validate identifiers
        self._identifier(monitor_id, "Monitor ID", monitor=True)

        if printer_id is not None:
            self._identifier(printer_id, "Printer ID")

        config = self.load()

        # Check monitor existence
        if monitor_id not in config["monitors"]:
            raise KeyError(f"Monitor {monitor_id} does not exist")

        if printer_id is not None:
            # Check printer existence
            if printer_id not in config["printers"]:
                raise KeyError(f"Printer {printer_id} does not exist")

            # Check whether another monitor uses this printer
            for other_monitor_id, monitor in config["monitors"].items():
                if other_monitor_id != monitor_id and monitor["printer_id"] == printer_id:
                    raise ValueError("Printer already associated with another monitor")

        # Update configuration
        changed = config["monitors"][monitor_id]["printer_id"] != printer_id

        if changed:
            config["monitors"][monitor_id]["printer_id"] = printer_id
            self.save(config)

        return changed

    def register_printer(self, printer_id, printer_config):
        # Validate printer ID
        self._identifier(printer_id, "Printer ID")

        # Load the current configuration
        config = self.load()

        # Prevent duplicate registrations
        if printer_id in config["printers"]:
            raise ValueError("Printer already registered")

        # Validate printer configuration structure
        self._mapping(printer_config, "Printer configuration")

        # Register the printer
        config["printers"][printer_id] = copy.deepcopy(printer_config)

        # Validate the complete configuration and save atomically
        self.save(config)

        return copy.deepcopy(config["printers"][printer_id])

    def update_printer(self, printer_id, printer_config, *, expected):
        """Replace a saved printer definition, preserving its ID and association.

        Caller holds the same configuration lock as other configuration writes.
        The expected definition prevents overwriting a stale browser edit.
        No runtime printer or ROS operation is performed here.
        """
        self._identifier(printer_id, "Printer ID")
        config = self.load()
        if printer_id not in config["printers"]:
            raise KeyError(f"Printer {printer_id} does not exist")
        self._validate_printers({printer_id: expected})
        self._validate_printers({printer_id: printer_config})
        previous = config["printers"][printer_id]
        if previous != expected:
            raise PrinterConfigurationConflict("Saved printer settings changed. Reload before editing again.")
        if previous == printer_config:
            return False
        config["printers"][printer_id] = copy.deepcopy(printer_config)
        self.save(config)
        return True

    def delete_device(self, device_id):
        """
        Remove a registered device and its associated monitor.

        The caller must verify that monitoring has explicitly ended.
        This method changes saved configuration only.
        """
        self._identifier(device_id, "Device ID")

        config = self.load()

        if device_id not in config["devices"]:
            raise KeyError(f"Device {device_id} does not exist")

        monitor_id = config["devices"][device_id]["monitor_id"]
        printer_id = config["monitors"][monitor_id]["printer_id"]

        del config["devices"][device_id]
        del config["monitors"][monitor_id]

        self.save(config)

        return {
            "device_id": device_id,
            "monitor_id": monitor_id,
            "printer_id": printer_id
        }

    def delete_printer(self, printer_id):
        """
        Remove a printer definition only when no monitor uses it.
        """
        self._identifier(printer_id, "Printer ID")

        config = self.load()

        if printer_id not in config["printers"]:
            raise KeyError(f"Printer {printer_id} does not exist")

        associated_monitors = [
            monitor_id
            for monitor_id, monitor in config["monitors"].items()
            if monitor["printer_id"] == printer_id
        ]

        if associated_monitors:
            raise ValueError(
                f"Printer {printer_id} is associated with monitor(s): "
                + ", ".join(sorted(associated_monitors))
            )

        del config["printers"][printer_id]

        self.save(config)

        return {"printer_id": printer_id}

    def update_monitor_alarms(self, monitor_id, updates):
        # Validate monitor ID
        self._identifier(monitor_id, "Monitor ID", monitor=True)

        # Validate request structure
        if not isinstance(updates, dict):
            raise TypeError("Alarm updates must be a dictionary")

        if not updates:
            raise ValueError("At least one alarm setting is required")

        # Validate alarm settings
        allowed_settings = {"telegram", "buzzer", "pc"}

        unknown_settings = updates.keys() - allowed_settings

        if unknown_settings:
            raise ValueError(
                f"Unknown alarm settings: {', '.join(sorted(unknown_settings))}"
            )

        for alarm_type, value in updates.items():
            if type(value) is not bool:
                raise TypeError(f"{alarm_type} must be a boolean")

        # Load configuration
        config = self.load()

        if monitor_id not in config["monitors"]:
            raise KeyError(f"Monitor {monitor_id} does not exist")

        current_alarms = config["monitors"][monitor_id]["alarms"]

        # Check whether anything actually changed
        changed = any(
            current_alarms[key] != value
            for key, value in updates.items()
        )

        if changed:
            current_alarms.update(updates)
            self.save(config)

        return changed
    
    def update_monitor_detection(self, monitor_id, updates):
        # Validate monitor ID
        self._identifier(monitor_id, "Monitor ID", monitor=True)

        # Validate request structure
        self._mapping(updates, "Detection updates")

        if not updates:
            raise ValueError("At least one detection setting is required")

        allowed_fields = {
            "spaghetti": {
                "critical_spaghetti_confidence",
                "spaghetti_frame_buffer_size",
                "critical_spaghetti_count"
            },
            "filament": {
                "filament_motion_timeout_ms",
                "preparation_timeout_ms"
            }
        }

        # Reject unknown detection sections
        self._fields(
            updates,
            "Detection updates",
            required=set(),
            allowed=set(allowed_fields)
        )

        # Validate the structure of each supplied section
        for section, section_updates in updates.items():
            context = f"Detection updates.{section}"

            self._mapping(section_updates, context)

            if not section_updates:
                raise ValueError(f"{context} must not be empty")

            self._fields(
                section_updates,
                context,
                required=set(),
                allowed=allowed_fields[section]
            )

        # Load configuration
        config = self.load()

        if monitor_id not in config["monitors"]:
            raise KeyError(f"Monitor {monitor_id} does not exist")

        current_detection = config["monitors"][monitor_id]["detection"]

        # Work on a copy to preserve unspecified settings
        new_detection = copy.deepcopy(current_detection)

        # Apply partial updates
        for section, section_updates in updates.items():
            new_detection[section].update(section_updates)

        # Validate the complete resulting detection configuration
        self._validate_detection(
            new_detection,
            f"monitors.{monitor_id}.detection"
        )

        # Check whether anything changed
        changed = new_detection != current_detection

        if changed:
            config["monitors"][monitor_id]["detection"] = new_detection
            self.save(config)

        return changed

if __name__=="__main__":
    from tempfile import TemporaryDirectory
    from pathlib import Path

    with TemporaryDirectory() as temp_dir:
        test_manager = ConfigManager(Path(temp_dir) / "config.yaml")

        # Create a fresh test configuration
        test_manager.save({
            "schema_version": 2,
            "server": {
                "receiver": {
                    "host": "127.0.0.1",
                    "port": 8080
                }
            },
            "devices": {},
            "monitors": {},
            "printers": {
                "printer01": {"backend": "none"},
                "printer02": {"backend": "mock"}
            }
        })

        test_manager.register_printer(
            "printer03",
            {
                "backend": "marlin",
                "connection": {
                    "serial_port": "/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
                    "baud_rate": 250000
                }
            }
        )

        config = test_manager.load()

        assert config["printers"]["printer03"]["backend"] == "marlin"

        print("Printer registration passed!")
