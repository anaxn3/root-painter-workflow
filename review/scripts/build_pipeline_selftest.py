#!/usr/bin/env python3
"""Build a clearly labelled artifact-level RootPainter pipeline self-test.

The masks are simple brightness-threshold demonstrations. They are not
RootPainter predictions and must not be interpreted as root biology.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.morphology import binary_dilation, remove_small_objects, skeletonize


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def image_rows(source_dir: Path) -> list[dict]:
    rows = []
    for path in sorted(source_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        gray = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
        rows.append(
            {
                "path": path,
                "mean": float(gray.mean()),
                "std": float(gray.std()),
            }
        )
    return sorted(rows, key=lambda row: (row["mean"], row["std"]))


def select_even(rows: list[dict], count: int) -> list[dict]:
    positions = np.linspace(0, len(rows) - 1, count).round().astype(int)
    return [rows[int(position)] for position in positions]


def save_rgba_mask(path: Path, foreground: np.ndarray, annotation: bool) -> None:
    rgba = np.zeros((*foreground.shape, 4), dtype=np.uint8)
    if annotation:
        rgba[:, :, 0] = foreground.astype(np.uint8) * 255
        rgba[:, :, 1] = (~foreground).astype(np.uint8) * 255
    else:
        rgba[:, :, 2] = foreground.astype(np.uint8) * 255
    rgba[:, :, 3] = 255
    Image.fromarray(rgba, mode="RGBA").save(path)


def mask_metrics(predicted: np.ndarray, truth: np.ndarray) -> dict[str, float | int]:
    tp = int(np.sum(predicted & truth))
    tn = int(np.sum(~predicted & ~truth))
    fp = int(np.sum(predicted & ~truth))
    fn = int(np.sum(~predicted & truth))
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else float("nan")
    )
    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": (tp + tn) / (tp + tn + fp + fn),
        "area_true": int(np.sum(truth)),
        "area_pred": int(np.sum(predicted)),
        "area_error": int(np.sum(predicted)) - int(np.sum(truth)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        required=True,
        help="Directory containing the extracted public case images.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="New directory for the clearly labelled self-test project.",
    )
    args = parser.parse_args()
    source_dir = args.source_dir.resolve()
    output_dir = args.output_dir.resolve()
    if output_dir.exists():
        raise SystemExit(f"Refusing to overwrite existing {output_dir}")

    rows = image_rows(source_dir)
    selected = select_even(rows, 8)
    dataset_dir = output_dir / "sync" / "datasets" / "public_case_subset"
    project_dir = output_dir / "sync" / "projects" / "pipeline_selftest"
    dataset_dir.mkdir(parents=True)
    (project_dir / "annotations" / "train").mkdir(parents=True)
    (project_dir / "annotations" / "val").mkdir(parents=True)
    (project_dir / "segmentations").mkdir()
    (project_dir / "models").mkdir()
    (project_dir / "metrics").mkdir()
    (project_dir / "results").mkdir()

    metrics_rows = []
    length_rows = []
    file_names = []
    for index, row in enumerate(selected):
        source_path = row["path"]
        target_path = dataset_dir / source_path.name
        shutil.copyfile(source_path, target_path)
        file_names.append(source_path.name)

        gray = np.asarray(Image.open(source_path).convert("L"), dtype=np.uint8)
        foreground = gray >= np.quantile(gray, 0.97)
        foreground = remove_small_objects(foreground, min_size=8)
        predicted = binary_dilation(foreground, footprint=np.ones((3, 3), dtype=bool))
        if index % 3 == 0:
            predicted = remove_small_objects(predicted, min_size=20)

        split = "val" if index < 2 else "train"
        mask_name = f"{source_path.stem}.png"
        save_rgba_mask(project_dir / "annotations" / split / mask_name, foreground, True)
        save_rgba_mask(project_dir / "segmentations" / mask_name, predicted, False)
        metric = mask_metrics(predicted, foreground)
        metric.update({"file_name": mask_name, "model_name": "DEMO_THRESHOLD_ONLY"})
        metrics_rows.append(metric)
        length_rows.append(
            {
                "file_name": mask_name,
                "length_pixels": int(skeletonize(predicted).sum()),
            }
        )

    (project_dir / "models" / "DEMO_THRESHOLD_ONLY.pkl").write_bytes(
        b"PIPELINE SELF-TEST PLACEHOLDER - NOT A ROOTPAINTER MODEL"
    )
    project_json = {
        "name": "pipeline_selftest",
        "dataset": "public_case_subset",
        "original_model_file": "DEMO_THRESHOLD_ONLY",
        "location": "projects/pipeline_selftest",
        "file_names": file_names,
    }
    (project_dir / "pipeline_selftest.seg_proj").write_text(
        json.dumps(project_json, indent=2), encoding="utf-8"
    )

    metric_fields = [
        "file_name",
        "tp",
        "tn",
        "fp",
        "fn",
        "precision",
        "recall",
        "f1",
        "accuracy",
        "area_true",
        "area_pred",
        "area_error",
        "model_name",
    ]
    with (project_dir / "metrics" / "1_metrics.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=metric_fields)
        writer.writeheader()
        writer.writerows(metrics_rows)
    with (project_dir / "results" / "lengths.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=["file_name", "length_pixels"])
        writer.writeheader()
        writer.writerows(length_rows)
    with (output_dir / "metadata.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=["file_name", "group"])
        writer.writeheader()
        writer.writerows({"file_name": name, "group": "selftest"} for name in file_names)

    (output_dir / "SELFTEST_ONLY.md").write_text(
        "# Pipeline Self-Test Only\n\n"
        "Images come from the public RootPainter chicory training case.\n"
        "Masks are brightness-threshold demonstrations, not RootPainter predictions.\n"
        "Metrics and lengths test artifact plumbing and reporting only.\n"
        "Do not interpret these values as root biology or model performance.\n",
        encoding="utf-8",
    )
    print(output_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
