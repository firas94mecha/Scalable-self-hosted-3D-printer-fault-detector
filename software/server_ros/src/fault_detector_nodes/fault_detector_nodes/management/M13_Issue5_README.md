# M13 — Multi-Monitor Web Dashboard

Web management and live monitoring interface for the **Scalable Self-Hosted 3D Printer Fault Detector**.

This README documents the web interface delivered for **GitHub Issue #124 — Multi-Printer Monitoring Dashboard**. It is intended to live at:

```text
software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management/README.md
```

The dashboard is a lightweight Flask application connected to ROS 2 Jazzy through a dedicated `DashboardROSAdapter`. It supports multiple ESP32-CAM monitoring clients and optional printer controllers.

## Features

- **Device-first registration:** each registered ESP32-CAM device is assigned a monitor; associating a physical printer is optional.
- **Multi-monitor dashboard:** independent cards with device connectivity, camera previews, fault indicators, alarm status, and printer state.
- **Live camera previews:** latest JPEG per monitor, with metadata and freshness checks. The browser polls approximately every **5 seconds**; images older than **15 seconds** are not presented as live.
- **Fault monitoring:** spaghetti, runout, tangle, and stuck states.
- **Alarm monitoring and acknowledgment:** shows current alarms and their acknowledgment state; acknowledgment does not clear the underlying fault.
- **Manual controls:** reset monitored faults and request printer resume as **separate, explicit actions**.
- **Optional printer control:** supports configured `marlin` and `mock` controller backends. Monitors without an associated printer remain usable without a printer controller.
- **Configuration page:** register devices/printers, associate monitors, and update alarm and detection settings in schema-v2 YAML.
- **Access controls:** authenticated dashboard/API, CSRF checks on state-changing endpoints, and confirmation prompts for fault reset and resume.

The web dashboard does **not** automatically cancel or resume a print. A fault reset does not resume the printer. The existing printer-controller resume workflow may also request a fault reset, as implemented by the controller node.

## Architecture

```text
ESP32-CAM devices
      │  JPEG + telemetry over HTTP
      ▼
HTTP Receiver (global ROS 2 node)
      │
      ├── /monitor01/image/compressed ─┐
      ├── /monitor02/image/compressed ─┤
      └── /monitorNN/image/compressed ─┤
                                     ▼
                           DashboardROSAdapter
                           (ROS executor thread)
                                     │
                   service calls + latest JPEG cache
                                     │
                                     ▼
                               Flask UIManager
                                     │
                                     ▼
                        Browser: /dashboard

Other ROS services:
  Global:      /get_client_status, /get_alarm_status, /acknowledge_alarm
  Per monitor: /<monitor_id>/get_active_faults, /<monitor_id>/fault_reset
  Optional:    /<monitor_id>/printer_status, /<monitor_id>/resume_printer
```

The Flask process hosts a ROS node and runs a `SingleThreadedExecutor` in a separate thread. Camera subscriptions are created for the monitors configured at startup. A thread-protected cache stores only the latest JPEG and metadata for each monitor. Flask retrieves ROS service results using asynchronous requests with bounded waiting.

**Configuration is not applied live.** After changing registered devices, printer associations, or detection/alarm settings, restart the relevant ROS 2 system and the dashboard process as needed.

## Project files

```text
management/
├── web_ui_manager.py               # Flask routes, authentication, configuration and API
├── dashboard_ros_adapter.py        # ROS clients, image subscriptions and latest-image cache
└── web_ui/
    ├── templates/
    │   ├── login.html
    │   ├── dashboard.html
    │   └── configuration.html
    └── static/
        ├── css/
        │   ├── style.css
        │   ├── dashboard.css
        │   └── configuration.css
        └── js/
            ├── login.js
            ├── dashboard.js
            └── configuration.js
```

## Requirements

- Ubuntu 24.04 LTS with **ROS 2 Jazzy**.
- A built `software/server_ros` workspace with `fault_detector_interfaces` and `fault_detector_nodes`.
- The project's existing Python virtual environment and dependencies (including Flask, PyYAML, `rclpy`, and generated ROS interfaces).
- A valid **schema-v2 YAML configuration** containing `server`, `devices`, `monitors`, and `printers`.
- For Telegram alerts: configured bot credentials in the protected secrets YAML file and Telegram enabled for the relevant monitor **in the configuration used by ROS at launch**.

## Start the system (development setup)

All examples assume the repository is located at `~/Fault-Detector`. Adjust the path if needed.

### 1. Activate the workspace

```bash
cd ~/Fault-Detector/software/server_ros
source /opt/ros/jazzy/setup.bash
source install/setup.bash
source .venv/bin/activate
```

If ROS interfaces were changed and have not yet been built, rebuild the workspace according to the repository's normal ROS 2 build workflow, then source `install/setup.bash` again.

### 2. Select one shared configuration file

**Important:** Flask and the ROS launch must use the **same** YAML configuration. During development, the current Flask code reads the environment variable `FAULT_DETECTOR_CONFIG_FILE_TEST`; do not silently substitute a different variable.

```bash
export FAULT_DETECTOR_CONFIG_FILE_TEST="$HOME/Fault-Detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/config (Copy).yaml"
```

The filename above is the tested example, not a requirement. You can point it to another valid YAML file.

### 3. Start ROS 2 (terminal A)

```bash
cd ~/Fault-Detector/software/server_ros
source /opt/ros/jazzy/setup.bash
source install/setup.bash
source .venv/bin/activate

# Set or copy the same path in this terminal:
export FAULT_DETECTOR_CONFIG_FILE_TEST="$HOME/Fault-Detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/config (Copy).yaml"

ros2 launch fault_detector_nodes launch.py \
  config_file:="$FAULT_DETECTOR_CONFIG_FILE_TEST"
```

`launch.py` also accepts `secrets_file:=<path>` and has its own default for that argument. The default ROS `config_file` path may differ from Flask's path, so **pass it explicitly**.

### 4. Start the web dashboard (terminal B)

```bash
cd ~/Fault-Detector/software/server_ros
source /opt/ros/jazzy/setup.bash
source install/setup.bash
source .venv/bin/activate

export FAULT_DETECTOR_CONFIG_FILE_TEST="$HOME/Fault-Detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/config (Copy).yaml"

# These must be set securely in your environment:
# FAULT_DETECTOR_ADMIN_PASSWORD_HASH
# FAULT_DETECTOR_WEB_SECRET_KEY

cd src/fault_detector_nodes/fault_detector_nodes/management
python3 web_ui_manager.py
```

Open `http://127.0.0.1:5000/login`, authenticate, and navigate to:

- `/dashboard` — live monitoring and controls.
- `/configuration` — persisted system configuration.

The included Flask development server binds to `127.0.0.1` and is **not a production deployment**. Do not expose it directly to an untrusted network. The current development configuration also uses `SESSION_COOKIE_SECURE=False`; use HTTPS and an appropriate production setup before remote access.

## Configuration model

The schema-v2 configuration uses the relationships:

```text
device ID ──> monitor ID ──> optional printer ID ──> controller backend
```

Example (illustrative; preserve the full detection/alarm settings required by the schema):

```yaml
devices:
  printer-client-01:
    monitor_id: monitor01
monitors:
  monitor01:
    printer_id: printer01
    # detection: ...
    # alarms: ...
printers:
  printer01:
    backend: mock  # or marlin / none
```

A monitor without a printer has `printer_id: null`. No printer-controller node is required for that monitor. For an associated printer using `backend: none`, printer control is disabled.

The `/configuration` page **persists** changes and displays a restart-required indication when applicable. It does not reconfigure running ROS nodes automatically.

## HTTP API

All monitor IDs and device IDs below are path parameters. Monitoring and configuration APIs require authentication.

### Monitoring (GET)

| Endpoint | Response |
|---|---|
| `/api/v1/config` | Saved configuration |
| `/api/v1/devices/<device_id>/status` | Device connectivity: `receiving`, `stale`, `never_seen` |
| `/api/v1/monitors/<monitor_id>/image` | Fresh `image/jpeg` (200), or no image (204) |
| `/api/v1/monitors/<monitor_id>/image/metadata` | Frame ID, capture uptime, reception time, age and `fresh`/`stale`/`never_seen` state |
| `/api/v1/monitors/<monitor_id>/faults` | `spaghetti`, `runout`, `tangle`, `stuck` flags |
| `/api/v1/monitors/<monitor_id>/alarms` | Alarm flags, `known`, `acknowledged` |
| `/api/v1/monitors/<monitor_id>/printer/status` | Printer association, operational status and connection status |

Device connectivity and cached-image freshness are **different** observations. An image can be stale even when a device is connected. The JPEG endpoint returns `Cache-Control: no-store` to discourage browser caching.

### State-changing operations

| Method and endpoint | Purpose |
|---|---|
| `POST /api/v1/monitors/<monitor_id>/alarms/acknowledge` | Acknowledge alarms; **does not reset faults** |
| `POST /api/v1/monitors/<monitor_id>/faults/reset` | Reset active fault state; **does not resume printer** |
| `POST /api/v1/monitors/<monitor_id>/printer/resume` | Explicit user-requested printer resume |
| `POST /api/v1/devices` | Register device and monitor |
| `POST /api/v1/printers` | Register a printer |
| `PATCH /api/v1/monitors/<monitor_id>/printer` | Associate or unassociate a printer |
| `PATCH /api/v1/monitors/<monitor_id>/alarms` | Save alarm channel settings |
| `PATCH /api/v1/monitors/<monitor_id>/detection` | Save detection settings |

All state-changing endpoints require an authenticated session and the `X-CSRF-Token` header obtained from `GET /csrf-token`.

Common HTTP outcomes include: `200` success, `202` resume request accepted (not physical completion), `204` no fresh JPEG, `401` not authenticated, `403` invalid/missing CSRF token, `404` unknown identifier, `409` rejected operation or changed configuration, `503` unavailable ROS service/controller, and `504` ROS response timeout.

**Resume safety:** a controller outcome of `accepted` means the request was accepted, not that the printer has physically resumed. Check printer status afterward. Before manually resuming, ensure the underlying print fault has been resolved.

## Telegram notifications

Telegram messages are sent by the global **AlarmManager**, not by the Flask dashboard. Telegram notification settings are loaded when the ROS launch starts. Enabling Telegram in the saved web configuration is **not sufficient** until ROS is restarted with that same YAML file.

To inspect the running AlarmManager settings:

```bash
ros2 param get /alarm_manager alarm_settings
```

To select the intended configuration explicitly:

```bash
ros2 launch fault_detector_nodes launch.py config_file:="$FAULT_DETECTOR_CONFIG_FILE_TEST"
```

The protected secrets YAML uses these keys (illustrative placeholders only):

```yaml
telegram:
  bot_token: "<BOT_TOKEN>"
  chat_id: "<CHAT_ID>"
```

Do not commit this file or publish actual bot tokens. `SecretsManager` rejects group/other permissions on the secrets file (for example, use `chmod 600 <secrets-file>`).

Notifications are triggered by **new active fault events**, not merely by selecting the Telegram checkbox. Alarm acknowledgment is separate from fault reset.

## Troubleshooting

| Symptom | Check |
|---|---|
| Telegram enabled in UI but no notifications | Compare Flask's YAML file with the ROS `config_file` launch argument; inspect `ros2 param get /alarm_manager alarm_settings` and AlarmManager logs. |
| Printer status returns `503` | The configured printer-controller ROS node/service may be unavailable; for Marlin, confirm the physical serial connection and controller startup. |
| Monitor shows no current JPEG | Check ESP32-CAM connectivity, `/monitorXX/image/compressed`, ROS publisher/subscriber QoS, and metadata freshness. A 204 response can mean no frame yet or a stale frame. |
| Printer-control request returns `409` after a config change | Restart with the intended configuration so running nodes and saved associations match. |
| New monitor appears in configuration but has no ROS data | Restart ROS and Flask to create the monitor-specific nodes and subscriptions. |
| Authentication/CSRF errors | Sign in again and ensure state-changing requests include `X-CSRF-Token`. |

Useful ROS checks:

```bash
ros2 node list
ros2 service list
ros2 topic list
ros2 topic info /monitor01/image/compressed --verbose
```

## Verification and limitations

During M13 Issue #124 development, the following were **reported as passing** on Ubuntu: live dashboard monitoring and image display; multi-monitor routing; fault/alarm status; authenticated API access and CSRF rejection; alarm acknowledgment; fault reset; mock-printer resume; monitor-only protection; unavailable-controller responses; and in-process configuration-change safeguards. The Telegram configuration mismatch was diagnosed by comparing the ROS launch file and Flask configuration sources.

The following are **not fully verified** and should remain separate follow-up work:

- Physical Marlin resume/pause when the actual printer is connected.
- A startup-time guarantee that Flask and ROS loaded identical configuration (the existing resume check compares the Flask process's startup snapshot to its current saved file).
- Extended disconnect/reconnect, stale-image, load and multi-client soak testing.
- Production deployment/security hardening for remotely accessible web UI.

## Scope

This README covers the web-management and monitoring dashboard components developed for **Issue #124**. It does not claim completion of every other M13 milestone item or general-purpose printer management functionality.
