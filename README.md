# Scalable Self-Hosted 3D Printer Fault Detector

## Overview

- the goal is to detect faults encountered while using FDM 3D printers.
- usful for individual 3D printers users and 3D farms owners.

## Initial MVP

Describe the first MVP:
- Ubuntu 24.04 server
- ROS 2 Jazzy
- ESP32-CAM
- Filament sensor
- One 3D printer

## Project Status

Implemented:
- ESP32-CAM initialization
- JPEG frame capture
- Frame metadata through serial
- Filament sensor input
- Filament sensor data through serial
- Combined camera and sensor operation

Not implemented:
- Wi-Fi transmission
- Ubuntu server receiver
- ROS 2 integration
- Server-side fault calculation


## find web-ui PID and kill it
pgrep -af '[p]ython3 web_ui_manager.py'
kill -TERM <pid>
