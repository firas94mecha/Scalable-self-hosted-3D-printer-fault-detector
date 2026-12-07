# System configuration and operation

Scalable Self-Hosted 3D Printer Fault Detector — Community Edition

## 1. Prerequisites and installation

Follow the [server installation guide](installation.md) for Ubuntu prerequisites, the CPU installer, desktop and headless startup, private configuration, backups and reinstallation. Use the [pinned ESP32 firmware](../software/sensor-client/README.md); the Web UI configures it but does not flash it. This guide assumes a successful server installation.

## 2. First launch

Open **3D Printer Fault Detector** from the Ubuntu application menu, or run:

```bash
./software/server_ros/launcher/launch_web_ui.sh
```

The management interface is local to the server: `http://127.0.0.1:5000/login`. Complete the first-run administrator setup using Linux authorization. Choose password protection or passwordless operation as appropriate for the trusted local desktop. The root URL `/` is not the login route. The launcher reuses an existing healthy Web UI process; it does not automatically start ROS or printer monitoring.

Default configuration is under `~/.config/fault-detector/`. The private `web.env` file selects the actual configuration and secrets paths. Existing installations may use different paths. Never commit credentials, administrator state or runtime snapshots to Git.

## 3. Quick Wizard — new device setup

Open Configuration → **Run Quick Wizard**, or the Dashboard's first-device setup entry. The wizard is for new devices only. Existing devices are edited or reprovisioned from Configuration.

| Step | Action |
| --- | --- |
| 1 — Register new device | Choose a unique device ID (1–64 ASCII letters, numbers, underscores or hyphens). The internal monitor is created automatically. |
| 2 — Provision ESP32-CAM | Use the embedded USB interface to identify firmware, configure Wi-Fi and the server address, save the settings and generated credential, then power down, disconnect the programming adapter and power the ESP32 normally. Continue verifies backend shutdown before printer configuration. |
| 3 — Printer | Optionally register a printer above the association form, or associate an existing unused printer. Select No printer for monitoring-only operation. Marlin USB discovery and optional firmware verification are available here. |
| 4 — Notifications | Choose PC, ESP32 buzzer and/or Telegram. Save and test global Telegram credentials if required. |
| 5 — Review and finish | **Finish** applies saved settings, starts the backend if needed, waits for readiness, and verifies a fresh authenticated heartbeat before opening Dashboard. Retry if any required operation fails. |

Detection and alarm settings use the [defaults described below](#advanced-detection-settings); edit them later on the device card in Configuration. Each completed save is durable. If setup is interrupted, the registered device remains available through Configuration; do not register it twice. Finish never starts monitoring or issues a printer pause/resume/cancel command. Start or restart can interrupt other sessions; read and explicitly approve the warning only when it is safe.

## 4. ESP32 serial provisioning

1. Ensure no active print depends on monitoring. End all monitoring sessions or stop the backend (recommended).
2. Connect the flashed ESP32 through a USB-to-serial adapter. Close Arduino Serial Monitor and other serial applications.
3. Register a new device in Quick Wizard. For an existing device, click **Reprovision over USB** on its Configuration card.
4. Click **Refresh USB adapters**. Choose the physically verified ESP32 adapter and confirm its identity. Click **Check firmware and read status**.
5. Set the Wi-Fi SSID/password and the server's reachable LAN IPv4 address or hostname. Obtain local addresses with `ip -4 -br addr`. The default receiver port is **8080**; use the configured port if different. Port 5000 is the local management UI, not the ESP32 receiver. Do not enter `localhost`, `127.0.0.1` or `0.0.0.0` as the ESP32's destination.
6. Save the ESP32 settings; the server generates and saves the device credential automatically. Explicitly approve any device identity replacement or credential rotation. The firmware persists settings in NVS.
7. Power down the ESP32, disconnect its USB programming adapter, then power it from its normal supply. Some adapters can interfere with standalone operation when no serial monitor is open. In Quick Wizard, verify the authenticated connection at Finish (Step 5). For standalone reprovisioning, start/apply the backend on Dashboard if necessary and check that the device reports Connected. The provisioning form itself has no separate connectivity section.

### Reserved USB adapters

CH340 and similar USB adapters may have identical non-unique `/dev/serial/by-id/` identifiers. A printer reservation can consequently resolve to the ESP32 adapter's current device path.

The provisioning page displays detected reserved ports and the associated printer IDs instead of silently hiding them. A reserved port is blocked while ROS is running or its state cannot be verified. To provision a conflicting adapter:

- Stop the monitoring backend on Dashboard and verify Stopped.
- Physically disconnect the affected printer(s).
- Select the adapter and explicitly confirm both that it is the ESP32 and that the conflicting printers are disconnected.
- Identify compatible firmware before saving settings.

Saved printer definitions are preserved. For non-unique adapters, use the actual printer's dedicated `/dev/serial/by-path/` path where practical, and keep it in that physical USB socket. Check paths with `ls -l /dev/serial/by-id/ /dev/serial/by-path/`.

**Never allow an ESP32 programming adapter to occupy a configured active Marlin serial path.** The controller retries disconnected printers; an ambiguous identifier is not reliable physical device authentication. Exclusive serial access and firmware identification are additional checks, not a guarantee of correct physical identity.

## 5. Configure existing devices

The primary navigation is **Dashboard | Configuration | Account**. Dashboard contains backend lifecycle controls, saved/applied configuration status, expandable readiness diagnostics and independent device monitoring cards. Account manages administrator settings. The old `/system` URL remains a compatibility view, but is not a primary navigation tab.

Configuration has four sections: register new device (Quick Wizard), edit current configuration (device cards and printer management), Telegram configuration, and remove devices and printers. Each device card supports association, notification preferences, advanced detection settings and USB reprovisioning. Save each changed group explicitly; other forms' unsaved edits are not automatically saved.

### Devices, monitors and printers

| Object | Purpose |
| --- | --- |
| Device | Physical ESP32-CAM with its own registered ID and authentication credential. |
| Monitor | Internal ROS namespace created automatically on device registration; owns detection and fault state. |
| Printer | Separately saved printer definition, optionally associated with a monitor. |

Register a device before associating a printer. An unassociated device can monitor images and filament sensors without a printer controller. An existing printer can be assigned to only one monitor at a time. Detach it from its current monitor before assigning it elsewhere.

| Printer selection | Behavior |
| --- | --- |
| No printer | Monitoring only; no physical printer commands. |
| Marlin | Serial printer control; configure the correct USB path and baud rate. |
| Mock | Simulated printer state and commands for tests, not a physical printer. |

The reference physical setup is the Ender 3 V2 with MRiscoC Marlin 2.1.3, printer-managed SD-card prints at 250000 baud. Host-streamed jobs and other printer/firmware combinations are not established as supported. Use the printer's actual firmware baud rate; do not assume that it matches the ESP32's provisioning baud rate. Existing printer controller type, serial path and baud rate are editable under Printer management. A conflicting printer edit from another tab is rejected; reload before editing again. Klipper and arbitrary print-job management are not supported by this workflow.

### Saved and applied configuration

Saving settings does not silently restart ROS. When a backend is running, its nodes use the applied configuration snapshot; saved edits may remain pending. Use **Apply saved settings / Restart** on Dashboard when it is safe to interrupt all affected monitoring sessions. Starting a stopped backend applies saved settings. After a successful restart, explicitly start the monitoring sessions you need again.

Credential replacement during USB reprovisioning takes effect live rather than requiring a ROS restart. The ESP32 must reboot to use its new stored credential. Do not confuse this with applying changes to detector or printer settings. If a configuration change prevents startup, inspect the diagnostics, correct the saved settings and retry; automatic rollback is not provided.

### Advanced detection settings

Open the relevant device card in Configuration, edit its advanced detection settings, save and apply. These are per-monitor settings; changing one device does not change the others' saved thresholds.

| Setting | Default | Meaning |
| --- | ---: | --- |
| Critical spaghetti confidence | 0.8 | Minimum model score for a positive spaghetti observation. |
| Spaghetti frame buffer size | 5 | Number of recent processed observations retained. |
| Critical spaghetti count | 3 | Number of positive observations required within the buffer. |
| Filament motion timeout | 15 s | Minimum pulse age for a stuck candidate once armed. |
| Preparation warning timeout | 600 s | Warn when no initial movement has been observed; does not arm detection. |

Confidence must be greater than zero and at most one. Buffer size and critical count must be positive integers, with count no greater than buffer size. The filament timeouts are shown in seconds and stored as integer milliseconds; the preparation timeout must not exceed 24 hours. The spaghetti rule counts positive observations in the rolling buffer; they need not be consecutive. The model score is not a guarantee of fault probability. Frame arrival and inference times vary, so a frame count is not a fixed alarm delay. Tune with safe supervised tests, not by intentionally causing a dangerous fault.

Runout and tangle use their sensor inputs. Stuck detection waits for fresh filament movement within the current session, then requires a stall candidate and camera-based printer-motion confirmation. See [preparation-aware stuck detection](preparation-aware-stuck-detection.md) for arming, warnings and limitations.

### Remove or replace equipment

Device removal requires verified stopped monitoring and revokes its credential. The associated printer definition remains. Detach a printer before deleting its definition. End sessions safely and stop the backend before removing equipment. Deleting a device on the server does not erase its ESP32 NVS; use USB reprovisioning or the firmware's confirmed configuration reset if retiring or repurposing it. See [firmware update and recovery](../software/sensor-client/README.md).

### Marlin printer serial port

In Configuration's Printer management or Quick Wizard Step 3, select Marlin. Use **Refresh USB ports** to list physical adapters grouped by device, with preferred stable paths and alternative aliases. Confirm that the adapter belongs to the intended printer before selecting it. The selector flags saved/applied reservations and blocks selection of another printer's reserved adapter. A manually entered path remains possible for disconnected equipment; it is not proof of identity.

With the monitoring backend verified stopped and the printer idle, use **Detect printer port**: disconnect its USB cable, record the disconnected adapter list, reconnect the cable and find the reconnected printer. Exactly one newly detected adapter can be selected; ambiguous changes require retry. Discovery only enumerates devices, never opens a serial port.

**Verify Marlin connection** is optional. Confirm the printer is idle, the correct physical adapter and baud rate, and backend shutdown. The server opens the chosen serial device exclusively and sends only `M115` to identify reported Marlin firmware. Opening serial can reset some boards, even with DTR/RTS deasserted. Do not verify during printing or monitoring. This is not a guarantee of later printer control. Save and apply the configuration explicitly.

For troubleshooting, `ls -l /dev/serial/by-path/ /dev/serial/by-id/` shows aliases. Prefer a stable physical `by-path` when CH340 adapters share identifiers, and keep the printer in that USB socket. Raw `/dev/ttyUSB*` names can change. If a cable is moved, check the saved path before applying configuration.

### Disconnected printer

A disconnected configured Marlin printer does not prevent the rest of the backend from starting. The controller attempts reconnection; other monitors can operate independently. When printer control is unavailable or unverified, the dashboard asks for explicit confirmation before starting monitoring. Fault detection and configured notifications can continue, but automatic pause and resume cannot be relied upon. A persistent control warning identifies degraded monitoring.

An already active monitoring session continues detecting faults if the printer link is lost. Reconnection does not automatically resume a print or replay missed pause commands. Check physical hardware and any current faults manually. Never leave a print unattended or treat this application as a safety-rated interlock.

### Notifications

Enable the desired alarm channels per device, save and apply the settings. A newly registered monitor defaults to buzzer enabled, PC and Telegram disabled.

| Channel | Requirements and use |
| --- | --- |
| Desktop (PC) | A functioning Linux desktop notification service on the server. Use **Send desktop test notification**; see [desktop notifications](desktop-notifications.md). |
| ESP32 buzzer | Configured buzzer hardware, a reachable device and applied buzzer setting. The physical acknowledgment button acknowledges its alarm; it does not repair or reset a fault. |
| Telegram | Reachable Telegram Bot API, valid global bot token and chat ID, and Telegram enabled for the monitor. Save and test credentials in Configuration or Step 4 of the wizard. Telegram Desktop need not be running. |

A successful notification test does not prove that the entire fault detection pipeline or physical printer control works. Global Telegram credentials are shared, while each monitor's enable/disable setting and alarm state are independent. Never include tokens in screenshots, diagnostic logs or issue comments. Network failures can prevent delivery; polling retries after a five-second interruptible delay, but failed outgoing notifications are not guaranteed to be resent. Do not rely on any single alarm channel as proof of protection.

### Create a Telegram bot (optional)

1. In Telegram open the official **@BotFather**, send `/newbot`, choose a name and a unique bot username, and keep the returned token private. Open your new bot and send `/start` or a message from the private chat you want to receive alarms in.
2. Before the Fault Detector or another polling process starts using this bot, obtain the chat ID with the official Bot API. Use a local Python 3 terminal and the following short diagnostic (token input is hidden, not stored in shell history; do not run it in a logged or shared session). This assumes a newly created bot without an existing webhook or competing polling client. It prints only IDs from message updates, not the messages or token.

```bash
python3 - <<'PYCODE'
import getpass, json, urllib.request
from urllib.error import URLError

token = getpass.getpass('Bot token: ').strip()
try:
    with urllib.request.urlopen('https://api.telegram.org/bot' + token + '/getUpdates', timeout=15) as response:
        data = json.load(response)
    if not data.get('ok'):
        raise ValueError('Telegram API rejected the request')
    ids = {item['message']['chat']['id'] for item in data.get('result', []) if 'message' in item}
    print('Chat IDs:', ', '.join(map(str, sorted(ids))) or 'No message updates; send your bot a message and retry.')
except (URLError, ValueError, TimeoutError, KeyError):
    print('Could not read updates. Check token, connectivity and competing bot clients privately.')
PYCODE
```

3. Use your own chat ID; if multiple IDs appear, use a dedicated bot and repeat with a known private chat rather than guessing. In Configuration → **Telegram configuration** (or wizard Step 4), enter bot token and numeric chat ID, save and select **Send Telegram test**. Confirm that the test arrives in the intended chat.
4. Enable Telegram for each desired device, save and apply the configuration safely. The application shares one bot and chat across monitors. Do not run competing polling clients for the same bot. Do not expose the token in browser URLs, screenshots or logs. If a token is exposed, revoke it with BotFather, replace the saved token and apply the settings.

References: [Telegram bot creation](https://core.telegram.org/bots/features#creating-a-new-bot) and [Bot API](https://core.telegram.org/bots/api#getupdates). No separate Telegram Desktop application is required on the server.

## 6. Daily monitoring and fault recovery

### Before starting a print

1. Open Dashboard. Start the backend or apply pending settings when safe, and wait for Running. Inspect readiness diagnostics if startup fails.
2. Identify the correct device and its intended printer. Confirm authenticated connectivity and, for Marlin, available printer control. Do not authorize degraded monitoring unless you understand that automatic pause may be unavailable.
3. Check the camera view, filament sensors and notification hardware. Explicitly start monitoring for the device before beginning the print. Start other monitors separately as required.
4. Check fresh camera images and filament telemetry. During print preparation, stuck protection waits for initial extrusion; verify that it arms after fresh movement is observed. Do not use manual movement merely to bypass this waiting state.
5. Keep the physical printer supervised. Treat unknown or stale status as unverified, not as evidence of a fault-free print.

### Interpret Dashboard status

| Status dimension | What it establishes | What it does not establish |
| --- | --- | --- |
| Backend Running | Required ROS graph and HTTP receiver are ready. | Every printer is connected or every device is sending frames. |
| Device Connected | A recent authenticated heartbeat was observed. | Active monitoring, fresh imagery or working printer control. |
| Monitoring active | A monitoring session is enabled for this monitor. | All sensor data is fresh or all protection is available. |
| Camera image | Latest fresh decoded frame; it expires if updates stop. | A continuous live video stream or absence of faults. |
| Stuck protection waiting | Initial movement has not yet been observed. | Stuck detection is armed. |
| Stuck protection armed | Fresh movement has armed detection for this session. | Telemetry is currently valid; check availability too. |
| Limited protection / unavailable | One or more protection conditions are not established. | Zero faults or safe printer operation. |
| Active fault | A fault has been detected and latched. | The printer has necessarily paused successfully. |

A connected idle device polls monitoring state without continuously uploading camera frames. The last fresh decoded image stays visible while a new frame loads; expired images are hidden. Unknown or incomplete metrics must not be interpreted as zero faults. Mock printer status is simulated.

### Printer status and availability

The current controller reports Idle, Printing, Paused or Unknown; the Dashboard also recognizes Finished and Error labels if supplied, but the present Marlin/Mock enum does not provide a distinct Finished or Error state. Idle is a reported controller state, not proof that the bed is clear or that a new print can safely start. Check the physical printer. Connection state (Connected, Connecting, Disconnected or Unknown), operation state and control readiness are separate. A paused printer may show restricted control. A timeout is unverified status, not proof of disconnection or a successful pause. Mock status is simulated; a monitor with no controller cannot report physical printer state.

### When a fault occurs

| Fault | Detection principle |
| --- | --- |
| Spaghetti | Image classification and the configured positive-frame count. |
| Runout | Filament runout sensor. |
| Tangle | Filament tangle sensor. |
| Stuck | Armed filament stall candidate with printer-motion confirmation. |

When a new fault is detected, the fault manager latches it and routes the event to the affected monitor's alarm channels and optional printer controller. If control is available, the controller attempts to pause the associated printer. Check the physical printer; a fault or a notification is not proof of a successful pause.

Use the following distinct actions:

| Action | Effect |
| --- | --- |
| Acknowledge alarm | Silences/acknowledges the current alarm for the monitor; does not clear the underlying fault or resume printing. |
| Correct physical fault | Inspect the printer, resolve the filament or print problem safely, and decide whether the print can continue. |
| Reset faults | Clears the monitor's latched fault state. If the condition persists, it may be detected again. Does not itself resume printing. |
| Resume printing | Separate explicit action for an associated supported printer, only after it is safe to continue. Confirm the actual result at the printer. |
| End Monitoring | Ends the monitoring session and resets its fault state; does not cancel or resume the physical print. |

Normally acknowledge the alarm, inspect and correct the physical fault, reset it, then explicitly resume only if safe. Dashboard and Telegram provide acknowledgment and fault reset; the physical ESP32 button provides acknowledgment. Telegram's reset prompt is tied to the current alarm lifecycle: an expired button must not be reused for a later fault. Telegram reset is not a printer resume command. Closing a desktop notification is not acknowledgment.

Marlin resume is dependent on compatible firmware prompts and connection state. A request accepted by the controller is not necessarily a completed physical resume. A successful resume can also reset the fault state via the existing controller callback; if the condition remains it can be detected again. Resetting or acknowledging a fault, reconnecting a printer or clearing an alarm never automatically initiates resume. Saved/applied configuration differences can block printer control until applied. Never use reset to hide a fault or repeatedly resume a printer that is still faulty.

### Stop, restart and recover

End a device's monitoring when protection is no longer needed, such as after a finished print. To cancel a print, use the printer's normal controls; the Fault Detector is not a print-job manager. Stopping or restarting the backend interrupts monitoring for all affected devices. Confirm interruptions only when safe; after restart, begin new sessions explicitly. Closing the browser or Web UI does not itself stop the independent ROS service.

If an ESP32 loses connectivity, the session can remain active while imagery and telemetry become stale. The device reconnects automatically when communication returns; verify fresh data and protection status. Reboot establishes a new filament pulse-counter baseline, without disarming an already armed session. Connection loss itself does not trigger an emergency pause. Existing faults are not cleared merely by reconnecting.

If a required ROS node exits, launch supervision shuts down the monitoring backend, including other monitors. The Web UI remains independent. Investigate the failure, check the physical printers, then start the backend and monitoring sessions manually when safe. There is no automatic replay of missed printer commands.

## 7. Troubleshooting

See the [diagnostic guide and operational limitations](troubleshooting/README.md) for a step-by-step distinction between management, backend, device, printer and notification failures.

| Symptom | Action |
| --- | --- |
| Browser returns 404 at `/` | Open `/login`. |
| Desktop application appears unchanged after updating | Stop the old Web UI process (identify it with `pgrep -af web_ui_manager.py`), relaunch and hard-refresh the browser. Do not stop a process you cannot identify. |
| USB list empty | Connect the adapter, run `python3 -m serial.tools.list_ports -v` in the project environment, check `dialout` and refresh the page. |
| USB adapter marked reserved | Follow the controlled reservation procedure above; do not remove the protection filter. |
| Firmware identification fails | Close other serial tools; check cable, power, 115200 baud and firmware compatibility. DTR/RTS are deasserted and the implementation allows a five-second startup delay. |
| Provisioning blocked by unknown monitoring state | Stop the managed backend and verify ownership/state; do not bypass the safety check. |
| System FAILED or UNAVAILABLE | Inspect Dashboard diagnostics and the user-unit journal. An existing backend owned by another configuration must be stopped safely before switching environments. |
| Missing readiness services after `git pull` | Rebuild the ROS workspace; restart the Web UI to load the updated environment. Do not infer a missing package from an assumed `site-packages` layout under symlink installation. |
| Printer status briefly not responding during fault pause | Check the physical printer. The controller may be waiting for pause confirmation; the UI cannot confirm protection during a timeout. A reported Paused state with restricted control is not a USB disconnect. See architecture known boundaries. |
| No authenticated heartbeat | Check actual receiver port, LAN reachability, Wi-Fi, device ID, applied configuration and current token. Power down, disconnect the programming adapter and power the ESP32 normally after saving. |
| Telegram polling ConnectionError | Check network/API access separately from the desktop app and verify configured credentials. |

Useful local diagnostics:

```bash
systemctl --user status fault-detector-monitoring.service --no-pager
journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager
curl --noproxy '*' http://127.0.0.1:5000/health
# Substitute the actual receiver address/port if different:
curl --noproxy '*' http://127.0.0.1:8080/health
```

Use the same ROS domain and environment as the application when checking `ros2 node list` or `ros2 service list`. Test-specific ROS domains and receiver ports are not production defaults. See the [installation guide](installation.md) for environment and update procedures.

## 8. Uninstall desktop integration

```bash
./software/server_ros/launcher/uninstall_launcher.sh
```

This removes desktop integration, not the application data or independent running monitoring service. Stop monitoring safely first if retiring the installation.
