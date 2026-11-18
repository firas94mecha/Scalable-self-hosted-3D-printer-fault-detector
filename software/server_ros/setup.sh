#!/usr/bin/env bash

# Find the directory containing this setup.sh file.
WORKSPACE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

# Activate the virtual environment.
source "$WORKSPACE_DIR/.venv/bin/activate"

# Include Ubuntu system Python packages.
export PYTHONPATH="/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"

# Build from the correct workspace directory.
(
    cd "$WORKSPACE_DIR" || exit 1
    python3 -m colcon build
) || return 1

# Source the generated ROS 2 environment.
source "$WORKSPACE_DIR/install/setup.bash"

# Load Web UI environment variables.
ENV_FILE="$HOME/.config/fault-detector/web.env"

if [[ -f "$ENV_FILE" ]]; then
    set -a
    source "$ENV_FILE"
    set +a
else
    echo "Warning: $ENV_FILE was not found."
fi

sudo ip -4 rule add priority 8999 to 10.42.0.0/24 lookup main
