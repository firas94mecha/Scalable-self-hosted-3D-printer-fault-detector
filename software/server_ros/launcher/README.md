# Fault Detector Application Launcher

## Overview

The application launcher provides desktop integration for the Fault Detector Web UI on Ubuntu 24.04.

It allows users to start and access the management interface directly from the application menu without manually preparing the runtime environment or opening a terminal.

The Web UI operates independently of the ROS monitoring system.

## Prerequisites

- Ubuntu 24.04 LTS
- ROS 2 Jazzy
- Configured Python virtual environment
- Built ROS workspace
- Private application environment (initialized by the installer); administrator setup on first launch
- Default web browser
- `curl`, `flock`, `nohup`, `xdg-open`, `zenity` and standard Linux utilities

## Installation

For a new installation, follow the [installation guide](../../../docs/installation.md)
and run `./install.sh --desktop` from the extracted server archive root or developer repository root. To repair desktop
integration alone on an already installed system:

```bash
./software/server_ros/launcher/install_launcher.sh --with-polkit
```

Run as the intended non-root user. Installing a missing system Polkit policy
may request sudo; an existing identical policy is preserved.

Search for **3D Printer Fault Detector** in the Ubuntu application menu.

## Launching

The application can also be launched from the terminal:

```bash
./software/server_ros/launcher/launch_web_ui.sh
```

The launcher:

1. Acquires an exclusive startup lock.
2. Checks whether the Web UI is already running.
3. Detects conflicting applications occupying port 5000.
4. Prepares the runtime environment and starts the Web UI when necessary.
5. Waits for the application to become ready.
6. Opens the default web browser.

Repeated launches reuse the existing healthy Web UI process; they do not start ROS.

The Web UI is available at:

`http://127.0.0.1:5000/login`

## Logging and troubleshooting

Application state and logs are stored in:

```text
~/.local/state/fault-detector/
├── launcher.lock
├── web-ui.log
└── web-ui.previous.log
```

Inspect the current Web UI log:

```bash
tail -n 50 ~/.local/state/fault-detector/web-ui.log
```

Check application health:

```bash
curl --noproxy '*' http://127.0.0.1:5000/health
```

Check port availability:

```bash
ss -ltnp 'sport = :5000'
```

Startup failures are reported through terminal messages and graphical dialogs when a supported graphical session is available.

## Process lifecycle

Closing the browser does not stop the Web UI backend.

Stopping the Web UI does not stop independent ROS monitoring processes.

The launcher does not automatically start or stop printer monitoring.

## Uninstallation

```bash
./software/server_ros/launcher/uninstall_launcher.sh
```

Uninstallation removes desktop integration only. Configuration files, credentials, logs, application source files and running processes are preserved.

## Current limitations

- The server environment must be configured before using the launcher.
- The ROS build and virtual environment embed absolute paths. Moving the source directory requires a fresh installation/rebuild at the new path, not merely reinstalling the desktop entry.
- Multiple launches may open multiple browser tabs but do not start duplicate Web UI instances.
- Log preservation occurs during Web UI startup rather than according to file size.
- Startup synchronization applies to cooperating launcher processes.
- The launcher provides browser-based desktop integration rather than a native desktop application.
