#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Shared CPU wheel installation procedure, for a newly created virtual environment.
install_cpu_dependencies() (
    set -eo pipefail
    local python=$1 requirements=$2 wheels=$3
    mkdir -p -- "$wheels"
    export PIP_CONFIG_FILE=/dev/null
    local -a pip_cmd=("$python" -m pip --isolated --disable-pip-version-check --no-cache-dir)
    "${pip_cmd[@]}" download --no-deps --only-binary=:all: \
        --index-url https://download.pytorch.org/whl/cpu --dest "$wheels" \
        'torch==2.14.0+cpu' 'torchvision==0.29.0+cpu'
    "${pip_cmd[@]}" install --only-binary=:all: --index-url https://pypi.org/simple \
        -r "$requirements" "$wheels"/torch-2.14.0+cpu-*.whl "$wheels"/torchvision-0.29.0+cpu-*.whl
)
