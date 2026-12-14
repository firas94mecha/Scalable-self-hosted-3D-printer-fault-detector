# Detector electrical scheme and firmware pin assignments

Reference target: AI Thinker ESP32-CAM. The updated reference BOM specifies a 12 V, 3 A supply, a Mini560 5 V step-down converter and a 12 V LED strip. This is a description of the prototype supply arrangement, not a universal wiring or current-rating recommendation. Never apply 12 V directly to the ESP32-CAM.

## Firmware GPIO contract

The following assignments and signal interpretations are from the current production sketch, [esp32-sensor-client.ino](../../software/sensor-client/esp32-sensor-client/esp32-sensor-client.ino).

| Function | GPIO | Firmware behavior |
| --- | --- | --- |
| Filament runout | 14 | Input with pull-up; LOW = filament present, HIGH = absent |
| Filament motion | 13 | Input; rising-edge pulse interrupt |
| Filament tangle | 15 | Input with pull-up; LOW = tangle, HIGH = normal |
| Alarm acknowledgment button | 2 | Input with pull-up; falling-edge interrupt |
| LED strip control | 12 | LOW at setup; HIGH on active poll; LOW on inactive/failed poll or detected Wi-Fi loss |
| Buzzer | 4 | Output; firmware drives HIGH/LOW |
| Hardware reset | EN | No separate wired EN switch shown; use the board/programmer reset procedure |

The older electrical notes called GPIO2 an LED connection; the current firmware assigns GPIO2 to alarm acknowledgment. Use the current schematic and verify each new build before powering it. The table describes firmware behavior; do not directly drive the buzzer or strip from a GPIO.

## Before connecting hardware

- Use a compatible 3.3 V logic serial adapter and a stable, board-appropriate supply. Check common ground and signal levels; never feed a 5 V or 12 V signal directly into an ESP32 GPIO.
- Verify sensor polarity, pull-up requirements, any level shifting, buzzer driver and power ratings against the actual circuit. GPIO13 is configured as an input without an internal pull-up in this sketch.
- Check boot-strapping pins and conflicts with any other peripheral before changing the circuit. Power down before rewiring.
- Keep GPIO0 in the correct normal-boot or programming state as described in the [firmware guide](../../software/sensor-client/README.md).

## Updated reference circuit

Open [Electrical-scheme.kicad_sch](Electrical-scheme.kicad_sch) and the [connection drawing](Connection.PNG). The schematic was saved with KiCad 10.0. The updated BOM is [here](../BOM/BOM.xlsx).

| Circuit | Schematic components |
| --- | --- |
| Power | U2 Mini560, +12 V input, 5 V output to `VCC`, fan and buzzer positive terminal |
| Motion | Tachometer output to IO13; supply from ESP32-CAM `3V3` output |
| Runout / tangle / acknowledgment | SW2 to IO14, SW3 to IO15, SW1 to IO2, respectively, with switch return to ground |
| Buzzer | Q1 PN2222A, R1 330 Ω, BZ1 TMB12A05; positive supply from converter-fed `VCC`, controlled by IO4 |
| Illumination | D1 LED symbol on +12 V branch (BOM: 12 V LED strip), Q2 IRLZ44N, R2 100 Ω gate resistor, R3 100 kΩ pull-down, controlled by IO12 |
| Fan | M1, connected across converter output and ground |

The Mini560 (5 V) value uses a 3.3 V Murata converter library symbol as a placeholder. The maintainer confirmed 5 V output. The ESP32-CAM symbol has distinct `VCC` and `5V` pins; the converter output and buzzer positive terminal now share the `VCC` rail. The motion sensor is supplied by the ESP32-CAM `3V3` output. Verify the actual module pinout, polarity, current capacity and sensor signal levels on every build; do not assume the schematic library symbol or footprint is an exact physical pin mapping. Check the IRLZ44N at the actual gate voltage and load; its threshold voltage alone does not establish suitable conduction.

**Illumination:** GPIO12 is initialized LOW before device configuration is loaded. It is driven HIGH only when the latest authenticated monitoring poll returns active; inactive, failed or invalid polls and detected Wi-Fi disconnection drive it LOW. Faults and acknowledgment do not independently switch the light off. The nominal polling interval is two seconds, not a guaranteed switching deadline. The maintainer reports successful targeted hardware/firmware regression, including illumination, corrected tachometer supply and buzzer power.

SW1 is labeled “Alarm reset” in the schematic but its firmware role is acknowledgment, not hardware reset or resolution of a printer fault. The current drawing shows no separate connected EN reset switch. The schematic is a reference drawing for the maintainer-tested hand-wired circuit; no formal ERC report or measured electrical qualification was supplied. The PCB file is an empty board header and not a routed manufacturing design. See the [hardware assembly guide](../../docs/hardware-assembly.md) for assembly and remaining physical checks.
