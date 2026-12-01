#!/usr/bin/env bash
# Run from the repository after preparing the normal Ubuntu ROS/venv environment.
# Stop monitoring safely and keep all printers idle before testing.
set -euo pipefail
M="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
P="$(cd -- "$M/../.." && pwd)"
BROWSER=0
if [[ $# -eq 1 && "$1" == --browser ]]; then
    BROWSER=1
elif [[ $# -ne 0 ]]; then
    echo "Usage: bash $0 [--browser]" >&2
    exit 2
fi
PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null
command -v node >/dev/null
"$PYTHON" -c 'import pytest, yaml, flask, werkzeug, serial, jinja2, rclpy'
if [[ $BROWSER == 1 ]]; then
    "$PYTHON" -c 'import playwright'
fi
# Defense in depth: every test that creates a UI must use temporary state,
# including the administrator database. Never inherit production paths.
ISOLATED="$(mktemp -d)"
trap 'rm -rf -- "$ISOLATED"' EXIT
umask 077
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
run() {
    printf '\n=== %s ===\n' "$*"
    if "$@"; then
        echo 'SUITE PASSED'
    else
        echo 'SUITE FAILED' >&2
        status=1
    fi
}
run "$PYTHON" -m pytest -q "$P/test/test_config_manager.py"
for test in test_configuration_lifecycle.py test_frontend_contract.py \
    test_monitoring_confirmation.py test_printer_configuration.py \
    test_printer_port_discovery.py test_printer_serial_verification.py \
    test_serial_provisioner.py test_admin_graphical_auth.py test_ros_system_manager.py \
    test_admin_flask.py test_admin_graphical_routes.py test_admin_web_security.py \
    test_system_api.py test_provisioning_api.py test_wizard_api.py \
    test_printer_configuration_api.py test_printer_ports_api.py \
    test_printer_serial_verification_api.py test_m13_final_flask.py \
    test_printer_disconnect.py test_printer_fault_gate.py; do
    run "$PYTHON" "$M/$test"
done
run "$PYTHON" "$P/test/test_device_credentials_web_ui.py"
run "$PYTHON" "$P/test/test_windows_removal_ui.py"
for test in test_admin_navigation.js test_dashboard_cards.js test_dashboard_refresh.js \
    test_dashboard_system.js test_monitoring_confirmation.js; do
    run node "$M/$test"
done
if [[ $BROWSER == 1 ]]; then
    for test in test_configuration_cards_browser.py test_printer_port_picker_browser.py \
        test_quick_wizard_browser.py test_accessibility_browser.py; do
        run "$PYTHON" "$M/$test"
    done
else
    echo 'Browser suites not requested. Run with --browser to include them.'
fi
if [[ $status == 0 ]]; then echo 'ALL REQUESTED SUITES PASSED'; else echo 'REGRESSION FAILED' >&2; fi
exit "$status"
