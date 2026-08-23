#!/usr/bin/env python3
"""Add transparent calendar-window flags to weekly aggregate labels."""

from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
from pathlib import Path


FEATURES = [
    "calendar_any",
    "calendar_national_holiday",
    "calendar_religious_period",
    "calendar_political_milestone",
    "calendar_cattle_migration_season",
    "ramadan_active",
    "eid_al_fitr_active",
    "eid_al_adha_active",
    "dry_season_migration_active",
    "election_window_active",
    "calendar_event_count",
    "calendar_event_names",
]


def parse_day(value: str) -> date:
    return date.fromisoformat(value[:10])


def load_events(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    required = {"event_name", "event_type", "start_date", "end_date", "geo_scope"}
    missing = sorted(required - set(rows[0] if rows else []))
    if missing:
        raise ValueError(f"calendar is missing columns: {', '.join(missing)}")
    return rows


def scope_matches(event_scope: str, admin_name: str) -> bool:
    normalized = event_scope.strip().lower()
    return normalized in {"national", "south sudan"} or admin_name.strip().lower() in {
        part.strip().lower() for part in normalized.split(";")
    }


def feature_values(label: dict[str, str], events: list[dict[str, str]], window_before: int, window_after: int) -> dict[str, str]:
    period_start = parse_day(label["period_start"])
    period_end = parse_day(label.get("period_end") or label["period_start"])
    admin_name = label.get("admin_unit_name", "")
    matched: list[dict[str, str]] = []
    for event in events:
        if not scope_matches(event["geo_scope"], admin_name):
            continue
        event_before = window_before
        event_after = window_after
        if event["event_type"] == "political_milestone":
            # Election preparation and uncertainty are likely to matter before
            # the nominal date. This is a test window, not a causal claim.
            event_before = max(event_before, 90)
            event_after = max(event_after, 30)
        start = parse_day(event["start_date"]) - timedelta(days=event_before)
        end = parse_day(event["end_date"]) + timedelta(days=event_after)
        if start <= period_end and end >= period_start:
            matched.append(event)

    values = {feature: "0" for feature in FEATURES}
    values["calendar_event_count"] = str(len(matched))
    values["calendar_any"] = "1" if matched else "0"
    values["calendar_event_names"] = ";".join(sorted({event["event_name"] for event in matched}))
    for event in matched:
        kind = event["event_type"]
        if kind == "national_holiday":
            values["calendar_national_holiday"] = "1"
        if kind in {"religious_period", "religious_holiday"}:
            values["calendar_religious_period"] = "1"
        if kind == "political_milestone":
            values["calendar_political_milestone"] = "1"
            values["election_window_active"] = "1"
        if kind == "cattle_migration_season":
            values["calendar_cattle_migration_season"] = "1"
            values["dry_season_migration_active"] = "1"
        if event["event_name"] == "Ramadan":
            values["ramadan_active"] = "1"
        if event["event_name"] == "Eid al-Fitr":
            values["eid_al_fitr_active"] = "1"
        if event["event_name"] == "Eid al-Adha":
            values["eid_al_adha_active"] = "1"
    return values


def add_features(label_path: Path, calendar_path: Path, output_path: Path, window_before: int, window_after: int) -> int:
    events = load_events(calendar_path)
    with label_path.open(newline="", encoding="utf-8") as handle:
        labels = list(csv.DictReader(handle))
    if not labels:
        raise ValueError("label CSV contains no rows")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(labels[0]) + FEATURES)
        writer.writeheader()
        for label in labels:
            enriched = dict(label)
            enriched.update(feature_values(label, events, window_before, window_after))
            writer.writerow(enriched)
    return len(labels)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--calendar", type=Path, default=Path("data/special_events_2021_2026.csv"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--window-before", type=int, default=7)
    parser.add_argument("--window-after", type=int, default=7)
    args = parser.parse_args()
    if args.window_before < 0 or args.window_after < 0:
        parser.error("event windows must be non-negative")
    count = add_features(args.labels, args.calendar, args.output, args.window_before, args.window_after)
    print(f"Added calendar features to {count} rows at {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
