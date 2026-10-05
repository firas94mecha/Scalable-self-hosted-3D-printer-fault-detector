# Camera Image Resolution Optimization

## Objective

This experiment evaluates the effect of **ESP32-CAM capture resolution** on the performance and resource requirements of the 3D-printer fault-detection system.

The goal is to select the **lowest practical camera resolution that preserves sufficient spaghetti-detection performance while reducing capture, JPEG, transmission, and end-to-end processing costs**.

The camera resolutions under comparison are:

- `1600 × 1200`
- `1200 × 900`
- `640 × 480`

All camera images use a `4:3` aspect ratio.

The spaghetti classifier itself remains unchanged and receives a fixed:

```text
640 × 640
```

input for all three camera-resolution conditions.

Therefore, this experiment evaluates **camera capture resolution**, not YOLO model-input resolution.

The selected camera resolution will become the baseline for the following M9 camera-parameter experiments.

---

## System Context

The fault detector uses the following architecture:

```text
ESP32-CAM
    │
    │ JPEG over HTTP
    ▼
Ubuntu 24.04 Server
    │
    ├── ROS 2 Jazzy
    ├── Spaghetti classifier
    ├── Filament fault detection
    └── Printer motion detection
```

The ESP32-CAM is responsible for:

- capturing camera frames;
- reading filament sensors;
- JPEG encoding;
- transmitting frames and telemetry to the server.

The server performs the computationally expensive processing, including spaghetti classification.

The long-term architecture is intended to support multiple printers from one server.

Camera resolution therefore affects:

- camera acquisition time;
- JPEG size;
- HTTP transmission time;
- network bandwidth;
- JPEG decoding and preprocessing cost;
- end-to-end frame latency;
- system stability;
- maximum practical number of connected clients.

Because the classifier always receives `640 × 640`, model inference cost is expected to remain approximately constant between the three camera-resolution conditions.

---

## Research Question

The main research question is:

> Does capturing an image at a higher ESP32-CAM resolution improve spaghetti-detection performance enough to justify the additional capture, JPEG, and transmission cost when the classifier itself always receives a 640 × 640 input?

The experiment is therefore concerned with this pipeline:

```text
camera resolution
       ↓
captured visual information
       ↓
JPEG size and transmission
       ↓
fixed preprocessing
       ↓
640 × 640 classifier input
       ↓
spaghetti classification
```

The objective is not simply to select the camera resolution with the highest classification score.

The preferred resolution should provide the best engineering trade-off between:

```text
Detection performance
        ↕
Capture cost
        ↕
Transmission cost
        ↕
End-to-end latency
        ↕
Server scalability
```

---

## Resolutions Under Test

| Configuration | Camera Resolution | Pixel Count | Relative Pixel Count |
|---|---:|---:|---:|
| Low | `640 × 480` | 307,200 | `1.00×` |
| Medium | `1200 × 900` | 1,080,000 | `3.52×` |
| High | `1600 × 1200` | 1,920,000 | `6.25×` |

The `1600 × 1200` camera frame contains approximately **6.25 times as many pixels** as the `640 × 480` frame.

However, all three frames are eventually converted into the same `640 × 640` classifier input.

The experiment therefore tests whether the additional information available during high-resolution capture survives preprocessing sufficiently to improve classification.

---

## Spaghetti Detection Model

The experiment uses an existing Ultralytics YOLO26 classification model.

Base model:

```text
yolo26n-cls.pt
```

Classification classes:

```text
Spaghetti
OK
```

The model is trained using square classification images and operates with:

```text
imgsz = 640
```

The model architecture, weights, confidence threshold, and inference configuration must remain unchanged throughout the camera-resolution experiment.

The camera resolution is the independent variable.

---

## Fixed Classifier Input

The three camera-resolution conditions follow the same general pipeline:

```text
1600 × 1200 camera frame
        ↓
fixed preprocessing
        ↓
640 × 640 classifier input
        ↓
YOLO26n-cls
```

```text
1200 × 900 camera frame
        ↓
fixed preprocessing
        ↓
640 × 640 classifier input
        ↓
YOLO26n-cls
```

```text
640 × 480 camera frame
        ↓
fixed preprocessing
        ↓
640 × 640 classifier input
        ↓
YOLO26n-cls
```

The preprocessing policy must remain identical between experiment conditions.

---

## Preprocessing Control

The camera frames use a `4:3` aspect ratio, while the classifier expects a square `640 × 640` input.

Therefore, the conversion from:

```text
4:3 camera image
```

to:

```text
640 × 640 classifier input
```

must be explicitly defined and kept constant.

Possible preprocessing operations include:

- resize;
- crop;
- padding;
- letterboxing.

The experiment must not use a different preprocessing strategy for different camera resolutions.

For example:

```text
1600 × 1200
1200 × 900
640 × 480
```

must all pass through the same logical preprocessing procedure before classification.

The exact preprocessing used by the deployed classifier should be documented before running the final experiment.

This is important because preprocessing can itself affect:

- visible field of view;
- object scale;
- fine-detail preservation;
- geometric distortion;
- spaghetti visibility.

---

## What This Experiment Measures

This experiment answers:

> Which ESP32-CAM capture resolution provides the best end-to-end fault-detection performance when using the current fixed 640 × 640 spaghetti classifier?

It does **not** answer:

> Which neural-network input resolution is best?

A separate future experiment would be required to compare models trained and evaluated directly at different neural-network input resolutions.

For example:

```text
640 × 480 model input
vs
1200 × 900 model input
vs
1600 × 1200 model input
```

That is outside the scope of the current experiment.

---

## Experimental Principle

Only **camera capture resolution** should intentionally change between runs.

The following should remain constant:

- ESP32-CAM module;
- camera lens;
- camera position;
- printer position;
- test scenes;
- lighting conditions where practical;
- JPEG quality;
- HTTP implementation;
- transmission environment;
- YOLO model;
- model weights;
- model input size;
- preprocessing policy;
- classification threshold;
- server hardware;
- software environment;
- measurement procedure.

This allows observed differences to be attributed primarily to camera resolution.

---

## Test Scene Control

The strongest comparison uses the same physical scenes at all three camera resolutions.

Conceptually:

```text
same printer scene
       │
       ├── capture at 1600 × 1200
       ├── capture at 1200 × 900
       └── capture at 640 × 480
```

The scene should remain as unchanged as practical between captures.

Important scene variables include:

- printer geometry;
- print state;
- spaghetti structure;
- extruder position;
- lighting;
- camera position;
- background;
- filament color.

The experiment should include both:

```text
Spaghetti
```

and:

```text
OK
```

scenes.

Repeated or near-identical frames should not be treated as independent test examples when calculating statistical results.

---

## Camera Resolution Versus Artificial Downsampling

Two related experiments are possible.

### Native Camera Resolution Test

The ESP32-CAM captures frames directly at each tested resolution.

```text
ESP32-CAM
├── 1600 × 1200
├── 1200 × 900
└── 640 × 480
```

This is the primary experiment because it measures the actual deployment configuration.

It includes differences in:

- sensor output;
- camera processing;
- JPEG generation;
- JPEG size;
- capture time;
- transmission time;
- final classifier performance.

The exact resolutions supported by the ESP32-CAM camera configuration must be verified.

If one tested resolution is produced by software resizing rather than native camera capture, this must be documented.

---

### Controlled Downsampling Test

A secondary experiment may use one high-resolution source frame and generate lower-resolution versions:

```text
1600 × 1200 source
        │
        ├── 1600 × 1200
        ├── 1200 × 900
        └── 640 × 480
```

This removes differences caused by taking three separate photographs and isolates the effect of spatial information loss.

This can be useful as a controlled supporting experiment but does not fully reproduce the ESP32-CAM's native capture behavior.

---

## Detection Metrics

Spaghetti is treated as the positive class.

Record:

- `TP` — spaghetti correctly classified as Spaghetti;
- `FN` — spaghetti classified as OK;
- `FP` — normal print classified as Spaghetti;
- `TN` — normal print correctly classified as OK.

### Recall

```text
Recall = TP / (TP + FN)
```

Recall measures how many real spaghetti faults are detected.

A false negative means the system failed to identify an actual printing fault.

---

### Precision

```text
Precision = TP / (TP + FP)
```

Precision measures how often a spaghetti alarm corresponds to an actual spaghetti fault.

---

### F1 Score

```text
F1 = 2 × Precision × Recall / (Precision + Recall)
```

F1 combines precision and recall.

---

### False-Positive Rate

```text
FPR = FP / (FP + TN)
```

False-positive rate is especially important for the deployed fault detector.

A system that frequently stops healthy prints is not useful even if its spaghetti recall is high.

---

## Camera and Transmission Metrics

### JPEG Size

For every resolution record:

- mean JPEG size;
- median JPEG size;
- minimum JPEG size;
- maximum JPEG size;
- preferably `p95`.

JPEG quality must remain fixed.

---

### Frame Acquisition Time

Record:

- camera frame acquisition time;
- JPEG generation time if separately measurable;
- failed captures;
- camera instability.

Higher image resolutions may increase ESP32-side latency even before transmission begins.

---

### HTTP Transmission

Record:

- ESP32 POST duration;
- server receive timing where available;
- failed requests;
- retries;
- connection instability.

The same network environment should be used wherever practical.

---

## Server-Side Processing Metrics

### JPEG Decode Time

Measure the time required for the server to convert the received JPEG into an image usable by the classifier.

Higher camera resolutions may require more decoding and preprocessing work even though the final model input remains `640 × 640`.

---

### Preprocessing Time

Measure the time required to convert the received camera frame into the fixed:

```text
640 × 640
```

classifier input.

---

### Model Inference Time

Record:

- mean inference time;
- median inference time;
- minimum;
- maximum;
- `p95`.

Because all three conditions use the same model and the same `640 × 640` input tensor, inference time should remain approximately constant.

Large differences would indicate another uncontrolled variable or measurement problem.

---

### Resource Usage

Where practical, record:

- CPU utilization;
- GPU utilization;
- GPU memory;
- RAM usage.

Model-side resource use should be similar across conditions, but JPEG decoding and image preprocessing may differ.

---

## End-to-End Pipeline

The complete measured pipeline is:

```text
camera capture
      ↓
JPEG generation
      ↓
HTTP transmission
      ↓
server receive
      ↓
JPEG decoding
      ↓
640 × 640 preprocessing
      ↓
YOLO inference
      ↓
fault decision
```

The final engineering decision should consider the entire pipeline rather than inference time alone.

---

## Experimental Runs

The same classifier is used in every condition.

### Run A

```text
Camera: 1600 × 1200
        ↓
fixed preprocessing
        ↓
YOLO input: 640 × 640
```

### Run B

```text
Camera: 1200 × 900
        ↓
fixed preprocessing
        ↓
YOLO input: 640 × 640
```

### Run C

```text
Camera: 640 × 480
        ↓
fixed preprocessing
        ↓
YOLO input: 640 × 640
```

The YOLO model is **not retrained between runs**.

Only camera capture resolution changes.

---

## Expected Results Table

| Metric | 640×480 Capture | 1200×900 Capture | 1600×1200 Capture |
|---|---:|---:|---:|
| Recall | | | |
| Precision | | | |
| F1 | | | |
| False-positive rate | | | |
| Mean JPEG size | | | |
| Mean capture time | | | |
| Mean HTTP POST time | | | |
| Mean JPEG decode time | | | |
| Mean preprocessing time | | | |
| Mean inference time | | | |
| End-to-end latency | | | |
| CPU/GPU usage | | | |
| RAM/GPU memory | | | |
| Failed captures/requests | | | |

Additional observations should be recorded separately.

---

## Resolution Selection Criteria

The selected resolution should **not automatically be the highest-resolution configuration or the one with the highest F1 score**.

The preferred configuration is:

> The lowest camera resolution that provides sufficiently reliable spaghetti detection while keeping capture, transmission, and processing costs within acceptable limits.

For example:

```text
640 × 480
Recall: 94%

1200 × 900
Recall: 96%

1600 × 1200
Recall: 96.2%
```

If `1600 × 1200` significantly increases:

- JPEG size;
- capture time;
- POST duration;
- bandwidth;

while providing only a very small detection improvement, `1200 × 900` may be the better engineering choice.

Likewise, if `640 × 480` performs almost identically to the higher resolutions, VGA may be preferable because it reduces system cost substantially.

The decision should be based on diminishing returns.

---

## Multi-Client Consideration

The future server should support multiple printers.

Because the classifier input remains fixed at `640 × 640`, YOLO inference cost per frame should remain approximately independent of ESP32 camera resolution.

However, higher camera resolutions may still increase:

```text
network traffic
+
JPEG decoding
+
preprocessing
+
memory traffic
```

for every connected printer.

With multiple clients, these costs accumulate.

The selected camera resolution should therefore minimize unnecessary upstream data while preserving sufficient fault-detection performance.

---

## Interpretation of Possible Results

### Case 1 — Higher resolution does not improve detection

Example:

```text
640 × 480   Recall: 95.0%
1200 × 900  Recall: 95.3%
1600 × 1200 Recall: 95.2%
```

If JPEG size and transmission time increase substantially, the logical choice may be:

```text
640 × 480
```

This would indicate that the fixed `640 × 640` classifier already receives enough useful information from the lower-resolution camera frame.

---

### Case 2 — Medium resolution produces a meaningful improvement

Example:

```text
640 × 480   Recall: 88%
1200 × 900  Recall: 95%
1600 × 1200 Recall: 95.5%
```

In this case:

```text
1200 × 900
```

may offer the best trade-off.

---

### Case 3 — Highest resolution provides a significant improvement

Example:

```text
640 × 480   Recall: 84%
1200 × 900  Recall: 90%
1600 × 1200 Recall: 97%
```

This would suggest that high-resolution camera capture preserves useful information even after conversion to the fixed classifier input.

It could also justify a future experiment investigating larger neural-network input resolutions.

---

## Future Model-Input Resolution Experiment

The current experiment keeps:

```text
YOLO input = 640 × 640
```

constant.

If higher-resolution camera capture produces a meaningful benefit, a later experiment may investigate whether the classifier itself should operate at a larger input resolution.

That future experiment would require:

- resolution-specific training;
- controlled high-resolution training data;
- modified preprocessing;
- potentially rectangular inputs;
- retraining and validation;
- comparison of model inference cost.

This is intentionally separated from the current camera-resolution experiment.

---

## Experiment Outputs

The documentation directory should eventually contain:

```text
image-resolution/
├── README.md
├── results/
│   ├── 640x480/
│   ├── 1200x900/
│   └── 1600x1200/
├── tables/
├── plots/
└── notes/
```

Possible outputs include:

- confusion matrices;
- detection metrics;
- JPEG-size measurements;
- camera timing measurements;
- HTTP timing data;
- preprocessing timing;
- inference timing;
- resource-usage measurements;
- comparison plots;
- example frames;
- final resolution recommendation.

Raw datasets do not need to be included in the public repository.

---

## Final Deliverable

The experiment should end with a documented engineering decision containing:

1. the selected ESP32-CAM resolution;
2. measured detection performance;
3. JPEG size;
4. camera acquisition cost;
5. transmission cost;
6. server preprocessing cost;
7. end-to-end latency;
8. system stability observations;
9. advantages and disadvantages of each tested resolution;
10. justification for the selected configuration.

The final conclusion should be based on measured behavior of the actual fault-detection pipeline rather than conventional camera or YOLO resolution choices.

---

## Status

**M9 — Camera Resolution Optimization**

Current status:

```text
[x] Define camera resolutions under test
[x] Select fixed YOLO classifier input size: 640 × 640
[x] Separate camera-resolution optimization from model-input optimization

[ ] Verify exact ESP32-CAM resolution support
[ ] Define fixed 4:3 → 640 × 640 preprocessing policy
[ ] Prepare controlled Spaghetti and OK test scenes
[ ] Run 640 × 480 capture experiment
[ ] Run 1200 × 900 capture experiment
[ ] Run 1600 × 1200 capture experiment
[ ] Calculate Recall / Precision / F1 / FPR
[ ] Measure JPEG sizes
[ ] Measure capture times
[ ] Measure HTTP transmission times
[ ] Measure JPEG decode and preprocessing times
[ ] Measure inference time
[ ] Measure end-to-end latency
[ ] Compare results
[ ] Select final camera resolution
[ ] Document conclusion
```