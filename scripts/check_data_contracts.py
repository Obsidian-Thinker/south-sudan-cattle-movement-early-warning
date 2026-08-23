#!/usr/bin/env python3
"""Validate private input exports before they are normalized or imported.

This tool checks structure and basic value safety only. It does not establish
that a source is accurate, licensed, representative, or suitable as a model
label. Keep restricted source files outside Git and run this tool on a copy.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


CONTRACTS = {
    "aggregate-conflict": {
        "required": {
            "admin_unit_id",
            "admin_unit_name",
            "admin_level",
            "period_start",
            "event_count",
            "fatalities",
        },
        "key": ("admin_unit_id", "period_start"),
    },
    "news-context": {
        "required": {
            "article_id",
            "source",
            "url",
            "published_date",
            "admin_unit_id",
            "topic",
            "signal_type",
            "evidence_confidence",
            "is_retrospective",
        },
        "key": ("article_id",),
    },
    "cattle-observations": {
        "required": {
            "observation_id",
            "date",
            "observation_type",
            "longitude",
            "latitude",
        },
        "key": ("observation_id",),
    },
}


def _parse_iso_date(value: str, field: str, row_number: int) -> str | None:
    try:
        date.fromisoformat(value.strip()[:10])
    except (AttributeError, TypeError, ValueError):
        return f"row {row_number}: {field} must be an ISO date (YYYY-MM-DD)"
    return None


def _parse_nonnegative_number(value: str, field: str, row_number: int) -> str | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return f"row {row_number}: {field} must be numeric"
    if parsed < 0:
        return f"row {row_number}: {field} must be non-negative"
    return None


def _parse_nonnegative_integer(value: str, field: str, row_number: int) -> str | None:
    error = _parse_nonnegative_number(value, field, row_number)
    if error:
        return error
    if float(value) != int(float(value)):
        return f"row {row_number}: {field} must be an integer"
    return None


def _parse_coordinate(value: str, field: str, row_number: int, lower: float, upper: float) -> str | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return f"row {row_number}: {field} must be numeric"
    if not lower <= parsed <= upper:
        return f"row {row_number}: {field} must be between {lower} and {upper}"
    return None


def _validate_rows(contract: str, rows: list[dict[str, str | None]]) -> list[str]:
    errors: list[str] = []
    seen: set[tuple[str, ...]] = set()
    key_fields = CONTRACTS[contract]["key"]

    for row_number, row in enumerate(rows, start=2):
        key = tuple((row.get(field) or "").strip() for field in key_fields)
        if any(not value for value in key):
            errors.append(f"row {row_number}: key fields {key_fields} cannot be empty")
        elif key in seen:
            errors.append(f"row {row_number}: duplicate key {key}")
        seen.add(key)

        if contract == "aggregate-conflict":
            for field in ("period_start", "period_end"):
                if row.get(field):
                    error = _parse_iso_date(row[field], field, row_number)
                    if error:
                        errors.append(error)
            for field in ("event_count", "fatalities"):
                error = _parse_nonnegative_integer(row.get(field), field, row_number)
                if error:
                    errors.append(error)
            if not (row.get("admin_level") or "").strip():
                errors.append(f"row {row_number}: admin_level cannot be empty")

        elif contract == "news-context":
            error = _parse_iso_date(row.get("published_date"), "published_date", row_number)
            if error:
                errors.append(error)
            parsed_url = urlparse((row.get("url") or "").strip())
            if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
                errors.append(f"row {row_number}: url must be an absolute http(s) URL")
            try:
                confidence = float(row.get("evidence_confidence"))
                if not 0 <= confidence <= 1:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"row {row_number}: evidence_confidence must be between 0 and 1")
            if (row.get("is_retrospective") or "").strip().lower() not in {
                "true",
                "false",
                "0",
                "1",
            }:
                errors.append(f"row {row_number}: is_retrospective must be true/false or 0/1")
            for field in ("source", "admin_unit_id", "topic", "signal_type"):
                if not (row.get(field) or "").strip():
                    errors.append(f"row {row_number}: {field} cannot be empty")

        elif contract == "cattle-observations":
            error = _parse_iso_date(row.get("date"), "date", row_number)
            if error:
                errors.append(error)
            error = _parse_coordinate(row.get("longitude"), "longitude", row_number, -180, 180)
            if error:
                errors.append(error)
            error = _parse_coordinate(row.get("latitude"), "latitude", row_number, -90, 90)
            if error:
                errors.append(error)
            if row.get("weight"):
                try:
                    weight = float(row["weight"])
                    if not 0 <= weight <= 1:
                        raise ValueError
                except (TypeError, ValueError):
                    errors.append(f"row {row_number}: weight must be between 0 and 1")
            if not (row.get("observation_type") or "").strip():
                errors.append(f"row {row_number}: observation_type cannot be empty")

    return errors


def validate_file(path: str | Path, contract: str) -> list[str]:
    """Return validation errors for *path* under the named contract."""

    path = Path(path)
    if contract not in CONTRACTS:
        return [f"unknown contract: {contract}"]
    if not path.exists():
        return [f"file does not exist: {path}"]

    try:
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            headers = set(reader.fieldnames or [])
            required = CONTRACTS[contract]["required"]
            missing = sorted(required - headers)
            if missing:
                return [f"missing required columns: {', '.join(missing)}"]
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        return [f"could not read CSV: {exc}"]

    if not rows:
        return ["CSV contains no data rows"]
    return _validate_rows(contract, rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", choices=sorted(CONTRACTS), required=True)
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args(argv)

    errors = validate_file(args.csv_file, args.contract)
    if errors:
        print(f"INVALID ({args.contract}): {args.csv_file}")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"VALID ({args.contract}): {args.csv_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
