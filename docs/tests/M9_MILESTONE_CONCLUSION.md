# M9 — Camera, Illumination, and Client Optimization: Conclusion

M9 is complete.

The milestone replaced provisional camera/client settings with experimentally justified parameters and exposed several design assumptions that needed to change.

## Final Baseline

```text
Field of view:          120°
Capture resolution:     1024 x 768 (XGA)
JPEG quality:           12
Exposure:               Auto
Gain:                   Auto
White balance:          Auto

Camera position:        printer door
Illumination:           LED strip near the top of the printer,
                        distributed around the print-bed contour

Client POST interval:   3000 ms
```

Current frame-difference starting parameters are:

```text
MIN_PIXEL_VALUE_CHANGE = 15
changed-pixel threshold ≈ 0.25% of the XGA image
```

These motion thresholds remain provisional until broader real-print validation.

---

## Main M9 Findings

### Camera settings should prioritize spaghetti detection

Early experiments attempted to support both spaghetti classification and high-speed ArUco tracking with the same camera settings.

The experiments showed that short exposure helped the moving ArUco marker but reduced spaghetti visibility. Because spaghetti detection is the primary vision fault-detection task and printer motion can be obtained in other ways, ArUco was removed as a required MVP dependency.

Printer-motion information will instead use printer/API state where available and frame difference as the generic camera fallback.

### Illumination geometry mattered more than fixed ET/gain tuning

LEDs positioned close to the camera caused strong bed reflections and non-uniform contrast. Tilting the LEDs did not solve the problem.

The successful direction was physical separation between illumination and the camera optical axis.

The selected design uses a distributed LED strip near the top of the printer while the camera remains door-mounted.

With this illumination, automatic exposure and gain remained stable in the tested conditions, so dedicated fixed ET/gain optimization is not currently required.

### JPEG quality 12 was retained

JPEG-quality experiments showed that aggressive compression reduced confidence on difficult early-spaghetti cases.

`jpeg_quality = 12` was selected as the safer balance between image quality and transfer cost.

### Frame difference is a viable replacement for required ArUco tracking

The slow-motion validation used `5 mm/s` motion and a stationary sequence.

With:

```text
MIN_PIXEL_VALUE_CHANGE = 15
```

the observed changed-pixel ratios were:

```text
Stationary:
0.065% - 0.081%

Slow movement:
0.835% - 14.844%
```

No overlap was observed.

An initial changed-pixel threshold of approximately `0.25%` therefore leaves substantial margin between the tested stationary and moving distributions.

### A 3-second POST interval is sustainable

The final complete-pipeline test recorded approximately `51.1 minutes` of ROS data and `970` per-frame image/telemetry/filament/vision outputs.

Normal cadence remained close to the requested interval:

```text
Median ≈ 3.000 s
P95    ≈ 3.123 s
```

An intentional ESP32 restart produced one long gap and was not treated as a system failure.

The available packet capture contained:

```text
794 POST requests
794 HTTP 200 responses
```

with:

```text
Median POST -> 200 latency: 107 ms
P95:                       266 ms
Maximum:                    4.623 s
```

No retransmission, duplicate-ACK, or out-of-order annotations were detected in the capture.

Server processing remained well below the posting interval:

```text
Vision result latency:
Median 43.5 ms
P95    51.8 ms

Filament result latency:
Median 0.46 ms
P95    0.62 ms
```

---

## Architectural Outcome

M9 simplified the system architecture.

```text
ESP32-CAM
    |
    +-- stable, well-illuminated spaghetti image
    +-- filament telemetry
    +-- 3-second HTTP cadence
            |
            v
        Ubuntu / ROS 2
            |
            +-- spaghetti classifier
            +-- filament processing
            +-- printer-motion source
                    |
                    +-- printer API/state
                    +-- frame difference
```

The client is no longer optimized around every possible vision feature at once. Primary fault detection is prioritized, while secondary observability methods remain replaceable.

---

## Remaining Work After M9

M9 establishes the camera/client baseline; it does not claim every detector is fully production validated.

Remaining work includes:

- broader frame-difference validation during real print jobs;
- testing false motion from fans, filament, spaghetti, and scene changes;
- validating the selected optical configuration across additional real prints;
- investigating duplicate tangle fault events observed during the final system test.

These items can continue in later reliability/integration work without reopening the basic M9 camera/client selections unless new evidence shows the baseline is insufficient.

---

## Milestone Status

**M9: completed.**

The project now has an experimentally selected camera, illumination, compression, motion-detection, and client-transmission baseline suitable for continuing to the next milestone.
