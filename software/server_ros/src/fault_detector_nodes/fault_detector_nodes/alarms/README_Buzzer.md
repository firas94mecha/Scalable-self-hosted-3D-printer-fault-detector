# ESP32-CAM Buzzer Alarm Integration

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M10 — Fault Management and Alarm System  
**Status:** Implemented and functionally tested; restart/failure cases require further verification

## Objective

Add a local audible alarm to the ESP32-CAM sensor client and control it from the Ubuntu ROS 2 server. The buzzer must produce a repeating, discrete beep pattern while an alarm is enabled, stop when disabled, and **not block** camera capture, filament monitoring, or HTTP transmission.

The implementation reuses the client's existing HTTP POST cycle (approximately one request every **3 seconds**) rather than introducing a new endpoint or a separate connection from the server to the ESP32.

## Hardware

| Component | Specification / role |
| --- | --- |
| Sensor client | AI-Thinker ESP32-CAM |
| Buzzer | **3.3 V active buzzer**, rated **12 mA** |
| Driver | NPN transistor, e.g. 2N2222 |
| Base resistor | Approximately **1 kΩ** |
| Supply | 3.3 V, matching buzzer rating |

The recommended driver connects the buzzer between 3.3 V and the transistor collector, the emitter to GND, and an available ESP32 GPIO to the base through the resistor. The ESP32 and buzzer share a common ground. This avoids placing the buzzer's operating current directly on a GPIO pin.

**GPIO assignment:** Use the pin selected in the sensor-client schematic; it must not conflict with the ESP32-CAM camera, filament sensors, or boot-strapping pins. The specific buzzer GPIO number is not recorded here.

## Architecture

```text
FaultManagerNode
    |
    | /printer1/fault/event
    v
AlarmManagerNode
    |
    v
AlarmManager
    |
    | publish_alarm_enable_callback("ON" / "OFF")
    v
AlarmManagerNode
    |
    | /printer1/alarm/enabled
    | fault_detector_interfaces/msg/AlarmEnabled
    v
HTTPReceiverNode
    |
    | Updates HTTPReceiver.alarm_enabled
    v
HTTPReceiver (Flask / Waitress)
    |
    | Response to existing POST /api/v1/frames
    | X-Buzzer: ON / OFF
    v
ESP32-CAM HTTP client
    |
    | Updates buzzer state; wakes task on OFF -> ON
    v
FreeRTOS buzzer task
    |
    v
Physical buzzer
```

The separation of responsibilities is intentional:

- **`AlarmManager`** determines whether the audible alarm should be enabled, based on its alarm state and configuration. It uses a Python callback rather than importing ROS 2.
- **`AlarmManagerNode`** translates that callback into a ROS 2 message.
- **`HTTPReceiverNode`** subscribes to the alarm-state topic and updates its `HTTPReceiver` instance.
- **`HTTPReceiver`** returns the current state as an HTTP response header; it contains no ROS 2 alarm logic.
- **ESP32-CAM** interprets the header and controls the buzzer locally through FreeRTOS.

No additional ROS 2 node, HTTP endpoint, or reverse connection to the ESP32 is required.

## Implementation

### 1. Independent FreeRTOS buzzer task

A dedicated FreeRTOS task handles the sound pattern. It is created during ESP32 initialization and sleeps while idle using `ulTaskNotifyTake()`.

When the buzzer transitions from disabled to enabled, the HTTP-handling code signals the task using `xTaskNotifyGive()`. An atomic Boolean (`buzzerEnabled`) stores the requested state across tasks.

The implemented behavior is:

- **ON:** Repeat a group of three short beeps, with pauses between beeps and a longer pause between groups.
- **OFF:** Exit the repeating pattern, switch the GPIO LOW, and return to the idle wait.
- **Repeated ON responses:** Continue the current alarm without repeatedly creating new tasks or restarting the sequence.

The initial test pattern used **200 ms ON / 200 ms OFF** per beep. The task uses `vTaskDelay()` so the main Arduino `loop()` continues processing camera, sensor, and network operations. Checking the shared state between delays limits how long it takes to react to OFF once that command has been received.

### 2. Buzzer command in the HTTP response

The client continues to send its normal JPEG frame and filament telemetry:

```http
POST /api/v1/frames HTTP/1.1
Content-Type: image/jpeg
X-Device-ID: ...
X-Boot-ID: ...
X-Frame-ID: ...
...
```

The server's successful response now includes a **response header**, not a JSON-body field:

```http
HTTP/1.1 200 OK
Content-Type: application/json
X-Buzzer: ON
```

or:

```http
X-Buzzer: OFF
```

In the Arduino HTTP client, `collectHeaders()` is configured to retain `X-Buzzer` **before** calling `POST()`. After receiving the response, the client reads it with `http.header("X-Buzzer")` and updates the shared buzzer state.

On the Flask side, the response retains its original JSON body and status code. The added header is provided using Flask's `(body, status, headers)` return form. The value comes from `HTTPReceiver.alarm_enabled`, initialized to `"OFF"`.

**Debugging note:** An earlier attempt put `"X-Buzzer": "ON"` inside the JSON response body. The ESP32 correctly reported an empty HTTP header. Returning `X-Buzzer` as an actual HTTP response header resolved that issue.

### 3. ROS 2 alarm-state topic

The existing nodes communicate using:

| Item | Value |
| --- | --- |
| Publisher | `AlarmManagerNode` |
| Subscriber | `HTTPReceiverNode` |
| Topic | `/printer1/alarm/enabled` |
| Message | `fault_detector_interfaces/msg/AlarmEnabled` |
| Field | `alarm_enabled` (`"ON"` or `"OFF"`) |

`AlarmManagerNode` passes `publish_alarm_enable_msg` into the plain Python `AlarmManager` as `publish_alarm_enable_callback`. `AlarmManager` calls that callback when the alarm output must be updated.

`HTTPReceiverNode` copies the received value into its `HTTPReceiver` instance:

```python
self.receiver.alarm_enabled = alarm_msg.alarm_enabled
```

The Flask endpoint uses that stored state when forming each response:

```python
{"X-Buzzer": self.alarm_enabled}
```

**Configuration requirement:** Publishing `"ON"` must be gated by `enabled_alarms["buzzer"]` **and** the presence of an unacknowledged active alarm. Otherwise, the buzzer can sound even when it is configured as disabled. Confirm this condition in the current `AlarmManager` implementation before closing the issue.

### 4. QoS for late-joining subscribers

The publisher and subscriber were updated to use the following QoS profile:

| QoS setting | Value | Purpose |
| --- | --- | --- |
| History | `KEEP_LAST` | Retain recent state |
| Depth | `1` | Only the latest buzzer command matters |
| Reliability | `RELIABLE` | Reliable state delivery |
| Durability | `TRANSIENT_LOCAL` | Allow a restarted subscriber to receive the publisher's retained state |

This is useful if `HTTPReceiverNode` restarts while `AlarmManagerNode` remains running: the new subscriber can receive the latest published command without waiting for a new fault transition.

**Limitation:** Transient-local durability is not permanent storage. If the **publisher** restarts, it must reconstruct and publish the current state again. Restart recovery has been configured but was not separately confirmed by a reported restart test.

## Testing and results

| Test | Result |
| --- | --- |
| Create a separate FreeRTOS buzzer task and trigger three beeps at startup | **Passed** |
| Confirm normal ESP32 processing continues while the buzzer operates | **Passed** in the reported functional test |
| Read `X-Buzzer` from a Flask HTTP response | **Passed** after moving it from JSON to an HTTP header |
| Receive both `ON` and `OFF` through the existing POST/response cycle | **Passed** |
| Repeat the beep pattern while `ON`, and stop on `OFF` | **Passed** |
| Forward ROS 2 alarm state through `AlarmManagerNode` → `HTTPReceiverNode` → HTTP response | **Passed** in the reported integration test |
| Configure `TRANSIENT_LOCAL` QoS on publisher and subscriber | **Implemented**; restart behavior not yet separately verified |
| Confirm buzzer-disable setting suppresses an otherwise active alarm | **Verify before closing** |
| Full fault detection → buzzer ON → user acknowledgment → buzzer OFF test | **Not separately documented** |

### Useful ROS 2 inspection commands

Observe the current alarm-state message, including a retained value from a running transient-local publisher:

```bash
ros2 topic echo /printer1/alarm/enabled --qos-durability transient_local
```

Inspect the message definition:

```bash
ros2 interface show fault_detector_interfaces/msg/AlarmEnabled
```

For a manual publisher test, use a compatible durability policy:

```bash
ros2 topic pub --once \
  --qos-durability transient_local \
  /printer1/alarm/enabled \
  fault_detector_interfaces/msg/AlarmEnabled \
  "{alarm_enabled: 'ON'}"
```

Repeat with `OFF` to silence the buzzer. Use manual publishing only for testing, and avoid racing it against the real `AlarmManagerNode` publisher.

## Current limitations and follow-up work

1. **Response-cycle latency:** An ON/OFF change reaches the ESP32 only after its next successful HTTP POST, normally up to approximately one 3-second capture interval plus request/processing time.
2. **Network failures:** Without a successful HTTP response, the ESP32 cannot learn that the server changed the buzzer state. A timeout/fail-safe policy is a separate reliability decision.
3. **Restart recovery:** Verify late-joiner behavior experimentally; also decide how to republish state after `AlarmManagerNode` restarts.
4. **Buzzer enable setting:** Ensure the publisher respects `enabled_alarms["buzzer"]`.
5. **Multiple printers:** The current alarm command is scoped to the `/printer1` ROS namespace and the associated HTTP receiver. Future multi-client support will need device-specific routing if several ESP32 clients share one receiver.
6. **Full end-to-end acceptance:** Verify that actual fault activation enables the buzzer and acknowledgment silences it, including two simultaneous fault types.

Fault resetting through Telegram is **out of scope** for this buzzer issue and is tracked separately.

## Conclusion

The ESP32-CAM now has a **nonblocking, server-controlled audible alarm**. The implementation reuses existing HTTP traffic, keeps device-specific sound generation on the ESP32, and carries the alarm command through a small ROS 2 topic rather than coupling the Alarm Manager directly to Flask.

The primary functional path has been tested successfully. The remaining work is focused on alarm-enable gating and fault/acknowledgment edge cases, plus restart and network-failure reliability testing—not on redesigning the architecture.
