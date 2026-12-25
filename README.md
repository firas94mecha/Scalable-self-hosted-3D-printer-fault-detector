# Scalable Self-Hosted 3D Printer Fault Detector

[English](README.md) | [Русский](README.ru.md)

Community Edition — a self-hosted fault monitoring and optional printer-control system for FDM 3D printers. ESP32-CAM detector devices send camera images and filament telemetry to a ROS 2 server. A local Web UI manages devices, monitoring sessions, optional printer connections and notifications.

![Completed detector: camera block, LED light frame and filament sensor block](docs/assets/mounting/assembled-detector.webp)

## Features

- Independent monitoring of multiple registered ESP32-CAM devices.
- Camera-based spaghetti detection and filament runout, stuck and tangle detection.
- Preparation-aware stuck detection that waits for observed extrusion activity.
- Optional Marlin printer control, a Mock backend for testing, or monitoring without a printer connection.
- Automatic pause on detected faults when printer control is available; resume is always user-initiated.
- Desktop, Telegram and ESP32 buzzer alarms with acknowledgment and explicit fault reset.
- Automatic LED-strip illumination during an active detector monitoring session, using the reference hardware.
- USB device provisioning, per-device authentication, saved/applied configuration and an independent systemd user monitoring service.

## Quick start

> [!IMPORTANT]
> **Start with the [illustrated User Manual](docs/USER_MANUAL.md).**
> It is the primary step-by-step guide to building, installing, configuring and mounting the detector, and monitoring your first print. The Quick Start below is a brief overview.

The installation baseline is Ubuntu 24.04 LTS (x86-64), ROS 2 Jazzy and Python 3.12. CPU inference is the default. Windows users can follow the [Ubuntu virtual machine procedure](docs/installation.md#windows-host-ubuntu-virtual-machine); the maintainer validated the combined candidate archive on Ubuntu 24.04.5 LTS Desktop in VirtualBox. Monitor-only use needs no physical printer connection. For tested hardware and printer configurations see [requirements](docs/installation.md#1-requirements-and-validation-baseline).

For v1.0.0, obtain the single `fault-detector-v1.0.0.tar.gz` archive from [GitHub Releases](https://github.com/firas94mecha/Scalable-self-hosted-3D-printer-fault-detector/releases/tag/v1.0.0), and compare its SHA-256 with the value on the official release page. It includes the server, firmware, hardware and documentation. See [download and extraction](docs/installation.md#download-and-extract-the-release). Do not download the full research history just to install the application.

After verifying and extracting the combined archive (or obtaining a complete development checkout), from its root as a normal user:

```bash
./install.sh --desktop --configure-ros-repo
```

The command opts in to official ROS APT source setup if needed. If ROS sources are already configured, `./install.sh --desktop` is sufficient. For a headless installation, omit `--desktop`. See the installation guide for prerequisites, existing environments and recovery before running the installer on an existing system.

1. Open **3D Printer Fault Detector** from the desktop application menu, or follow the headless launch instructions.
2. Complete administrator setup and open Configuration → **Run Quick Wizard**.
3. Follow the [hardware assembly notes](docs/hardware-assembly.md) (maintainer-tested reference design; independent reproduction pending), flash an AI Thinker ESP32-CAM with the pinned firmware build, then register and provision it through the wizard.
4. Disconnect the programming adapter, power the ESP32 normally, optionally associate a printer, configure notifications and finish setup with authenticated connectivity verification.
5. On Dashboard, explicitly start monitoring for the desired device.

## Performance

On the tested Threadripper 1920X workstation, two ESP32 clients at a three-second frame interval used approximately 1.31 GiB of host memory and 26.76% of one logical CPU with CPU inference. Optional RTX 2060 CUDA inference reduced active CPU consumption to 6.44% of one logical CPU, with approximately 2.72 GiB host memory and 424 MiB combined vision-process VRAM. These are measured results for this configuration, not minimum hardware requirements or a maximum client count. See the [benchmark report](docs/benchmarks/m13-performance.md).

## System architecture

```text
ESP32-CAM devices (Wi-Fi / HTTP) → shared receiver → independent ROS 2 monitor pipelines
                                                  → fault manager → alarms / optional Marlin pause
Local browser → Web UI → saved configuration / USB provisioning / systemd user backend
```

Each detector has its own monitor; printer association is optional. The same server can manage multiple detectors. The maximum supported device count has not been established.

## Documentation

- [AI model, dataset provenance and training documentation](docs/ai/README.md)
- [Illustrated user manual](docs/USER_MANUAL.md)
- [Server installation, first launch and updates](docs/installation.md)
- [System configuration and daily operation](docs/m13-user-guide.md)
- [ESP32 firmware compilation and flashing](software/sensor-client/README.md)
- [Hardware assembly and verification](docs/hardware-assembly.md)
- [Detector GPIO assignments and electrical verification notes](hardware/Electrical-scheme/README.md)
- [Device provisioning and authentication](docs/esp32_cam_provisioning_and_authentication.md)
- [Administrator security](administrator-security.md)
- [Desktop notifications](docs/desktop-notifications.md)
- [Preparation-aware stuck detection](docs/preparation-aware-stuck-detection.md)
- [Troubleshooting and operational limitations](docs/troubleshooting/README.md)
- [ROS discovery troubleshooting](docs/troubleshooting/ros-discovery.md)
- [System architecture](docs/m13-architecture.md) and [ESP32 HTTP protocol](docs/protocols/esp32-server-http.md)

- [Release archive specification (maintainers)](docs/release-packaging.md)
- [v1.0.0 release candidate acceptance record](docs/release-acceptance-v1.0.0.md)

## Operational boundaries

The management interface is bound to localhost. ESP32 HTTP traffic is authenticated but not encrypted; use a trusted isolated network. This project is not a safety-rated interlock or a replacement for supervising a printer. Loss of a detector or printer connection can degrade protection; a required ROS node failure stops the monitoring backend. Do not rely on notifications or monitoring as the sole means of ensuring safe operation.

The maintainer validated a clean Ubuntu Desktop VM installation from the combined candidate archive, firmware compilation/upload and USB provisioning, same-version reinstallation, local backup/recovery, application and ROS regressions, and physical two-client operation with one Marlin printer and one Mock controller. SSH tunnel access and monitoring after the last SSH logout with user lingering enabled were tested on the existing Desktop VM with its graphical environment stopped. Fresh Ubuntu Server installation, first-time headless administrator authorization, upgrades from earlier development versions and independent hardware reproduction remain unvalidated. Optional NVIDIA CUDA was manually validated on the reference workstation during development; the standard installer remains CPU-only. See the [acceptance record](docs/release-acceptance-v1.0.0.md) for evidence and limitations.

## Future work

Possible development directions beyond v1.0.0:

- **Open-frame printer mounting:** design and validate a mounting system for printers without an enclosure.
- **Marlin host-streamed printing:** extend printer control to print jobs streamed from a host computer over USB serial.
- **Klipper integration:** add printer-control support for Klipper-based printers.
- **Native Windows support:** explore running the server directly on Windows without an Ubuntu virtual machine.
- **ROS-independent server architecture:** investigate an optional server implementation without ROS 2 while preserving the modular, multi-device architecture.
- **Wireless ESP32-CAM provisioning:** configure Wi-Fi and device settings without requiring a USB connection.
- **Expanded fault detection:** investigate detection of additional print defects, including blobbing, cracking, warping and layer shifting.

These are potential development directions, not features supported in v1.0.0 or commitments to a specific release schedule.

## Community and contributions

Contributions to the Community Edition are welcome, including bug reports,
feature proposals, documentation improvements, software and firmware changes,
hardware improvements, tests and experimental findings.

- [Contribution guidelines and development testing](CONTRIBUTING.md)
- [Security policy and private vulnerability reporting](SECURITY.md)
- [Community code of conduct](CODE_OF_CONDUCT.md)

Before requesting assistance, consult the documentation and search existing
issues. Community support, maintenance and contribution reviews are provided
on a best-effort basis, without guaranteed response or resolution times.

External copyrightable contributions are subject to the contribution licensing
requirements described in the contribution guidelines and [CLA policy](CLA.md).

## Release status and licensing

Copyright (c) 2026 Firas Houssein.

The Scalable Self-Hosted 3D Printer Fault Detector —
Community Edition is a multi-license open-source project.

| Component | License |
|---|---|
| Original software and firmware | AGPL-3.0-only |
| Original mechanical and electrical designs | CERN-OHL-S-2.0 |
| Original documentation and experimental media | CC-BY-4.0 |
| Third-party components | Respective original licenses |

See:

- [Software license](LICENSE)
- [Project licensing policy](LICENSING.md)
- [Hardware license](hardware/LICENSE)
- [Documentation license](docs/LICENSE)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

Commercial use of the Community Edition is permitted
in accordance with the applicable licenses.

Alternative commercial licensing arrangements may be
offered in the future for materials over which the
copyright holder holds sufficient licensing rights.

Distribution and use are governed by the applicable licenses and notices listed above.
