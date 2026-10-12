# Illumination Optimization for Spaghetti Detection

## Objective

Optimize the printer illumination and camera placement so that both light and dark spaghetti remain visually distinguishable across the usable print area without requiring the user to install external lighting equipment.

This issue was created after exposure/gain experiments showed that camera parameters alone could not solve the visibility problem.

The main problem was not simply insufficient brightness. It was the interaction between:

- filament color;
- printer interior color;
- reflective print-bed surface;
- camera position;
- LED position;
- illumination uniformity.

The goal was therefore to determine a practical optical configuration first, before returning to final exposure/gain tuning.

---

## Background

Two opposite failure cases were observed.

### Front / door-mounted camera with LEDs close to the lens

The original client design placed two `1 W` LEDs approximately `1 cm` from the camera lens.

This configuration was mechanically compact, but the LEDs were close to the camera optical axis.

Results:

- light spaghetti was generally visible;
- dark spaghetti was difficult to distinguish against the dark printer interior;
- reflections from the bed could return toward the camera;
- illumination was strongly dependent on bed position.

Tilting the LEDs approximately `22°` away from the camera axis did not solve the reflection problem sufficiently.

This showed that LED angle alone was not the main issue. The physical separation between the light source and camera optical axis was too small.

---

### Top-mounted camera looking downward

The camera was then moved to the top of the printer and pointed downward toward the bed.

This improved the contrast of dark spaghetti because the bed provided a brighter background.

However, the bed also reflected the integrated LEDs strongly toward the camera.

Results:

- dark spaghetti became easier to see;
- light spaghetti could disappear inside the reflected hotspot;
- reducing exposure improved light-spaghetti visibility near the center;
- illumination near the bed edges remained significantly different from the center;
- the print head could temporarily occlude part of the bed.

This configuration demonstrated that exposure tuning could not compensate for strongly non-uniform illumination.

---

## Illumination Experiments

Several illumination positions and camera positions were tested.

The most successful illumination approach was to move the light sources away from the camera and distribute them around the print area.

A temporary LED strip was installed near the top of the printer following the approximate contour of the bed.

This produced much more uniform illumination and removed the strong central reflection previously produced by LEDs mounted close to the camera.

The experiments showed that **source-camera separation was more important than simply changing the LED pointing angle**.

---

## Selected Configuration

The best configuration found from visual inspection is:

### Illumination

- Type: LED strip / LED belt
- Position: mounted near the top of the printer
- Layout: follows the approximate contour of the print bed
- Purpose: illuminate the bed from multiple directions while keeping the light sources away from the camera optical axis

### Camera

- Position: mounted on the printer door
- Height: approximately level with the print bed when the bed is at its maximum Z position
- Orientation: looking inward across the print area rather than vertically downward

### Camera Capture Configuration

```text
Field of view: 120°
Resolution:    1024 x 768 (XGA)
JPEG quality:  12
Exposure:      Auto
Gain:          Auto
```

These values are the current baseline for illumination validation.

Exposure and gain optimization is handled separately and should not be finalized until the illumination geometry is fixed.

---

## Why This Configuration Was Selected

The selected configuration provided the best overall visual compromise observed during the experiments.

Compared with the original compact two-LED design:

- the bed no longer contains a strong central reflected hotspot;
- illumination is distributed over a much larger area;
- dark spaghetti is more visible against the illuminated bed;
- light spaghetti remains visually distinguishable;
- illumination at the bed edges is improved;
- the camera is not directly aligned with the main reflected light.

Compared with the top-down camera configuration:

- the print head blocks a smaller fraction of the bed image;
- the camera retains a useful view of the print volume;
- the strongest LED reflections remain outside the main bed area;
- the physical camera position is easier to integrate with the existing client design.

The LED strip is less compact than the original integrated LEDs, but it solves the optical problem much more reliably.

---

## Important Design Result

The original goal was to keep the camera and illumination inside one very small client enclosure.

The experiments showed that this mechanical constraint creates an optical problem.

Placing the LEDs close to the camera lens causes illumination and viewing directions to be nearly coincident. With a reflective bed, this increases the probability that reflected light returns toward the camera.

The preferred design direction is therefore:

```text
camera / sensor module
        +
physically separated illumination
```

The illumination may still be delivered as part of one user-installable product, but the light sources should not be placed directly next to the camera lens.

The final product should hide this separation mechanically so that installation remains simple for the user.

---

## Remaining Validation

The selected configuration was chosen primarily from visual inspection.

It still needs to be validated systematically with the spaghetti detector.

The next tests should include both light and dark spaghetti at multiple bed locations.

Suggested positions:

```text
rear-left      rear-center      rear-right

center-left       center        center-right

front-left     front-center     front-right
```

For each position, test:

- light spaghetti;
- dark spaghetti;
- no-spaghetti baseline.

The purpose is to verify that the illumination remains useful across the complete visible bed area rather than only at the center.

---

## Print-Head Occlusion

The print head and gantry still occlude part of the scene in some frames.

This is expected and should not automatically invalidate the selected camera position.

The detector operates over repeated frames rather than a single still image.

A fault may therefore be temporarily hidden in one frame and become visible after the toolhead moves.

This behavior should be validated later using a short temporal window of recent frames.

---

## Exposure and Gain

Exposure and gain were left in automatic mode during the illumination experiments because the purpose of this issue was to evaluate physical illumination geometry.

However, continuous automatic exposure/gain may interfere with frame-difference printer-motion detection because camera-side brightness adaptation can change many pixel values even after physical motion has stopped.

The planned motion-detection optimization should therefore evaluate stable camera settings.

A possible final strategy is:

```text
startup
  ↓
LED illumination ON
  ↓
auto exposure / auto gain stabilize
  ↓
freeze exposure and gain
  ↓
normal monitoring
```

This allows the camera to adapt to different printer interiors during startup while keeping pixel values more stable during normal operation.

The exact strategy will be determined in the exposure/gain and motion-detection issues.

---

## Acceptance Criteria

- [x] Evaluate the original LEDs mounted close to the camera.
- [x] Evaluate LED angle changes.
- [x] Evaluate a top-mounted camera configuration.
- [x] Evaluate distributed illumination away from the camera optical axis.
- [x] Identify the central-reflection problem.
- [x] Identify illumination non-uniformity as a major limitation.
- [x] Select a preferred illumination type.
- [x] Select a preferred illumination position.
- [x] Select a preferred camera position.
- [ ] Validate light-spaghetti detection across multiple bed positions.
- [ ] Validate dark-spaghetti detection across multiple bed positions.
- [ ] Measure classifier performance with the selected optical configuration.
- [ ] Finalize the mechanical design of the illumination module.
- [ ] Confirm that installation remains simple for the end user.

---

## Final Experimental Decision

The current preferred optical configuration is:

```text
Illumination:
LED strip mounted near the top of the printer,
following the approximate bed contour.

Camera:
door-mounted,
approximately level with the bed at maximum Z height.

Capture:
120° FOV
1024 x 768
JPEG quality 12
auto exposure
auto gain
```

This configuration produced the most balanced visibility of light and dark spaghetti during manual inspection.

The main conclusion of this issue is that reliable spaghetti visibility depends strongly on illumination geometry. Camera exposure/gain alone cannot compensate for poor source placement or strong bed reflections.

The illumination geometry should therefore be fixed first.

After this configuration is validated with the classifier, the next steps are:

```text
final illumination validation
        ↓
exposure / gain optimization
        ↓
frame-difference motion threshold optimization
        ↓
final spaghetti-detection validation
```
