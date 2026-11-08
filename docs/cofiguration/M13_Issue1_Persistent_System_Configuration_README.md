# M13 — Persistent System Configuration

**Status:** Completed and verified for the current two-client ROS 2 deployment.

## Overview

The fault detector now uses a versioned YAML configuration for the HTTP receiver, printer definitions, client registrations, detection thresholds, alarm channels, and printer-controller settings. A separate protected YAML file stores Telegram credentials.

The configuration boundary is intentional: **`launch.py` reads and validates the system configuration once at startup** and supplies each ROS 2 node only the parameters it needs. Nodes do not parse `config.yaml` and are not coupled to its YAML schema. Configuration changes currently require restarting the ROS 2 launch.

## Architecture

```text
config.yaml
   └─ ConfigManager ──> launch.py ──> ROS 2 parameters
                              ├─ global HTTP receiver
                              ├─ global alarm manager
                              └─ per-printer nodes (namespaced)

secrets.yaml ──> SecretsManager ──> shared TelegramAlarm
                             (via alarm manager)
```

One global HTTP receiver and one global alarm manager serve all registered clients. Each configured printer gets a vision detector, filament monitor, printer-motion detector, fault manager, and printer controller. The device registry maps each ESP32-CAM client to its printer; routing and alarm state remain printer-scoped.

## `config.yaml` schema (version 1)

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
      serial_port: "/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0"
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

The example uses two printers and two devices; those identifiers are **not hardcoded** in the launch logic. The `marlin` backend requires connection settings; the `mock` backend does not use them. Only one registered device may be assigned to a printer under schema v1.

**Networking:** `0.0.0.0` is a server *bind address*, not the address to enter on an ESP32-CAM. Devices must use a reachable server IP/hostname and the configured receiver port.

## Protected credentials

Keep credentials in a separate `secrets.yaml` file:

```yaml
telegram:
  bot_token: "REPLACE_WITH_BOT_TOKEN"
  chat_id: "REPLACE_WITH_CHAT_ID"
```

Use a local file with owner-only permissions:

```bash
chmod 600 /absolute/path/to/secrets.yaml
stat -c '%a' /absolute/path/to/secrets.yaml   # Expected: 600
```

`SecretsManager` validates nonempty Telegram credentials, reads protected files, and saves changes using a same-directory temporary file followed by atomic replacement. Loading rejects files accessible by group or other users. Telegram credentials are injected into the shared Telegram alarm and are **not supplied as ROS parameter values**. If Telegram is disabled for every printer, a secrets file is not required to start the alarm manager.

The repository must ignore real secrets files, for example:

```gitignore
**/secrets.yaml
```

Commit only an example file with placeholders (for example `secrets.example.yaml`). If real credentials were ever committed, rotate them; `.gitignore` cannot remove them from repository history.

## ConfigManager behavior

`ConfigManager` performs YAML parsing, duplicate-key rejection, schema validation, and deep-copy isolation. Its validation covers receiver address/port, printer and device IDs, Marlin/Mock backends, detection thresholds, per-printer Boolean alarm settings, and valid device-to-printer assignments.

```python
from fault_detector_nodes.management import ConfigManager

manager = ConfigManager("/absolute/path/to/config.yaml")
config = manager.load()
updated = manager.get_config()
# Edit updated, then explicitly persist after validation:
manager.save(updated)
```

A rejected `load()` does not overwrite the manager's previously valid in-memory state. `save()` validates first, writes and synchronizes a temporary file in the target directory, replaces the destination atomically, and attempts a directory `fsync`. As with any atomic replace implementation, a failure *after* the replace (for example, directory synchronization) does not guarantee that the previous on-disk file has been restored.

## Running on ROS 2 Jazzy

From `software/server_ros`:

```bash
colcon build --packages-select fault_detector_nodes --symlink-install
source install/setup.bash

ros2 launch fault_detector_nodes launch.py \
  config_file:=/absolute/path/to/config.yaml \
  secrets_file:=/absolute/path/to/secrets.yaml
```

If Telegram is disabled for all printers, the `secrets_file` path need not point to an existing file. Explicit paths are recommended because the current development launch defaults refer to a developer-machine directory; portable defaults belong to the later installation milestone.

Check effective settings at runtime:

```bash
ros2 param get /http_receiver port
ros2 param get /http_receiver device_registry
ros2 param get /alarm_manager alarm_settings
ros2 param get /printer01/fault_manager critical_spaghetti_confidence
ros2 param get /printer01/fault_manager device_id
ros2 param get /printer01/filament_monitor filament_motion_timeout_ms
```

## Verification

- **Automated:** 110 `ConfigManager` pytest cases passed, covering valid/invalid configurations, duplicate keys, deep-copy isolation, persistence, and simulated file-operation failures.
- **Runtime:** ROS 2 launch and per-node parameter delivery verified.
- **Multi-client:** Two ESP32-CAM clients tested concurrently; frames and fault events remained associated with their configured printers.
- **Alarms:** Per-printer alarm-channel behavior and Telegram fault notification, acknowledgment, and reset verified.
- **Persistence:** Configuration changes were retained across restarts.
- **Secrets:** Telegram-enabled startup, Telegram-disabled startup without credentials, `0600` permissions, and `.gitignore` behavior verified.

Run the configuration unit tests from the ROS package directory:

```bash
cd software/server_ros/src/fault_detector_nodes
python3 -m pytest -q test/test_config_manager.py
```

## Scope and next steps

This issue implements **startup-time persistent system configuration**. It does not implement live parameter updates, a configuration web UI, USB provisioning/NVS storage on ESP32-CAM, or portable installation. Those remain separate M13 tasks. A first-time installation with an empty device registry was not part of the reported two-client end-to-end test and should be checked during onboarding/UI integration.
