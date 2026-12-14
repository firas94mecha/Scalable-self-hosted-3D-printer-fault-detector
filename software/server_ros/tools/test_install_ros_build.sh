#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Stage 2.2: clean ROS build with the validated Stage 2.1 CPU venv.
# No live workspace, service, hardware or private configuration changes.
set -eo pipefail
umask 077
fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
script="$(realpath -- "${BASH_SOURCE[0]}")"
if [[ ${1:-} != --clean-env ]]; then
    [[ $# == 1 ]] || fail "Usage: $script /absolute/path/to/stage2.1/.venv"
    [[ $1 == /* ]] || fail 'Use an absolute venv path.'
    # Drop inherited ROS overlays, PYTHONPATH, CMake and colcon overrides.
    exec env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 \
        bash "$script" --clean-env "$1"
fi
[[ $# == 2 ]] || fail 'Missing candidate venv.'
[[ $EUID -ne 0 ]] || fail 'Run as a normal user.'
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 && $(uname -m) == x86_64 ]] || fail 'Ubuntu 24.04 x86_64 required.'
workspace="$(cd -- "$(dirname -- "$script")/.." && pwd)"
venv="$(realpath -e -- "$2")"
[[ "$venv" != "$(realpath -m -- "$workspace/.venv")" ]] || fail 'Do not use the live venv.'
[[ -f "$venv/pyvenv.cfg" && -x "$venv/bin/python3" ]] || fail 'Candidate venv is missing.'
[[ -r /opt/ros/jazzy/setup.bash ]] || fail 'ROS Jazzy must already be installed.'
for tool in git cmake rosdep; do command -v "$tool" >/dev/null || fail "$tool is required."; done
python="$venv/bin/python3"
export PATH="$venv/bin:/usr/bin:/bin" VIRTUAL_ENV="$venv"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
source /opt/ros/jazzy/setup.bash
"$python" - <<'PY'
import sys
from importlib.metadata import version
assert sys.version_info[:2] == (3, 12) and sys.prefix != sys.base_prefix
assert version('torch') == '2.14.0+cpu', 'Use the passing Stage 2.1 CPU venv'
assert version('torchvision') == '0.29.0+cpu'
assert version('setuptools') == '79.0.1'
assert version('sympy') == '1.14.0'
assert version('cffi') == '1.17.1'
import colcon_core
PY
"$python" -m pip --isolated check

test_root=$(mktemp -d "$HOME/fd-build-test.XXXXXXXX")
trap 'rc=$?; printf "\nBuild test directory retained: %s (exit %s)\n" "$test_root" "$rc"' EXIT
printf 'Build test directory: %s\nCandidate interpreter: %s\n' "$test_root" "$python"

# Copy only tracked package files from the current working tree, including
# model and Web UI assets. Do not copy ignored local config or build artifacts.
# Keep source in the test tree so even symlink-install cannot modify live source.
/usr/bin/python3 "$workspace/tools/validate_install_ros_build.py" copy "$workspace" "$test_root"

printf '\n=== ROS production dependency check (read-only) ===\n'
status=0
rosdep check --from-paths "$test_root/src" --ignore-src --rosdistro jazzy \
    --dependency-types=build --dependency-types=buildtool \
    --dependency-types=build_export --dependency-types=buildtool_export \
    --dependency-types=exec || status=1
# rosdep reads the user's existing cache. Isolate other tools after that check.
export HOME="$test_root/home" XDG_CONFIG_HOME="$test_root/config" XDG_CACHE_HOME="$test_root/cache"
export COLCON_HOME="$test_root/colcon" ROS_LOG_DIR="$test_root/ros-log"
export YOLO_CONFIG_DIR="$test_root/config/ultralytics" YOLO_AUTOINSTALL=false
export MPLCONFIGDIR="$test_root/config/matplotlib" CUDA_VISIBLE_DEVICES=''
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$COLCON_HOME" "$ROS_LOG_DIR" \
    "$YOLO_CONFIG_DIR/Ultralytics" "$MPLCONFIGDIR"
export COLCON_DEFAULTS_FILE="$COLCON_HOME/defaults.yaml"
printf '{}\n' > "$COLCON_DEFAULTS_FILE"
cd "$test_root"

printf '\n=== Independent ROS workspace build ===\n'
"$python" -m colcon build --base-paths src --packages-select fault_detector_interfaces fault_detector_nodes \
    --executor sequential --symlink-install \
    --cmake-args "-DPython3_EXECUTABLE=$python" -DBUILD_TESTING=OFF
source "$test_root/install/local_setup.bash"

printf '\n=== Independent build and installed package checks ===\n'
"$python" "$workspace/tools/validate_install_ros_build.py" check "$test_root" "$venv"

printf '\n=== System ROS launch executable: arguments only (no nodes started) ===\n'
ros2 launch fault_detector_nodes launch.py --show-args

printf '\n=== Runtime compatibility with freshly generated interfaces and installed model ===\n'
model=$("$python" -c 'from pathlib import Path; import fault_detector_nodes; print(Path(fault_detector_nodes.__file__).parent / "vision" / "best.pt")')
"$python" "$workspace/tools/validate_install_dependencies.py" "$model"
[[ -s "$YOLO_CONFIG_DIR/Ultralytics/settings.json" ]] || fail 'Ultralytics settings not isolated.'
(( status == 0 )) || fail 'ROS dependency check failed; review rosdep output above.'
printf '\nPASS: Stage 2.2 independent ROS build validation.\n'
