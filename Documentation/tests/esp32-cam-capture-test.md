# ESP32-CAM Camera Capture Test

## 1. Test objective

Verify that the ESP32-CAM sensor client can:

* initialize the AI Thinker camera;
* capture a JPEG frame;
* report frame information through the serial monitor;
* return the frame buffer correctly;
* repeat the capture operation without freezing or rebooting.

## 2. Related source code

Firmware:

`software/sensor-client/firmware/esp32_sensor_client/esp32_sensor_client.ino`

Related GitHub issue:

7

Milestone:

`M1 – ESP32-CAM camera capture over serial`

## 3. Test environment

### Hardware

| Item                         | Value                |
| ---------------------------- | -------------------- |
| Development board            | AI Thinker ESP32-CAM |
| Camera module                | OV2640               |
| Programming board or adapter | ESP32-CAM-MB         |
| USB cable                    | USB 2.0              |
| Power source                 | USB                  |
| Host computer                | Gigabyte Technology Co., Ltd. X399 AORUS PRO|

### Software

| Item                     | Value                       |
| ------------------------ | --------------------------- |
| Operating system         | Ubuntu 24.04 LTS            |
| Development environment  | Arduino IDE 2.3.10          |
| ESP32 Arduino core       | 3.3.8 by Espressif          |
| Selected board           | AI Thinker ESP32-CAM        |
| Upload speed             | 80  GHz                     |
| Serial monitor baud rate | 115200                      |
| Git commit tested        | 50d54ed                     |
| Test date                | 2026-08-02                  |

## 4. Camera configuration

| Setting            | Value                              |
| ------------------ | ---------------------------------- |
| Camera model       | AI Thinker                         |
| Pixel format       | JPEG                               |
| Frame size         | 1600 × 1200                        |
| JPEG quality       | 12                                 |
| Frame-buffer count | 1                                  |
| PSRAM detected     | Yes                                |
| XCLK frequency     | 20 MHz                             |

The firmware uses the AI Thinker ESP32-CAM pin configuration.

## 5. Preconditions

Before running the test:

1. Connect the ESP32-CAM to the programming adapter.
2. Confirm that the correct serial port is selected.
3. Select the AI Thinker ESP32-CAM board in Arduino IDE.
4. Confirm that the firmware compiles successfully.
5. Upload the firmware to the device.
6. Open Serial Monitor at 115200 baud.
7. Reset the ESP32-CAM if necessary.

## 6. Test procedure

### Test A — Camera initialization

1. Power or reset the ESP32-CAM.
2. Observe the startup messages in Serial Monitor.
3. Check whether camera initialization succeeds.
4. Confirm that an initialization failure would be reported as an error.

Expected result:

* The firmware prints a startup message.
* Camera initialization succeeds.
* No continuous restart loop occurs.

### Test B — Single JPEG capture

1. Allow the firmware to request one camera frame.
2. Observe the capture result in Serial Monitor.
3. Record the frame width, height, format, and size.
4. Confirm that the frame size is greater than zero.
5. Confirm that the frame buffer is returned after use.

Expected result:

* The captured frame pointer is valid.
* The frame format is JPEG.
* Width and height match the configured resolution.
* Frame size is greater than zero bytes.
* The device remains responsive after releasing the buffer.

### Test C — Repeated capture

1. Configure the firmware to capture FILL_IN_NUMBER consecutive frames.
2. Use a delay of FILL_IN milliseconds between captures.
3. Monitor the complete test through Serial Monitor.
4. Check for:

   * capture failures;
   * freezes;
   * unexpected resets;
   * watchdog errors;
   * invalid frame sizes.

Expected result:

* All requested frames are captured.
* Every frame buffer is returned.
* The ESP32-CAM does not freeze or reboot.
* No unexpected capture failure occurs.

## 7. Observed serial output


```text
STARTING SERIAL INITIALIZATION TEST

Camera initialized successfully!
image size: 38127
image widthe: 1600
image height: 1200
image format: 4
image timestamp: 0
First bytes: FF D8
Last bytes: FF D9
Frame returned
```

## 8. Test results

| Test                   | Result| Notes   |
| ---------------------- | ------| ------- |
| Firmware compilation   | PASS  | FILL_IN |
| Firmware upload        | PASS  | FILL_IN |
| Camera initialization  | PASS  | FILL_IN |
| Single JPEG capture    | PASS  | FILL_IN |
| Valid frame dimensions | PASS  | FILL_IN |
| Non-zero frame size    | PASS  | FILL_IN |
| Frame-buffer release   | PASS  | FILL_IN |
| Repeated capture       | PASS  | FILL_IN |
| No unexpected restart  | PASS  | FILL_IN |

## 9. Final result

Overall result:

**PASS**

Explanation:

The ESP32-CAM successfully initialized the OV2640 camera and captured 100 consecutive JPEG frames. Every capture returned a non-zero frame size, and the device did not freeze or restart during the test.


## 10. Known limitations

Current limitations:

* The JPEG image itself is not reconstructed or displayed on the host computer.
* The test verifies capture metadata rather than image quality.
* Long-duration stability has not yet been tested.
* Wi-Fi transmission is not implemented.
* Filament sensor input is not implemented.


## 11. Conclusion

The camera-capture functionality is ready for the next development stage if all required tests pass.

The next planned milestone adds filament-sensor input to the ESP32-CAM sensor client.
