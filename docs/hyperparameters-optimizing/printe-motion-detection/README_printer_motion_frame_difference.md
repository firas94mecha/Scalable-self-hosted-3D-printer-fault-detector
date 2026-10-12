# Validate Frame-Difference Printer Motion Detection

## Objective

Validate whole-image frame difference as a practical camera-based method for determining whether the printer is moving.

This issue follows the decision to remove ArUco tracking as a required motion-detection method. Previous camera experiments showed that the exposure settings needed for reliable moving-ArUco detection conflicted with the image conditions required for reliable spaghetti detection.

Because printer movement can be determined in other ways, the current architecture is:

```text
Printer motion
    |
    +-- Printer API/state, when available
    |
    +-- Frame-difference motion detection
    |
    +-- ArUco, optional/future method
```

The purpose of this issue is to determine experimentally whether frame difference is sufficiently reliable and computationally practical to serve as the general camera-based fallback.

---

## Current Camera and Illumination Configuration

The motion experiment uses the optical configuration selected during the illumination optimization issue.

### Camera

```text
Field of view: 120°
Resolution:    1024 x 768 (XGA)
JPEG quality:  12
Exposure:      Auto
Gain:          Auto
White balance: Auto
```

### Illumination

- LED strip mounted near the top of the printer;
- illumination follows the approximate contour of the print bed;
- camera mounted on the printer door;
- camera approximately level with the bed at its maximum Z position.

This configuration was selected because it gives substantially more uniform illumination and reduces strong bed reflections compared with LEDs mounted directly beside the camera.

---

## Auto Exposure / Gain Stability Check

Before optimizing frame-difference thresholds, the automatic camera controls were monitored while the printer head was moving.

For 100 captured frames, the camera reported:

```text
AEC       = 1247
GAIN_REG  = 0x0F
WB_CC     = 0x80
WB_CD     = 0x80
WB_CE     = 0x80
AEC_AUTO  = 1
AGC_AUTO  = 1
AWB_AUTO  = 1
```

The values remained unchanged across all 100 frames.

This indicates that, under the current controlled LED illumination, toolhead movement did not cause the automatic exposure, gain, or logged white-balance values to fluctuate during this test.

Therefore, auto exposure/gain were retained for the first frame-difference experiments rather than being disabled preemptively.

This decision should still be revalidated under additional stationary/moving transitions and different real printing conditions.

---

## Frame-Difference Method

Each image is converted to grayscale and compared with the previous frame.

```python
diff = cv2.absdiff(previous_frame, current_frame)
```

The detector uses two thresholds.

### 1. `MIN_PIXEL_VALUE_CHANGE`

A pixel is considered changed only when its grayscale intensity difference exceeds this value.

```python
changed_mask = diff > MIN_PIXEL_VALUE_CHANGE
```

This threshold suppresses normal variation caused by:

- sensor noise;
- JPEG compression;
- very small illumination fluctuations;
- other minor camera noise.

### 2. `MIN_CHANGED_PIXELS`

After insignificant pixel changes are removed, the number of remaining changed pixels is counted.

```python
changed_pixels = np.count_nonzero(changed_mask)
```

Printer motion is detected when enough pixels changed:

```python
printer_is_moving = changed_pixels > MIN_CHANGED_PIXELS
```

A changed-pixel ratio can also be used:

```python
changed_ratio = changed_pixels / total_pixels
```

Using a ratio makes the threshold easier to reuse if the image resolution changes later.

---

## Dataset

The experiment contains 500 sequential frames.

### Moving sequence

```text
Frames 1-464
```

The toolhead moved around the approximate perimeter of the bed.

The motion speed was:

```text
5 mm/s
```

This was intentionally selected as a conservative slow-motion case.

### Stationary sequence

```text
Frames 465-500
```

The printer scene remained stationary.

### Excluded transition

The comparison:

```text
464 -> 465
```

was excluded from moving/stationary threshold calculations because it crosses the transition between the two states.

---

## Initial Mean Absolute Frame Difference

Before selecting the two detector thresholds, consecutive frames were compared using the mean absolute grayscale pixel difference.

The stationary sequence was extremely stable.

### Stationary

```text
Mean absolute pixel difference ≈ 1.537
Observed range               ≈ 1.529 - 1.549
```

### Slow motion

The moving sequence showed substantially larger frame differences.

```text
Mean   ≈ 3.304
Median ≈ 3.053
Minimum ≈ 1.882
Maximum ≈ 9.025
```

The weakest moving comparison was still above the strongest stationary comparison in this dataset.

This confirmed that frame difference could distinguish the tested stationary and slow-moving states and justified proceeding to pixel-level threshold optimization.

---

## Selecting `MIN_PIXEL_VALUE_CHANGE`

Only the stationary frames were used to estimate the normal per-pixel variation.

A total of:

```text
27,525,120 pixel differences
```

were analyzed from consecutive stationary frames.

The stationary pixel-difference distribution was:

| Statistic | Pixel value difference |
|---|---:|
| Mean | 1.537 |
| Median | 1 |
| P95 | 5 |
| P99 | 8 |
| P99.5 | 10 |
| P99.9 | 15 |
| Maximum | 89 |

The maximum value was not used because rare JPEG/sensor outliers can be much larger than ordinary stationary noise.

The `99.9th` percentile was selected as the initial threshold:

```python
MIN_PIXEL_VALUE_CHANGE = 15
```

With the detector condition:

```python
changed_mask = diff > 15
```

a pixel must change by at least 16 grayscale intensity levels to be counted as changed.

This filters approximately 99.9% of the stationary per-pixel variation observed in this dataset.

---

## Selecting `MIN_CHANGED_PIXELS`

With:

```python
MIN_PIXEL_VALUE_CHANGE = 15
```

the number of changed pixels was calculated for every consecutive moving and stationary frame pair.

### Moving summary

```text
Comparisons: 463

Changed pixels:
Mean:   28,371.6
Median: 24,157
P05:    10,879.3
P95:    62,456
P99:    87,478.8
Minimum: 6,563
Maximum: 116,741

Changed ratio:
Mean:   3.608%
Median: 3.072%
Minimum: 0.835%
Maximum: 14.844%
```

### Stationary summary

```text
Comparisons: 35

Changed pixels:
Mean:   580.9
Median: 580
P05:    525.1
P95:    629.9
P99:    634.0
Minimum: 510
Maximum: 635

Changed ratio:
Mean:   0.074%
Median: 0.074%
Minimum: 0.065%
Maximum: 0.081%
```

---

## Separation

The tested stationary and moving distributions did not overlap.

```text
Maximum stationary changed pixels = 635
Minimum moving changed pixels      = 6563
```

This produces a large separation:

```text
stationary
510 -------- 635

                 large gap

                         6563 ---------------------- 116741
                         moving
```

The weakest tested slow movement still produced more than 10 times the maximum stationary changed-pixel ratio:

```text
maximum stationary ratio = 0.081%
minimum moving ratio      = 0.835%
```

---

## Selected Initial Thresholds

The arithmetic midpoint between the stationary maximum and moving minimum is approximately:

```text
3599 changed pixels
```

However, the midpoint is not required.

A lower provisional threshold was selected to maintain good margin from both distributions while remaining sensitive to motion that may be weaker than the current 5 mm/s perimeter test.

The current candidate values are:

```python
MIN_PIXEL_VALUE_CHANGE = 15
MIN_CHANGED_PIXELS = 2000
```

For XGA:

```text
1024 x 768 = 786,432 pixels
```

`2000` changed pixels corresponds to approximately:

```text
0.254% of the image
```

The equivalent ratio-based threshold is therefore approximately:

```python
MIN_CHANGED_RATIO = 0.0025
```

or:

```text
0.25%
```

The ratio form is preferred for a future resolution-independent implementation.

---

## Current Detector

A simplified implementation is:

```python
MIN_PIXEL_VALUE_CHANGE = 15
MIN_CHANGED_RATIO = 0.0025

diff = cv2.absdiff(previous_frame, current_frame)

changed_mask = diff > MIN_PIXEL_VALUE_CHANGE

changed_pixels = np.count_nonzero(changed_mask)

changed_ratio = changed_pixels / diff.size

printer_is_moving = changed_ratio > MIN_CHANGED_RATIO
```

For the current XGA input, this is approximately equivalent to:

```python
MIN_CHANGED_PIXELS = 2000
```

---

## Interpretation

The first validation result is very promising.

Under the current camera and illumination configuration:

- stationary images are highly stable;
- auto exposure/gain did not visibly fluctuate during the tested moving sequence;
- the stationary changed-pixel distribution is compact;
- even the slow `5 mm/s` movement produced a large increase in changed pixels;
- there was no overlap between stationary and moving samples.

This suggests that whole-image frame difference can potentially replace ArUco as the general camera-based motion detector without changing camera settings away from those required by spaghetti detection.

---

## Important Limitation

The current values are **provisional**, not final production thresholds.

They were derived from:

- one printer;
- one camera position;
- one illumination configuration;
- one slow perimeter-motion sequence;
- one stationary sequence;
- one controlled environment.

The detector must still be tested under more realistic operating conditions before the thresholds are finalized.

---

## Required Follow-Up Validation

The detector should be tested with:

- longer stationary periods;
- stationary printer with the toolhead at different positions;
- `5 mm/s` slow motion;
- realistic slow extrusion moves;
- normal printing speeds;
- fast travel moves;
- direction changes and acceleration/deceleration;
- toolhead stopped while fans are running;
- moving filament;
- moving spaghetti;
- changing print geometry;
- different bed/toolhead positions;
- stationary -> moving -> stationary transitions;
- realistic complete print jobs.

False positives and false negatives should be recorded.

Particular attention should be given to the weakest real printer motion rather than only fast travel.

---

## Computational Performance

The final implementation should also record:

- frame-difference processing time;
- CPU usage;
- memory usage;
- interaction with spaghetti inference;
- end-to-end motion decision latency.

If whole-image frame difference produces unacceptable computational load, the implementation can be optimized using:

- reduced-resolution motion frames;
- ROI processing;
- frame spacing;
- early exit logic;
- alternative motion representations.

ArUco should only be reconsidered if frame-difference reliability or computational cost becomes unacceptable.

---

## Acceptance Criteria

- [x] Collect a known slow-motion sequence.
- [x] Collect a known stationary sequence.
- [x] Measure mean absolute frame difference.
- [x] Measure stationary per-pixel variation.
- [x] Select an initial `MIN_PIXEL_VALUE_CHANGE`.
- [x] Measure changed-pixel counts for moving frames.
- [x] Measure changed-pixel counts for stationary frames.
- [x] Confirm moving/stationary separation in the initial dataset.
- [x] Select an initial `MIN_CHANGED_PIXELS` / changed-ratio threshold.
- [ ] Validate longer stationary operation.
- [ ] Validate stationary -> moving -> stationary transitions.
- [ ] Validate actual print motion at realistic speeds.
- [ ] Validate possible false-motion sources.
- [ ] Measure false-positive rate.
- [ ] Measure false-negative rate.
- [ ] Measure processing time and server load.
- [ ] Confirm compatibility with simultaneous spaghetti inference.
- [ ] Finalize production thresholds.

---

## Current Result

The current experimental thresholds are:

```text
MIN_PIXEL_VALUE_CHANGE = 15

MIN_CHANGED_PIXELS = 2000

Equivalent XGA changed ratio ≈ 0.25%
```

Initial results show a strong separation between stationary and slow-motion scenes:

```text
Stationary changed ratio:
0.065% - 0.081%

5 mm/s moving changed ratio:
0.835% - 14.844%
```

No overlap was observed in the initial dataset.

Frame-difference printer-motion detection is therefore considered technically promising and will proceed to broader real-world validation before the thresholds are finalized.
