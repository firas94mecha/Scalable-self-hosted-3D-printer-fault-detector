## ros server
Wrapping the server in ros 2.

## run

cd ~/software/server_ros
source .venv/bin/activate
colcon build
source install/setup.bash
ros2 run fault_detector_nodes talker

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

## pre-requirements

### Create project's virtual environment
#### Windows (needs verifying)
cd ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros
py -m venv --system-site-packages .venv

nano .venv/bin/activate 
at the end add:
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"

#### Ubuntu
cd ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros
python3 -m venv --system-site-packages .venv

nano .venv/bin/activate 
at the end add:
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"

### Activate project's virtual environment
#### Windows
.venv\Scripts\activate

#### Ubuntu
source .venv/bin/activate

### installing requirements 
cd ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros

### windows
.venv\Scripts\activate
py -m pip install -r E:/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/receiver/requirements.txt
py -m pip install -r E:/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/requirements.txt

### Ubuntu
source .venv/bin/activate
python3 -m pip install -r ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/receiver/requirements.txt
python3 -m pip install -r ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/requirements.txt
python3 -m pip install -r ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/alarms/requirements.txt


### creating ros workspace
cd ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros
PYTHONPATH=/usr/lib/python3/dist-packages python3 -m colcon build

## Run 
cd ~/Scalable-self-hosted-3D-printer-fault-detector/software/server_ros
source software/server_ros/setup.sh
ros2 run fault_detector_nodes http_receiver
ros2 run fault_detector_nodes vision_detector
ros2 run fault_detector_nodes filament_monitor
ros2 run fault_detector_nodes printer_motion_detector
ros2 run fault_detector_nodes fault_manager

## make wifi hotspot 

### ubuntu
iw dev #get device name
sudo iw dev wlxf03575ae0026 station dump # check connected devices
nmcli device status
sudo nmcli connection modify ESP32-Hotspot connection.interface-name wlan_test0
sudo nmcli connection modify ESP32-Hotspot \
    802-11-wireless.mode ap \
    802-11-wireless.band bg \
    802-11-wireless.channel 6 \
    wifi-sec.key-mgmt wpa-psk \
    wifi-sec.psk "REDACTED"

sudo nmcli radio wifi on
sudo nmcli connection up ESP32-Hotspot


## Exclude VPN from affecting local network
sudo ip -4 rule add priority 8999 to 10.42.0.0/24 lookup main

## check ros service 
ros2 service echo <service_name>

## creating and saving password hash and secret key for web ui
### Ubuntu
python3 -c "from werkzeug.security import generate_password_hash; import getpass; print(generate_password_hash(getpass.getpass('Admin password: ')))"
python3 -c "import secrets; print(secrets.token_hex(32))"

mkdir -p ~/.config/fault-detector
chmod 700 ~/.config/fault-detector
nano ~/.config/fault-detector/web.env
put the following inside:
FAULT_DETECTOR_ADMIN_PASSWORD_HASH='PASTE_YOUR_COMPLETE_SCRYPT_HASH_HERE'
FAULT_DETECTOR_WEB_SECRET_KEY='PASTE_YOUR_GENERATED_SECRET_KEY_HERE'
FAULT_DETECTOR_CONFIG_FILE='PASTE_YOUR_'
FAULT_DETECTOR_SECRETS_FILE='PASTE_YOUR_'
save and exit

chmod 600 ~/.config/fault-detector/web.env

set -a
source ~/.config/fault-detector/web.env
set +a

- source reads the variables from your file.
- set -a automatically exports them to programs started from your terminal.
- set +a turns that automatic exporting off again.
Now Python can retrieve them using:
import os

password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")

### Windows
py -c "from werkzeug.security import generate_password_hash; import getpass; print(generate_password_hash(getpass.getpass('Admin password: ')))"
py -c "import secrets; print(secrets.token_hex(32))"

mkdir "%USERPROFILE%\.config\fault-detector"
notepad "%USERPROFILE%\.config\fault-detector\web-secrets.cmd"
put the following inside:
@echo off
set "FAULT_DETECTOR_ADMIN_PASSWORD_HASH=PASTE_COMPLETE_HASH_HERE"
set "FAULT_DETECTOR_WEB_SECRET_KEY=PASTE_SECRET_KEY_HERE"
save and exit

## load password hash and secret key for web ui
### Ubuntu
set -a
source ~/.config/fault-detector/web.env
set +a

### Windows
call "%USERPROFILE%\.config\fault-detector\web-secrets.cmd"

## add config.yaml path to environment
### Ubuntu


### Windows
set "FAULT_DETECTOR_CONFIG_FILE=E:\path\to\config.yaml"

## test
### Ubuntu
python3 web_ui_manager.py --test

### Windows
python web_ui_manager.py --test

## run web ui 
python3 /home/test-user/Fault-Detector/software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management/web_ui_manager.py


## find web-ui PID and kill it
pgrep -af '[p]ython3 web_ui_manager.py'
ss -ltnp 'sport = :5000'
kill -TERM <pid>

