#!/usr/bin/env python3
"""Build a sourced, hypothesis-only South Sudan event calendar.

Calendar rows are context features. They are not conflict labels and their
presence does not imply that an event causes violence. Islamic dates may vary
by local moon-sighting and public-holiday announcements, so the rows carry a
date-confidence field.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path


FIELDS = [
    "event_id",
    "event_name",
    "event_type",
    "start_date",
    "end_date",
    "geo_scope",
    "status",
    "date_confidence",
    "impact_hypothesis",
    "source_url",
    "source_note",
]
YEARS = range(2021, 2027)
MINISTRY_URL = "https://mictps.gov.ss/national-holidays/"
ISLAMIC_URLS = {
    2021: "https://www.timeanddate.com/holidays/south-sudan/2021",
    2022: "https://mol.gov.ss/sites/default/files/2022-10/Public%20Holidays%20Calendar%202022.pdf",
    2023: "https://www.islamiccal.com/en/gregorian-calendar/south_sudan/2023/",
    2024: "https://www.islamiccal.com/en/gregorian-calendar/south_sudan/2024/",
    2025: "https://www.islamiccal.com/en/gregorian-calendar/south_sudan/2025/",
    2026: "https://www.islamiccal.com/en/gregorian-calendar/south_sudan/2026/",
}
ELECTION_SOURCE_2026 = "https://apnews.com/article/south-sudan-election-3a72362c73baaae7843ea3fad86f03d"
UNMISS_MIGRATION_SOURCE = "https://unmiss.unmissions.org/en/node/23566"
IOM_MIGRATION_SOURCE = "https://dtm.iom.int/sites/g/files/tmzbdl1461/files/maps/DTM%20SSD%20Jonglei%20Cattle%20Migration%20Map_0.pdf"


def add(rows, event_id, name, kind, start, end, scope, status, confidence, hypothesis, url, note):
    rows.append(
        {
            "event_id": event_id,
            "event_name": name,
            "event_type": kind,
            "start_date": start,
            "end_date": end,
            "geo_scope": scope,
            "status": status,
            "date_confidence": confidence,
            "impact_hypothesis": hypothesis,
            "source_url": url,
            "source_note": note,
        }
    )


def build_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    fixed = [
        ("new_year", "New Year's Day", "01-01", "national_holiday", "May alter travel, markets, reporting, and service availability."),
        ("labour_day", "Labour Day", "05-01", "national_holiday", "May alter work patterns and public gatherings."),
        ("spla_day", "SPLA Day", "05-16", "political_commemoration", "Politically salient commemorative gatherings may change movement or security posture."),
        ("independence_day", "Independence Day", "07-09", "national_holiday", "National gatherings and security activity may change reporting and local risk; direction is unknown."),
        ("martyrs_day", "Martyrs' Day", "07-30", "political_commemoration", "Commemorations may alter gatherings, messaging, and security posture."),
        ("veterans_day", "Veterans' Day", "08-18", "political_commemoration", "Commemorative activity may change movement and reporting in affected areas."),
        ("christmas_eve", "Christmas Eve", "12-24", "religious_holiday", "Family gatherings, travel, and reporting access may change."),
        ("christmas_day", "Christmas Day", "12-25", "religious_holiday", "Family gatherings, travel, and reporting access may change."),
        ("boxing_day", "Second Day of Christmas", "12-26", "religious_holiday", "Holiday travel and reporting access may change."),
    ]
    for year in YEARS:
        for code, name, month_day, kind, hypothesis in fixed:
            day = f"{year}-{month_day}"
            add(rows, f"{code}-{year}", name, kind, day, day, "national", "recurring", "high", hypothesis, MINISTRY_URL, "Nominal recurring date; observed substitute days may differ.")

    islamic_dates = {
        2021: {"ramadan_start": "04-13", "fitr": "05-13", "arafa": "07-19", "adha": "07-20"},
        2022: {"ramadan_start": "04-02", "fitr": "05-02", "arafa": "07-08", "adha": "07-09"},
        2023: {"ramadan_start": "03-23", "fitr": "04-21", "arafa": "06-27", "adha": "06-28"},
        2024: {"ramadan_start": "03-11", "fitr": "04-10", "arafa": "06-15", "adha": "06-16"},
        2025: {"ramadan_start": "03-01", "fitr": "03-30", "arafa": "06-05", "adha": "06-06"},
        2026: {"ramadan_start": "02-18", "fitr": "03-20", "arafa": "05-26", "adha": "05-27"},
    }
    for year, dates in islamic_dates.items():
        ramadan_start = date.fromisoformat(f"{year}-{dates['ramadan_start']}")
        fitr = date.fromisoformat(f"{year}-{dates['fitr']}")
        source_note = "Computed/announced calendar date; local moon-sighting may shift observance by about one day."
        add(rows, f"ramadan-{year}", "Ramadan", "religious_period", ramadan_start.isoformat(), (fitr.replace(day=fitr.day - 1)).isoformat(), "national", "recurring", "medium", "May change working hours, travel, gatherings, markets, reporting, and aid access; effect is not assumed to be positive or negative.", ISLAMIC_URLS[year], source_note)
        add(rows, f"eid-al-fitr-{year}", "Eid al-Fitr", "religious_holiday", fitr.isoformat(), fitr.isoformat(), "national", "recurring", "medium", "May change travel, family gatherings, markets, and reporting patterns after Ramadan.", ISLAMIC_URLS[year], source_note)
        add(rows, f"arafa-{year}", "Day of Arafah", "religious_period", f"{year}-{dates['arafa']}", f"{year}-{dates['arafa']}", "national", "recurring", "medium", "May change travel and religious gathering patterns before Eid al-Adha.", ISLAMIC_URLS[year], source_note)
        adha = f"{year}-{dates['adha']}"
        add(rows, f"eid-al-adha-{year}", "Eid al-Adha", "religious_holiday", adha, adha, "national", "recurring", "medium", "May change livestock demand, markets, travel, and gatherings; test interactions with cattle suitability and conflict history rather than imposing a direction.", ISLAMIC_URLS[year], source_note)

    # These are political milestones, not confirmed historical outcomes.
    add(rows, "planned-election-2024", "Planned general election", "political_milestone", "2024-12-22", "2024-12-22", "national", "postponed", "medium", "Election uncertainty and preparations may change political activity, security, travel, and reporting.", ELECTION_SOURCE_2026, "The December 2024 election plan was postponed; retain as a planned-date context row, not an actual election label.")
    add(rows, "planned-election-2026", "Planned general election", "political_milestone", "2026-12-22", "2026-12-22", "national", "announced_planned", "medium", "Registration, campaigning, disputes, and security posture may change before the planned date; date and occurrence remain uncertain.", ELECTION_SOURCE_2026, "Reported announced date; verify again before operational use.")

    # Seasonal movement windows are more relevant to cattle than one-day holidays.
    for year in range(2021, 2027):
        add(rows, f"dry-season-migration-{year}", "Dry-season cattle migration", "cattle_migration_season", f"{year}-11-01", f"{year + 1}-04-30", "South Sudan", "seasonal_hypothesis", "medium", "Water and pasture scarcity may increase cattle movement and resource competition; strongest signal should be tested with Landsat, rainfall, and local geography.", IOM_MIGRATION_SOURCE, "Broad seasonal window; timing varies by flood and conflict conditions.")
        add(rows, f"jonglei-migration-{year}", "Jonglei cattle migration window", "cattle_migration_season", f"{year}-11-01", f"{year + 1}-05-31", "Jonglei", "seasonal_hypothesis", "medium", "Seasonal movement may alter convergence and conflict exposure in Jonglei; use as an interaction, not a standalone alarm.", IOM_MIGRATION_SOURCE, "Jonglei outlook describes November–May movement in some counties.")
        add(rows, f"warrap-wbghazal-migration-{year}", "Warrap–Western Bahr el Ghazal migration window", "cattle_migration_season", f"{year + 1}-01-01", f"{year + 1}-04-30", "Warrap;Western Bahr el Ghazal", "seasonal_hypothesis", "medium", "Dry-season movement between states may increase route and water-access competition; test with state-level labels.", UNMISS_MIGRATION_SOURCE, "UNMISS describes a recurring January–April migration pattern.")

    return sorted(rows, key=lambda row: (row["start_date"], row["event_id"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/special_events_2021_2026.csv"))
    args = parser.parse_args()
    rows = build_rows()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} calendar rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
