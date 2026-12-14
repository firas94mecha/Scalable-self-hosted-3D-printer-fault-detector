// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#include <Preferences.h>
#include "device_config.h"
#include <ArduinoJson.h>

constexpr char NVS_NAMESPACE[] = "faultdet";

bool validateDeviceConfig(const DeviceConfig& config) {

    // Wi-Fi SSID: 1–32 bytes.
    if (config.wifi_ssid.length() == 0 ||
        config.wifi_ssid.length() > 32) {
        return false;
    }

    // Empty password is allowed for open networks.
    // Otherwise, require a standard WPA passphrase.
    if (config.wifi_password.length() > 0 &&
        (config.wifi_password.length() < 8 ||
         config.wifi_password.length() > 63)) {
        return false;
    }

    // Server hostname or IPv4 address.
    if (config.server_host.length() == 0 ||
        config.server_host.length() > 253) {
        return false;
    }

    for (size_t i = 0; i < config.server_host.length(); i++) {
        char c = config.server_host[i];

        if (c == ' ' || c == '\t' ||
            c == '\r' || c == '\n' ||
            c == '/' || c == ':') {
            return false;
        }
    }

    // HTTP port.
    if (config.server_port == 0) {
        return false;
    }

    // Device identifier.
    if (!validDeviceId(config.device_id)) {
        return false;
    }

    // Authentication token.
    if (config.auth_token.length() == 0 ||
        config.auth_token.length() > 128) {
        return false;
    }

    return true;
}

bool serializeDeviceConfig(const DeviceConfig& config, String& output) {
    if (!validateDeviceConfig(config)) {
        return false;
    }

    JsonDocument doc;

    doc["schema_version"] = 1;
    doc["wifi_ssid"] = config.wifi_ssid;
    doc["wifi_password"] = config.wifi_password;
    doc["server_host"] = config.server_host;
    doc["server_port"] = config.server_port;
    doc["device_id"] = config.device_id;
    doc["auth_token"] = config.auth_token;

    String json;
    if (serializeJson(doc, json) == 0) {
        return false;
    }

    output = json;
    return true;
}

bool deserializeDeviceConfig(const String& json, DeviceConfig& config) {
    JsonDocument doc;

    DeserializationError error = deserializeJson(doc, json);

    if (error) {
        return false;
    }
    // 1. Check schema_version == 1.
    if (doc["schema_version"] != 1){
      return false;
    }
    // 2. Read the six fields from doc into a temporary DeviceConfig.
    DeviceConfig config_;
    if (!doc["wifi_ssid"].is<const char*>()) {
      return false;
    }
    config_.wifi_ssid = doc["wifi_ssid"].as<String>();

    if (!doc["wifi_password"].is<const char*>()) {
      return false;
    }
    config_.wifi_password = doc["wifi_password"].as<String>();

    if (!doc["server_host"].is<const char*>()) {
      return false;
    }
    config_.server_host = doc["server_host"].as<String>();

    if (!doc["server_port"].is<uint16_t>() || doc["server_port"] == 0 ) {
      return false;
    }
    config_.server_port = doc["server_port"].as<uint16_t>();

    if (!doc["device_id"].is<const char*>()) {
      return false;
    }
    config_.device_id = doc["device_id"].as<String>();

    if (!doc["auth_token"].is<const char*>()) {
      return false;
    }
    config_.auth_token = doc["auth_token"].as<String>();
    // 3. Validate the temporary configuration.
    if (!validateDeviceConfig(config_)){
      return false;
    }
    // 4. Assign it to config only if validation succeeds.
    config = config_;
    return true;
}

bool saveDeviceConfig(const DeviceConfig& config){
  String json;
  if (!serializeDeviceConfig(config, json)) {
      return false;
  }

  Preferences preferences;
  if (!preferences.begin(NVS_NAMESPACE, false)) {
    return false;
  }
  size_t bytesWritten = preferences.putString("cfg", json);
  preferences.end();
  return bytesWritten > 0;
}

bool loadDeviceConfig(DeviceConfig& config){
  Preferences preferences;
  if (!preferences.begin(NVS_NAMESPACE, true)) {
    return false;
  }
  String json = preferences.getString("cfg", "");
  preferences.end();
  if (json.length() == 0){
    return false;
  }
  return deserializeDeviceConfig(json, config);
}

bool clearDeviceConfig(){
  Preferences preferences;
  if (!preferences.begin(NVS_NAMESPACE, false)) {
    return false;
  }
  bool removed = preferences.remove("cfg");
  preferences.end();
  return removed;
}

bool validDeviceId(const String& id) {
    if (id.length() == 0 || id.length() > 64) {
        return false;
    }

    for (size_t i = 0; i < id.length(); i++) {
        char c = id[i];

        bool valid =
            (c >= 'A' && c <= 'Z') ||
            (c >= 'a' && c <= 'z') ||
            (c >= '0' && c <= '9') ||
            c == '_' || c == '-';

        if (!valid) {
            return false;
        }
    }

    return true;
}



