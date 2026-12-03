#!/usr/bin/env bash
# Stage 2.1 only: validate CPU dependencies without touching the live workspace.
set -eo pipefail
umask 077

workspace="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
model="$workspace/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt"
fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

[[ $EUID -ne 0 ]] || fail 'Run as a normal user.'
[[ -r /etc/os-release ]] || fail 'Cannot identify operating system.'
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 ]] || fail 'Ubuntu 24.04 required.'
[[ $(uname -m) == x86_64 ]] || fail 'This candidate test targets x86_64.'
[[ -r /opt/ros/jazzy/setup.bash ]] || fail 'ROS Jazzy must already be installed.'
[[ -r "$workspace/install/local_setup.bash" ]] || fail 'Existing built ROS workspace required for the interface smoke test.'
[[ -s "$model" ]] || fail 'Local trained best.pt is missing or empty.'
/usr/bin/python3 -c 'import sys; assert sys.version_info[:2] == (3, 12)'

# Do not inherit a previously sourced ROS overlay or system-first Python path.
unset PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONOPTIMIZE VIRTUAL_ENV
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH COLCON_CURRENT_PREFIX CMAKE_PREFIX_PATH
unset ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION LD_LIBRARY_PATH
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1

# A new external directory for every run. Do not remove it automatically.
test_root=$(mktemp -d "$HOME/fd-install-test.XXXXXXXX")
trap 'rc=$?; printf "\nCandidate directory retained: %s (exit %s)\n" "$test_root" "$rc"' EXIT
printf 'Candidate directory: %s\n' "$test_root"
mkdir -p "$test_root/wheels" "$test_root/home" "$test_root/config" "$test_root/cache"
/usr/bin/python3 -m venv --system-site-packages "$test_root/.venv"
python="$test_root/.venv/bin/python"
export PATH="$test_root/.venv/bin:/usr/bin:/bin"

# Ignore pip configuration that could redirect installation outside this venv.
# Isolated mode ignores PIP_* environment settings; /dev/null disables config files.
export PIP_CONFIG_FILE=/dev/null
pip_cmd=("$python" -m pip --isolated --disable-pip-version-check --no-cache-dir)

printf '\n=== Download CPU wheels only ===\n'
"${pip_cmd[@]}" download --no-deps --only-binary=:all: \
    --index-url https://download.pytorch.org/whl/cpu \
    --dest "$test_root/wheels" 'torch==2.14.0+cpu' 'torchvision==0.29.0+cpu'

printf '\n=== Resolve candidate dependencies in one transaction ===\n'
"${pip_cmd[@]}" install --only-binary=:all: \
    --index-url https://pypi.org/simple \
    -r "$workspace/requirements.txt" "$test_root"/wheels/*.whl

# Use the existing overlay only for imports. No build, node startup or web.env.
source /opt/ros/jazzy/setup.bash
source "$workspace/install/local_setup.bash"

# Isolate Ultralytics settings, cache and prediction outputs from the real user.
export HOME="$test_root/home"
export XDG_CONFIG_HOME="$test_root/config" XDG_CACHE_HOME="$test_root/cache"
export YOLO_CONFIG_DIR="$test_root/config/ultralytics" YOLO_AUTOINSTALL=false
export MPLCONFIGDIR="$test_root/config/matplotlib"
# Ultralytics 8.4.116 checks this directory before creating settings.
mkdir -p "$YOLO_CONFIG_DIR/Ultralytics" "$MPLCONFIGDIR"
[[ -w "$YOLO_CONFIG_DIR/Ultralytics" ]] || fail "Candidate Ultralytics directory is not writable."
export CUDA_VISIBLE_DEVICES=''
cd "$test_root"

printf '\n=== Candidate dependency consistency ===\n'
# Capture both outcomes, so a pip metadata conflict does not hide smoke results.
status=0
"${pip_cmd[@]}" check || status=1
printf '\n=== Candidate package versions (venv-local) ===\n'
"${pip_cmd[@]}" list --local --format=freeze
printf '\n=== Runtime compatibility ===\n'
"$python" "$workspace/tools/validate_install_dependencies.py" "$model" || status=1
if [[ -s "$YOLO_CONFIG_DIR/Ultralytics/settings.json" ]]; then
    printf 'PASS: Ultralytics settings isolated in candidate directory.\n'
else
    printf 'FAIL: Ultralytics settings were not created in candidate directory.\n' >&2
    status=1
fi
if (( status != 0 )); then
    fail 'One or more dependency checks failed. Do not modify the live environment.'
fi
printf '\nPASS: Stage 2.1 candidate dependency validation.\n'
