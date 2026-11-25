#!/usr/bin/env bash

# Find the directory containing this setup.sh file.
WORKSPACE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)" || {
    echo "Error: Unable to resolve workspace directory." >&2
    return 1
}

source /opt/ros/jazzy/setup.bash || {
    echo "Error: Unable to source ros jazzy environment." >&2
    return 1
}

source "$WORKSPACE_DIR/.venv/bin/activate" || {
    echo "Error: Unable to source python virtual environment." >&2
    return 1
}

export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"

source "$WORKSPACE_DIR/install/setup.bash" || {
    echo "Error: Unable to source built ros environment." >&2
    return 1
}

ENV_FILE="$HOME/.config/fault-detector/web.env"

if [[ ! -f "$ENV_FILE" ]]; then
    echo "Error: Environment file not found." >&2
    return 1
fi

if [[ ! -r "$ENV_FILE" ]]; then
    echo "Error: Environment file is not readable." >&2
    return 1
fi

if [[ ! -O "$ENV_FILE" ]]; then
    echo "Error: Environment file is not owned by the effective user." >&2
    return 1
fi

permissions="$(stat -c '%a' "$ENV_FILE")" || return 1
if [[ "$permissions" != "600" && "$permissions" != "400" ]]; then
    echo "Error: Incorrect permission for loading environment file." >&2
    return 1
fi

set -a
if ! source "$ENV_FILE"; then
    set +a
    echo "Error: Unable to load environment file." >&2
    return 1
fi
set +a

for var in \
    FAULT_DETECTOR_ADMIN_PASSWORD_HASH \
    FAULT_DETECTOR_WEB_SECRET_KEY \
    FAULT_DETECTOR_CONFIG_FILE \
    FAULT_DETECTOR_SECRETS_FILE
do
    if [[ -z "${!var}" ]]; then
        echo "Warning: $var is empty."
        return 1
    fi
done

return 0

