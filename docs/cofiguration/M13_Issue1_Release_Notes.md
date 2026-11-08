# M13 — Issue #1: Persistent System Configuration

## Added

- Versioned, validated YAML configuration (`schema_version: 1`) for server receiver settings, printer backends, printer-specific detection and alarm settings, and device registration.
- Independent `ConfigManager` with duplicate-key detection, deep-copy isolation, and atomic persistence.
- Protected `SecretsManager` for Telegram credentials, with validation, owner-only file permissions, and atomic saving.
- Configuration-driven ROS 2 launch that creates the required namespaced nodes for each configured printer.
- Per-node ROS parameters for HTTP bind address/port, device mapping, printer backend/connection, fault thresholds, filament timeout, and alarm-channel selection.

## Changed

- Removed hardcoded printer/device assignments from launch and global-node startup paths.
- Replaced global alarm enable flags with per-printer channel settings while retaining shared Telegram and PC alarm backends.
- Injected Telegram credentials instead of importing token constants from a Python configuration module.
- Ensured printer-scoped fault events carry a string device ID from the configured registry.
- Reduced token exposure risk in Telegram HTTP error logging.

## Verified

- 110 ConfigManager pytest cases passed.
- ROS 2 launch and parameter inspection passed.
- Two ESP32-CAM clients: independent frame routing, fault isolation, and per-printer alarms passed.
- Configuration persistence across restarts passed.
- Telegram notification, acknowledgment, and reset passed.
- Telegram-disabled startup without a secrets file passed.
- `secrets.yaml` permission mode `0600` and Git ignore checks passed.

## Scope notes

Configuration changes take effect after restarting ROS 2; live reconfiguration is not included. ESP32-CAM provisioning, the web UI, and installation-independent defaults remain future M13 work.
