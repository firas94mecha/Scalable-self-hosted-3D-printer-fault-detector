#!/usr/bin/env bash

if (( EUID == 0 )); then
    printf 'Error: Run this uninstaller without sudo.\n' >&2
    exit 1
fi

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
