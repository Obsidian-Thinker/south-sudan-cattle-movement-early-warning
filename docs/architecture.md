# System Architecture

## Scope

This repository contains a Google Earth Engine research script plus a local
Python diagnostics script. It is not an API, scheduler, dashboard, or alerting
service.

## Processing flow

```text
Public GEE collections                         Private / imported context
CHIRPS, Sentinel-1, JRC Water,                 normalized conflict asset
Landsat 8/9, MODIS, SRTM,                      optional cattle observations
WorldPop, WorldCover                            (or synthetic demo points)
          |                                               |
          +----------------------+------------------------+
                                 v
             water, rainfall, dynamic Landsat water, forage,
             habitat, terrain, population context,
             conflict proximity/frequency
                                 |
                                 v
                    cattle convergence (0-1)
                                 |
             +-------------------+-------------------+
             v                   v                   v
      resource stress      conflict risk       access constraints
             \                   |                   /
              +------------------+------------------+
                                 v
                    Early Warning Index (0-1)
                                 |
              priority classes, change flags, statistics
                                 |
             Map layers + Drive GeoTIFF tasks
                                 |
             Admin 1 summary table -> aggregate-data validation
```

News metadata and aggregate administrative conflict totals are maintained as
separate local contracts. Aggregate totals can support administrative-unit
backtesting, but cannot be promoted to precise event points. News and cattle
observations remain comparison/context layers until leakage-safe tests show
that they improve held-out performance.

## Important boundary

The conflict-risk layer is a context feature derived from historical events. If
the same event window is used as the outcome label, it creates target leakage.
The layer must therefore be lagged and evaluated with a temporal holdout before
it can support a predictive claim. See [validation.md](validation.md).

## Resolution and privacy

Inputs have different resolutions. The script computes at `ANALYSIS_SCALE`
(default 1 km) and exports at `EXPORT_SCALE` (default 500 m). Export resolution
is not the same as information resolution; resampling does not create new
ground truth. Detailed outputs can expose sensitive locations and should remain
restricted according to [ethics.md](ethics.md).
