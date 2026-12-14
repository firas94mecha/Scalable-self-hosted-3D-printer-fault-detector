#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Installer unit tests or isolated live receiver tests. No installation or hardware access.
set -euo pipefail
workspace=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
if [[ $# != 1 || ( $1 != --unit && $1 != --ros-process ) ]]; then
    echo "Usage: bash $0 --unit|--ros-process" >&2
    exit 2
fi
mode=$1
if [[ $mode == --ros-process && $EUID == 0 ]]; then
    echo 'Run live ROS tests as a normal user.' >&2
    exit 1
fi
umask 077
isolated=$(mktemp -d)
trap 'rm -rf -- "$isolated"' EXIT
mkdir -p "$isolated/home/.config" "$isolated/home/.cache" \
    "$isolated/home/.local/share" "$isolated/home/.local/state"
# Do not source web.env, inherit private paths, or inherit DDS profiles/ROS overlays.
clean=(env -i "HOME=$isolated/home" "XDG_CONFIG_HOME=$isolated/home/.config"
    "XDG_CACHE_HOME=$isolated/home/.cache" "XDG_DATA_HOME=$isolated/home/.local/share"
    "XDG_STATE_HOME=$isolated/home/.local/state" PATH=/usr/bin:/bin LANG=C.UTF-8
    PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1)
if [[ $mode == --unit ]]; then
    # The bootstrap suite deliberately creates a mode-0755 directory to reject.
    # The enclosing isolated directory is still private (0700).
    umask 022
    python=$(command -v "${UNIT_PYTHON:-/usr/bin/python3}")
    [[ $python == /* && -x $python ]] || { echo 'UNIT_PYTHON must resolve to an executable absolute path.' >&2; exit 1; }
    passed=0
    failed=0
    run() {
        printf '\n=== %s ===\n' "$*"
        if "${clean[@]}" "$@"; then
            passed=$((passed + 1))
        else
            failed=$((failed + 1))
        fi
    }
    run /bin/bash "$workspace/tools/test_install_prerequisites.sh"
    run "$python" "$workspace/launcher/test_bootstrap_local_config.py"
    run "$python" "$workspace/tools/test_validate_private_installation.py"
    printf '\nInstaller suite commands passed: %s; failed: %s\n' "$passed" "$failed"
    [[ $failed == 0 ]]
else
    # ROS setup scripts may reference unset environment variables.
    "${clean[@]}" bash --noprofile --norc -s -- "$workspace" <<'ROS'
set -eo pipefail
workspace=$1
[[ -r /opt/ros/jazzy/setup.bash && -r "$workspace/install/local_setup.bash" && -x "$workspace/.venv/bin/python3" ]] || {
    echo 'ROS Jazzy, a built workspace and its virtual environment are required.' >&2
    exit 1
}
source /opt/ros/jazzy/setup.bash
source "$workspace/.venv/bin/activate"
source "$workspace/install/local_setup.bash"
export ROS_DOMAIN_ID=87 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
cd "$HOME"
python="$workspace/.venv/bin/python3"
"$python" - "$workspace" <<'PY'
import sys
from pathlib import Path
import fault_detector_nodes.http_receiver as receiver
workspace = Path(sys.argv[1]).resolve()
if not Path(receiver.__file__).resolve().is_relative_to(workspace):
    raise SystemExit('Receiver imported from an unexpected ROS overlay.')
print('Receiver imported from requested workspace.', flush=True)
PY
"$python" "$workspace/tools/test_http_receiver_process.py"
ROS
fi
