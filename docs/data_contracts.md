# Input Data Contracts

The repository accepts three different evidence types, kept separate until a
validation study demonstrates that a feature improves out-of-sample results:

1. **Aggregate conflict data**: administrative-unit and period totals from
   ACLED or an equivalent provider. This is the expected first integration
   because the current access request provides aggregate data rather than raw
   event coordinates.
2. **News/context metadata**: a reproducible index of articles and reports.
   Headlines and search snippets are not model labels. The article URL, date,
   source, topic, unit, and whether the article is retrospective must be
   recorded so the layer can be audited for hindsight leakage.
3. **Cattle observations**: optional point observations such as a cattle camp,
   GPS fix, or reported route. These are observations/proxies, not proof of
   herd movement and not automatically part of the EWI.

## Current ACLED exports in this repository

The supplied Africa workbook is named
`Africa_aggregated_data_up_to_week_of-2026-08-08.xlsx`. It contains weekly
Admin 1 rows with `WEEK`, `COUNTRY`, `ADMIN1`, `EVENT_TYPE`, `EVENTS`,
`FATALITIES`, `POPULATION_EXPOSURE`, and centroid fields. The country-year
cross-check is
`number_of_political_violence_events_by_country-year_as-of-31Jul2026_0.xlsx`.

The preparation utility filters South Sudan to 2021–2024 and retains Battles,
Explosions/Remote violence, and Violence against civilians. It aggregates
event-type rows to one Admin 1/week row and writes this ignored derived file:

```text
data/private/acled_south_sudan_admin1_weekly_2021_2024.csv
```

Run it again after receiving a newer export:

```bash
python3 scripts/prepare_acled_aggregate.py \
  --weekly Africa_aggregated_data_up_to_week_of-2026-08-08.xlsx \
  --annual number_of_political_violence_events_by_country-year_as-of-31Jul2026_0.xlsx \
  --output data/private/acled_south_sudan_admin1_weekly_2021_2024.csv
```

The country-year and weekly workbooks are different releases, and the weekly
file uses Saturday week starts. Their annual totals therefore require a
documented reconciliation; a mismatch is not silently treated as a model
error.

The repository also maintains two separate derived extensions:

```text
data/private/acled_south_sudan_admin1_weekly_2025.csv
data/private/acled_south_sudan_admin1_weekly_2026_partial.csv
```

The 2025 file is the independent holdout period. The 2026 file ends on
2026-08-08 and is for current monitoring and partial evaluation only; it must
not be described as a complete annual result.

## UCDP extracts

The UCDP downloads are kept separate from ACLED because the providers have
different event definitions and coverage. Run the dependency-free extractor
after placing the three raw downloads at the repository root:

```bash
python3 scripts/prepare_ucdp_data.py \
  --ged-zip ged261-csv.zip \
  --candidate-csv GEDEvent_v26_0_7.csv \
  --country-year-zip organizedviolencecy-261-csv.zip
```

It streams the global GED archive and writes ignored private outputs:

```text
data/private/ucdp/ucdp_south_sudan_ged_2021_2025.csv
data/private/ucdp/ucdp_south_sudan_candidate_2026.csv
data/private/ucdp/ucdp_south_sudan_organized_violence_country_year_2021_2025.csv
data/private/ucdp/ucdp_south_sudan_ged_admin1_weekly_2021_2025.csv
data/private/ucdp/ucdp_south_sudan_ged_admin1_weekly_2021_2025_high_precision.csv
data/private/ucdp/ucdp_south_sudan_manifest.json
```

The manifest records source/output hashes and the annual fatality cross-check.
The country-year file is a national cross-check; it is not a substitute for
the event-level GED file. Candidate 2026 remains provisional and is excluded
from the 2021–2025 historical validation benchmark.

## Validate a file locally

The checker uses only the Python standard library:

```bash
python3 scripts/check_data_contracts.py \
  --contract aggregate-conflict path/to/aggregate_conflict.csv

python3 scripts/check_data_contracts.py \
  --contract news-context path/to/news_context.csv

python3 scripts/check_data_contracts.py \
  --contract cattle-observations path/to/cattle_observations.csv
```

The checker validates columns, dates, ranges, duplicate keys, and basic URL
structure. It does not validate source licensing, geographic accuracy, or
whether a record is a true future outcome. Restricted files should remain in a
local `data/private/` directory, which is ignored by Git.

## Aggregate conflict CSV

Required columns:

| Column | Example | Meaning |
|---|---|---|
| `admin_unit_id` | `SS-JON` | Stable provider or boundary identifier |
| `admin_unit_name` | `Jonglei` | Human-readable unit name |
| `admin_level` | `state` | Aggregation level, such as state or county |
| `period_start` | `2023-01-01` | ISO period start |
| `period_end` | `2023-01-31` | Optional ISO period end |
| `event_count` | `42` | Number of reported events |
| `fatalities` | `71` | Reported fatalities, not an estimate created here |

The uniqueness key is `(admin_unit_id, period_start)`. Keep the provider's
definitions and suppression rules in a provenance note alongside the file.
Aggregate data can support state/county-level validation, but it cannot be
honestly converted into precise event points for the current proximity layer.
The preparation utility densifies the weekly panel, so a row with
`event_count=0` is an explicit no-reported-event observation rather than a
missing row.

## News context CSV

Required columns:

| Column | Example | Meaning |
|---|---|---|
| `article_id` | `acled-2024-001` | Stable local ID |
| `source` | `ACLED` | Publisher |
| `url` | `https://example.org/article` | Canonical article URL |
| `published_date` | `2024-02-09` | Publication date |
| `admin_unit_id` | `SS-JON` | Unit mentioned or coded |
| `topic` | `pastoral violence` | Controlled topic label |
| `signal_type` | `escalation` | Descriptive signal, not a target label by itself |
| `evidence_confidence` | `0.8` | Coding confidence from 0 to 1 |
| `is_retrospective` | `true` | Whether the article describes already-known events |

Do not use articles published after an analysis date as if they were available
before that date. For a backtest, filter by publication date and retain a
separate audit table of inclusion decisions.

## Cattle observation CSV

Required columns:

| Column | Example | Meaning |
|---|---|---|
| `observation_id` | `camp-0001` | Stable local ID |
| `date` | `2024-08-15` | Observation date |
| `observation_type` | `cattle_camp` | `gps_fix`, `cattle_camp`, or `migration_route` |
| `longitude` | `31.60` | WGS84 longitude |
| `latitude` | `7.20` | WGS84 latitude |
| `weight` | `1.0` | Optional comparison weight from 0 to 1 |

The GEE hook expects an imported FeatureCollection with point geometry and a
numeric `date` property in Unix milliseconds. If `weight` is included, it must
be numeric from 0 to 1. The current script displays this layer for comparison
and exports no cattle-observation layer; it is not included in the EWI.
