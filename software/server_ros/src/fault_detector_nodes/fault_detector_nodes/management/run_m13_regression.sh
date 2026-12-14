#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Run from the repository after preparing the normal Ubuntu ROS/venv environment.
# Stop monitoring safely and keep all printers idle before testing.
set -euo pipefail
M="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
P="$(cd -- "$M/../.." && pwd)"
BROWSER=0
PIPELINE_ONLY=0
if [[ $# -eq 1 && "$1" == --browser ]]; then
    BROWSER=1
elif [[ $# -eq 1 && "$1" == --pipeline ]]; then
    PIPELINE_ONLY=1
elif [[ $# -ne 0 ]]; then
    echo "Usage: bash $0 [--browser|--pipeline]" >&2
    exit 2
fi
PYTHON="${PYTHON:-python3}"
# Browser tests need only Jinja and Playwright; keep development dependencies separate.
BROWSER_PYTHON="${BROWSER_PYTHON:-$PYTHON}"
command -v "$PYTHON" >/dev/null
command -v g++ >/dev/null || { echo "g++ is required for the firmware host test" >&2; exit 1; }
if [[ $PIPELINE_ONLY == 0 ]]; then
    command -v node >/dev/null || { echo "Node.js is required for management JS tests" >&2; exit 1; }
    "$PYTHON" -c 'import pytest, yaml, flask, werkzeug, serial, jinja2, rclpy, waitress'
else
    "$PYTHON" -c 'import flask, waitress, requests, rclpy, serial'
fi
if [[ $BROWSER == 1 ]]; then
    command -v "$BROWSER_PYTHON" >/dev/null
    "$BROWSER_PYTHON" -E -B -c 'import jinja2, playwright'
fi
# Defense in depth: every test that creates a UI must use temporary state,
# including the administrator database. Never inherit production paths.
ISOLATED="$(mktemp -d)"
trap 'rm -rf -- "$ISOLATED"' EXIT
umask 077
# Keep the already-installed browser executable cache accessible in an isolated HOME.
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-${XDG_CACHE_HOME:-$HOME/.cache}/ms-playwright}"
export HOME="$ISOLATED/home"
export XDG_CONFIG_HOME="$HOME/.config" XDG_DATA_HOME="$HOME/.local/share"
export XDG_CACHE_HOME="$HOME/.cache" XDG_STATE_HOME="$HOME/.local/state"
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME"
# Do not inherit additional private application settings or ROS log paths.
for variable in $(compgen -v FAULT_DETECTOR_); do unset "$variable"; done
unset ROS_HOME ROS_LOG_DIR
export ROS_DOMAIN_ID=87 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export FAULT_DETECTOR_CONFIG_FILE="$ISOLATED/config.yaml"
export FAULT_DETECTOR_SECRETS_FILE="$ISOLATED/secrets.yaml"
export FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE="$ISOLATED/device_credentials.json"
export FAULT_DETECTOR_ADMIN_FILE="$ISOLATED/admin.json"
export FAULT_DETECTOR_ADMIN_PASSWORD_HASH=''
export FAULT_DETECTOR_WEB_SECRET_KEY=''
export PYTHONPATH="$M:$P${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
cd "$M"
status=0
passed=0
failed=0
run() {
    printf '\n=== %s ===\n' "$*"
    if "$@"; then
        echo 'SUITE PASSED'
        passed=$((passed + 1))
    else
        echo 'SUITE FAILED' >&2
        status=1
        failed=$((failed + 1))
    fi
}
# The Python unittest suites fail on missing tests or skips,
# and run each in its own interpreter to prevent mocked imports from leaking.
run_strict_unittest() {
    "$PYTHON" -c '
import importlib
from pathlib import Path
import sys
import unittest
path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit(f"Missing test file: {path}")
sys.path.insert(0, str(path.parent))
module = importlib.import_module(path.stem)
suite = unittest.defaultTestLoader.loadTestsFromModule(module)
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.testsRun or result.skipped:
    print("Incomplete suite: zero tests or skipped tests", file=sys.stderr)
    sys.exit(1)
sys.exit(0 if result.wasSuccessful() else 1)
' "$1"
}
if [[ $PIPELINE_ONLY == 0 ]]; then
    run "$PYTHON" -m pytest -q "$P/test/test_config_manager.py"
    for test in test_configuration_lifecycle.py test_frontend_contract.py \
        test_monitoring_confirmation.py test_printer_configuration.py \
        test_printer_port_discovery.py test_printer_serial_verification.py \
        test_serial_provisioner.py test_admin_graphical_auth.py test_ros_system_manager.py \
        test_admin_flask.py test_admin_graphical_routes.py test_admin_web_security.py \
        test_system_api.py test_provisioning_api.py test_wizard_api.py \
        test_printer_configuration_api.py test_printer_ports_api.py \
        test_printer_serial_verification_api.py test_m13_final_flask.py \
        test_printer_disconnect.py test_printer_fault_gate.py \
        test_desktop_notification_test.py; do
        run run_strict_unittest "$M/$test"
    done
    for test in test_device_credentials_web_ui.py test_windows_removal_ui.py \
        test_device_credential_manager.py test_stuck_protection_status.py; do
        run run_strict_unittest "$P/test/$test"
    done
    for test in test_admin_navigation.js test_dashboard_cards.js test_dashboard_refresh.js \
        test_dashboard_system.js test_monitoring_confirmation.js; do
        run node "$M/$test"
    done
    run node "$P/test/test_stuck_protection_dashboard.js"
    if [[ $BROWSER == 1 ]]; then
        for test in test_configuration_cards_browser.py test_printer_port_picker_browser.py \
            test_quick_wizard_browser.py test_accessibility_browser.py; do
            run "$BROWSER_PYTHON" -E -B "$M/$test"
        done
    else
        echo 'Browser suites not requested. Run with --browser to include them.'
    fi
else
    echo 'Pipeline-only run: existing management, JS and browser suites not requested.'
fi

for test in test_receiver_auth.py test_http_server_lifecycle.py \
    test_telegram_polling.py test_pulse_counter_transport.py \
    test_stuck_detection_arming.py test_stuck_session_integration.py; do
    run run_strict_unittest "$P/test/$test"
done
FIRMWARE_TEST="$P/../../../sensor-client/tests/test_tachometer_state.cpp"
# P is software/server_ros/src/fault_detector_nodes.
run g++ -std=c++11 -Wall -Wextra -pedantic "$FIRMWARE_TEST" -o "$ISOLATED/test_tachometer_state"
if [[ -x "$ISOLATED/test_tachometer_state" ]]; then
    run "$ISOLATED/test_tachometer_state"
fi
printf '\nSuite commands passed: %s; failed: %s\n' "$passed" "$failed"
if [[ $status == 0 ]]; then echo 'ALL REQUESTED SUITES PASSED'; else echo 'REGRESSION FAILED' >&2; fi
exit "$status"
