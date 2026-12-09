## Duplicate HTTP request detection is deferred.

> Historical development record. Current installation, configuration and detection behavior are described in the Community Edition [operation guide](m13-user-guide.md). Historical values and results below are retained as evidence, not current setup instructions.

The current ESP32-CAM firmware sends each captured frame once without application-level retries. TCP handles packet retransmission without duplicating HTTP requests at the application layer.

The server will accept valid frames without maintaining a duplicate-frame registry. Frame metadata (device_id, boot_id, frame_id) remains available for correlation and diagnostics.

Duplicate detection can be introduced later if application-level retries, replay-related failures, or other requirements make it necessary.


##Frame Ordering and Duplicate Handling — M12

The system processes valid incoming frames in their arrival order without attempting to reorder frames by their capture sequence.

The ESP32-CAM firmware transmits frames sequentially using blocking HTTP POST operations and does not implement application-level retransmission.

The fault-detection algorithms are designed to tolerate occasional dropped frames and minor arrival-order variations.

Strict ordering and duplicate rejection are therefore not required for the M12 MVP.

The server preserves device, boot-session, and frame metadata where needed for correlation and diagnostics.

More advanced frame-ordering mechanisms may be introduced if testing reveals a practical reliability problem.

## M12 — Issue 3: Concurrent HTTP Clients and Independent Frame Tracking

**Status: Completed — HTTP-level acceptance tests passed.**

### Implementation Decisions

- Retained the existing shared Flask/Waitress HTTP receiver.
- No application-level duplicate rejection was introduced.
- No frame-reordering mechanism was introduced.
- The current ESP32-CAM firmware transmits frames sequentially without application-level retransmission.
- Device identification continues using `device_id`, `boot_id`, and `frame_id`.
- Server-side registry validation prevents unknown devices from entering the processing pipeline.

### Tests Performed

**Test 1 — Two Physical Clients**

- Connected two ESP32-CAM clients to one HTTP receiver.
- Both transmitted JPEG images and sensor metadata approximately every three seconds.
- Verified independent device IDs, boot IDs, and frame counters.
- Both clients successfully transmitted frames with identical frame IDs.

**Result: PASS**

**Test 2 — Concurrent Request Processing**

- Configured Waitress with four worker threads.
- Introduced a two-second processing delay in the HTTP callback.
- Used a thread-safe counter to measure overlapping callbacks.
- Observed a maximum of two simultaneously executing callbacks.

**Result: PASS**

**Test 3 — Client Disconnection and Reconnection**

- Disconnected Client 01 while Client 02 remained operational.
- Verified Client 02 continued transmitting frames without missing frame IDs in the observed sequence.
- Reconnected Client 01.
- Verified a new boot ID and frame counter reset.
- Confirmed Client 02 continued operating with its original boot ID.

**Result: PASS**

### Observations

Occasional HTTP frame-arrival delays of approximately 12–13 seconds were observed, followed by short intervals between consecutive frames.

The cause was not determined during this experiment.

No missing frame IDs were observed in the provided test logs.

### Limitations

These tests verify HTTP-level concurrency and independent client communication.

Concurrent ROS 2 publisher behavior and namespace-based message routing remain to be verified during the next implementation stage.

### Conclusion

The shared HTTP receiver successfully handled two physical ESP32-CAM clients, including overlapping requests, independent disconnection, and reconnection.

No additional HTTP concurrency architecture is required for the M12 MVP based on these tests.

## Summary

Implemented and tested multi-printer ROS 2 message routing and independent fault-detection pipelines.

The system now supports two physical ESP32-CAM clients communicating with a single HTTP receiver while maintaining separate ROS 2 namespaces, processing nodes, detection states, and fault management.

This work completes issues #106, #107, and #108.

---

## #106 — Introduce Per-Printer ROS 2 Namespaces and Message Routing

### Implementation

- Retained a single shared HTTPReceiverNode for all registered clients.
- Integrated the device-to-printer registry into ROS 2 message routing.
- Replaced shared image and telemetry publishers with per-printer publisher dictionaries.
- Created printer-specific topics:
  - `/printer01/image/compressed`
  - `/printer01/filament/telemetry`
  - `/printer02/image/compressed`
  - `/printer02/filament/telemetry`
- Implemented routing based on the incoming `device_id`.
- Added per-printer alarm subscriptions and ESP acknowledgment service clients.
- Implemented independent alarm-state tracking and printer-specific HTTP `X-Buzzer` responses.
- Configured processing nodes to operate within independent ROS 2 namespaces.

### Verification

- Verified simultaneous HTTP communication from two physical ESP32-CAM clients.
- Confirmed correct device-to-printer association.
- Verified that both clients publish images and telemetry to their respective namespaces.
- Inspected ROS 2 nodes, topics, subscriptions, and services.
- Confirmed successful message routing without cross-printer interference.

**Result: PASS**

---

## #107 — Isolate Vision, Filament, and Printer Motion Detection State

### Implementation

- Launched independent instances of the existing detection nodes for each printer.
- Used ROS 2 namespaces to isolate subscriptions, publishers, services, and node-local processing state.
- Maintained separate YOLO inference instances for each printer.
- Maintained independent filament monitoring and printer motion detection.

### Verification

**FilamentMonitor**
- Tested independent telemetry processing.
- Verified that sensor-state changes affect only the corresponding printer.

**VisionDetector**
- Verified independent image subscriptions and YOLO inference.
- Tested spaghetti detection independently on both camera streams.

**PrinterMotionDetector**
- Verified independent motion-detection services.
- Tested motion detection with different movement conditions for each camera.
- Confirmed independent frame-buffer processing.

**Result: PASS**

---

## #108 — Implement Per-Printer Fault Management and Reset

### Implementation

- Launched separate FaultManager instances for each printer namespace.
- Isolated fault-event topics and fault-reset services.
- Preserved independent fault-detection counters and active fault states.
- Retained the existing fault-latching and reset behavior.
- Avoided introducing unnecessary shared fault state between printers.

### Verification

- Tested runout detection independently on both printers.
- Tested spaghetti fault detection independently on both printers.
- Verified simultaneous faults on both printers.
- Tested printer-specific fault-reset services.
- Confirmed that resetting Printer 01 does not reset Printer 02.
- Confirmed that resetting Printer 02 does not reset Printer 01.
- Verified that persistent fault conditions can trigger detection again after reset.

**Result: PASS**

---

## Integration Test Environment

- Ubuntu 24.04 LTS
- ROS 2 Jazzy
- Flask + Waitress HTTP receiver
- Two physical ESP32-CAM clients
- Independent printer namespaces: `/printer01` and `/printer02`
- Existing YOLO-based spaghetti detection
- Filament runout and tachometer telemetry

Both ESP32-CAM clients were tested simultaneously against the same HTTP server.

## Remaining Work

- Complete device-scoped alarm management and operator actions (#109).
- Implement the shared TelegramGatewayNode.
- Complete printer-specific controller integration and mock-printer testing.
- Perform final end-to-end multi-client integration tests.

## Conclusion

The system now supports independent ROS 2 processing pipelines for two ESP32-CAM clients.

Image processing, filament monitoring, motion detection, fault detection, and fault resets operate independently within their respective printer namespaces.

The shared HTTP receiver successfully routes incoming data to the correct printer without requiring separate HTTP servers.

# M12 — Implement Device-Scoped Alarms and Operator Actions

## Summary

Refactored the alarm subsystem to support multiple printers through a single shared `AlarmManagerNode`.

The implementation centralizes Telegram communication and PC alarm handling while preserving independent alarm states, physical buzzers, acknowledgments, and fault resets for each printer.

Successfully tested the system using two physical ESP32-CAM clients.

**Status: Completed — Integration tests passed.**

---

## 1. Architecture Redesign

Replaced the previous per-printer AlarmManager architecture with one global `AlarmManagerNode`.

The shared node now manages:

- One `TelegramAlarm` instance for all printers.
- One shared `PCAlarm` instance.
- Independent ESP32-CAM buzzer control for each printer.
- Independent alarm states and operator actions.

This design eliminates the need for a separate `TelegramGatewayNode`, previously proposed in #112.

Issue #112 was superseded by this architecture.

## 2. Shared AlarmManagerNode

Updated `AlarmManagerNode` to operate in the root ROS 2 namespace.

Implemented dynamic creation of printer-specific ROS 2 interfaces using the device-to-printer registry.

### Fault subscriptions

- `/printer01/fault/event`
- `/printer02/fault/event`

### Alarm publishers

- `/printer01/alarm/enabled`
- `/printer02/alarm/enabled`

### Acknowledgment services

- `/printer01/esp/alarm/ack`
- `/printer02/esp/alarm/ack`

### Fault-reset service clients

- `/printer01/fault_reset`
- `/printer02/fault_reset`

Each subscription and service callback identifies the associated printer and routes actions accordingly.

## 3. Independent Alarm State Management

Replaced the original single-printer alarm-state dictionary with printer-specific state tracking.

Each printer independently maintains the state of:

- Spaghetti
- Filament runout
- Filament tangle
- Filament stuck

Acknowledgment and reset operations affect only the specified printer.

This prevents actions on one printer from modifying another printer's active alarm state.

## 4. Shared TelegramAlarm

Refactored `TelegramAlarm` to manage multiple printers through one Telegram bot instance.

### Printer identification

Telegram uses `printer_id` as its printer-routing identifier.

Each notification explicitly identifies the affected printer.

### Independent incident tracking

Implemented printer-specific tracking of:

- Pending alarm acknowledgments.
- Pending fault resets.
- Fault histories.
- Telegram callback tokens.

Telegram buttons are associated with their intended printer and fault incident.

### Operator actions

Preserved the existing recovery workflow:

1. A fault is detected.
2. Telegram sends a printer-specific notification.
3. The operator acknowledges the alarm.
4. Only the corresponding printer's alarm is silenced.
5. Telegram offers a fault-reset action.
6. The operator explicitly requests the reset.
7. The reset is routed to the correct printer's ROS 2 service.

Acknowledgment does not reset faults, and fault reset does not automatically resume printing.

## 5. Telegram Reliability Improvements

Updated Telegram communication to support the shared multi-printer architecture.

Improvements include:

- A single Telegram update-polling mechanism.
- Correct association between callback tokens and printer IDs.
- Independent handling of simultaneous printer faults.
- Protection against old acknowledgment and reset buttons.
- Asynchronous Telegram communication to avoid blocking ROS 2 fault processing.
- Handling of Telegram API failures without disabling local alarms.
- Integration with asynchronous ROS 2 fault-reset services.

## 6. Stale-Button Protection

Preserved and extended the incident-token protection introduced in M11.

Previously issued Telegram buttons must not affect newly created fault incidents.

Verified that:

- An old reset button cannot reset a newer incident.
- An old acknowledgment button cannot silence a newer alarm.
- Buttons associated with Printer 01 cannot affect Printer 02.
- Current, valid buttons continue functioning normally.

## 7. Integration Testing

Tests were performed with two physical ESP32-CAM clients connected to one shared HTTP receiver and two independent ROS 2 fault-detection pipelines.

### Test 1 — Independent alarm activation

Triggered faults separately on both printers.

**PASS**
- Each printer generated its own alarm.
- Telegram notifications identified the correct printer.
- Each physical buzzer responded independently.

### Test 2 — Simultaneous faults

Triggered runout faults on both printers.

**PASS**
- Both faults remained active independently.
- Both ESP32-CAM buzzers activated.
- Telegram delivered separate notifications for each printer.

### Test 3 — Independent Telegram acknowledgment

Acknowledged Printer 01 while Printer 02 remained in an active alarm state.

**PASS**
- Printer 01 buzzer was silenced.
- Printer 02 buzzer remained active.
- Neither underlying fault was reset.
- Printer-specific Telegram reset actions remained available.

### Test 4 — Independent Telegram fault reset

Reset Printer 01 through Telegram while Printer 02 maintained an active fault.

**PASS**
- The reset reached Printer 01's fault-reset service.
- Printer 01's fault state was cleared.
- Printer 02's fault state remained unchanged.
- Printer 01's detection logic was rearmed.

### Test 5 — Stale Telegram buttons

Tested old acknowledgment and reset buttons after new fault incidents were created.

**PASS**
- Old reset buttons could not reset newer faults.
- Old acknowledgment buttons could not silence newer alarms.
- Cross-printer isolation was preserved.
- Valid buttons remained functional.

### Test 6 — Telegram API Failure Recovery

Simulated Telegram API failure using invalid bot credentials.

**PASS**
- Telegram communication failed without crashing the shared AlarmManager.
- Both ESP32-CAM buzzers continued functioning.
- Fault detection and printer-specific alarm isolation remained operational.
- Local acknowledgment functionality remained available.

## 8. Scope and Limitations

The shared `PCAlarm` architecture is established, but future PC notification interface enhancements remain outside the current milestone.

This issue does not implement printer-controller routing or mock-printer functionality. Those requirements are tracked separately in #110.

Final end-to-end multi-client verification and release documentation remain under #111.

## Conclusion

The alarm subsystem now supports multiple printers through a single shared ROS 2 node.

Telegram communication is centralized, while fault states, buzzer commands, acknowledgments, and reset actions remain independently associated with their respective printers.

The implementation preserves existing M11 recovery behavior and protects against stale operator actions.

**All reported integration tests passed.**

Closes #109

## Implementation completed

Implemented per-printer controller routing with configurable Marlin and Mock backends.

### Changes

- Added `MOCK` to the `PrinterBackend` enum.
- Implemented backend selection through ROS 2 parameters:
  - `backend`
  - `serial_port`
  - `baud_rate`
- Configured `PrinterControllerNode` to derive its logical printer ID from its namespace.
- Reused the existing `PrinterController` interface for both backends.
- Added resume callback support to `MockPrinterController`.
- Preserved printer-specific fault-reset routing.
- Used relative ROS 2 topic and service names for namespace isolation.
- Defaulted to the Mock backend to avoid unintended physical printer connections.

### Configuration

**Printer01**
- Namespace: `/printer01`
- Backend: Marlin
- Hardware: Ender 3 V2
- Serial baud rate: 250000

**Printer02**
- Namespace: `/printer02`
- Backend: Mock
- Hardware: None

### Tests performed

All tests passed:

1. Mock backend initialization and ROS 2 parameter configuration.
2. Fault-triggered pause using MockPrinterController.
3. Two simultaneous Mock controllers with independent states.
4. Concurrent Marlin and Mock controller operation.
5. Verified that Printer02 faults do not affect the physical Ender 3 V2.
6. Verified that Printer01 faults pause the physical Ender 3 V2 without affecting Printer02.
7. Unit-tested Mock resume callbacks, including repeated resume requests.
8. Verified that Printer02 resume requests target `/printer02/fault_reset`.
9. Verified fault-state isolation with active faults on both printers:
   - Resuming Printer02 resets only Printer02's fault.
   - Printer01 remains paused with its fault active.
   - Resuming Printer01 subsequently resets its own fault.

### Result

Both printer controllers operate independently with correctly scoped fault handling, printer commands and fault-reset operations.

The Mock backend allows multi-printer behavior to be tested without requiring multiple physical printers.

### Notes

- Only one physical printer was available for testing. Printer02 was simulated.
- Backend selection is performed during node initialization; changing backends requires restarting the controller node.
- Klipper support remains outside the scope of this issue.
- No changes were made to the automatic pause / operator-initiated resume policy.

**Acceptance criteria satisfied.**

Closes #110.
