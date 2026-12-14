#!/usr/bin/env python3
"""Audit RootPainter sync directories and projects without modifying them."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path
from typing import Any


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}
METRIC_COLUMNS = {
    "accuracy",
    "f1",
    "dice",
    "precision",
    "recall",
    "area_error",
    "annot_fg",
    "annot_bg",
}
REGION_COLUMNS = {"diameter", "area", "perimeter", "eccentricity"}


def count_files(directory: Path, extensions: set[str] | None = None) -> int:
    if not directory.is_dir():
        return 0
    files = [path for path in directory.rglob("*") if path.is_file()]
    if extensions is None:
        return len(files)
    return sum(path.suffix.lower() in extensions for path in files)


def load_sync_from_settings() -> Path:
    settings_path = Path.home() / "root_painter_settings.json"
    if not settings_path.is_file():
        raise FileNotFoundError(
            f"No --sync-dir/--project supplied and {settings_path} does not exist."
        )
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    sync_dir = settings.get("sync_dir")
    if not sync_dir:
        raise ValueError(f"{settings_path} has no sync_dir value.")
    return Path(sync_dir).expanduser()


def discover_projects(sync_dir: Path) -> list[Path]:
    projects_dir = sync_dir / "projects"
    if not projects_dir.is_dir():
        return []
    return sorted(
        path
        for path in projects_dir.iterdir()
        if path.is_dir() and any(path.glob("*.seg_proj"))
    )


def read_csv_header(path: Path) -> list[str]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [cell.strip().lower() for cell in next(csv.reader(handle), [])]
    except (OSError, UnicodeError, StopIteration):
        return []


def read_numeric_rows(path: Path) -> list[dict[str, str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    except (OSError, UnicodeError, csv.Error):
        return []


def numeric_summary(rows: list[dict[str, str]], column: str) -> dict[str, float] | None:
    values: list[float] = []
    for row in rows:
        raw = row.get(column)
        if raw is None or str(raw).strip() == "":
            continue
        try:
            value = float(raw)
        except ValueError:
            continue
        if math.isfinite(value):
            values.append(value)
    if not values:
        return None
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
    }


def classify_csv(path: Path) -> tuple[str, list[str]]:
    header = read_csv_header(path)
    keys = set(header)
    if keys & METRIC_COLUMNS:
        return "corrective_metrics", header
    if "length_pixels" in keys:
        return "length_measurements", header
    if "file_name" in keys and "count" in keys:
        return "count_measurements", header
    if keys & REGION_COLUMNS:
        return "region_measurements", header
    return "other_csv", header


def audit_project(project_dir: Path, sync_dir: Path | None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "project_dir": str(project_dir),
        "project_name": project_dir.name,
        "warnings": [],
        "errors": [],
    }
    project_files = sorted(project_dir.glob("*.seg_proj"))
    project_json: dict[str, Any] = {}
    if not project_files:
        result["errors"].append("No .seg_proj file found.")
    else:
        try:
            project_json = json.loads(project_files[0].read_text(encoding="utf-8"))
            result["project_file"] = str(project_files[0])
        except Exception as exc:
            result["errors"].append(f"Cannot read project JSON: {exc}")

    file_names = project_json.get("file_names", [])
    if not isinstance(file_names, list):
        file_names = []
        result["warnings"].append("Project file_names is missing or invalid.")
    duplicates = [name for name, count in Counter(file_names).items() if count > 1]
    if duplicates:
        result["warnings"].append(
            f"{len(duplicates)} duplicate declared filenames; first: {duplicates[0]}"
        )

    dataset_name = project_json.get("dataset")
    dataset_dir = None
    if sync_dir is not None and dataset_name:
        dataset_dir = sync_dir / "datasets" / Path(str(dataset_name))
    elif sync_dir is None and project_dir.parent.name == "projects":
        dataset_dir = project_dir.parent.parent / "datasets" / Path(str(dataset_name or ""))

    result.update(
        {
            "dataset": dataset_name,
            "declared_images": len(file_names),
            "dataset_images": count_files(dataset_dir, IMAGE_EXTENSIONS)
            if dataset_dir is not None
            else None,
            "annotation_train": count_files(project_dir / "annotations" / "train"),
            "annotation_val": count_files(project_dir / "annotations" / "val"),
            "segmentations_png": count_files(
                project_dir / "segmentations", {".png"}
            ),
            "models": count_files(project_dir / "models", {".pkl", ".pth"}),
            "message_files": count_files(project_dir / "messages"),
            "log_files": count_files(project_dir / "logs"),
        }
    )

    if dataset_dir is not None and not dataset_dir.is_dir():
        result["warnings"].append(f"Dataset directory does not exist: {dataset_dir}")
    if result["declared_images"] == 0:
        result["warnings"].append("Project declares no images.")
    annotation_count = result["annotation_train"] + result["annotation_val"]
    if annotation_count == 0:
        result["warnings"].append("No annotations found; training has not started.")
    elif annotation_count < 6:
        result["warnings"].append(
            "Fewer than six annotations; this may still be the initial clear-example phase."
        )
    if result["models"] == 0:
        result["warnings"].append("No trained model files found.")
    if (
        result["declared_images"]
        and result["segmentations_png"] < result["declared_images"]
    ):
        result["warnings"].append(
            "Segmentations are fewer than declared images; folder segmentation may be incomplete or stored elsewhere."
        )

    csv_paths = sorted(
        path for path in project_dir.rglob("*.csv") if path.is_file()
    )
    classified: list[dict[str, Any]] = []
    metric_details: list[dict[str, Any]] = []
    measurement_files: list[str] = []
    metric_models: set[str] = set()
    metric_rows_total = 0

    for path in csv_paths:
        kind, header = classify_csv(path)
        item = {
            "path": str(path),
            "kind": kind,
            "rows": sum(1 for _ in read_numeric_rows(path)),
            "columns": header,
        }
        classified.append(item)
        if kind == "corrective_metrics":
            rows = read_numeric_rows(path)
            metric_rows_total += len(rows)
            columns = {}
            for column in ("f1", "dice", "precision", "recall", "accuracy", "area_error"):
                summary = numeric_summary(rows, column)
                if summary:
                    columns[column] = summary
            for row in rows:
                model_name = row.get("model_name")
                if model_name:
                    metric_models.add(model_name)
            metric_details.append(
                {
                    "path": str(path),
                    "rows": len(rows),
                    "summaries": columns,
                }
            )
        elif kind in {
            "length_measurements",
            "count_measurements",
            "region_measurements",
        }:
            measurement_files.append(str(path))

    if metric_rows_total == 0:
        result["warnings"].append(
            "No client corrective-metrics CSV found; export metrics from RootPainter."
        )
    if len(metric_models) > 1:
        result["warnings"].append(
            "Corrective metrics reference multiple models; do not mix them in one quality claim."
        )
    if not measurement_files:
        result["warnings"].append(
            "No recognized RootPainter measurement CSV found."
        )

    analysis_ready = bool(
        metric_rows_total > 0
        and measurement_files
        and result["segmentations_png"] > 0
        and result["models"] > 0
    )
    result.update(
        {
            "corrective_metric_rows": metric_rows_total,
            "metric_models": sorted(metric_models),
            "metric_files": metric_details,
            "measurement_files": measurement_files,
            "csv_files": classified,
            "analysis_ready_by_file_counts": analysis_ready,
        }
    )
    return result


def format_metric_summary(metric_file: dict[str, Any]) -> list[str]:
    lines = [f"  - `{Path(metric_file['path']).name}`: {metric_file['rows']} rows"]
    for column, summary in metric_file["summaries"].items():
        lines.append(
            "    - "
            f"{column}: n={summary['n']}, mean={summary['mean']:.4g}, "
            f"median={summary['median']:.4g}, "
            f"range={summary['min']:.4g} to {summary['max']:.4g}"
        )
    return lines


def render_markdown(projects: list[dict[str, Any]]) -> str:
    lines = ["# RootPainter Project Audit", ""]
    for project in projects:
        lines.extend(
            [
                f"## {project['project_name']}",
                "",
                f"- Project: `{project['project_dir']}`",
                f"- Dataset: `{project.get('dataset')}`",
                f"- Declared/dataset images: {project['declared_images']} / {project.get('dataset_images')}",
                f"- Annotations (train/val): {project['annotation_train']} / {project['annotation_val']}",
                f"- Segmentations: {project['segmentations_png']}",
                f"- Models: {project['models']}",
                f"- Corrective metric rows: {project['corrective_metric_rows']}",
                f"- Measurement files: {len(project['measurement_files'])}",
                f"- Analysis-ready by file counts: **{project['analysis_ready_by_file_counts']}**",
            ]
        )
        if project["errors"]:
            lines.append("- Errors:")
            lines.extend(f"  - {item}" for item in project["errors"])
        if project["warnings"]:
            lines.append("- Warnings:")
            lines.extend(f"  - {item}" for item in project["warnings"])
        if project["metric_files"]:
            lines.append("- Corrective metrics:")
            for metric_file in project["metric_files"]:
                lines.extend(format_metric_summary(metric_file))
        if project["measurement_files"]:
            lines.append("- Measurement files:")
            lines.extend(
                f"  - `{path}`" for path in project["measurement_files"]
            )
        lines.append("")
    lines.extend(
        [
            "`analysis_ready_by_file_counts` checks artifact presence only. It does not",
            "establish model validity, annotation completeness, statistical independence,",
            "or correctness of pixel-to-physical-unit conversion.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    location = parser.add_mutually_exclusive_group()
    location.add_argument("--sync-dir", type=Path)
    location.add_argument("--project", type=Path)
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args()

    try:
        if args.project:
            project_dir = args.project.expanduser().resolve()
            sync_dir = (
                project_dir.parent.parent
                if project_dir.parent.name == "projects"
                else None
            )
            projects = [audit_project(project_dir, sync_dir)]
        else:
            sync_dir = (args.sync_dir or load_sync_from_settings()).expanduser().resolve()
            projects = [audit_project(path, sync_dir) for path in discover_projects(sync_dir)]
            if not projects:
                raise FileNotFoundError(
                    f"No projects containing a .seg_proj file under {sync_dir / 'projects'}"
                )
    except Exception as exc:
        parser.error(str(exc))

    report = render_markdown(projects)
    print(report)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"projects": projects}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
