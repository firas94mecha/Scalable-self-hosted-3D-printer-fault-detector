#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# M13 installation entry point: system prerequisites and application installation.

fail() { printf 'FAIL: %s\n' "$*" >&2; return 1; }
usage() {
    cat <<'HELP'
Usage: ./install.sh [--install | --check | --system-deps] [--desktop] [--configure-ros-repo]
  --install             Full CPU server installation (default).
  --check               Read-only prerequisite check.
  --system-deps         Install missing APT/ROS dependencies using sudo as needed.
  --desktop             Include launcher, graphical authorization and notifications.
  --configure-ros-repo   Allow adding Universe and official ROS APT source if needed;
                        requires --install or --system-deps. Existing ROS sources are not replaced.
  --help                Show this help.
No monitoring or application processes are started by installation.
HELP
}

parse_args() {
    mode=install desktop=0 configure_repo=0 mode_seen=0
    while (( $# )); do
        case "$1" in
            --install|--check|--system-deps)
                (( mode_seen == 0 )) || { fail 'Specify only one mode.'; return 1; }
                mode_seen=1; mode=${1#--} ;;
            --desktop) desktop=1 ;;
            --configure-ros-repo) configure_repo=1 ;;
            *) fail "Unknown argument: $1"; return 1 ;;
        esac
        shift
    done
    if (( configure_repo )) && [[ $mode == check ]]; then
        fail '--configure-ros-repo requires --install or --system-deps.'; return 1
    fi
}

select_packages() {
    packages=(git curl ca-certificates build-essential cmake python3-venv python3-pip
        python3-colcon-common-extensions python3-rosdep ros-jazzy-ros-base
        python3-yaml python3-serial python3-requests python3-numpy python3-scipy
        python3-pil python3-matplotlib python3-psutil libgl1 libglib2.0-0t64
        systemd util-linux)
    if (( desktop )); then
        packages+=(xdg-utils zenity polkitd desktop-file-utils libnotify-bin)
    fi
}

installed() {
    [[ $(dpkg-query -W -f='${db:Status-Status}' "$1" 2>/dev/null) == installed ]]
}

collect_missing() {
    missing=()
    local package
    for package in "${packages[@]}"; do
        if installed "$package"; then
            printf '[OK]      %s\n' "$package"
        else
            printf '[MISSING] %s\n' "$package"
            missing+=("$package")
        fi
    done
}

has_candidate() {
    local candidate
    candidate=$(LC_ALL=C apt-cache policy "$1" | awk '$1 == "Candidate:" {print $2; exit}')
    [[ -n "$candidate" && "$candidate" != '(none)' ]]
}

# Install only missing packages. Do not remove packages or upgrade the whole OS.
apt_missing() {
    local package
    local -a needed=()
    for package in "$@"; do
        if ! installed "$package"; then needed+=("$package"); fi
    done
    if (( ${#needed[@]} )); then
        sudo apt-get install --no-remove "${needed[@]}"
    fi
}

# Never replace a detected ROS source, including legacy .list and deb822 .sources.
ros_source_present() {
    installed ros2-apt-source && return 0
    grep -Eiq 'packages\.ros\.org|repo\.ros2\.org|ros2[-_/]' /etc/apt/sources.list 2>/dev/null && return 0
    grep -Eirq --include='*.list' --include='*.sources' \
        'packages\.ros\.org|repo\.ros2\.org|ros2[-_/]' /etc/apt/sources.list.d 2>/dev/null
}

install_ros_source() (
    set -eo pipefail
    local tmp version deb
    tmp=$(mktemp -d) || return 1
    trap 'rm -f -- "$tmp/ros2-apt-source.deb"; rmdir -- "$tmp"' EXIT
    version=$(curl --fail --silent --show-error --location --proto '=https' \
        https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | \
        /usr/bin/python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])') || return 1
    [[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.-]+)?$ ]] || { fail 'Unexpected ROS APT source release tag.'; return 1; }
    deb="$tmp/ros2-apt-source.deb"
    curl --fail --silent --show-error --location --proto '=https' \
        --output "$deb" \
        "https://github.com/ros-infrastructure/ros-apt-source/releases/download/$version/ros2-apt-source_${version}.noble_all.deb" || return 1
    [[ $(dpkg-deb -f "$deb" Package) == ros2-apt-source ]] || { fail 'Unexpected downloaded package.'; return 1; }
    [[ $(dpkg-deb -f "$deb" Architecture) == all ]] || { fail 'Unexpected downloaded architecture.'; return 1; }
    printf 'Installing official ros2-apt-source release %s\n' "$version"
    sudo apt-get install --no-remove "$deb"
)

prepare_apt() {
    sudo apt-get update || return 1
    # Universe is only enabled when a required Universe package has no candidate.
    if ! installed python3-colcon-common-extensions && ! has_candidate python3-colcon-common-extensions; then
        (( configure_repo )) || { fail 'Universe package unavailable. Review APT sources or opt in with --configure-ros-repo.'; return 1; }
        apt_missing software-properties-common || return 1
        sudo add-apt-repository --yes universe || return 1
        sudo apt-get update || return 1
        has_candidate python3-colcon-common-extensions || { fail 'Required Universe package still unavailable.'; return 1; }
    fi
    if ! installed ros-jazzy-ros-base && ! has_candidate ros-jazzy-ros-base; then
        if ros_source_present; then
            fail 'Existing ROS APT source detected but no Jazzy candidate. Repair it manually; it will not be replaced.'; return 1
        fi
        (( configure_repo )) || { fail 'No Jazzy APT candidate. Opt in with --configure-ros-repo or configure ROS APT manually.'; return 1; }
        apt_missing curl ca-certificates || return 1
        install_ros_source || return 1
        sudo apt-get update || return 1
        has_candidate ros-jazzy-ros-base || { fail 'Jazzy candidate still unavailable.'; return 1; }
    fi
    apt_missing "${packages[@]}"
}

rosdep_args() {
    dependency_args=(--from-paths "$workspace/src" --ignore-src --rosdistro jazzy
        --dependency-types=build --dependency-types=buildtool
        --dependency-types=build_export --dependency-types=buildtool_export
        --dependency-types=exec)
}

# Use a clean system environment; never source the live ROS overlay or web.env.
run_rosdep() {
    env -i HOME="$HOME" PATH=/usr/bin:/bin LANG=C.UTF-8 PYTHONNOUSERSITE=1 \
        /usr/bin/rosdep "$@"
}

prepare_rosdep() {
    if run_rosdep check "${dependency_args[@]}"; then return 0; fi
    local -a sources=()
    shopt -s nullglob
    sources=(/etc/ros/rosdep/sources.list.d/*.list)
    shopt -u nullglob
    if (( ${#sources[@]} == 0 )); then
        sudo /usr/bin/rosdep init || return 1
    fi
    run_rosdep update --rosdistro jazzy || return 1
    run_rosdep install "${dependency_args[@]}" || return 1
    run_rosdep check "${dependency_args[@]}"
}

serial_report() {
    local user groups
    user=$(id -un)
    if [[ " $(id -nG) " == *' dialout '* ]]; then
        printf '[OK] Current login has dialout access.\n'
    else
        groups=$(id -nG "$user")
        if [[ " $groups " == *' dialout '* ]]; then
            printf '[ACTION] Log out and back in to activate existing dialout membership.\n'
        else
            printf '[ACTION] For USB provisioning and Marlin, run: sudo usermod -aG dialout %q\n' "$user"
            printf '         Then log out and back in. No group change was made.\n'
        fi
    fi
}

main() {
    set -eo pipefail
    umask 077
    export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C.UTF-8
    unset PYTHONPATH PYTHONHOME PYTHONUSERBASE PYTHONOPTIMIZE VIRTUAL_ENV
    if [[ $# == 1 && $1 == --help ]]; then usage; return 0; fi
    parse_args "$@" || return 1
    (( EUID != 0 )) || { fail 'Run as a normal user, not sudo.'; return 1; }
    source /etc/os-release
    [[ $ID == ubuntu && $VERSION_ID == 24.04 && $(uname -m) == x86_64 ]] || {
        fail 'This installation baseline requires Ubuntu 24.04 x86_64.'; return 1; }
    /usr/bin/python3 -c 'import sys; sys.exit(sys.version_info[:2] != (3,12))' || {
        fail 'System Python 3.12 required.'; return 1; }
    local root
    root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
    workspace="$root/software/server_ros"
    [[ -f "$workspace/requirements.txt" && -f "$workspace/src/fault_detector_nodes/package.xml" &&
       -f "$workspace/src/fault_detector_interfaces/package.xml" &&
       -s "$workspace/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt" ]] || {
        fail 'Required source, requirements or trusted local model missing.'; return 1; }
    printf 'Fault Detector — system prerequisites (%s)\n' "$mode"
    if [[ $mode == install ]]; then
        bash "$workspace/tools/install_application.sh" --preflight || return 1
    fi
    select_packages
    collect_missing
    rosdep_args
    if [[ $mode != check ]]; then
        if (( ${#missing[@]} )); then
            prepare_apt || return 1
            collect_missing
        fi
        (( ${#missing[@]} == 0 )) || { fail 'Some required packages remain missing.'; return 1; }
        [[ -r /opt/ros/jazzy/setup.bash ]] || { fail 'Jazzy setup script missing.'; return 1; }
        prepare_rosdep || return 1
    else
        local status=0
        (( ${#missing[@]} == 0 )) || status=1
        if [[ ! -r /opt/ros/jazzy/setup.bash ]]; then
            printf '[MISSING] ROS Jazzy setup script\n'; status=1
        fi
        if [[ -x /usr/bin/rosdep ]]; then
            run_rosdep check "${dependency_args[@]}" || status=1
        else
            printf '[MISSING] rosdep executable\n'; status=1
        fi
        serial_report
        (( status == 0 )) || { fail 'Prerequisites incomplete. No packages or settings changed.'; return 1; }
        printf 'PASS: Stage 2.3 read-only prerequisite check.\n'
        return 0
    fi
    serial_report
    if [[ $mode == install ]]; then
        bash "$workspace/tools/install_application.sh" "$desktop" || return 1
    else
        printf 'PASS: Stage 2.3 system prerequisites. No application build or launch performed.\n'
    fi
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi
