# Environmental Indicators and Conflict Prediction in South Sudan

## Research summary | Abyad Zaman | December 2026

**Question.** Do lagged rainfall and vegetation anomalies improve retrospective prediction of recorded organized violence beyond conflict history and seasonality?

**Approach.** The study covers ten states and 2013-2025. It combines UCDP GED 26.1 records with CHIRPS rainfall and QA-filtered MODIS vegetation. Training uses 2013-2020, threshold tuning uses 2021-2023, and the first test uses 2024-2025. Both fitted models use the same complete observations. Unresolved event labels remain uncertain.

**Coverage matters.** The design has 1,560 state-months. Weather and label requirements leave only 77 of 240 test observations, with 19 positives. State and seasonal coverage are uneven. This is a selected retrospective sample.

| Test measure | History baseline | With weather |
|---|---:|---:|
| Log loss, lower better | 0.5380 | 0.5346 |
| Average precision | 0.3926 | 0.3895 |
| ROC-AUC | 0.6670 | 0.6642 |

**Finding.** Weather's paired log-loss difference is -0.00341. The exploratory state interval spans -0.01800 to +0.01559. Unknown-label scenarios reverse the comparison. This specification provides no robust evidence of useful added prediction.

**Contribution.** A traceable comparison, explicit handling of uncertain records, and an inconclusive result preserved without further test-set tuning. The original cattle/resource motivation informed the question, but the experiment does not independently measure livestock movement or establish operational warning skill.

**Status and attribution.** Abyad Zaman led architectural design and research direction; substantive AI assistance supported implementation, analysis and drafting. Independent review remains pending. The evaluated test is now seen. No ACLED observations or CAST forecasts enter this study.

**Sources.** [UCDP GED 26.1 and required citations](https://ucdp.uu.se/downloads/) (CC BY 4.0), [CHIRPS v2](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY), [MODIS V6.1](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD13Q1), FAO GAUL 2015 administrative geography. The full report contains methods, source rights, references and limitations.
