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
        └── Quick Wizard ── shared provisioning / configuration APIs
```

Each registered device has its own monitor namespace. Printer association is optional; a mock backend is available for tests. The local Web UI and LAN-facing ESP32 receiver are separate HTTP applications. The device receiver authenticates devices with their registered credentials; browser administrator authentication is separate.

## Configuration and lifecycle

- `ConfigManager` validates the schema-version-2 configuration. Device registration creates a monitor; printer association, detection and notification settings are managed independently. Printer definition updates use `PATCH /api/v1/printers/<printer_id>` with expected and replacement definitions under the configuration lock, rejecting stale edits without modifying the applied snapshot.
- Saved settings remain distinct from the applied runtime snapshot until explicit start/restart. Runtime snapshots and unit invocation metadata reside in `.ros-runtime` beside the selected configuration file. Device credentials are managed live; token hashes, not recoverable plaintext device tokens, are stored on the server.
- `ROSSystemManager` owns one `fault-detector-monitoring.service` user unit per Linux user. No root ROS process or arbitrary shell command is needed. A private lifecycle lock serializes cooperating start/stop/restart and provisioning operations. Active unit ownership is checked against configuration, credentials and invocation ID. An external ROS launch is not automatically adopted or terminated.
- Readiness checks require the active unit, expected unique ROS nodes and services, and the receiver health response. The presence of `printer/ready` is not proof of a physical printer connection. Printer availability is verified separately. Unexpected child-process crashes still trigger launch-wide shutdown; known printer connection failures are recoverable.
- A successful shutdown must be verified; stale DDS discovery entries may delay verification. The shutdown fix extends the discovery window to 30 seconds and permits recovery from a latched shutdown verification error after successful shutdown is established. It does not ignore a genuine restart or stop failure.
- Dashboard subscriptions and images are bound to the applied runtime generation. New sessions are explicit; stop/restart ends monitoring without cancelling or automatically resuming physical prints.

## Refined Web UI

Authenticated pages inherit `base.html`; primary navigation is Dashboard, Configuration and Account. The Dashboard embeds the existing lifecycle controls and diagnostics. The old `/system` route is retained for compatibility. Configuration has four sections and independent per-device forms; printer definitions are editable without altering associations. Token issuance/rotation/revocation controls are no longer exposed in the ordinary UI: USB provisioning generates/replaces credentials and device removal revokes them. The authenticated credential APIs remain available for compatibility.

The current Quick Wizard is a five-step, new-device-only workflow: registration, embedded provisioning, optional printer association, notifications and review/finish. It verifies stop before printer configuration; Finish coordinates start/apply/readiness and requires a fresh authenticated heartbeat before opening Dashboard. Earlier intermediate connectivity steps were consolidated. Finish cannot succeed without fresh authenticated connectivity. Advanced detection defaults are created by ConfigManager and edited separately in Configuration. Interrupted setup leaves durable saved settings accessible through Configuration.

The current browser assets are local, plain HTML/CSS/JavaScript with shared styling and responsive layouts. The Dashboard retains a decoded fresh camera frame while the next frame loads, expires it at the original deadline, and clears runtime-bound data on generation changes. Unknown or incomplete data is not displayed as verified healthy. Mock control is explicitly simulated. A paused printer may report restricted control; an unavailable status service remains unverified, with any last reported state identified separately.

## Serial provisioning and security

Relevant modules: `management/serial_provisioner.py`, `management/provisioning_routes.py`, the provisioning template and JavaScript. The standalone provisioning page and wizard share embedded fields and JavaScript.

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

## Printer discovery and optional verification

`GET /api/v1/printer-ports` uses USB enumeration without opening hardware. The reusable printer selector groups aliases per physical adapter, prefers stable `by-path` aliases, displays saved/applied reservations and allows manual paths for offline equipment. Guided disconnect/reconnect detection requires verified stopped backend and rejects ambiguous inventory changes. Physical confirmation is still required; enumeration alone cannot identify printer firmware.

`POST /api/v1/printer-ports/verify` requires authentication, CSRF, explicit idle-printer confirmation, verified shutdown and the shared lifecycle/configuration lock. The selected path is rechecked against current inventory and reservations. `printer_serial_verification.py` requests exclusive serial access, rechecks identity and sends only `M115`. Opening a serial port may reset a board. Verification is optional, does not alter saved settings, and does not guarantee future control readiness. Reservation information in discovery is advisory; manual paths retain existing validation. The same picker is used for registration, editing and Quick Wizard.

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
| Guided setup | W1–W5: first-run administrator, earlier seven-step wizard (subsequently refined to six steps), functional monitoring, interrupted setup, monitor-only/device isolation |
| Final checks | Maintainer reported all remaining checks passed |

Development packages also recorded simulated unit/API/JS regression results. The latest degraded-monitoring patch recorded 20 Python printer/receiver tests, 7 route/adapter tests and 8 mocked JavaScript checks passing. These are simulation results, not substitutes for physical testing. No complete final test transcript or clean-machine installer log was supplied with the final status; the table records the maintainer's reported outcome rather than an independent reproduction.

### December 2026 refinement record

The maintainer accepted the incremental UI, lifecycle panel, monitor cards, Configuration, printer discovery/verification, Quick Wizard and accessibility stages during development. These are reported local acceptances, not a complete hardware regression transcript. The final cumulative automated checks and outstanding local acceptance steps are recorded in [m13-refinement-acceptance.md](m13-refinement-acceptance.md). The optional Windows preview was dropped when development moved exclusively to Ubuntu.

### Repeatable regression commands

Run from the repository root in the existing Ubuntu/Jazzy environment. Review the tests, keep printers idle and stop monitoring safely first. The runner isolates paths including administrator state and uses temporary configurations, mocks and local Flask test clients; it does not operate a physical printer.

```bash
source software/server_ros/launcher/load_environment.sh
M=software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management
bash "$M/run_m13_regression.sh"
# Additional detection, receiver, Telegram and C++ tests only:
bash "$M/run_m13_regression.sh" --pipeline
# Optional browser suite (requires Playwright, Jinja2 and Chromium):
bash "$M/run_m13_regression.sh" --browser
# Or use an independent browser test virtual environment:
BROWSER_PYTHON="$HOME/.local/share/fault-detector-tests/browser-venv/bin/python" \
    bash "$M/run_m13_regression.sh" --browser
```

The runner includes the migrated schema-v2 ConfigManager tests, credential and removal regressions, Flask/API tests, ROS-import tests and JS checks. The runner also includes receiver authentication, HTTP lifecycle, Telegram polling, pulse transport, preparation-aware arming, monitoring-session and host C++ tachometer tests. The runner includes the device credential store, stuck-protection status and dashboard tests, and desktop-notification test handler. Each unittest suite fails if it skips tests or runs no tests. The ConfigManager pytest suite runs separately. The C++ test requires `g++`; the management JavaScript tests require Node.js (no npm dependencies). Bootstrap, installer unit and live ROS process tests have a separate release-validation entry point (below). Browser tests use simulated responses, not physical hardware. They can run using `BROWSER_PYTHON` from a separate virtual environment containing Jinja2 and Playwright, with Chromium installed through Playwright or selected via `CHROMIUM_PATH`. The existing browser fixtures run with Chromium sandboxing disabled; only use them with trusted local project sources, never as root. These development tools are not required for normal server installation.

### Installation and live receiver regression

From the repository root, run the installer unit tests (requires Python with PyYAML, but no ROS, Node.js or browser):

```bash
bash software/server_ros/tools/run_installation_regression.sh --unit
```

This runs mocked prerequisite checks, private bootstrap tests and read-only private-installation validation against temporary fixtures. It does not invoke the installer, APT or sudo. The default interpreter is `/usr/bin/python3`; set `UNIT_PYTHON` to an absolute executable path if needed.

For actual ROS receiver-process validation, first build the current workspace, stop normal monitoring and keep physical printers idle:

```bash
bash software/server_ros/tools/run_installation_regression.sh --ros-process
```

This uses the workspace venv and ROS Jazzy overlay with an isolated home, default DDS configuration, localhost discovery in domain 87 and temporary receiver ports and credentials. It does not source private `web.env`, launch the full monitoring backend or use hardware. Ensure no other application is using the test domain. An environment requiring special DDS settings may need separate diagnosis; this test deliberately does not inherit workstation-specific profiles.

The full installation/reinstall/recovery regression is separate: on a retained, isolated CPU installation created with the current cumulative source, run `test_install_reliability.py` using that installation's Python and absolute test-root argument, as described in the Stage 2.5 procedure. It can install packages and create additional build/venv directories; it is not part of either routine test mode. Fresh-OS installation and full physical acceptance remain separate release checks.

The isolated offline-kit launcher may be used for wizard/regression testing with a fresh private directory and ROS domain 73. Stop the production backend and Web UI first: isolated and normal installations share the same user-systemd unit name and web port. Export `FD_TRAIN_TEST_DIR` or supply it inline to the launcher; a shell-only assignment on a preceding line is not inherited. Keep in mind that an isolated server does not isolate physical ESP32 NVS: reprovision the device for production afterward, rotating credentials explicitly if needed.

## December 2026 installation and reliability changes

Use the [current installation workflow](installation.md) and [operational limitations](troubleshooting/README.md). HTTP receiver startup now binds the socket before ROS execution and supervises the HTTP server; unexpected failure exits the node and invokes the existing launch-wide shutdown policy. Telegram polling failures use a fixed interruptible five-second retry delay. Neither change introduces automatic monitoring restart. Final cumulative validation remains separate from the historical records above.

## Known boundaries

- Local desktop management, not a public remote administration service; use a trusted network for the ESP32 receiver.
- One managed ROS backend per Linux user; no automatic adoption of arbitrary external launches.
- No automatic printer cancellation or resume, no automatic replay of missed pause commands.
- Unexpected node crashes can still stop the entire launch; only recoverable printer connection failures are isolated by this change.
- No automatic rollback of an unsuccessful configuration restart or atomic transaction across ESP32 and server credential stores.
- USB identifiers can be non-unique. The reservation override depends on explicit physical confirmation and verified stopped ROS.
- A transient ROS printer-status timeout during Marlin pause confirmation remains an open backend investigation. The UI distinguishes timeout, restricted paused control and disconnect; it does not declare a timed-out printer healthy. Do not interpret the improved presentation as a fix to executor blocking.
- Full dependency installation and deployment on a clean OS require the project's broader installation procedure.
