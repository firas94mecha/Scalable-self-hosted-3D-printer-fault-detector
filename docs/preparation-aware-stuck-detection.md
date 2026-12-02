# Preparation-aware filament stuck detection

## Purpose

Print-head movement does not necessarily mean that filament extrusion is expected. Heating, homing, bed leveling and other preparation operations can occur before any filament moves. The detector therefore suppresses stuck-fault candidates until fresh filament movement has been observed in the current monitoring session. Runout, tangle and spaghetti detection retain their existing behavior.

## Requirements and upgrade

- Use ESP32 firmware that sends `X-Filament-Pulse-Count` in addition to the existing pulse-age and boot-ID headers.
- Update the server and rebuild both ROS packages (`fault_detector_interfaces` and `fault_detector_nodes`) because the filament messages and monitoring-status service have changed.
- Stop the monitoring backend and Web UI before rebuilding. Use the existing project virtual environment and launcher environment.

From the repository root, after updating the source:

```bash
source software/server_ros/launcher/load_environment.sh
cd software/server_ros
python3 -m colcon build --symlink-install \
    --packages-select fault_detector_interfaces fault_detector_nodes \
    --cmake-args -DPython3_EXECUTABLE="$(which python3)"
source install/setup.bash
```

Flash the updated firmware to each detector device. Older firmware can still send frames and participate in other fault detection, but its stuck protection is unavailable. The absence of the pulse counter is not treated as a zero count. No manual YAML migration is necessary for existing schema-version-2 configurations.

## Configuration

Open **Configuration → Advanced detection** for the relevant monitor, edit the settings, save and apply the configuration using the Dashboard. The form uses seconds; the server stores integer milliseconds.

| Setting | Default | Purpose |
| --- | ---: | --- |
| Filament motion timeout (s) | 15 | Minimum pulse age for a stall candidate once armed |
| Preparation warning timeout (s) | 600 | Time since monitoring began before warning that initial movement has not been detected |

Both fields support fractional seconds to millisecond precision. The preparation warning timeout must be positive and no greater than 86,400 seconds (24 hours). An omitted preparation timeout uses the default.

Example configuration fragment inside a monitor's `detection` settings:

```yaml
filament:
  filament_motion_timeout_ms: 15000
  preparation_timeout_ms: 600000
```

The preparation timeout is not a startup delay or an automatic arming timer. The warning never raises a stuck fault, activates an alarm or commands a printer pause.

## Operation

1. Start monitoring before beginning the print. Stuck detection enters `WAITING_FOR_EXTRUSION`.
2. The first valid pulse-counter observation establishes a baseline. Movement before that observation cannot arm the detector.
3. An increase in the counter within the same boot establishes fresh movement and changes the state to `ARMED`. The arming frame itself cannot raise a stall candidate.
4. Subsequent samples exceeding or meeting the motion timeout can raise a stall candidate. The existing printer-motion check must confirm movement before a stuck fault is raised.
5. Acknowledging an alarm, resetting a fault or manually resuming the printer does not disarm detection. A persistent fault can therefore be detected again.
6. End monitoring to disable detection. Starting a new session requires fresh movement again.

| State | Stuck detection | Other filament faults |
| --- | --- | --- |
| `DISABLED` | Off | Off |
| `WAITING_FOR_EXTRUSION` | Inhibited | Runout and tangle enabled |
| `ARMED` | Enabled when telemetry is valid | Runout and tangle enabled |

A device reboot establishes a new counter baseline. An already armed session remains armed, but the first valid measurement of the new boot cannot itself raise a stall candidate. Monitor state is independent for each device's monitor.

## Dashboard

The Stuck protection indicator distinguishes disabled monitoring, waiting for extrusion, armed protection, unavailable measurements and active faults. If the preparation timeout expires without arming, it reports **Initial movement not detected**. When no faults are active but stuck protection is not available, the fault summary reports **LIMITED PROTECTION**, not an unconditional CLEAR.

A stale or invalid measurement or an unavailable counter inhibits new stuck candidates. The status service evaluates freshness and elapsed preparation time even without incoming frames. An armed state alone is not proof of currently available protection: the telemetry availability field must also be true.

## Implementation overview

```text
ESP32 pulse counter + pulse age + boot ID
    -> authenticated HTTP frame receiver
    -> FilamentTelemetry (session metadata)
    -> FilamentMonitorNode / FilamentDetector / StuckDetectionArming
    -> FilamentResult (session metadata and arming status)
    -> FaultManagerNode (printer-motion confirmation)
    -> fault event / existing alarm and printer control paths
```

The firmware uses a 64-bit monotonic microsecond timer and a boot-scoped 64-bit accepted-pulse counter. Pulse ages are transmitted in milliseconds (saturated at the uint32 limit). The ISR and the main loop synchronize measurements; the existing adjacent-edge filter accepts periods from 3 ms through 30 s. The first edge after a longer gap establishes a timing reference rather than counting as an accepted pulse.

The HTTP receiver owns the monitoring-session generation. Start/End markers and accepted filament frames use the same telemetry stream; uploads crossing a session boundary are rejected. The detector rejects obsolete sessions, retired boot IDs, duplicate or out-of-order frames, and decreasing counters within one boot. The fault manager associates motion responses with the outstanding request identity and invalidates obsolete requests after reset, session transitions, reboot or a non-stall sample. Requests expire after 15 seconds. The ROS transitions are asynchronous: protection against old results takes effect as the relevant node processes the boundary.

## Diagnostics

Load the project environment before running ROS commands. Replace `monitor01` with the actual monitor namespace.

```bash
source software/server_ros/launcher/load_environment.sh
ros2 topic echo /monitor01/filament/telemetry
```

Check that `filament_pulse_count_available` is true, the count increases when filament moves, and `boot_id` changes on an ESP32 reboot. Zero is a valid count.

```bash
ros2 topic echo /monitor01/filament/result
ros2 service call /monitor01/filament/status \
    fault_detector_interfaces/srv/GetMonitoringStatus '{}'
```

Check the session ID, active state, `stuck_detection_state`, telemetry availability, status reason and preparation warning. If the counter is unavailable, update the firmware. If telemetry is stale, check the device connection and active monitoring session. If the state is waiting despite movement, check the tachometer and pulse-counter progression. If protection remains unavailable after a server update, verify that both ROS packages were rebuilt and the running processes use the rebuilt interfaces.

## Regression tests

From the repository root, with the project environment loaded:

```bash
cd software/server_ros/src/fault_detector_nodes/test
python3 -m unittest -v \
    test_pulse_counter_transport \
    test_stuck_detection_arming \
    test_stuck_session_integration \
    test_stuck_protection_status
python3 -m pytest -q test_config_manager.py
node test_stuck_protection_dashboard.js
```

The JavaScript test requires Node.js. The standalone firmware measurement tests can be run from the repository root:

```bash
g++ -std=c++11 -Wall -Wextra -Werror -pedantic \
    software/sensor-client/tests/test_tachometer_state.cpp \
    -o /tmp/test_tachometer_state
/tmp/test_tachometer_state
```

Hardware acceptance includes stationary filament during preparation, arming after movement, actual stuck detection, acknowledgement/reset, independent monitors, preparation warnings, telemetry interruption, a new session, and a complete print. Complete-print and fault-recovery acceptance were reported as passing during M13 development; these are developer-reported results, not an independent hardware certification.

## Known limitations

- A blocked nozzle or failed extrusion before the first observed movement cannot automatically trigger a stuck fault. The preparation warning informs the user but does not substitute for detection.
- The tachometer does not distinguish forward extrusion from retraction, purge movements or manual filament movement. Preparation that includes early extrusion can arm protection before subsequent non-extruding head motion.
- Long travel movements after arming can still cause false positives. Passing a complete-print test does not establish that every printer or G-code sequence is safe from false alarms.
- Stale or unavailable sensor data means limited protection; it is not evidence that printing is fault-free. Existing active faults remain subject to the normal acknowledgement/reset lifecycle.
- Session metadata and stale-response handling in this change cover the filament pipeline, not the vision pipeline.
- Starting a new session can be blocked while the preceding End Monitoring fault reset is pending. If recovery is required, stop monitoring safely and inspect the backend logs.

A future extrusion-aware backend could compare commanded extrusion with measured filament movement where the printer firmware exposes reliable extrusion information. This feature intentionally preserves monitor-only operation and does not require printer-specific extrusion data.
