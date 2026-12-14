#!/usr/bin/env python3
"""Summarize RootPainter measurements and join optional sample metadata."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any


def normalize_name(value: str) -> str:
    return Path(value.strip()).stem.casefold()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def finite_float(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) else None


def quartiles(values: list[float]) -> tuple[float, float]:
    if len(values) == 1:
        return values[0], values[0]
    q = statistics.quantiles(values, n=4, method="inclusive")
    return q[0], q[2]


def two_group_tests(
    left: list[float], right: list[float]
) -> tuple[dict[str, float] | None, str | None]:
    if len(left) < 2 or len(right) < 2:
        return None, "Each group needs at least two values for tests."
    try:
        from scipy import stats  # type: ignore
    except Exception:
        return None, "SciPy is unavailable; descriptive summaries only."

    welch = stats.ttest_ind(left, right, equal_var=False, nan_policy="raise")
    rank = stats.mannwhitneyu(left, right, alternative="two-sided")
    mean_diff = statistics.fmean(left) - statistics.fmean(right)
    variance_left = statistics.variance(left)
    variance_right = statistics.variance(right)
    standard_error = math.sqrt(variance_left / len(left) + variance_right / len(right))
    df_numerator = (variance_left / len(left) + variance_right / len(right)) ** 2
    df_denominator = (
        (variance_left / len(left)) ** 2 / (len(left) - 1)
        + (variance_right / len(right)) ** 2 / (len(right) - 1)
    )
    degrees = df_numerator / df_denominator if df_denominator else math.nan
    if standard_error and math.isfinite(degrees):
        critical = float(stats.t.ppf(0.975, degrees))
        ci_low = mean_diff - critical * standard_error
        ci_high = mean_diff + critical * standard_error
    else:
        ci_low = ci_high = math.nan
    return {
        "welch_t": float(welch.statistic),
        "welch_p": float(welch.pvalue),
        "rank_u": float(rank.statistic),
        "rank_p": float(rank.pvalue),
        "mean_difference": mean_diff,
        "difference_ci_low": ci_low,
        "difference_ci_high": ci_high,
        "welch_df": degrees,
    }, None


def summarize(values: list[float]) -> dict[str, float]:
    q1, q3 = quartiles(values)
    return {
        "n": float(len(values)),
        "mean": statistics.fmean(values),
        "sd": statistics.stdev(values) if len(values) > 1 else math.nan,
        "median": statistics.median(values),
        "q1": q1,
        "q3": q3,
        "min": min(values),
        "max": max(values),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measurements", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--measurement-column")
    parser.add_argument("--group-column", default="group")
    parser.add_argument("--file-column", default="file_name")
    parser.add_argument(
        "--pixel-size",
        type=float,
        help="Physical size of one pixel in the measurement's desired unit.",
    )
    parser.add_argument(
        "--unit-label",
        default="physical units",
        help="Label used when displaying pixel-size-converted values.",
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--csv-output", type=Path)
    args = parser.parse_args()

    measurement_rows = read_rows(args.measurements)
    if not measurement_rows:
        parser.error("No measurement rows found.")
    columns = list(measurement_rows[0])
    if args.measurement_column:
        if args.measurement_column not in columns:
            parser.error(f"Column {args.measurement_column!r} not present.")
        measurement_column = args.measurement_column
    else:
        candidates = [
            "length_pixels",
            "diameter",
            "area",
            "perimeter",
            "eccentricity",
            "count",
        ]
        measurement_column = next(
            (column for column in candidates if column in columns), None
        )
        if measurement_column is None:
            parser.error(
                "Could not infer a measurement column; use --measurement-column."
            )
    if args.file_column not in columns:
        parser.error(f"Measurement file lacks {args.file_column!r}.")

    metadata_by_file: dict[str, str] = {}
    metadata_warnings: list[str] = []
    if args.metadata:
        metadata_rows = read_rows(args.metadata)
        if not metadata_rows:
            parser.error("Metadata CSV has no rows.")
        metadata_columns = list(metadata_rows[0])
        if args.file_column not in metadata_columns:
            parser.error(f"Metadata file lacks {args.file_column!r}.")
        if args.group_column not in metadata_columns:
            parser.error(f"Metadata file lacks {args.group_column!r}.")
        for row in metadata_rows:
            key = normalize_name(row[args.file_column])
            group = (row.get(args.group_column) or "").strip() or "unassigned"
            if key in metadata_by_file and metadata_by_file[key] != group:
                metadata_warnings.append(
                    f"Conflicting metadata for {key}; first value retained."
                )
            else:
                metadata_by_file[key] = group

    grouped: dict[str, list[float]] = defaultdict(list)
    missing_metadata = 0
    invalid_values = 0
    for row in measurement_rows:
        value = finite_float(row.get(measurement_column))
        if value is None:
            invalid_values += 1
            continue
        key = normalize_name(row[args.file_column])
        if args.metadata:
            group = metadata_by_file.get(key)
            if group is None:
                missing_metadata += 1
                continue
        else:
            group = "all"
        grouped[group].append(value)

    if not grouped:
        parser.error("No numeric measurements remained after metadata joining.")

    summaries = {group: summarize(values) for group, values in sorted(grouped.items())}
    tests = None
    test_note = None
    test_groups = None
    if len(grouped) == 2:
        test_groups = sorted(grouped)
        tests, test_note = two_group_tests(
            grouped[test_groups[0]], grouped[test_groups[1]]
        )
    elif len(grouped) > 2:
        test_note = (
            "More than two groups: no automatic omnibus test was selected; "
            "choose the model from the experimental design."
        )

    lines = [
        "# RootPainter Measurement Summary",
        "",
        f"- Measurements: `{args.measurements}`",
        f"- Measurement column: `{measurement_column}`",
        f"- Metadata: `{args.metadata}`" if args.metadata else "- Metadata: none",
        f"- Rows read: {len(measurement_rows)}",
        f"- Invalid numeric values: {invalid_values}",
    ]
    if args.metadata:
        lines.append(f"- Rows missing metadata join: {missing_metadata}")
    lines.extend(
        [
            "",
            "## Group summaries",
            "",
            "| Group | N | Mean | SD | Median | IQR | Min | Max |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for group, summary in summaries.items():
        lines.append(
            f"| {group} | {int(summary['n'])} | {summary['mean']:.6g} | "
            f"{summary['sd']:.6g} | {summary['median']:.6g} | "
            f"{summary['q1']:.6g} to {summary['q3']:.6g} | "
            f"{summary['min']:.6g} | {summary['max']:.6g} |"
        )

    if args.pixel_size is not None:
        if args.pixel_size <= 0:
            parser.error("--pixel-size must be positive.")
        if measurement_column == "length_pixels":
            unit_factor = args.pixel_size
            lines.extend(["", "## Physical-unit check", ""])
            lines.append(
                f"Length values were converted with factor `{unit_factor}` "
                f"and are shown in `{args.unit_label}`."
            )
            lines.extend(
                [
                    "",
                    f"| Group | N | Mean ({args.unit_label}) | SD ({args.unit_label}) | Median ({args.unit_label}) |",
                    "|---|---:|---:|---:|---:|",
                ]
            )
            for group, values in sorted(grouped.items()):
                converted = [value * unit_factor for value in values]
                summary = summarize(converted)
                lines.append(
                    f"| {group} | {int(summary['n'])} | {summary['mean']:.6g} | "
                    f"{summary['sd']:.6g} | {summary['median']:.6g} |"
                )
        elif measurement_column == "area":
            lines.extend(["", "## Physical-unit check", ""])
            lines.append(
                f"Area requires the squared factor `{args.pixel_size ** 2}`; "
                "the script did not substitute converted values automatically."
            )
        else:
            lines.extend(["", "## Physical-unit check", ""])
            lines.append(
                "The supplied pixel size was not automatically applied to this "
                "measurement type. Document the valid conversion explicitly."
            )

    lines.extend(["", "## Interpretation", ""])
    if tests and test_groups:
        left, right = test_groups
        direction = "+" if tests["mean_difference"] >= 0 else ""
        lines.append(
            f"Treating rows as independent, `{left}` minus `{right}` had a mean "
            f"difference of {direction}{tests['mean_difference']:.6g} "
            f"(Welch 95% CI {tests['difference_ci_low']:.6g} to "
            f"{tests['difference_ci_high']:.6g}); Welch p={tests['welch_p']:.6g}; "
            f"Mann-Whitney p={tests['rank_p']:.6g}."
        )
        if tests["welch_p"] >= 0.05 and tests["rank_p"] >= 0.05:
            lines.append(
                "Neither test crossed the nominal 0.05 threshold; this is not "
                "evidence of equivalence."
            )
        lines.append(
            "If rows share plants, plots, or repeated images, the tests above "
            "ignore pseudoreplication and must not be treated as confirmatory."
        )
        lines.append(
            "No correction for multiple outcomes or multiple comparisons was applied."
        )
    else:
        lines.append(test_note or "Only descriptive summaries were produced.")
    lines.append(
        "This result describes the supplied image measurements; it does not by "
        "itself establish a biological mechanism or field-scale effect."
    )

    report = "\n".join(lines) + "\n"
    print(report)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    if args.csv_output:
        args.csv_output.parent.mkdir(parents=True, exist_ok=True)
        fields = ["group", "n", "mean", "sd", "median", "q1", "q3", "min", "max"]
        with args.csv_output.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for group, summary in summaries.items():
                writer.writerow({"group": group, **summary})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
