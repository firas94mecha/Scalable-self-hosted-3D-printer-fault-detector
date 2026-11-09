#include <Arduino.h>
#include "device_config.h"

DeviceConfig pendingConfig;

void printStatus() {
    DeviceConfig storedConfig;

    Serial.println("\n--- Configuration Status ---");

    if (loadDeviceConfig(storedConfig)) {
        Serial.println("NVS configuration: VALID");
    } else {
        Serial.println("NVS configuration: NOT AVAILABLE (missing or invalid)");
    }

    Serial.println(validateDeviceConfig(pendingConfig)
                       ? "Pending configuration: VALID"
                       : "Pending configuration: INCOMPLETE");

    Serial.println("Device ID: " + pendingConfig.device_id);
    Serial.println("WiFi SSID: " + pendingConfig.wifi_ssid);

    Serial.print("Server: ");
    Serial.print(pendingConfig.server_host);
    Serial.print(":");
    Serial.println(pendingConfig.server_port);

    Serial.println(
        pendingConfig.wifi_password.length() > 0
            ? "WiFi password: SET"
            : "WiFi password: NOT SET"
    );

    Serial.println(
        pendingConfig.auth_token.length() > 0
            ? "Authentication token: SET"
            : "Authentication token: NOT SET"
    );

    Serial.println("----------------------------");
}

void printHelp() {
    Serial.println("\nAvailable commands:");
    Serial.println("PING");
    Serial.println("HELP");
    Serial.println("STATUS");
    Serial.println("SET SSID <ssid>");
    Serial.println("SET PASSWORD <password>");
    Serial.println("CLEAR PASSWORD");
    Serial.println("SET SERVER <host> <port>");
    Serial.println("SET DEVICE <device_id>");
    Serial.println("SET TOKEN <token>");
    Serial.println("SAVE");
    Serial.println("RESET CONFIRM");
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

void setup() {
    Serial.begin(115200);
    delay(2000);

    Serial.println("\n=== ESP32-CAM Provisioning ===");

    // Load existing configuration into RAM.
    if (loadDeviceConfig(pendingConfig)) {
        Serial.println("Existing configuration loaded.");
    } else {
        Serial.println("No valid configuration found.");
    }

    printHelp();
}

void loop() {
    if (Serial.available() <= 0) {
        return;
    }

    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "PING") {
        Serial.println("PONG");
    }

    else if (command == "HELP") {
        printHelp();
    }

    else if (command == "STATUS") {
        printStatus();
    }

    // -------------------------------
    // Wi-Fi SSID
    // -------------------------------

    else if (command.startsWith("SET SSID ")) {
        String ssid = command.substring(9);

        if (ssid.length() == 0 || ssid.length() > 32) {
            Serial.println("ERROR: Invalid WiFi SSID.");
            return;
        }

        pendingConfig.wifi_ssid = ssid;

        Serial.println("WiFi SSID updated in memory.");
    }

    // -------------------------------
    // Wi-Fi Password
    // -------------------------------

    else if (command.startsWith("SET PASSWORD ")) {
        String password = command.substring(13);

        if (password.length() == 0) {
            Serial.println("ERROR: Password cannot be empty.");
            return;
        }

        pendingConfig.wifi_password = password;

        Serial.println("WiFi password updated in memory.");
    }

    else if (command == "CLEAR PASSWORD") {
        pendingConfig.wifi_password = "";

        Serial.println("WiFi password cleared in memory.");
    }

    // -------------------------------
    // Server Address and Port
    // -------------------------------

    else if (command.startsWith("SET SERVER ")) {
        String values = command.substring(11);

        int separator = values.lastIndexOf(' ');

        if (separator <= 0) {
            Serial.println("ERROR: Use SET SERVER <host> <port>");
            return;
        }

        String host = values.substring(0, separator);
        String portText = values.substring(separator + 1);

        if (host.length() == 0 || host.indexOf(' ') >= 0 ||
            portText.length() == 0 || portText.length() > 5) {
            Serial.println("ERROR: Invalid server settings.");
            return;
        }

        // Ensure the port contains only digits.
        for (size_t i = 0; i < portText.length(); i++) {
            if (portText[i] < '0' || portText[i] > '9') {
                Serial.println("ERROR: Port must be numeric.");
                return;
            }
        }

        long port = portText.toInt();

        if (port < 1 || port > 65535) {
            Serial.println("ERROR: Port must be between 1 and 65535.");
            return;
        }

        pendingConfig.server_host = host;
        pendingConfig.server_port = static_cast<uint16_t>(port);

        Serial.println("Server settings updated in memory.");
    }

    // -------------------------------
    // Device ID
    // -------------------------------

    else if (command.startsWith("SET DEVICE ")) {
        String deviceId = command.substring(11);

        if (!validDeviceId(deviceId)) {
            Serial.println("ERROR: Invalid device ID.");
            return;
        }

        pendingConfig.device_id = deviceId;

        Serial.println("Device ID updated in memory.");
    }

    // -------------------------------
    // Authentication Token
    // -------------------------------

    else if (command.startsWith("SET TOKEN ")) {
        String token = command.substring(10);

        if (token.length() == 0) {
            Serial.println("ERROR: Authentication token cannot be empty.");
            return;
        }

        pendingConfig.auth_token = token;

        Serial.println("Authentication token updated in memory.");
    }

    // -------------------------------
    // Save Configuration
    // -------------------------------

    else if (command == "SAVE") {

      if (!validateDeviceConfig(pendingConfig)) {
          Serial.println("ERROR: Invalid or incomplete configuration.");
          return;
      }

      if (saveDeviceConfig(pendingConfig)) {
          Serial.println("Configuration saved successfully.");
      } else {
          Serial.println("ERROR: Failed to save configuration.");
      }
    }

    // -------------------------------
    // Reset Configuration
    // -------------------------------

    else if (command == "RESET CONFIRM") {

        if (clearDeviceConfig()) {
            pendingConfig = DeviceConfig();

            Serial.println("Stored configuration erased.");
        } else {
            Serial.println("ERROR: Configuration removal failed or key is absent.");
        }
    }

    else {
        Serial.println("Unknown command. Type HELP.");
    }
}