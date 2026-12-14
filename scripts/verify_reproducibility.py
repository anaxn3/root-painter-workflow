#!/usr/bin/env python3
"""Verify the packaged RootPainter review across a clean temporary workspace."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "review"
CASE_ZIP = REVIEW / "case_data" / "towers_750_training.zip"
EXPECTED_MD5 = "bAA1963524602f9d32766f9014b64017".lower()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run(command: list[str], cwd: Path | None = None) -> None:
    rendered = " ".join(command)
    print(f"$ {rendered}")
    subprocess.run(command, cwd=cwd or ROOT, check=True)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_csv(path: Path) -> None:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    if not rows or not rows[0]:
        raise AssertionError(f"CSV is empty or has no header: {path}")


def validate_html(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    required = [
        "<html lang=\"zh-CN\">",
        "<title>RootPainter 课题分析复盘</title>",
        'id="report"',
        'id="methods"',
        'id="reproducibility"',
        "case_analysis/representative_contact_sheet.jpg",
    ]
    missing = [item for item in required if item not in text]
    if missing:
        raise AssertionError(f"HTML is missing required content: {missing}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--log",
        type=Path,
        default=REVIEW / "logs" / "reproducibility_check.log",
    )
    args = parser.parse_args()

    required_files = [
        ROOT / "SKILL.md",
        ROOT / "README.md",
        ROOT / "requirements-review.txt",
        REVIEW / "report.html",
        REVIEW / "REPORT_ZH.md",
        REVIEW / "METHOD_REVIEW_ZH.md",
        REVIEW / "REPRODUCIBILITY_ZH.md",
        REVIEW / "case_analysis" / "evidence_chain.csv",
        REVIEW / "case_analysis" / "case_summary.json",
        REVIEW / "case_analysis" / "pipeline_audit.json",
        CASE_ZIP,
    ]
    missing = [str(path) for path in required_files if not path.is_file()]
    if missing:
        raise SystemExit(f"Missing required files: {missing}")

    print("# RootPainter Review Reproducibility Check")
    print(f"Repository: {ROOT}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"Case SHA256: {sha256(CASE_ZIP)}")
    actual_md5 = md5(CASE_ZIP)
    print(f"Case MD5: {actual_md5}")
    if actual_md5 != EXPECTED_MD5:
        raise AssertionError(f"Unexpected case checksum: {actual_md5}")

    for path in ROOT.rglob("*.json"):
        if ".git" not in path.parts:
            read_json(path)
    for path in ROOT.rglob("*.csv"):
        if ".git" not in path.parts:
            validate_csv(path)
    validate_html(REVIEW / "report.html")
    print("Static file validation: OK")

    with tempfile.TemporaryDirectory(prefix="rootpainter-review-") as temp_name:
        temp = Path(temp_name)
        extracted = temp / "case"
        with zipfile.ZipFile(CASE_ZIP) as archive:
            archive.extractall(extracted)
        dataset = extracted / "towers_750_training"
        image_count = len(list(dataset.glob("*.jpg")))
        if image_count != 200:
            raise AssertionError(f"Expected 200 case images, found {image_count}")
        print(f"Case extraction: OK ({image_count} images)")

        generated_summary = temp / "case_summary"
        run(
            [
                sys.executable,
                str(REVIEW / "scripts" / "analyze_public_case.py"),
                "--dataset-dir",
                str(dataset),
                "--output-dir",
                str(generated_summary),
                "--representatives",
                "8",
            ]
        )
        expected_summary = read_json(REVIEW / "case_analysis" / "case_summary.json")
        actual_summary = read_json(generated_summary / "case_summary.json")
        for key in ("source_images", "dimensions", "date_prefix_counts"):
            if actual_summary[key] != expected_summary[key]:
                raise AssertionError(f"Case summary mismatch for {key}")
        print("Case statistics reproduction: OK")

        selftest = temp / "pipeline_selftest"
        run(
            [
                sys.executable,
                str(REVIEW / "scripts" / "build_pipeline_selftest.py"),
                "--source-dir",
                str(dataset),
                "--output-dir",
                str(selftest),
            ]
        )
        audit_json = temp / "pipeline_audit.json"
        run(
            [
                sys.executable,
                str(ROOT / "scripts" / "audit_project.py"),
                "--sync-dir",
                str(selftest / "sync"),
                "--json-out",
                str(audit_json),
            ]
        )
        audit = read_json(audit_json)["projects"][0]
        if audit["declared_images"] != 8 or not audit["analysis_ready_by_file_counts"]:
            raise AssertionError(f"Unexpected self-test audit: {audit}")
        print("Project audit reproduction: OK")

        measurement_summary = temp / "pipeline_measurement_summary.md"
        run(
            [
                sys.executable,
                str(ROOT / "scripts" / "summarize_measurements.py"),
                "--measurements",
                str(selftest / "sync" / "projects" / "pipeline_selftest" / "results" / "lengths.csv"),
                "--metadata",
                str(selftest / "metadata.csv"),
                "--output",
                str(measurement_summary),
            ]
        )
        if "selftest" not in measurement_summary.read_text(encoding="utf-8"):
            raise AssertionError("Measurement summary does not contain the selftest group")
        print("Measurement summary reproduction: OK")

        generated_html = temp / "report.html"
        run(
            [
                sys.executable,
                str(REVIEW / "scripts" / "build_report_html.py"),
                "--root",
                str(REVIEW),
                "--output",
                str(generated_html),
            ]
        )
        validate_html(generated_html)
        print("HTML reproduction: OK")

    print("RootPainter trainer execution: SKIPPED (separate GPU/Python environment required)")
    print("Biological treatment inference: SKIPPED (no real biochar treatment dataset)")
    print("REPRODUCIBILITY CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
