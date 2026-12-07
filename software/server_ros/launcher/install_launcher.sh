#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only


fail() {
    printf 'Error: %s\n' "$1" >&2
    exit 1
}

if (( EUID == 0 )); then
    fail 'Run this installer without sudo.'
fi

WITH_POLKIT=0
case "${1:-}" in
    '') ;;
    --with-polkit) WITH_POLKIT=1 ;;
    *) fail 'Usage: install_launcher.sh [--with-polkit]' ;;
esac
(( $# <= 1 )) || fail 'Too many arguments.'

LAUNCHER_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)" ||
    fail 'Unable to resolve launcher directory.'

LAUNCHER_PATH="$LAUNCHER_DIR/launch_web_ui.sh"
ICON_PATH="$LAUNCHER_DIR/fault-detector.svg"
TEMPLATE_PATH="$LAUNCHER_DIR/fault-detector.desktop"

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
if [[ "$DATA_HOME" != /* ]]; then
    DATA_HOME="$HOME/.local/share"
fi
APPLICATIONS_DIR="$DATA_HOME/applications"
DESKTOP_FILE="$APPLICATIONS_DIR/fault-detector.desktop"

# Desktop entries use different escaping rules from Bash. Spaces are supported.
case "$LAUNCHER_DIR" in
    *\"*|*\\*|*\$*|*\`*|*%*|*=*)
        fail 'Repository path contains unsupported desktop entry characters.'
        ;;
esac
if [[ "$LAUNCHER_DIR" =~ [[:cntrl:]] ]]; then
    fail 'Repository path contains control characters.'
fi

for command_name in curl flock nohup xdg-open stat zenity mktemp mkdir chmod mv rm; do
    command -v "$command_name" >/dev/null 2>&1 ||
        fail "Required command is unavailable: $command_name"
done
[[ -x /usr/bin/python3 ]] || fail 'System Python installation is unavailable.'

for script in "$LAUNCHER_PATH" "$LAUNCHER_DIR/start_web_ui.sh"; do
    [[ -f "$script" && -r "$script" && -x "$script" ]] ||
        fail "Startup script is missing, unreadable or not executable: $script"
done

for source_file in "$LAUNCHER_DIR/load_environment.sh" "$ICON_PATH" "$TEMPLATE_PATH"; do
    [[ -f "$source_file" && -r "$source_file" ]] ||
        fail "Required file is missing or unreadable: $source_file"
done

# Prepare only missing default installation files; never overwrite the user's environment.
/usr/bin/python3 "$LAUNCHER_DIR/bootstrap_local_config.py" || fail 'Unable to prepare private configuration.'

if (( WITH_POLKIT )); then
    POLICY="$LAUNCHER_DIR/../src/fault_detector_nodes/fault_detector_nodes/management/org.faultdetector.admin.policy"
    [[ -f "$POLICY" && -r "$POLICY" ]] || fail 'Polkit policy file is missing.'
    command -v pkcheck >/dev/null 2>&1 || fail 'pkcheck is unavailable.'
    POLICY_DEST=/usr/share/polkit-1/actions/org.faultdetector.admin.policy
    if [[ -e "$POLICY_DEST" || -L "$POLICY_DEST" ]]; then
        [[ ! -L "$POLICY_DEST" && -f "$POLICY_DEST" ]] && cmp -s -- "$POLICY" "$POLICY_DEST" ||
            fail 'Existing Polkit policy differs or is unsafe; review it manually before replacing it.'
        [[ $(stat -c '%u:%g:%a' "$POLICY_DEST") == '0:0:644' ]] ||
            fail 'Existing Polkit policy permissions differ; review them manually.'
        printf 'Existing identical Polkit policy preserved.\n'
    else
        sudo install -o root -g root -m 644 -- "$POLICY" "$POLICY_DEST" || fail 'Unable to install Polkit policy.'
    fi
fi

# Generate the installed entry without modifying the repository template.
generate_desktop_entry() {
    local line exec_count=0 icon_count=0

    while IFS= read -r line || [[ -n "$line" ]]; do
        case "$line" in
            'Exec=@LAUNCHER_PATH@')
                printf 'Exec="%s"\n' "$LAUNCHER_PATH" || return 1
                ((exec_count += 1))
                ;;
            'Icon=@ICON_PATH@')
                printf 'Icon=%s\n' "$ICON_PATH" || return 1
                ((icon_count += 1))
                ;;
            Exec=*|Icon=*)
                # Reject unexpected or duplicate Exec/Icon definitions.
                return 1
                ;;
            *)
                printf '%s\n' "$line" || return 1
                ;;
        esac
    done < "$TEMPLATE_PATH" || return 1

    (( exec_count == 1 && icon_count == 1 ))
}

mkdir -p -- "$APPLICATIONS_DIR" || fail 'Unable to create applications directory.'

# Write and validate a temporary file before replacing the installed entry.
TEMP_FILE="$(mktemp "$APPLICATIONS_DIR/.fault-detector.XXXXXX.desktop")" ||
    fail 'Unable to create temporary desktop entry.'
trap 'rm -f -- "$TEMP_FILE"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

generate_desktop_entry > "$TEMP_FILE" ||
    fail 'Unable to generate desktop entry. Check the template and its placeholders.'

if command -v desktop-file-validate >/dev/null 2>&1; then
    desktop-file-validate "$TEMP_FILE" || fail 'Generated desktop entry is invalid.'
else
    printf 'Warning: desktop-file-validate is unavailable; skipping full desktop entry validation.\n' >&2
fi

chmod 644 -- "$TEMP_FILE" || fail 'Unable to set desktop entry permissions.'
mv -fT -- "$TEMP_FILE" "$DESKTOP_FILE" || fail 'Unable to install desktop entry.'

printf 'Fault Detector launcher installed successfully.\nDesktop entry: %s\n' "$DESKTOP_FILE"
printf 'Search for "3D Printer Fault Detector" in the application menu.\n'
