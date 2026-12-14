# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only
"""Portable reconstruction of the saved 8.4.31 training configuration."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    cli = parser.parse_args()

    import yaml

    with Path(__file__).with_name("args.yaml").open(encoding="utf-8") as file:
        options = yaml.safe_load(file)
    data = cli.data.resolve()
    weights = cli.weights.resolve()
    if not weights.is_file():
        parser.error("Provide a local trusted pretrained yolo26n-cls.pt file.")
    for split in ("train", "val", "test"):
        for label in ("ok", "spaghetti"):
            if not (data / split / label).is_dir():
                parser.error(f"Missing directory: {split}/{label}")

    # Exclude saved runtime paths and model initialization arguments.
    for key in ("task", "mode", "model", "save_dir", "cfg"):
        options.pop(key, None)
    options.update(data=str(data), project=str(cli.project.resolve()))
    if cli.dry_run:
        print(json.dumps(options, indent=2))
        return

    import ultralytics
    from ultralytics import YOLO

    if ultralytics.__version__ != "8.4.31":
        parser.error("Use Ultralytics 8.4.31 for this reconstructed run.")
    model = YOLO(str(weights), task="classify")
    model.train(**options)


if __name__ == "__main__":
    main()
