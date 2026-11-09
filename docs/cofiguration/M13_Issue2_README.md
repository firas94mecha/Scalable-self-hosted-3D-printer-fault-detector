# M13 — Issue #2: ESP32-CAM Provisioning & Persistent Configuration

**Status:** Completed — hardware-tested provisioning and NVS integration  
**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Platform:** AI-Thinker ESP32-CAM (Arduino framework)

## Objective

Allow an ESP32-CAM client to be configured and reconfigured **without editing source code or reflashing the firmware for each settings change**. The client stores its connection settings in non-volatile storage (NVS), restores them after power loss, and remains accessible over serial when no valid configuration is present.

This issue covers **configuration and provisioning**, not device authentication. Authentication and credential lifecycle management are deferred to a separate Security milestone; Wi-Fi reconnection improvements are tracked separately.

## Implemented functionality

- A `DeviceConfig` structure for Wi-Fi, server, device identity, and a reserved authentication-token field.
- JSON serialization/deserialization with `schema_version: 1` and configuration validation.
- Whole-configuration persistence through ESP32 `Preferences` (NVS namespace `faultdet`, key `cfg`).
- USB-to-serial commands for inspecting, editing, saving, and resetting configuration.
- Separate **pending** (editable RAM) and **active** (loaded at boot) configurations.
- Wi-Fi credentials, HTTP destination, and `X-Device-ID` loaded from NVS instead of hardcoded values.
- Safe unconfigured startup: skip Wi-Fi, camera, sensors, and HTTP initialization while retaining the serial provisioning interface.
- Restart-required activation after saving or resetting configuration.

## Firmware layout

```text
esp32-sensor-client/
├── esp32-sensor-client.ino     # Startup, Wi-Fi, HTTP, camera, sensors, main loop
├── device_config.h            # DeviceConfig and configuration API declarations
├── device_config.cpp          # Validation, JSON conversion, NVS operations
├── serial_provisioning.h      # Serial command handler declarations
├── serial_provisioning.cpp    # Serial command parsing and user feedback
├── board_config.h             # Camera model selection
└── camera_pins.h              # Camera GPIO definitions
```

`FRAME_ENDPOINT` remains a firmware constant (`/api/v1/frames`); the host and port come from NVS.

## Stored configuration

| Field | Purpose | Validation / behavior |
| --- | --- | --- |
| `wifi_ssid` | Wi-Fi network name | Required; serial `SET SSID` limits length to 1–32 characters |
| `wifi_password` | Wi-Fi credential | May be empty for an open network |
| `server_host` | Server IP address or hostname | Required |
| `server_port` | Server TCP port | Must be nonzero; serial input accepts 1–65535 |
| `device_id` | Identity sent in `X-Device-ID` | 1–64 characters; letters, digits, `_`, `-` |
| `auth_token` | Reserved device credential | Currently required for a valid configuration, **not yet used to authenticate HTTP requests** |

Example of the logical configuration structure (dummy values only):

```json
{
  "schema_version": 1,
  "wifi_ssid": "TestHotspot",
  "wifi_password": "TestPassword123",
  "server_host": "192.168.1.100",
  "server_port": 8080,
  "device_id": "printer-client-01",
  "auth_token": "TEST_TOKEN_NOT_FOR_PRODUCTION"
}
```

The JSON object is stored as **one NVS string**, rather than as six independently written keys. `loadDeviceConfig()` rejects missing, malformed, unsupported-schema, or invalid configuration. Deserialization validates a temporary structure before updating the caller's `DeviceConfig`.

`clearDeviceConfig()` removes only the `cfg` key, **not all device NVS data**.

## First-time provisioning

**Requirements:** ESP32 Arduino board support, ArduinoJson 7, and a serial connection to the ESP32-CAM (normally through a USB-to-UART adapter/programmer). Use **115200 baud** and **Newline** line endings.

1. Flash the firmware once. When NVS has no valid configuration, the client skips normal monitoring initialization and continues accepting serial commands.
2. Open a serial terminal (for example, Arduino Serial Monitor).
3. Enter the following commands, replacing all sample values with the intended device settings:

```text
PING
SET SSID TestHotspot
SET PASSWORD TestPassword123
SET SERVER 192.168.1.100 8080
SET DEVICE printer-client-01
SET TOKEN TEST_TOKEN_NOT_FOR_PRODUCTION
STATUS
SAVE
```

4. Confirm the `Configuration saved successfully.` response.
5. Restart the ESP32-CAM. The saved settings become active at startup.
6. Ensure the server's registered-device configuration contains the same device ID and maps it to the intended printer.
7. Verify that frames arrive at `/api/v1/frames` and appear under the correct printer's ROS 2 topics.

**Important:** `SET ...` modifies `pendingConfig` in RAM; it does not write NVS. `SAVE` validates and persists the complete structure. The running Wi-Fi/HTTP connections continue using `deviceConfig` until restart.

## Serial command reference

| Command | Behavior |
| --- | --- |
| `PING` | Respond with `PONG` |
| `HELP` | Print supported commands |
| `STATUS` | Show whether stored/pending configurations are valid, plus non-secret fields |
| `SET SSID <ssid>` | Change pending Wi-Fi SSID |
| `SET PASSWORD <password>` | Change pending Wi-Fi password |
| `CLEAR PASSWORD` | Set pending Wi-Fi password to empty (open networks) |
| `SET SERVER <host> <port>` | Change pending server host and port |
| `SET DEVICE <device_id>` | Change pending device ID |
| `SET TOKEN <token>` | Change pending token field (authentication not yet implemented) |
| `SAVE` | Validate and write complete pending configuration to NVS |
| `RESET CONFIRM` | Delete the stored `cfg` key and clear pending settings; restart to activate |

`STATUS` reports passwords and tokens only as **SET / NOT SET**; it does not print their values. Avoid recording real credentials in serial terminal logs or screenshots.

### Reconfiguring an existing device

With the firmware running, connect the serial interface, update the required fields, run `SAVE`, and restart. The rest of the stored settings are retained because `pendingConfig` is initialized from the active configuration on boot.

### Erasing a configuration

```text
RESET CONFIRM
```

Restart afterward. With no valid configuration in NVS, the device remains in an unconfigured, serial-accessible state. Run the provisioning commands again and restart after `SAVE` to resume monitoring.

## Runtime integration

At startup, firmware calls `loadDeviceConfig(deviceConfig)`. On success, `pendingConfig = deviceConfig`, and the firmware initializes Wi-Fi, its HTTP endpoint, camera, sensors, and buzzer. On failure, `setup()` returns early, and `loop()` continues servicing serial commands while skipping the normal monitoring path.

During normal operation, the client retains its existing **3-second frame-post interval**, sensor telemetry, `X-Device-ID` routing, camera capture, and alarm/buzzer handling. The receiving server is still responsible for associating a registered device ID with the correct printer namespace.

## Hardware verification

The following manual tests were reported as **PASS** during implementation:

| Test | Result |
| --- | --- |
| Save a complete configuration and read it back | PASS |
| Power-cycle ESP32-CAM and reload NVS configuration | PASS |
| Remove the stored configuration and confirm it is missing after reboot | PASS |
| Serial `PING`, `STATUS`, and `SET` commands | PASS |
| Update one field, `SAVE`, restart, and retain other fields | PASS |
| Load NVS Wi-Fi settings and connect successfully | PASS |
| Load NVS server host/port and continue sending frames | PASS |
| Load NVS device ID and verify registered/unregistered server behavior | PASS |
| Integrate provisioning into existing camera/sensor firmware | PASS |
| Reset, restart into unconfigured state, re-provision, and resume frames | PASS |

These are manual hardware results, **not automated tests or security certification**.

## Limitations and follow-up work

- **Device authentication — deferred to Security milestone.** The `auth_token` field is stored but not sent or verified. The server's current device-ID registry is not cryptographic authentication. Do not assume that a recognized device ID prevents impersonation.
- **Transport protection — deferred to Security milestone.** HTTP traffic is unencrypted; deploy only within the intended trusted-LAN environment until appropriate protection is added.
- **Wi-Fi reconnection improvements — deferred to a separate reliability issue.** Current firmware includes connection/retry behavior, but more efficient recovery and outage testing remain outside this issue.
- **Web-based USB provisioning — future M13 Web UI work.** The existing serial command protocol can serve as the interface beneath a graphical setup tool.
- **Legacy cleanup:** The old `saveWifiSSID()` / `loadWifiSSID()` helpers remain in the reviewed `device_config.cpp`; they are superseded by the complete-configuration API and can be removed separately.
- **Serial handling:** `readStringUntil('\n')` is currently used. A malformed or incomplete line may block until timeout; nonblocking parsing has deliberately not been added to this scope.

## Issue conclusion

**M13 Issue #2 is complete within the agreed provisioning scope.** The ESP32-CAM can be configured, updated, reset, and recovered through serial without changing the firmware source for each device. Persistent NVS settings are integrated into the production camera/sensor client, and the tested monitoring behavior is preserved. Authentication, transport security, Wi-Fi reconnection optimization, and the future graphical provisioning interface are tracked separately.
