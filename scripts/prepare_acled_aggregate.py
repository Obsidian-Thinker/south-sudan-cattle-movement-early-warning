#!/usr/bin/env python3
"""Prepare ACLED aggregate XLSX exports without third-party packages.

The source workbook stays unchanged. This utility filters the Africa weekly
Admin 1 workbook to one country/date range, keeps political-violence event
types, aggregates event-type rows to week/Admin 1, and writes the repository's
canonical aggregate-conflict CSV contract. It can also compare annual totals
with ACLED's country-year workbook.

The generated CSV should remain in data/private/ unless the data-use terms
explicitly permit sharing. It is validation/context data, not event-level
coordinates and not a replacement for the GEE point-event asset.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable
from zipfile import ZipFile
from xml.etree import ElementTree as ET


MAIN_SHEET = "xl/worksheets/sheet1.xml"
SHARED_STRINGS = "xl/sharedStrings.xml"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
ROW_TAG = "{%s}row" % NS["m"]
CELL_TAG = "{%s}c" % NS["m"]
VALUE_TAG = "{%s}v" % NS["m"]
POLITICAL_VIOLENCE_TYPES = {
    "battles",
    "explosions/remote violence",
    "violence against civilians",
}
NORMALIZED_POLITICAL_VIOLENCE_TYPES = {item.lower() for item in POLITICAL_VIOLENCE_TYPES}
CANONICAL_FIELDS = [
    "admin_unit_id",
    "admin_unit_name",
    "admin_level",
    "period_start",
    "period_end",
    "event_count",
    "fatalities",
    "population_exposure_max",
    "centroid_latitude",
    "centroid_longitude",
    "source_event_types",
]


def column_index(reference: str) -> int:
    """Convert an XLSX cell reference such as C7 to a zero-based column."""

    letters = "".join(character for character in reference if character.isalpha())
    result = 0
    for character in letters.upper():
        result = result * 26 + ord(character) - ord("A") + 1
    return result - 1


def shared_strings(archive: ZipFile) -> list[str]:
    root = ET.fromstring(archive.read(SHARED_STRINGS))
    return [
        "".join(text.text or "" for text in item.iter("{%s}t" % NS["m"]))
        for item in root.findall("m:si", NS)
    ]


def workbook_rows(path: Path) -> Iterable[list[str]]:
    """Yield rows from a simple shared-string XLSX worksheet as strings."""

    with ZipFile(path) as archive:
        strings = shared_strings(archive)
        with archive.open(MAIN_SHEET) as handle:
            for _, row_element in ET.iterparse(handle, events=("end",)):
                if row_element.tag != ROW_TAG:
                    continue
                cells: dict[int, str] = {}
                for cell in row_element.findall("m:c", NS):
                    value = cell.find("m:v", NS)
                    raw = "" if value is None else (value.text or "")
                    if cell.get("t") == "s" and raw:
                        raw = strings[int(raw)]
                    cells[column_index(cell.get("r", "A1"))] = raw
                if cells:
                    width = max(cells) + 1
                    yield [cells.get(index, "") for index in range(width)]
                row_element.clear()


def parse_date_serial(value: str) -> date:
    """Convert ACLED's Excel date serial to a calendar date."""

    return (datetime(1899, 12, 30) + timedelta(days=float(value))).date()


def parse_number(value: str, field: str) -> float:
    if value is None or not value.strip():
        return 0.0
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be numeric, got {value!r}") from exc
    if number < 0:
        raise ValueError(f"{field} must be non-negative, got {value!r}")
    return number


def format_number(value: float) -> str:
    return str(int(value)) if value.is_integer() else str(value)


def saturday_week_starts(start: date, end: date) -> list[date]:
    """Return ACLED Saturday week starts intersecting the requested period."""

    first = start + timedelta(days=(5 - start.weekday()) % 7)
    values = []
    current = first
    while current <= end:
        values.append(current)
        current += timedelta(days=7)
    return values


def prepare(
    source: Path,
    output: Path,
    country: str,
    start: date,
    end: date,
) -> dict[str, int]:
    grouped: dict[tuple[str, str, date], dict[str, object]] = {}
    admin_units: dict[tuple[str, str], dict[str, str]] = {}
    source_rows = 0
    selected_rows = 0
    excluded_event_type_rows = 0

    row_iterator = iter(workbook_rows(source))
    try:
        headers = next(row_iterator)
    except StopIteration as exc:
        raise ValueError("source workbook contains no rows") from exc
    positions = {header.strip().upper(): index for index, header in enumerate(headers)}
    required = {
        "WEEK",
        "COUNTRY",
        "ADMIN1",
        "EVENT_TYPE",
        "EVENTS",
        "FATALITIES",
        "POPULATION_EXPOSURE",
        "ID",
        "CENTROID_LATITUDE",
        "CENTROID_LONGITUDE",
    }
    missing = sorted(required - positions.keys())
    if missing:
        raise ValueError(f"source workbook is missing columns: {', '.join(missing)}")

    def value(row: list[str], name: str) -> str:
        index = positions[name]
        return row[index] if index < len(row) else ""

    for row in row_iterator:
        source_rows += 1
        if value(row, "COUNTRY") != country:
            continue
        try:
            period_start = parse_date_serial(value(row, "WEEK"))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"invalid WEEK value in source row: {value(row, 'WEEK')!r}") from exc
        if not start <= period_start <= end:
            continue

        admin_name = value(row, "ADMIN1").strip()
        admin_id = value(row, "ID").strip()
        admin_units[(admin_id, admin_name)] = {
            "centroid_latitude": value(row, "CENTROID_LATITUDE"),
            "centroid_longitude": value(row, "CENTROID_LONGITUDE"),
        }
        event_type = value(row, "EVENT_TYPE").strip()
        if event_type.lower() not in NORMALIZED_POLITICAL_VIOLENCE_TYPES:
            excluded_event_type_rows += 1
            continue
        key = (admin_id, admin_name, period_start)
        record = grouped.setdefault(
            key,
            {
                "event_count": 0.0,
                "fatalities": 0.0,
                "population_exposure_max": 0.0,
                "centroid_latitude": value(row, "CENTROID_LATITUDE"),
                "centroid_longitude": value(row, "CENTROID_LONGITUDE"),
                "event_types": set(),
            },
        )
        record["event_count"] += parse_number(value(row, "EVENTS"), "EVENTS")
        record["fatalities"] += parse_number(value(row, "FATALITIES"), "FATALITIES")
        exposure = parse_number(value(row, "POPULATION_EXPOSURE"), "POPULATION_EXPOSURE")
        record["population_exposure_max"] = max(record["population_exposure_max"], exposure)
        record["event_types"].add(event_type)
        selected_rows += 1

    # The source only has rows for reported events. Densify the table so a
    # missing row means zero reported political-violence events rather than an
    # omitted observation. This is required for event/no-event validation.
    for (admin_id, admin_name), centroid in admin_units.items():
        for period_start in saturday_week_starts(start, end):
            grouped.setdefault(
                (admin_id, admin_name, period_start),
                {
                    "event_count": 0.0,
                    "fatalities": 0.0,
                    "population_exposure_max": 0.0,
                    "centroid_latitude": centroid["centroid_latitude"],
                    "centroid_longitude": centroid["centroid_longitude"],
                    "event_types": set(),
                },
            )

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CANONICAL_FIELDS)
        writer.writeheader()
        for (admin_id, admin_name, period_start), record in sorted(grouped.items(), key=lambda item: item[0]):
            writer.writerow(
                {
                    "admin_unit_id": f"SS-{admin_id}",
                    "admin_unit_name": admin_name,
                    "admin_level": "admin1",
                    "period_start": period_start.isoformat(),
                    "period_end": (period_start + timedelta(days=6)).isoformat(),
                    "event_count": format_number(record["event_count"]),
                    "fatalities": format_number(record["fatalities"]),
                    "population_exposure_max": format_number(record["population_exposure_max"]),
                    "centroid_latitude": record["centroid_latitude"],
                    "centroid_longitude": record["centroid_longitude"],
                    "source_event_types": ";".join(sorted(record["event_types"])),
                }
            )

    return {
        "source_rows": source_rows,
        "selected_rows": selected_rows,
        "excluded_event_type_rows": excluded_event_type_rows,
        "output_rows": len(grouped),
    }


def read_country_year(path: Path, country: str) -> dict[int, int]:
    row_iterator = iter(workbook_rows(path))
    headers = next(row_iterator)
    positions = {header.strip().upper(): index for index, header in enumerate(headers)}
    required = {"COUNTRY", "YEAR", "EVENTS"}
    missing = sorted(required - positions.keys())
    if missing:
        raise ValueError(f"country-year workbook is missing columns: {', '.join(missing)}")
    values = {}
    for row in row_iterator:
        if row[positions["COUNTRY"]] != country:
            continue
        year = int(row[positions["YEAR"]])
        values[year] = int(parse_number(row[positions["EVENTS"]], "EVENTS"))
    return values


def read_prepared_annual(path: Path) -> dict[int, int]:
    values: dict[int, int] = defaultdict(int)
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            values[int(row["period_start"][:4])] += int(row["event_count"])
    return dict(values)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weekly", type=Path, required=True, help="Africa weekly Admin 1 XLSX")
    parser.add_argument("--output", type=Path, required=True, help="Canonical private CSV output")
    parser.add_argument("--annual", type=Path, help="Optional country-year political violence XLSX")
    parser.add_argument("--country", default="South Sudan")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2021, 1, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2024, 12, 31))
    args = parser.parse_args(argv)
    if args.end < args.start:
        parser.error("--end must not be before --start")

    summary = prepare(args.weekly, args.output, args.country, args.start, args.end)
    print(f"Prepared {summary['output_rows']} rows at {args.output}")
    print(f"Selected {summary['selected_rows']} political-violence source rows")
    print(f"Excluded {summary['excluded_event_type_rows']} non-political-violence country rows")

    if args.annual:
        annual = read_country_year(args.annual, args.country)
        prepared = read_prepared_annual(args.output)
        print("Annual cross-check: country-year file vs weekly Admin 1 aggregation")
        for year in range(args.start.year, args.end.year + 1):
            expected = annual.get(year, 0)
            observed = prepared.get(year, 0)
            status = "MATCH" if expected == observed else "CHECK"
            print(f"{year}: country-year={expected}, weekly-admin1={observed} [{status}]")
        print("Note: weekly values are assigned by Saturday week-start, and the two workbooks have different release dates;")
        print("      CHECK differences require review and are not automatically data errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
