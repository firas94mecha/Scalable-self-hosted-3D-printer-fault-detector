#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only


# Find the directory containing this setup.sh file.
LAUNCHER_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || {
    echo "Error: Unable to resolve launcher directory." >&2
    exit 1
}

if ! source "$LAUNCHER_DIR/load_environment.sh"; then
    echo "Error: Failed to prepare runtime environment." >&2
    exit 1
fi

WEB_UI_DIR="$WORKSPACE_DIR/src/fault_detector_nodes/fault_detector_nodes/management"

cd -- "$WEB_UI_DIR" || {
    echo "Error: Unable to enter Web UI directory." >&2
    exit 1
}

WEB_UI_FILE="$WEB_UI_DIR/web_ui_manager.py"

if [[ ! -f "$WEB_UI_FILE" ]]; then
    echo "Error: web_ui_manager file not found." >&2
    exit 1
fi

if [[ ! -r "$WEB_UI_FILE" ]]; then
    echo "Error: web_ui_manager file is not readable." >&2
    exit 1
fi
exec "$WORKSPACE_DIR/.venv/bin/python3" web_ui_manager.py


