# ESP32-CAM sensor client

The sensor client supplies camera frames and filament telemetry to the Fault Detector server. The supported target for this build profile is the AI Thinker ESP32-CAM.

For GPIO assignments and the reference wiring, see the [electrical scheme guide](../../hardware/Electrical-scheme/README.md). Verify the actual circuit, sensor output levels and power supply before connecting hardware.

## Obtain and prepare the firmware

Use the planned `fault-detector-firmware-v1.0.0.zip` from the project's release page when published (verify the actual name and checksum using the [installation guide](../../docs/installation.md#download-and-extract-the-release)). Extract the archive, retain the `software/sensor-client/esp32-sensor-client/` sketch directory and its complete contents, and run relative commands below from the extracted archive root. The full Git repository is only needed for development or research. Download Arduino IDE or CLI from [Arduino Software](https://www.arduino.cc/en/software) or [Arduino CLI](https://arduino.github.io/arduino-cli/). Windows users may flash on a compatible Windows setup using the IDE or inside the Ubuntu VM via USB passthrough; the application's provisioning still runs inside Ubuntu. These Windows paths have not been release-tested.

## Firmware build profile

The production sketch is [`esp32-sensor-client/esp32-sensor-client.ino`](esp32-sensor-client/esp32-sensor-client.ino).
Use the pinned dependencies in [`sketch.yaml`](esp32-sensor-client/sketch.yaml):

| Component | Version / setting |
| --- | --- |
| Arduino IDE (reference) | 2.3.10 |
| Arduino CLI (reference) | 1.5.1 |
| Espressif ESP32 platform | 3.2.0 |
| ArduinoJson | 7.4.3 |
| Board | AI Thinker ESP32-CAM (`esp32:esp32:esp32cam`) |
| Partition scheme | Huge APP (3 MB application, no OTA) |
| CPU frequency | 240 MHz |
| Flash mode / frequency | QIO / 80 MHz |
| Core debug level | None |
| Erase All Flash Before Sketch Upload | Disabled |
| Serial monitor | 115200 baud |

The IDE compilation with the recorded dependency versions reported 1,049,266 bytes of program storage (3,145,728 bytes available) and 55,452 bytes of static RAM (327,680 bytes available). The profile selects the board's standard menu defaults explicitly; the original IDE menu values beyond partition capacity were not recorded. The pinned CLI profile subsequently reported identical program and static RAM usage and was successfully flashed on the test ESP32-CAM. This does not establish byte-for-byte identical binaries or other board compatibility.

### Arduino IDE

1. Install Arduino IDE 2 and add the Espressif Boards Manager index in Preferences: `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.
2. In Boards Manager, install **esp32 by Espressif Systems 3.2.0**. In Library Manager, install **ArduinoJson 7.4.3**.
3. Open the production `.ino` file, select AI Thinker ESP32-CAM and the settings in the table above. Select Verify to compile without uploading.
4. Check that the application maximum is 3,145,728 bytes and the build succeeds. No `config.h`, Wi-Fi password, token or device ID is required in source.

### Arduino CLI

Use Arduino CLI 1.5.1 (the IDE's bundled CLI version does not guarantee that a standalone `arduino-cli` command is on PATH). From the repository root:

```bash
arduino-cli version
BUILD_DIR=$(mktemp -d "${TMPDIR:-/tmp}/fd-esp32-build.XXXXXXXX")
arduino-cli compile --profile ai-thinker --build-path "$BUILD_DIR" \
    software/sensor-client/esp32-sensor-client
```

The profile instructs Arduino CLI to resolve the pinned core and library in isolated profile storage. The first compilation needs internet access and disk space. The command only compiles; it does not flash hardware. Keep the output directory for inspection. Do not copy build artifacts into Git. This is a version-pinned build recipe, not a guarantee of byte-identical binaries across operating systems or toolchain installations.

## Flashing and first boot

For a separate UART programmer (not an integrated ESP32-CAM-MB), verify its pinout before connecting: programmer TX → ESP32 U0R/RX, programmer RX → ESP32 U0T/TX, common GND, and 3.3 V logic levels. Provide the board's verified supply at the board's proper power input; never feed a 5 V logic signal into an ESP32 pin, apply 12 V to the module, or combine unverified power sources. Power off before changing connections. A programmer's logic-level switch does not necessarily select a suitable power output. Follow the board/programmer documentation for power and reset. Do not use the attached printer's USB adapter as the ESP32 programming port.

Use the board's existing USB programmer or a compatible USB-to-serial adapter with 3.3 V logic and a stable board-appropriate power supply. Stop monitoring and disconnect the detector from any active print before servicing it. Follow the programmer's instructions; if manual bootloader entry is required, connect GPIO0 to GND before reset, upload, then release GPIO0 and reset to run the firmware. Do not change the sensor wiring based on this software guide alone.

Select the correct serial port in Arduino IDE, close other serial-port users, and upload the verified sketch. Keep full flash erase disabled for updates using the same partition layout; a changed partition layout can affect stored configuration. Open the serial monitor at 115200 baud with newline termination and send `PING` (expect `PONG`) and `STATUS`. A newly unconfigured device reports that no valid configuration is available; this is normal and does not require editing the sketch.

### Arduino CLI upload and serial check

After a successful compile, identify the correct serial adapter using `arduino-cli board list` or `ls -l /dev/serial/by-id/`. A generic USB serial adapter may appear as an unknown board. Close other serial tools before uploading. Substitute the actual device path below and retain the `BUILD_DIR` from compilation:

```bash
PORT=/dev/ttyUSB0
arduino-cli upload --profile ai-thinker --port "$PORT" \
    --input-dir "$BUILD_DIR" --verify \
    software/sensor-client/esp32-sensor-client
arduino-cli monitor --port "$PORT" \
    --config baudrate=115200,dtr=off,rts=off
```

Reset into normal boot mode if needed. If serial output is unreadable or commands are unanswered, check GPIO0, reset and the programmer's DTR/RTS behavior; use Arduino IDE Serial Monitor at 115200 with Newline if necessary. If upload reports a busy port, inspect it with `sudo lsof "$PORT"` and close the identified serial-monitor process. Do not disable system services or loosen permissions merely because the port is busy. Close the monitor before Web UI provisioning. Same-version reflashing with the pinned partition layout and full erase disabled preserved NVS during the workstation test; future schema or partition changes need separate validation.

## Provisioning (separate from flashing)

Register the device in the server Web UI and use the Quick Setup Wizard or USB provisioning controls to configure Wi-Fi, receiver address, device ID and per-device authentication token. Save the settings, power down the ESP32-CAM, disconnect its programming adapter, and restart on its normal power supply. Arduino IDE is not required for wireless operation. The same firmware is used by every detector. Close Arduino Serial Monitor before opening the serial port through the Web UI.

See the [provisioning and authentication guide](../../docs/esp32_cam_provisioning_and_authentication.md) for credential handling, serial diagnostics and recovery. Use only a trusted isolated LAN: the device HTTP transport is not encrypted. Never commit or share Wi-Fi passwords or device tokens.

The reference 12 V LED strip is controlled through GPIO12 and the MOSFET circuit. It remains off at startup and while unconfigured or inactive; it turns on when the device polls an active monitoring state, and off on inactive/failed polls or detected Wi-Fi disconnection. Faults or acknowledgment do not independently turn it off. The nominal poll interval is two seconds, but network timeouts and frame uploads may delay switching. The maintainer reports successful targeted hardware/firmware regression after this change; the recorded build sizes above describe the earlier build, not a new size measurement.

Current firmware transmits `X-Filament-Pulse-Count` for preparation-aware stuck detection. Legacy firmware lacking that header may upload frames but cannot provide the same stuck protection. See [preparation-aware stuck detection](../../docs/preparation-aware-stuck-detection.md).

## Standalone tachometer regression

Developer checkout only: the regression source is not required for the release firmware archive. From the repository root on Linux:

```bash
TEST_BUILD=$(mktemp -d)
g++ -std=c++11 -Wall -Wextra -pedantic \
    software/sensor-client/tests/test_tachometer_state.cpp \
    -o "$TEST_BUILD/test_tachometer_state" && \
    "$TEST_BUILD/test_tachometer_state"
```

Expected: `17 tachometer checks passed`. This checks measurement logic, not the physical sensors or ESP32 timing.
