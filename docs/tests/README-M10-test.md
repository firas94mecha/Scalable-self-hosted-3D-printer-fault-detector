# M10 End-to-End Integration and Acceptance Testing

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M10 — Fault Management and Alarm System  
**Status:** Core flow reported working; this document separates observed functionality from unmeasured reliability cases  
**Documented:** 2026-10-20

## Objective

Verify that the server detects and latches printer faults, activates all configured alarm outputs, accepts acknowledgment from different operator interfaces, and resets **individual** faults only when explicitly requested.

M10 builds on the existing M7 ROS 2 integration and M8/M9 sensing and camera tuning. It does **not** retrain the vision model or publish the private image dataset.

## Test environment

| Element | Configuration |
| --- | --- |
| Server | Ubuntu 24.04 LTS, ROS 2 Jazzy, Flask/Waitress HTTP receiver |
| Device | AI-Thinker ESP32-CAM |
| Printer | Ender 3 V2 prototype setup |
| Transport | `POST /api/v1/frames`, ~3-second ESP32 reporting cadence |
| Sensors | Filament motion, runout, tangle, camera-based vision |
| Detection categories | `spaghetti`, `runout`, `tangle`, `stuck` |
| Alarm outputs | ESP32 active buzzer, Telegram bot, PC log-based warnings |
| Operator inputs | Telegram **I noticed**, ESP32 physical button, ROS 2 service call for fault reset |

## Functional requirements

1. The fault manager must **latch** a detected fault; removing the immediate sensor condition must not silently mark an unreset fault as fixed.
2. Alarm activation must notify the operator through configured outputs.
3. **One acknowledgment** must silence all outstanding alarms **for the affected printer**, regardless of which interface initiated it.
4. Acknowledgment must **not** clear latched faults.
5. A fault reset must target **one fault type** at a time.
6. A **new** fault detected after acknowledgment may trigger a fresh alarm.
7. Repeated/old Telegram buttons and repeated ESP32 HTTP reports must not generate false new acknowledgments or incorrectly silence newly triggered alarms.

## Main pipeline

```text
ESP32-CAM JPEG + filament telemetry
           |
           v
HTTPReceiver / HTTPReceiverNode
           |
           +--> vision_detector
           +--> filament_monitor
           |
           v
FaultManagerNode --> latched fault event
           |
           v
AlarmManagerNode --> PC / Telegram / buzzer ON
           |
       operator notices
           |
    +------+------+ 
    |             |
 Telegram      ESP32 GPIO2
    |             |
    +------+------+ 
           |
           v
AlarmManager.deactivate_alarm(device_id)
           |
           +--> all notification channels OFF
           +--> fault state stays latched
           |
    operator fixes one fault
           |
           v
/printer1/fault_reset
           |
           v
FaultManager clears only that fault
```

## Functional test matrix

**Meaning of status:** “Reported working” means confirmed by the project's operator during M10 integration, not an automated regression test or a timed performance measurement. “Observed” refers to logs/messages shared during the work. Unrecorded scenarios are marked separately.

| ID | Procedure | Expected result | Status |
| --- | --- | --- | --- |
| M10-E2E-01 | Trigger runout detection | Fault event and alarms ON | **Observed** in ROS 2 logs |
| M10-E2E-02 | Trigger stuck detection | Fault event and alarms ON | **Observed** in ROS 2 logs |
| M10-E2E-03 | Trigger tangle detection | Notification and attention-required state | **Observed** in Telegram acknowledgment example; complete trigger sequence not separately logged |
| M10-E2E-04 | Trigger spaghetti detection | Vision fault raises notification | Vision path exists; **no separate M10 acceptance log included** |
| M10-E2E-05 | Acknowledge via Telegram **I noticed** | All alarm channels for printer OFF; faults still active | **Reported working** |
| M10-E2E-06 | Acknowledge via ESP32 physical button | Buzzer silences immediately; server and Telegram acknowledge | **Reported working**; Telegram confirmations observed |
| M10-E2E-07 | Acknowledge after more than one fault | One acknowledgment silences all current alarms | **Reported working** as final shared behavior; no separate event trace supplied |
| M10-E2E-08 | Call `ResetFault` for one fault | Only selected fault is reset | **Reported working** from CLI |
| M10-E2E-09 | Press old Telegram button after new alarm | Old token is ignored | Token invalidation designed; **separate regression test not recorded** |
| M10-E2E-10 | Retry/duplicate ESP32 acknowledgment | No duplicated external notifications | **Duplicate messages observed** during development; subsequent final regression evidence not supplied |
| M10-E2E-11 | Telegram API timeout | ROS 2 Alarm Manager survives and local alarm remains usable | **Failure observed** in an earlier implementation; mitigation discussed, final fault-injection test not recorded |
| M10-E2E-12 | Restart HTTP receiver or Alarm Manager | Correct current alarm state restored | QoS configured; **restart tests not recorded** |

## Integration bugs found

### HTTP Boolean parsing

The HTTP client sends `X-Alarm-Acknowledged: false` with normal frames. Python evaluates `bool("false")` as `True`, which originally caused the receiver to issue an acknowledgment service call on **every** frame.

Correct logic should explicitly parse the value:

```python
value = request.headers.get("X-Alarm-Acknowledged", "").strip().lower()
alarm_acknowledged = value == "true"
```

### Duplicate acknowledgment notifications

One physical button press could generate repeated acknowledgment requests while the client waited for the server's next `OFF` command. This produced two Telegram confirmations, the second with an empty fault list. Clear/invalidate all pending notification tokens for the printer in an idempotent acknowledgment path.

### Telegram request timeouts

An HTTPS `requests.exceptions.ReadTimeout` during `TelegramAlarm.switch_on_alarm()` caused an uncaught exception and terminated `AlarmManagerNode`. Network operations must be exception-safe and ideally off the ROS 2 executor callback path. The risk remains open until a Telegram-disconnected end-to-end test confirms continued operation.

### Asynchronous service timing

The HTTP receiver currently submits the acknowledgment service request asynchronously. A frame's `X-Buzzer` response can therefore be generated before the service completes. `X-Buzzer: OFF` is a buzzer command, **not** definitive proof of service success. The protocol should eventually carry explicit acknowledgment results and withstand transport retries.

## Reproduction / inspection commands

Check fault reset service interface and reset an individual fault:

```bash
ros2 interface show fault_detector_interfaces/srv/ResetFault
ros2 service call /printer1/fault_reset \
  fault_detector_interfaces/srv/ResetFault \
  "{device_id: '1', fault_type: 'tangle'}"
```

Test the alarm acknowledgment server side independently of the ESP32 button:

```bash
ros2 interface show fault_detector_interfaces/srv/EspAlarmAcknowledge
ros2 service call /printer1/esp_alarm_ack \
  fault_detector_interfaces/srv/EspAlarmAcknowledge \
  "{device_id: '1'}"
```

Observe the current alarm-enable state:

```bash
ros2 topic echo /printer1/alarm/enabled --qos-durability transient_local
```

Inspect the relevant logs for the expected order: fault detected → buzzer ON → acknowledgment requested → alarm channels OFF → explicit per-fault reset.

## Evidence and publication

For reproducibility, keep sanitized ROS 2 logs, timestamps, test descriptions, and (if desired) wiring photos in the repository. Do **not** commit Telegram credentials, `.config` secrets, or images from the project's private training dataset. Avoid claiming quantified timing or outage resilience without a corresponding measurement.

## Exit criteria and follow-up

The operator confirms that **the core M10 workflow works end-to-end** for the present single-printer system. That is sufficient to document the functional MVP.

Before describing the subsystem as production-reliable, add automated regression coverage, verify loss/retry/restart behavior, protect against blocking Telegram requests, and implement explicit idempotent acknowledgment confirmation.

## Conclusion

M10 integrates latched fault state, alarm dispatch, remote/local acknowledgment, and per-fault manual reset into a usable operator workflow. The tests exposed bugs at the boundaries between C++ Boolean headers, Flask, asynchronous ROS 2 services, and Telegram. Those findings are retained here as part of the engineering record, not hidden by the successful final functional test.
