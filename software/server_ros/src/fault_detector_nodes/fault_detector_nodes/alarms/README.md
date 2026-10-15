# Alarm Manager and Alarm Outputs

**Milestone:** M10 — Fault Management & Alarm System  
**Scope:** `AlarmManager`, `PCAlarm`, and `TelegramAlarm`  
**Status:** Implementation and initial testing; see [Testing and verification](#testing-and-verification) for what has been confirmed.

## Objective

Build the alarm-handling part of the ROS 2 fault-detection system. When `FaultManager` reports a fault, the alarm subsystem should notify the user and allow them to acknowledge the alarm without changing the underlying fault state.

This issue focuses on organizing the alarm subsystem and implementing its first two notification outputs:

- **PC alarm:** a local warning through Python logging (placeholder for a future desktop popup and sound).
- **Telegram alarm:** a remote fault message with an **I noticed** acknowledgment button.

**Fault reset is intentionally outside the scope of this issue** and will be implemented separately.

## Architecture

```text
FaultManagerNode
    |
    | /printer1/fault/event  (FaultEvent)
    v
AlarmManagerNode                  ROS 2 wrapper
    |
    v
AlarmManager                      Alarm state and coordination
    |
    +---- PCAlarm                 Local warning/logging
    |
    +---- TelegramAlarm           Telegram messages and button input
    |
    +---- BuzzerAlarm             Reserved for later implementation
```

The responsibilities are deliberately separated:

| Component | Responsibility |
| --- | --- |
| `FaultManager` / `FaultManagerNode` | Detect and own the lifecycle of faults; publish fault events. |
| `AlarmManagerNode` | Subscribe to ROS 2 fault events and expose alarm acknowledgment through ROS 2. |
| `AlarmManager` | Track which alarms are active or acknowledged, coordinate alarm outputs, and avoid conflating acknowledgment with fault reset. |
| `PCAlarm` | Produce local alarm indications. |
| `TelegramAlarm` | Send Telegram messages and receive button presses; forward acknowledgment requests through a Python callback. |

The alarm classes are **ordinary Python objects managed by `AlarmManager`**, not separate ROS 2 nodes. This keeps Telegram and PC-specific functionality independent of ROS 2 transport.

## Fault and alarm lifecycle

The alarm subsystem consumes `FaultEvent` messages containing the device identifier, fault type, and an `active` flag.

1. **Fault activated (`active=True`):** `AlarmManager` records the fault and triggers the enabled alarm outputs.
2. **User acknowledges:** `AlarmManager` records acknowledgment and silences the relevant active alarm outputs. **The fault itself remains active** in `FaultManager`.
3. **Fault reset elsewhere (`active=False`):** the fault-management subsystem publishes the inactive event; `AlarmManager` clears the corresponding alarm state.

Acknowledgment means **“I noticed the fault,” not “I fixed the fault.”** A later reset must remain a separate operation.

## Implemented components

### `AlarmManager`

- Created a pure Python manager for coordinating alarm outputs.
- Used an `enabled_alarms` configuration to select outputs such as `pc`, `telegram`, and `buzzer`.
- Stored alarm state by fault type and provided acknowledgment behavior.
- Connected the ROS 2 wrapper to the manager rather than embedding each alarm's implementation in the node.
- Passed a Python acknowledgment callback to the Telegram alarm, so Telegram-specific code does not need to import `rclpy` or call ROS 2 services directly.

**Design consideration:** Alarm state belongs to `AlarmManager`. Telegram's button tokens and polling state are transport details, not an independent authoritative fault lifecycle. Per-device tracking must be revisited before multi-printer support (M12).

### `PCAlarm`

- Implemented a separate Python class for local alarms.
- On activation, it logs a warning identifying the printer and fault, for example:

  ```text
  ATTENTION, a runout is detected in Printer 1
  ```

- Includes the alarm on/off interface used by `AlarmManager`.

**Current limitation:** The PC output is a log-based warning; desktop popups and sound are not yet implemented.

### `TelegramAlarm`

- Implemented Telegram Bot API message delivery with printer ID and fault type.
- Added an inline **✅ I noticed** button using Telegram `callback_data`.
- Implemented `getUpdates` polling to receive button presses.
- Used a **background thread** for polling so waiting for Telegram input does not block the ROS 2 executor.
- Started polling only when a notification requires user interaction; it does not need to poll continuously during normal operation.
- Used a token to associate a button response with the corresponding notification.
- Validated the Telegram user ID against the configured private chat ID before accepting a button press.
- Passed acknowledgment actions back to `AlarmManager` through a Python callback.

Telegram credentials are read from a local `alarms/config.py` module, excluded from Git. The file must be created independently on each development computer; it is not distributed with the repository.

Example configuration (placeholders only):

```python
TELEGRAM_BOT_TOKEN = "YOUR_BOT_TOKEN"
TELEGRAM_CHAT_ID = "YOUR_CHAT_ID"
```

**Security:** Never commit the real token, paste it into issues/logs, or expose full Bot API URLs that contain it. Revoke and replace any token that has been exposed.

## Testing and verification

### Confirmed during development

- The ROS 2 alarm node received fault events and `PCAlarm` logged **runout** and **tangle** warnings.
- Telegram API connectivity was tested from Ubuntu using `curl` and Python `requests`.
- Standalone Telegram testing successfully sent a fault notification with an acknowledgment button.
- The button's callback data was retrieved through `getUpdates`, and standalone polling behavior was exercised.

### Integration to verify before closing

- [ ] With `AlarmManagerNode` running, a new fault produces one notification through each enabled output.
- [ ] Pressing **I noticed** invokes the real `AlarmManager` acknowledgment logic.
- [ ] Acknowledging one fault does not silence a different, unacknowledged fault.
- [ ] A repeated or stale Telegram button cannot acknowledge a new activation.
- [ ] Telegram network failures do not crash `AlarmManagerNode` or prevent PC alarms.
- [ ] Telegram polling stops when no notifications are awaiting interaction.
- [ ] ROS 2 acknowledgment and fault deactivation leave the manager state consistent.

These checks are listed separately because standalone tests and PC warning logs do **not** by themselves establish a successful end-to-end acknowledgment test.

## Issues and lessons learned

**Python package imports.** Importing `config.py` as a top-level module (`from config import ...`) failed when started through ROS 2. The module belongs under `fault_detector_nodes/alarms/` and should be imported with a package-relative path (for example, `from .config import ...`). Delaying that import until `TelegramAlarm` is constructed also avoids breaking unrelated nodes when Telegram is disabled.

**Networking.** Telegram requests encountered connection/TLS errors during VPN and hotspot experiments. Telegram is an optional remote output: an unavailable network must not bring down the fault-detection and PC-alarm system. Outgoing requests should handle exceptions and should not hold up ROS 2 processing.

**Threading.** Telegram uses a polling thread. A standalone test script must keep the process alive; a daemon polling thread alone does not prevent Python from exiting. Callback-driven updates to `AlarmManager` must be synchronized with ROS 2 event callbacks.

**Separation of concerns.** Telegram is a communication channel, not the owner of alarm or fault state. This becomes especially important when acknowledgment or reset can also originate from a PC UI or ESP32 client.

## Out of scope / follow-up issues

- **Fault-reset workflow:** request a reset through `FaultManagerNode`'s `ResetFault` service, including any future Telegram **Did you fix it? / Yes** interaction. A reset must be confirmed by `FaultManager`, not inferred from a Telegram button press.
- **Desktop notification and sound:** replace or supplement PC warning logs with actual local notifications.
- **ESP32 buzzer:** implement the hardware alarm output and coordinate it with acknowledgment.
- **Robust Telegram delivery:** avoid blocking outgoing HTTP in ROS 2 callbacks, handle retries/failures, and cancel or update stale interactive messages.
- **Multiple clients (M12):** consistently identify alarms using both `device_id` and `fault_type`.

## Conclusion

This issue establishes an alarm subsystem with one ROS 2 wrapper (`AlarmManagerNode`), one Python coordinator (`AlarmManager`), and independent alarm-output objects (`PCAlarm` and `TelegramAlarm`). It demonstrates local fault warning, Telegram notification, and the callback-based acknowledgment approach without giving Telegram ownership of the fault lifecycle.

**Fault reset is deferred to a separate issue.** End-to-end acceptance checks above should be completed before marking this implementation fully verified.
