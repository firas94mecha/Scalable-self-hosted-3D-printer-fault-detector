## Training Dataset

The classification dataset is privately maintained and
compiled from publicly available 3D printing image sources.

The dataset contains two classification classes:

- `ok`: No visible spaghetti fault.
- `spaghetti`: Visible spaghetti extrusion failure.

Dataset preparation includes source and license auditing,
image integrity verification, exact duplicate removal,
perceptual similarity analysis, targeted manual label review,
and group-aware training, validation and test splitting.

Identified near-duplicates and known related printing sessions
are assigned to the same subset to reduce data leakage.

Source license declarations, available provenance information,
dataset manifests and versioned backups are maintained privately.

Individual image provenance and usage permissions have not
been independently established for every retained image.
The dataset is not distributed with this repository.
