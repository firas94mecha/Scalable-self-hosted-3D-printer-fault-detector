# Hardware and Vision Pipeline Validation — v1.0.0

**Project:** Scalable Self-Hosted 3D Printer Fault Detector — Community Edition  
**Issue:** Validate Updated Hardware and Vision Pipeline  
**Report date:** 2026-12-24  
**Result:** PASS — scoped migration validation, subject to committing the final reviewed files

## 1. Objective

Verify that the migration to FreeCAD and the replacement of the external ESP32-CAM schematic symbol preserve the existing hardware design, while retaining the previously validated software and production vision classifier.

This validation focuses on the changes introduced during release preparation. It does not replace the earlier system acceptance testing or assert that a new full end-to-end testing campaign was performed.

## 2. Validation baseline

| Item | Reference |
|---|---|
| Pre-hardware-migration baseline | `1b17f11` |
| Inspected post-migration main revision | `668be24` |
| FreeCAD migration | Pull request #96 |
| KiCad symbol migration | Pull request #97 |
| Production classifier | YOLO26n-cls, `best.pt` |

The repository was clean at the inspected revision. The subsequent ERC corrections were reviewed separately; the final commit containing those corrections has not been independently verified in this report.

## 3. Mechanical hardware validation

| Check | Result | Evidence |
|---|---|---|
| FreeCAD source migration | PASS | Git inventory identified 12 tracked native `.FCStd` files across the camera block, light frame and sensor block. |
| Original physical dimensions | PASS (maintainer confirmation) | Recreated mechanical models preserve the intended dimensions. |
| Mechanical source files | PASS | Editable FreeCAD source files are present in the inspected current revision. |
| STEP exports | PASS (export changes verified) | Git reported updated and replacement STEP files, as well as removal of obsolete component exports. |
| STL generation | PASS (maintainer confirmation) | The maintainer verified that the printable STL files were generated from the FreeCAD models. |

The initial Git comparison detected STEP changes but no STL differences between the inspected revisions. STL provenance was subsequently confirmed by the maintainer; the final STL commit state and geometric equivalence have not been independently measured here.

The original Git history still contains older CAD assets. Historical asset review is outside the scope of this validation and belongs to repository preparation.

## 4. Electrical schematic validation

The ESP32-CAM symbol was replaced with a project-owned KiCad symbol. The original electrical connections were retained, as confirmed by the maintainer.

| Check | Result | Evidence |
|---|---|---|
| Project-owned ESP32-CAM symbol | PASS | Tracked library file: `hardware/Electrical-scheme/ESP32CAM/1_ESP_CAM.kicad_sym`. |
| Removal of standalone external component library from current design | PASS | Current tracked-file inventory showed the new symbol rather than the previous ESP32-CAM component library. |
| Electrical connectivity preserved | PASS (maintainer confirmation) | No intentional changes to the previously tested electrical connections. |
| KiCad Electrical Rules Check (ERC) | PASS (maintainer confirmation) | ERC issues were corrected and the maintainer confirmed the final check passed. |

The initial ERC reports identified an unannotated encoder, duplicate or empty pin numbers, a power-net drive declaration issue and unconnected pins. These findings were addressed during schematic review. The final zero-violation report was not supplied, so the final ERC result is recorded as a maintainer-confirmed pass rather than a separately inspected report.

An ERC pass checks schematic rules; it is not a substitute for testing the physical circuit. There was no reported change to the physical wiring or component functions.

## 5. Software and vision pipeline validation

### 5.1 Software integrity

The following command returned no changed paths at the inspected post-migration revision:

```bash
git diff --name-status 1b17f11 668be24 -- software/ install.sh
```

**Result: PASS.** No changes to the compared server, firmware or installer paths were detected.

### 5.2 Production model integrity

The original YOLO26n-cls classifier remains the production model for Community Edition. Replacement classifiers evaluated during development were not introduced into the production inference pipeline.

Model path:

```text
software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt
```

Expected and verified SHA-256:

```text
fb95ca23b71f4a9ffad6292007609e22ce8fcc35ea2df6a8dc8d2d546954a716
```

Verification result:

```text
software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt: OK
```

**Result: PASS.** The production checkpoint is byte-for-byte identical to the previously recorded model.

### 5.3 Regression-testing scope

No new classifier is deployed, and no software changes were detected within the compared paths. The previous system acceptance results are therefore retained as the functional baseline, rather than repeating the entire acceptance campaign solely because the CAD authoring tools and schematic symbol changed.

The checks above establish scoped migration integrity; they are not new measurements of detection performance, installation behavior or physical assembly fit.

## 6. Summary and conclusion

| Validation area | Outcome |
|---|---|
| Mechanical CAD and manufacturing artifacts | PASS, including maintainer-confirmed STL generation |
| Electrical symbol and schematic | PASS, including maintainer-confirmed ERC |
| Software integrity | PASS |
| Production model integrity | PASS |
| New full system acceptance campaign | Not repeated; prior acceptance results retained |

The hardware design has been migrated to an open-source CAD workflow, and the original software and production vision model have been preserved. The scoped validation is complete.

Before closing the issue, ensure that the final corrected KiCad files, verified STL files and this report are committed and pushed.

The next issue, **Prepare Repository for Public Distribution**, will address licensing notices, historical assets and final publication readiness. Those matters are not certified by this technical validation.
