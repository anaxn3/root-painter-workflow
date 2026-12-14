#!/usr/bin/env python3
"""Describe the public RootPainter chicory-root case and build a contact sheet."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def quantile(values: list[float], fraction: float) -> float:
    return float(np.quantile(values, fraction))


def select_representatives(rows: list[dict], count: int) -> list[dict]:
    ordered = sorted(rows, key=lambda row: (row["gray_mean"], row["gray_std"]))
    if count >= len(ordered):
        return ordered
    positions = np.linspace(0, len(ordered) - 1, count).round().astype(int)
    selected = []
    used = set()
    for position in positions:
        index = int(position)
        while index in used and index < len(ordered) - 1:
            index += 1
        used.add(index)
        selected.append(ordered[index])
    return selected


def make_contact_sheet(rows: list[dict], output_path: Path) -> None:
    cell_w, cell_h = 420, 390
    image_h = 330
    columns = 2
    grid_rows = max(1, (len(rows) + columns - 1) // columns)
    sheet = Image.new("RGB", (columns * cell_w, grid_rows * cell_h), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, row in enumerate(rows):
        image = Image.open(row["path"]).convert("RGB")
        image.thumbnail((cell_w - 20, image_h), Image.Resampling.LANCZOS)
        col = index % columns
        grid_row = index // columns
        x = col * cell_w + (cell_w - image.width) // 2
        y = grid_row * cell_h + 8
        sheet.paste(image, (x, y))
        label = f"{row['file_name']} | mean={row['gray_mean']:.1f}, sd={row['gray_std']:.1f}"
        draw.text((col * cell_w + 10, grid_row * cell_h + image_h + 16), label, fill="black", font=font)
        draw.rectangle(
            [
                col * cell_w,
                grid_row * cell_h,
                col * cell_w + cell_w - 1,
                grid_row * cell_h + cell_h - 1,
            ],
            outline=(200, 200, 200),
            width=1,
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, quality=92)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--representatives", type=int, default=8)
    args = parser.parse_args()

    image_paths = sorted(
        path
        for path in args.dataset_dir.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )
    if not image_paths:
        parser.error(f"No images found in {args.dataset_dir}")

    rows: list[dict] = []
    for path in image_paths:
        image = Image.open(path).convert("L")
        pixels = np.asarray(image, dtype=np.uint8)
        rows.append(
            {
                "path": str(path),
                "file_name": path.name,
                "width": image.width,
                "height": image.height,
                "gray_mean": float(pixels.mean()),
                "gray_std": float(pixels.std()),
                "gray_p01": float(np.quantile(pixels, 0.01)),
                "gray_p99": float(np.quantile(pixels, 0.99)),
                "date_prefix": "_".join(path.stem.split("_")[:3]),
            }
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    per_image_csv = args.output_dir / "image_summary.csv"
    with per_image_csv.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    means = [row["gray_mean"] for row in rows]
    stds = [row["gray_std"] for row in rows]
    date_counts = Counter(row["date_prefix"] for row in rows)
    dimensions = Counter(f"{row['width']}x{row['height']}" for row in rows)
    summary = {
        "source_images": len(rows),
        "dimensions": dict(dimensions),
        "date_prefix_counts": dict(sorted(date_counts.items())),
        "gray_mean": {
            "min": min(means),
            "q25": quantile(means, 0.25),
            "median": statistics.median(means),
            "q75": quantile(means, 0.75),
            "max": max(means),
        },
        "gray_std": {
            "min": min(stds),
            "q25": quantile(stds, 0.25),
            "median": statistics.median(stds),
            "q75": quantile(stds, 0.75),
            "max": max(stds),
        },
        "note": (
            "Image statistics describe the public training images only. "
            "They are not segmentation metrics or root measurements."
        ),
    }
    summary_path = args.output_dir / "case_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    selected = select_representatives(rows, args.representatives)
    make_contact_sheet(selected, args.output_dir / "representative_contact_sheet.jpg")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Wrote {per_image_csv}")
    print(f"Wrote {summary_path}")
    print(f"Wrote {args.output_dir / 'representative_contact_sheet.jpg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
