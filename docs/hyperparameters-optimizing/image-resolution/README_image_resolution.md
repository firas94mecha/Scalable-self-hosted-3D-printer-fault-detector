# Camera Image Resolution Optimization

## Objective

This experiment evaluates the effect of ESP32-CAM capture resolution on the performance and resource requirements of the 3D-printer fault-detection system.

The goal is to select the **lowest practical camera resolution that preserves reliable spaghetti classification and ArUco detection while reducing image size, decoding cost, transmission cost, and overall system load**.

The spaghetti classifier is kept fixed and receives a `640 × 640` input for every camera-resolution condition. Therefore, this experiment evaluates **camera capture resolution**, not neural-network input resolution.

---

## System Context

The tested pipeline is:

```text
ESP32-CAM
    ↓
JPEG capture
    ↓
HTTP transmission
    ↓
Ubuntu server
    ↓
JPEG decode
    ↓
fixed classifier preprocessing
    ↓
YOLO26 classification at 640 × 640
    ↓
Spaghetti confidence

In parallel:

decoded frame
    ↓
ArUco detection
```

The same server-side software and model are used for every camera resolution.

---

## Resolutions Tested

| Camera mode | Resolution | Aspect ratio | Pixel count | Relative to VGA |
|---|---:|---:|---:|---:|
| UXGA | `1600 × 1200` | 4:3 | 1,920,000 | 6.25× |
| SXGA | `1280 × 1024` | 5:4 | 1,310,720 | 4.27× |
| XGA | `1024 × 768` | 4:3 | 786,432 | 2.56× |
| SVGA | `800 × 600` | 4:3 | 480,000 | 1.56× |
| VGA | `640 × 480` | 4:3 | 307,200 | 1.00× |

`1280 × 1024` is included as an additional supported camera mode, but because it uses a `5:4` aspect ratio it is not part of the cleanest 4:3-only comparison.

The primary 4:3 comparison is therefore:

```text
1600 × 1200
1024 × 768
800 × 600
640 × 480
```

---

## Controlled Static Scene

The first controlled experiment used the same static printer scene for every camera resolution.

The scene contained:

- a visible spaghetti fault;
- the printer head;
- an ArUco marker attached to the head;
- fixed camera position;
- fixed scene composition.

An example frame from the experiment is stored with the experiment results.

The purpose of this static test was to remove motion and scene changes so that the effect of image resolution could be observed more directly.

---

## Test Procedure

For each resolution:

1. Configure the ESP32-CAM to the target frame size.
2. Keep the physical scene unchanged.
3. Capture and transmit `100` consecutive frames.
4. Record:
   - frame acquisition time;
   - HTTP POST time;
   - JPEG size;
   - JPEG decode time;
   - spaghetti-detection processing time;
   - spaghetti confidence;
   - ArUco detection time;
   - whether the ArUco marker was detected.
5. Use the same fixed YOLO classifier configuration for all resolutions.

The first `10` frames of each run are excluded from the steady-state comparison because the beginning of each run contains startup/warm-up effects, especially the first model inference and early JPEG-size settling.

The steady-state statistics below therefore use frames `11–100` (`90` frames per resolution).

---

## Results

### Steady-State Summary

| Resolution | Median spaghetti confidence | Mean JPEG size | Mean acquisition time | Mean JPEG decode time | Mean spaghetti processing time | ArUco detection rate |
|---|---:|---:|---:|---:|---:|---:|
| `1600 × 1200` | 0.811 | 101.75 KB | 120.25 ms | 13.30 ms | 38.96 ms | 100% |
| `1280 × 1024` | 0.833 | 63.47 KB | 121.74 ms | 8.52 ms | 39.06 ms | 100% |
| `1024 × 768` | 0.802 | 37.95 KB | 118.58 ms | 4.89 ms | 27.97 ms | 100% |
| `800 × 600` | 0.908 | 26.21 KB | 59.63 ms | 3.08 ms | 24.26 ms | 27.8% |
| `640 × 480` | 0.908 | 17.03 KB | 59.23 ms | 1.96 ms | 26.49 ms | 2.2% |

### HTTP POST Timing

Network timings showed substantial variation, so the median is more useful than the mean for this first run.

| Resolution | Median POST time | p95 POST time |
|---|---:|---:|
| `1600 × 1200` | 419.5 ms | 828.7 ms |
| `1280 × 1024` | 332.7 ms | 935.9 ms |
| `1024 × 768` | 353.1 ms | 1243.9 ms |
| `800 × 600` | 299.6 ms | 1285.1 ms |
| `640 × 480` | 115.4 ms | 539.6 ms |

The POST results are noisy and should not yet be treated as a precise bandwidth benchmark. Multiple repeated runs are required before drawing a final networking conclusion.

---

## Spaghetti Classification Result

All tested resolutions produced spaghetti confidence above `0.5` for all steady-state frames in this static scene.

Therefore, with a `0.5` decision threshold:

```text
1600 × 1200 → detected
1280 × 1024 → detected
1024 × 768  → detected
800 × 600   → detected
640 × 480   → detected
```

This scene is therefore **not difficult enough to separate the tested resolutions by spaghetti-detection success**.

The lower-resolution modes produced higher median confidence in this particular scene:

```text
1600 × 1200 → 0.811
1024 × 768  → 0.802
800 × 600   → 0.908
640 × 480   → 0.908
```

This does not mean that VGA is more accurate.

Classifier confidence is not the same as classification accuracy, and this result currently applies only to one controlled static scene.

The important conclusion is:

> Increasing camera resolution did not improve spaghetti classification for this particular easy static fault scene.

Harder scenes are required before deciding which resolution is sufficient for spaghetti detection.

---

## ArUco Detection Result

ArUco detection showed a much stronger dependency on camera resolution.

```text
1600 × 1200 → 100%
1280 × 1024 → 100%
1024 × 768  → 100%
800 × 600   → 27.8%
640 × 480   → 2.2%
```

This is currently the clearest resolution-dependent result.

The ArUco marker occupies a relatively small region of the complete printer image. At the lower camera resolutions, the marker contains too few useful pixels for reliable detection.

Therefore:

- `640 × 480` is currently unsuitable for reliable ArUco-based printer-motion detection;
- `800 × 600` is also unreliable;
- `1024 × 768` is the lowest tested 4:3 resolution that maintained `100%` ArUco detection in this scene.

---

## Camera Acquisition Behavior

The acquisition measurements do not scale smoothly with pixel count.

Two approximate timing groups appeared:

```text
1600 × 1200 ≈ 120 ms
1280 × 1024 ≈ 122 ms
1024 × 768  ≈ 119 ms
```

and:

```text
800 × 600 ≈ 60 ms
640 × 480 ≈ 59 ms
```

This suggests that the camera operates in different internal timing regimes rather than acquisition time increasing proportionally with pixel count.

An important consequence is that reducing the resolution from `1600 × 1200` to `1024 × 768` greatly reduces data size and server processing cost, but does not meaningfully reduce frame-acquisition time.

Dropping to `800 × 600` approximately halves acquisition time, but ArUco reliability also collapses.

---

## Preliminary Comparison: 1024 × 768 vs 1600 × 1200

`1024 × 768` currently provides a particularly strong engineering trade-off.

Compared with `1600 × 1200`, it produced:

- approximately **62.7% smaller JPEGs**;
- approximately **63.2% lower JPEG decode time**;
- approximately **28.2% lower spaghetti-processing time**;
- approximately **60.0% lower ArUco-processing time**;
- the same `100%` ArUco detection rate in this scene;
- similar spaghetti confidence;
- almost identical frame-acquisition time.

Measured values:

| Metric | 1600×1200 | 1024×768 |
|---|---:|---:|
| Mean JPEG size | 101.75 KB | 37.95 KB |
| Mean acquisition time | 120.25 ms | 118.58 ms |
| Mean JPEG decode time | 13.30 ms | 4.89 ms |
| Mean spaghetti processing time | 38.96 ms | 27.97 ms |
| Mean ArUco processing time | 16.63 ms | 6.65 ms |
| ArUco detection rate | 100% | 100% |
| Median spaghetti confidence | 0.811 | 0.802 |

This makes `1024 × 768` the current leading candidate.

However, this is only a preliminary result from one controlled scene.

---

## Warm-Up Behavior

The first frame of each run showed much longer spaghetti-processing time than steady-state frames.

The first inference was approximately:

```text
~690–730 ms
```

while later frames were generally around:

```text
~24–40 ms
```

Startup inference should therefore be reported separately from steady-state processing performance.

The first frames also showed JPEG-size settling behavior.

For future runs, the experiment should include a fixed warm-up period before collecting the measurements used for comparison.

---

## Current Limitations

This first controlled experiment has several limitations.

### Single Scene

Only one static spaghetti scene was tested.

The current result cannot establish overall recall, precision, F1, or false-positive rate.

### Easy Spaghetti Example

The spaghetti fault is large enough to be detected at every tested resolution.

This means the scene does not stress the classifier sufficiently to determine the minimum useful camera resolution.

### Consecutive Frames Are Correlated

The `90` steady-state frames are repeated observations of nearly the same scene.

They are useful for measuring timing stability and detection consistency, but they should not be treated as `90` independent examples when estimating classifier accuracy.

The independent experimental unit should be the **scene**, not the individual frame.

### Network Variability

HTTP POST timing contains large outliers and does not decrease monotonically with JPEG size.

Multiple repeated transmission runs are required before drawing strong conclusions from POST timing.

### SXGA Aspect Ratio

`1280 × 1024` uses a `5:4` aspect ratio while the other tested resolutions use `4:3`.

It should therefore be treated as an additional supported mode rather than part of the strict 4:3 resolution comparison.

---

## Next Controlled Experiments

The next stage should keep the same physical setup but use several fault difficulties.

Recommended scene groups:

```text
Scene group A — OK / no spaghetti
Scene group B — very small early-stage spaghetti
Scene group C — small spaghetti
Scene group D — medium spaghetti
Scene group E — large spaghetti
Scene group F — partially occluded spaghetti
```

For each physical scene, capture the same state at:

```text
1600 × 1200
1024 × 768
800 × 600
640 × 480
```

The `1280 × 1024` mode may continue to be measured separately.

The most important next test is **small and early-stage spaghetti**, because that is where additional spatial resolution is most likely to provide useful classification information.

Normal `OK` scenes must also be included in order to measure false positives.

---

## Dynamic Experiment

Controlled static scenes should be complemented by a dynamic experiment using the real printer behavior.

The dynamic run should include:

```text
normal printing
    ↓
small spaghetti appears
    ↓
fault grows
    ↓
print head partially obscures fault
    ↓
fault becomes strongly visible
```

This test measures practical behavior under:

- print-head movement;
- changing spaghetti visibility;
- temporary occlusion;
- changing JPEG complexity;
- realistic network transmission;
- changing ArUco visibility.

The controlled experiment and dynamic experiment answer different questions:

> **Controlled test:** Does image resolution itself affect detection?

> **Dynamic test:** How does that resolution behave in the real system?

Both are required for the final camera-resolution decision.

---

## Preliminary Conclusion

The first controlled static experiment does **not** justify selecting the final camera resolution yet.

However, it provides two strong preliminary findings:

1. Spaghetti classification did not benefit from increased camera resolution for this particular static scene.
2. ArUco detection failed sharply below `1024 × 768`.

At this stage, `1024 × 768` is the strongest candidate because it retained reliable ArUco detection while substantially reducing JPEG size and server-side processing cost compared with `1600 × 1200`.

The next experiment should determine whether `1024 × 768` also preserves reliable detection of **small and difficult spaghetti faults**.

---

## Status

```text
[x] Define native camera resolutions
[x] Keep classifier input fixed at 640 × 640
[x] Run first controlled static spaghetti scene
[x] Measure JPEG size
[x] Measure acquisition time
[x] Measure HTTP POST time
[x] Measure JPEG decode time
[x] Measure spaghetti-processing time
[x] Measure ArUco-processing time
[x] Compare ArUco detection reliability
[x] Identify 1024 × 768 as preliminary leading candidate

[ ] Test OK scenes
[ ] Test very small spaghetti
[ ] Test small spaghetti
[ ] Test medium spaghetti
[ ] Test partially occluded spaghetti
[ ] Repeat controlled scenes
[ ] Run repeated transmission benchmarks
[ ] Run dynamic printer experiment for each candidate resolution
[ ] Calculate final Recall / Precision / F1 / FPR
[ ] Select final camera resolution
[ ] Document final engineering decision
```
