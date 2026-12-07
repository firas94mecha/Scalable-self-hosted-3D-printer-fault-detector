## ros server
Wrapping the server in ros 2.

## Current Community Edition installation (M13)

From the extracted server archive root or developer repository root, run `./install.sh` for the CPU server or
`./install.sh --desktop` for desktop integration. On a new machine that
requires ROS APT source setup, explicitly add `--configure-ros-repo`.
Stop existing monitoring and the Web UI before installing or rebuilding.
The installer preserves existing private configuration and rejects an
incompatible existing virtual environment; it does not convert CUDA to CPU.

After installation, run `bash software/server_ros/launcher/start_web_ui.sh`
from the repository root, or use the installed desktop launcher.
For developer commands, `source software/server_ros/setup.sh` loads the
installed runtime environment only; it no longer builds or changes routing.

### Reinstallation and interrupted installation recovery

Run the same `./install.sh` command again after explicitly stopping the Web UI,
managed monitoring service, and any manually launched ROS nodes. Do not run
concurrent installers or start monitoring while installation is in progress.
A compatible existing CPU environment is reused; private configuration is
preserved. An interrupted ROS build can normally be retried at the same path.

If installation was interrupted during creation of `.venv`, and the installer
rejects that environment, **do not delete it** or run pip against system Python.
For a known incomplete environment (not a working CUDA or custom environment),
from the repository root, after stopping all processes and installers:

```bash
cd software/server_ros
backup=$(mktemp -d "$HOME/fd-venv-recovery.XXXXXXXX") &&
    mv -- .venv "$backup/venv"
cd ../..
./install.sh --desktop  # omit --desktop for headless installation
```

This explicit user action preserves the old directory and recreates `.venv` at
its original absolute path. A moved virtual environment is a backup, not a
runnable environment. If the build cache is incomplete or references another
interpreter, use a separate source tree with a fresh build instead of deleting
build artifacts. Keep the backup until the new installation has been verified.
Never move or remove `~/.config/fault-detector` for recovery. Restore missing
configuration or credentials from a trusted private backup; do not generate
replacement credentials automatically. Reinstallation is not a GPU migration or
an automatic dependency upgrade mechanism.

See the [installation guide](../../docs/installation.md) for supported setup and
[system architecture](../../docs/m13-architecture.md) for current behavior.

## Inference deployment and performance

CPU is the standard dependency profile. Optional NVIDIA CUDA was manually
validated in a separate worktree with its own virtual environment and ROS build.
See the [manual CUDA procedure](../../docs/installation.md#8-optional-nvidia-cuda-deployment-manual)
and [M13 performance report](../../docs/benchmarks/m13-performance.md).
The archive-based GPU procedure is not yet validated. Both deployments share the user configuration and managed service name; run
only one backend at a time. The installer does not convert inference profiles.

## Historical ROS design notes

The remaining message, topic and QoS notes record earlier development designs.
They are not the current interface contract: use the `.msg` and `.srv` files
under `src/fault_detector_interfaces` and the current node implementations.
Do not use the former manual installation, system-first PYTHONPATH, direct
node launch, legacy administrator environment variables or machine-specific
network routing recipes for Community Edition installation.

## Nodes

- `http_receiver`
- `vision_detector`
- `filament_monitor`
- `printer_motion_detector`
- `fault_manager`
- `alarm_manager`
- `printer_controller`

## Topics

- `image/compressed`
- `filament/telemetry`
- `vision/result`
- `filament/result`
- `fault/event`

## Services

- `check_printer_motion`
- 'fault_reset'

## Messages

### `msg/CompressedImage`

frame_id
capture_uptime_ms
frame_body

### `msg/FilamentTelemetry`
frame_id
capture_uptime_ms
runout_sensor_activated
filament_pulse_age_ms
tangle_sensor_activated

### `msg/VisionResult`
frame_id
spaghetti_confidence
detection_valid

### `msg/FilamentResult`
frame_id
capture_uptime_ms
filament_runout_flag_raised
filament_stuck_flag_raised
filament_tangle_flag_raised

### `srv/PrinterMotion`
request:
fault_type
responce:
success
message

### `srv/FaultReset`
request:
start_time
responce:
printer_is_moving (true/false)

### `msg/FaultEvent`
device_id
frame_id
fault_type
active

## Node Responsibilities

### `http_receiver`

**Responsibility:** Interface between the ESP32 client and the ROS 2 system.

- Receives HTTP POST requests from ESP32 clients.
- Validates the HTTP request and required headers.
- Extracts JPEG image data and filament telemetry.
- Publishes image data to `image/compressed`.
- Publishes filament telemetry to `filament/telemetry`.
- Does not perform fault detection or image analysis.

---

### `vision_detector`

**Responsibility:** Detect visual printing faults from camera images.

- Subscribes to `image/compressed`.
- Decodes the JPEG image.
- Runs the YOLO-based vision model.
- Produces a spaghetti detection confidence.
- Publishes the result to `vision/result`.
- Does not decide whether the confidence is sufficient to declare a fault.

---

### `filament_monitor`

**Responsibility:** Monitor filament sensor states and determine filament-related conditions.

- Subscribes to `filament/telemetry`.
- Monitors runout, filament motion, and tangle sensor states.
- Detects filament runout and tangle conditions.
- Detects prolonged filament no-motion conditions.
- Publishes the interpreted filament condition to `filament/result`.

---

### `printer_motion_detector`

**Responsibility:** Determine whether the printer was moving during a specified time interval.

- Subscribes to `image/compressed`.
- Maintains a recent FIFO/ring buffer of compressed images.
- Does not continuously perform motion detection.
- Provides the `check_printer_motion` service.
- When requested, analyzes the relevant buffered images.
- Uses the ArUco marker to estimate print-head movement.
- Uses whole-image pixel-difference analysis as a fallback when the ArUco marker is unavailable.
- Returns whether the printer was moving/printing during the requested interval.

---

### `fault_manager`

**Responsibility:** Make system-level fault decisions, manage fault states, and publish fault lifecycle events.

The implementation separates ROS 2 communication (`FaultManagerNode`) from fault-processing and state-management logic (`FaultManager`).

**Fault detection:**
- Subscribes to `vision/result` and `filament/result`.
- Applies confidence thresholds and temporal filtering to spaghetti detection.
- Processes filament runout, tangle, and stuck detection flags.
- Requests asynchronous printer-motion verification when a filament-stuck condition is reported.
- Confirms filament-stuck faults only when printer motion is detected.
- Prevents overlapping printer-motion verification requests.
- Processes each fault type independently, allowing multiple faults to be active simultaneously.

**Fault state management:**
- Maintains independent `INACTIVE` and `ACTIVE` states for each fault type.
- Activates a fault when its detection conditions are satisfied.
- Keeps active faults latched until manually reset.
- Suppresses duplicate activation events while a fault remains active.
- Does not automatically clear faults when sensor readings return to normal.
- Allows a manually reset fault to be activated again if its detection conditions are satisfied.

**ROS 2 communication:**
- Publishes fault lifecycle events to `fault/event`.
- Publishes `active = true` when a fault is activated.
- Publishes `active = false` when a fault is manually reset.
- Includes the device ID, fault type, and associated frame ID in fault events.
- Provides the `is_fault_reset` service for manual fault resetting.
- Acts as a client of the `is_printer_moving` service.
- Does not perform image processing or directly process raw filament sensor signals.

**Design decisions:**

Faults use a manually resettable, latched state mechanism because the disappearance of a detection signal does not necessarily indicate that the physical problem has been resolved.

For example, the filament-tangle sensor uses a mechanical push button. If the filament continues pulling the PTFE tube, the tube may move past the button, releasing it even though the filament remains tangled.

Therefore, faults remain active until explicitly reset by the user.

Fault acknowledgment and alarm silencing are handled separately by the `alarm_manager`, preserving the independence of fault management from notification and alarm mechanisms.

---

### `alarm_manager`

**Responsibility:** Handle fault notifications and alarms.

- Subscribes to `fault/event`.
- Generates user/operator notifications for detected faults.
- Can support multiple alarm mechanisms, such as:
  - PC alarm
  - ESP32 buzzer
  - Android notification
  - Telegram notification
- Does not determine whether a fault exists.

---

### `printer_controller`

**Responsibility:** Control the printer in response to system events.

- Subscribes to relevant fault/command information.
- Communicates with the printer control interface.
- Can stop, pause, or otherwise control the printer when required.
- Initially targets Klipper/Moonraker integration.
- Does not perform fault detection.
## Architecture

                         ┌──────────────┐
                         │   ESP32-CAM  │
                         │              │
                         │ Camera       │
                         │ Filament     │
                         │ sensors      │
                         └──────┬───────┘
                                │
                                │ HTTP POST
                                │
                                ▼
                       ┌─────────────────┐
                       │  http_receiver  │
                       │                 │
                       │ HTTP → ROS 2    │
                       └───────┬─────────┘
                               │
                 ┌─────────────┴─────────────┐
                 │                           │
                 │ /image/compressed         │ /filament/telemetry
                 │                           │
                 ▼                           ▼
       ┌──────────────────┐        ┌──────────────────┐
       │ vision_detector  │        │ filament_monitor │
       │                  │        │                  │
       │ YOLO inference   │        │ Filament sensor  │
       │                  │        │ state evaluation │
       └────────┬─────────┘        └────────┬─────────┘
                │                           │
                │ /vision/result            │ /filament/result
                │                           │
                └─────────────┬─────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │  fault_manager  │
                     │                 │
                     │ System-level    │
                     │ fault decision  │
                     └────────┬────────┘
                              │
                              │ check_printer_motion
                              │ service request
                              ▼
                 ┌──────────────────────────┐
                 │ printer_motion_detector  │
                 │                          │
                 │ Image FIFO buffer        │
                 │ ArUco / pixel motion     │
                 └────────────┬─────────────┘
                              │
                              │ printer_is_moving
                              │ service response
                              ▼
                     ┌─────────────────┐
                     │  fault_manager  │
                     │                 │
                     │ Final fault     │
                     │ classification  │
                     └────────┬────────┘
                              │
                              │ /fault/event
                              │
                     ┌────────┴────────┐
                     │                 │
                     ▼                 ▼
              ┌──────────────┐  ┌──────────────────┐
              │ alarm_manager│  │printer_controller│
              │              │  │                  │
              │ Notifications│  │ Printer control  │
              └──────────────┘  └────────┬─────────┘
                                         │
                                         ▼
                                  Klipper / Moonraker
                                         │
                                         ▼
                                      Printer
                                                                                   
## data flow
 Client
  │
  │ HTTP POST
  ▼
http_receiver
  │
  ├──────────── /image/compressed ─────────────► vision_detector
  │                                                   │
  │                                                   │
  │                                                   ▼
  │                                            /vision/result
  │                                                   │
  │                                                   │
  │                                                   ▼
  │                                            fault_manager
  │
  └──────────── /filament/telemetry ──────────► filament_monitor
                                                      │
                                                      │
                                                      ▼
                                              /filament/result
                                                      │
                                                      │
                                                      ▼
                                               fault_manager
                                                      │
                                                      │
                              ┌───────────────────────┤
                              │                       │
                              │ Need printer-motion   │
                              │ evidence              │
                              ▼                       │
                    check_printer_motion              │
                              │                       │
                              ▼                       │
                 printer_motion_detector              │
                              │                       │
                              │ printer_is_moving     │
                              ▼                       │
                        fault_manager ◄───────────────┘
                              │
                              │
                              ▼
                         /fault/event
                              │
                    ┌─────────┴─────────┐
                    │                   │
                    ▼                   ▼
              alarm_manager      printer_controller
                                          │
                                          ▼
                                   Klipper / Moonraker
                                          │
                                          ▼
                                       Printer
           
           
## project structure
software/
├── server/
│   └── filament_module/
└── server_ros/
    │
    └── src/
        ├── fault_detector_interfaces/
        └── fault_detector_nodes/
            ├── http_receiver.py
            ├── receiver/
            ├── vision_detector.py
            ├── vision/
            ├── filament_monitor.py
            ├── filament/
            └── __init__.py

## conceptually
                    SERVER SOFTWARE
                         │
              ┌──────────┴──────────┐
              │                     │
              ▼                     ▼
          server/               server_ros/
              │                     │
       Core functionality      ROS 2 integration
              │                     │
              │              ┌──────┴──────┐
              │              │             │
              │            Nodes       Interfaces
              │              │             │
              └──────────────┴─────────────┘
                             │
                            ROS 2
                            
## QoS

| Topic                | History   | Depth | Reliability     | Durability | Lifespan     |
| -------------------- | --------- | ----: | --------------- | ---------- | ------------ |
| `image/compressed`   | Keep Last |  5–10 | **Best Effort** | Volatile   | **3 s**      |
| `filament/telemetry` | Keep Last |    10 | **Reliable**    | Volatile   |  none |
| `vision/result`      | Keep Last |  5–10 | **Best Effort** | Volatile   |  3 s  |
| `filament/result`    | Keep Last |    10 | **Reliable**    | Volatile   |  none |
| `fault/event`        | Keep Last |    10 | **Reliable**    | Volatile*  |  none |

* We should revisit durability once we define fault/event semantics.
