# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""One fixed, informational desktop test; independent of ROS and saved settings."""
from pathlib import Path
import subprocess
import threading


NOTIFY_SEND = "/usr/bin/notify-send"
SYSTEMD_RUN = "/usr/bin/systemd-run"


def register_desktop_notification_test(ui, require_login, require_csrf):
    # Serialize tests without blocking monitoring or configuration operations.
    lock = threading.Lock()

    @ui.app.post("/api/v1/pc/test")
    @require_login
    @require_csrf
    def send_desktop_test():
        if not lock.acquire(blocking=False):
            return {"error": "A desktop notification test is already running."}, 409
        try:
            if not Path(NOTIFY_SEND).is_file():
                return {"error": "Desktop notifications require libnotify-bin (notify-send)."}, 503
            # Use a separate transient user service, as for managed ROS. No shell,
            # no sudo, no request-controlled arguments, no changes to the ROS unit.
            args = [SYSTEMD_RUN, "--user", "--wait", "--pipe", "--collect", "--quiet",
                    "--service-type=exec", "--property=RuntimeMaxSec=5s",
                    "--property=TimeoutStopSec=2s", NOTIFY_SEND,
                    "--app-name=3D Printer Fault Detector", "--urgency=normal",
                    "--icon=dialog-information", "--", "Desktop notification test",
                    "This is a test only. No fault was detected."]
            try:
                result = subprocess.run(args, stdin=subprocess.DEVNULL,
                                        capture_output=True, text=True, timeout=10,
                                        check=False)
            except subprocess.TimeoutExpired:
                return {"error": "Desktop notification test timed out."}, 504
            except OSError:
                return {"error": "Cannot launch the desktop notification test. Check user systemd."}, 503
            if result.returncode != 0:
                return {"error": "Desktop notification service unavailable. Check your graphical session and user systemd."}, 503
            return {"status": "sent", "message": "Desktop service accepted the test. Check notifications on the server computer."}, 200
        finally:
            lock.release()
