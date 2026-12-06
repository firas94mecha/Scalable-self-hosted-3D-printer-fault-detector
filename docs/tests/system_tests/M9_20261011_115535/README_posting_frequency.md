# Validate and Select Client Posting Frequency

## Objective

Determine the default ESP32-CAM frame posting interval for the final M9 client configuration.

The posting interval must be fast enough to support spaghetti detection, printer-motion detection using frame difference, filament fault processing, and timely ROS 2 fault handling, while avoiding unnecessary Wi-Fi traffic, ESP32 workload, HTTP request accumulation, server inference load, and logging/storage overhead.

Based on the previous M9 experiments, `3 s` was selected as the leading candidate and was validated using the complete ESP32-CAM → HTTP → ROS 2 pipeline.

---

## Final M9 Client Baseline

```text
Field of view: 120°
Resolution:    1024 x 768 (XGA)
JPEG quality:  12
Exposure:      Auto
Gain:          Auto
White balance: Auto
```

Illumination uses an LED strip mounted near the top of the printer, following the approximate bed contour. The camera is mounted on the printer door.

The tested posting interval was:

```cpp
constexpr uint32_t POST_EVERY_MS = 3000;
```

The client schedules frame capture approximately start-to-start rather than waiting three seconds after each HTTP request completes.

---

## Why 3 Seconds Was Selected as the Candidate

For spaghetti detection, a three-second interval gives:

```text
Maximum wait for next frame ≈ 3 s
Average wait ≈ 1.5 s
```

For printer-motion detection, the previous slow-motion experiment used `5 mm/s`. At a three-second interval, the toolhead can move about:

```text
5 mm/s × 3 s = 15 mm
```

between frames. The frame-difference experiment still showed a large separation between stationary and moving scenes.

Compared with a `1 s` interval, a `3 s` interval also reduces the number of captures, HTTP requests, server decodes, vision inferences, and ROS image messages by roughly a factor of three.

---

## Final Pipeline Test

The total ROS bag recording duration was approximately
56.1 minutes.

The interval between the first and last recorded image
messages was approximately 51.1 minutes (3067.726 seconds).

The ROS recording contained:

```text
970 image messages
970 filament telemetry messages
970 filament result messages
970 vision result messages
758 fault events
```

The one-to-one count across the four per-frame topics confirms that every recorded image had corresponding telemetry, filament-processing, and vision-processing output.

An intentional ESP32 reboot occurred during the test. It reset the client frame ID and created an approximately:

```text
162.107 s
```

gap. This was an intentional test action and is not considered a system failure.

---

## Posting Cadence Results

Measured inter-frame timing:

```text
Median: ≈ 3.000 s
P95:    ≈ 3.123 s
```

The overall mean was approximately:

```text
3.166 s
```

but this is distorted by the intentional restart gap.

The median and P95 therefore better represent normal operation.

### Result

The client maintained the intended three-second cadence closely during normal operation, with no evidence of systematic request accumulation.

---

## HTTP Results

The available packet capture covered:

```text
794 HTTP POST requests
794 HTTP 200 responses
```

Measured POST → HTTP 200 latency:

```text
Median: 107 ms
P95:    266 ms
Maximum: 4.623 s
```

The packet trace showed no detected:

- TCP retransmissions;
- duplicate ACK annotations;
- out-of-order annotations.

The ROS recording contains more frames than the packet capture because the packet capture did not cover the entire ROS recording period.

The maximum `4.623 s` HTTP transaction exceeded the nominal posting interval, but it was an isolated tail-latency event. Normal median and P95 latency remained far below `3 s`.

---

## Server Processing Results

### Vision processing

Measured image-to-vision-result latency:

```text
Minimum: 29.6 ms
Median:  43.5 ms
P95:     51.8 ms
Maximum: 55.1 ms
```

### Filament processing

Measured image/telemetry-to-filament-result latency:

```text
Median: 0.46 ms
P95:    0.62 ms
Maximum: 1.54 ms
```

Both processing stages remained far below the posting interval.

---

## Spaghetti Detection Check

Spaghetti was deliberately placed in front of the camera near the end of the experiment.

The strongest consecutive classifier outputs occurred on frames `787–791`:

```text
Frame 787: 0.528
Frame 788: 0.748
Frame 789: 0.731
Frame 790: 0.790
Frame 791: 0.831
```

This confirms that the vision pipeline remained operational and detected the introduced spaghetti condition during the long-duration test.

The spaghetti was placed after printing had ended, so this validates the vision path rather than a complete active-print spaghetti fault response.

---

## Filament and Fault-Manager Observations

`filament_stuck_detected` was observed during several intervals, including a long interval after printing had stopped.

This is expected because the final stuck fault requires both:

```text
filament is not moving
AND
printer is printing
```

The printer was not printing during the long idle-period stuck readings, so the final fault output correctly kept `stuck_detected = false`.

The final system test also exposed duplicate tangle fault events appearing in pairs separated by only tens of milliseconds. This is a separate ROS/fault-manager behavior and does not invalidate the posting-frequency result, but it should be investigated outside this issue.

---

## Posting-Frequency Decision

The selected default client posting interval is:

```text
3 seconds
```

or:

```cpp
constexpr uint32_t POST_EVERY_MS = 3000;
```

The final test demonstrated that:

- normal cadence remained close to `3 s`;
- HTTP latency was normally far below the interval;
- the captured network interval showed `794 / 794` successful HTTP transactions;
- all `970` recorded frames produced corresponding telemetry, filament, and vision results;
- server processing had substantial headroom;
- spaghetti inference remained operational;
- previous motion experiments showed that `3 s` provides sufficient frame separation even for a conservative `5 mm/s` motion case.

---

## Final M9 Client Configuration

```text
Camera FOV:             120°
Capture resolution:     1024 x 768
JPEG quality:           12
Exposure:               Auto
Gain:                   Auto
White balance:          Auto

Illumination:           distributed LED strip
Camera position:        printer door

Posting interval:       3000 ms

Motion detection:
MIN_PIXEL_VALUE_CHANGE  = 15
initial changed ratio   ≈ 0.25%
```

The frame-difference thresholds remain subject to broader real-print validation, but the posting interval itself is accepted as the default client cadence for the next project milestone.

---

## Acceptance Criteria

- [x] Select a candidate client posting interval.
- [x] Test it using the complete HTTP → ROS 2 pipeline.
- [x] Verify sustained multi-minute operation.
- [x] Measure actual inter-frame cadence.
- [x] Measure HTTP transaction latency.
- [x] Confirm successful HTTP responses in the captured network interval.
- [x] Measure vision-processing latency.
- [x] Measure filament-processing latency.
- [x] Verify one-to-one per-frame ROS processing.
- [x] Confirm spaghetti inference remains operational.
- [x] Confirm compatibility with frame-difference motion detection.
- [x] Select and document the final default posting interval.

---

## Conclusion

A `3 s` posting interval is accepted as the default ESP32-CAM client cadence.

It provides sufficient temporal resolution for the fault-detection tasks evaluated in M9 while leaving substantial processing headroom on the Ubuntu server and avoiding unnecessary frame/network load.

This completes the final client-performance selection required for M9.
