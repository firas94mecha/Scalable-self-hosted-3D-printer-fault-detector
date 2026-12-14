#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Full application installation. Never start the Web UI or ROS monitoring.
set -eo pipefail
umask 077
fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
script=$(realpath -- "${BASH_SOURCE[0]}")
workspace=$(cd -- "$(dirname -- "$script")/.." && pwd -P)
venv="$workspace/.venv"
python="$venv/bin/python3"
[[ $EUID != 0 ]] || fail 'Run as a normal user.'

# Reject existing installations that cannot safely be reused. No dependency
# mutation occurs in an existing venv, regardless of who created it.
check_venv() (
    unset PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONOPTIMIZE
    export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
    [[ -d "$venv" && ! -L "$venv" && -x "$python" && -f "$venv/pyvenv.cfg" ]] || fail 'Existing venv is incomplete or unsafe; see the interrupted installation recovery instructions in software/server_ros/README.md.'
    "$python" - "$workspace/requirements.txt" "$venv" <<'PY' || fail 'CPU environment validation failed; see recovery instructions in software/server_ros/README.md.'
from importlib.metadata import version
from pathlib import Path
import sys
try:
    assert sys.version_info[:2] == (3, 12) and Path(sys.prefix) == Path(sys.argv[2])
    assert 'include-system-site-packages = true' in (Path(sys.prefix) / 'pyvenv.cfg').read_text().lower()
    for line in Path(sys.argv[1]).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        package, wanted = line.split('==', 1)
        if package in {'torch', 'torchvision'}:
            wanted += '+cpu'
        assert version(package) == wanted
except Exception:
    sys.exit('Existing environment differs from the validated CPU baseline. No packages changed; use a separate checkout or plan an explicit migration.')
PY
    "$python" -m pip --isolated check || fail 'Existing environment has broken dependencies; no packages changed.'
)

preflight() {
    local state directory cache
    # Do not stop or restart any service on behalf of installation.
    state=$(/usr/bin/systemctl --user show fault-detector-monitoring.service --property=ActiveState --value 2>/dev/null) || state=unknown
    case "$state" in
        active|activating|deactivating|reloading) fail 'Monitoring service is active. End sessions and stop it explicitly before installation.' ;;
        inactive|failed) ;;
        *) if [[ -e "$workspace/install" || -e "$workspace/build" ]]; then fail 'Cannot verify monitoring service state for an existing workspace.'; fi ;;
    esac
    /usr/bin/python3 - <<'PY' || fail 'Management port 5000 is occupied; close the Web UI before installation.'
import socket
with socket.socket() as sock:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('127.0.0.1', 5000))
PY
    for directory in .venv build install log; do
        [[ ! -L "$workspace/$directory" ]] || fail "Refusing symlinked $directory."
        if [[ -e "$workspace/$directory" && ! -d "$workspace/$directory" ]]; then fail "Expected directory: $directory"; fi
    done
    if [[ -e "$venv" ]]; then check_venv || fail 'Existing virtual environment was preserved.'; fi
    cache="$workspace/build/fault_detector_interfaces/CMakeCache.txt"
    if [[ -f "$cache" ]]; then
        /usr/bin/python3 - "$cache" "$venv" <<'PY' || fail 'Existing CMake cache uses a different interpreter; preserve the build and use a separate checkout.'
from pathlib import Path
import sys
cache, venv = map(Path, sys.argv[1:])
values = [line.split('=', 1)[1] for line in cache.read_text().splitlines() if line.startswith(('Python3_EXECUTABLE:', '_Python3_EXECUTABLE:'))]
assert values and all(Path(value).parent == venv / 'bin' for value in values)
PY
    fi
}

if [[ ${1:-} == --preflight && $# == 1 ]]; then preflight; exit 0; fi
[[ $# == 1 && ( $1 == 0 || $1 == 1 ) ]] || fail 'Internal usage: install_application.sh 0|1'
desktop=$1
preflight
mkdir -p "$workspace/log"
exec 9>"$workspace/log/fault-detector-install.lock"
flock -n 9 || fail 'Another installer is already running.'
preflight

# Build and validate in a clean environment, with temporary HOME/config/cache.
# Generated build outputs remain in the final workspace and keep absolute venv shebangs.
validation=$(mktemp -d "${TMPDIR:-/tmp}/fd-install-validation.XXXXXXXX")
trap 'rc=$?; printf "Installation validation directory retained: %s (exit %s)\n" "$validation" "$rc"' EXIT
real_home=$HOME
real_data_home=${XDG_DATA_HOME:-$HOME/.local/share}
if [[ ! -e "$venv" ]]; then
    /usr/bin/python3 -m venv --system-site-packages "$venv"
    source "$workspace/tools/install_cpu_dependencies.sh"
    unset PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONOPTIMIZE
    export PYTHONNOUSERSITE=1
    install_cpu_dependencies "$python" "$workspace/requirements.txt" "$validation/wheels"
else
    printf '[OK] Existing compatible CPU environment preserved.\n'
fi
check_venv

env -i HOME="$validation/home" PATH="$venv/bin:/usr/bin:/bin" LANG=C.UTF-8 \
    VIRTUAL_ENV="$venv" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
    bash --noprofile --norc -s -- "$workspace" "$venv" "$validation" <<'BUILD'
set -eo pipefail
workspace=$1; venv=$2; validation=$3; python="$venv/bin/python3"
export XDG_CONFIG_HOME="$validation/config" XDG_CACHE_HOME="$validation/cache"
export COLCON_HOME="$validation/colcon" ROS_LOG_DIR="$validation/ros-log"
export YOLO_CONFIG_DIR="$validation/config/ultralytics" YOLO_AUTOINSTALL=false
export MPLCONFIGDIR="$validation/config/matplotlib" CUDA_VISIBLE_DEVICES=''
mkdir -p "$HOME" "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME" "$COLCON_HOME" "$ROS_LOG_DIR" "$YOLO_CONFIG_DIR/Ultralytics" "$MPLCONFIGDIR"
export COLCON_DEFAULTS_FILE="$COLCON_HOME/defaults.yaml"
printf '{}\n' > "$COLCON_DEFAULTS_FILE"
source /opt/ros/jazzy/setup.bash
cd "$workspace"
"$python" -m colcon build --base-paths src --packages-select fault_detector_interfaces fault_detector_nodes \
    --executor sequential --symlink-install --cmake-args "-DPython3_EXECUTABLE=$python" -DBUILD_TESTING=OFF
source "$workspace/install/local_setup.bash"
"$python" "$workspace/tools/validate_install_ros_build.py" check "$workspace" "$venv"
ros2 launch fault_detector_nodes launch.py --show-args
model=$("$python" -c 'from pathlib import Path; import fault_detector_nodes; print(Path(fault_detector_nodes.__file__).parent / "vision" / "best.pt")')
cd "$validation"
"$python" "$workspace/tools/validate_install_dependencies.py" "$model"
[[ -s "$YOLO_CONFIG_DIR/Ultralytics/settings.json" ]]
BUILD

# Bootstrap only absent configuration. Validate using the actual private environment,
# in a subprocess so private variables cannot affect later privileged operations.
/usr/bin/python3 "$workspace/launcher/bootstrap_local_config.py"
if ! env -i HOME="$real_home" PATH=/usr/bin:/bin LANG=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 bash --noprofile --norc -s -- "$workspace" > /dev/null 2>&1 <<'CONFIG'
set -eo pipefail
workspace=$1
source "$workspace/launcher/load_environment.sh"
"$workspace/.venv/bin/python3" "$workspace/tools/validate_private_installation.py"
CONFIG
then
    fail 'Private configuration or runtime environment validation failed. Existing data was preserved; inspect configuration locally without exposing secrets.'
fi
printf 'PASS: private configuration and runtime environment validated.\n'
if (( desktop )); then
    HOME="$real_home" XDG_DATA_HOME="$real_data_home" bash "$workspace/launcher/install_launcher.sh" --with-polkit
fi
printf 'PASS: application installation completed. No application or monitoring session started.\n'
printf 'Start Web UI: bash %q\n' "$workspace/launcher/start_web_ui.sh"
