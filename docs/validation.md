# Validation Protocol and Current Status

## Current status

The checked-in `validation_dataset_full.csv` is an incomplete export, not a
validation result. It contains 532 rows; 411 EWI values are missing, including
all conflict-positive rows in the current file. The historical
`validation_run.log` was produced before the dataset changed and used silent
imputation. Its AUC and deployment language must not be cited.

The validator now fails by default when EWI is incomplete. `--allow-incomplete`
exists only for exploratory debugging and drops incomplete rows; it cannot turn
this file into a benchmark.

## Required evaluation table

The GEE export used for validation should contain, at minimum:

```text
sample_id,analysis_date,event_date,conflict_occurred,ewi,
cattle_convergence,conflict_risk,resource_stress,access_constraints,
longitude,latitude
```

Each row must identify a spatial unit and an analysis date. The label must
refer to an event in a future prediction horizon, not to the same event used to
construct the conflict-history feature.

## Leakage-safe backtest

For each historical cutoff date:

1. Build environmental indicators using data available on or before the cutoff.
2. Build conflict context using a strictly earlier lookback window.
3. Generate the EWI for the spatial units.
4. Label events occurring only in a declared future horizon, for example the
   next 30–90 days.
5. Hold out the latest period as a test set. Do not tune weights or thresholds
   on it.
6. Report the number of spatial units, positive events, missing observations,
   and the event reporting source for every period.

## Metrics to report

- ROC-AUC with a bootstrap interval, plus precision-recall AUC when events are
  rare.
- Precision, recall, F1, false-positive rate, and false-negative rate at a
  threshold selected on training data only.
- Calibration or reliability plots if scores are presented as probabilities.
- Spatial-block or state-level error summaries to expose geographic bias.
- Lead time: distribution of days between an alert and an observed event.
- Sensitivity to weights, buffer distance, decay rate, normalization caps, and
  missing data.

## Interpretation guardrails

An AUC from a small or spatially duplicated sample is not evidence of field
effectiveness. Conflict datasets have reporting and access bias, and a model
that includes historical conflict proximity can appear strong through leakage.
No single metric authorizes deployment. Validation must be combined with local
expert review, community engagement, and a documented do-no-harm process.

## Local command

Install the pinned major-version ranges and run:

```bash
python3 -m pip install -r requirements.txt
python3 validate_model.py --input validation_dataset_full.csv
```

The current command is expected to exit with a validation-blocked error until
a complete, time-indexed export replaces the provisional CSV.

