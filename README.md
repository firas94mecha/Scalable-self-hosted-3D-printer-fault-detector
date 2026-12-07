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

## Performance

On the tested Threadripper 1920X workstation, two ESP32 clients at a three-second frame interval used approximately 1.31 GiB of host memory and 26.76% of one logical CPU with CPU inference. Optional RTX 2060 CUDA inference reduced active CPU consumption to 6.44% of one logical CPU, with approximately 2.72 GiB host memory and 424 MiB combined vision-process VRAM. These are measured results for this configuration, not minimum hardware requirements or a maximum client count. See the [benchmark report](docs/benchmarks/m13-performance.md).

## Documentation

- [AI model, dataset provenance and training documentation](docs/ai/README.md)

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

The CPU installation workflow has been tested on existing Ubuntu installations, including an isolated checkout and a workstation with two physical ESP32 clients. Optional NVIDIA CUDA was manually validated on that workstation; the standard installer remains CPU-only. Pristine Ubuntu Server installation, actual last-session logout and SSH access remain unverified. Final acceptance and repository security/licensing review are separate release gates. See the installation guide for the current validation boundaries.

## Licensing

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

## Contributing

Bug reports, testing feedback, and technical discussions
are welcome.

External copyrightable contributions are subject to
technical and licensing review and the project's
Contributor License Agreement requirements.

See [CONTRIBUTING.md](CONTRIBUTING.md) and
[CLA.md](CLA.md) for details.
