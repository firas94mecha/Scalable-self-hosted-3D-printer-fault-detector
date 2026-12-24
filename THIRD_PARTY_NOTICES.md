# Third-Party Notices

The Scalable Self-Hosted 3D Printer Fault Detector uses
third-party software, libraries, AI models, and hardware
design components.

These materials retain their applicable original licenses,
copyright notices, and attribution requirements.

The project's own licenses do not replace the licenses
of third-party materials.

## 1. Redistributed software

### ROS 2 test templates

The following files originate from ROS 2 package templates:

- software/server_ros/src/fault_detector_nodes/test/test_copyright.py
- software/server_ros/src/fault_detector_nodes/test/test_flake8.py
- software/server_ros/src/fault_detector_nodes/test/test_pep257.py

License: Apache License 2.0.

Copyright holders are identified in the original source
file headers.

The original copyright notices have been retained.

License text:
software/server_ros/src/fault_detector_nodes/test/LICENSE

Upstream:
https://github.com/ament/ament_lint

### Espressif CameraWebServer example headers

The following firmware files are derived from the
Espressif Arduino ESP32 CameraWebServer example:

- software/sensor-client/esp32-sensor-client/camera_pins.h
- software/sensor-client/esp32-sensor-client/board_config.h

Upstream project:
https://github.com/espressif/arduino-esp32

Reference version verified against: 3.3.12.

Upstream example:
https://github.com/espressif/arduino-esp32/tree/3.3.12/libraries/ESP32/examples/Camera/CameraWebServer

The Arduino ESP32 repository declares LGPL-2.1 licensing,
subject to component-specific licensing terms.

Upstream license text:
software/sensor-client/esp32-sensor-client/LICENSE.espressif

Local modifications by Firas Houssein (2026):

- camera_pins.h: Added explanatory comments describing
  the AI-Thinker camera pin assignments.
- board_config.h: Selected the AI-Thinker ESP32-CAM
  board configuration.

These upstream-derived files retain their applicable
original licensing conditions.

The remaining independently developed project firmware
is licensed under AGPL-3.0-only.

## 2. Hardware design libraries

### KiCad standard libraries

The electrical schematic incorporates components from
the official KiCad libraries.

License: CC BY-SA 4.0 with the KiCad library exception.

License and exception:
https://www.kicad.org/libraries/license/

Copyright: The respective KiCad library contributors.

## 3. Server software dependencies

The following packages are obtained separately through
the project's installation procedures.

The versions declared by the project are recorded in
software/server_ros/requirements.txt.

| Component | Principal upstream license | Upstream source |
|---|---|---|
| ROS 2 Jazzy | Package-specific; predominantly Apache-2.0 | https://docs.ros.org/en/jazzy/ |
| Python | Python Software Foundation License | https://www.python.org/ |
| Flask | BSD-3-Clause | https://github.com/pallets/flask |
| Waitress | ZPL-2.1 | https://github.com/Pylons/waitress |
| PyYAML | MIT | https://github.com/yaml/pyyaml |
| pySerial | BSD-3-Clause | https://github.com/pyserial/pyserial |
| Requests | Apache-2.0 | https://github.com/psf/requests |
| NumPy | BSD-3-Clause | https://github.com/numpy/numpy |
| SciPy | BSD-3-Clause | https://github.com/scipy/scipy |
| OpenCV | Apache-2.0 for the production version | https://github.com/opencv/opencv |
| Pillow | HPND | https://github.com/python-pillow/Pillow |
| PyTorch | BSD-style and component-specific licenses | https://github.com/pytorch/pytorch |
| TorchVision | BSD-3-Clause | https://github.com/pytorch/vision |
| Ultralytics | AGPL-3.0 | https://github.com/ultralytics/ultralytics |
| Ultralytics THOP | AGPL-3.0 | https://github.com/ultralytics/thop |
| setuptools | MIT | https://github.com/pypa/setuptools |
| SymPy | BSD-3-Clause | https://github.com/sympy/sympy |
| CFFI | MIT | https://github.com/python-cffi/cffi |

These are principal upstream licenses, not an exhaustive
inventory of every bundled or transitive component.

Installed packages may include additional third-party
libraries and license notices.

In particular, OpenCV and PyTorch binary distributions
may contain components governed by additional licenses.

The applicable notices accompanying installed packages
remain in effect.

## 4. Sensor-client firmware dependencies

| Component | Principal upstream license | Upstream source |
|---|---|---|
| Arduino ESP32 core | LGPL-2.1, with component-specific licenses | https://github.com/espressif/arduino-esp32 |
| ESP-IDF | Apache-2.0, with component-specific licenses | https://github.com/espressif/esp-idf |
| ESP32 camera driver | Apache-2.0 | https://github.com/espressif/esp32-camera |
| ArduinoJson | MIT | https://github.com/bblanchon/ArduinoJson |

ArduinoJson version 7.4.3 is declared in
software/sensor-client/requirements.txt.

Distribution of compiled firmware must additionally
satisfy the applicable licenses of incorporated
libraries and binary components.

## 5. AI model

### Training provenance

- Architecture: Ultralytics YOLO26n-cls; pretrained model: `yolo26n-cls.pt`.
- Original training framework: Ultralytics 8.4.31.
- Production inference framework: Ultralytics 8.4.116.
- Checkpoint license declaration: AGPL-3.0.

The locally constructed binary classification dataset contains 3,321 images.
Its original images are not bundled with this repository. Known source licenses,
attributions and provenance gaps are recorded in the
[dataset sources](docs/ai/DATASET_SOURCES.md), alongside the
[training documentation](docs/ai/TRAINING.md) and [model card](docs/ai/MODEL_CARD.md).
Final model redistribution and corresponding-source compliance remain subject
to release review.

The project's image classifier was fine-tuned from the
Ultralytics YOLO26 Nano classification model:

yolo26n-cls.pt

Upstream:
https://docs.ultralytics.com/models/yolo26/

Ultralytics licensing information:
https://www.ultralytics.com/license

The resulting model is stored at:

software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt

Model provenance, training configuration, dataset
attribution, and applicable redistribution conditions
are documented separately in the AI documentation.

## 6. External tools

The project uses independently obtained development
and design tools, including KiCad, FreeCAD, Arduino
development tools, and the Ubuntu operating system.

These tools remain subject to their respective licenses
and terms of use.

Their use does not imply ownership, endorsement, or
affiliation with this project.
