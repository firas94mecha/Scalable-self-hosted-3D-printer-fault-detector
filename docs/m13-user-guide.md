# System configuration and operation

Scalable Self-Hosted 3D Printer Fault Detector — M13

## 1. Prerequisites and installation

The supported development environment is Ubuntu 24.04 LTS, ROS 2 Jazzy and Python 3.12. Prepare the server workspace and its `.venv` using the project's existing dependency setup. The ROS interfaces, server nodes, locally installed AI model (`best.pt`), Flask, PyYAML, PySerial, OpenCV, PyTorch and Ultralytics must be available. The ESP32-CAM must already have the project's compatible serial-provisioning firmware. The Web UI configures firmware; it does not flash it.

From the repository root, build the workspace in a clean terminal:

```bash
cd software/server_ros
source /opt/ros/jazzy/setup.bash
source .venv/bin/activate
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
python3 -m colcon build --symlink-install
source install/setup.bash
cd ../..
```

Keep the installation method consistent across builds. If switching from a normal copy installation to `--symlink-install`, stop ROS and the Web UI first and clean only the generated workspace `build/`, `install/` and `log/` directories before building again. Do not remove the virtual environment, source or configuration. This guide assumes dependencies are installed; it is not a standalone OS dependency installer.

Install desktop integration as the normal desktop user:

```bash
./software/server_ros/launcher/install_launcher.sh --with-polkit
```

The optional `--with-polkit` flag installs the policy needed for graphical Linux administrator authorization; that step uses `sudo`. Do not run the entire installer or the Web UI as root. The installer prepares missing private configuration files without overwriting an existing environment.

For USB access, check `id -nG` for membership in `dialout`. If necessary, run `sudo usermod -aG dialout "$USER"`, then log out of the desktop and log back in.

## 2. First launch

Open **3D Printer Fault Detector** from the Ubuntu application menu, or run:

```bash
./software/server_ros/launcher/launch_web_ui.sh
```

The management interface is local to the server: `http://127.0.0.1:5000/login`. Complete the first-run administrator setup using Linux authorization. Choose password protection or passwordless operation as appropriate for the trusted local desktop. The root URL `/` is not the login route. The launcher reuses an existing healthy Web UI process; it does not automatically start ROS or printer monitoring.

Default configuration is under `~/.config/fault-detector/`. The private `web.env` file selects the actual configuration and secrets paths. Existing installations may use different paths. Never commit credentials, administrator state or runtime snapshots to Git.

## 3. Guided setup

Open the dashboard's setup entry or `http://127.0.0.1:5000/wizard`.

| Step | Action |
| --- | --- |
| 1 — Register device | Choose a unique device ID (1–64 ASCII letters, numbers, underscores or hyphens), or continue an existing device. The internal monitor is created automatically. |
| 2 — Provision ESP32-CAM | Open serial provisioning, configure Wi-Fi, server address and device credentials, save and reset the ESP32. |
| 3 — Connectivity | Start/apply the backend and verify a fresh authenticated heartbeat. Verification waits at least 21 seconds; an unverified device can be left explicitly pending. |
| 4 — Printer | Optionally register and associate a Marlin or mock printer, or select monitor-only operation. |
| 5 — Detection | Configure spaghetti confidence, frame buffer, critical detection count and filament motion timeout. |
| 6 — Notifications | Choose PC, ESP32 buzzer and/or Telegram. Save and test Telegram credentials if required. |
| 7 — Review | Review, start/apply saved settings, verify current connectivity and open the dashboard. |

Each completed save is durable. Interrupted setup can be resumed by selecting the existing device. The wizard does not start a monitoring session or issue printer pause/resume/cancel commands merely by completing setup.

## 4. ESP32 serial provisioning

1. Ensure no active print depends on monitoring. End all monitoring sessions or stop the backend (recommended).
2. Connect the flashed ESP32 through a USB-to-serial adapter. Close Arduino Serial Monitor and other serial applications.
3. Register the target device under Devices, then open Provisioning and select it.
4. Click **Refresh USB adapters**. Choose the physically verified ESP32 adapter and confirm its identity. Click **Check firmware and read status**.
5. Set the Wi-Fi SSID/password and the server's reachable LAN IPv4 address or hostname. Obtain local addresses with `ip -4 -br addr`. The default receiver port is **8080**; use the configured port if different. Port 5000 is the local management UI, not the ESP32 receiver. Do not enter `localhost`, `127.0.0.1` or `0.0.0.0` as the ESP32's destination.
6. Generate and save the device credential and configuration. Explicitly approve any device identity replacement or credential rotation. The firmware persists settings in NVS.
7. Physically reset the ESP32. Disconnect the programming adapter if it conflicts with a configured printer path; power the ESP32 separately. Start/apply the ROS backend and verify the authenticated connection.

### Reserved USB adapters

CH340 and similar USB adapters may have identical non-unique `/dev/serial/by-id/` identifiers. A printer reservation can consequently resolve to the ESP32 adapter's current device path.

The provisioning page displays detected reserved ports and the associated printer IDs instead of silently hiding them. A reserved port is blocked while ROS is running or its state cannot be verified. To provision a conflicting adapter:

- Stop ROS and verify the System page says STOPPED.
- Physically disconnect the affected printer(s).
- Select the adapter and explicitly confirm both that it is the ESP32 and that the conflicting printers are disconnected.
- Identify compatible firmware before saving settings.

Saved printer definitions are preserved. For non-unique adapters, use the actual printer's dedicated `/dev/serial/by-path/` path where practical, and keep it in that physical USB socket. Check paths with `ls -l /dev/serial/by-id/ /dev/serial/by-path/`.

**Never allow an ESP32 programming adapter to occupy a configured active Marlin serial path.** The controller retries disconnected printers; an ambiguous identifier is not reliable physical device authentication. Exclusive serial access and firmware identification are additional checks, not a guarantee of correct physical identity.

## 5. Daily operation

Use Dashboard for live monitoring, Devices for registration and credentials, Printers for associations, Detection for thresholds, Notifications for alarms, System for ROS lifecycle, and Account for administrator settings.

Saved configuration changes do not silently restart ROS. Use **Apply saved settings / Restart** on System to apply changes. Device credential rotation/revocation is live rather than dependent on a restart. Confirm interruptions when sessions are active or their status is unknown.

Start the backend, wait for RUNNING and an authenticated device heartbeat, then explicitly start each desired monitoring session. The dashboard displays images, telemetry, faults and printer state for each device. Acknowledge alarms, physically fix the fault, reset as appropriate and explicitly resume a paused printer if safe. Ending monitoring or stopping/restarting the backend does not cancel physical printing. Closing the browser or Web UI does not stop the independent ROS service.

### Disconnected printer

A disconnected configured Marlin printer does not prevent the rest of the backend from starting. The controller attempts reconnection; other monitors can operate independently. When printer control is unavailable or unverified, the dashboard asks for explicit confirmation before starting monitoring. Fault detection and configured notifications can continue, but automatic pause and resume cannot be relied upon. A persistent control warning identifies degraded monitoring.

An already active monitoring session continues detecting faults if the printer link is lost. Reconnection does not automatically resume a print or replay missed pause commands. Check physical hardware and any current faults manually. Never leave a print unattended or treat this application as a safety-rated interlock.

### Notifications

Enable the desired alarm channels per device and apply saved settings. Telegram requires a reachable Bot API, valid bot token and chat ID. Use the Notifications or wizard credential test. Telegram Desktop need not be running. Do not include tokens in diagnostic logs, screenshots or issue comments. PC and buzzer alarms depend on their respective runtime connections and configured hardware.

## 6. Troubleshooting

| Symptom | Action |
| --- | --- |
| Browser returns 404 at `/` | Open `/login`. |
| Desktop application appears unchanged after updating | Stop the old Web UI process (identify it with `pgrep -af web_ui_manager.py`), relaunch and hard-refresh the browser. Do not stop a process you cannot identify. |
| USB list empty | Connect the adapter, run `python3 -m serial.tools.list_ports -v` in the project environment, check `dialout` and refresh the page. |
| USB adapter marked reserved | Follow the controlled reservation procedure above; do not remove the protection filter. |
| Firmware identification fails | Close other serial tools; check cable, power, 115200 baud and firmware compatibility. DTR/RTS are deasserted and the implementation allows a five-second startup delay. |
| Provisioning blocked by unknown monitoring state | Stop the managed backend and verify ownership/state; do not bypass the safety check. |
| System FAILED or UNAVAILABLE | Inspect System diagnostics and the user-unit journal. An existing backend owned by another configuration must be stopped safely before switching environments. |
| Missing readiness services after `git pull` | Rebuild the ROS workspace; restart the Web UI to load the updated environment. Do not infer a missing package from an assumed `site-packages` layout under symlink installation. |
| No authenticated heartbeat | Check actual receiver port, LAN reachability, Wi-Fi, device ID, applied configuration and current token. Reset the ESP32 after saving. |
| Telegram polling ConnectionError | Check network/API access separately from the desktop app and verify configured credentials. |

Useful local diagnostics:

```bash
systemctl --user status fault-detector-monitoring.service --no-pager
journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager
curl --noproxy '*' http://127.0.0.1:5000/health
# Substitute the actual receiver address/port if different:
curl --noproxy '*' http://127.0.0.1:8080/health
```

Use the same ROS domain and environment as the application when checking `ros2 node list` or `ros2 service list`. During isolated offline-kit tests the domain is 73 and receiver port normally 18080; these are not production defaults.

## 7. Uninstall desktop integration

```bash
./software/server_ros/launcher/uninstall_launcher.sh
```

This removes desktop integration, not the application data or independent running monitoring service. Stop monitoring safely first if retiring the installation.
