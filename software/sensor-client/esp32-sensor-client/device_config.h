// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#pragma once

#include <Arduino.h>
#include <stdint.h>

struct DeviceConfig {
    String wifi_ssid;
    String wifi_password;

    String server_host;
    uint16_t server_port = 0;

    String device_id;
    String auth_token;
};



bool validateDeviceConfig(const DeviceConfig& config);
bool serializeDeviceConfig(const DeviceConfig& config, String& output);
bool deserializeDeviceConfig(const String& json, DeviceConfig& config);

bool saveDeviceConfig(const DeviceConfig& config);
bool loadDeviceConfig(DeviceConfig& config);
bool validDeviceId(const String& id);
bool clearDeviceConfig();
