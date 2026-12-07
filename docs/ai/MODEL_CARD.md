# Model card — spaghetti classifier

## Identity and intended use

Maintainer: Firas Houssein. Fine-tuned Ultralytics YOLO26n-cls binary classifier
for distinguishing normal 3D printing images (`ok`, class 0) from spaghetti
failures (`spaghetti`, class 1). The classifier is one component of the
fault detector, not a safety-certified monitoring system or a substitute for supervision.

- Pretrained model name: `yolo26n-cls.pt` (original file checksum not recovered).
- Production checkpoint: `best.pt`, 3,187,778 bytes.
- SHA-256: `fb95ca23b71f4a9ffad6292007609e22ce8fcc35ea2df6a8dc8d2d546954a716`.
- Git blob (SHA-1): `b0194e025b741035fc49a3edea34d381c763f584`.
- Training checkpoint date: 2026-04-25; training Ultralytics 8.4.31.
- Production inference dependency: Ultralytics 8.4.116.
- Upstream/checkpoint license declaration: AGPL-3.0; redistribution review pending.

The recovered archive checkpoint matches the production model previously inventoried.
See [training](TRAINING.md) and [dataset sources](DATASET_SOURCES.md).

## Dataset

| Split | OK | Spaghetti | Total |
|---|---:|---:|---:|
| Train | 1363 | 1308 | 2671 |
| Validation | 197 | 136 | 333 |
| Test | 143 | 174 | 317 |
| Total | 1703 | 1618 | 3321 |

The maintainer selected source images and manually assigned classification labels
after exporting an intermediate Roboflow detection dataset. Cable photographs
were included to reduce confusion with spaghetti; their final count is unknown.

## Evaluation

Results recovered from the original training and test archives. Spaghetti is the
positive class; confusion matrix entries are actual-label rows and prediction columns.

| Split | TN | FP | FN | TP | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Validation | 192 | 5 | 3 | 133 | 97.60% | 96.38% | 97.79% | 97.08% |
| Test | 138 | 5 | 6 | 168 | 96.53% | 97.11% | 96.55% | 96.83% |

The training log records peak validation top-1 accuracy at epoch 33 of 43.
The test archive lacks a checkpoint checksum and invocation record; association
with this model is based on maintainer confirmation and matching split counts.
See the [epoch log](evaluation/results.csv) and derived metrics CSV files.

## Limitations

A SHA-256 audit of the retained dataset found 3314 unique image hashes, seven
duplicate groups, three cross-split duplicate groups and no conflicting-label
exact duplicates. Two validation images and one test image exactly match train
images. The audit cannot detect all resized, augmented or near-identical images.
Upstream exports sometimes contain augmented copies. The evaluation is therefore
not fully independent. These are image classification results, not measured
end-to-end fault detection accuracy, reliability or safety guarantees.

Performance may vary across printers, camera positions, lighting, materials and
failure types. Unknown source rights, incomplete provenance, and imperfect
training reproducibility are documented separately. No fresh evaluation was run.
