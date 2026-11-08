from pathlib import Path
import yaml
import re
import math
import tempfile
import os
import copy

class UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        keys = set()
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise ValueError(f"Duplicate YAML key {key} at line {key_node.start_mark.line + 1}")
            keys.add(key)

        return super().construct_mapping(node, deep=deep)

class ConfigManager:

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self.config = {}
        self.schema_version = 1

    def load(self):
        with self.config_path.open("r", encoding="utf-8") as file:
            data = yaml.load(file, Loader=UniqueKeyLoader)
            self.validate(data)
            
            self.config = copy.deepcopy(data)

        return self.get_config()




    def validate(self, config):
        # validate dictionary
        if not isinstance(config, dict):
            raise TypeError("Error interpreting YAML file, the result is not a python dictionary!")
        # validate not empty
        if not config:
            raise ValueError("Configuration file is empty")
        # validate right type
        if "schema_version" not in config or "printers" not in config or "devices" not in config or "server" not in config:
            raise ValueError("Configuration file is incorrctly built, wanted keys are not found!")
        # validate parameters types 
        if not isinstance(config["server"], dict) or not isinstance(config["printers"], dict) or not isinstance(config["devices"], dict) or type(config["schema_version"])is not int :
            raise TypeError("Configuration file is incorrctly built, wanted keys are not the right type!")
        #validate right version
        if config["schema_version"] != self.schema_version:
            raise ValueError("Virsion missmatch")

        if "receiver" not in config["server"]:
            raise ValueError(f"File is missing 'receiver' field.")
        receiver_config = config["server"]["receiver"]
        if not isinstance(receiver_config, dict):
            raise TypeError(f"Receiver field must be a dictionary")
        if "host" not in receiver_config:
            raise ValueError(f"Receiver is missing host field.")
        if "port" not in receiver_config:
            raise ValueError(f"Receiver is missing port field.")

        if not isinstance(receiver_config["host"], str):
            raise TypeError(f"Host must be string.")
        if not len(receiver_config["host"].strip()):
            raise ValueError(f"Host must be non-empty string.")
        if type(receiver_config["port"]) is not int:
            raise TypeError(f"Port must be an integer.")
        if receiver_config["port"] <= 0:
            raise ValueError(f"Port must be a positive non-zero integer.")
        if receiver_config["port"] > 65535:
            raise ValueError(f"Port must not exceed 65535.")
        
        
        for printer_id, printer_config in config["printers"].items():
            if not isinstance(printer_id, str):
                raise TypeError(f"{printer_id}. Printer ID must be a string")
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", printer_id):
                raise ValueError(f"Invalid printer ID: {printer_id!r}")
            if not isinstance(printer_config, dict):
                raise TypeError(f"Configuration file is incorrctly built, wanted keys are not the right type in {printer_id}.")
            if "backend" not in printer_config:
                raise ValueError(f"{printer_id} has no backend field.")
            if printer_config["backend"] not in ("marlin", "mock"):
                raise ValueError(f"Incorrect {printer_id} backend value")
            

            if printer_config["backend"] == "marlin":
                if "connection" not in printer_config:
                    raise ValueError(f"Marlin printer {printer_id} is missing 'connection' field.")
                connection_config = printer_config["connection"]
                if not isinstance(connection_config, dict):
                    raise TypeError(f"Connection field in Marlin printer {printer_id} must be a dictionary")
                if "serial_port" not in connection_config:
                    raise ValueError(f"Marlin printer {printer_id} is missing serial port field.")
                if "baud_rate" not in connection_config:
                    raise ValueError(f"Marlin printer {printer_id} is missing baud rate field.")
                if  not isinstance(connection_config["serial_port"], str):
                    raise TypeError(f"Marlin printer {printer_id} serial port must be string.")
                if  not len(connection_config["serial_port"].strip()):
                    raise ValueError(f"Marlin printer {printer_id} serial port must be non-empty string.")
                if  type(connection_config["baud_rate"]) is not int:
                    raise TypeError(f"Marlin printer {printer_id} baud rate must be an integer.")
                if  connection_config["baud_rate"] <= 0:
                    raise ValueError(f"Marlin printer {printer_id} baud rate must be a positive integer.")
            
            elif printer_config["backend"] == "mock":
                if "connection" in printer_config:
                    raise ValueError(f"Mock printer {printer_id} does not need to have 'connection' field.")

            if "detection" not in printer_config:
                raise ValueError(f"printer {printer_id} is missing 'detection' field.")
            
            detection_config = printer_config["detection"]
            if not isinstance(detection_config, dict):
                raise TypeError(f"The value of 'detection' field in printer {printer_id} must be a dictionary")
            if "spaghetti" not in detection_config:
                raise ValueError(f"Printer {printer_id} is missing 'spaghetti' field.")
            
            spaghetti_config = detection_config["spaghetti"]
            if not isinstance(spaghetti_config, dict):
                raise TypeError(f"The value of 'spaghetti' field in printer {printer_id} must be a dictionary")
            if "critical_spaghetti_confidence" not in spaghetti_config:
                raise ValueError(f"Printer {printer_id} is missing 'critical_spaghetti_confidence' field.")
            if type(spaghetti_config["critical_spaghetti_confidence"]) not in (int, float):
                raise TypeError(f"The value of 'critical_spaghetti_confidence' field in printer {printer_id} must be of float or integer types")
            if spaghetti_config["critical_spaghetti_confidence"] <= 0:
                raise ValueError(f"The value of 'critical_spaghetti_confidence' field in printer {printer_id} must be positive non-zero")
            if spaghetti_config["critical_spaghetti_confidence"] > 1:
                raise ValueError(f"The value of 'critical_spaghetti_confidence' field in printer {printer_id} must not be > 1")
            if not math.isfinite(spaghetti_config["critical_spaghetti_confidence"]):
                raise ValueError(f"The value of 'critical_spaghetti_confidence' field in printer {printer_id} must not be NaN not inf")

            if "spaghetti_frame_buffer_size" not in spaghetti_config:
                raise ValueError(f"Printer {printer_id} is missing 'spaghetti_frame_buffer_size' field.")
            if type(spaghetti_config["spaghetti_frame_buffer_size"]) is not int:
                raise TypeError(f"The value of 'spaghetti_frame_buffer_size' field in printer {printer_id} must be of integer type")
            if spaghetti_config["spaghetti_frame_buffer_size"] < 1:
                raise ValueError(f"The value of 'spaghetti_frame_buffer_size' field in printer {printer_id} must be > 1")
            
            if "critical_spaghetti_count" not in spaghetti_config:
                raise ValueError(f"Printer {printer_id} is missing 'critical_spaghetti_count' field.")
            if type(spaghetti_config["critical_spaghetti_count"]) is not int:
                raise TypeError(f"The value of 'critical_spaghetti_count' field in printer {printer_id} must be of integer type")
            if spaghetti_config["critical_spaghetti_count"] < 1:
                raise ValueError(f"The value of 'critical_spaghetti_count' field in printer {printer_id} must be > 1")
            if spaghetti_config["critical_spaghetti_count"] > spaghetti_config["spaghetti_frame_buffer_size"]:
                raise ValueError(f"The value of 'critical_spaghetti_count' field in printer {printer_id} must not be > 'spaghetti_frame_buffer_size'")
        
            if "filament" not in detection_config:
                raise ValueError(f"Printer {printer_id} is missing 'filament' field.")
                        
            filament_config = detection_config["filament"]
            if not isinstance(filament_config, dict):
                raise TypeError(f"The value of 'filament' field in printer {printer_id} must be a dictionary")
            if "filament_motion_timeout_ms" not in filament_config:
                raise ValueError(f"Printer {printer_id} is missing 'filament_motion_timeout_ms' field.")
            if type(filament_config["filament_motion_timeout_ms"]) is not int:
                raise TypeError(f"The value of 'filament_motion_timeout_ms' field in printer {printer_id} must be of integer type")
            if filament_config["filament_motion_timeout_ms"] <= 0:
                raise ValueError(f"The value of 'filament_motion_timeout_ms' field in printer {printer_id} must be positive non-zero")

            if "alarms" not in printer_config:
                raise ValueError(f"printer {printer_id} is missing 'alarms' field.")
            
            alarms_config = printer_config["alarms"]
            if not isinstance(alarms_config, dict):
                raise TypeError(f"The value of 'alarms' field in printer {printer_id} must be a dictionary")
            for alarm_type in ("telegram", "buzzer", "pc"):
                if alarm_type not in alarms_config:
                    raise ValueError(f"Printer {printer_id} is missing {alarm_type} field.")
                if type(alarms_config[alarm_type]) is not bool:
                    raise TypeError(f"The value of {alarm_type} field in printer {printer_id} must be of boolian type")

        assigned_printers = set()
        for device_id, device_config in config["devices"].items():
            if not isinstance(device_id, str):
                raise TypeError(f"{device_id}. Device ID must be a string")
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", device_id):
                raise ValueError(f"Invalid device ID: {device_id!r}")
            if not isinstance(device_config, dict):
                raise TypeError(f"The value of device {device_id} must be a dictionary")
            if not device_config:
                raise ValueError(f"{device_id} must not be an empty dictionary.")
            if "printer_id" not in device_config:
                raise ValueError(f"{device_id} has no 'printer_id' field.")
            if not isinstance(device_config["printer_id"], str):
                raise TypeError(f"Printr ID in {device_id} must be a string")
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", device_config["printer_id"]):
                raise ValueError(f"Invalid printer ID in device: {device_config["printer_id"]!r}")
            if device_config["printer_id"] not in config["printers"]:
                raise ValueError(f"Device {device_id!r} is assigned to unknown printer {device_config["printer_id"]!r}")
            if device_config["printer_id"] in assigned_printers:
                raise ValueError(f"Device {device_id} cannot be assigned to printer {device_config['printer_id']}:\
                                 printer is already assigned to another device.")
            assigned_printers.add(device_config["printer_id"])

            
    def save(self, config):
        self.validate(config)
        yaml_text = yaml.safe_dump(config, sort_keys=False)
        temp_path=None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".tmp", delete=False, dir=self.config_path.parent) as file:
                temp_path = Path(file.name)
                file.write(yaml_text)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.config_path)
            self.config= copy.deepcopy(config)
            directory_fd = os.open(self.config_path.parent,os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
         

    def get_config(self):
        return copy.deepcopy(self.config)


if __name__ == "__main__":
    yaml_text = """
    printers:
    printer01:
        backend: marlin

    printer01:
        backend: mock
    """

    data = yaml.load(yaml_text, Loader=UniqueKeyLoader)

    print(data)