Purpose of the sensor client: get reading that is needed for the fault detector to make decision.
Current hardware: ESP32-CAM.
Current status: solved issue #16
Required board selection: AI THINKER ESP32-CAM
Serial baud rate: 115200
How to compile and upload: connect ESP32-CAM module to the programmer -> connect the programmer to COM port -> open the sketch "ESP32-CAM_first_image.ino" in Arduino IDE -> choose the AI THINKER ESP32-CAM board and COM port -> compile and upload.
P.S. the ESP32-CAM manual suggests to ground the IO0 when resetting  before flushing the program, I tried not to and it worked!
## Local configuration

1. Copy `config.example.h` to `config.h`.
2. Enter the Wi-Fi credentials.
3. Set `SERVER_HOST` to the Ubuntu server's LAN IP address.
4. Do not commit `config.h`.

## Milestone 1: Reached
camera status: working.
### tests
refer to docs/tests/esp32-cam-capture-test.md

## Milestone 2: Reached
filament sensor status: working.
camera status: working.
### tests
refer to docs/tests/filament-sensor-test.md

## Milestone 3: ahead
filament sensor status:
camera status:
wifi status:
### tests


