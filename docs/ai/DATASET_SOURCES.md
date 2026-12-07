# Dataset sources and preparation

## Status and scope

This is a provenance record, not a redistribution license or a complete chain of
title. Source declarations are not verification of the uploaders' rights. Source
candidates can overlap; retention of a source does not prove that it contributed
to the model. The number of distinct confirmed original sources is unknown.
The classification dataset is local only and is not bundled with this project.

## Downloaded Roboflow export metadata

The following declarations are recorded in the retained dataset export metadata.
Workspace/project identifiers provide attribution as recorded; original individual
image creators and full upstream notices have not been independently established.
Local directory mapping is inferred from matching export metadata and image counts.

| ID | Local directory | Workspace/project | Version | Export images | Declared license |
|---|---|---|---:|---:|---|
| R08 | YOLOv8/1 | [roybai/3d-print-jv4mm](https://universe.roboflow.com/roybai/3d-print-jv4mm) | 8 | 2569 | CC BY 4.0 |
| R09 | YOLOv8/2 | [aida-wamhi/3d-print-ixbpr](https://universe.roboflow.com/aida-wamhi/3d-print-ixbpr) | 8 | 1258 | CC BY 4.0 |
| R03 | YOLOv8/3 | [tyuty/3d-print-failiures](https://universe.roboflow.com/tyuty/3d-print-failiures) | 2 | 1279 | CC BY 4.0 |
| R02 | YOLOv8/4 | [seeed-ai-competition/3d-print-failure](https://universe.roboflow.com/seeed-ai-competition/3d-print-failure) | 2 | 49 | CC BY 4.0 |
| R10 | YOLOv8/5 | [hnnm/3d-print-defects-a6rp7](https://universe.roboflow.com/hnnm/3d-print-defects-a6rp7) | 2 | 1110 | MIT |
| R11 | YOLOv8/6 | [3d-print-failures/3d-print-failures-a0hvw](https://universe.roboflow.com/3d-print-failures/3d-print-failures-a0hvw) | 4 | 114 | CC BY 4.0 |
| R12 | YOLOv8/7 | [robot-project-nmclh/3d-print-detecting-oq2cp](https://universe.roboflow.com/robot-project-nmclh/3d-print-detecting-oq2cp) | 4 | 337 | CC BY 4.0 |
| R13 | YOLOv8/8 | [3d-print-failure-detector/3d-print-save](https://universe.roboflow.com/3d-print-failure-detector/3d-print-save) | 17 | 634 | CC BY 4.0 |
| R05 | YOLOv8/9 | [tyuty/3d-print-failures](https://universe.roboflow.com/tyuty/3d-print-failures) | 1 | 651 | CC BY 4.0 |
| R14 | YOLOv8/10 | [om-sakharkar-d0y3z/3d-print-failure-detection-pbxw5](https://universe.roboflow.com/om-sakharkar-d0y3z/3d-print-failure-detection-pbxw5) | 6 | 701 | CC BY 4.0 |
| R15 | YOLOv8/11 | [purvi-rathore-5amqh/3d-print-failure-detection-efvsh](https://universe.roboflow.com/purvi-rathore-5amqh/3d-print-failure-detection-efvsh) | 4 | 4549 | CC BY 4.0 |
| R16 | Kaggle/5 | [fwe01/3d-printing-defect](https://universe.roboflow.com/fwe01/3d-printing-defect) | 1 | 635 | CC BY 4.0 |

## Other previously identified candidate sources

Declarations below are from the maintainer's earlier source inventory, not verified
against original archive notices for each dataset. No definitive image-level mapping
has been established for these entries.

| ID | Source | Declared license |
|---|---|---|
| K01 | [nimbus200/3d-printing-errors](https://www.kaggle.com/datasets/nimbus200/3d-printing-errors), Nils Beyer | Apache-2.0 |
| K02 | [mikulhe/3d-printing-errors](https://www.kaggle.com/datasets/mikulhe/3d-printing-errors) | GPL-2.0 (version suffix unverified) |
| K03 | [justin900429/3d-printer-defected-dataset](https://www.kaggle.com/datasets/justin900429/3d-printer-defected-dataset) | CC BY-SA 4.0 |
| K04 | [wengmhu/fdm-3d-printing-defect-dataset](https://www.kaggle.com/datasets/wengmhu/fdm-3d-printing-defect-dataset) | MIT |
| R01 | [project-jkfnh/defect-detection-in-3d-printing-9vutd](https://universe.roboflow.com/project-jkfnh/defect-detection-in-3d-printing-9vutd) | CC BY 4.0 |
| R04 | [aa0930716828-gmail-com/3d-print-false](https://universe.roboflow.com/aa0930716828-gmail-com/3d-print-false) | CC0 |
| R06 | [food-printing/3d-printing-ozikm](https://universe.roboflow.com/food-printing/3d-printing-ozikm) | CC BY 4.0 |
| R07 | [aiot-innowork/spaghetti-mckhg](https://universe.roboflow.com/aiot-innowork/spaghetti-mckhg) | CC BY 4.0 |

## Unresolved sources

- K-UNKNOWN-06: local Kaggle/6, 676 images, `bed_not_stick`, `ok`, `spaghetti`;
  15 exact final-image matches, 170 filename-based candidates. URL, creator and license
  unknown. Other local Kaggle directories are not all conclusively mapped to the
  earlier inventory (Kaggle/3 strongly identified as K01; Kaggle/7 likely K04).
- Wires: four private Roboflow exports totaling 336 image entries, downloaded from
  the internet by the maintainer, selected to reduce cable-related false positives.
  The maintainer created annotations, not the original photographs. Original source
  URLs, licenses, and the number included in the final dataset are unknown.
- The prior inventory lists 20 named candidate sources, in addition to the unresolved
  directories and Wires collection; do not treat this as a verified total.

## Intermediate export and preparation

The maintainer selected images and organized an object-detection dataset in Roboflow.
Version 7 (2026-02-05, 3033 image entries) and version 9 (2026-04-19, 3321) declared
CC BY 4.0 and used EXIF orientation processing and stretch resizing to 640 x 640,
with no export augmentation. Some original upstream exports used augmentation.
The local classification dataset was manually labeled `ok`/`spaghetti` from version 9.
All 3321 classification entries matched the version 9 images by SHA-256 in the same
split (accounting for `valid`/`val` naming). All 3033 earlier entries also had exact
same-split matches. The checks establish per-entry membership, not unique occurrence
mapping for identical duplicate images.

Direct matching to retained upstream folders found 177 exact matches (72 unique-source
candidates, 105 multiple-source candidates). Filename matching found 1799 entries with
at least one candidate, including 503 with multiple candidates. These counts overlap.
Resizing/re-encoding and filename collisions limit traceability; no complete per-image
source manifest exists.

The intermediate object-detection project was formerly public under a CC BY 4.0
listing without upstream attribution. The maintainer reports deleting it on
2026-12-07; public removal has not been independently verified. Prior valid grants
and past distribution are not undone. Local evidence and export records are retained.

## Rights and redistribution

The listed licenses apply only to rights validly granted. Attribution, license notices
and applicable copyleft/share-alike obligations must be respected. The intermediate
CC BY declaration does not override original image licenses. Unknown permissions
prevent clearance of the combined image dataset for redistribution. Do not publish
training or evaluation image montages from it. Numerical evaluation results are
provided instead. Training legality and trained-weight redistribution are separate
questions; neither is conclusively resolved by withholding the image dataset.

Upstream guidance:
- [Ultralytics license](https://www.ultralytics.com/license)
- [Ultralytics contribution and source disclosure guidance](https://docs.ultralytics.com/help/contributing/)
- [GNU AGPL v3](https://www.gnu.org/licenses/agpl-3.0.en.html)
- [Creative Commons licensing FAQ](https://creativecommons.org/faq/)

Ultralytics guidance qualifies disclosure of training data by necessity and
redistributability. This is not a determination that the project's corresponding
source is complete, or that unverified training images were lawfully used.
