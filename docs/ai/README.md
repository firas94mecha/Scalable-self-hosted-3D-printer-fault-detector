# AI model documentation

This directory describes the existing YOLO26n-cls spaghetti classifier.
It accompanies the production checkpoint under
`software/server_ros/src/fault_detector_nodes/fault_detector_nodes/vision/best.pt`.

- [Model card](MODEL_CARD.md): intended use, identity, evaluation and limitations.
- [Dataset sources](DATASET_SOURCES.md): source declarations, preparation and rights gaps.
- [Training](TRAINING.md): recovered configuration and reconstructed training entry point.
- [Evaluation](evaluation/): original epoch metrics and confusion-matrix-derived statistics.

Original documentation is covered by the project documentation license; original
training code is AGPL-3.0-only. Third-party components retain their applicable terms.
See [project licensing](../../LICENSING.md) and [third-party notices](../../THIRD_PARTY_NOTICES.md).

**Release review status:** Model redistribution and corresponding-source completeness
are not yet cleared. This record is not a grant of rights over third-party images,
nor a certification of legal compliance. No image dataset is included here.
