# Detector electrical scheme and firmware pin assignments

Reference target: AI Thinker ESP32-CAM. The existing hardware design notes describe a 12 V input feeding a 5 V DC/DC step-down converter. This is a description of the prototype supply arrangement, not a universal wiring or current-rating recommendation. Never apply 12 V directly to the ESP32-CAM.

## Firmware GPIO contract

The following assignments and signal interpretations are from the current production sketch, [esp32-sensor-client.ino](../../../software/sensor-client/esp32-sensor-client/esp32-sensor-client.ino).

| Function | GPIO | Firmware behavior |
| --- | --- | --- |
| Filament runout | 14 | Input with pull-up; LOW = filament present, HIGH = absent |
| Filament motion | 13 | Input; rising-edge pulse interrupt |
| Filament tangle | 15 | Input with pull-up; LOW = tangle, HIGH = normal |
| Alarm acknowledgment button | 2 | Input with pull-up; falling-edge interrupt |
| External LED | 12 | Output |
| Buzzer | 4 | Output; firmware drives HIGH/LOW |
| Hardware reset | EN | Existing hardware notes specify EN/GND reset button |

The older electrical notes called GPIO2 an LED connection; the current firmware assigns GPIO2 to alarm acknowledgment. Do not assume an older PCB revision implements that assignment. Check the physical board and schematic before powering it. The table describes firmware behavior, not a verified circuit or a direct-drive recommendation for a buzzer or other load.

## Before connecting hardware

- Use a compatible 3.3 V logic serial adapter and a stable, board-appropriate supply. Check common ground and signal levels; never feed a 5 V or 12 V signal directly into an ESP32 GPIO.
- Verify sensor polarity, pull-up requirements, any level shifting, buzzer driver and power ratings against the actual circuit. GPIO13 is configured as an input without an internal pull-up in this sketch.
- Check boot-strapping pins and conflicts with any other peripheral before changing the circuit. Power down before rewiring.
- Keep GPIO0 in the correct normal-boot or programming state as described in the [firmware guide](../../../software/sensor-client/README.md).

The KiCad schematic is a reference drawing, not a validated production netlist. The PCB file is an empty board header. The schematic contains two PN2222A and two 330 Ω resistors, whereas the BOM records three of each plus two 10 Ω resistors, two LEDs and a fan. Its Mini560 value uses a different 3.3 V converter library symbol; verify the actual regulator pinout and 5 V output arrangement against the physical build. Reconcile all wiring, driver circuits, power ratings, sensor output levels and acknowledgment/reset switches before energizing a reproduced unit. See the [hardware assembly guide](../../../docs/hardware-assembly.md) for the explicit hardware acceptance gaps. No routed PCB manufacturing package is claimed.
