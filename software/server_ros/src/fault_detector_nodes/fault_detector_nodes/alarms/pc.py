# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Best-effort native desktop notifications for monitor-scoped alarms."""
import logging
import subprocess
import threading
from html import escape


class PCAlarm:
    APP_NAME = "3D Printer Fault Detector"
    NOTIFY_SEND = "/usr/bin/notify-send"
    SEND_TIMEOUT = 3
    FAULT_LABELS = {
        "spaghetti": "Spaghetti",
        "runout": "Filament runout",
        "stuck": "Filament stuck",
        "tangle": "Filament tangle",
    }

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.pending_faults = {}  # monitor_id -> set[fault_type]
        self._condition = threading.Condition()
        # Latest desired state per monitor. Slow desktop delivery cannot grow
        # an unbounded queue of duplicate or obsolete events.
        self._dirty = {}  # monitor_id -> (device_id, tuple[fault_type])
        self._notification_ids = {}  # owned exclusively by the worker
        self._busy = False
        self._closed = False
        self._worker = threading.Thread(target=self._send_loop,
                                        name="pc_alarm_sender", daemon=True)
        self._worker.start()

    def switch_on_alarm(self, device_id, fault_type, monitor_id):
        with self._condition:
            if self._closed:
                return
            faults = self.pending_faults.setdefault(monitor_id, set())
            if fault_type in faults:
                return
            faults.add(fault_type)
            self._dirty[monitor_id] = (device_id, tuple(sorted(faults)))
            self._condition.notify()

    def switch_off_alarm(self, device_id, monitor_id):
        with self._condition:
            if self._closed:
                return
            if not self.pending_faults.pop(monitor_id, None):
                return
            self._dirty[monitor_id] = (device_id, ())
            self._condition.notify()

    def _send_loop(self):
        while True:
            with self._condition:
                self._condition.wait_for(lambda: self._closed or self._dirty)
                if self._closed:
                    return
                monitor_id = next(iter(self._dirty))
                device_id, faults = self._dirty.pop(monitor_id)
                self._busy = True
            try:
                self._send_notification(device_id, monitor_id, faults)
            except Exception:
                # A desktop-channel failure must not terminate ROS or the worker.
                self.logger.exception("Desktop notification failed for %s", monitor_id)
            finally:
                with self._condition:
                    self._busy = False
                    self._condition.notify_all()

    def _send_notification(self, device_id, monitor_id, faults):
        previous_id = self._notification_ids.get(monitor_id)
        if not faults and previous_id is None:
            return  # Do not announce a clear for an alarm never delivered.
        body = f"Device: {escape(str(device_id))}\nMonitor: {escape(str(monitor_id))}"
        args = [self.NOTIFY_SEND, f"--app-name={self.APP_NAME}", "--print-id"]
        if previous_id is not None:
            args.append(f"--replace-id={previous_id}")
        if faults:
            title = "3D printer fault detected"
            labels = [self.FAULT_LABELS.get(fault, fault) for fault in faults]
            body += "\nFaults: " + escape(", ".join(labels))
            args += ["--urgency=critical", "--icon=dialog-warning"]
        else:
            # Both acknowledgement and reset use switch_off_alarm. Neither
            # proves the underlying physical problem has been repaired.
            title = "3D printer alarm inactive"
            body += "\nCheck the Dashboard for current fault status."
            args += ["--urgency=normal", "--icon=dialog-information"]
        try:
            result = subprocess.run(args + ["--", title, body],
                                    stdin=subprocess.DEVNULL, capture_output=True,
                                    text=True, timeout=self.SEND_TIMEOUT, check=True)
            if faults:
                notification_id = int(result.stdout.strip())
                if not 0 < notification_id <= 0xFFFFFFFF:
                    raise ValueError("Invalid notification ID")
                self._notification_ids[monitor_id] = notification_id
            else:
                self._notification_ids.pop(monitor_id, None)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            self.logger.warning("Desktop notification unavailable for %s (%s); "
                                "monitoring continues", monitor_id, type(exc).__name__)

    def close(self):
        """Stop accepting work; an in-flight command has a finite timeout."""
        with self._condition:
            self._closed = True
            self._dirty.clear()
            self._condition.notify_all()
        self._worker.join(timeout=self.SEND_TIMEOUT + 1)
