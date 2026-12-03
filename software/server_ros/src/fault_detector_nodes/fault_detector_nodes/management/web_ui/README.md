# Web UI Configuration — Issue #123

Configuration and onboarding interface for the **Scalable Self-Hosted 3D Printer Fault Detector** (M13).

This component provides a local, administrator-authenticated Flask interface for managing the saved **schema-v2** system configuration. It does **not** run fault detection, control printers directly, or apply configuration changes to an already-running ROS 2 graph.

## Historical Issue #123 implementation record

The feature list, layouts and API notes below describe the initial configuration
interface and may not reflect the final M13 API. For current behavior see the
[system architecture](../../../../../../../docs/m13-architecture.md).

### Implemented functionality

- Administrator password login, cookie-based session, logout, and CSRF protection for state-changing requests.
- Browser pages for login, a configured-system overview, and configuration forms.
- ESP32-CAM device registration, with automatic creation of one uniquely named monitor per device.
- Printer configuration registration for `marlin`, `mock`, and `none` backends.
- Association or disassociation of a configured printer and a monitor; each printer can be associated with at most one monitor.
- Partial updates to per-monitor alarm and detection settings.
- Validation of identifiers, required fields, types, allowed values, and cross-field constraints.
- Atomic YAML replacement on successful changes; no write for unchanged alarm/detection or association requests.
- Shared in-process lock for configuration writes from the Flask API.

## Design and data model

The saved configuration uses **schema version 2**, with separate `devices`, `monitors`, and `printers` sections:

```text
ESP32-CAM device ──(required, 1:1)──> monitor ──(optional)──> printer
```

Each registered device has exactly one monitor. A monitor can have `printer_id: null` to support camera-only fault monitoring. Printer configurations are independent and may be registered before association.

- **`management/config_manager.py`** owns YAML loading, validation, configuration mutations, and atomic saving.
- **`management/web_ui_manager.py`** owns Flask routes, authentication, CSRF, HTTP responses, and configuration-write synchronization.
- **`management/web_ui/templates/`** contains HTML pages.
- **`management/web_ui/static/css/`** and **`static/js/`** contain frontend assets.

The Flask application is separate from the ROS 2 monitoring pipeline. Changes are saved to disk; **restart the relevant ROS 2 processes to apply them**. The API's `restart_required` flag describes whether *that request* changed the saved configuration; it is not a persistent record of pending restarts.

## Project layout

Paths below are relative to the `fault_detector_nodes/fault_detector_nodes/` Python package directory:

```text
management/
├── config_manager.py
├── web_ui_manager.py
└── web_ui/
    ├── README.md
    ├── templates/
    │   ├── login.html
    │   ├── dashboard.html
    │   └── configuration.html
    └── static/
        ├── css/
        │   ├── style.css
        │   └── configuration.css
        └── js/
            ├── login.js
            ├── dashboard.js
            └── configuration.js
```

## Setup and local development

Use the current [installation guide](../../../../../../../docs/installation.md).
From the repository root, after installation, run:

```bash
bash software/server_ros/launcher/start_web_ui.sh
```

Open `http://127.0.0.1:5000/login`. Complete administrator setup through the
supported first-run authorization flow. Do not manually generate password hashes
or signing keys using the old Issue #123 environment-variable recipe. The private
installation environment and administrator state are maintained separately from Git.

The Web UI is localhost-only. Its lifecycle API starts/stops the independent
managed ROS backend; saving configuration does not silently apply it. See the
[current operation guide](../../../../../../../docs/m13-user-guide.md) and
[administrator security](../../../../../../../administrator-security.md).

## Configuration API

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Application health response (not ROS health). |
| `GET` | `/csrf-token` | Obtain session CSRF token. |
| `GET` | `/session` | Check login session. |
| `POST` | `/login` | Authenticate administrator. |
| `POST` | `/logout` | End administrator session. |
| `GET` | `/api/v1/config` | Read validated saved configuration. |
| `POST` | `/api/v1/devices` | Register device and create monitor. |
| `POST` | `/api/v1/printers` | Register printer configuration. |
| `PATCH` | `/api/v1/monitors/<monitor_id>/printer` | Associate or disassociate printer. |
| `PATCH` | `/api/v1/monitors/<monitor_id>/alarms` | Partially update alarm preferences. |
| `PATCH` | `/api/v1/monitors/<monitor_id>/detection` | Partially update detection thresholds. |

All configuration endpoints require an authenticated session; state-changing requests also require `X-CSRF-Token`.

Example registration payloads:

```json
{"device_id": "printer-client-03"}
```

```json
{"printer_id": "printer03", "backend": "mock"}
```

```json
{"printer_id": "printer01"}
```

To remove an association, send `{ "printer_id": null }` to the monitor's printer endpoint. Alarm and detection `PATCH` requests update only the specified fields.

Example partial updates:

```json
{"telegram": true, "pc": false}
```

```json
{
  "spaghetti": {"critical_spaghetti_confidence": 0.9},
  "filament": {"filament_motion_timeout_ms": 30000}
}
```

Validated detection fields: `critical_spaghetti_confidence` (finite, `0 < x <= 1`), `spaghetti_frame_buffer_size` (positive integer), `critical_spaghetti_count` (positive integer not exceeding the buffer size), and `filament_motion_timeout_ms` (positive integer). Alarm keys are `telegram`, `buzzer`, and `pc`, with Boolean values.

## Validation and test coverage

Completed functional tests, including browser-level verification, covered:

- Valid device registration; unique monitor creation; duplicate/invalid device rejection; YAML persistence.
- Marlin, Mock, and None printer registration; invalid backend/connection settings; duplicate rejection.
- Printer association, reassociation after release, removal, conflicts, and unchanged requests.
- Partial alarm edits, persistence, rejection of unsupported keys and non-Boolean values.
- Partial detection edits, preservation of omitted fields, rejection of invalid types/ranges and cross-field violations.
- Session login, CSRF enforcement, unauthenticated API requests, and browser navigation.
- Configuration forms calling the intended API endpoints; invalid inputs rejected without changing YAML.
- Packaging of HTML/CSS/JavaScript via `setup.py`, `colcon` build, installed resource check, and Python module import check.

Run the Python test entry point using a **disposable config file**:

```bash
python3 -m fault_detector_nodes.management.web_ui_manager --test
```

Individual integration tests used temporary YAML files. Do **not** run state-changing tests against a live production configuration.

**Not covered by these checks:** cross-process file locking, a full concurrent-request stress test, and production HTTPS deployment.

## Deliberate limitations and follow-up work

- **Issue #124 — Multi-Printer Monitoring Dashboard:** live ESP32-CAM connectivity, recent camera frames, printer state, current faults/alarms, and safe operator actions through a separate ROS 2 adapter. The existing dashboard is a *saved-configuration overview*, not live health reporting.
- **M13 UI/UX refinement issue (planned):** improved onboarding, form clarity, navigation, validation feedback, responsive layout, and consistent dashboard design.
- YAML changes are applied on ROS 2 restart; no automatic node lifecycle/restart mechanism is provided by this issue.
- In-process locking assumes a single configuration-writing web application process; it does not protect against external editors or separate writer processes.

## Completion status

**Issue #123: functionally complete**, based on the reported automated and browser integration tests. The remaining live monitoring functionality and visual refinement are tracked separately.
