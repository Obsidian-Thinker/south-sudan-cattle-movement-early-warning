#!/usr/bin/env python3
"""Prepare private South Sudan extracts from UCDP downloads.

This script never expands the global GED archive into the repository. It
streams the CSV member from the ZIP, filters South Sudan, and writes private
derived files plus a provenance manifest. The raw UCDP downloads and derived
files should remain outside Git unless the applicable terms explicitly permit
sharing them.

The outputs are intentionally separate by role:

* UCDP GED v26.1: final event data for 2021-2025 validation/holdout work.
* UCDP Candidate v26.0.7: provisional 2026 monitoring only.
* Organized Violence Country-Year v26.1: national annual cross-check.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
from itertools import chain
import json
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable
from zipfile import ZipFile


GED_MEMBER = "GEDEvent_v26_1.csv"
COUNTRY_YEAR_MEMBER = "OrganizedViolenceCYDataSet26_1.csv"
SOUTH_SUDAN_NAME = "south sudan"
SOUTH_SUDAN_ISO3 = "SSD"
SOUTH_SUDAN_COUNTRY_ID = "626"
GED_REQUIRED_FIELDS = {
    "country",
    "country_id",
    "year",
    "date_end",
    "type_of_violence",
    "where_prec",
    "latitude",
    "longitude",
    "adm_1",
    "adm_2",
    "best",
}
COUNTRY_YEAR_REQUIRED_FIELDS = {"country", "country_id", "year"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalized_headers(headers: Iterable[str]) -> dict[str, str]:
    return {header.strip().lower(): header for header in headers}


def is_south_sudan(row: dict[str, str]) -> bool:
    country = row.get("country", "").strip().lower()
    iso3 = row.get("iso3", "").strip().upper()
    country_id = row.get("country_id", "").strip()
    return (
        country == SOUTH_SUDAN_NAME
        or iso3 == SOUTH_SUDAN_ISO3
        or country_id == SOUTH_SUDAN_COUNTRY_ID
    )


def year_in_range(row: dict[str, str], start_year: int, end_year: int) -> bool:
    try:
        year = int(row.get("year", ""))
    except ValueError as exc:
        raise ValueError(f"invalid year value: {row.get('year')!r}") from exc
    return start_year <= year <= end_year


def iter_zip_rows(archive_path: Path, member: str):
    with ZipFile(archive_path) as archive:
        names = archive.namelist()
        if member not in names:
            raise ValueError(
                f"{archive_path} does not contain {member}; available members: {names}"
            )
        with archive.open(member) as binary_handle:
            import io

            with io.TextIOWrapper(binary_handle, encoding="utf-8-sig", newline="") as text_handle:
                yield from csv.DictReader(text_handle)


def iter_csv_rows(path: Path):
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        yield from csv.DictReader(handle)


def write_filtered_events(
    rows,
    output: Path,
    source_label: str,
    source_version: str,
    start_year: int,
    end_year: int,
) -> dict[str, object]:
    iterator = iter(rows)
    try:
        first = next(iterator)
    except StopIteration as exc:
        raise ValueError(f"{source_label} contains no data rows") from exc
    headers = list(first.keys())
    normalized = normalized_headers(headers)
    missing = sorted(GED_REQUIRED_FIELDS - set(normalized))
    if missing:
        raise ValueError(f"{source_label} is missing columns: {', '.join(missing)}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output_headers = headers + ["source_dataset", "source_version"]
    counts_by_year: Counter[str] = Counter()
    counts_by_violence: Counter[str] = Counter()
    counts_by_precision: Counter[str] = Counter()
    total_rows = 0
    selected_rows = 0
    fatality_best = 0.0
    dates: list[str] = []

    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=output_headers, extrasaction="ignore")
        writer.writeheader()
        for row in chain((first,), iterator):
            total_rows += 1
            if not is_south_sudan(row) or not year_in_range(row, start_year, end_year):
                continue
            selected_rows += 1
            year = row[normalized["year"]]
            violence = row[normalized["type_of_violence"]]
            precision = row[normalized["where_prec"]]
            counts_by_year[year] += 1
            counts_by_violence[violence] += 1
            counts_by_precision[precision] += 1
            try:
                fatality_best += float(row[normalized["best"]] or 0)
            except ValueError as exc:
                raise ValueError(f"invalid best fatality value: {row[normalized['best']]!r}") from exc
            if row[normalized["date_end"]]:
                dates.append(row[normalized["date_end"]])
            row["source_dataset"] = source_label
            row["source_version"] = source_version
            writer.writerow(row)

    return {
        "source_dataset": source_label,
        "source_version": source_version,
        "source_rows_scanned": total_rows,
        "selected_rows": selected_rows,
        "rows_by_year": dict(sorted(counts_by_year.items())),
        "rows_by_type_of_violence": dict(sorted(counts_by_violence.items())),
        "rows_by_where_precision": dict(sorted(counts_by_precision.items())),
        "best_fatalities_sum": int(fatality_best) if fatality_best.is_integer() else fatality_best,
        "date_end_min": min(dates) if dates else None,
        "date_end_max": max(dates) if dates else None,
        "output": str(output),
        "output_sha256": sha256(output),
    }


def write_filtered_country_year(
    rows,
    output: Path,
    start_year: int,
    end_year: int,
) -> dict[str, object]:
    iterator = iter(rows)
    try:
        first = next(iterator)
    except StopIteration as exc:
        raise ValueError("country-year source contains no data rows") from exc
    headers = list(first.keys())
    normalized = normalized_headers(headers)
    missing = sorted(COUNTRY_YEAR_REQUIRED_FIELDS - set(normalized))
    if missing:
        raise ValueError(f"country-year source is missing columns: {', '.join(missing)}")

    output.parent.mkdir(parents=True, exist_ok=True)
    output_headers = headers + ["source_dataset", "source_version"]
    selected_rows = 0
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=output_headers, extrasaction="ignore")
        writer.writeheader()
        for row in chain((first,), iterator):
            if not is_south_sudan(row) or not year_in_range(row, start_year, end_year):
                continue
            selected_rows += 1
            row["source_dataset"] = "UCDP Organized Violence Country-Year"
            row["source_version"] = "26.1"
            writer.writerow(row)

    return {
        "source_dataset": "UCDP Organized Violence Country-Year",
        "source_version": "26.1",
        "selected_rows": selected_rows,
        "year_range": [start_year, end_year],
        "output": str(output),
        "output_sha256": sha256(output),
    }


def saturday_week_start(value: str) -> date:
    """Map a UCDP event date to the ACLED-compatible Saturday week."""

    event_date = date.fromisoformat(value.strip()[:10])
    return event_date - timedelta(days=(event_date.weekday() - 5) % 7)


def admin_slug(value: str) -> str:
    return "-".join("".join(character if character.isalnum() else " " for character in value).split()).lower()


def write_weekly_admin1(
    event_file: Path,
    output: Path,
    high_precision_only: bool = False,
) -> dict[str, object]:
    """Aggregate filtered GED events to the repository's weekly Admin 1 shape."""

    grouped: dict[tuple[str, date], dict[str, object]] = {}
    skipped_no_admin1 = 0
    skipped_low_precision = 0
    source_rows = 0
    with event_file.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            source_rows += 1
            admin_name = (row.get("adm_1") or "").strip()
            if not admin_name:
                skipped_no_admin1 += 1
                continue
            try:
                precision = int(row.get("where_prec", ""))
            except ValueError as exc:
                raise ValueError(f"invalid where_prec value: {row.get('where_prec')!r}") from exc
            if high_precision_only and precision > 3:
                skipped_low_precision += 1
                continue
            period_start = saturday_week_start(row["date_end"])
            key = (admin_name, period_start)
            record = grouped.setdefault(
                key,
                {
                    "event_count": 0,
                    "fatalities": 0.0,
                    "event_types": set(),
                    "precision_values": set(),
                },
            )
            record["event_count"] += 1
            record["fatalities"] += float(row.get("best") or 0)
            record["event_types"].add(row.get("type_of_violence", ""))
            record["precision_values"].add(str(precision))

    output.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "admin_unit_id",
        "admin_unit_name",
        "admin_level",
        "period_start",
        "period_end",
        "event_count",
        "fatalities",
        "source_event_types",
        "source_dataset",
        "source_version",
        "where_precision_values",
    ]
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for (admin_name, period_start), record in sorted(grouped.items()):
            fatalities = record["fatalities"]
            writer.writerow(
                {
                    "admin_unit_id": f"UCDP-ADM1-{admin_slug(admin_name)}",
                    "admin_unit_name": admin_name,
                    "admin_level": "admin1",
                    "period_start": period_start.isoformat(),
                    "period_end": (period_start + timedelta(days=6)).isoformat(),
                    "event_count": record["event_count"],
                    "fatalities": int(fatalities) if fatalities.is_integer() else fatalities,
                    "source_event_types": ";".join(sorted(record["event_types"])),
                    "source_dataset": "UCDP Georeferenced Event Dataset",
                    "source_version": "26.1",
                    "where_precision_values": ";".join(sorted(record["precision_values"])),
                }
            )

    return {
        "source_rows": source_rows,
        "output_rows": len(grouped),
        "admin1_units": sorted({key[0] for key in grouped}),
        "skipped_no_admin1": skipped_no_admin1,
        "skipped_low_precision": skipped_low_precision,
        "high_precision_only": high_precision_only,
        "output": str(output),
        "output_sha256": sha256(output),
    }


def compare_annual_fatalities(event_file: Path, country_year_file: Path) -> dict[str, object]:
    """Cross-check GED best fatalities against the country-year dataset."""

    ged_totals: Counter[str] = Counter()
    with event_file.open("r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            ged_totals[row["year"]] += float(row.get("best") or 0)

    country_year_totals: dict[str, float] = {}
    with country_year_file.open("r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            field = "cumulative_total_deaths_in_orgvio_best"
            country_year_totals[row["year"]] = float(row[field] or 0)

    comparison = {}
    for year in sorted(set(ged_totals) | set(country_year_totals)):
        ged_value = ged_totals.get(year, 0.0)
        country_year_value = country_year_totals.get(year, 0.0)
        comparison[year] = {
            "ged_best_fatalities": int(ged_value) if ged_value.is_integer() else ged_value,
            "country_year_best_fatalities": int(country_year_value)
            if country_year_value.is_integer()
            else country_year_value,
            "matches": ged_value == country_year_value,
        }
    return comparison


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ged-zip", type=Path, required=True)
    parser.add_argument("--candidate-csv", type=Path, required=True)
    parser.add_argument("--country-year-zip", type=Path, required=True)
    parser.add_argument("--ged-codebook", type=Path, default=Path("ged261.pdf"))
    parser.add_argument(
        "--candidate-codebook",
        type=Path,
        default=Path("ucdp-candidate-codebook1.5.pdf"),
    )
    parser.add_argument(
        "--country-year-codebook",
        type=Path,
        default=Path("UCDP_OrganizedViolenceCY_Codebook_261.pdf"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("data/private/ucdp"))
    parser.add_argument("--start-year", type=int, default=2021)
    parser.add_argument("--end-year", type=int, default=2025)
    parser.add_argument("--candidate-year", type=int, default=2026)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.start_year > args.end_year:
        raise ValueError("--start-year must not be later than --end-year")
    for path in (args.ged_zip, args.candidate_csv, args.country_year_zip):
        if not path.is_file():
            raise FileNotFoundError(path)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, object] = {
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "country": "South Sudan",
        "country_id": SOUTH_SUDAN_COUNTRY_ID,
        "source_files": {
            str(args.ged_zip): sha256(args.ged_zip),
            str(args.candidate_csv): sha256(args.candidate_csv),
            str(args.country_year_zip): sha256(args.country_year_zip),
        },
        "codebooks": {},
        "outputs": {},
    }
    for codebook in (args.ged_codebook, args.candidate_codebook, args.country_year_codebook):
        if codebook.is_file():
            manifest["codebooks"][str(codebook)] = sha256(codebook)

    manifest["outputs"]["ged"] = write_filtered_events(
        iter_zip_rows(args.ged_zip, GED_MEMBER),
        args.output_dir / "ucdp_south_sudan_ged_2021_2025.csv",
        "UCDP Georeferenced Event Dataset",
        "26.1",
        args.start_year,
        args.end_year,
    )
    manifest["outputs"]["candidate"] = write_filtered_events(
        iter_csv_rows(args.candidate_csv),
        args.output_dir / "ucdp_south_sudan_candidate_2026.csv",
        "UCDP Candidate Events Dataset",
        "26.0.7",
        args.candidate_year,
        args.candidate_year,
    )
    country_year_output = args.output_dir / "ucdp_south_sudan_organized_violence_country_year_2021_2025.csv"
    manifest["outputs"]["country_year"] = write_filtered_country_year(
        iter_zip_rows(args.country_year_zip, COUNTRY_YEAR_MEMBER),
        country_year_output,
        args.start_year,
        args.end_year,
    )
    ged_output = args.output_dir / "ucdp_south_sudan_ged_2021_2025.csv"
    manifest["outputs"]["ged_weekly_admin1"] = write_weekly_admin1(
        ged_output,
        args.output_dir / "ucdp_south_sudan_ged_admin1_weekly_2021_2025.csv",
    )
    manifest["outputs"]["ged_weekly_admin1_high_precision"] = write_weekly_admin1(
        ged_output,
        args.output_dir / "ucdp_south_sudan_ged_admin1_weekly_2021_2025_high_precision.csv",
        high_precision_only=True,
    )
    manifest["annual_fatality_crosscheck"] = compare_annual_fatalities(
        ged_output,
        country_year_output,
    )

    manifest_path = args.output_dir / "ucdp_south_sudan_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)
