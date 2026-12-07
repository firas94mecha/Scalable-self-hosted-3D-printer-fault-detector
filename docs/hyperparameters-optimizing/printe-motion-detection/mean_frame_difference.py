# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from pathlib import Path
import re

import cv2
import numpy as np


DATASET_DIR = Path(__file__).parent / "printer_motion_dataset"


def natural_sort_key(path: Path):
    """
    Sort filenames numerically:
    frame_1.jpg, frame_2.jpg, ..., frame_10.jpg
    instead of:
    frame_1.jpg, frame_10.jpg, frame_2.jpg
    """
    return [
        int(part) if part.isdigit() else part.lower()
        for part in re.split(r"(\d+)", path.name)
    ]


def load_images():
    image_paths = []

    for extension in ("*.jpg", "*.jpeg", "*.png"):
        image_paths.extend(DATASET_DIR.glob(extension))

    image_paths.sort(key=natural_sort_key)

    return image_paths


def calculate_mean_pixel_difference(image1, image2):
    # Convert to grayscale
    gray1 = cv2.cvtColor(image1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(image2, cv2.COLOR_BGR2GRAY)

    if gray1.shape != gray2.shape:
        raise ValueError(
            f"Image sizes do not match: {gray1.shape} != {gray2.shape}"
        )

    # Absolute difference between corresponding pixels
    difference = cv2.absdiff(gray1, gray2)

    # Mean absolute pixel difference
    return np.mean(difference)


def main():
    image_paths = load_images()

    if len(image_paths) < 2:
        print("Dataset must contain at least two images.")
        return

    print(f"Found {len(image_paths)} images\n")

    mean_differences = []

    for i in range(1, len(image_paths)):
        previous_path = image_paths[i - 1]
        current_path = image_paths[i]

        previous_image = cv2.imread(str(previous_path))
        current_image = cv2.imread(str(current_path))

        if previous_image is None or current_image is None:
            print(
                f"Could not read {previous_path.name} "
                f"or {current_path.name}"
            )
            continue

        mean_diff = calculate_mean_pixel_difference(
            previous_image,
            current_image
        )

        mean_differences.append(mean_diff)

        print(
            f"{previous_path.name} -> {current_path.name}: "
            f"mean pixel difference = {mean_diff:.3f}"
        )

    if mean_differences:
        print("\nSummary")
        print("-------------------------")
        print(
            f"Mean of all comparisons: "
            f"{np.mean(mean_differences):.3f}"
        )
        print(
            f"Minimum: {np.min(mean_differences):.3f}"
        )
        print(
            f"Maximum: {np.max(mean_differences):.3f}"
        )


if __name__ == "__main__":
    main()