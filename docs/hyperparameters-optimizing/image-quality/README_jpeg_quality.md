# JPEG Quality Optimization

## Objective

This experiment evaluates the effect of ESP32-CAM JPEG compression quality on the 3D-printer fault-detection pipeline.

The goal is to select a JPEG quality setting that:

- preserves reliable spaghetti classification;
- preserves reliable ArUco marker detection;
- avoids unnecessary JPEG size;
- reduces network-transfer cost where possible;
- does not introduce camera-capture instability.

The selected setting will be used as the baseline JPEG configuration for later camera-parameter experiments.

---

## Important ESP32-CAM JPEG Quality Behavior

The ESP32 camera uses an inverse JPEG-quality scale:

```text
lower jpeg_quality value
        ↓
higher visual JPEG quality
        ↓
less compression
        ↓
larger JPEG
```

and:

```text
higher jpeg_quality value
        ↓
lower visual JPEG quality
        ↓
more compression
        ↓
smaller JPEG
```

Therefore:

```text
jpeg_quality = 3
```

produces a higher-quality and larger JPEG than:

```text
jpeg_quality = 23
```

---

## Fixed Experiment Configuration

The JPEG-quality experiment was performed after the camera-resolution experiment.

The fixed camera resolution was:

```text
1024 × 768
```

The spaghetti classifier remained unchanged and continued to use a fixed:

```text
640 × 640
```

input.

The following were kept unchanged between JPEG-quality runs:

- ESP32-CAM hardware;
- camera position;
- printer position;
- camera resolution;
- lighting;
- scene composition;
- YOLO classifier;
- classifier preprocessing;
- classification threshold;
- ArUco detector;
- server hardware;
- software environment;
- HTTP pipeline.

Only:

```text
jpeg_quality
```

was intentionally changed.

---

## Metrics

The following values were recorded:

- frame acquisition time;
- HTTP POST time;
- JPEG size;
- JPEG decode time;
- spaghetti-detection processing time;
- spaghetti confidence;
- ArUco detection time;
- ArUco detection success.

Spaghetti was considered detected when:

```text
spaghetti_confidence >= 0.5
```

For steady-state analysis, frames `11–100` were used.

The first frames were excluded because repeated experiments showed startup behavior such as:

- unusually slow first inference;
- JPEG-size settling;
- abnormal first HTTP request latency.

---

# 1. Camera Reliability Boundary

The first finding was that the highest JPEG-fidelity settings were not usable.

Tested:

```text
jpeg_quality = 0
jpeg_quality = 1
jpeg_quality = 2
```

At these settings, the ESP32-CAM repeatedly failed to capture frames reliably.

Therefore:

```text
q = 0–2
```

were rejected on camera-reliability grounds before performance comparison.

The first setting that could be measured successfully was:

```text
jpeg_quality = 3
```

This establishes a practical high-quality boundary for the tested camera configuration.

---

# 2. Initial Static Spaghetti Scene

The first controlled scene contained clearly visible spaghetti and an ArUco marker.

The tested values were:

```text
3
6
12
23
```

### Steady-State Results

| JPEG quality | Median spaghetti confidence | Mean JPEG size | Mean capture time | Median POST time | Mean decode time | Mean spaghetti processing | ArUco detection |
|---:|---:|---:|---:|---:|---:|---:|---:|
| `3` | 0.943 | 139.6 KB | 121.4 ms | 516.5 ms | 7.31 ms | 31.16 ms | 100% |
| `6` | 0.700 | 71.0 KB | 121.0 ms | 243.8 ms | 6.28 ms | 30.10 ms | 100% |
| `12` | 0.802 | 37.9 KB | 118.6 ms | 353.1 ms* | 4.89 ms | 27.97 ms | 100% |
| `23` | 0.703 | 23.1 KB | 123.6 ms | 127.9 ms | 4.72 ms | 27.79 ms | 100% |

`*` HTTP timing showed significant Wi-Fi variability and should not be interpreted as perfectly proportional to JPEG size.

### Result

All tested measurable settings successfully detected the visible spaghetti.

The important differences were therefore system cost rather than detection success.

JPEG size decreased strongly as compression increased:

```text
q=3  → ~139.6 KB
q=6  → ~71.0 KB
q=12 → ~37.9 KB
q=23 → ~23.1 KB
```

The scene was too easy to determine the minimum image quality required for spaghetti detection.

A harder early-fault scene was therefore required.

---

# 3. Early-Spaghetti Test

A smaller and earlier spaghetti fault was used to make classification more sensitive to JPEG degradation.

The tested values were:

```text
3
12
23
33
```

### Steady-State Results

| JPEG quality | Median spaghetti confidence | Minimum confidence | Frames ≥ 0.5 | Mean JPEG size | Mean decode time | ArUco detection |
|---:|---:|---:|---:|---:|---:|---:|
| `3` | 0.673 | 0.459 | 98.9% | 134.4 KB | 7.17 ms | 100% |
| `12` | 0.756 | 0.554 | 100% | 35.0 KB | 4.92 ms | 100% |
| `23` | 0.710 | 0.587 | 100% | 23.2 KB | 4.37 ms | 100% |
| `33` | 0.499 | 0.292 | 50.0% | 21.2 KB | 4.16 ms | 100% |

### Main Finding

`jpeg_quality=33` crossed the useful compression boundary.

Compared with `q=23`:

```text
q=23 → ~23.2 KB
q=33 → ~21.2 KB
```

the JPEG became only about `2 KB` smaller, while early-spaghetti detection fell from:

```text
100%
```

to:

```text
50%
```

at the `0.5` threshold.

Therefore:

```text
jpeg_quality = 33
```

was rejected.

This identified a clear point of diminishing returns:

> Increasing compression beyond approximately `q=23` saved very little data but caused a major loss of early-fault classification performance.

---

# 4. Very-Early-Spaghetti Test

The final comparison focused on a very early and difficult spaghetti fault.

At this stage, the practical choice had narrowed to:

```text
q=12
vs
q=23
```

Both settings were tested on the same type of very-early-spaghetti scene.

---

## `jpeg_quality = 23`

Using steady-state frames `11–100`:

| Metric | Result |
|---|---:|
| Mean spaghetti confidence | 0.643 |
| Median spaghetti confidence | 0.645 |
| Minimum confidence | 0.528 |
| 5th percentile | 0.552 |
| Frames ≥ 0.5 | 90 / 90 |
| Frames ≥ 0.6 | 67 / 90 |
| Mean JPEG size | 22.92 KB |
| Mean acquisition time | 117.8 ms |
| Median POST time | 143.6 ms |
| Mean JPEG decode time | 4.32 ms |
| Mean spaghetti processing time | 27.91 ms |
| ArUco detection | 100% |

### Interpretation

`q=23` still detected the very early spaghetti in every steady-state frame at the `0.5` threshold.

However, the confidence margin became small.

The minimum confidence was only:

```text
0.528
```

and the 5th percentile was:

```text
0.552
```

This means the model was operating relatively close to the classification boundary.

---

## `jpeg_quality = 12`

Using steady-state frames `11–100`:

| Metric | Result |
|---|---:|
| Mean spaghetti confidence | 0.718 |
| Median spaghetti confidence | 0.730 |
| Minimum confidence | 0.607 |
| 5th percentile | 0.633 |
| Frames ≥ 0.5 | 90 / 90 |
| Frames ≥ 0.6 | 90 / 90 |
| Mean JPEG size | 34.33 KB |
| Median POST time | 169.2 ms |
| Mean JPEG decode time | 4.97 ms |
| Mean spaghetti processing time | 28.27 ms |
| ArUco detection | 97.8% |

### Interpretation

`q=12` produced a substantially larger safety margin for very-early spaghetti.

Comparison:

```text
                q=12        q=23

median          0.730       0.645
minimum         0.607       0.528
5th percentile  0.633       0.552
```

At a `0.6` confidence level:

```text
q=12 → 90 / 90 frames
q=23 → 67 / 90 frames
```

Both settings achieved 100% detection at the actual `0.5` decision threshold, but `q=12` remained much farther from the failure boundary.

---

# 5. JPEG Size Trade-Off

The main cost of choosing `q=12` over `q=23` is larger JPEG size.

For the very-early-spaghetti scene:

```text
q=12 → 34.33 KB
q=23 → 22.92 KB
```

`q=23` therefore reduces JPEG size by approximately:

```text
33%
```

relative to `q=12`.

The absolute difference is approximately:

```text
11.4 KB/frame
```

This reduction is useful, especially for a future multi-client server, but it must be weighed against the reduced spaghetti-confidence margin.

---

# 6. Processing-Time Trade-Off

The processing-time benefit of `q=23` over `q=12` was small.

JPEG decoding:

```text
q=12 → 4.97 ms
q=23 → 4.32 ms
```

Difference:

```text
~0.65 ms
```

Spaghetti processing:

```text
q=12 → 28.27 ms
q=23 → 27.91 ms
```

Difference:

```text
~0.36 ms
```

Therefore, the major advantage of `q=23` is smaller network payload, not significantly lower server inference cost.

---

# 7. ArUco Result

ArUco detection remained robust across the usable JPEG-quality range.

In the initial and early-spaghetti scenes:

```text
q=3  → 100%
q=6  → 100%
q=12 → 100%
q=23 → 100%
q=33 → 100%
```

In the final very-early `q=12` run, two marker detections were missed:

```text
88 / 90 = 97.8%
```

while the corresponding `q=23` run achieved:

```text
90 / 90 = 100%
```

Because greater JPEG fidelity would not normally be expected to make the marker inherently harder to detect, two misses in one run are not treated as evidence that `q=12` is worse for ArUco.

No systematic JPEG-quality limitation of ArUco detection was observed at the selected `1024 × 768` camera resolution.

---

# 8. Overall Quality Regions

The experiment identified four practical regions.

## Unusable High-Fidelity Region

```text
q=0–2
```

Result:

- frame capture unreliable;
- cannot be used for the production pipeline.

---

## Excessive High-Fidelity Region

```text
q=3
```

Result:

- very large JPEGs;
- no consistent classifier advantage;
- significantly higher network and decode cost;
- unnecessary for the fault-detection task.

---

## Useful Operating Region

```text
q=12
q=23
```

Both settings:

- detect visible spaghetti;
- detect early spaghetti;
- detect very early spaghetti at the `0.5` threshold;
- preserve reliable ArUco detection.

Difference:

- `q=12` provides stronger classification margin;
- `q=23` provides smaller JPEG files.

---

## Over-Compressed Region

```text
q=33
```

Result:

- only slightly smaller JPEGs than `q=23`;
- major loss of early-spaghetti classification performance;
- rejected.

---

# Selected JPEG Quality

The selected value is:

```text
jpeg_quality = 12
```

## Rationale

`q=12` was selected because it provides the best safety margin for the most difficult tested spaghetti condition.

On the very-early-spaghetti scene:

```text
q=12 median confidence = 0.730
q=23 median confidence = 0.645
```

and:

```text
q=12 minimum confidence = 0.607
q=23 minimum confidence = 0.528
```

Although `q=23` reduces JPEG size by approximately one third, its predictions moved significantly closer to the `0.5` detection threshold.

The additional approximately `11.4 KB/frame` required by `q=12` is considered acceptable because:

- server-side processing cost changes very little;
- camera acquisition time is not meaningfully improved by stronger compression;
- very-early fault detection is more important than minimizing each frame by another ~11 KB;
- the future system should retain margin for worse real-world conditions such as:
  - partial occlusion;
  - changing lighting;
  - different filament colors;
  - motion blur;
  - camera noise;
  - different print geometries.

The final engineering trade-off is therefore:

```text
jpeg_quality = 12

slightly larger JPEG
+
stronger very-early-spaghetti confidence
+
comfortable distance from classification threshold
+
reliable camera capture
+
reliable ArUco detection
```

---

# Final Conclusion

The experiment showed that JPEG quality cannot be selected only by maximizing visual fidelity or minimizing JPEG size.

The practical operating range was bounded on both sides:

```text
q <= 2
→ camera capture becomes unreliable

q >= 33
→ early-spaghetti classification becomes unreliable
```

Within the useful region, `q=23` was the most bandwidth-efficient setting, but `q=12` provided substantially greater classification margin for very early spaghetti while adding only a modest server-processing penalty.

Therefore:

> **`jpeg_quality = 12` was selected as the baseline JPEG setting for the 3D-printer fault-detection pipeline.**

---

## Acceptance Criteria

- [x] Test multiple JPEG quality settings under the same controlled conditions.
- [x] Compare spaghetti detection results.
- [x] Compare ArUco detection results.
- [x] Record resulting JPEG sizes.
- [x] Measure and compare processing time.
- [x] Measure and compare image-transfer time.
- [x] Identify camera-capture failure at excessively high JPEG fidelity.
- [x] Identify classifier degradation under excessive compression.
- [x] Test difficult early and very-early spaghetti scenes.
- [x] Select the preferred JPEG quality setting.
- [x] Document the results and rationale.

---

## Status

**M9 — JPEG Quality Optimization: COMPLETE**

Selected configuration:

```cpp
config.jpeg_quality = 12;
```
