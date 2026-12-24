# Detector hardware assembly — reference design

This guide describes the v1.0.0 reference detector and a practical assembly sequence. The maintainer confirmed the updated mechanical fit, STL completeness, assembly STEP export, hand-wired construction and successful targeted hardware/firmware regression after the final electrical and illumination-control changes. Independent reproduction, formal electrical qualification and release-candidate acceptance remain pending. Read the electrical verification notes before powering a new detector. Redistribution of third-party CAD and electrical assets remains subject to release clearance.

## 1. Design and tools

The reference detector consists of an AI Thinker ESP32-CAM with OV2640 camera, camera block with fan, audible alarm (buzzer) and alarm acknowledgment control , separate light frame with 12 V LED strip, filament sensor block (runout, motion and tangle detection). The camera and filament sensors are served by the same device firmware. Use the [bill of materials](../hardware/BOM/BOM.xlsx), [enclosure files](../hardware/enclosure/README.md), [electrical notes](../hardware/Electrical-scheme/README.md) and [firmware guide](../software/sensor-client/README.md) together. The spreadsheet is the source procurement record; its supplier links are not guarantees of component compatibility or availability.

Workshop tools include a compatible serial programmer, multimeter, suitable wire/connector and soldering tools, and a 3D printer or print service. Use KiCad to inspect the schematic, FreeCAD to inspect or modify the mechanical models, a compatible STEP viewer to inspect neutral CAD exports, and a slicer for STL files. Use externally powered low-voltage circuits; do not modify printer mains wiring.

## 2. Reference bill of materials

Quantities below are transcribed from the updated BOM for the reference detector. Procurement quantities for wire, tubing and filament are not cut lengths or per-part print masses.

| Item | Recorded count | Notes |
| --- | ---: | --- |
| ESP32-CAM with OV2640 120° camera | 1 | AI Thinker reference target |
| Tachometer | 1 | Powered from ESP32-CAM 3.3 V output; verify signal levels |
| Compression spring 0.5 mm / 4 mm | 1 | CAD filename records 50 mm length |
| PTFE tube ID 3 mm / OD 4 mm | 1 | Cut to the verified assembly length |
| DC supply 12 V 3 A | 1 | Updated reference supply; verify polarity |
| Mini560 step-down, 5 V 5 A | 1 | BOM rating, not a measured continuous rating |
| Female DC jack 5.5 × 2.1 mm | 1 | Verify polarity |
| Microswitch, 13.5 mm arm | 3 | Runout, tangle and acknowledgment positions; BOM notes arm modification |
| 12 V LED strip | 1 | GPIO12-controlled via MOSFET; select suitable length and current |
| 3010 fan, 5 V | 1 | Check polarity and airflow |
| Active buzzer, 5 V | 1 | Schematic value TMB12A05 |
| 28 AWG wire | 1 | Sensor signals |
| 20 AWG wire | 2 | Red and black supply conductors |
| 2N2222 transistor | 1 | Schematic PN2222A; verify actual pinout |
| IRLZ44N MOSFET | 1 | Verify operation with 3.3 V gate drive |
| 330 Ω resistor | 1 | Buzzer transistor base circuit |
| 100 Ω resistor | 1 | MOSFET gate circuit |
| 100 kΩ resistor | 1 | MOSFET gate pull-down |
| 45 mm suction cup | 2 | For the suction-mounted variant |
| M3 × 20 mm bolt | 1 | Confirm actual installation position |
| M3 × 14 mm bolt | 2 | Confirm actual installation position |
| M3 × 8 mm bolt | 4 | Confirm actual installation position |
| M3.5 × 6 mm bolt | 4 | BOM records `3.5M*6mm`; verify thread size |
| M3 nut | 7 | — |
| M2 × 6 mm washer-collar screw | 6 | — |
| M2 × 6 mm screw | 18 | — |
| M2 × 10 mm screw | 8 | — |
| M3 × 5 mm washer, 0.5 mm | 4 | Recorded dimensions |
| PETG 1.75 mm | 1 | Approximately 100 g recorded |
| TPU 1.75 mm | 1 | Approximately 3 g recorded |
| Bearing 3 × 6 × 2.5 mm | 2 | Verify fit |
| Heat-shrink tubing insulation | 1 | Protect exposed connections |

A programming adapter and appropriate tools are required for commissioning. The current BOM does not separately list a hardware reset switch. Do not treat the alarm acknowledgment microswitch as a hardware reset button. Check quantities and actual component specifications before ordering.

## 3. Mechanical preparation and assembly sequence

The mechanical tree contains `hardware/enclosure/source/` (editable FreeCAD models), `step/` (neutral CAD exports) and `stl/` (print exports), arranged into `camera-block`, `sensor-block` and `light-frame`. Use the editable models, assembly instructions and BOM to select the required parts. Purchased components are not automatically printable parts; use the designated STL files for printing.

| Subassembly | Available print export names (relative to `hardware/enclosure/stl/`) |
| --- | --- |
| Camera block | `camera-block/Base.STL`, `camera-block/Pad Fix.STL`, `camera-block/button.STL` |
| Light frame | `light-frame/light frame.STL` |
| Sensor block | `sensor-block/Base.STL`, `sensor-block/Connector PTFE to Spring.STL`, `sensor-block/Filament Road 1.STL`, `sensor-block/Filament Road.STL`, `sensor-block/Power Jack Holder.STL`, `sensor-block/TPU.STL`, `sensor-block/Tachometer Wall 1.STL`, `sensor-block/Tachometer Wall 2.STL` |

The tachometer body and disc are represented in CAD but have no separate STL exports; do not assume every CAD model must be printed. The sensor assembly retains an M3 × 16 mm CAD bolt model, while the updated BOM specifies M3 × 20, × 14 and × 8 mm fasteners; use the verified assembly and actual fastener fit rather than treating CAD proxy dimensions as a procurement instruction. The maintainer confirms the sensor-block assembly STEP export is current and the updated mechanical parts fit. Verify fit for each reproduced assembly.

1. Inspect and slice the approved printable parts; check units, dimensional fit and material suitability. The BOM specifies PETG and TPU; use the TPU-named part as the flexible-part candidate. Exact materials by part, orientation, infill, support and layer height have not been established in the supplied evidence. Print, clean and test-fit parts before installing electronics.
2. Dry-fit the camera block base, ESP32-CAM, fan, microswitch/button and mounting parts using the updated camera assembly. Verify button travel and switch engagement. Avoid blocking the lens, antenna or cooling airflow; avoid stressing the camera ribbon cable.
3. Prepare the separate light frame for the 12 V strip. Select a strip length and secure it without exposed conductors or excessive heat at printed parts. Check its electrical behavior using the notes below. The firmware switches illumination on when the device polls an active monitoring state and off when inactive or after a detected connection/poll failure.
4. Dry-fit the filament sensor block: bearings/tachometer, filament roads, PTFE/spring connection, runout and tangle switches and DC jack holder. Check that the selected lever modifications, spring preload, tube length and fasteners let filament move freely while actuating the sensors correctly. Use the actual assembly drawing or physical reference to establish exact dimensions.
5. Secure wiring away from moving parts, sharp edges and heated surfaces. Provide strain relief and insulation, including heat-shrink where appropriate. Do not force incompatible fasteners or bearings into printed parts.

## 4. Electrical preparation and connection checks

Use the updated [KiCad schematic and wiring notes](../hardware/Electrical-scheme/README.md), including the [connection drawing](../hardware/Electrical-scheme/Connection.PNG). The schematic shows a 12 V input feeding the LED strip branch and the Mini560 converter. The Mini560 5 V rail supplies the ESP32-CAM (schematic `VCC`), buzzer positive terminal and fan. The tachometer is powered from the ESP32-CAM `3V3` output. The GPIO assignments agree with the production firmware:

| Function | GPIO | Signal |
| --- | --- | --- |
| Runout switch | 14 | Internal pull-up; LOW = present |
| Tachometer | 13 | Rising-edge input, no internal pull-up in current sketch |
| Tangle switch | 15 | Internal pull-up; LOW = tangle |
| Alarm acknowledgment | 2 | Internal pull-up, falling edge |
| LED strip control | 12 | LOW at setup; HIGH when last polled monitoring state is active; LOW on inactive/failed poll or detected Wi-Fi loss |
| Buzzer control | 4 | HIGH/LOW output through transistor driver |

The updated schematic shows one PN2222A (BOM 2N2222), a 330 Ω base resistor, one IRLZ44N, a 100 Ω gate resistor and a 100 kΩ gate pull-down, one fan, one buzzer and one LED symbol representing the illumination branch. Component counts and resistor values now agree with the updated BOM. The three external switches are the runout, tangle and alarm acknowledgment switches; no separate wired EN reset switch is shown. The maintainer confirms the reference circuit is hand-wired. The KiCad PCB file remains an empty board definition; no routed PCB or Gerber manufacturing package is claimed.

Before powering a new assembly, verify the following against the actual components and wiring:

- The Mini560 output is confirmed by the maintainer to be 5 V. Its library symbol is a placeholder for a different converter. Verify actual terminals, output voltage, current capacity and polarity on every build. The buzzer positive terminal connects to the same converter-fed `VCC` rail, not the ESP32-CAM schematic pin labeled `5V`. Verify the real board and module pin mapping; do not rely on the placeholder symbol or footprint as a physical pinout.
- The tachometer is supplied from the ESP32-CAM 3.3 V output, with its signal connected to GPIO13. Verify the regulator has sufficient current capacity and the actual sensor output is compatible with 3.3 V GPIO; provide appropriate pull-up or level conditioning if required. Check switch polarity and boot-strapping pins. Never feed 5 V or 12 V directly into GPIO.
- Check LED-strip current, MOSFET temperature and conduction at the actual 3.3 V gate drive, and the buzzer driver and fan supply. The maintainer reports the targeted illumination/buzzer tests passed. GPIO12 follows the device's last polled monitoring state, not printer motion or fault status. The nominal polling interval is two seconds; HTTP timeouts, frame uploads and reconnection may delay changes. An inactive or failed poll and detected Wi-Fi loss turn the strip off. Verify these transitions on every reproduced unit. IRLZ44N threshold voltage alone does not establish suitable conduction; check the chosen part at actual gate voltage and load.
- Inspect shorts, ground continuity, polarity, insulation, connector pinouts and current ratings with all power disconnected. Use a known safe current-limited source for bench checks where practical. Verify power and signal levels before attaching the ESP32-CAM. Disconnect power before changing wiring. Do not drive the strip, fan or buzzer directly from a GPIO.
- Avoid connecting the 5 V output to ESP32-CAM 3.3 V pin, it may destroy SPRAM or the whole ESP module.

No formal ERC report, measured electrical qualification or independent physical inspection was provided to this review. The drawing is a reference for a low-voltage hand-wired build, not a certified electrical design.

## 5. Mount and commission on the printer

Follow the [firmware flashing guide](../software/sensor-client/README.md), then the [installation guide](installation.md) and [user guide](m13-user-guide.md). Provision the device, confirm a fresh authenticated heartbeat.

With the printer stopped, cold and safe to service, mount the camera, light frame and filament sensor securely using the chosen attachment method. Suction mounting is an optional BOM variant, not a verified attachment method for every printer. Check the full motion envelope of bed, toolhead and cables before running; the detector and wiring must not contact heated surfaces, interfere with filament motion or obstruct normal operation. Position the camera to show the print region through normal movement and verify focus and illumination with actual frames. Verify smooth filament feed and sensor transitions without deliberately jamming an operating printer.

Explicitly start a supervised monitoring session and check camera/telemetry, sensor transitions, fan, monitoring-controlled illumination, buzzer and acknowledgment. End monitoring and verify the strip switches off; test detected connection loss and recovery during a supervised session. Only then configure optional printer control and verify safe pause and manual recovery on an appropriate supervised test. Do not rely on the detector as a safety interlock.

## 6. Hardware acceptance and remaining reproduction checks

For each new build, use the actual assembly references and verify fastener placement, switch lever modifications, tube length, spring preload, materials, slicer settings, safe mounting and electrical ratings. Exact per-part print settings and a photographic step-by-step assembly sequence are not supplied here. No separate wired EN reset switch is shown; follow the board/programmer reset procedure. A fresh independent build and complete release-candidate regression remain Issue 5 tasks. Third-party asset redistribution remains subject to Issue 2 clearance.
