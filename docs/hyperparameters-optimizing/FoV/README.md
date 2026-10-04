# Camera Field of View Selection

## Objective

This experiment compares two camera configurations for the ESP32-CAM sensor client:

- 120° field of view
- 160° field of view

The goal was to select the camera that provides the best practical input for the fault-detection system while considering:

- image quality;
- printer visibility;
- spaghetti detection;
- ArUco marker detection;
- JPEG size;
- image acquisition time;
- processing time;
- HTTP transmission time;
- overall system stability.

The selected camera will be used as the baseline for the following camera-parameter experiments.

---

## Test Setup

Both cameras were tested using the same ESP32-CAM client and server pipeline.

Camera configuration:

- Resolution: `1600 x 1200` (`FRAMESIZE_UXGA`)
- Pixel format: JPEG
- JPEG quality: `12`
- Frame buffer count: `1`
- Frame buffer location: PSRAM
- XCLK: `20 MHz`

Frames were transmitted from the ESP32-CAM to the Ubuntu server using HTTP POST requests.

For each received frame, the experiment recorded:

- frame acquisition time;
- HTTP POST duration;
- JPEG size;
- JPEG decoding time;
- spaghetti detection time;
- spaghetti confidence;
- ArUco detection time;
- ArUco detection result.

TCP traffic was additionally inspected using `tcpdump` while investigating irregular HTTP transmission times.

---

## 120° Camera

### Image quality

The 120° camera produced a noticeably cleaner and sharper image of the printer.

The printer occupies a larger portion of the image, which gives more useful pixels to both the object detector and the ArUco-based motion detector.

The reduced distortion also makes the image easier to work with geometrically.

This is particularly useful for:

- defining regions of interest;
- locating the print area;
- detecting the ArUco marker;
- measuring marker displacement;
- debugging detections visually.

The 120° field of view is still wide enough to observe the required parts of the printer when the camera is positioned correctly.

### JPEG size

During the experiments, stabilized JPEG sizes were commonly around:

```text
~85–95 KB

