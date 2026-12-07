# ESP32-CAM Buzzer and Physical Alarm Acknowledgment

> Historical development record. Current installation, configuration and detection behavior are described in the Community Edition [operation guide](../m13-user-guide.md). Historical values and results below are retained as evidence, not current setup instructions.

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M10 — Fault Management and Alarm System  
**Status:** Implemented and functionally tested on the current single-printer setup  
**Documented:** 2026-10-20

## Objective

Provide a local audible warning on the ESP32-CAM and a physical **I noticed** button located next to the printer. The button must silence the local buzzer promptly and request acknowledgment of **all outstanding alarms for the printer** through the same server-side operation used by Telegram. It must **not** reset any latched printing fault.

The design reuses the existing camera/telemetry connection: the ESP32-CAM sends a JPEG frame and sensor headers approximately every **3 seconds**, and the Ubuntu server returns the buzzer command in the HTTP response.

## Hardware configuration

The latest firmware snapshot contains these assignments:

| Component | ESP32-CAM GPIO | Notes |
| --- | --- | --- |
| Buzzer control | `GPIO4` | Active 3.3 V buzzer, driven through an NPN transistor and ~1 kΩ base resistor |
| Alarm acknowledgment button | `GPIO2` | Normally open switch to GND, `INPUT_PULLUP`, falling-edge interrupt |
| Filament motion tachometer | `GPIO13` | Pulse input |
| Runout sensor | `GPIO14` | Input with pull-up |
| Tangle sensor | `GPIO15` | Input with pull-up |
| LED | `GPIO12` | Firmware-defined LED output |

The AI-Thinker ESP32-CAM has boot-strapping and peripheral-sharing constraints. In particular, **GPIO2** participates in boot strapping, and **GPIO4** is commonly associated with the onboard flash LED. Verify the actual wiring and startup behavior on the specific board, especially with the button held during reboot. Do not directly power the 12 mA buzzer from a GPIO; use the transistor driver and a shared ground.

## Communication contract

### Request: ESP32-CAM → Ubuntu

Existing endpoint:

```http
POST /api/v1/frames HTTP/1.1
Content-Type: image/jpeg
X-Device-ID: 1
X-Boot-ID: <boot_id>
X-Frame-ID: <number>
X-Capture-Uptime-Ms: <milliseconds>
X-Runout-State: present
X-Filament-Pulse-Age-Ms: <milliseconds>
X-Tangle-State: normal
X-Alarm-Acknowledged: true

<JPEG bytes>
```

`X-Alarm-Acknowledged` is `"false"` during normal reporting and `"true"` when a local acknowledgment is pending.

**Parsing note:** Never use `bool(request.headers.get("X-Alarm-Acknowledged"))` in Python: `bool("false")` is `True`. Compare the normalized string explicitly, e.g. `value.lower() == "true"`, and reject unexpected values if adding stronger validation.

### Response: Ubuntu → ESP32-CAM

```http
HTTP/1.1 200 OK
X-Buzzer: ON
Content-Type: application/json
```

or:

```http
X-Buzzer: OFF
```

`X-Buzzer` is a **response header**, not a JSON field. The ESP32 declares it with `HTTPClient.collectHeaders()` before `POST()` and reads it with `http.header("X-Buzzer")`.

## End-to-end architecture

```text
FaultManagerNode detects/holds a fault
            |
            v
AlarmManagerNode / AlarmManager
            |
            | AlarmEnabled("ON"/"OFF")
            v
/ printer1 /alarm/enabled
            |
            v
HTTPReceiverNode -> HTTPReceiver (Flask)
            |
            | HTTP response: X-Buzzer: ON/OFF
            v
ESP32-CAM FreeRTOS buzzer task
            |
            v
          BUZZER

User presses physical button (GPIO2)
            |
            | ISR sets acknowledgment-pending flag
            v
Local buzzer silenced
            |
            | Next POST: X-Alarm-Acknowledged: true
            v
HTTPReceiver -> HTTPReceiverNode
            |
            | ROS 2 async client
            v
/printer1/esp_alarm_ack
fault_detector_interfaces/srv/EspAlarmAcknowledge
            |
            v
AlarmManagerNode.deactivate_alarm(device_id)
            |
            +--> PC OFF
            +--> Telegram OFF and invalidate old buttons
            +--> Publish X-Buzzer state OFF
```

ROS 2 interface:

```text
# EspAlarmAcknowledge.srv
string device_id
---
bool alarm_acknowledged
```

The Alarm Manager publishes `fault_detector_interfaces/msg/AlarmEnabled` on `/printer1/alarm/enabled` using `RELIABLE`, `TRANSIENT_LOCAL`, `KEEP_LAST`, depth `1`. The receiver subscribes with matching QoS; late subscribers can receive the most recently retained command while the publisher is alive.

## Firmware behavior

### Audible warning

- The buzzer runs in an independent FreeRTOS task.
- A shared `std::atomic<bool> buzzerEnabled` controls the task state.
- The alarm pattern is a repeating group of three short beeps, using `vTaskDelay()` rather than blocking the camera/HTTP loop.
- A received `X-Buzzer: ON` activates the task if it was previously disabled; `OFF` stops the pattern.

### Local acknowledgment

- A `FALLING` interrupt on `GPIO2` sets an acknowledgment flag; the ISR should remain minimal.
- The main loop stops the buzzer locally **without waiting for the next successful HTTP response**.
- The next HTTP transmission includes `X-Alarm-Acknowledged: true`.
- The HTTP receiver parses that header and asks the `AlarmManagerNode` service to acknowledge the printer.
- The Alarm Manager silences **all** currently active notification channels for that printer, while the corresponding fault states remain latched until individually reset.
- While acknowledgment is pending, the client suppresses a stale `X-Buzzer: ON` command from immediately restarting the sound.

The prototype clears its local acknowledgment flag when the server subsequently responds with `X-Buzzer: OFF`. This is a practical MVP shortcut, **not an unambiguous receipt acknowledgment**: OFF could be stale, initial, or unrelated to the service result. A later reliability revision should provide explicit service-result confirmation and retry/deduplication semantics.

## Tests and observed results

| Test | Result / evidence |
| --- | --- |
| Alarm state from ROS 2 controls buzzer via HTTP response | Functionally tested |
| FreeRTOS beep pattern operates without blocking frame transmission | Functionally tested |
| Physical pushbutton locally silences an active buzzer | User confirmed working |
| ESP acknowledgment is forwarded through Flask → ROS 2 service → AlarmManager | User confirmed working |
| ESP acknowledgment also produces Telegram acknowledgment confirmation | Observed in Telegram messages |
| Multiple HTTP acknowledgment requests can duplicate Telegram confirmations | Observed and a token/state guard was introduced as a mitigation |
| Individual faults can later be reset from a ROS 2 terminal | User confirmed working |
| Power-cycle during button hold / GPIO boot robustness | Not separately recorded |
| Prolonged Wi-Fi loss / HTTP retry and service completion guarantee | Not separately recorded |

### Manual ROS 2 inspection

```bash
ros2 service list | grep -E 'fault_reset|esp_alarm_ack'
ros2 interface show fault_detector_interfaces/srv/EspAlarmAcknowledge
ros2 topic echo /printer1/alarm/enabled --qos-durability transient_local
```

A manual service invocation that exercises the same server-side acknowledgment operation:

```bash
ros2 service call /printer1/esp_alarm_ack \
  fault_detector_interfaces/srv/EspAlarmAcknowledge \
  "{device_id: '1'}"
```

To clear a **specific physical fault** after addressing it:

```bash
ros2 service call /printer1/fault_reset \
  fault_detector_interfaces/srv/ResetFault \
  "{device_id: '1', fault_type: 'runout'}"
```

## Limitations / follow-up

1. Debounce the mechanical pushbutton to avoid repeated interrupts.
2. Keep local buzzer-silencing logic ahead of reconnect handling so it works during Wi-Fi loss.
3. Do not treat `X-Buzzer: OFF` as proof that an asynchronous ROS 2 acknowledgment service succeeded.
4. Use `received_frame.device_id` throughout the acknowledgment chain rather than a hardcoded default when adding multiple clients.
5. Make acknowledgment idempotent and protect shared alarm state against concurrency.
6. Confirm ROS 2 alarm state re-publication after the *publisher* restarts (transient-local only retains state while the publisher exists).

## Conclusion

The ESP32-CAM can now both **announce** faults with a physical buzzer and **acknowledge** alarms using a nearby button, while retaining the existing three-second image/telemetry HTTP cycle. The physical button, Telegram button, and future PC interface share one logical acknowledgment path. This is a working single-printer MVP, with recovery and concurrency edge cases identified for later hardening.
