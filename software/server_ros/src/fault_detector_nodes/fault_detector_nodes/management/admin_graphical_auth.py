# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Local desktop authorization for Fault Detector. No elevated commands."""
import os
from pathlib import Path
import subprocess
import sys
import threading


ACTIONS = {
    "setup-protected": "org.faultdetector.admin.setup-protected",
    "setup-passwordless": "org.faultdetector.admin.setup-passwordless",
    "reset-password": "org.faultdetector.admin.reset-password",
}


class GraphicalAuthorizationError(RuntimeError):
    """Authorization was denied, cancelled or unavailable."""


class GraphicalAuthorizationBusy(GraphicalAuthorizationError):
    """Another graphical authentication is in progress."""


_auth_lock = threading.Lock()


def _process_subject():
    uid = os.getuid()
    if uid == 0 or uid != os.geteuid():
        raise GraphicalAuthorizationError("Run as the application owner, not root")
    # /proc/PID/stat field 2 is parenthesized and can contain spaces or ')'.
    # The fields after the final ')' begin with field 3, so field 22 is index 19.
    stat_text = Path("/proc/self/stat").read_text(encoding="utf-8")
    start_time = int(stat_text.rsplit(")", 1)[1].split()[19])
    return f"{os.getpid()},{start_time},{uid}"


def _check(command, *, interactive):
    args = command + (["--allow-user-interaction"] if interactive else [])
    try:
        result = subprocess.run(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=90 if interactive else 10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GraphicalAuthorizationError("Linux authentication is unavailable or timed out") from exc
    return result.returncode


def authorize_graphically(operation: str) -> None:
    """Check a fixed action, requiring a non-cached interactive authorization.

    Return only on successful authorization. No Linux password enters Python.
    The caller must execute exactly the operation approved by this check.
    Do not expose authorization results or reusable grants to the browser.
    """
    if operation not in ACTIONS:
        raise ValueError("Unknown graphical authorization operation")
    if not _auth_lock.acquire(blocking=False):
        raise GraphicalAuthorizationBusy("Another authentication is in progress")
    try:
        try:
            subject = _process_subject()
        except (OSError, ValueError, IndexError) as exc:
            raise GraphicalAuthorizationError("Cannot identify local Linux process") from exc
        command = ["/usr/bin/pkcheck", "--action-id", ACTIONS[operation],
                   "--process", subject]
        # Code 2 is the documented challenge without user interaction.
        # In particular, never accept an implicit or cached authorization (0).
        if _check(command, interactive=False) != 2:
            raise GraphicalAuthorizationError("A fresh Linux authentication challenge is required")
        if _check(command, interactive=True) != 0:
            raise GraphicalAuthorizationError("Linux authentication was denied, cancelled or unavailable")
        # Detect configurations which retain authorization after authentication.
        if _check(command, interactive=False) != 2:
            raise GraphicalAuthorizationError("Linux policy did not require fresh authorization")
    finally:
        _auth_lock.release()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ACTIONS:
        print("Usage: python3 admin_graphical_auth.py {setup-protected|setup-passwordless|reset-password}")
        sys.exit(2)
    try:
        authorize_graphically(sys.argv[1])
    except GraphicalAuthorizationError as exc:
        print(f"DENIED: {exc}", file=sys.stderr)
        sys.exit(1)
    print("PASS: fresh graphical authorization. No credentials were changed.")
