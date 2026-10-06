# Camera Exposure and Gain Optimization

## Objective

This experiment was originally created to find manual ESP32-CAM exposure and gain settings that could support two vision tasks at the same time:

1. reliable **spaghetti detection**;
2. reliable **ArUco detection while the printer toolhead is moving**.

The camera parameters had to be selected experimentally rather than arbitrarily because exposure time and gain directly affect both image brightness and motion blur.

The intended result was one camera configuration that preserved enough image quality for the spaghetti classifier while also keeping the moving ArUco marker sharp enough for printer-motion detection.

---

## Why This Optimization Was Needed

The fault detector uses the camera for more than one task.

The primary vision task is spaghetti detection. The system also used an ArUco marker attached to the printer toolhead to determine whether the printer was moving. This motion information is useful when evaluating filament-motion faults.

The problem is that the two tasks prefer different camera behavior.

A longer exposure produces a brighter image and can provide better visual information for dark or black spaghetti. However, when the toolhead moves quickly, the ArUco marker becomes motion-blurred and may no longer be detectable.

A shorter exposure reduces motion blur and can make the moving marker easier to detect, but it also darkens the scene. Compensating with high gain introduces noise and does not necessarily recover the information required by the spaghetti classifier.

Adding external illumination could reduce this conflict, but requiring the user to purchase and install additional lighting would increase the hardware and setup requirements of the project. One of the project goals is to keep the client practical and inexpensive, so additional lighting was not selected as a required solution.

---

## Test Setup

The experiment used the ESP32-CAM with the camera configuration selected in the previous optimization steps.

- Resolution: `1024 x 768` (`FRAMESIZE_XGA`)
- Pixel format: JPEG
- JPEG quality: `12`
- Frame buffer count: `1`
- Frame buffer location: PSRAM
- XCLK: `20 MHz`
- Automatic exposure: disabled during manual tests
- Automatic gain: disabled during manual tests
- Frames per tested configuration: `100`

The printer toolhead was moved during the test so that ArUco detection was evaluated under realistic motion rather than using a stationary marker.

For each frame the server recorded:

- frame acquisition time;
- HTTP POST time;
- JPEG size;
- JPEG decode time;
- spaghetti inference time;
- spaghetti confidence;
- ArUco processing time;
- whether the ArUco marker was detected.

The tested exposure/gain combinations were not a complete factorial grid. They were selected while searching for the useful operating region.

---

## Results

| Exposure value | Gain | ArUco detections | ArUco rate | Median spaghetti confidence | Frames with spaghetti confidence >= 0.5 | Mean JPEG size |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 4 | 0 / 100 | 0% | 0.084 | 0 / 100 | 45.7 KB |
| 20 | 3 | 0 / 100 | 0% | 0.118 | 0 / 100 | 25.6 KB |
| 20 | 6 | 17 / 100 | 17% | 0.093 | 0 / 100 | 47.7 KB |
| 25 | 4 | 71 / 100 | 71% | 0.124 | 0 / 100 | 46.6 KB |
| **50** | **4** | **87 / 100** | **87%** | **0.219** | **0 / 100** | **34.0 KB** |
| 50 | 8 | 76 / 100 | 76% | 0.091 | 0 / 100 | 54.1 KB |
| 100 | 4 | 5 / 100 | 5% | 0.239 | 4 / 100 | 42.5 KB |
| 200 | 3 | 3 / 100 | 3% | 0.163 | 1 / 100 | 32.0 KB |
| 300 | 2 | 2 / 100 | 2% | 0.105 | 0 / 100 | 30.8 KB |
| 400 | 1 | 2 / 100 | 2% | 0.184 | 12 / 100 | 28.3 KB |

The best tested configuration for the moving ArUco marker was:

```text
Exposure = 50
Gain = 4
ArUco detection = 87 / 100 frames
```

However, that configuration produced no frames with spaghetti confidence above `0.5`.

The fixed-gain comparison illustrates the conflict particularly clearly:

```text
Gain = 4

Exposure 12  -> ArUco  0%
Exposure 25  -> ArUco 71%
Exposure 50  -> ArUco 87%
Exposure 100 -> ArUco  5%
```

There is a useful exposure region around `50` for the moving marker. At lower values the scene becomes too poor for reliable marker detection, while at higher values motion blur rapidly becomes dominant.

Increasing gain was not a solution. At the same exposure value of `50`:

```text
Gain 4 -> ArUco 87%, median spaghetti confidence 0.219
Gain 8 -> ArUco 76%, median spaghetti confidence 0.091
```

Higher gain also increased the mean JPEG size from approximately `34 KB` to `54 KB`.

These results showed that continuing to optimize the camera primarily for moving ArUco detection would require compromising the more important spaghetti-detection task.

---

## Major Design Decision

The experiment caused a larger architectural change than originally expected.

The initial assumption was that exposure and gain should be optimized until both spaghetti detection and moving ArUco detection worked reliably from the same frames.

The results showed that this is not a good requirement for the project.

### Spaghetti detection has higher priority

Spaghetti detection is a primary fault-detection function of the system. Its image quality should therefore not be degraded in order to preserve a secondary source of printer-motion information.

The ArUco marker is only one method of answering a simpler question:

> Was the printer moving during the relevant time window?

That information can be obtained in other ways.

For printers with an accessible API or control interface, the server can query printer state directly.

For printers where this information is unavailable, the existing camera pipeline can estimate printer movement using pixel differences between recent frames.

The current intended hierarchy is therefore:

```text
Printer motion information
        |
        +-- Printer/API state, when available
        |
        +-- Frame-difference motion detection
        |
        +-- ArUco tracking as an optional method
```

ArUco is therefore no longer a requirement that determines the ESP32-CAM exposure and gain settings.

This allows the camera to be optimized around the primary visual fault-detection task instead.

---

## Why ArUco Is Not Being Removed Completely

The ArUco implementation will remain in the project.

It is still a useful printer-motion method when the marker is clearly visible, and the work already completed on it remains useful for testing and comparison.

The change is that the system must no longer depend on ArUco being detected continuously.

If ArUco is unavailable, printer-motion determination should continue through another method rather than forcing the camera into exposure settings that reduce spaghetti-detection reliability.

---

## Required Follow-Up: Validate Frame-Difference Motion Detection

This architectural decision depends on the frame-difference fallback being practical and reliable.

The frame-difference method therefore needs to be tested carefully under realistic printer operation.

The tests should evaluate at least:

- detection of real toolhead/bed movement;
- behavior during very slow movement;
- behavior when the printer is stationary;
- sensitivity to camera noise and exposure variation;
- sensitivity to changing illumination;
- false motion caused by moving filament or spaghetti;
- required number and spacing of historical frames;
- CPU usage;
- memory usage;
- processing latency;
- interaction with the existing spaghetti-inference workload.

The important question is not only whether frame difference can detect motion, but whether it can do so reliably without creating unacceptable computational load on the server.

---

## Contingency if Frame Difference Is Too Expensive or Unreliable

If frame-difference motion detection produces unacceptable computational cost or insufficient reliability, ArUco can be revisited.

However, the next attempt should **not** immediately change exposure or gain in a way that harms spaghetti detection.

Instead, the camera should remain configured for the spaghetti detector and the server should investigate whether the blurred marker can be recovered or detected computationally.

Possible experiments include:

- contrast normalization;
- gamma correction;
- CLAHE;
- adaptive threshold tuning;
- mild sharpening;
- selecting the sharpest image from a short frame history;
- ArUco detection over several recent frames rather than requiring every frame to succeed;
- motion-aware deblurring or deconvolution if simpler methods are insufficient.

This would move the additional complexity to the server rather than changing the camera settings or requiring the user to install additional illumination.

Computational deblurring should only be considered if the simpler approaches fail, because recovering motion-blurred marker information can be significantly more complex and less predictable than normal ArUco detection.

---

## Conclusion

The exposure/gain experiment did not produce a single camera configuration that satisfactorily served both moving-ArUco detection and spaghetti detection.

Instead, the experiment exposed an unnecessary coupling in the system architecture.

Optimizing the camera for the moving ArUco marker conflicts with the image requirements of the primary spaghetti detector. Because printer motion can be obtained through printer APIs or estimated from image differences, ArUco does not justify sacrificing spaghetti-detection quality or increasing the hardware requirements for the user.

Therefore:

- camera optimization will continue with **spaghetti detection as the primary objective**;
- ArUco will no longer determine exposure/gain selection;
- printer APIs should be used for motion information where available;
- frame-difference motion detection will be tested as the general visual fallback;
- ArUco remains an optional method;
- if frame difference proves computationally unsuitable, server-side processing of blurred ArUco images can be investigated while keeping spaghetti-optimal camera settings unchanged.

This result changes the direction of the issue from finding a compromise between two competing visual tasks to simplifying the architecture around the task that matters most.
