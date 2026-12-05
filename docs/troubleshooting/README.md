# Troubleshooting and operational limitations

Use this guide for the installed Community Edition. For initial setup and updates see the [installation guide](../installation.md); for normal monitoring and fault recovery see the [operation guide](../m13-user-guide.md). The commands below assume Ubuntu 24.04, ROS 2 Jazzy and the project environment.

## 1. Before troubleshooting

Check the physical printer first. If protection is unavailable, supervise the printer directly and pause or stop it using its own controls when necessary. Stopping the backend, ending monitoring or disconnecting an ESP32 does not cancel a print. Do not restart services, rotate credentials, unplug printers or change networks during a print that depends on monitoring.

Record the symptom, time, repository revision, affected device/monitor and whether settings are pending. Capture readiness diagnostics before restarting a failed backend. Use the same non-root Linux account, repository and private configuration as the running application. Do not start a second monitoring backend as a diagnostic shortcut.

## 2. Identify the failing layer

| Symptom | First check | Next action |
| --- | --- | --- |
| Installer fails or Colcon is missing | First installer error, selected Python environment | Follow [installation and interrupted-installation recovery](../installation.md#6-reinstall-or-update). Do not combine old system-first PYTHONPATH instructions with the new installer. |
| Web UI does not open | Management health on port 5000; launcher log | Open `/login`, check the port owner and launch in the foreground for diagnostics. |
| Setup or login fails | Administrator initialization, correct private paths and authentication agent | Use [supported administrator setup or recovery](../../administrator-security.md). Do not delete security files or bypass authentication. |
| Backend will not start | Dashboard readiness, systemd journal, receiver port | Check for occupied ports, external ROS nodes and failed required processes. |
| Unit active and receiver healthy but graph incomplete | ROS domain, middleware and discovery | Follow [ROS discovery troubleshooting](ros-discovery.md). |
| USB adapter missing, busy or reserved | Device identity, group membership and current port owner | Follow the [firmware guide](../../software/sensor-client/README.md) and [USB reservation rules](../m13-user-guide.md#reserved-usb-adapters). |
| Device offline | Power, Wi-Fi, reachable receiver address and heartbeat | Follow the connectivity checks below. |
| Device connected but camera absent | Active monitoring, fresh frames and camera initialization | Start a session explicitly if safe; check telemetry and receiver logs. |
| Printer unavailable | USB connection, serial port, compatible Marlin response | Check physical status and allow the asynchronous connection retry. |
| Stuck protection waiting or unavailable | Extrusion history, pulse counter, telemetry freshness and printer motion | Follow [preparation-aware stuck detection](../preparation-aware-stuck-detection.md). |
| Alarms not delivered | Saved/applied notification settings, active fault and channel readiness | Test each channel independently; see [notification checks](#6-notification-failures). |

## 3. Local diagnostics

From the repository root, inspect the independent management and receiver endpoints (substitute the actual receiver bind address and port if different):

```bash
curl --noproxy '*' --max-time 5 -fsS http://127.0.0.1:5000/health
curl --noproxy '*' --max-time 5 -fsS http://127.0.0.1:8080/health
ss -ltnp '( sport = :5000 or sport = :8080 )'
systemctl --user show fault-detector-monitoring.service \
    -p LoadState -p ActiveState -p SubState -p MainPID -p InvocationID -p Result
journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager
```

A stopped backend normally has no receiver listener. The transient user unit may disappear after shutdown. The management health endpoint does not establish backend readiness; a healthy receiver does not establish a complete ROS graph or a connected printer. Use Dashboard readiness and device-specific protection indicators as well.

If the desktop launcher fails, inspect `~/.local/state/fault-detector/web-ui.log` and, if present, `web-ui.previous.log`. Identify any existing Web UI process and its workspace before stopping it; do not start a foreground copy while another instance owns port 5000. With that port free, run `bash software/server_ros/launcher/start_web_ui.sh` from the repository root. Do not stop a process just because its name resembles the application.

For ROS checks, use a separate Bash terminal:

```bash
source software/server_ros/launcher/load_environment.sh && \
    ros2 node list --no-daemon --spin-time 5
ros2 service list
```

Only run the service check if environment loading succeeded. Discovery must match the running backend's domain and middleware. Do not force a new DDS configuration on a working installation. If a port is occupied by another program, identify and safely stop that program only if appropriate, or select a suitable unused receiver port and reprovision affected devices. Do not terminate an unrelated service automatically.

A required ROS node exit triggers launch-wide shutdown. The Web UI remains available. The HTTP receiver now binds before ROS spinning and propagates unexpected HTTP-loop failure. Inspect the first failure in the journal, resolve its cause, then manually start the backend and new monitoring sessions. Do not assume a systemd unit exit code of zero establishes that all monitoring nodes completed normally.

## 4. Device and network recovery

Use `ip -4 -br addr` to identify the interface reachable from the ESP32 network. With a dedicated hotspot and Ethernet connection, those interfaces can have different addresses. Use the hotspot address when the ESP32 is connected to that hotspot. Confirm that the receiver listens on that interface, the configured port is reachable and the host firewall permits only the intended access. Do not disable the firewall or expose the receiver publicly to diagnose connectivity.

| Observation | Interpretation and recovery |
| --- | --- |
| No Wi-Fi connection | Check power, 2.4 GHz network, SSID and password. |
| HTTP transport error | Check route, server address, port and receiver readiness before changing credentials. |
| HTTP 401 | Check registration, `X-Authorization`, current credential and whether the ESP32 was rebooted after saving. |
| HTTP 503 | Credential store verification unavailable; inspect configured file paths and restrictive permissions without printing secrets. |
| HTTP 409 on frame upload | Check active monitoring and the actual response; authentication alone does not authorize an inactive session. |
| Device connected but no fresh data | Verify monitoring was started, camera is working and the correct device/monitor mapping is applied. |

See the [device authentication guide](../esp32_cam_provisioning_and_authentication.md#7-troubleshooting) for the protocol and recovery details. A newly registered device requires saved configuration to be applied; replacing an existing token does not itself require ROS restart. After USB provisioning, power down, disconnect the USB programming adapter and power the ESP32 normally to activate saved settings. If the device connects only while Arduino Serial Monitor is open, test standalone power without the programming adapter. Adapter-specific reset/control-line or power behavior can interfere with boot; the exact cause depends on the adapter. If NVS is lost, reprovision the existing registration instead of recreating the whole server configuration. If an NVS save succeeds but server credential commit fails, repeat controlled reprovisioning and verify authentication; the two stores do not constitute an atomic distributed transaction.

Connectivity loss can leave a monitoring session active while its inputs are stale. A fresh heartbeat and fresh camera/filament data must be checked after recovery. Reboot establishes a new pulse-counter baseline; it does not automatically clear latched faults or disarm an already armed session. Never use a stale image or unavailable telemetry as evidence that the print is healthy.

## 5. Printer connection and control

If Marlin is unavailable, inspect the printer locally, verify the USB adapter identity and check for other programs using that serial port. A generic adapter identifier may not uniquely identify physical hardware. Keep the port reservation checks in place. The controller retries connection at five-second intervals; a connection handshake can take additional time. Check Dashboard for restored control availability before relying on it.

An unavailable printer does not prevent the entire monitoring backend from starting. Starting monitoring without verified printer control requires explicit authorization. Other monitors can continue, but automatic pause for the unavailable printer may fail. Reconnecting does not replay a missed pause or resume command. Inspect the actual printer and follow [the fault recovery workflow](../m13-user-guide.md#when-a-fault-occurs).

A status timeout during Marlin pause confirmation is not necessarily a disconnect; the command channel may be busy. A reported paused state, accepted command or alarm is not proof of successful physical execution. Do not repeatedly send resume or reset requests to clear a warning.

## 6. Notification failures

Check per-monitor settings and whether changes have been applied. Test notification channels independently without intentionally creating unsafe print faults.

- Desktop: use the test notification button and [desktop notification troubleshooting](../desktop-notifications.md#troubleshooting). A successful test means the service accepted the notification, not that a banner was displayed.
- Telegram: use the existing configuration/test workflow, verify internet connectivity and check bot/chat credentials privately. Polling retries unsuccessful requests after five seconds, in addition to the request duration. The wait is interruptible on close. This is not a guarantee of delivery or automatic resend of a failed outgoing alarm. Never paste a token-bearing API URL into a diagnostic report.
- ESP32 buzzer: check device connectivity, active monitoring, configured buzzer channel, hardware and whether the alarm was acknowledged. The local buzzer cannot be relied on during connectivity loss. Acknowledgment is not a fault reset.

## 7. Security and safe diagnostic reports

Use the [administrator security guide](../../administrator-security.md) for private data, access and credential exposure procedures. The receiver uses authenticated but unencrypted HTTP. Do not expose it to untrusted clients or the internet. Use a protected administration channel such as an SSH tunnel to the localhost-only Web UI. Do not run the application as root or loosen private file permissions to fix errors.

A useful issue report includes the affected revision, Ubuntu/ROS/Python versions, firmware profile if relevant, symptom, steps to reproduce, expected and actual behavior, readiness diagnostics and selected redacted log lines. Remove bot tokens, Wi-Fi passwords, device tokens and hashes, administrator hashes, setup tokens, signing keys, cookies, CSRF tokens, private network details and identifying paths. Do not attach private configuration, environment files, runtime snapshots, full logs or camera images without reviewing their contents. Never put real credentials in a test fixture.

## 8. Operational limitations and deferred validation

These boundaries describe the current implementation, not a safety certification:

| Area | Limitation |
| --- | --- |
| Detection | Camera and sensor coverage is limited to the implemented fault types. Detection depends on visibility, sampling, configuration and valid inputs; a healthy indication is not a guarantee. |
| Connectivity | Loss of ESP32 telemetry does not trigger an emergency pause. Printer disconnection can prevent automatic pause. |
| Process isolation | A required ROS node crash stops all monitors in the launch. A live but unresponsive processing node is not comprehensively detected. |
| Printer control | No automatic resume, cancellation or replay of missed pause commands; compatible Marlin behavior must be verified on the actual printer. |
| Notifications | Best-effort delivery. Telegram uses a fixed retry delay, not server-directed `retry_after` handling; failed outgoing notifications are not automatically replayed. |
| Configuration | Restart applies saved configuration; unsuccessful restarts do not automatically roll back to the prior snapshot. Device/server credential replacement is not a distributed atomic transaction. |
| Security | Single administrator, trusted local host and isolated device network. No HTTPS device transport or guaranteed physical protection of device NVS. |
| Resource limits | No validated maximum client count or long-duration resource guarantee. Runtime observation atomicity, vision-session synchronization and abnormal shutdown escalation are future investigation areas, not established release-blocking defects. |
| Dependencies | HTTP lifecycle supervision depends on the pinned Waitress implementation; repeat lifecycle tests before changing that dependency. |
| Deployment | No automatic monitoring startup after reboot. Last-session logout behavior depends on host user-manager policy. |

The CPU installer and application startup have been tested in an isolated workspace on an existing Ubuntu installation, and physical firmware and reliability tests have been reported on a workstation. Pristine Ubuntu/ROS Base installation, combined fresh-server/device validation, actual headless last-session logout, SSH access, GPU support, actual internet-interruption recovery and extended resource measurements still require final validation. Do not describe those as verified until test evidence exists. The final repository security, model redistribution and licensing review is a separate release gate.
