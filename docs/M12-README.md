## Duplicate HTTP request detection is deferred.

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

