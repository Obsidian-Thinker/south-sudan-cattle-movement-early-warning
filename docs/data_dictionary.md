# Output Data Dictionary

All continuous model layers are intended as normalized indicators in the
range 0–1, not calibrated probabilities. Class values and units must be
preserved when exporting or reprojecting.

| Layer | Meaning | Range / units | Main inputs | Sensitivity |
|---|---|---|---|---|
| `cattle_convergence` | Relative environmental suitability for cattle concentration after exclusion masks | 0–1 indicator | water, forage, habitat, slope, rainfall decline, population context | High: water and vegetation assumptions |
| `conflict_proximity` | Maximum time-decayed event signal within the configured buffer | 0–1 indicator | imported or synthetic event points | Very high: event completeness, buffer, decay |
| `conflict_frequency` | Count of events rasterized at the analysis grid and capped for normalization | 0–1 indicator | event points and `CONFLICT_FREQUENCY_CAP` | Very high: grid scale, reporting bias, and cap |
| `conflict_risk` | Weighted proximity/frequency context score | 0–1 indicator | conflict proximity and frequency | Very high; not a probability |
| `resource_stress` | Inverse water and forage availability | 0–1 indicator | `water_score`, `forage_score` | High: normalization constants |
| `access_constraints` | Population pressure and terrain difficulty proxy | 0–1 indicator | WorldPop, SRTM slope | Medium/high; not an accessibility map |
| `early_warning_index` | Weighted composite of convergence, conflict context, stress, and access | 0–1 indicator | four component layers | High: weights are uncalibrated hypotheses |
| `priority_class` | Ordered rule-based class | 0 excluded, 1 critical, 2 high alert, 3 watch, 4 stable | convergence and conflict thresholds | High: thresholds are not empirically selected |
| `risk_change_30d` | Current convergence minus lookback convergence | approximately -1–1 | current and lookback MODIS/environmental layers | High: date windows and missing data |
| `rapid_deterioration` | Positive change above configured threshold | 0/1 mask | `risk_change_30d` | High: threshold is uncalibrated |
| `large_clusters` | High-EWI connected areas meeting the area threshold | 0/1 mask | EWI and pixel area | Medium: connectivity and scale |
| `landsat_water_current` | Optical water proxy in the current 30-day window | 0/1 mask | Landsat 8/9 MNDWI or NDWI | High: clouds, thresholds, mixed pixels |
| `landsat_water_change_30d` | Current Landsat water proxy minus preceding-window proxy | -1, 0, 1 | Landsat current and previous composites | High: image availability and optical conditions |
| `cattle_observation_signal` | Optional point-observation comparison layer | 0–1 indicator | Approved cattle observation asset | Very high: coverage, consent, and observation bias; not in EWI |

## Interpretation rules

- A high value indicates a modeled condition, not a forecast certainty.
- A zero can mean an exclusion mask or no detected signal; it is not proof of
  safety.
- The script does not model ethnic identity or ethnic boundaries.
- Public products should be aggregated or spatially coarsened before sharing.
