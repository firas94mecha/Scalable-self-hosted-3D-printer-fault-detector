#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

# Developer convenience: load an already installed workspace without rebuilding.
# Run the repository's ./install.sh separately to prepare or rebuild it.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    echo 'Source this script to load the environment; use ./install.sh to install.' >&2
    exit 1
fi
source "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/launcher/load_environment.sh"
