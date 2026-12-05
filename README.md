# Scalable Self-Hosted 3D Printer Fault Detector

Community Edition — a self-hosted monitoring and printer-protection system for FDM 3D printers. ESP32-CAM detector devices send camera images and filament telemetry to a ROS 2 server. A local Web UI manages devices, monitoring sessions, optional printer connections and notifications.

## Features

- Independent monitoring of multiple registered ESP32-CAM devices.
- Camera-based spaghetti detection and filament runout, stuck and tangle detection.
- Preparation-aware stuck detection that waits for observed extrusion activity.
- Optional Marlin printer control, a Mock backend for testing, or monitoring without a printer connection.
- Automatic pause on detected faults when printer control is available; resume is always user-initiated.
- Desktop, Telegram and ESP32 buzzer alarms with acknowledgment and explicit fault reset.
- USB device provisioning, per-device authentication, saved/applied configuration and an independent systemd user monitoring service.

## Quick start

The installation baseline is Ubuntu 24.04 LTS (x86-64), ROS 2 Jazzy and Python 3.12. The installer uses a CPU inference environment. Use a complete checkout containing the supplied local model and Web UI assets.

From the repository root, as a normal user:

```bash
./install.sh --desktop
```

If the ROS APT source needs to be configured, explicitly opt in with `./install.sh --desktop --configure-ros-repo`. For a headless installation, omit `--desktop`. See the installation guide for prerequisites, existing environments and recovery before running the installer on an existing system.

1. Open **3D Printer Fault Detector** from the desktop application menu, or follow the headless launch instructions.
2. Complete administrator setup and open Configuration → **Run Quick Wizard**.
3. Flash an AI Thinker ESP32-CAM with the pinned firmware build, then register and provision it through the wizard.
4. Disconnect the programming adapter, power the ESP32 normally, optionally associate a printer, configure notifications and finish setup with authenticated connectivity verification.
5. On Dashboard, explicitly start monitoring for the desired device.

## Documentation

- [Server installation, first launch and updates](docs/installation.md)
- [System configuration and daily operation](docs/m13-user-guide.md)
- [ESP32 firmware compilation and flashing](software/sensor-client/README.md)
- [Detector GPIO assignments and electrical verification notes](hardware/sensor-client/Electrical-scheme/README.md)
- [Device provisioning and authentication](docs/esp32_cam_provisioning_and_authentication.md)
- [Administrator security](administrator-security.md)
- [Desktop notifications](docs/desktop-notifications.md)
- [Preparation-aware stuck detection](docs/preparation-aware-stuck-detection.md)
- [Troubleshooting and operational limitations](docs/troubleshooting/README.md)
- [ROS discovery troubleshooting](docs/troubleshooting/ros-discovery.md)
- [System architecture](docs/m13-architecture.md) and [ESP32 HTTP protocol](docs/protocols/esp32-server-http.md)

## Operational boundaries

The management interface is bound to localhost. ESP32 HTTP traffic is authenticated but not encrypted; use a trusted isolated network. This project is not a safety-rated interlock or a replacement for supervising a printer. Loss of a detector or printer connection can degrade protection; a required ROS node failure stops the monitoring backend. Do not rely on notifications or monitoring as the sole means of ensuring safe operation.

The CPU installation workflow has been tested on an existing Ubuntu installation with isolated configuration and workspace directories. A pristine Ubuntu Server installation, optional GPU installation and final integrated release validation are still pending. See the installation guide for the current validation boundaries.
