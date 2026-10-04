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

### Image Quality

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

### JPEG Size

During the experiments, stabilized JPEG sizes were commonly around:

```text
~85–95 KB
```

The exact value depends on scene content, exposure and camera state.

Smaller JPEG files reduce:

- network traffic;
- memory usage;
- JPEG decoding workload.

---

## 160° Camera

### Image Quality

The main advantage of the 160° camera is the larger visible area.

However, for this application, the wider field of view introduced several disadvantages.

The printer occupies fewer pixels in the image, reducing the amount of useful detail available to the detection algorithms.

The wider lens also introduces stronger geometric distortion, especially toward the edges of the image.

During testing, the 160° camera also produced less consistent image quality. In some runs, the first images appeared relatively clear while later images became noticeably softer or more "muddy".

The exact optical cause was not investigated as part of this experiment. Possible contributors include automatic exposure/gain behaviour and characteristics of the camera optics.

For the fault-detection system, the additional field of view did not provide enough benefit to compensate for the reduction in useful image detail.

### JPEG Size

The 160° camera generally produced somewhat larger JPEG files, commonly around:

```text
~97–100 KB
```

under comparable settings.

This may be caused by the larger amount of scene information captured and differences in image noise or exposure behaviour.

---

## HTTP Transmission Observations

HTTP POST time showed considerable variation during the experiments.

Images of approximately the same size could require anywhere from a few hundred milliseconds to several seconds to complete transmission.

TCP packet captures showed cases where:

1. later TCP segments arrived at the server;
2. an earlier sequence range was missing;
3. the server continued acknowledging the missing sequence number;
4. the missing segment arrived significantly later;
5. transmission then continued normally.

Therefore, the largest POST-time outliers were not proportional to JPEG size.

The 160° camera initially appeared to show more transmission instability. However, later repetitions of the 120° experiment also showed similar latency spikes.

For this reason, the experiments do not prove that camera field of view directly affects Wi-Fi reliability.

The 120° camera generally produces somewhat smaller JPEG files, which reduces network load, but the observed multi-second transmission delays are treated as a separate networking issue.

HTTP POST time was therefore not used as the primary criterion for selecting the camera.

---

## Comparison

| Property | 120° | 160° |
|---|---|---|
| Printer image detail | Better | Lower |
| Geometric distortion | Lower | Higher |
| Printer size in image | Larger | Smaller |
| ArUco usability | Easier | More difficult |
| ROI definition | Easier | More distorted |
| Typical JPEG size | Smaller | Larger |
| Scene coverage | Lower | Higher |
| Image consistency | Better in testing | Less consistent |
| Network load | Slightly lower | Slightly higher |
| Overall integration complexity | Lower | Higher |

---

## Decision

The **120° camera was selected** as the baseline camera for the fault detector.

The main reasons are:

1. **Better useful image quality**

   The printer and its components occupy more pixels, providing more useful visual information to the detection algorithms.

2. **Lower geometric distortion**

   This simplifies ArUco detection, motion estimation and region-of-interest processing.

3. **Sufficient field of view**

   The 160° camera provides additional scene coverage, but the additional area is not required for the current printer-monitoring setup.

4. **Smaller JPEG files**

   The 120° configuration generally produces smaller images, reducing network and processing load.

5. **Simpler system integration**

   The images are easier to inspect, process and debug.

6. **Better practical behaviour during testing**

   Although both configurations experienced network latency outliers, the 120° camera was generally easier to work with and provided better image quality without any disadvantage significant enough to justify using the wider lens.

---

## Selected Baseline

```text
Camera FOV: 120°
Resolution: 1600 x 1200
Pixel format: JPEG
JPEG quality: 12
```

The resolution and JPEG quality values above are not final system parameters.

They are retained only as the baseline for the following experiments, where resolution, JPEG compression, exposure and gain will be evaluated independently.

---

## Conclusion

A wider field of view is not automatically better for the fault-detection system.

The goal is not to maximize the amount of scene visible to the camera, but to maximize the amount of useful visual information about the printer.

For the current camera position and Ender 3 V2 setup, the 120° camera provides sufficient coverage while preserving more image detail and introducing less geometric distortion.

Therefore:

> **120° FOV is selected for the remaining camera optimization experiments and for the current system design.**

The HTTP/TCP transmission instability discovered during these experiments will be investigated separately and should not be interpreted as a direct consequence of camera field of view.
