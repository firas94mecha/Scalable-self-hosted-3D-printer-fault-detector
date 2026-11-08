# M13 — Persistent System Configuration

**Status:** Configuration manager implemented and unit-tested; ROS 2 integration and protected secrets storage remain open.

## Purpose

This component replaces scattered configuration constants with a validated, versioned YAML representation of the fault-detector server, its printers, and registered ESP32-CAM clients. It provides a reusable Python `ConfigManager` independent of ROS 2 nodes.

## Configuration layout

The current schema (`schema_version: 1`) includes:

- `server.receiver`: HTTP bind host and TCP port.
- `printers`: printer backend, backend-specific connection details, detection thresholds and enabled alarm channels.
- `devices`: mapping from registered ESP32-CAM device IDs to printer IDs.

Example:

```yaml
schema_version: 1

server:
  receiver:
    host: "0.0.0.0"
    port: 5000

printers:
  printer01:
    backend: marlin
    connection:
      serial_port: /dev/serial/by-id/usb-1a86_USB_Serial-if00-port0
      baud_rate: 250000
    detection:
      spaghetti:
        critical_spaghetti_confidence: 0.8
        spaghetti_frame_buffer_size: 5
        critical_spaghetti_count: 3
      filament:
        filament_motion_timeout_ms: 15000
    alarms:
      telegram: true
      buzzer: true
      pc: false

  printer02:
    backend: mock
    detection:
      spaghetti:
        critical_spaghetti_confidence: 0.8
        spaghetti_frame_buffer_size: 5
        critical_spaghetti_count: 3
      filament:
        filament_motion_timeout_ms: 15000
    alarms:
      telegram: false
      buzzer: true
      pc: false

devices:
  printer-client-01:
    printer_id: printer01
  printer-client-02:
    printer_id: printer02
```

A printer may exist without a registered ESP32-CAM, and the device registry may be empty. A registered device must reference an existing printer; only one device may be associated with each printer in schema version 1.

**Note:** The receiver's `0.0.0.0` is a *bind address*, not an address to configure on the ESP32-CAM. Use a reachable server IP or hostname during device provisioning.

## Validation rules

`ConfigManager.validate()` checks:

- Required root sections and supported integer schema version (`1`).
- Receiver host (nonempty string) and port (integer in `1..65535`, excluding booleans).
- Printer/device IDs: `[A-Za-z0-9_-]{1,64}`.
- Supported printer backends: `marlin` and `mock`.
- Marlin serial port (nonempty string) and baud rate (positive integer); Mock printers must not have connection settings.
- Spaghetti confidence (finite number in `(0, 1]`), positive integer buffer/count values, and `critical_spaghetti_count <= spaghetti_frame_buffer_size`.
- Positive integer `filament_motion_timeout_ms` and per-printer Boolean alarm flags (`telegram`, `buzzer`, `pc`).
- Valid device-to-printer references and no duplicate printer assignments.

A `UniqueKeyLoader` based on PyYAML's `SafeLoader` rejects duplicate YAML mapping keys and reports the duplicate key and source line.

## Public interface

```python
from fault_detector_nodes.management import ConfigManager

manager = ConfigManager("/path/to/config.yaml")
config = manager.load()       # Parse, validate, then update in-memory state
snapshot = manager.get_config()  # Independent deep copy
manager.save(snapshot)        # Validate and persist an updated configuration
```

`load()` does not replace the previously valid in-memory configuration if parsing or validation fails. Both `load()` and `get_config()` return independent copies of internal state.

`save()` validates before modifying the file, writes the new YAML to a temporary file in the same directory, flushes and synchronizes it, then uses `os.replace()` for atomic replacement. It attempts to synchronize the parent directory for Linux durability, updates in-memory state using a deep copy, and cleans up leftover temporary files.

**Durability caveat:** If directory synchronization fails *after* replacement, the new file may already be visible, even though `save()` reports an error; a caller must not assume that such an error rolls back the file.

## Tests

Place the pytest suite at:

```text
software/server_ros/src/fault_detector_nodes/test/test_config_manager.py
```

Run it from the ROS 2 package directory with the package importable in your environment:

```bash
cd ~/Fault-Detector/software/server_ros/src/fault_detector_nodes
python3 -m pytest -q test/test_config_manager.py
```

The supplied corrected suite contains **110 passing tests**, verified in an isolated package copy. It checks successful loads, invalid schema and parameter combinations, device routing constraints, duplicate YAML keys, copy isolation, atomic saving, temporary-file cleanup and injected failures. Tests use temporary directories and do not write to the production configuration.

## Security and configuration ownership

`config.yaml` contains **non-secret** application settings. Telegram bot tokens, chat IDs and server-side device authentication credentials belong in separately protected server-side secrets storage; that component is **not yet implemented**. ESP32-CAM Wi-Fi credentials, device identity and server connection settings will be stored in device NVS as part of M13 provisioning. Do not commit real credentials to Git.

## Work remaining before closing the full issue

1. Make ROS launch create per-printer nodes from the validated configuration, instead of hardcoding `printer01` and `printer02`.
2. Pass the configured device registry to the global HTTP receiver and alarm manager, and propagate per-printer backend, detection and alarm settings to the correct components.
3. Implement and validate protected server-side secrets storage (or explicitly move it to another tracked issue), and run an end-to-end two-client smoke test.

Until these are verified, **the configuration manager is complete, but persistent system configuration is not fully integrated**. Changing printer topology should take effect on a controlled ROS restart, not as an unsupported hot reload.
