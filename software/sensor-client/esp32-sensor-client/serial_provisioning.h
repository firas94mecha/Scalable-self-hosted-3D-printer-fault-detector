// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#pragma once

#include "device_config.h"

void printStatus(const DeviceConfig& pendingConfig);
void printHelp();
void handleSerialCommands(DeviceConfig& pendingConfig);
