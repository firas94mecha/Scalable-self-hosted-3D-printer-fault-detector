#pragma once

#include "device_config.h"

void printStatus(const DeviceConfig& pendingConfig);
void printHelp();
void handleSerialCommands(DeviceConfig& pendingConfig);
