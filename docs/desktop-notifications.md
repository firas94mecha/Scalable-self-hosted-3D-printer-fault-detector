# Native desktop notifications

The Fault Detector can display native Linux desktop notifications when a monitored device reports a fault. Desktop notifications are an optional alarm channel alongside Telegram and the ESP32 buzzer. They are delivered on the computer hosting the monitoring backend, not on a remote browser or mobile device.

## Requirements

- Ubuntu 24.04 with a graphical desktop session and a functioning desktop notification service.
- The backend runs as the same Linux user as the desktop session, with access to that user's D-Bus notification service.
- The desktop installer includes `libnotify-bin` (`notify-send`). If repairing an installation where it is missing, install it:

  ```bash
  sudo apt install libnotify-bin
  ```

Headless installations do not require this dependency if desktop notifications are disabled. The absence of a graphical session or notification service must not prevent monitoring or other alarm channels from operating.

## Configure notifications

1. Open the Web UI at `http://127.0.0.1:5000/login` and sign in if required.
2. In Configuration, select the desired device and enable **Desktop notifications** in its alarm settings.
3. Save the settings and apply the pending configuration using the Dashboard's managed backend controls. Restart only when it is safe to interrupt monitoring.
4. Start monitoring for the device.

The Quick Setup Wizard also offers **Desktop notifications** in Step 4 (Notifications).

The existing schema-v2 alarm setting remains `pc`. For illustration, a monitor's alarm settings can contain:

```yaml
alarms:
  pc: true
  buzzer: true
  telegram: false
```

This is a configuration fragment, not a complete configuration file. Use the Web UI for normal configuration; manual YAML edits are unnecessary.

## Test notification delivery

Use **Send desktop test notification** on the Configuration page or in the Quick Setup Wizard. The test works independently of the monitoring backend and does not create faults, change alarm settings, or send printer commands. A successful response means the notification service accepted the request; it does not guarantee that the desktop visibly displayed a banner.

For a command-line test, run this as the normal desktop user, not with `sudo`:

```bash
systemd-run --user --wait --pipe --collect \
  /usr/bin/notify-send \
  --app-name="3D Printer Fault Detector" \
  --urgency=normal \
  --icon=dialog-information \
  "Desktop notification test" \
  "This is a test only. No fault was detected."
```

This uses a temporary user service to check notification delivery in an environment similar to the managed backend.

## Alarm lifecycle

| Event | Desktop behavior |
| --- | --- |
| New spaghetti, runout, stuck or tangle fault | Critical notification identifies the device, monitor and fault. |
| Additional distinct fault on the same monitor | Updates the monitor's existing notification with the pending fault list. |
| Duplicate pending fault | Does not send another notification. |
| Fault on another monitor | Independent notification. |
| Alarm acknowledgement or reset | Replaces the delivered warning with an informational message, **3D printer alarm inactive**. |
| Fault recurrence | A new critical notification is generated after the previous alarm state is cleared. |
| Desktop notification delivery failure | Logs a warning; monitoring continues. |

Acknowledging an alarm does not mean the underlying fault has been resolved. Use the Dashboard to verify fault status. Closing or dismissing a desktop notification is not an acknowledgement, fault reset, or printer command. The notification identifies the device and monitor; it does not display the associated physical printer ID.

## Implementation

`PCAlarm` maintains pending faults and notification IDs independently for each monitor. A background worker processes the latest desired state per monitor and invokes `/usr/bin/notify-send` with argument lists, without a shell. Notification IDs returned by `--print-id` are used with `--replace-id` to update an existing notification. Delivery has a three-second subprocess timeout; rapid changes can be coalesced rather than displayed as separate obsolete notifications.

The authenticated, CSRF-protected `POST /api/v1/pc/test` Web UI endpoint sends a fixed informational notification using a temporary systemd user service. It does not depend on ROS readiness or the saved `pc` setting. Concurrent test requests are rejected while one test is in progress.

No new ROS node, message type, configuration schema, or DDS setting is required.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Test reports missing `libnotify-bin` | Install the package and retry. |
| Test reports unavailable desktop notification service | Verify that a graphical session is running under the same Linux user; try the systemd command above. |
| Test succeeds but no banner appears | Check notification history, Do Not Disturb, and desktop notification settings. The desktop environment controls presentation and persistence. |
| Test works but actual faults do not notify | Verify the monitor's saved `pc` setting is applied, monitoring is active, and a new fault event has occurred. Inspect the managed backend journal. |
| Backend is headless | Disable desktop notifications or use Telegram and/or the ESP32 buzzer instead. |

Inspect recent backend logs:

```bash
journalctl --user -u fault-detector-monitoring.service -n 80 --no-pager
```

Desktop notifications are best-effort, not a guaranteed fault-delivery mechanism. Delivery failures are logged, and repeated identical pending faults are suppressed rather than automatically retried. Desktop notifications must not be used as the sole means of verifying printer protection.

## Validation

From the repository root:

```bash
base=software/server_ros/src/fault_detector_nodes/fault_detector_nodes
(cd "$base/alarms" && python3 test_pc.py)
(cd "$base/management" && python3 test_desktop_notification_test.py)
```

The focused test suites cover the notification lifecycle, isolation, duplicate suppression, simulated delivery failures, non-blocking delivery, and the Web UI test endpoint's handler and decorator wiring. They use mocked desktop commands, not a real notification service.

Real integration validation should include a fault and acknowledgement on a single monitor, recurrence after reset, simultaneous faults on two monitors, acknowledgement isolation, the per-monitor enable/disable setting, and the test button with monitoring running and stopped. Repeat the check during clean installation validation. An actual headless host and the full installation workflow should be validated separately.
