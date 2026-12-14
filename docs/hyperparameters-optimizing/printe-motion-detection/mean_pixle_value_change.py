# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from pathlib import Path

import cv2
import numpy as np


DATASET_DIR = Path(__file__).parent / "printer_motion_dataset"

STATIONARY_START = 465
STATIONARY_END = 500


def calculate_min_pixel_value_change():
    all_pixel_differences = []

    for frame_id in range(STATIONARY_START, STATIONARY_END):
        image1_path = DATASET_DIR / f"{frame_id}.jpg"
        image2_path = DATASET_DIR / f"{frame_id + 1}.jpg"

        image1 = cv2.imread(str(image1_path), cv2.IMREAD_GRAYSCALE)
        image2 = cv2.imread(str(image2_path), cv2.IMREAD_GRAYSCALE)

        if image1 is None or image2 is None:
            raise RuntimeError(
                f"Could not load {image1_path} or {image2_path}"
            )

        if image1.shape != image2.shape:
            raise ValueError(
                f"Image size mismatch: "
                f"{image1_path.name} {image1.shape}, "
                f"{image2_path.name} {image2.shape}"
            )

        # Absolute difference for every pixel
        diff = cv2.absdiff(image1, image2)

        # Store all pixel differences from this stationary pair
        all_pixel_differences.append(diff.flatten())

    # Combine all stationary pixel differences
    all_pixel_differences = np.concatenate(all_pixel_differences)

    print(f"Total analyzed pixels: {len(all_pixel_differences):,}")

    print("\nStationary pixel-difference distribution:")
    print(f"Mean:   {np.mean(all_pixel_differences):.3f}")
    print(f"Median: {np.median(all_pixel_differences):.3f}")
    print(f"P95:    {np.percentile(all_pixel_differences, 95):.3f}")
    print(f"P99:    {np.percentile(all_pixel_differences, 99):.3f}")
    print(f"P99.5:  {np.percentile(all_pixel_differences, 99.5):.3f}")
    print(f"P99.9:  {np.percentile(all_pixel_differences, 99.9):.3f}")
    print(f"Max:    {np.max(all_pixel_differences)}")

    # Initial candidate:
    # Ignore 99.9% of pixel changes observed while stationary.
    min_pixel_value_change = int(
        np.ceil(np.percentile(all_pixel_differences, 99.9))
    )

    print(
        f"\nCandidate min_pixel_value_change = "
        f"{min_pixel_value_change}"
    )

    return min_pixel_value_change


if __name__ == "__main__":
    calculate_min_pixel_value_change()
