# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from pathlib import Path

import cv2
import numpy as np


DATASET_DIR = Path(__file__).parent / "printer_motion_dataset"

MIN_PIXEL_VALUE_CHANGE = 15

MOVING_START = 1
MOVING_END = 464

STATIONARY_START = 465
STATIONARY_END = 500


def get_changed_pixels(frame1_id, frame2_id):
    path1 = DATASET_DIR / f"{frame1_id}.jpg"
    path2 = DATASET_DIR / f"{frame2_id}.jpg"

    frame1 = cv2.imread(str(path1), cv2.IMREAD_GRAYSCALE)
    frame2 = cv2.imread(str(path2), cv2.IMREAD_GRAYSCALE)

    if frame1 is None or frame2 is None:
        raise RuntimeError(
            f"Could not load {path1.name} or {path2.name}"
        )

    diff = cv2.absdiff(frame1, frame2)

    changed_mask = diff > MIN_PIXEL_VALUE_CHANGE

    changed_pixels = np.count_nonzero(changed_mask)

    changed_ratio = changed_pixels / diff.size

    return changed_pixels, changed_ratio


def analyze_range(start_frame, end_frame, label):
    changed_counts = []
    changed_ratios = []

    for frame_id in range(start_frame, end_frame):
        changed_pixels, changed_ratio = get_changed_pixels(
            frame_id,
            frame_id + 1
        )

        changed_counts.append(changed_pixels)
        changed_ratios.append(changed_ratio)

        print(
            f"{label}: "
            f"{frame_id}.jpg -> {frame_id + 1}.jpg | "
            f"changed_pixels={changed_pixels} | "
            f"changed_ratio={changed_ratio * 100:.3f}%"
        )

    return np.array(changed_counts), np.array(changed_ratios)


def print_summary(label, counts, ratios):
    print(f"\n{label}")
    print("-" * 40)

    print(f"Comparisons: {len(counts)}")

    print("\nChanged pixels:")
    print(f"Mean:   {np.mean(counts):.1f}")
    print(f"Median: {np.median(counts):.1f}")
    print(f"P05:    {np.percentile(counts, 5):.1f}")
    print(f"P95:    {np.percentile(counts, 95):.1f}")
    print(f"P99:    {np.percentile(counts, 99):.1f}")
    print(f"Min:    {np.min(counts)}")
    print(f"Max:    {np.max(counts)}")

    print("\nChanged ratio:")
    print(f"Mean:   {np.mean(ratios) * 100:.3f}%")
    print(f"Median: {np.median(ratios) * 100:.3f}%")
    print(f"Min:    {np.min(ratios) * 100:.3f}%")
    print(f"Max:    {np.max(ratios) * 100:.3f}%")


def main():
    moving_counts, moving_ratios = analyze_range(
        MOVING_START,
        MOVING_END,
        "MOVING"
    )

    stationary_counts, stationary_ratios = analyze_range(
        STATIONARY_START,
        STATIONARY_END,
        "STATIONARY"
    )

    print_summary(
        "MOVING SUMMARY",
        moving_counts,
        moving_ratios
    )

    print_summary(
        "STATIONARY SUMMARY",
        stationary_counts,
        stationary_ratios
    )

    print("\nSEPARATION")
    print("-" * 40)

    max_stationary = np.max(stationary_counts)
    min_moving = np.min(moving_counts)

    print(f"Maximum stationary: {max_stationary}")
    print(f"Minimum moving:     {min_moving}")

    if min_moving > max_stationary:
        candidate = int(
            (max_stationary + min_moving) / 2
        )

        print("\nNo overlap detected.")
        print(
            f"Candidate MIN_CHANGED_PIXELS = {candidate}"
        )
    else:
        print("\nMoving and stationary distributions overlap.")
        print(
            "A simple midpoint threshold cannot perfectly "
            "separate this dataset."
        )


if __name__ == "__main__":
    main()
