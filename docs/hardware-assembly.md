# Detector hardware assembly — reference design

**Hardware sign-off pending.** This guide describes the existing prototype and provides a build/verification sequence. The current hardware design files are not yet a complete, verified manufacturing kit. Do not construct or energize an unverified circuit solely from this guide. Final wiring, component ratings, mechanical drawings and assembly photographs must be reconciled with the actual working detector before hardware reproducibility is claimed. Redistribution of third-party CAD and electrical assets is subject to release clearance.

## 1. Design and tools

The reference detector consists of an AI Thinker ESP32-CAM with OV2640 camera, illumination/camera mounting assembly, filament runout/motion/tangle sensor assembly and local audible alarm. The camera and filament sensors are separate physical functions, served by the same device firmware. Use the [bill of materials](../hardware/BOM/BOM.xlsx), [enclosure files](../hardware/enclosure/README.md), [electrical notes](../hardware/sensor-client/Electrical-scheme/README.md) and [firmware guide](../software/sensor-client/README.md) together. The original BOM records prototype purchasing choices; supplier links and quantities are not proof of electrical compatibility or the completeness of a production BOM.

Required workshop tools include a compatible serial programmer, multimeter, suitable wire/connector and soldering tools, and a 3D printer or print service for the mechanical parts. KiCad is useful for opening the schematic; a compatible STEP viewer can inspect the assemblies, and a slicer can open the STL exports. Inspect files before manufacturing. Use only low-voltage externally powered circuits; do not modify printer mains wiring.

## 2. Prototype bill of materials

The following quantities are transcribed from the existing BOM (one detector; exact hardware revision and substitutions require confirmation). The spreadsheet remains the source procurement record.

| Item | Recorded count | Notes |
| --- | ---: | --- |
| ESP32-CAM with OV2640 120° camera | 1 | AI Thinker board / PSRAM reference target |
| Tachometer | 1 | Verify exact part, supply and 3.3 V-compatible signal |
| Compression spring 0.5 mm / 4 mm | 1 | CAD filename also records 50 mm length; verify actual part |
| PTFE tube ID 3 mm / OD 4 mm | 1 | Cut length not established |
| DC supply 12 V 3 A | 1 | Prototype supply; alternative 5 V noted in BOM, not verified here |
| Mini560 step-down, 5 V 5 A | 1 | BOM rating, not an independently verified continuous rating |
| Female DC jack 5.5 × 2.1 mm | 1 | Verify polarity |
| Microswitch, 13.5 mm arm | 2 | BOM says arms require modification; dimensions pending |
| 1 W LED, 20 mm star PCB | 2 | Drive current and heat sinking must be established |
| 3010 fan, 5 V | 1 | Verify circuit and airflow |
| Active buzzer, 5 V | 1 | Verify actual driver and polarity |
| 28 AWG wire | 1 | Sensor signals; length not recorded |
| 20 AWG wire | 2 | Red and black supply conductors; length not recorded |
| 2N2222 transistor | 3 | Verify actual variant and pinout |
| 330 Ω resistor | 3 | Verify function and power rating |
| 10 Ω resistor | 2 | Verify function and power rating |
| 45 mm suction cup | 2 | Optional suction-mounted variant |
| M3 × 20 mm bolt | 1 | BOM spells M3 as 3M; verify against assembly |
| M3 × 12 mm bolt | 2 | CAD also contains an M3 × 16 bolt model; verify actual sizes |
| M3 nut | 4 | Verify sizes |
| M2 × 6 mm washer-collar screw | 6 | Verify head and fit |
| M2 × 6 mm screw | 18 | Verify fit |
| M2 × 10 mm screw | 6 | Verify fit |
| M3 × 5 mm washer, 0.5 mm | 4 | Recorded dimensions |
| PETG 1.75 mm | 1 | Approximately 100 g recorded |
| TPU 1.75 mm | 1 | Approximately 3 g recorded |
| Bearing 3 × 6 × 2.5 mm | 2 | Verify fit and dimensions |

Additional items such as USB programmer, connectors, wiring lengths, the acknowledgment and reset switches, insulation and mounting hardware must be checked against the actual build. The BOM does not explicitly identify separate acknowledgment/reset buttons. Do not order parts solely from this summary until the discrepancies below are resolved.

## 3. Mechanical preparation and assembly sequence

The mechanical design is organized into the camera block, sensor block and light frame. Consult the corresponding assembly instructions and BOM before selecting or printing parts. Not every CAD model represents a printable part.

| Subassembly | Available print export names (relative to `hardware/enclosure/stl/`) |
| --- | --- |
| Camera block | `camera-block/Base.STL`, `camera-block/Led Fixator.STL`, `camera-block/Pad Fix.STL` |
| Light frame | `light-frame/light frame.STL` |
| Sensor block | `sensor-block/Base.STL`, `sensor-block/Connector PTFE to Spring.STL`, `sensor-block/Filament Road 1.STL`, `sensor-block/Filament Road.STL`, `sensor-block/Power Jack Holder.STL`, `sensor-block/TPU.STL`, `sensor-block/Tachometer Wall 1.STL`, `sensor-block/Tachometer Wall 2.STL` |

A separate `Led-base.STL` is present in the camera source directory; the tachometer body and disc are available as CAD files but no corresponding STL exports were identified in the main print-export tree. Determine whether they are purchased, printed or require export before assembly. Do not print both camera variants or both filament-road variants without confirming which parts the chosen assembly uses. The BOM lists PETG and TPU; exact part-to-material allocation (apart from the TPU-named part), orientation, layer height, infill, support, tolerances and screw locations have not been verified. Do not invent a slicer profile.

Once the maintainer has confirmed the chosen revision and mechanical assembly:

1. Inspect and slice only the approved printable parts; check units, dimensional fit and material suitability. Print, clean and test-fit parts without electronics installed.
2. Dry-fit the camera block, camera board, fan, LED/illumination holder and mounting parts using the relevant camera assembly. Do not obstruct the lens, antenna or cooling airflow; avoid stressing the camera ribbon cable.
3. Dry-fit the filament sensor block using its assembly CAD: verify bearing/tachometer fit, filament path, PTFE/spring connection, switch lever actuation and power jack support. Confirm smooth movement through the full path without excessive friction, and verify runout and tangle switches actuate as intended. Actual switch arm changes, spring preload, tachometer construction and tube cut lengths require a verified drawing or photographs before reproduction.
4. Check fasteners against the physical assembly; do not force incompatible screws or bearings into printed parts. Secure wiring away from moving parts, sharp edges and hot surfaces. Provide strain relief and insulation.

## 4. Electrical preparation and connection checks

Use the [GPIO contract and electrical verification notes](../hardware/sensor-client/Electrical-scheme/README.md). The firmware expects:

| Function | GPIO | Signal |
| --- | --- | --- |
| Runout switch | 14 | Internal pull-up; LOW = present |
| Tachometer | 13 | Rising-edge input, no internal pull-up in current sketch |
| Tangle switch | 15 | Internal pull-up; LOW = tangle |
| Alarm acknowledgment | 2 | Internal pull-up, falling edge |
| External LED output | 12 | Configured as output; not a verified illumination drive specification |
| Buzzer control | 4 | HIGH/LOW output; driver needed for unsuitable GPIO loads |

The prototype BOM and schematic identify a 12 V supply and a Mini560 step-down; never apply 12 V directly to the ESP32-CAM. Confirm the converter output is appropriate for the actual module (the BOM says 5 V), check polarity and ground continuity with a meter before attaching the board. The actual Mini560 part, its current capacity, pinout and thermal margin must be verified; the schematic substitutes a different converter library symbol. Do not drive 1 W LEDs, fan or buzzer directly from ESP32 GPIO. Verify driver circuits, current limiting, resistor power ratings, transistor pinout and any needed suppression for inductive loads. Never feed 5 V or 12 V signals into GPIO. Check boot-strapping pins and avoid SD-card pin conflicts. GPIO4 may also drive the board's flash LED; verify the specific module.

The checked-in schematic has two PN2222A transistors and two 330 Ω resistors, one LED symbol and one buzzer, whereas the BOM lists three transistors, three 330 Ω resistors, two 10 Ω resistors, two LEDs and a fan. The schematic's converter symbol describes a 3.3 V Murata part while its value is `mini560`. The current `.kicad_pcb` is only an empty KiCad board header, not a routed manufacturing design. No verified electrical netlist/ERC report, final wiring photograph or power-load measurements were supplied. Resolve the differences against the working hardware before using the schematic as build instructions. No PCB fabrication or Gerber package is claimed.

After the final circuit is verified, perform assembly with all supplies disconnected; inspect continuity, shorts, polarity and signal levels. Use a known safe current-limited power source when practical for bench checks. Test the supply and logic independently before connecting the module and sensors. Disconnect power before changing wiring. Verify the camera and firmware first, then test each sensor and alarm individually. Do not force filament or intentionally jam a working printer to create a test fault.

## 5. Mount and commission on the printer

With the printer stopped, cold and safe to service, mount the camera and sensor assembly securely using the approved mounting configuration. Suction mounting is only an optional BOM variant, not a verified attachment method for every printer. Check the full motion envelope of bed, toolhead and cables before running; the detector and its wiring must not contact heated surfaces, interfere with filament motion or obstruct normal printer operation. Position the camera to show the print region through the range of normal movement, verify focus/illumination with actual frames and avoid glare. The optimum angle, distance and exact mounting coordinates depend on the verified printer setup and remain to be documented. Verify that filament feeds freely, without the sensor introducing excessive drag.

Follow the [firmware flashing guide](../software/sensor-client/README.md), then the [installation and user guide](installation.md). Provision the device, confirm a fresh authenticated heartbeat, explicitly start a supervised monitoring session and check camera/telemetry, sensor transitions, buzzer and acknowledgment. Only then configure optional printer control and verify safe pause and manual recovery on an appropriate supervised test. Do not rely on the detector as a safety interlock.

## 6. Hardware reproducibility acceptance (maintainer)

- [ ] Identify actual hardware revision and reconcile schematic, BOM and physical wiring (including regulator, LED/fan/buzzer, sensor outputs, both buttons and power distribution).
- [ ] Document power ratings, transistor/driver circuits, switch arm modification and safe connector pinout; validate electrical behavior before powering reproduced units.
- [ ] Establish final printed part list, materials, quantities, slicer settings, tube lengths, spring preload, fastener sizes and mounting method; identify purchased versus printed tachometer parts.
- [ ] Supply clear photographs or exploded assembly drawings of camera, filament sensor, wiring and mounted detector. Confirm exact CAD revision and all exports needed to reproduce it.
- [ ] Clarify whether the release hardware is hand-wired or uses a separate PCB; provide fabrication files only if an actual validated PCB exists.
- [ ] Verify first boot, sensors, alarm button, normal power, camera view and complete safe mounting with a newly assembled detector.
- [ ] Clear redistribution rights for each included third-party design asset separately under Issue 2.

These open items are hardware documentation blockers, not established application defects. The guide remains a provisional reference until they are resolved.
