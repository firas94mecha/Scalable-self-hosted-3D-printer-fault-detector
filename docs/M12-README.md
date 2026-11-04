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
