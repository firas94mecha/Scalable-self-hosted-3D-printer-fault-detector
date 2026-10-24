# M11 — Issue 2: ROS 2 Printer Controller Node

## Objective

Implement a ROS 2 node that connects the firmware-independent `PrinterController` interface (M11, Issue 1) to the fault-detection system.

The node exposes printer status, reacts to active fault events by requesting a pause, and provides a service for an explicit resume request. **It does not implement firmware communication or decide when faults should be reset.**

## Architecture

```text
                          FaultManager
                               |
                      fault/event topic
                         (active=True)
                               |
                               v
                      PrinterControllerNode
                               |
                          pause_print()
                               |
                               v
                      PrinterController
                       (common interface)
                               |
                    MockPrinterController
                        (Issue 2 tests)

    Other ROS 2 nodes / future UI
                  |
         +--------+---------+
         |                  |
         v                  v
  printer_status       resume_printer
     service              service
         |                  |
         +--------+---------+
                  |
           PrinterControllerNode
```

Each node instance is intended to control one configured printer and can be launched in a printer-specific ROS 2 namespace (for example, `/printer1`).

## Implemented functionality

### 1. Fault-event subscription

- **Topic:** `fault/event`
- **Type:** `fault_detector_interfaces/msg/FaultEvent`
- When `active=True`, the node calls `PrinterController.pause_print()` and logs the operation outcome.
- When `active=False`, the node takes **no printer action**. Clearing a fault never automatically resumes printing.
- Controller exceptions are caught and logged so they do not terminate the callback.
- The mock controller returns `ALREADY_IN_TARGET_STATE` if the printer is already paused, preventing another simulated pause.

### 2. Printer-status service

- **Service:** `printer_status`
- **Type:** `fault_detector_interfaces/srv/GetPrinterStatus`

Response fields:

| Field | Meaning |
| --- | --- |
| `known` (`bool`) | Whether print-job status was determined |
| `status` (`string`) | `printing`, `paused`, `idle`, or `unknown` |
| `message` (`string`) | Status information or reason the query failed |

The node calls `get_printer_status()` on the controller and converts the `PrinterStatus` enum to its string value. If the controller returns `UNKNOWN` or raises a `PrinterControllerError`, the response reports `known=false` and `status="unknown"`.

**This is print-job status, not a measurement of physical motion.** The existing image-difference `PrinterMotionDetector` remains a separate component. Firmware-status-first selection and image-based fallback will be integrated later.

### 3. Explicit resume service

- **Service:** `resume_printer`
- **Type:** `fault_detector_interfaces/srv/ResumePrinting`

The service calls `PrinterController.resume_print()` and returns its outcome and message. Controller failures are logged and reported to the service caller.

**Important:** The current service executes the resume operation; it does not reset faults or check whether recovery is safe. A future, user-initiated recovery workflow will coordinate fault reset with this service. An inactive `fault/event` message must never trigger a resume automatically.

## Test backend

Issue 2 uses `MockPrinterController`, implemented for Issue 1, instead of a real printer connection. The mock supports simulated connection and print-job states and operation outcomes.

For successful fault-and-resume tests, the mock was initialized as `CONNECTED` and `PRINTING`. Its default status is `UNKNOWN`; a disconnected mock is expected to produce an unavailable status response.

Actual USB serial communication with Marlin and HTTP communication with Moonraker are **out of scope** for this issue.

## Manual ROS 2 verification

The node was tested under the `/printer1` namespace.

Start the ROS 2 system with the project's launch file:

```bash
ros2 launch fault_detector_nodes launch.py
```

In another terminal with the workspace sourced, query printer status:

```bash
ros2 service call /printer1/printer_status \
  fault_detector_interfaces/srv/GetPrinterStatus "{}"
```

Example response for a connected, printing mock:

```text
known=True, status='printing', message='Printer status retrieved'
```

With the mock disconnected, the response reports `known=False` and `status='unknown'` rather than returning a stale printing state.

To exercise the fault subscription in an **isolated test environment** (avoid triggering other live fault/alarm subscribers):

```bash
ros2 topic pub --once /printer1/fault/event \
  fault_detector_interfaces/msg/FaultEvent "{active: true}"
```

A connected mock initially in `PRINTING` transitions to `PAUSED`. Sending the active event again results in `ALREADY_IN_TARGET_STATE`. Sending `active: false` does not change the paused state.

Inspect the resume interface and issue a manual resume request:

```bash
ros2 interface show fault_detector_interfaces/srv/ResumePrinting
ros2 service call /printer1/resume_printer \
  fault_detector_interfaces/srv/ResumePrinting "{}"
```

The mock transitions from `PAUSED` to `PRINTING`; a repeated resume request reports `ALREADY_IN_TARGET_STATE`.

## Verification results

The following scenarios were executed successfully with the mock backend:

| Scenario | Verified behavior |
| --- | --- |
| Connected printer-status query | `known=True`, appropriate status returned |
| Disconnected printer-status query | `known=False`, `status='unknown'`, node remains operational |
| Active fault while printing | Pause requested; mock transitions to `PAUSED` |
| Repeated active fault | Already-paused outcome, no additional mock state change |
| Inactive fault | Printer remains `PAUSED` |
| Explicit resume request | Mock transitions to `PRINTING` |
| Repeated resume request | Already-in-target-state outcome |

These are **ROS 2 integration tests with simulated printer behavior**. They do not validate a real printer's pause/resume semantics or confirm physical motion has stopped.

## Design boundaries and follow-up work

- **Issue 3 — Marlin backend:** Implement and test USB serial/G-code interaction with the Ender 3 V2, including timeouts and limitations of different print modes.
- **Issue 4 — Klipper backend:** Implement Moonraker API communication.
- **Issue 5 — End-to-end integration:** Coordinate user-requested fault reset and resume; add the separate **End Monitoring** workflow (disable fault detection and reset fault state without cancelling or otherwise commanding the printer); integrate the existing image-difference fallback when firmware print status is unavailable.
- **Multi-printer safety:** Before deploying multiple instances, verify printer-specific namespace routing or explicit filtering so that a fault from one printer cannot pause another.
- **Delivery and failures:** The fault topic does not acknowledge that the printer actually paused. Real backends will need bounded communication timeouts, operation reporting, and verification of the resulting state where possible.

## Conclusion

**Issue 2 is complete for the mock-based ROS 2 integration scope.** `PrinterControllerNode` provides a working printer-status service, pauses in response to active fault events, and accepts explicit resume requests. Firmware-specific control and coordinated recovery remain separate, follow-up work.
