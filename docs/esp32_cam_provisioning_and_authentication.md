# ESP32-CAM Provisioning and Device Authentication

This guide describes how to register an ESP32-CAM detector, configure it over USB serial, issue a per-device authentication token through the web UI, and recover access when credentials are rotated or revoked.

> **Security scope:** The current ESP32-CAM upload protocol uses HTTP bearer tokens without TLS. Use it only on a trusted, isolated development LAN. Do not forward its receiver port to the internet or expose the management UI over unencrypted public connections. An observer who can capture HTTP traffic can reuse a device token. HTTPS with certificate verification is a separate requirement before untrusted-network deployment.

## Requirements

- A running 3D Fault Detector server with ROS 2, the HTTP receiver, and the M13 Web UI.
- A registered administrator account for the Web UI.
- ESP32-CAM AI-Thinker hardware with the project's standard firmware and serial provisioning support.
- A USB-to-serial adapter and a serial monitor configured at **115200 baud**.
- Network connectivity between the ESP32-CAM and the server's configured HTTP receiver host/port.
- A valid `config.yaml`, `secrets.yaml`, and protected `device_credentials.json` in the server configuration directory.

Default configuration directory on Ubuntu:

```text
~/.config/fault-detector/
  config.yaml
  secrets.yaml
  device_credentials.json
```

The server and Web UI must refer to **the same** `device_credentials.json`. The Web UI must be able to read and update it under its OS user; the ROS receiver must be able to read it.

## 1. Register the device

1. Sign in to the M13 Web UI as an administrator.
2. Open **Configuration** and register the ESP32-CAM under **Devices**, for example `printer-client-01`.
3. Record the exact **device ID**. IDs are case-sensitive and may contain letters, numbers, underscores and hyphens (up to 64 characters).
4. The device gets a monitoring association in the server configuration. Associating a physical printer and enabling printer control are separate, optional configuration decisions.
5. If the receiver was already running when this **new device** was registered, restart the ROS launch during a safe monitoring window so the receiver loads the new device registry. Token rotation or revocation for an *already registered* device does **not** require a ROS restart.

## 2. Issue a device token in the Web UI

1. Open **Configuration → ESP32-CAM Device Security**.
2. Select the registered device.
3. If its status says **No credential configured**, choose **Issue Token**.
4. Copy the resulting token immediately. The server returns the original token only when it is created or rotated; later status requests do not reveal it.
5. Keep the token private. Do not put it in Git, a screenshot, public issue, or a support message.

If **Issue Token** is disabled because the credential exists, do **not** issue a duplicate. Use **Rotate Token** only when replacing that credential is intentional: rotation invalidates the current token immediately.

## 3. Flash the standard ESP32-CAM firmware

1. Build and flash the project's standard ESP32-CAM firmware using the [pinned board and library profile](../software/sensor-client/README.md).
2. Do not hardcode Wi-Fi passwords, device IDs or authentication tokens into the source.
3. Avoid a full-flash erase if you wish to preserve an existing NVS configuration. Erasing NVS requires repeating provisioning.
4. Open the serial monitor at **115200 baud** and send `HELP` or `PING` to verify the command interface is active.

## 4. Provision the ESP32-CAM over serial

Enter the following commands one at a time, substituting your actual values:

```text
PING
STATUS
SET SSID <wifi_ssid>
SET PASSWORD <wifi_password>
SET SERVER <server_lan_ip_or_host> <receiver_port>
SET DEVICE printer-client-01
SET TOKEN <token_from_web_ui>
SAVE
```

For example, `SET SERVER 192.168.1.50 8080` sets the receiver host and port. **Use your own server's LAN address and configured receiver port.** The `SET SERVER` command expects a host and numeric port; do not include `http://` or a URL path.

For an open Wi-Fi network, `CLEAR PASSWORD` clears the password field. Use secured Wi-Fi where possible.

`STATUS` reports the configured SSID, server, device ID, whether the Wi-Fi password is set, whether the token is set, and whether the pending/NVS configuration is valid. It does **not** print the password or token.

`SET ...` commands update the pending configuration in RAM. `SAVE` validates it and saves it into ESP32 NVS (`faultdet` namespace, `cfg` key). **Restart the ESP32-CAM after `SAVE`** to make the saved values active in the running firmware.

After restarting, enter `STATUS` again and verify that the device ID and receiver address are correct, and that `Authentication token: SET` is shown.

**Serial privacy:** Commands containing `SET PASSWORD` or `SET TOKEN` are sensitive. Be mindful of serial-monitor input history, screen recordings, logs, and people with physical access to the provisioning computer.

## 5. Verify authenticated uploads

Start (or keep running) the ROS receiver with the appropriate `device_credentials_file` parameter. Example of checking its live value:

```bash
ros2 param get /http_receiver device_credentials_file
```

The ESP32-CAM uses authenticated polling at `GET /api/v1/devices/<device_id>/monitoring`. A successful poll (HTTP 200) establishes connectivity even when monitoring is inactive. During an active monitoring session it sends JPEG frames to `POST /api/v1/frames` with the device ID and the following authentication header:

```http
X-Device-ID: printer-client-01
X-Authorization: Bearer <device_token>
```

The project-specific header name is **`X-Authorization`**, not `Authorization`. Both polling and frame uploads use it.

With a valid registration, token and active monitoring session, a valid frame receives **HTTP 200**, and the associated monitor receives image frames and filament telemetry. Inactive-session frame requests receive HTTP 409. Start monitoring explicitly when testing uploads; an authenticated idle heartbeat alone is not evidence of frame delivery. Replace `<monitor_id>` with the monitor namespace associated with the device:

```bash
ros2 topic hz /<monitor_id>/image/compressed
ros2 topic echo /<monitor_id>/filament/telemetry --once
```

Verify with the actual ESP32-CAM; a topic's existence alone does not confirm new data is arriving.

For two clients, repeat the registration, token issuance and serial provisioning with **different device IDs and different tokens**, then check that both monitor topics receive frames independently.

## 6. Credential status, revocation and rotation

**Check status:** Under **Configuration → ESP32-CAM Device Security**, select the device. The UI reports whether the credential is not configured, active or revoked. The token is not displayed in a status response.

**Revoke:** Choose **Revoke Token** when a device must stop authenticating (for example, after credential exposure). The server records a revoked state for that device. Further requests receive **HTTP 401**, and its frames are rejected before ROS publication. Other devices' credentials continue to work. No ROS restart is necessary.

**Rotate:** Choose **Rotate Token** to create a replacement token. This also restores a previously revoked device to active status. **The old token stops working immediately**, even if the ESP32-CAM hasn't been provisioned with the new one. Copy the new token, then on the affected ESP32-CAM run:

```text
SET TOKEN <replacement_token>
SAVE
```

Restart the ESP32-CAM and confirm HTTP 200 and resumed telemetry. A lost token cannot be retrieved from the server; rotate it instead.

Do not revoke or rotate credentials during an active print unless stopping monitoring is an intentional safety decision.

## 7. Troubleshooting

| Symptom | What to check |
| --- | --- |
| **HTTP 401** | Registered `X-Device-ID`, exact token, `X-Authorization: Bearer ...` header, revoked status, and whether `SAVE` + ESP restart were completed. |
| **HTTP 503** | Credential file path and permissions, JSON validity, and Web UI/ROS access to the same file. The receiver rejects requests when credential verification is unavailable. |
| **Transport error / negative HTTP client code** | Wi-Fi connection, server LAN IP, port, receiver listening interface and firewall. This is different from HTTP 401. |
| **No new ROS frames but HTTP 200** | Monitor namespace, running ROS publishers, and subscription; verify the device's registry mapping. |
| **Web UI says “Credential store unavailable”** | Check `FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE` and the live ROS parameter; `/home/.config/...` is **not** the same as `/home/<username>/.config/...`. Check the Web UI traceback for details. |
| **New device rejected despite issued token** | The running receiver may have loaded its device registry before the new device was registered. Restart ROS safely to reload the registry. |
| **Lost provisioning values** | Re-enter values over serial and `SAVE`; if the token has been lost, rotate it in the Web UI. |

Check permissions without displaying the credentials:

```bash
stat -c '%a %U:%G %n' "$HOME/.config/fault-detector/device_credentials.json"
```

On Linux, the credential manager requires the credential file to be inaccessible to group/other users. Typical file permissions are **0600**. Do not loosen them to `0644` or `0666` as a workaround.

For the Web UI, set the correct absolute path *before starting the UI process*:

```bash
export FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE="$HOME/.config/fault-detector/device_credentials.json"
```

The application must be restarted to pick up a changed environment variable. The ROS receiver and Web UI should use the **same file path** and an OS user/permission arrangement that legitimately permits access.

## 8. Resetting device configuration

In the serial interface:

```text
RESET CONFIRM
```

This deletes the ESP32-CAM's saved configuration from NVS; restart afterward. **It does not revoke the server-side credential or unregister the device.** If the ESP32-CAM is being retired or transferred, also revoke its credential in the Web UI and remove its registration through the appropriate management workflow.

## 9. Security considerations and deployment limits

- HTTP bearer tokens are vulnerable to interception and replay on networks where traffic can be observed. Deploy only on a trusted, isolated LAN until HTTPS with device-side certificate verification is implemented.
- Keep the management Web UI restricted to localhost or another explicitly protected administration channel; don't expose its login, CSRF tokens, or one-time device tokens over unencrypted network connections.
- Protect `config.yaml`, `secrets.yaml`, and `device_credentials.json` according to their sensitivity. The server's credential store contains SHA-256 token hashes, not the original raw tokens.
- NVS stores the ESP32-CAM configuration, including its raw token, on the device. Standard NVS storage should not be assumed to provide hardware-backed encryption or resistance to physical extraction; plan appropriate ESP32 security measures before hostile-environment deployment.
- The Web UI credential endpoints require an administrator session, and modifying actions require CSRF protection. Restrict administrator accounts and protect their session cookies.
- Credential revocation and rotation affect authentication immediately; they **do not** cancel or resume printer jobs. Printer-control actions remain separate.

## 10. Acceptance check

Before considering provisioning complete, verify all of the following on your actual setup:

- [ ] Standard firmware flashes without embedding credentials.
- [ ] Serial provisioning saves Wi-Fi, server, device ID and token into NVS; settings survive a reboot.
- [ ] Device registration and per-device credential issuance work from the Web UI.
- [ ] A device with the correct token receives HTTP 200 and publishes camera/telemetry to the mapped ROS monitor.
- [ ] Missing, incorrect, revoked and cross-device tokens are rejected with HTTP 401 without ROS publication.
- [ ] Revoking one client's credential does not stop another authenticated client.
- [ ] Rotation immediately invalidates the old token and restores service after reprovisioning.
- [ ] Management UI and ROS use the same restricted credential file.
- [ ] TLS limitations and deployment restrictions are documented.
