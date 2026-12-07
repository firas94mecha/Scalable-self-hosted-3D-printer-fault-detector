#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only


WEB_UI_URL="http://127.0.0.1:5000"

LOG_DIR="$HOME/.local/state/fault-detector"
LOG_FILE="$LOG_DIR/web-ui.log"
PREVIOUS_LOG_FILE="$LOG_DIR/web-ui.previous.log"
LOCK_FILE="$LOG_DIR/launcher.lock"

STARTUP_TIMEOUT=30
SHUTDOWN_TIMEOUT=5

LOCK_OPEN=0

# =========================================================
# ERROR HANDLING
# =========================================================

show_error() {
    local message="$1"

    echo "Error: $message" >&2

    if [[ -n "${DISPLAY:-}" || -n "${WAYLAND_DISPLAY:-}" ]]; then
        if command -v zenity >/dev/null 2>&1; then
            zenity --error \
                --title="3D Printer Fault Detector" \
                --text="$message" \
                --no-markup \
                --width=450
        fi
    fi
}

release_lock() {
    if [[ "$LOCK_OPEN" == "1" ]]; then
        exec 9>&-
        LOCK_OPEN=0
    fi
}

fail() {
    release_lock
    show_error "$1"
    exit 1
}

# =========================================================
# APPLICATION HEALTH
# =========================================================

is_web_ui_running() {
    local response

    response="$(curl --noproxy '*' \
        --silent \
        --fail \
        --max-time 1 \
        "$WEB_UI_URL/health")" || return 1

    /usr/bin/python3 -c '
import json
import sys

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(1)

expected = {
    "application": "fault-detector",
    "component": "web-ui",
    "status": "ok"
}

sys.exit(0 if data == expected else 1)
' <<< "$response"
}

is_port_in_use() {
    /usr/bin/python3 -c '
import socket
import sys

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.settimeout(1)
    sys.exit(0 if sock.connect_ex(("127.0.0.1", 5000)) == 0 else 1)
'
}

# =========================================================
# BROWSER
# =========================================================

open_browser() {
    if ! xdg-open "$WEB_UI_URL/login"; then
        fail "Unable to open the default browser.

The Web UI is running.

Open $WEB_UI_URL/login manually."
    fi
}

# =========================================================
# PROCESS CLEANUP
# =========================================================

terminate_backend() {
    local deadline

    if kill -0 "$WEB_UI_PID" 2>/dev/null; then

        kill -TERM "$WEB_UI_PID" 2>/dev/null

        deadline=$((SECONDS + SHUTDOWN_TIMEOUT))

        while kill -0 "$WEB_UI_PID" 2>/dev/null; do

            if ((SECONDS >= deadline)); then
                kill -KILL "$WEB_UI_PID" 2>/dev/null
                break
            fi

            sleep 0.2
        done
    fi

    # Allow a short period for forced termination to complete.
    deadline=$((SECONDS + 2))

    while kill -0 "$WEB_UI_PID" 2>/dev/null; do
        if ((SECONDS >= deadline)); then
            return 1
        fi

        sleep 0.2
    done

    wait "$WEB_UI_PID" 2>/dev/null

    return 0
}

# =========================================================
# RESOLVE LAUNCHER DIRECTORY
# =========================================================

LAUNCHER_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || {
    fail "Unable to resolve launcher directory."
}

# =========================================================
# CHECK REQUIRED COMMANDS
# =========================================================

for command_name in curl flock nohup xdg-open stat; do
    if ! command -v "$command_name" >/dev/null 2>&1; then
        fail "Required command is unavailable: $command_name"
    fi
done

if [[ ! -x /usr/bin/python3 ]]; then
    fail "System Python installation is unavailable."
fi

# =========================================================
# PREPARE PRIVATE STATE DIRECTORY
# =========================================================

umask 077

if [[ -L "$LOG_DIR" ]]; then
    fail "Application state directory must not be a symbolic link."
fi

mkdir -p -- "$LOG_DIR" || {
    fail "Unable to create application state directory."
}

if [[ ! -d "$LOG_DIR" || ! -O "$LOG_DIR" ]]; then
    fail "Application state directory is invalid or has incorrect ownership."
fi

permissions="$(stat -c '%a' "$LOG_DIR")" || {
    fail "Unable to verify state directory permissions."
}

if [[ "$permissions" != "700" ]]; then
    fail "Application state directory must have permissions 700.

Directory:
$LOG_DIR"
fi

# Verify existing state files before opening them.
for state_file in "$LOCK_FILE" "$LOG_FILE" "$PREVIOUS_LOG_FILE"; do

    if [[ -e "$state_file" || -L "$state_file" ]]; then

        if [[ -L "$state_file" || ! -f "$state_file" || ! -O "$state_file" ]]; then
            fail "Invalid application state file:

$state_file"
        fi

        permissions="$(stat -c '%a' "$state_file")" || {
            fail "Unable to verify application state file permissions."
        }

        if [[ "$permissions" != "600" ]]; then
            fail "Application state file must have permissions 600.

File:
$state_file"
        fi
    fi
done

# =========================================================
# ACQUIRE LAUNCHER LOCK
# =========================================================

exec 9>>"$LOCK_FILE" || {
    fail "Unable to open launcher lock file."
}

LOCK_OPEN=1

flock -x -w 90 9 || {
    fail "Another launcher operation is taking too long."
}

# =========================================================
# CHECK EXISTING APPLICATION
# =========================================================

if is_web_ui_running; then
    echo "Web UI is already running."

    release_lock
    open_browser

    exit 0
fi

if is_port_in_use; then
    fail "Port 5000 is occupied, but the Fault Detector Web UI is not responding correctly.

Close the conflicting application before trying again."
fi

# =========================================================
# PREPARE BACKEND STARTUP
# =========================================================

if [[ ! -f "$LAUNCHER_DIR/start_web_ui.sh" ||
      ! -x "$LAUNCHER_DIR/start_web_ui.sh" ]]; then

    fail "The Web UI startup script is missing or not executable."
fi

# Preserve the previous execution log.
if [[ -f "$LOG_FILE" ]]; then
    mv -T -- "$LOG_FILE" "$PREVIOUS_LOG_FILE" || {
        fail "Unable to preserve the previous application log."
    }
fi

export PYTHONUNBUFFERED=1

# =========================================================
# START WEB UI
# =========================================================

echo "Starting Fault Detector Web UI..."

nohup "$LAUNCHER_DIR/start_web_ui.sh" \
    </dev/null \
    >"$LOG_FILE" 2>&1 \
    9>&- &

WEB_UI_PID=$!

echo "Web UI process PID: $WEB_UI_PID"

# =========================================================
# WAIT FOR APPLICATION READINESS
# =========================================================

deadline=$((SECONDS + STARTUP_TIMEOUT))

while ((SECONDS < deadline)); do

    if ! kill -0 "$WEB_UI_PID" 2>/dev/null; then

        wait "$WEB_UI_PID" 2>/dev/null

        fail "Web UI backend terminated during startup.

Check the application log:
$LOG_FILE"
    fi

    if is_web_ui_running; then

        echo "Web UI is ready."

        release_lock
        open_browser

        exit 0
    fi

    sleep 1
done

# =========================================================
# STARTUP TIMEOUT
# =========================================================

if ! terminate_backend; then
    fail "Web UI startup timed out and the backend could not be terminated.

Check the application log:
$LOG_FILE"
fi

fail "Web UI startup timed out after approximately $STARTUP_TIMEOUT seconds.

Check the application log:
$LOG_FILE"
