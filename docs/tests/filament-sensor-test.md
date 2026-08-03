# ESP32-CAM Camera Capture Test

## 1. Test objective

Verify that the sensor module connected to ESP32-CAM can:

* get data from filament run out sensor;
* get data from filament motion sensor;
* edit filament status variable based on sensors readings;
* not bother the frame acquiring process;

## 2. Related source code

Firmware:

`software/sensor-client/esp32-sensor-client/esp32-sensor-client.ino`

Related GitHub issue:

9, 10, 11

Milestone:

`M2 – ESP32-CAM Filament sensor input`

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
| Git commit tested        | 9df10ed                     |
| Test date                | 2026-08-03                  |

## 4. Sensor module configuration

| Setting            | Value                              |
| ------------------ | ---------------------------------- |
| Motion sensor      | tachometer                         |
| Runout sensor      | switch                             |
| supply voltage     | 3.3 v                              |
| Motion sensor pin  | IO13                               |
| Runout sensor pin  | IO14                               |

The firmware uses the AI Thinker ESP32-CAM pin configuration.

## 5. Preconditions

Before running the test:
0. wire up the sensors to the ESP32-CAM.
1. Connect the ESP32-CAM to the programming adapter.
2. Confirm that the correct serial port is selected.
3. Select the AI Thinker ESP32-CAM board in Arduino IDE.
4. Confirm that the firmware compiles successfully.
5. Upload the firmware to the device.
6. Open Serial Monitor at 115200 baud.
7. Reset the ESP32-CAM if necessary.

## 6. Test procedure



## 7. Observed serial output


```text
interrupt function time: 1
getting runout reading function time: 1
getting motion reading time: 1
filamet run-out sensor reading: 1 filamet motion sensor reading: 2
```

## 8. Test results

| Test                   | Result| 
| ---------------------- | ------| 
| Firmware compilation   | PASS  | 
| Firmware upload        | PASS  | 
| Sensor data reading    | PASS  | 
| Filament status editing| PASS  | 
| Compatible sensor camera work | PASS  | 
| No unexpected restart  | PASS  |

## 9. Final result

Overall result:

**PASS**

Explanation:

The ESP32-CAM successfully configured the filament sensor, edited filament state based on sensor readings and confirmed that the interrupt proceedure does not bother the frame acquiring process. The device did not freeze or restart during the test.


## 10. Known limitations

Current limitations:

* The JPEG image itself is not reconstructed or displayed on the host computer.
* The test verifies capture metadata rather than image quality.
* Long-duration stability has not yet been tested.
* Wi-Fi transmission is not implemented.


## 11. Conclusion

The sensor client functionality is ready for the next development stage.

The next planned milestone add WiFi connection to a server and transmits packets.
