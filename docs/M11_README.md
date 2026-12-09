# M11 — Fault Manager Integration, Recovery Workflow, and End-to-End Testing

> Historical development record. Current installation, configuration and detection behavior are described in the Community Edition [operation guide](m13-user-guide.md). Historical values and results below are retained as evidence, not current setup instructions.

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M11 — Open-Source Printer Control  
**Issue:** #98 — Fault Manager Integration, End-to-End Testing & Documentation  
**Date:** 2026-10-31  
**Status:** Completed — the three recovery scenarios documented below passed on the test printer.

## Objective

Integrate fault detection, local and Telegram alarms, Marlin printer control, and operator recovery into a practical workflow.

The key requirement is that a fault remains detectable **after the operator resumes printing**. The fault detector latches reported faults to suppress duplicate alerts; without resetting those latches, an unresolved fault could remain silent after printing resumes.

This issue therefore implements and tests a one-action **reset of all faults**, available through Telegram and triggered by confirmed printer resumption. Resetting re-arms detection; it is **not** proof that the physical fault was repaired.

## Test environment

| Component | Configuration |
| --- | --- |
| Printer | Creality Ender 3 V2 |
| Firmware | MRiscoC Marlin 2.1.3 (`Ender3V2-422-MM`) |
| Printer connection | USB serial, 250000 baud |
| Print mode | Printer-managed SD-card prints |
| Server | Ubuntu 24.04 LTS, ROS 2 Jazzy |
| Sensor client | ESP32-CAM with filament telemetry |
| Alarm interfaces | Local PC/ESP32 alarm path and Telegram |
| Fault exercised in the three acceptance tests | Filament runout |

These results apply to the configuration above. Other firmware, printer models, and fault categories were not established by the three tests reported here.

## Relevant components

- **FaultManager / FaultManagerNode:** Detects and latches faults, publishes `FaultEvent` messages, and owns fault reset/rearming.
- **AlarmManager / AlarmManagerNode:** Manages alerts and acknowledgments, and exposes the Telegram recovery action through the existing ROS 2 integration.
- **TelegramAlarm:** Sends fault notifications and handles inline-keyboard user actions. An acknowledgment is separate from a reset.
- **PrinterControllerNode:** Reacts to active fault events by requesting a printer pause; handles printer-resume confirmation and requests fault rearming.
- **MarlinController:** Communicates with Marlin over USB serial, including pause/resume commands and firmware host-action notifications.
- **Vision and printer-motion detection nodes:** Hold historical detection information that needs to be cleared when a new monitoring cycle begins.

### Primary ROS 2 interfaces

| Interface | Purpose |
| --- | --- |
| `/printer1/fault/event` — `FaultEvent` | Announce newly detected faults and reset events |
| `/printer1/fault_reset` — `ResetFault` | Request fault rearming through FaultManagerNode |
| `/printer1/resume_printer` — `ResumePrinting` | Request user-initiated printer resumption |

The current implementation uses the following `FaultEvent` convention:

```yaml
# Active fault notification
fault_type: runout
active: true
```

```yaml
# Reset-all notification
fault_type: ALL
active: false
```

In Python, `msg.active` is a Boolean (`True` or `False`); the lowercase spelling above is ROS 2's YAML display format. The special `ALL` value indicates a reset of all fault categories, not a physical fault named “ALL”.

## Recovery behavior

### 1. Fault detection and automatic pause

```text
ESP32-CAM / detection results
            |
            v
        FaultManager
            |
   FaultEvent(active=True)
            |
      +-----+----------------+
      |                      |
      v                      v
 AlarmManager         PrinterControllerNode
      |                      |
 PC/ESP32/Telegram          MarlinController
 notification                    |
                                M25
                                 |
                            Marlin pause
```

A newly detected fault is latched and published. This causes an alarm and an automatic pause request. While the fault remains latched, the same detection does not repeatedly publish identical fault events.

### 2. Telegram acknowledgment

The first Telegram action acknowledges the alert: **“I noticed.”**

Acknowledgment silences the corresponding alarm notifications. It does **not** reset the fault latch and does **not** resume the printer.

Following acknowledgment, the user can take a separate **reset faults** action from Telegram. One action resets/rearms **all** faults; the operator does not need to reset each category individually.

### 3. Reset all faults through Telegram

```text
User acknowledges Telegram alert
                |
User chooses Reset Faults
                |
         AlarmManagerNode
                |
        Fault-reset request
                |
         FaultManagerNode
                |
       Reset/rearm all faults
                |
  FaultEvent(fault_type="ALL", active=False)
                |
      Clear detector history
                |
      Evaluate fresh observations
                |
   Persistent fault? -> report again
```

**Resetting alone does not command a printer resume.** It restores the detector's ability to report the same fault when new evidence arrives.

If the user resets without fixing the underlying problem, the next relevant ESP32 observation can trigger the fault again.

### 4. Reset all faults after LCD resumption

```text
User physically resumes from printer LCD
                  |
            Marlin resumes
                  |
     Confirmed //action:resumed
                  |
        PrinterControllerNode
                  |
       Request reset of ALL faults
                  |
           FaultManagerNode
                  |
      Detection becomes re-armed
                  |
      Next ESP32 sensor observation
                  |
       Runout still present?
                  |
       New fault and alarm
                  |
         New pause request
```

This path is essential because the printer's LCD can resume printing independently of the server. A confirmed resume starts a new fault-detection opportunity even when the operator did not use Telegram to reset the previous incident.

**Resumption is still user-initiated.** Clearing a fault or acknowledging an alarm does not, by itself, issue a resume command.

### 5. Preventing reuse of stale Telegram reset actions

A previously issued Telegram reset action must not be able to clear a **newly detected fault incident**.

For example, if a prior fault was rearmed when the user resumed from the LCD, and the same sensor problem then caused a new fault and pause, the reset control belonging to the earlier incident must no longer reset the new one.

This behavior was explicitly tested below.

### 6. Resetting historical detector state

The reset-all event also serves to clear relevant historical detection state, including the spaghetti-detection buffer and printer-motion-detection buffer. This prevents evidence collected before the reset from directly influencing a new monitoring cycle.

Because ROS 2 messages and sensor observations are asynchronous, clearing a buffer alone does not prove that every subsequently processed frame was captured after the reset. Strict exclusion of queued pre-reset observations and reset ordering across every node were not separately demonstrated in the three tests below.

## End-to-end acceptance tests

The following three scenarios were executed and reported as **passed**. The runout fault was deliberately left unresolved to verify that fault detection and automatic pausing would be reactivated.

### Test 1 — Telegram reset without fixing the runout

**Procedure**

1. Trigger a filament-runout fault.
2. Confirm the fault notification and acknowledge it in Telegram.
3. Confirm that the printer pauses.
4. Use Telegram's **reset faults** action without correcting the runout condition.
5. Observe the next ESP32 sensor frame.

**Observed result**

- The fault was reset successfully.
- Because the runout condition was still present, the next ESP32 frame caused runout to be detected and reported again.

**Result: PASS**

**Validated behavior:** Telegram reset rearms fault detection; the previous latch does not permanently suppress a persistent fault.

### Test 2 — LCD resume without fixing the runout

**Procedure**

1. Trigger a filament-runout fault.
2. Acknowledge the alarm in Telegram.
3. Confirm that the printer pauses.
4. Resume the print from the printer LCD without correcting the runout.
5. Observe the next ESP32 sensor frame and printer behavior.

**Observed result**

- The printer resumed from the LCD.
- Resumption caused the fault state to reset/rearm.
- The next ESP32 frame detected the still-present runout.
- The fault was published again, and the printer paused again.

**Result: PASS**

**Validated behavior:** Manual printer resumption does not leave a previously latched fault permanently muted. A persistent fault can generate a second automatic pause.

### Test 3 — Old Telegram reset action cannot clear a new fault

**Procedure**

1. Trigger a runout fault, acknowledge it in Telegram, and confirm printer pause.
2. Resume the printer from the LCD without fixing the runout.
3. Confirm that resumption rearms the fault and that the next ESP32 frame detects runout again, causing another pause.
4. Acknowledge the newly raised alarm in Telegram.
5. Attempt to reset the new fault using the **reset control from the previous Telegram incident**, whose original fault was already reset by printer resumption.

**Observed result**

- The old Telegram reset control did **not** reset the newly active fault.

**Result: PASS**

**Validated behavior:** An outdated recovery action cannot be reused to clear a later fault incident in this tested scenario.

### Test summary

| Test | Expected behavior | Observed | Status |
| --- | --- | --- | --- |
| Telegram reset, runout still present | Reset latch; detect runout on new ESP32 observation | Fault reappeared on next frame | **PASS** |
| LCD resume, runout still present | Rearm after resume; detect runout and pause again | Fault reappeared; printer paused again | **PASS** |
| Reuse prior Telegram reset control | Old control must not clear the new incident | New fault was **not** reset | **PASS** |

**Overall result: 3/3 reported recovery tests passed.**

## Additional reliability fixes addressed during M11 integration

The following problems were identified while integrating the controller and alarm workflow:

| Problem | Resolution / finding |
| --- | --- |
| Intermittent Marlin identification failure on startup | Startup identification reliability was corrected and the issue was reported solved. |
| Telegram connection failure crashed AlarmManager | Telegram request failures are caught and logged; the local alarm path no longer depends on successful Telegram delivery. The fix was reported solved. |
| An `M25` request could be attempted while the printer was IDLE | A printing-state precondition was identified as necessary before sending a pause request. |
| Delayed or unconfirmed `M25` pause | Outstanding pause requests must not be duplicated; a command timeout does not establish that Marlin ignored the request. |

These are integration findings, not additional formally recorded PASS results from the three recovery tests.

## Design decisions

1. **One user action resets all fault categories.** The normal recovery interface is not burdened with one reset per fault type.
2. **Acknowledgment and reset are separate.** Acknowledging an alert only silences the alarm.
3. **Reset and resume are separate.** A reset event never independently resumes printing.
4. **Confirmed operator resumption rearms detection.** This applies to resumption from the printer LCD and to a supported user-initiated resume path.
5. **FaultManager remains authoritative.** Alarm and printer-control components request resets through ROS 2 instead of directly modifying FaultManager's internal state.
6. **Backend classes remain ROS-agnostic.** `MarlinController` and `TelegramAlarm` can notify their corresponding ROS 2 nodes through callbacks; the nodes own the ROS 2 service communication.
7. **Old recovery actions are not reusable.** A control from a previous incident must not reset newly active faults.

## Scope and known limitations

- **Only runout** was exercised in the three final recovery tests. Equivalent recovery behavior for `spaghetti`, `tangle`, and `stuck` should be covered by additional tests.
- Re-detection depends on a **new relevant sensor observation**. The exact delay is affected by ESP32 reporting frequency, network delivery, detection processing, and Marlin pause latency.
- On the tested Marlin firmware, USB `M25` pause requests have previously shown workload-dependent delays, approximately **20–60 seconds**. This is **not an emergency-stop system**.
- A reset does not establish that the physical fault has been fixed. If the problem remains present, the detector is expected to report it again.
- If sensor data, ROS 2 processing, or the fault-reset service is unavailable, rearming cannot guarantee that an unresolved fault will be detected or paused again. Failure reporting and recovery require ongoing reliability validation.
- Telegram notifications require connectivity. A Telegram connection failure should not terminate AlarmManager or disable local protection.
- The three tests did not independently establish synchronization against every queued pre-reset observation, every restart/failure mode, or every firmware timing condition.
- This milestone covers **Marlin printer-managed SD jobs**. Klipper/Moonraker and host-streamed printing remain outside the tested scope.

## Conclusion

The final M11 integration tests demonstrated the essential operator-recovery behavior on the Ender 3 V2:

- The operator can acknowledge an alarm and **reset all faults from Telegram** with one action.
- If the fault is still present, it can be detected again on the next ESP32 frame.
- **Resuming from the printer LCD rearms fault detection**, so an unresolved runout can trigger another alarm and automatic pause.
- A **stale Telegram reset action** from a previous incident does not clear a newly active fault.

**All three reported scenarios passed.** The resulting recovery workflow addresses the previously identified risk of resumed printing with a latched, unreportable fault. The general limits of asynchronous sensing, Marlin pause latency, and untested failure cases remain documented above rather than being treated as verified away.
