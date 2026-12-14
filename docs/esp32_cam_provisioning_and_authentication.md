# ESP32-CAM provisioning and device authentication

Register and provision the detector through the local Web UI; there is no need to enter or copy its bearer token manually. The receiver uses authenticated but unencrypted HTTP. Deploy only on a trusted isolated LAN. Never forward the receiver to the internet.

## Requirements

Install the server and initialize the administrator. Flash the [pinned AI Thinker firmware](../software/sensor-client/README.md). Use a physically identified USB serial adapter (115200 baud, 3.3 V logic) and a reachable trusted 2.4 GHz network. The server creates credential state when needed; `secrets.yaml` is not mandatory unless the configured notification workflow requires it. Web UI and receiver must share the same private credential store.

## 1. Register and provision a new device

1. Sign in at `http://127.0.0.1:5000/login`. Open Configuration → **Run Quick Wizard**. Register a unique device ID (1–64 ASCII letters, numbers, underscores or hyphens). A monitor is created automatically.
2. In Step 2 connect the already flashed ESP32 in normal boot mode, with no other serial tool using the adapter. Refresh adapters, select the physically verified ESP32 port, confirm its identity and click **Check firmware and read status**.
3. Enter the Wi-Fi SSID/password and the receiver's reachable LAN host and port (default 8080). Use `ip -4 -br addr` to find the appropriate interface. Never enter localhost, a wildcard address or the management port as the receiver destination.
4. Save the settings. The server generates a per-device token and sends it over USB; the device stores Wi-Fi, host, ID and token in NVS and the server saves a hash. Approve identity replacement or credential rotation only when intended. The server and ESP32 writes are not a distributed atomic transaction; retry controlled reprovisioning after an uncertain result.
5. Power down, disconnect the programmer, then power the device from its normal supply. Continue to optional printer association and notifications; the wizard verifies backend shutdown before printer setup. Finish starts/applies the backend as needed and requires a fresh authenticated heartbeat. It does not start monitoring.
6. On Dashboard verify connectivity and explicitly start a monitoring session when safe. Confirm fresh imagery and telemetry. A heartbeat alone does not establish active detection.

See the [operation guide](m13-user-guide.md#3-quick-wizard--new-device-setup) for the full five-step workflow and [reserved USB adapter rules](m13-user-guide.md#reserved-usb-adapters). Do not bypass physical adapter identity or shutdown checks.

## 2. Reprovision, rotate or retire

For an existing registration, select **Reprovision over USB** on its Configuration card. Make printing safe and stop the backend (recommended); follow the same adapter checks. Explicitly approve replacement of an existing credential, save, then power cycle without the programming adapter and verify connectivity again. Successful rotation invalidates the previous token; the new token is not displayed. Replacing an existing device token alone does not require a ROS restart, but new or modified saved device definitions must be applied.

For retirement, use Configuration's removal workflow after verified backend stop: removing a device revokes its credential and removes its monitor; it preserves the printer definition. Deleting the server registration does not erase the ESP32's NVS. A device with lost NVS can be reprovisioned without deleting its registration. If exposure is suspected, restrict access to the affected service first and make printing safe; see [administrator security](../administrator-security.md). The ordinary UI does not expose separate Issue/Rotate/Revoke Token buttons. Authenticated compatibility APIs exist for advanced administration; do not use them as the normal provisioning flow.

## 3. Serial diagnostics (advanced)

Use a trusted local serial monitor at 115200 baud, newline termination. `PING` should return `PONG`; `HELP` lists commands and `STATUS` reports configuration status without revealing passwords or raw tokens. Close the serial monitor before Web UI provisioning. Do not enter real credentials into a terminal log or screenshot. The supported manual diagnostic commands do not replace the Web UI credential workflow. `RESET CONFIRM` clears saved ESP32 NVS configuration; it does not revoke the server token or unregister the device. Only use it when the device can be safely reprovisioned, then reboot.

## 4. HTTP and ROS verification (advanced)

The ESP32 polls `GET /api/v1/devices/<device_id>/monitoring`; accepted active-session JPEG uploads use `POST /api/v1/frames`. Device authentication uses the project-specific `X-Authorization: Bearer <device_token>` header, not `Authorization`. The frame upload includes `X-Device-ID`. See the [HTTP protocol](protocols/esp32-server-http.md) for the full contract. Do not manually transmit or expose live tokens for ordinary diagnostics.

From the server root, in a separate terminal, load the current environment before ROS CLI checks:

```bash
source software/server_ros/launcher/load_environment.sh
ros2 param get /http_receiver device_credentials_file
# Replace monitor_id with the actual monitor namespace (without angle brackets).
ros2 topic hz /monitor_id/image/compressed
ros2 topic echo /monitor_id/filament/telemetry --once
```

Run the topic checks separately while monitoring is active. The credential path is private; never print its contents. New data, not just topic existence, is required. For two clients verify distinct IDs, separate credentials and independent monitors.

## 5. Credential storage

The default private directory is `~/.config/fault-detector/`. Its `web.env` selects the actual paths; the receiver and Web UI must refer to the same restricted credential file. Server-side SHA-256 token hashes cannot be used to recover the raw token. The ESP32 stores the raw token and Wi-Fi configuration in NVS; physical extraction resistance is not guaranteed.

## 6. Multi-device operation

Repeat registration and provisioning for each device using distinct IDs and credentials. Do not clone NVS between detectors. Verify independent heartbeat, frame and alarm behavior in Dashboard; optional printer association is separate.

## 7. Troubleshooting

| Symptom | Check |
| --- | --- |
| Adapter unavailable | Physical identity, permissions, busy port, boot mode, 115200 baud; see the operation guide. |
| HTTP 401 | Registered ID, current token, correct header, applied registry, reboot after saving; reprovision rather than retrieving an old token. |
| HTTP 503 | Shared credential store path, ownership, permissions and validity; do not recreate or loosen the store blindly. |
| Transport error | Wi-Fi, supply, server IP, configured port, firewall, VPN and receiver health. |
| HTTP 409 on upload | Active session required; the session may also have changed during upload. |
| Connected without fresh camera data | Verify explicitly started monitoring, camera initialization and active device mapping. |
| Firmware save succeeded but server save failed | Repeat controlled reprovisioning with explicit replacement and verify fresh heartbeat. |

Default store permissions can be checked without reading values: `stat -c '%a %U:%G %n' "$HOME/.config/fault-detector/device_credentials.json"`. The actual path may differ according to private `web.env`. Do not loosen permissions. See [troubleshooting](troubleshooting/README.md#4-device-and-network-recovery).

## 8. Reset and recovery

Use USB reprovisioning for missing or stale device credentials; do not delete server private configuration as a troubleshooting shortcut. To erase an intentionally retired ESP32's stored configuration, use the confirmed reset command in section 3 after revoking/removing its server registration when appropriate.

## 9. Security considerations and deployment limits

- HTTP bearer tokens are vulnerable to interception and replay on networks where traffic can be observed. Deploy only on a trusted, isolated LAN until HTTPS with device-side certificate verification is implemented.
- Keep the management Web UI bound to localhost; use a protected administration channel such as an SSH tunnel; don't expose its login, CSRF tokens, or one-time device tokens over unencrypted network connections.
- Protect `config.yaml`, `secrets.yaml`, and `device_credentials.json` according to their sensitivity. The server's credential store contains SHA-256 token hashes, not the original raw tokens.
- NVS stores the ESP32-CAM configuration, including its raw token, on the device. Standard NVS storage should not be assumed to provide hardware-backed encryption or resistance to physical extraction; plan appropriate ESP32 security measures before hostile-environment deployment.
- The Web UI credential endpoints require an administrator session, and modifying actions require CSRF protection. Restrict administrator accounts and protect their session cookies.
- Credential revocation and rotation affect authentication immediately; they **do not** cancel or resume printer jobs. Printer-control actions remain separate.

## 10. Acceptance check

- [ ] Pinned firmware flashes without embedded credentials; settings survive reboot.
- [ ] New device wizard and existing-device reprovisioning generate credentials automatically and verify a fresh heartbeat.
- [ ] Active sessions receive current frames and telemetry in the correct namespace; idle authenticated polling is not active monitoring.
- [ ] Incorrect, missing, revoked and cross-device tokens are rejected; one device's credential change does not affect another.
- [ ] Explicit replacement invalidates the old token; removal revokes access and preserves the printer definition.
- [ ] Management and receiver share the restricted store; no token appears in UI status, source or shared logs.
