"""Measure every quality check on a folder of photos, to choose the limits in settings.yaml.

Run: uv run python -m scripts.measure_quality path/to/photos measurements.csv
"""

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageOps

from common.photos import shrink
from config import config, get_settings
from services.screening.quality.checks import build_checks
from services.screening.quality.face import FaceAnalyzer
from services.screening.quality.gate import QualityGate

PHOTO_TYPES = {".jpg", ".jpeg", ".png"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    quality = get_settings().quality
    analyzer = FaceAnalyzer(config.ROOT / quality.face_model_path)
    gate = QualityGate(analyzer, build_checks(quality.checks), quality.checks)

    rows = []
    paths = sorted(p for p in args.photos.rglob("*") if p.suffix.lower() in PHOTO_TYPES)
    for path in paths:
        with Image.open(path) as image:
            photo = shrink(ImageOps.exif_transpose(image).convert("RGB"), quality.image_max_side)
        outcomes = gate.measure(photo).values()
        row = {
            "photo": str(path.relative_to(args.photos)),
            "failed": " ".join(outcome.reason for outcome in outcomes if outcome.reason),
        }
        for outcome in outcomes:
            row |= {name: round(value, 3) for name, value in outcome.values.items()}
        rows.append(row)
    if not rows:
        parser.error(f"no photos in {args.photos}")

    columns = list(dict.fromkeys(name for row in rows for name in row))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} photos measured: {args.output}")


if __name__ == "__main__":
    main()
