# ESP32-CAM Development Environment Setup

This guide describes how to prepare an Ubuntu Linux
workstation for programming the AI-Thinker ESP32-CAM
module using Arduino IDE 2.

## 1. Install Arduino IDE

Download the Linux 64-bit AppImage from the official
Arduino Software page:

https://www.arduino.cc/en/software

Open a terminal and navigate to the download directory:

```bash
cd ~/Downloads
```

Make the downloaded AppImage executable.

For example:

```bash
chmod +x arduino-ide_2.3.10_Linux_64bit.AppImage
```

Adjust the filename according to the downloaded version.

Launch Arduino IDE:

```bash
./arduino-ide_2.3.10_Linux_64bit.AppImage
```

If the application fails to start, consult the official
Arduino IDE installation and troubleshooting documentation.

## 2. Create an application launcher (optional)

Move the AppImage into a permanent location:

```bash
mkdir -p "$HOME/Applications"

mv "$HOME/Downloads/arduino-ide_2.3.10_Linux_64bit.AppImage" \
   "$HOME/Applications/arduino-ide.AppImage"

chmod +x "$HOME/Applications/arduino-ide.AppImage"
```

Adjust the original AppImage filename if necessary.

Create a desktop launcher:

```bash
mkdir -p "$HOME/.local/share/applications"

cat > "$HOME/.local/share/applications/arduino-ide.desktop" <<EOF
[Desktop Entry]
Name=Arduino IDE
Comment=Arduino development environment
Exec="$HOME/Applications/arduino-ide.AppImage"
Terminal=false
Type=Application
Categories=Development;IDE;Electronics;
StartupNotify=true
EOF
```

Arduino IDE should now be accessible from the desktop
application menu.

## 3. Install ESP32 board support

1. Open Arduino IDE.
2. Navigate to **File > Preferences**.
3. Locate **Additional Boards Manager URLs**.
4. Add the official stable ESP32 package index:

   https://espressif.github.io/arduino-esp32/package_esp32_index.json

5. Navigate to **Tools > Board > Boards Manager**.
6. Search for `esp32`.
7. Install **esp32 by Espressif Systems**.

The original project setup used ESP32 Arduino core 3.3.8.
Consult the project firmware documentation for any
version-specific requirements.

## 4. Select the ESP32-CAM board

Navigate to:

**Tools > Board > esp32 > AI Thinker ESP32-CAM**

Ensure that the selected board matches the physical
ESP32-CAM module.

## 5. Configure serial port permissions

On Ubuntu, users may need to belong to the `dialout`
group to access USB serial devices.

Execute:

```bash
sudo usermod -aG dialout "$USER"
```

Log out and log back in, or restart the computer.

Verify group membership:

```bash
groups
```

The output should include `dialout`.

## 6. Connect the ESP32-CAM

Connect the ESP32-CAM to the computer using the
ESP32-CAM-MB programming adapter.

Identify the available serial devices:

```bash
ls /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
```

Select the corresponding port in Arduino IDE:

**Tools > Port**

The port may be `/dev/ttyUSB0`, but its actual name
depends on the connected hardware.

If the board does not automatically enter programming
mode, follow the programming adapter's instructions
for using its IO0 and reset controls.

## 7. Verify the development environment

Arduino ESP32 provides an example camera application.

Navigate to:

**File > Examples > ESP32 > Camera > CameraWebServer**

This example can be used to verify that Arduino IDE,
the ESP32 toolchain, and the camera module are
functioning correctly.

The CameraWebServer example is not the fault detector
firmware.

## 8. Project firmware

The fault detector's sensor-client firmware is located at:

[ESP32 sensor-client firmware](../../../software/sensor-client/)

Follow the project-specific firmware configuration and
device provisioning instructions when deploying the
fault detector.

## 9. External resources

See [REFERENCES.md](REFERENCES.md) for additional
documentation, programming resources, and tutorials.
