# Local and Remote Alarm Notifications

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M10 — Fault Management and Alarm System  
**Status:** Functional MVP; notification-network reliability still needs dedicated fault-injection tests  
**Documented:** 2026-10-20

## Objective

Notify the operator when the ROS 2 fault-management pipeline detects a printing fault, and allow the operator to acknowledge the alarms without falsely marking the underlying problem as fixed.

The notification channels used in the current implementation are:

- **Telegram:** remote fault messages, with a **✅ I noticed** inline button.
- **PC alarm:** local log-based warnings through `PCAlarm` (a full desktop popup/sound user interface is **not** demonstrated in the supplied implementation).
- **ESP32-CAM buzzer:** physical audible output; documented separately under `../esp32-local-alarm/`.

## User-facing behavior

**Acknowledge** and **reset** are deliberately different operations:

| Operator action | Alarm state | Fault state |
| --- | --- | --- |
| Fault detected | Attention required: alarm ON | Latched active |
| Click **I noticed** in Telegram | All current alarms for that printer OFF | Remains active |
| Press the ESP32 button | All current alarms for that printer OFF | Remains active |
| Future PC acknowledgment | Same common acknowledgment operation | Remains active |
| Reset one fault using ROS 2 service | Does not imply unrelated faults are fixed | Only the specified fault is cleared |
| A *new* fault appears after acknowledgment | Alarms turn ON again | New fault is active |

A single acknowledgment applies to all outstanding alarm channels **for the selected printer**, while individual fault resets remain explicit.

## Architecture

```text
FaultManagerNode
    |
    | FaultEvent(device_id, fault_type, active, ...)
    v
AlarmManagerNode
    v
AlarmManager (unacknowledged alarm state)
    |\
    | +--> PCAlarm: local log messages
    |
    +----> TelegramAlarm: Telegram API / inline button
                 |
                 | "I noticed" callback
                 v
             AlarmManager.deactivate_alarm(device_id)
                 |
                 +--> PC notification OFF
                 +--> Telegram acknowledgments invalidated
                 +--> Publish buzzer OFF

ESP32 and other acknowledgment sources invoke the same AlarmManager operation.
```

`FaultManager` retains the authoritative, latched fault states. `AlarmManager` owns the state of alarms that still require attention; `TelegramAlarm` and `PCAlarm` are delivery mechanisms, not separate ROS 2 nodes.

## Telegram implementation

- The bot sends the **device ID** and **fault type** when an alarm is raised.
- Each inline button is associated with a unique, randomly generated acknowledgment token rather than an unvalidated printer ID.
- A background polling thread receives Telegram `callback_query` updates; polling is active when acknowledgments are pending and stops when none remain.
- The callback verifies the Telegram sender against the configured private-chat ID.
- Clicking **I noticed** identifies the target printer and requests **one acknowledgment of all its current alarms**, rather than just the fault named in that Telegram message.
- When acknowledgment happens from **any** channel, outstanding Telegram tokens for that printer are invalidated. Old buttons must not silence faults detected later.
- Telegram acknowledgment confirmation should be sent **once**, even if the server receives repeated acknowledgments.

The Telegram bot token and chat ID are configuration secrets. They should not be committed or printed in exception logs. Training images and the project's private dataset are not needed by Telegram.

## Notable bugs discovered during integration

### Duplicate Telegram acknowledgment messages

A single ESP32 button press could result in two acknowledgment messages, with the second listing an empty fault name. The ESP32 may repeat a pending acknowledgment on successive HTTP frames before the asynchronous ROS 2 service finishes.

**Required behavior:** `switch_off_alarm(device_id)` invalidates that printer's pending tokens atomically, clears its pending notification list, and **does not send a second confirmation** if there was nothing left to acknowledge. Making the coordinating `AlarmManager` operation idempotent is also advisable.

### Telegram request timeout crashed the ROS 2 node

A `requests.exceptions.ReadTimeout` while sending a Telegram message propagated out of the ROS 2 fault-event callback and terminated `AlarmManagerNode` in an observed test.

**Required reliability rule:** Wrap all Telegram network calls in exception handling (`requests.exceptions.RequestException`), including both alarm activation and acknowledgment confirmation. The Telegram API should never be required for the local alarm and buzzer to work. A dedicated outgoing-notification worker is a further improvement because exception handling alone does not prevent a slow request from blocking a single-threaded ROS 2 executor.

## Verification performed

| Scenario | Outcome |
| --- | --- |
| Fault notification delivered to Telegram | Demonstrated in project testing |
| Telegram **I noticed** triggers the common acknowledgment behavior | Reported working |
| ESP32 button acknowledgment triggers Telegram confirmation | Demonstrated; duplicate messages were observed and addressed in the design |
| Telegram polling terminates after pending acknowledgments are cleared | Observed in ROS 2 logs |
| Local PC warning messages appear for detected faults | Observed in ROS 2 logs |
| Telegram unreachable / API timeout | Failure mode observed; a prior version crashed `AlarmManagerNode` |
| Recovery after prolonged Telegram outage without interrupting fault processing | **Not separately evidenced by the provided test logs** |
| Ubuntu graphical popup and sound | **Not evidenced**; `PCAlarm` currently logs warnings |

## Remaining considerations

1. Protect the whole alarm system from Telegram network failures and long blocking calls.
2. Make per-printer acknowledgment state and notification lists safe for cross-thread access.
3. Ensure the successful acknowledgment is not reported twice when HTTP retries duplicate requests.
4. Verify old Telegram tokens cannot acknowledge a newly raised fault after an earlier acknowledgment.
5. Add a real PC popup/sound interface in a later UI-focused milestone, if desired; the present local channel is log-based.

## Conclusion

The notification paths establish a **single acknowledgment model** shared across Telegram, the ESP32 pushbutton, and the future PC interface. Operators can silence alarms without resetting faults. The basic interactions work; network isolation and retry behavior are explicitly documented as reliability follow-ups rather than being treated as fully verified.
