# Single-Client System Architecture

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Architecture Version:** M11 — Pre-Multi-Client Baseline  
**Milestone:** M12 — Multi-Client Support, Issue 1  
**Last Reviewed:** November 2, 2026  
**Status:** Documented from project history; source-code verification pending

---

## 1. Overview

The Scalable Self-Hosted 3D Printer Fault Detector is a self-hosted monitoring system designed to detect failures during 3D printing and notify the operator or automatically pause printing when necessary.

The existing implementation supports one ESP32-CAM sensor client connected to one Ubuntu server running ROS 2 Jazzy.

The system combines:

- Camera-based spaghetti detection.
- Filament runout detection.
- Filament motion/stall detection.
- Filament tangle detection.
- Camera-based printer movement detection.
- Fault management and event generation.
- Local and Telegram notifications.
- Operator acknowledgment and fault reset.
- Marlin printer control over USB serial.

The current architecture has been developed and tested incrementally through milestones M1–M11.

The goal of this document is to establish the single-client architecture as the baseline for M12.

## 2. System Architecture

### 2.1 High-Level Architecture

```text
                  ESP32-CAM
               (AI-Thinker)
                     |
            Camera + Sensors
                     |
                  Wi-Fi
                     |
               HTTP POST
              /api/v1/frames
                     |
                     v
             Ubuntu 24.04 LTS
                     |
             Flask / Waitress
                     |
                     v
              HTTPReceiverNode
                     |
              ROS 2 Jazzy
                     |
          +----------+----------+
          |                     |
          v                     v
    Image Processing      Filament Processing
          |                     |
    VisionDetector       FilamentMonitor
          |                     |
          +----------+----------+
                     |
                     v
                FaultManager
                     |
               FaultEvent
                     |
             +-------+-------+
             |               |
             v               v
        AlarmManager   PrinterControllerNode
             |               |
       Telegram/Local   MarlinController
             |               |
        Notification      USB Serial
                             |
                             v
                         Ender 3 V2
```

This is a logical diagram. It does not represent exact process boundaries or every ROS 2 subscription and service connection.

### 2.2 Hardware

| Component | Implementation |
|---|---|
| Server | Ubuntu 24.04 LTS PC |
| Sensor client | ESP32-CAM AI-Thinker |
| Camera | 120° field of view |
| Runout sensor | Digital filament-presence switch |
| Motion sensor | HC-020K tachometer-based sensor |
| Tangle sensor | Digital switch |
| Printer | Creality Ender 3 V2 |
| Firmware | MRiscoC Marlin 2.1.3 |
| Printer communication | USB serial, 250000 baud |

### 2.3 Software

| Layer | Technology |
|---|---|
| Sensor firmware | C++ / Arduino ESP32 |
| Network protocol | HTTP over Wi-Fi |
| HTTP server | Flask 3.1 / Waitress |
| Robotics middleware | ROS 2 Jazzy |
| ROS 2 client library | Python `rclpy` |
| Vision processing | Python, OpenCV, Ultralytics YOLO |
| Printer interface | Python / pyserial |
| Printer protocol | Marlin G-code and serial responses |
| Remote notifications | Telegram Bot API |

### 2.4 Repository Structure

The ROS 2 workspace contains two packages:

- `fault_detector_interfaces` — custom ROS 2 messages and services.
- `fault_detector_nodes` — ROS 2 nodes and supporting application modules.

The ESP32-CAM firmware is maintained separately under the sensor-client software directory.

The server-side ROS 2 application is launched using:

`ros2 launch fault_detector_nodes launch.py`

The current ROS 2 namespace is:

`/printer1`

---

## 3. ESP32-CAM Sensor Client

The ESP32-CAM is responsible for collecting camera images and filament sensor measurements and transmitting the data to the server.

### 3.1 Camera Configuration

The selected M9 baseline is:

| Parameter | Value |
|---|---|
| Camera FOV | 120° |
| Resolution | 1600 × 1200 (UXGA) |
| Pixel format | JPEG |
| JPEG quality | 12 |
| Frame buffer | PSRAM |
| Transmission interval | Approximately 3 seconds |

The 120° camera configuration was selected following camera-field-of-view experiments.

The ESP32-CAM captures compressed JPEG images and sends them to the server without performing the main YOLO inference locally.

### 3.2 Filament Sensors

The client monitors three filament-related conditions.

**Filament runout**

A digital sensor reports whether filament is present or absent.

**Filament motion**

A tachometer detects filament movement through pulse measurements.

The server uses reported sensor information to evaluate whether filament movement is consistent with the expected printing behavior.

**Filament tangle**

A digital sensor indicates a possible filament tangle condition.

### 3.3 Sensor Transmission

The ESP32-CAM transmits camera and sensor information through HTTP.

The client supplies identifying metadata alongside each transmitted frame.

Relevant metadata includes:

- Device identifier.
- Boot identifier.
- Frame identifier.
- Capture uptime.
- Filament runout state.
- Filament pulse age.
- Filament tangle state.

The frame counter belongs to the ESP32-CAM client.

The boot identifier distinguishes device sessions.

### 3.4 Local Alarm Interaction

M10 introduced ESP32-side alarm functionality and acknowledgment.

The client can participate in acknowledging an alarm without performing the full server-side fault reset.

The exact current HTTP header and acknowledgment callback implementation should be confirmed against the latest firmware and receiver code.

---

## 4. HTTP Communication

### 4.1 Endpoint

The ESP32-CAM transmits data to:

`POST /api/v1/frames`

The HTTP server listens on port `8080` in the tested configuration.

The request uses:

`Content-Type: image/jpeg`

The request body contains the JPEG image.

Sensor and identification metadata are transmitted through HTTP headers.

### 4.2 Relevant HTTP Headers

| Header | Purpose |
|---|---|
| `X-Device-ID` | Identifies the ESP32-CAM client |
| `X-Boot-ID` | Identifies the device boot session |
| `X-Frame-ID` | Identifies the frame within the client sequence |
| `X-Capture-Uptime-Ms` | ESP32 uptime at image capture |
| `X-Runout-State` | Filament runout sensor reading |
| `X-Filament-Pulse-Age-Ms` | Time since the relevant filament-motion pulse |
| `X-Tangle-State` | Filament tangle sensor reading |

These reflect the later protocol discussed during M9–M12.

Earlier protocol versions included an explicit motion-state header. The latest field definitions should be checked in the firmware.

### 4.3 HTTP Receiver Responsibilities

The HTTP receiver:

1. Accepts incoming HTTP requests.
2. Parses request headers.
3. Validates the request and JPEG payload.
4. Extracts frame and sensor metadata.
5. Creates the corresponding ROS 2 messages.
6. Publishes the messages into the processing pipeline.
7. Returns an HTTP response.

The receiver was designed with a maximum image payload of 1,048,576 bytes and JPEG boundary validation.

The protocol includes successful acceptance (`200`) and request-error responses such as `400`, `413`, `415`, and `422`, depending on the validation failure.

### 4.4 Current Single-Client Limitation

The server currently operates with one configured ESP32-CAM and one printer pipeline.

Although the protocol already carries `device_id` and `boot_id`, the project history does not establish that the entire ROS 2 processing pipeline preserves these identifiers or isolates per-device state.

Concurrent multi-client handling has not yet been established.

---

## 5. ROS 2 Architecture

### 5.1 Existing Nodes

The current architecture contains seven primary ROS 2 nodes.

| Node | Responsibility |
|---|---|
| `http_receiver` | Receives HTTP data and publishes ROS 2 messages |
| `vision_detector` | Performs spaghetti detection |
| `filament_monitor` | Evaluates filament sensor readings |
| `printer_motion_detector` | Determines movement from camera frames and exposes a movement-check service |
| `fault_manager` | Evaluates detections and manages fault lifecycle |
| `alarm_manager` | Handles notifications, acknowledgment, and operator alarm interactions |
| `printer_controller` | Processes fault-driven pause requests and printer-control services |

The node entry-point names have been observed in launch logs and project tests.

### 5.2 ROS 2 Communication Graph

```text
                  HTTPReceiver
                       |
            +----------+----------+
            |                     |
            v                     v
  /printer1/image/         /printer1/filament/
      compressed                telemetry
            |                     |
       +----+-----+               |
       |          |                v
       v          v          FilamentMonitor
     Vision     Printer            |
    Detector    Motion             v
       |        Detector      /printer1/filament/
       |          |                result
       |          |
       v          |
 /printer1/vision/|
      result      |
       |          |
       |    Movement-check service
       |          |
       +-----+----+---------------+
             |
             v
         FaultManager
             |
             v
    /printer1/fault/event
             |
        +----+-----+
        |          |
        v          v
   AlarmManager  PrinterController
        |          |
   Telegram/Local  Marlin
```

Additional control and recovery interactions are described below.

The graph should be treated as a representation of the observed data flow, not a complete output from `ros2 node info`.

---

## 6. ROS 2 Topics and Messages

### 6.1 Main Topics

| Topic | Message Type |
|---|---|
| `/printer1/image/compressed` | `CompressedImage` |
| `/printer1/filament/telemetry` | `FilamentTelemetry` |
| `/printer1/vision/result` | `VisionResult` |
| `/printer1/filament/result` | `FilamentResult` |
| `/printer1/fault/event` | `FaultEvent` |

All custom interfaces belong to `fault_detector_interfaces`.

### 6.2 CompressedImage

The image message carries the JPEG data and frame metadata.

Fields reported in the M7–M9 implementation include:

- `frame_id`
- `capture_uptime_ms`
- `frame_body`

The JPEG payload is stored in `frame_body`.

Whether `device_id` and `boot_id` are included in the latest message requires source-code verification.

### 6.3 FilamentTelemetry

The telemetry message carries sensor information received from the ESP32-CAM.

Fields reported in the earlier implementation include:

- `frame_id`
- `capture_uptime_ms`
- `runout_state`
- `motion_state`
- `tangle_state`

The current representation of pulse age and motion state should be checked, because sensor interpretation evolved during M8–M9.

### 6.4 VisionResult

The vision result contains:

- `frame_id`
- `spaghetti_confidence`
- `detection_valid`

The message communicates detection information without carrying the original JPEG image.

### 6.5 FilamentResult

The filament-processing result contains:

- `frame_id`
- `capture_uptime_ms`
- `filament_runout_detected`
- `filament_stuck_detected`
- `filament_tangle_detected`

The detection fields are Boolean values.

### 6.6 FaultEvent

The fault event was redesigned during M10.

The newer event model contains the following fields observed in project discussions:

- `device_id`
- `frame_id`
- `fault_type`
- `active`

An active fault is represented using:

`active = True`

The reset workflow also uses an inactive event.

For resetting all faults:

`fault_type = "ALL"`

`active = False`

Earlier M7–M9 versions used an event containing separate Boolean fault flags. That earlier schema should not be treated as the current M11 interface.

**Verification required:** Compare this description against the latest `.msg` definitions, including exact types and any additional fields.

---

## 7. Detection Pipeline

### 7.1 VisionDetector

The VisionDetector subscribes to compressed camera images.

It performs YOLO-based inference and produces a `VisionResult`.

The result contains the frame identifier, spaghetti confidence, and detection-validity flag.

The YOLO model and preprocessing configuration were revised during experimentation. The exact production model version, threshold, and inference configuration must be verified in the latest code.

### 7.2 FilamentMonitor

The FilamentMonitor receives filament telemetry from the ESP32-CAM.

Its responsibilities include evaluating:

- Filament presence.
- Filament movement.
- Filament tangle state.

It publishes detection results as `FilamentResult`.

Filament stuck detection is not necessarily equivalent to a confirmed printer fault.

The system also considers whether the printer is printing or moving.

### 7.3 PrinterMotionDetector

The PrinterMotionDetector processes camera images to estimate printer movement.

Earlier experiments investigated ArUco markers.

During M9, the project selected whole-image frame difference for the MVP instead of relying on ArUco detection.

The movement detector uses historical image information to determine whether meaningful movement has occurred.

The earlier tested configuration included:

- Frame history/buffer size: 10.
- Pixel-difference threshold: 12.
- Changed-pixel fraction threshold: 0.1.

The latest runtime values should be checked against configuration.

The node also provides a ROS 2 service used when printer movement needs to be evaluated.

### 7.4 Movement-Check Service

The service observed in the project is:

`/printer1/is_printer_moving`

Type:

`fault_detector_interfaces/srv/PrinterMotion`

FaultManager uses the service as part of its decision-making process for faults requiring printer-movement verification.

The exact request and response field definitions need to be verified against the latest `.srv` file.

---

## 8. FaultManager

FaultManager is responsible for converting detection results into actionable fault events.

It combines information from the vision detector, filament monitor, and printer-movement verification when applicable.

### 8.1 Fault Types

The existing system detects the following fault categories:

- Spaghetti.
- Filament runout.
- Filament tangle.
- Filament stuck/stall.

### 8.2 Fault Evaluation

A detection result does not always represent a confirmed fault.

For example, filament motion may be absent while a printer is not actively printing.

The project explicitly implemented an additional movement/printing condition for declaring a stuck-filament fault.

Consequently, a true `filament_stuck_detected` field does not necessarily produce an active stuck `FaultEvent`.

The exact conditions for each fault type are defined in FaultManager and its associated detection logic.

### 8.3 Fault Lifecycle

The M10/M11 fault lifecycle uses latched states.

```text
      Detection Result
             |
             v
       Fault Evaluation
             |
       Fault Confirmed?
          /       \
        No         Yes
        |           |
        v           v
    No event    Already active?
                  /       \
                Yes        No
                 |          |
                 v          v
            Suppress     Latch fault
            duplicate        |
                             v
                      FaultEvent
                       active=True
```

Once a fault becomes active, repeated observations of that same active fault do not repeatedly publish activation events.

This avoids unnecessary repeated alarms and pause requests.

### 8.4 Fault Reset

FaultManager supports operator-initiated fault reset.

M11 introduced a reset-all mechanism.

The reset workflow clears latched fault state and publishes an inactive reset event.

Relevant detection nodes use this notification to clear historical detection state and rearm fault detection.

This includes resetting vision and printer-movement history buffers.

Resetting faults does not command the printer to resume.

If the underlying fault condition persists, it may be detected again when monitoring continues.

### 8.5 Confirmed Printer Resumption

M11 integrated confirmed printer resumption with fault rearming.

When the operator resumes printing from the printer LCD and the system confirms resumption, fault detection can be rearmed.

If the original fault persists, the next relevant telemetry or image observations can activate the fault again.

The system can then request another pause.

---

## 9. AlarmManager

AlarmManager is responsible for notifying the operator about faults and managing alarm acknowledgment.

### 9.1 Notification Mechanisms

The system includes:

- Telegram notifications.
- Local alarm mechanisms.
- ESP32-CAM buzzer/alarm interaction.

The alarm subsystem operates on fault events generated by FaultManager.

### 9.2 Telegram Notifications

Telegram is used to notify the operator of detected faults.

The project also supports operator acknowledgment and reset operations through Telegram.

Spaghetti-fault notification design includes the original camera JPEG as evidence.

The alarm implementation maintains information needed to associate operator actions with the appropriate fault incident.

### 9.3 Acknowledgment

Acknowledgment and fault reset are distinct actions.

Acknowledgment:

- Silences the relevant alarm.
- Does not clear the active fault.
- Does not resume the printer.

The existing implementation allows acknowledgment through Telegram and ESP32 interaction.

### 9.4 Reset

After acknowledgment, an operator may reset the fault through Telegram.

The M11 implementation prevents an old reset action from affecting a later fault incident.

Reset requests are handled through the existing FaultManager reset mechanism.

### 9.5 Network Failure Handling

Telegram communication errors were observed during development.

The implementation was updated to handle network connection failures without allowing Telegram errors to crash the alarm manager and prevent local fault handling or printer pause.

The exact retry and polling-thread lifecycle requires verification against the latest code.

---

## 10. PrinterController Architecture

M11 introduced printer control through a backend-independent Python interface.

The responsibility is deliberately limited to the fault detector's needs.

### 10.1 Architecture

```text
          FaultManager
               |
          FaultEvent
          active=True
               |
               v
       PrinterControllerNode
               |
               v
       PrinterController
        (abstraction)
               |
               v
        MarlinController
               |
           pyserial
               |
               v
          Ender 3 V2
```

The ROS 2 node handles ROS communication.

The controller abstraction defines the expected operations.

The Marlin backend communicates with printer firmware.

### 10.2 Controller Interface

The controller abstraction includes operations such as:

- `get_connection_status()`
- `get_printer_status()`
- `pause_print()`
- `resume_print()`
- `is_printer_moving()`
- `react_to_fault_event()`

The interface also defines operation outcomes and controller errors.

Although a cancellation operation was considered in the abstraction, automatic cancellation is not part of the fault-detector workflow.

### 10.3 Connection and Printer State

The system distinguishes printer connection status from printer operational status.

Connection states include connected, disconnected, connecting, and unknown.

Printer states include conditions such as printing, paused, idle, and unknown.

A further distinction between idle and finished was considered in the printer-state design.

The exact final enum members should be verified in the current implementation.

A printer with unknown status must not be automatically assumed idle or printing.

### 10.4 Marlin Backend

The existing printer is connected through:

`/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0`

Baud rate:

`250000`

The backend communicates with Marlin through serial commands and firmware responses.

Commands and mechanisms discussed and tested during M11 include:

- `M115` for firmware identification.
- `M27` for SD print information.
- `M25` for pause.
- Marlin pause/resume action messages and confirmation prompts.
- Explicit resume handling using the firmware's supported recovery mechanism.

The exact final resume command sequence should be checked against `MarlinController`.

### 10.5 Automatic Pause

The PrinterControllerNode subscribes to:

`/printer1/fault/event`

When an active fault arrives, the node evaluates the current controller/printer state and requests a pause when appropriate.

Inactive/reset events do not trigger printer resumption.

The implementation includes protections against unnecessary duplicate pause requests and handles delayed or uncertain Marlin responses.

### 10.6 Resume

Resumption is explicitly user-initiated.

The fault detector does not automatically resume a print when a fault clears.

Marlin resume behavior was tested and refined during M11, including handling of firmware confirmations.

### 10.7 Printer-Control Services

Services observed in project discussions include:

| Service | Interface | Purpose |
|---|---|---|
| `/printer1/printer_status` | `GetPrinterStatus` | Query printer status |
| `/printer1/resume_printer` | `ResumePrinting` | Request explicit resume |
| `/printer1/fault_reset` | `ResetFault` | Request fault reset |
| `/printer1/is_printer_moving` | `PrinterMotion` | Query camera-based movement evidence |

All are associated with the existing `/printer1` namespace.

Exact request/response definitions and current service names must be verified against the source.

### 10.8 Printer-Control Policy

The following rules are part of the existing system:

1. Active faults may automatically pause printing.
2. Resumption requires operator initiation.
3. Acknowledgment never resumes printing.
4. Resetting faults never automatically resumes printing.
5. A fault remaining after rearming may trigger another pause.
6. The fault detector never automatically cancels printing.
7. Printer cancellation remains the responsibility of the operator or external printer-management software.

The tested MVP focuses on Marlin SD-card printing.

Klipper/Moonraker and broader print-host integration are not part of the verified M11 implementation.

---

## 11. Operator Recovery Workflow

The implemented recovery flow can be represented as:

```text
        Fault Detected
              |
              v
       FaultManager
       latches fault
              |
              v
       FaultEvent(active=True)
              |
        +-----+-----+
        |           |
        v           v
   AlarmManager   PrinterController
        |           |
        v           v
   Notify User    Pause Print
        |
        v
   User Acknowledges
        |
        v
   Alarm Silenced
        |
        v
   Fault Remains Active
        |
        +-------------------------+
        |                         |
        v                         v
   User Resets Fault      User Resumes Print
        |                         |
        v                         v
   Fault State Reset       Confirmed Resumption
        |                         |
        v                         v
   Detection Rearmed       Detection Rearmed
        |                         |
        +------------+------------+
                     |
                     v
          Monitor New Observations
                     |
             Fault Still Present?
                  /      \
                Yes       No
                 |         |
                 v         v
          New Fault      Continue
          Activation     Monitoring
                 |
                 v
           Pause Again
```

This represents the verified behavior and policy, not the exact ordering of every internal callback.

In particular, fault reset and printer resumption must remain independent operations.

### M11 Recovery Tests

The final M11 tests included:

**Test 1 — Telegram reset**

Runout was detected, acknowledged, and reset through Telegram without removing the underlying runout condition.

Result: The fault was detected again on subsequent ESP32 telemetry.

**Test 2 — Printer resumption**

Runout was detected and printing paused. The printer was then resumed without correcting the fault.

Result: Fault detection was rearmed, runout was detected again, and another pause was requested.

**Test 3 — Stale Telegram action**

A previously used Telegram reset action was attempted after the original incident had been reset and a new incident had occurred.

Result: The old action could not reset the newer incident.

These tests verify the single-printer recovery workflow. They do not establish multi-client isolation.

---

## 12. Current State Ownership

The existing implementation operates with one logical printer pipeline.

The following components maintain or use state.

| Component | Relevant state |
|---|---|
| ESP32-CAM | Device ID, boot ID, frame counter, sensor state |
| HTTPReceiver | Request metadata and frame processing |
| VisionDetector | Inference state and relevant detection history |
| FilamentMonitor | Filament measurements and detection state |
| PrinterMotionDetector | Image history and movement information |
| FaultManager | Active/latched fault state and pending decisions |
| AlarmManager | Alarm acknowledgment and notification state |
| TelegramAlarm | Operator callbacks and incident/reset tokens |
| PrinterControllerNode | ROS service and fault-event interactions |
| MarlinController | Serial connection, printer status, pending commands and confirmations |

This table describes logical state ownership.

It does not establish whether individual variables are instance attributes, module-level objects, shared dictionaries, or thread-safe structures.

Those are implementation details to inspect in M12 Issue 1.

---

## 13. Current Single-Client Assumptions

The following limitations define the starting point for M12.

### 13.1 One Printer Namespace

The verified runtime operates under:

`/printer1`

It does not yet demonstrate independent `/printer1` and `/printer2` pipelines.

### 13.2 One Logical Processing Pipeline

The existing integration has been tested using one active sensor-client/printer relationship.

Independent detection-state isolation for multiple clients has not been demonstrated.

### 13.3 One Printer Controller

The implemented controller operates the physical Ender 3 V2.

Multiple independent controller instances and routing to different hardware have not been verified.

### 13.4 No Verified Device Registry

The HTTP protocol includes a device identifier.

However, the project history does not establish a complete device-to-printer registry that maps multiple ESP32-CAM identities to separate logical printers.

### 13.5 Frame Identity Is Not Proven Globally Unique

The client provides:

- Device ID.
- Boot ID.
- Frame ID.

However, the existing ROS 2 messages and processing components have not yet been audited to confirm that all necessary identity information is preserved.

The same frame ID may legitimately occur on another device or after a restart.

### 13.6 Fault-State Isolation Is Unverified

FaultManager has been tested with one printer.

The project does not yet demonstrate that simultaneous faults from different printers remain independent.

### 13.7 Alarm and Recovery Isolation Is Unverified

The existing Telegram and ESP32 acknowledgment/reset workflows operate in the single-printer system.

They have not yet been tested with simultaneous incidents belonging to different printers.

### 13.8 Concurrent HTTP Safety Is Unverified

The current HTTP server uses Flask/Waitress.

The retrieved project history does not establish whether shared application state and ROS message publication are safe under concurrent requests from independent clients.

This requires direct inspection and testing.

---

## 14. Verified Capabilities

The following capabilities have been demonstrated during previous milestones.

| Capability | Evidence |
|---|---|
| ESP32-CAM image acquisition | M1/M3 implementation tests |
| Filament telemetry acquisition | M2/M3 implementation tests |
| HTTP image and telemetry transmission | M3 tests |
| HTTP-to-ROS 2 processing | M7 integration |
| Vision and filament result publication | M7/M9 ROS experiments |
| Camera and transmission configuration | M9 experiments |
| Camera-based frame-difference movement detection | M9 experiments |
| ROS fault decision processing | M7–M10 tests |
| Fault activation and latching | M10 implementation |
| Telegram and local alarm integration | M10 integration |
| Operator acknowledgment | M10/M11 integration |
| Fault reset and rearming | M10/M11 integration |
| Marlin pause and resume | M11 physical-printer tests |
| Recovery after persistent runout | M11 final tests |
| Prevention of stale Telegram reset actions | M11 final tests |

These results apply to the demonstrated single-client implementation.

They do not establish support for two concurrent clients.

---

## 15. Details Requiring Source-Code Verification

Before finalizing the M12 architecture decision, inspect the current source files to establish:

- [ ] Exact launch configuration and node instances.
- [ ] Absolute versus relative ROS 2 topic and service names.
- [ ] Final custom `.msg` field names and types.
- [ ] Final custom `.srv` definitions.
- [ ] DDS QoS settings for each topic.
- [ ] HTTP worker configuration and thread safety.
- [ ] How HTTP requests are associated with ROS publishers.
- [ ] Whether `device_id` and `boot_id` survive the complete pipeline.
- [ ] Frame ordering and duplicate-frame handling.
- [ ] Ownership of vision and movement history buffers.
- [ ] Filament-monitor state ownership.
- [ ] FaultManager dictionaries and asynchronous service requests.
- [ ] AlarmManager and Telegram callback-token ownership.
- [ ] ESP32 alarm acknowledgment routing.
- [ ] PrinterController configuration and connection ownership.
- [ ] Final Marlin pause/resume command sequence.
- [ ] Reset/rearming behavior when stale frames or queued results remain.

These are verification tasks, not confirmed implementation defects.

---

## 16. Architecture Summary

The existing single-client architecture consists of:

**Sensor layer:** One ESP32-CAM capturing JPEG images and filament sensor readings.

**Transport layer:** HTTP POST requests carrying JPEG payloads and sensor metadata.

**ROS 2 integration layer:** An HTTP receiver publishing custom ROS 2 image and telemetry messages under `/printer1`.

**Detection layer:** Vision, filament, and printer-motion components producing observations used by FaultManager.

**Decision layer:** FaultManager evaluating detections, latching active faults, and publishing fault events.

**Alarm layer:** AlarmManager providing Telegram/local notifications, acknowledgment, and operator recovery interactions.

**Control layer:** PrinterControllerNode coordinating with a Marlin backend to pause the Ender 3 V2 when an active fault requires intervention.

**Recovery layer:** Operator-initiated acknowledgment, fault reset, and printer resumption, with rearming that allows persistent faults to be detected again.

The system has demonstrated end-to-end single-client operation, including automated pause and operator recovery.

The remaining architectural challenge is to extend this system so that multiple independent clients and printers can operate concurrently without sharing incorrect state or misrouting commands.

---

## 17. M12 Baseline Conclusion

The M11 system provides a functioning single-client architecture with separate sensing, detection, decision, notification, and printer-control responsibilities.

Its modular ROS 2 design and existing `/printer1` namespace provide a useful starting point for multi-client support.

However, the current integration has not demonstrated independent client-to-printer associations, per-printer state isolation, concurrent request safety, or multi-printer command routing.

**M12 should preserve the existing single-client behavior while introducing verified isolation between clients, detection state, faults, alarms, recovery operations, and printer commands.**

The next step in Issue 1 is to inspect the current code and use the findings to finalize the multi-client architecture decision.

