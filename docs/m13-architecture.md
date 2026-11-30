# M13 — System configuration and user interface

## Scope

M13 adds a device-first local management application to the existing multi-client ROS 2 fault detector. It keeps the existing device/monitor/printer mapping, detection pipelines and alarm architecture. It does not replace the printer firmware or become a general print-job manager.

## Architecture

```text
Ubuntu desktop launcher
  └── Local Web UI (Flask, administrator authentication, CSRF)
        ├── ConfigManager / SecretsManager / DeviceCredentialManager
        ├── ROSSystemManager ── user systemd unit ── ROS launch
        │     ├── applied configuration and optional secret snapshots
        │     ├── HTTP receiver and alarm manager (global)
        │     └── per-monitor vision, filament, motion, fault manager
        │           └── optional printer controller
        ├── DashboardROSAdapter ── current ROS runtime generation
        ├── Serial provisioning ── USB ── ESP32 NVS
        └── Guided wizard ── existing configuration/provisioning APIs
```

Each registered device has its own monitor namespace. Printer association is optional; a mock backend is available for tests. The local Web UI and LAN-facing ESP32 receiver are separate HTTP applications. The device receiver authenticates devices with their registered credentials; browser administrator authentication is separate.

## Configuration and lifecycle

- `ConfigManager` validates the schema-version-2 configuration. Device registration creates a monitor; printer association, detection and notification settings are managed independently.
- Saved settings remain distinct from the applied runtime snapshot until explicit start/restart. Runtime snapshots and unit invocation metadata reside in `.ros-runtime` beside the selected configuration file. Device credentials are managed live; token hashes, not recoverable plaintext device tokens, are stored on the server.
- `ROSSystemManager` owns one `fault-detector-monitoring.service` user unit per Linux user. No root ROS process or arbitrary shell command is needed. A private lifecycle lock serializes cooperating start/stop/restart and provisioning operations. Active unit ownership is checked against configuration, credentials and invocation ID. An external ROS launch is not automatically adopted or terminated.
- Readiness checks require the active unit, expected unique ROS nodes and services, and the receiver health response. The presence of `printer/ready` is not proof of a physical printer connection. Printer availability is verified separately. Unexpected child-process crashes still trigger launch-wide shutdown; known printer connection failures are recoverable.
- A successful shutdown must be verified; stale DDS discovery entries may delay verification. The shutdown fix extends the discovery window to 30 seconds and permits recovery from a latched shutdown verification error after successful shutdown is established. It does not ignore a genuine restart or stop failure.
- Dashboard subscriptions and images are bound to the applied runtime generation. New sessions are explicit; stop/restart ends monitoring without cancelling or automatically resuming physical prints.

## Serial provisioning and security

Relevant modules: `management/serial_provisioner.py`, `management/provisioning_routes.py`, the provisioning template and JavaScript. The wizard reuses the same page.

The server enumerates USB serial adapters with PySerial, validates the selected path, and uses an exclusive 115200-baud serial connection with DTR/RTS deasserted. A five-second stabilization delay precedes identification. The existing firmware protocol is checked with `PING`, `HELP` and `STATUS`. Validated fixed commands configure Wi-Fi, server endpoint, device identity and token; `SAVE` acknowledges persistence to NVS. User reset and a fresh authenticated heartbeat complete verification.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/provisioning/ports` | Enumerate adapters, reservation metadata, local addresses and receiver settings |
| `POST /api/v1/provisioning/probe` | Check selected adapter and compatible firmware |
| `POST /api/v1/devices/<device_id>/provisioning` | Save device settings and credential with explicit replacement consent |
| `POST /api/v1/devices/<device_id>/provisioning/verify` | Verify fresh authenticated connectivity |

The routes require administrator authentication; mutations require CSRF protection. No Wi-Fi password, token or raw sensitive serial command is returned in a status response. The server commits the generated credential hash after acknowledged firmware SAVE. Device persistence and server persistence are not a distributed atomic transaction; retry/reprovision with explicit rotation after an uncertain result.

The original reservation filter silently hid ports whose canonical path matched a saved/applied Marlin definition. During real integration testing, a non-unique CH340 by-id path resolved to the ESP32 adapter. The corrected API returns reservation metadata (`reserved_by`, `selectable`). A reserved adapter may be used only with verified stopped ROS, no active/unknown sessions and explicit physical-device/reservation confirmation. Probe and save recheck these conditions under the shared lifecycle lock. Active or unverified ROS cannot authorize a reserved-port override. Normal non-reserved provisioning still requires verified safe session state.

This is not cryptographic USB identity verification. Physically distinguish printer and ESP32 adapters; use dedicated physical USB paths when identifiers are ambiguous. A live Marlin controller must never be allowed to reconnect to a conflicting ESP32 adapter.

## Printer connection failure isolation

A missing Marlin serial port formerly raised `PrinterConnectionError` during node construction. The launch-wide exit policy could then shut down every monitor. This is corrected by keeping the controller alive for recoverable connection failures and retrying through a background connection attempt (five-second retry timer). Connection status and readiness are reported independently of ROS graph presence.

The HTTP receiver checks fresh printer readiness for normal monitoring starts. For explicitly accepted degraded monitoring, the existing HTTP start operation accepts the literal boolean `allow_without_printer_control: true` and invokes the separate per-monitor ROS Trigger `monitoring/start_without_printer_control`. The normal `monitoring/start` service remains guarded; no ROS message schema change is needed. Missing, stale or false readiness cannot silently authorize normal monitoring. The frontend asks for confirmation, including after an explicit stale-readiness rejection, but does not automatically retry ambiguous failures.

An active session continues detecting faults during loss of control; the dashboard presents an explicit warning. Disconnected pause/resume operations cannot be treated as successful. Reconnection never automatically resumes a print or replays missed pause commands. Confirmed degraded monitoring is consent to unavailable control, not a permanent manual mode: verified automatic control can return after reconnection. There is a bounded polling/detection race, and none of these features constitutes a safety-rated interlock.

## Verification record

Integration work performed in November 2026 on Ubuntu/Jazzy laptop and main workstation. The project maintainer reported the following acceptance checks passed:

| Area | Acceptance evidence |
| --- | --- |
| Lifecycle | Start/stop/restart, Web UI independence, shutdown verification fix |
| Configuration | Saved/applied changes and explicit application |
| Provisioning | A–F: USB detection, confirmation, firmware identification, save, authenticated connectivity and reserved-port rejection while running; installed desktop launcher tested |
| Printer disconnection | Backend survives unavailable Marlin, reconnection, explicit degraded-monitoring confirmation, independent monitor operation |
| Guided setup | W1–W5: first-run administrator, seven-step wizard, functional monitoring, interrupted setup, monitor-only/device isolation |
| Final checks | Maintainer reported all remaining checks passed |

Development packages also recorded simulated unit/API/JS regression results. The latest degraded-monitoring patch recorded 20 Python printer/receiver tests, 7 route/adapter tests and 8 mocked JavaScript checks passing. These are simulation results, not substitutes for physical testing. No complete final test transcript or clean-machine installer log was supplied with the final status; the table records the maintainer's reported outcome rather than an independent reproduction.

### Repeatable regression commands

Run from the repository root after sourcing the current built environment. Review the tests before executing them on a machine with real hardware. Keep printers idle and use temporary configurations or mocks.

```bash
source software/server_ros/launcher/load_environment.sh
M=software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management
for test in test_admin_flask.py test_admin_graphical_routes.py \
    test_admin_graphical_auth.py test_admin_web_security.py \
    test_ros_system_manager.py test_system_api.py test_printer_fault_gate.py \
    test_configuration_lifecycle.py test_serial_provisioner.py \
    test_provisioning_api.py test_frontend_contract.py test_wizard_api.py \
    test_printer_disconnect.py test_monitoring_confirmation.py; do
    python3 "$M/$test" || break
done
python3 software/server_ros/launcher/test_bootstrap_local_config.py
# If Node.js is installed:
node "$M/test_monitoring_confirmation.js"
```

The isolated offline-kit launcher may be used for wizard/regression testing with a fresh private directory and ROS domain 73. Stop the production backend and Web UI first: isolated and normal installations share the same user-systemd unit name and web port. Export `FD_TRAIN_TEST_DIR` or supply it inline to the launcher; a shell-only assignment on a preceding line is not inherited. Keep in mind that an isolated server does not isolate physical ESP32 NVS: reprovision the device for production afterward, rotating credentials explicitly if needed.

## Known boundaries

- Local desktop management, not a public remote administration service; use a trusted network for the ESP32 receiver.
- One managed ROS backend per Linux user; no automatic adoption of arbitrary external launches.
- No automatic printer cancellation or resume, no automatic replay of missed pause commands.
- Unexpected node crashes can still stop the entire launch; only recoverable printer connection failures are isolated by this change.
- No automatic rollback of an unsuccessful configuration restart or atomic transaction across ESP32 and server credential stores.
- USB identifiers can be non-unique. The reservation override depends on explicit physical confirmation and verified stopped ROS.
- Full dependency installation and deployment on a clean OS require the project's broader installation procedure.
