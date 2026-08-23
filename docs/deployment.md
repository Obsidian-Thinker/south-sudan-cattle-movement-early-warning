# GEE Setup and Reproducibility Guide

## What this supports

The current repository supports a manually run, reproducible research workflow
in the GEE Code Editor. It does not provide scheduling, an API, SMS/email
alerts, mobile access, or a field decision protocol.

## Demonstration run

1. Open the [GEE Code Editor](https://code.earthengine.google.com/) and confirm
   that your account can access public collections.
2. Copy `gee/cattle_movement_risk_model.js` into a new script.
3. Set `ANALYSIS_DATE` to a completed historical date. Do not use a future date.
4. The default `CONFLICT_DATA_MODE = 'asset'` prevents accidental use of demo
   points. Set it to `'synthetic_demo'` only for checking that the
   rasterization pipeline runs; synthetic points are not observations.
   If you only have aggregate ACLED data, set it to `'none'` for the
   satellite/environmental baseline. This produces no conflict signal; use
   the Admin 1 table export for comparison with aggregate labels.
5. Run the script and inspect the Console for empty-collection errors.
6. Review export tasks and start them individually only after a safety review.

## Vetted conflict asset

The script does not call the ACLED API and must never contain credentials. To
use a real event table:

1. Obtain the data under a license and data-use agreement appropriate to the
   project and protect the original file.
2. Import a copy into a private GEE Asset.
3. Normalize each event to a point geometry with these properties:

   | Property | Type | Requirement |
   |---|---|---|
   | `date` | number | UTC event time as Unix milliseconds |
   | `fatalities` | number | 0 or greater; use 0 when unavailable, never invent a value |
   | `event_type` | string | Optional descriptive category |

4. Set `CONFLICT_DATA_MODE = 'asset'` and replace
   `CONFLICT_ASSET_ID = 'users/your_username/...'`.
5. Check the printed event count and confirm that the asset is filtered to the
   analysis region and lookback window.

Aggregate provider exports are not interchangeable with event points. If the
available ACLED product is aggregated by state/county and period, keep it in
its original administrative form and use [data_contracts.md](data_contracts.md)
for validation. Do not fabricate coordinates or event dates to satisfy the
event-asset schema.

Event data must be treated as sensitive. Do not publish raw event coordinates,
movement routes, or high-resolution risk exports without a documented
conflict-sensitivity and human-rights review.

## Export and archival checklist

- Record the Git commit, analysis date, asset version, and configuration values.
- Save the metadata printed by the script alongside each export.
- Keep source event data, exported rasters, and access logs in separate access-
  controlled locations.
- Verify that no API token, private asset identifier, or restricted event file
  enters Git history.
- Archive failed runs and empty-collection warnings; do not overwrite them.

## Operational readiness gate

Do not describe this project as operational until it has: an independent
historical backtest, stakeholder review with South Sudanese partners, a safety
impact assessment, documented ownership and incident response, a versioned
data-refresh process, and a tested decision protocol that does not treat the
map as an instruction.
