# M12 — Multi-Client Support: Architecture and Integration Report

> Historical development record. Current installation, configuration and detection behavior are described in the Community Edition [operation guide](m13-user-guide.md). Historical values and results below are retained as evidence, not current setup instructions.

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M12 — Multi-Client Support  
**Test date:** 2026-11-05  
**Platform:** Ubuntu 24.04 LTS · ROS 2 Jazzy · ESP32-CAM · Marlin / Mock printer backends  
**Status:** Functional integration tests passed; documentation and release preparation remain

## 1. Objective and scope

M12 extends the single-printer fault detector into a system that can process data from multiple ESP32-CAM clients while keeping each printer's detection state, faults, alarms, and controller actions independent.

**Acceptance criterion:** Two ESP32-CAM clients operate concurrently; images, telemetry, faults, acknowledgments, resets, and printer commands remain associated with the correct logical printer.

The tested configuration comprises **two physical ESP32-CAM clients**, **one physical Ender 3 V2**, and **one simulated printer**. This demonstrates two-client integration and independent routing; it does **not** demonstrate control of two physical printers.

### Architectural decisions

- One **global HTTP receiver** accepts and validates frames from registered ESP32-CAM clients.
- One **global alarm manager** handles shared notification resources (including one Telegram backend) while tracking alarms per printer.
- A separate detection and control pipeline runs for each logical printer under a ROS 2 namespace.
- A device registry maps each **physical client ID** to its **logical printer ID**.
- The controller backend is selected via ROS 2 parameters: `marlin` for the real printer and `mock` for the simulated printer.
- Faults trigger **automatic pause**; acknowledgement and fault reset **never automatically resume** a printer. Resume requires an explicit operator action.

## 2. System architecture

```text
ESP32-CAM 01                          ESP32-CAM 02
printer-client-01                     printer-client-02
       |                                     |
       +----------------+--------------------+
                        |
           HTTP POST /api/v1/frames
                        |
                 HTTPReceiverNode
                     (global)
                        |
             device_id -> printer_id
                        |
            +-----------+-----------+
            |                       |
         /printer01               /printer02
            |                       |
       image/compressed          image/compressed
       filament/telemetry        filament/telemetry
            |                       |
       VisionDetector           VisionDetector
       FilamentMonitor          FilamentMonitor
       PrinterMotionDetector    PrinterMotionDetector
            |                       |
       FaultManager             FaultManager
            |                       |
       fault/event              fault/event
            |                       |
       PrinterControllerNode    PrinterControllerNode
       (Marlin backend)         (Mock backend)
            |                       |
       Ender 3 V2                Simulated printer

    fault/event from both namespaces
                    |
              AlarmManagerNode
                  (global)
                    |
         Telegram / per-client buzzer
                    |
       Per-printer acknowledge and reset
```

The shared nodes **do not** duplicate themselves when another printer namespace is added. Instead, they explicitly publish, subscribe, or call services under each registered printer namespace. The per-printer nodes are separate processes/instances with independent state.

### 2.1 Node inventory

| Node executable | `/` | `/printer01` | `/printer02` |
|---|:---:|:---:|:---:|
| `http_receiver` | 1 | — | — |
| `vision_detector` | — | 1 | 1 |
| `filament_monitor` | — | 1 | 1 |
| `printer_motion_detector` | — | 1 | 1 |
| `fault_manager` | — | 1 | 1 |
| `alarm_manager` | 1 | — | — |
| `printer_controller` | — | 1 | 1 |

**Total: 12 ROS 2 nodes** in the tested launch configuration.

### 2.2 Client registry

The two global components use this logical mapping:

```python
device_to_printer = {
    "printer-client-01": "printer01",
    "printer-client-02": "printer02",
}
```

The HTTP receiver rejects unregistered device IDs. `device_id` identifies the actual ESP32-CAM; `printer_id` selects the ROS 2 processing namespace. Do not treat these identifiers as interchangeable.

## 3. Data, alarms, and service routing

### 3.1 Frame ingestion

Clients submit JPEG frames and filament sensor data to:

```text
POST /api/v1/frames
```

The HTTP receiver validates the request (including required headers, JPEG data, and device registration), resolves `printer_id`, and publishes the image and sensor telemetry to the correct namespace:

| Source device | Image topic | Telemetry topic |
|---|---|---|
| `printer-client-01` | `/printer01/image/compressed` | `/printer01/filament/telemetry` |
| `printer-client-02` | `/printer02/image/compressed` | `/printer02/filament/telemetry` |

The receiver runs a shared HTTP application served with Waitress. Detection components subscribe to their own namespace's topics; their internal state is not shared with the other printer pipeline.

### 3.2 Fault and controller paths

| Action | Printer01 | Printer02 |
|---|---|---|
| Fault event | `/printer01/fault/event` | `/printer02/fault/event` |
| Printer status service | `/printer01/printer_status` | `/printer02/printer_status` |
| Operator resume service | `/printer01/resume_printer` | `/printer02/resume_printer` |
| Fault-reset service | `/printer01/fault_reset` | `/printer02/fault_reset` |
| ESP alarm acknowledgement service | `/printer01/esp/alarm/ack` | `/printer02/esp/alarm/ack` |
| Buzzer/alarm state | `/printer01/alarm/enabled` | `/printer02/alarm/enabled` |

Per-printer nodes use relative ROS topic/service names, which inherit the node namespace. The global `AlarmManagerNode` and `HTTPReceiverNode` use explicitly qualified printer paths.

### 3.3 Global alarm management

A single `AlarmManagerNode` receives fault events from both namespaces. It maintains per-printer alarm state and routes acknowledgements and resets using the logical printer ID. Its Telegram backend has a shared polling mechanism; Telegram button tokens are associated with **one printer ID**, not with an undifferentiated global fault.

Acknowledging a printer's alarm may silence its buzzer and enable a fault-reset prompt, but **acknowledgement does not itself clear the fault**. A reset targets only that printer's fault-reset service. The buzzer state is published on that printer's `alarm/enabled` topic.

## 4. Printer backend configuration

### 4.1 ROS 2 parameters

`PrinterControllerNode` declares the following parameters:

| Parameter | Type | Default | Purpose |
|---|---|---|---|
| `backend` | string | `mock` | Selects `marlin` or `mock` |
| `serial_port` | string | empty string | Physical serial device for Marlin |
| `baud_rate` | integer | `250000` | Marlin serial baud rate |

The node derives its logical `printer_id` from its ROS 2 namespace. Backend selection occurs **at node initialization**. Changing a parameter while the node is running does not replace the instantiated controller; restart the node to change backends.

### 4.2 Launch configuration

The two controller entries in the M12 launch file are configured as follows:

```python
from launch_ros.actions import Node

printer01_controller = Node(
    package='fault_detector_nodes',
    executable='printer_controller',
    name='printer_controller',
    namespace='printer01',
    parameters=[{
        'backend': 'marlin',
        'serial_port': '/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0',
        'baud_rate': 250000,
    }],
)

printer02_controller = Node(
    package='fault_detector_nodes',
    executable='printer_controller',
    name='printer_controller',
    namespace='printer02',
    parameters=[{'backend': 'mock'}],
)
```

These are the **controller entries only**; the complete launch file additionally starts the shared receiver, shared alarm manager, and two instances of each per-printer detector/manager.

**Hardware safety:** Launching the Marlin controller opens the configured serial port and may reset the printer's controller board. Ensure no other program owns the serial port. Keep the Mock backend explicitly selected for Printer02; it must not open or transmit over the physical printer's serial port.

### 4.3 Verify running configuration

```bash
ros2 node list
ros2 param get /printer01/printer_controller backend
ros2 param get /printer02/printer_controller backend
ros2 param get /printer01/printer_controller serial_port
ros2 service list | grep printer
```

Expected backend values are `marlin` for Printer01 and `mock` for Printer02.

## 5. Integration test environment and results

### 5.1 Test setup

| Component | Printer01 | Printer02 |
|---|---|---|
| Physical ESP32-CAM | Yes | Yes |
| Client device ID | `printer-client-01` | `printer-client-02` |
| ROS namespace | `/printer01` | `/printer02` |
| Printer backend | Marlin | Mock |
| Printer hardware | Ender 3 V2, SD-card print | No physical printer |
| Fault stimulation | ESP32-CAM sensor input | ESP32-CAM sensor input |

Testing progressed from isolated controller checks to the full multi-client system. All results below are based on the integration steps **reported as passed during M12 testing**. Raw log bundles, benchmark statistics, and external test artifacts are not included in this report.

### 5.2 Validation matrix

| ID | Test / evidence sought | Observed outcome | Result |
|---|---|---|---|
| T01 | Mock controller starts under `/printer02` and receives ROS parameters | Mock instance and namespaced services available | **PASS** |
| T02 | Publish fault to `/printer02/fault/event` | Only Mock controller transitions `PRINTING → PAUSED` | **PASS** |
| T03 | Run two Mock controllers simultaneously | Fault on Printer02 does not change Printer01 state | **PASS** |
| T04 | Run Marlin and Mock controllers simultaneously | Mock fault does not transmit `M25` to Ender 3 V2 | **PASS** |
| T05 | Trigger fault during supervised real SD-card print | Marlin sends pause request; Ender 3 V2 pauses; Mock remains printing | **PASS** |
| T06 | Mock resume callback unit test | Callback fires once on successful resume; not on redundant resume | **PASS** |
| T07 | ROS mock resume routing | `/printer02/resume_printer` requests `/printer02/fault_reset` only | **PASS** |
| T08 | Active faults on both printers; resume only Printer02 | Printer02 resets; Printer01 remains paused with active fault | **PASS** |
| T09 | Launch full M12 ROS system | All 12 nodes start with intended backends | **PASS** |
| T10 | Stream from both physical ESP32-CAM clients concurrently | Image and telemetry topics receive the corresponding client data | **PASS** |
| T11 | Trigger runout on both physical clients | Two independent faults, alarms, buzzer states, and printer pauses | **PASS** |
| T12 | Acknowledge Printer01 via Telegram | Only Printer01 alarm is acknowledged/silenced; Printer02 remains active | **PASS** |
| T13 | Recover/reset one printer while the other remains in fault | Fault reset and operator-controlled resume remain printer-scoped | **PASS** |

### 5.3 Simultaneous frame and telemetry checks

The following commands were used to inspect the namespace-specific streams:

```bash
ros2 topic hz /printer01/image/compressed
ros2 topic hz /printer02/image/compressed

ros2 topic echo /printer01/filament/telemetry --once
ros2 topic echo /printer02/filament/telemetry --once
```

The nominal ESP posting interval is approximately **3 seconds** (about 0.33 Hz before transmission/processing overhead). This report does not claim a measured aggregate throughput or latency bound from the final integration run.

### 5.4 Controller state checks

```bash
ros2 service call /printer01/printer_status \
  fault_detector_interfaces/srv/GetPrinterStatus '{}'

ros2 service call /printer02/printer_status \
  fault_detector_interfaces/srv/GetPrinterStatus '{}'
```

During fault isolation tests, the unaffected controller retained its previous state. During the dual-runout test, Printer01 physically paused and Printer02's simulated controller entered `PAUSED`.

## 6. Fault acknowledgement, reset, and recovery

### 6.1 Operating policy

| Operator/system action | Fault state | Printer movement |
|---|---|---|
| Fault detected | Active | Automatically **pauses** affected printer |
| Alarm acknowledged via ESP or Telegram | Still active until reset | **Remains paused** |
| **Reset Fault** selected in Telegram | Cleared for that printer if service confirms success | **Remains paused** |
| **Resume Printing** explicitly requested | Reset requested after successful/confirmed resume | Printer resumes only by operator action |
| Fault persists after a reset | Can be detected again on subsequent data | May trigger another pause |

**Reset is not resume.** Clearing an alarm/fault never instructs Marlin to continue printing. This behavior is intentional: operators must first resolve the underlying issue and deliberately resume the print.

### 6.2 Recovery isolation test

1. Both ESP32-CAMs produced runout faults; both printer pipelines entered fault states and both controllers paused.
2. The alarm on Printer01 was acknowledged without clearing Printer02's alarm.
3. Fault conditions were corrected or test telemetry was stopped before reset, to avoid immediate re-detection.
4. Reset/resume operations were exercised independently for the two printers.
5. The unaffected printer retained its active fault and paused state until its own recovery was performed.

The observed `FaultEvent` indicating a reset had `fault_type: ALL` and `active: false`. This is a **fault-state event**, not a Marlin resume confirmation.

### 6.3 Reset-confirmation bug discovered during testing

An initial Telegram Reset Fault attempt produced:

```text
Fault reset not confirmed for printer01; button remains usable
```

**Root cause:** `AlarmManagerNode.request_fault_reset(printer_id)` called `call_async(...)` but did not return its `Future`. The Telegram layer received `None`, so it could not attach its completion callback or inspect the actual service response.

**Correction:** Return the future from the ROS service request:

```python
def request_fault_reset(self, printer_id):
    request = ResetFault.Request()
    return self.fault_reset_clients[printer_id].call_async(request)
```

The Telegram completion handler also requires a response success field recognized by its `_reset_succeeded()` logic. After correction, the tester reported that Telegram fault reset cleared the fault and **did not resume the printer**, as designed.

## 7. Known limitations and follow-up work

1. **Physical printer coverage:** Only one Marlin-connected Ender 3 V2 was available. Printer02 used a Mock backend; two-physical-printer operation is not yet empirically demonstrated.
2. **Backend coverage:** Marlin SD-card pause/resume and the Mock backend were tested. Klipper/Moonraker integration is future work.
3. **Pause latency:** Marlin may delay `M25` execution/confirmation while processing queued movement; past observed behavior includes delays on the order of tens of seconds. Do not treat a pause request as an instantaneous physical stop.
4. **Manual recovery:** The system never automatically resumes after an alarm acknowledgement or reset. Resume must be explicitly initiated by the operator.
5. **Static backend selection:** The controller backend is selected at startup, not dynamically hot-swapped after a ROS parameter change.
6. **Registry configuration:** The two global nodes currently have a matching, code-defined device-to-printer registry. Consolidating this into a shared configuration source would reduce duplication when scaling to more clients.
7. **Scale and reliability limits:** The two-client test confirms correct behavior at that scale. It does not establish maximum client count, sustained high-load throughput, worst-case network delay, or long-duration fault tolerance.
8. **Dataset availability:** The spaghetti detection dataset remains private; it is not part of the open-source release or these integration artifacts.

## 8. Reproducing the validation

1. Connect both configured ESP32-CAMs to the server network. Connect the Ender 3 V2 serial adapter; ensure no competing host controls its port.
2. Build and source the ROS 2 Jazzy workspace, then start the project's M12 launch file.
3. Verify that **12** expected nodes are running and that the controller backends are `marlin` and `mock` respectively.
4. Confirm the two `/image/compressed` and two `/filament/telemetry` topics receive data from the corresponding physical clients.
5. Start a short, supervised SD-card print on Printer01. Confirm Printer02 Mock reports `PRINTING`.
6. Trigger a runout condition on both devices. Check per-printer FaultManager events, global AlarmManager messages, buzzer outputs, and independent pause behavior.
7. Acknowledge one printer's alarm only; confirm the other printer is unaffected.
8. Restore the fault condition, then test Telegram reset independently of printer resume. Verify that reset does not restart physical movement.
9. Use the printer-specific `/resume_printer` services for explicit recovery. Verify neither printer changes state because of a command addressed to the other.
10. Preserve console logs and relevant topic/service output as evidence when preparing a tagged release.

**Safety note:** Run physical fault tests under supervision with a short, recoverable print. Confirm the filament path is safe before resuming. Avoid simultaneous access to the same Marlin serial port from multiple host programs.

## 9. Milestone conclusion

**M12 functional acceptance: PASS (for the tested two-client topology).**

Two ESP32-CAM clients simultaneously delivered images and telemetry to a shared HTTP server. Device-to-printer routing separated their ROS 2 pipelines, while global alarm infrastructure preserved printer-specific notifications and operator actions. The physical Ender 3 V2 and the simulated Printer02 independently paused and recovered without cross-printer control commands.

The remaining milestone deliverables are repository documentation updates, retention of test evidence, and version/tag release preparation. The result supports the next project phase, while the limitations above remain explicit.
