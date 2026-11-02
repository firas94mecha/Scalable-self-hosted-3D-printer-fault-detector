# M12 — Multi-Client Architecture Design

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M12 — Multi-Client Support  
**Status:** Architecture selected; implementation pending  
**Date:** November 2, 2026

---

## 1. Objective

Extend the existing single-client architecture to support multiple independent ESP32-CAM clients and their associated 3D printers.

### Milestone Acceptance Criteria

Two ESP32-CAM clients must operate concurrently while ensuring that:

- Camera images and sensor telemetry remain associated with their originating clients.
- Detection results remain associated with the correct printers.
- Fault detection and fault states remain independent.
- Alarms, acknowledgments, and resets affect only the intended printer.
- Printer-control commands reach only the intended printer.
- Client disconnections and restarts do not corrupt another client's state.

The implementation must preserve the functionality verified during M9, M10, and M11.

---

## 2. Selected Architecture

**Decision: Hybrid architecture with shared infrastructure and independent per-printer ROS 2 pipelines.**

Two ROS 2 nodes operate system-wide:

1. `HTTPReceiverNode`
2. `TelegramGatewayNode`

All other processing nodes operate as independent instances within printer-specific ROS 2 namespaces.

### Architecture Diagram

```text
ESP32-CAM A                    ESP32-CAM B
device_id: cam01               device_id: cam02
     |                               |
     | HTTP POST                     | HTTP POST
     |                               |
     +---------------+---------------+
                     |
                     v
              HTTPReceiverNode
                namespace: /
                     |
              Device Registry
                     |
             +-------+-------+
             |               |
             v               v
        /printer1         /printer2
             |               |
       VisionDetector   VisionDetector
             |               |
       FilamentMonitor  FilamentMonitor
             |               |
       MotionDetector   MotionDetector
             |               |
        FaultManager     FaultManager
             |               |
        AlarmManager     AlarmManager
             |               |
       PrinterController PrinterController
             |               |
             v               v
       MarlinController  MockController
             |               |
             v               v
         Ender 3 V2      Mock Printer


                 SHARED TELEGRAM

      /printer1/alarm_manager
                  |
                  | Notification Request
                  |
                  v
          /telegram/notifications
                  ^
                  |
                  | Notification Request
      /printer2/alarm_manager
                  |
                  v
           TelegramGatewayNode
              namespace: /
                  |
              TelegramAlarm
                  |
                  v
             Telegram API
                  |
                  v
             User Interaction
                  |
                  v
           TelegramGatewayNode
                  |
           Identify Printer
           Validate Action
                  |
          +-------+-------+
          |               |
          v               v
     /printer1         /printer2
     ACK / RESET       ACK / RESET
```

The diagram represents logical communication paths. Exact notification and action interfaces will be finalized during implementation.

---

## 3. Node Organization

### 3.1 Shared Nodes

| Node | Namespace | Instances | Responsibility |
|---|---|---|---|
| HTTPReceiverNode | `/` | 1 | Receive client HTTP requests and route data |
| TelegramGatewayNode | `/` | 1 | Send Telegram notifications and process user interactions |

### 3.2 Printer-Specific Nodes

| Node | Namespace | Instances |
|---|---|---|
| VisionDetectorNode | `/printerN` | One per printer |
| FilamentMonitorNode | `/printerN` | One per printer |
| PrinterMotionDetectorNode | `/printerN` | One per printer |
| FaultManagerNode | `/printerN` | One per printer |
| AlarmManagerNode | `/printerN` | One per printer |
| PrinterControllerNode | `/printerN` | One per printer |

Each printer-specific node maintains its own processing state.

Namespaces provide topic and service separation, while independent node instances provide state separation.

**ROS 2 namespaces do not automatically create node instances or guarantee memory isolation.**

---

## 4. Device and Printer Identity

The architecture distinguishes three concepts.

### Device ID

Identifies the physical ESP32-CAM client.

Example:

`device_id = cam01`

The device ID is transmitted through the existing `X-Device-ID` HTTP header.

### Printer ID

Identifies the physical printer associated with the client.

Example:

`printer_id = printer1`

### ROS 2 Namespace

Identifies the ROS 2 processing pipeline.

Example:

`/printer1`

Namespaces are associated with **printers**, not physical ESP32-CAM devices.

This allows an ESP32-CAM to be replaced without renaming the printer's ROS 2 pipeline.

### Device-to-Printer Mapping

The HTTP receiver uses a server-side device registry.

Conceptual configuration:

```yaml
printers:
  printer1:
    device_id: cam01
    controller: marlin

  printer2:
    device_id: cam02
    controller: mock
```

The configuration is illustrative; its exact structure will be finalized during implementation.

For the M12 MVP:

- One sensor client is associated with one printer.
- Each configured device ID is unique.
- Each printer ID is unique.
- Unknown or unconfigured clients are rejected.
- Device registration is static.
- Automatic client discovery is not required.

The registry provides routing information. An HTTP device-ID header alone is not authentication.

---

## 5. Shared HTTPReceiverNode

### 5.1 Responsibilities

The HTTP receiver operates in the root namespace:

`/http_receiver`

It is the single HTTP entry point for all ESP32-CAM clients.

Its responsibilities include:

1. Accept incoming HTTP requests.
2. Validate request metadata and JPEG payloads.
3. Extract the originating `device_id`.
4. Resolve the associated `printer_id`.
5. Construct ROS 2 image and telemetry messages.
6. Publish messages into the correct printer namespace.

### 5.2 TCP Connections

Each ESP32-CAM establishes its own TCP connection to the server.

Multiple clients can use the same server IP address and HTTP port without sharing a TCP connection.

The HTTP server handles these independent connections.

Concurrency and thread safety must still be verified at the application level.

### 5.3 ROS 2 Publisher Routing

The receiver creates publishers for each configured printer.

Example:

```text
HTTPReceiverNode
    |
    +-- /printer1/image/compressed
    +-- /printer1/filament/telemetry
    |
    +-- /printer2/image/compressed
    +-- /printer2/filament/telemetry
```

Publishers should be created during initialization using the configured printer registry.

The HTTP receiver selects the correct publisher based on the incoming device ID.

Example:

```text
X-Device-ID: cam01
        |
        v
Registry lookup
        |
        v
printer_id: printer1
        |
        v
/printer1/image/compressed
```

The same procedure applies to Client B and Printer2.

A node operating in `/` can publish to another namespace by using absolute topic names.

### 5.4 Frame Identification

The existing HTTP protocol includes:

- `X-Device-ID`
- `X-Boot-ID`
- `X-Frame-ID`

For reliable per-client frame tracking, the logical identity of a frame is:

`(device_id, boot_id, frame_id)`

Identical frame IDs from different devices must not conflict.

A client restart must not interfere with another client's frame sequence.

Per-request processing must avoid unsafe shared mutable state.

---

## 6. Printer-Specific Processing Pipelines

Each printer has independent instances of the detection and control nodes.

Example:

```text
/printer1/image/compressed
            |
            v
/printer1/vision_detector
            |
            v
/printer1/vision/result
            |
            v
/printer1/fault_manager
            |
            v
/printer1/fault/event
```

An equivalent pipeline exists under `/printer2`.

### State Isolation

Independent node instances maintain separate:

- Vision detection state.
- Image movement history.
- Filament monitoring state.
- Fault detection and latching state.
- Alarm acknowledgment state.
- Printer connection and operational state.

No printer-specific node should unintentionally share mutable detection or control state with another printer's instance.

### Resource Considerations

Each VisionDetector instance may load an independent YOLO model.

This increases memory consumption as additional printers are added.

For M12, independent inference instances are accepted as the initial design.

A shared inference service may be considered in a later milestone if performance measurements justify it.

---

## 7. ROS 2 Naming Rules

Printer-specific nodes should use relative topic and service names wherever possible.

For example:

`image/compressed`

When the node operates under `/printer1`, ROS 2 resolves the name to:

`/printer1/image/compressed`

When launched under `/printer2`, the same relative name resolves to:

`/printer2/image/compressed`

Shared nodes use explicit absolute names when accessing printer-specific topics or services.

Examples:

`/printer1/image/compressed`

`/printer2/image/compressed`

System-wide communication topics also use absolute names.

Example:

`/telegram/notifications`

The existing code must be audited for hardcoded absolute topic and service names before launching multiple printer pipelines.

---

## 8. Message Identity Strategy

Namespaces and message identifiers have different responsibilities.

| Identity | Responsibility |
|---|---|
| `device_id` | Identify the physical sensor client |
| `printer_id` | Identify the monitored printer |
| ROS 2 namespace | Separate printer communication pipelines |
| `boot_id` | Distinguish device boot sessions |
| `frame_id` | Identify individual frames within a session |

### Detection Messages

The HTTP receiver must preserve sufficient device and frame metadata for downstream processing that requires it.

In particular, asynchronous frame correlation and stale-result handling must distinguish independent devices and boot sessions.

### FaultEvent

The existing message is retained for M12:

```text
string device_id
uint64 frame_id
string fault_type
bool active
```

`device_id` remains available for sensor provenance, logging, and debugging.

It is **not used to select the printer controller**.

Printer-specific fault events remain within their corresponding namespaces.

Examples:

`/printer1/fault/event`

`/printer2/fault/event`

A `printer_id` field is not required in `FaultEvent` solely for routing.

### Shared Messages

Messages crossing from printer-specific pipelines into shared system-wide components must explicitly identify their printer.

For example, a notification request sent to the shared Telegram gateway must identify the originating printer and fault incident.

---

## 9. FaultManager

Each printer has an independent FaultManager instance.

Example:

`/printer1/fault_manager`

`/printer2/fault_manager`

Each instance maintains its own latched fault state.

### Required Behavior

- Faults from Printer1 cannot activate Printer2 faults.
- Faults from Printer2 cannot activate Printer1 faults.
- Repeated detections of active faults do not generate unnecessary duplicate activation events.
- Fault reset affects only the selected printer.
- Detection-state rearming remains printer-specific.

The existing reset event mechanism is preserved:

```text
fault_type = "ALL"
active = False
```

Under M12, `ALL` means all applicable faults belonging to the selected printer pipeline.

It does not mean all faults throughout the system.

Resetting faults does not automatically resume printing.

---

## 10. Printer-Specific AlarmManager

Each printer has an independent AlarmManager instance.

Example:

`/printer1/alarm_manager`

`/printer2/alarm_manager`

AlarmManager remains responsible for:

- Printer-specific alarm state.
- Local alarm behavior.
- Alarm acknowledgment state.
- Coordinating existing printer-specific recovery interactions.
- Requesting Telegram notifications.

### Architectural Change

Currently, AlarmManager owns a `TelegramAlarm` Python object.

Under M12, this ownership changes.

AlarmManager no longer directly owns or manages Telegram communication.

Instead, it communicates with the shared TelegramGatewayNode through ROS 2.

AlarmManager retains printer-specific alarm state and business logic.

---

## 11. Shared TelegramGatewayNode

### 11.1 Responsibilities

The TelegramGatewayNode operates in the root namespace:

`/telegram_gateway`

It is responsible for system-wide Telegram integration.

The gateway owns one instance of the existing `TelegramAlarm` Python class.

Its responsibilities include:

- Sending Telegram notifications requested by printer-specific AlarmManagers.
- Receiving Telegram operator interactions.
- Identifying the target printer and fault incident.
- Routing acknowledgment requests.
- Routing fault-reset requests.
- Returning appropriate user feedback.

### 11.2 TelegramAlarm Ownership

The TelegramAlarm class remains a regular Python class.

It is not required to become a ROS 2 node itself.

```text
TelegramGatewayNode
        |
        v
   TelegramAlarm
        |
        v
   Telegram API
```

Only one Telegram component should consume Telegram bot updates.

This avoids competing polling loops using the same bot token.

### 11.3 Notification Flow

```text
/printer1/alarm_manager
         |
         | Notification request
         | printer_id = printer1
         | incident_id = ...
         | fault_type = RUNOUT
         v
/telegram/notifications
         |
         v
TelegramGatewayNode
         |
         v
TelegramAlarm
         |
         v
Telegram API
```

The shared notification interface must include sufficient identity information.

The implementation must also preserve existing photo notifications where applicable.

### 11.4 Acknowledgment Flow

```text
User presses ACK
        |
        v
TelegramAlarm
        |
        v
TelegramGatewayNode
        |
        | Identify printer
        | Identify incident
        v
Printer-specific alarm interface
        |
        v
/printer1/alarm_manager
        |
        v
Acknowledge alarm
```

The gateway routes requests but does not own the authoritative printer-specific acknowledgment state.

### 11.5 Fault Reset Flow

```text
User requests RESET
        |
        v
TelegramGatewayNode
        |
        | Identify printer
        | Identify incident
        v
Printer-specific recovery interface
        |
        v
Existing FaultManager reset workflow
```

The gateway must not bypass the existing fault-reset mechanism by directly fabricating fault events.

### 11.6 Incident Validation

Telegram operator actions must be associated with the intended:

- Printer.
- Fault incident.
- Requested operation.

Previously used or expired actions must not affect later incidents.

The existing M11 stale-action protection must be preserved.

### 11.7 Failure Isolation

Telegram network failures must not interrupt:

- Local alarm operation.
- Fault detection.
- Fault-state latching.
- Automatic printer pause.

Telegram network operations must not block time-critical ROS 2 callbacks.

---

## 12. PrinterController

Each printer has an independent PrinterControllerNode and backend instance.

Example:

```text
/printer1/printer_controller
           |
           v
    MarlinController
           |
           v
       Ender 3 V2
```

A second printer pipeline uses an independent controller.

For M12 testing:

```text
/printer2/printer_controller
           |
           v
      MockController
```

The controller is associated with its printer through configuration and namespace.

It does not use `device_id` to select the physical printer.

### Safety Rules

- Active faults may automatically request a pause.
- Pause requests must target only the associated printer.
- Resume remains operator-initiated.
- Acknowledgment does not resume printing.
- Fault reset does not resume printing.
- Clearing faults does not cancel printing.
- The system never automatically cancels a print.

---

## 13. Expected Benefits

### State Isolation

Each printer maintains independent detection, fault, alarm, and controller state.

### Code Reuse

Existing printer-specific nodes can be reused with minimal changes if their topic names and state ownership are compatible with namespaced execution.

### Shared Infrastructure

Only one HTTP server and one Telegram integration are required.

### Extensibility

Additional printers can be introduced by extending configuration and launching another namespaced processing pipeline.

### Maintainability

System-wide networking and Telegram responsibilities are separated from printer-specific monitoring and control responsibilities.

---

## 14. Known Tradeoffs and Limitations

### Resource Consumption

Independent VisionDetector instances may duplicate YOLO model memory.

### Shared Infrastructure Dependencies

Failure of the shared HTTPReceiver affects data ingestion for all clients.

Failure of TelegramGateway affects remote Telegram operations for all clients.

Telegram failure must remain independent of local safety and printer pause behavior.

### Static Configuration

Dynamic device discovery is not included in M12.

### Authentication

The `X-Device-ID` header is a client identity claim, not cryptographic authentication.

The initial deployment assumes a controlled local network. Stronger per-device authentication is deferred.

### One Client per Printer

Multiple ESP32-CAM devices monitoring one printer are outside M12 scope.

### Hardware Availability

M12 testing initially uses:

- One physical Ender 3 V2.
- A mocked second printer controller.

---

## 15. Implementation Verification Required

Before considering the architecture fully validated against the source code:

- [ ] Audit existing ROS 2 launch files.
- [ ] Verify relative and absolute topic/service names.
- [ ] Inspect current HTTPReceiver state and concurrency.
- [ ] Verify the current custom message definitions.
- [ ] Verify frame identity handling across asynchronous processing.
- [ ] Inspect per-node state ownership.
- [ ] Review AlarmManager and TelegramAlarm responsibilities.
- [ ] Define the shared Telegram notification interface.
- [ ] Define printer-specific acknowledgment/reset interfaces.
- [ ] Verify controller configurations and service routing.
- [ ] Test two namespaced pipelines concurrently.

These are implementation-verification tasks, not confirmed defects.

---

## 16. Architecture Decision Summary

M12 adopts a **hybrid ROS 2 architecture**.

**Shared infrastructure:**

- One HTTPReceiverNode.
- One TelegramGatewayNode.

**Printer-specific infrastructure:**

- Independent detection nodes.
- Independent FaultManager instances.
- Independent AlarmManager instances.
- Independent PrinterController instances.

**Identity strategy:**

- Device IDs identify ESP32-CAM clients.
- Printer IDs identify physical printers.
- Namespaces isolate printer-specific ROS 2 communication.
- Shared communication interfaces explicitly carry printer identity.
- Device and frame metadata are retained where necessary for provenance and correct processing.

This design prioritizes correctness, maintainability, and preservation of the verified single-printer implementation.

It establishes the architectural foundation for M12 multi-client support without requiring a complete redesign of the existing system.