# M13 — Issue #3: System State and Operator Controls

## Overview

This issue extends the existing ROS 2 backend to expose system state and operator controls to a future Web UI.

The implementation reuses the existing fault detection, alarm management, HTTP receiver, and printer control components.

No Web UI is implemented in this issue.

The system now provides ROS 2 services for:

- Querying active printer faults.
- Querying alarm and acknowledgment states.
- Monitoring ESP32-CAM client activity.
- Querying printer status and connection status.
- Acknowledging alarms without resetting faults.
- Reusing existing fault reset and printer resume operations.

The implementation supports the existing multi-client architecture introduced in M12.

## 1. Architecture

The system consists of global and per-printer ROS 2 nodes.

**Global nodes:**
- `HTTPReceiverNode`
- `AlarmManagerNode`

**Per-printer nodes:**
- `VisionDetectorNode`
- `FilamentMonitorNode`
- `FaultManagerNode`
- `PrinterControllerNode`

The future Web UI will communicate with the ROS 2 backend through these interfaces.

```text
                 Future Web UI
                       |
                 ROS 2 Services
                       |
        +--------------+---------------+
        |              |               |
   HTTP Receiver   Alarm Manager   Printer Controllers
        |              |               |
   Client Status   Alarm Status     Printer Status
                   Acknowledge      Resume Printing
                       |
                Fault Managers
                       |
                 Active Faults
                 Fault Reset
```

Each printer retains its own fault and printer-control state.

Alarm management and HTTP client monitoring remain global.

## 2. Active Fault State

### Service

```text
/<printer_id>/get_active_faults
```

Interface:

`fault_detector_interfaces/srv/GetActiveFaults`

Response:

```text
bool spaghetti_active
bool runout_active
bool tangle_active
bool stuck_active
```

The service returns the currently active faults maintained by the corresponding `FaultManager`.

Fault state is independent of alarm acknowledgment.

### Example

```bash
ros2 service call /printer01/get_active_faults \
  fault_detector_interfaces/srv/GetActiveFaults "{}"
```

Example response:

```yaml
spaghetti_active: false
runout_active: true
tangle_active: false
stuck_active: false
```

## 3. Alarm State

### Service

```text
/get_alarm_status
```

Interface:

`fault_detector_interfaces/srv/GetAlarmStatus`

Request:

```text
string printer_id
```

Response:

```text
bool known
bool spaghetti_alarm_active
bool runout_alarm_active
bool tangle_alarm_active
bool stuck_alarm_active
bool acknowledged
```

The service exposes the alarm state associated with a registered printer.

Alarm states indicate which alarms are currently active.

The acknowledgment field indicates whether the printer's alarms have been acknowledged.

Acknowledgment does not clear the underlying fault state.

### Example

```bash
ros2 service call /get_alarm_status \
  fault_detector_interfaces/srv/GetAlarmStatus \
  "{printer_id: printer01}"
```

Unknown printer IDs return `known: false`.

## 4. ESP32-CAM Client Activity

### Implementation

The HTTP receiver tracks the time of the most recently accepted valid frame for each registered device.

Timestamps are generated using:

```python
time.monotonic()
```

A thread lock protects access to the shared timestamp dictionary.

Timestamps are updated only after successful frame validation and processing.

Invalid or rejected HTTP requests do not update client activity.

### Activity states

| State | Meaning |
|---|---|
| `never_seen` | No valid frame received since receiver startup |
| `receiving` | Last valid frame received within 15 seconds |
| `stale` | More than 15 seconds since the last valid frame |

The 15-second timeout is a fixed initial value.

These states indicate frame-reception activity, not persistent TCP or Wi-Fi connectivity.

### Service

```text
/get_client_status
```

Interface:

`fault_detector_interfaces/srv/GetClientStatus`

Request:

```text
string device_id
```

Response:

```text
bool known
string status
```

Unknown devices return:

```yaml
known: false
status: unknown
```

### Example

```bash
ros2 service call /get_client_status \
  fault_detector_interfaces/srv/GetClientStatus \
  "{device_id: printer-client-01}"
```

Client activity is tracked independently for each registered ESP32-CAM.

## 5. Printer Status and Connection Monitoring

### Service

```text
/<printer_id>/printer_status
```

Interface:

`fault_detector_interfaces/srv/GetPrinterStatus`

The existing service was extended with a connection-status field.

Response:

```text
bool known
string status
string connection_status
string message
```

**Printing states:**

| State | Meaning |
|---|---|
| `printing` | Printer is printing |
| `paused` | Print is paused |
| `idle` | Printer is idle |
| `unknown` | Printing state cannot be determined |

**Connection states:**

| State | Meaning |
|---|---|
| `connected` | Printer connection is available |
| `disconnected` | Printer connection is unavailable |
| `connecting` | Connection is being established |
| `unknown` | Connection state is unknown |

The `known` field indicates whether the printing status could be determined.

### Example

```bash
ros2 service call /printer01/printer_status \
  fault_detector_interfaces/srv/GetPrinterStatus "{}"
```

Example connected response:

```yaml
known: true
status: idle
connection_status: connected
message: Printer status retrieved
```

Example disconnected response:

```yaml
known: false
status: unknown
connection_status: disconnected
message: Printer status is unknown
```

The disconnection behavior was tested with the Marlin controller.

The ROS 2 node remained operational after USB disconnection, and the service continued responding.

Automatic printer reconnection is not implemented in this issue.

## 6. Alarm Acknowledgment

### Service

```text
/acknowledge_alarm
```

Interface:

`fault_detector_interfaces/srv/AcknowledgeFault`

Request:

```text
string printer_id
```

Response:

```text
bool success
string message
```

The service allows an operator to acknowledge alarms associated with a specific printer.

It reuses the existing `AlarmManager.deactivate_alarm()` implementation.

### Behavior

When acknowledgment succeeds:

1. Active alarm outputs are deactivated.
2. The acknowledgment state is updated.
3. Underlying faults remain active.
4. No printer resume command is issued.

If the printer has no active alarms, the service returns `success: false`.

Unknown printer IDs are rejected.

### Example

```bash
ros2 service call /acknowledge_alarm \
  fault_detector_interfaces/srv/AcknowledgeFault \
  "{printer_id: printer01}"
```

Successful response:

```yaml
success: true
message: Alarms acknowledged for printer01
```

The existing ESP32-CAM and Telegram acknowledgment mechanisms remain available.

## 7. Existing Operator Controls

The following operations already existed and were reused.

| Service | Operation |
|---|---|
| `/<printer_id>/fault_reset` | Reset detected faults |
| `/<printer_id>/resume_printer` | Explicitly request printer resume |
| `/<printer_id>/esp/alarm/ack` | ESP32-CAM alarm acknowledgment |

The following safety policies remain unchanged:

- Fault detection may automatically pause printing.
- Printer resume must be user-initiated.
- Acknowledging alarms does not reset faults.
- Resetting faults does not automatically resume printing.
- The fault detector does not automatically cancel prints.

The Marlin controller reports operation outcomes and messages.

A successful resume request can indicate that the resume sequence has started. The actual printing state must be checked separately.

## 8. Validation

Testing was performed on Ubuntu 24.04 with ROS 2 Jazzy.

### Completed tests

| Test | Result |
|---|---|
| HTTP receiver initial client state | PASS |
| Client activity after valid HTTP frame | PASS |
| Client becomes stale after timeout | PASS |
| Invalid JPEG does not refresh activity | PASS |
| Independent client activity tracking | PASS |
| ROS 2 interface compilation | PASS |
| Active fault query | PASS |
| Fault activation and reset | PASS |
| Alarm status query | PASS |
| Alarm acknowledgment state transitions | PASS |
| Client activity ROS 2 service | PASS |
| Printer printing-status query | PASS |
| Printer USB disconnection handling | PASS |
| Acknowledgment with no active alarms | PASS |
| Acknowledgment with active runout alarm | PASS |
| Underlying fault preserved after acknowledgment | PASS |

### Remaining validation

- Final end-to-end test confirming that acknowledging `printer02` through the new global `/acknowledge_alarm` service does not alter `printer01`.

## 9. Known Limitations

**Client activity timeout**

The 15-second threshold is currently fixed.

**Printer reconnection**

The Marlin controller detects disconnection but does not automatically reconnect.

**ROS callback responsiveness**

The Marlin pause operation can wait for confirmation inside a ROS subscription callback, potentially delaying other callbacks when using a single-threaded executor.

**Resume completion**

The initial successful response to a resume request does not guarantee that Marlin has finished resuming.

**Authentication**

Client activity tracking relies on registered device identifiers. Device authentication remains outside the scope of this issue.

**Web UI**

The backend interfaces are implemented, but the actual Web UI and its ROS integration are not included.

## 10. Conclusion

Issue #3 establishes the backend interfaces required for displaying system state and performing basic operator actions.

The implementation preserves the existing ROS 2 architecture and avoids duplicating fault detection, alarm management, or printer-control logic.

The system now exposes active faults, alarm states, client activity, printer status, connection status, and alarm acknowledgment through ROS 2 services.

The next stage of M13 can focus on connecting these interfaces to the Web UI.

The final cross-printer acknowledgment isolation test remains to be confirmed before closing the issue.
