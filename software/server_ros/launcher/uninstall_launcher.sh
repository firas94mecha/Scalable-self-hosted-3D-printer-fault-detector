#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only


if (( EUID == 0 )); then
    printf 'Error: Run this uninstaller without sudo.\n' >&2
    exit 1
fi

case "${1:-}" in
    '') ;;
    --remove-polkit)
        (( $# == 1 )) || exit 2
        printf 'Removing the system-wide Fault Detector Polkit policy; other installations may rely on it.\n'
        sudo rm -f -- /usr/share/polkit-1/actions/org.faultdetector.admin.policy || exit 1
        ;;
    *) printf 'Usage: uninstall_launcher.sh [--remove-polkit]\n' >&2; exit 2 ;;
esac

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
if [[ "$DATA_HOME" != /* ]]; then
    DATA_HOME="$HOME/.local/share"
fi
DESKTOP_FILE="$DATA_HOME/applications/fault-detector.desktop"

if [[ ! -e "$DESKTOP_FILE" && ! -L "$DESKTOP_FILE" ]]; then
    printf 'Fault Detector launcher is not installed.\n'
    exit 0
fi

# Remove desktop integration only. Never stop processes or delete user data.
if ! rm -f -- "$DESKTOP_FILE"; then
    printf 'Error: Unable to remove desktop entry: %s\n' "$DESKTOP_FILE" >&2
    exit 1
fi

printf 'Fault Detector launcher removed successfully.\n'
printf 'Repository, configuration, credentials, logs and running processes are unchanged.\n'
