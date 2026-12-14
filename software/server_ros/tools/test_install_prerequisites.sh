#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Unit tests with mocked system operations; no sudo, APT or ROS changes.
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd -P)
source "$root/install.sh"
fail_test() { echo "FAIL: $*" >&2; exit 1; }
contains() { local wanted=$1; shift; local item; for item; do [[ $item != "$wanted" ]] || return 0; done; return 1; }
parse_args
[[ $mode == install && $desktop == 0 ]] || fail_test default
parse_args --install --configure-ros-repo
[[ $mode == install && $configure_repo == 1 ]] || fail_test full-install-repo-consent
parse_args --system-deps --desktop --configure-ros-repo
[[ $mode == system-deps && $desktop == 1 && $configure_repo == 1 ]] || fail_test options
if parse_args --check --system-deps; then fail_test conflicting; fi
if parse_args --check --configure-ros-repo; then fail_test consent; fi
if parse_args --unknown; then fail_test unknown; fi
printf 'PASS: option parsing and repository opt-in\n'
parse_args --check
select_packages
contains ros-jazzy-ros-base "${packages[@]}" || fail_test ROS
if contains libnotify-bin "${packages[@]}"; then fail_test optional; fi
parse_args --check --desktop
select_packages
contains zenity "${packages[@]}" && contains polkitd "${packages[@]}" && contains libnotify-bin "${packages[@]}" || fail_test desktop
printf 'PASS: core and desktop package selection\n'
# Simulated dpkg and sudo: commands are recorded, never executed.
installed() { [[ $1 == git ]]; }
commands=()
sudo() { commands+=("$*"); }
packages=(git curl python3-venv)
collect_missing
[[ ${missing[*]} == 'curl python3-venv' ]] || fail_test missing
apt_missing "${packages[@]}"
[[ ${commands[*]} == 'apt-get install --no-remove curl python3-venv' ]] || fail_test apt
commands=()
apt_missing git
[[ ${#commands[@]} == 0 ]] || fail_test idempotent
printf 'PASS: install only missing packages; no sudo when none missing\n'
# Simulate no ROS candidate and existing repository; never replace it.
has_candidate() { [[ $1 == python3-colcon-common-extensions ]]; }
ros_source_present() { return 0; }
install_ros_source() { fail_test unexpected-source-install; }
configure_repo=1
if prepare_apt; then fail_test existing-source; fi
[[ ${commands[*]} == 'apt-get update' ]] || fail_test source-side-effect
printf 'PASS: existing ROS source is not replaced\n'
commands=()
ros_source_present() { return 1; }
configure_repo=0
if prepare_apt; then fail_test repo-consent; fi
[[ ${commands[*]} == 'apt-get update' ]] || fail_test no-consent-side-effect
printf 'PASS: missing ROS source requires explicit permission\n'
# Simulate a valid rosdep cache: no update, init or install.
dependency_args=(--rosdistro jazzy)
run_rosdep() { [[ $1 == check ]] || fail_test unexpected-rosdep-action; }
prepare_rosdep
printf 'PASS: satisfied rosdep check skips mutations\n'
printf 'PASS: prerequisite unit tests (mocked)\n'
