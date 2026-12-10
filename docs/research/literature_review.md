# Related work and source review

Review date: 10 December 2026. This is a targeted review, not a systematic literature review. Access levels below distinguish inspected text from bibliographic leads. No external paper's model has been independently replicated here.

| Source | Evidence inspected | Relevance and decision |
|---|---|---|
| Sosnowski, Ghoneim, Burke, Hines and Halls (2016), *Remote regions, remote data*, Applied Geography 69, 51–64. [DOI](https://doi.org/10.1016/j.apgeog.2016.02.007) | Publisher search abstract and author publication records; full publisher text inaccessible | Prior work connects remote observations, changing Sudd conditions and conflict. The broad topic is already established. This package makes no claim to be the first satellite-based South Sudan conflict study. Its exact methods need full-text review before a stronger novelty comparison. |
| Dahm, Meijer, Kuneman and van Schaik (2023), *What climate? The different meaning of climate indicators in violent conflict studies*. [Full text](https://doi.org/10.1007/s10584-023-03617-x) | Open full text, particularly introduction, methods and discussion | Indicator meaning and proposed mechanisms require alignment. The present anomalies measure seasonal variability, not a causal effect of climate change, water access or pastoral movement. |
| Hegre, Nygård and Landsverk (2021), *Can We Predict Armed Conflict? How the First 9 Years of Published Forecasts Stand Up to Reality*, ISQ 65(3), 660–668. [DOI](https://doi.org/10.1093/isq/sqaa094) | Publisher indexed abstract/discussion; full-text retrieval unsuccessful | Genuine future evaluation differs from retrospective holdouts. Its geographic/outcome scales differ from this project, so published scores are not benchmarks for this experiment. |
| Weidmann (2016), *A Closer Look at Reporting Bias in Conflict Event Data*, AJPS 60(1), 206–218. [Publisher abstract](https://doi.org/10.1111/ajps.12196) | Publisher abstract | Reporting processes can affect apparent relationships. Here, no-record labels remain imperfect observations; reporting uncertainty and complete-row selection remain substantive limitations. |
| UCDP GED 26.1 [codebook](https://ucdp.uu.se/downloads/ged/ged261.pdf), sections 2–5 | Primary definitions and precision/inclusion sections | Target construction follows the selected month/state resolution and records unresolved observations explicitly. Provider inclusion rules and retrospective revisions limit interpretation. |
| [CHIRPS v2](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY), [MODIS MOD13Q1 V6.1](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD13Q1) | Provider catalogue descriptions and executed source metadata | Precipitation and greenness are environmental observations. Neither directly establishes accessible water, forage quality, herd location or resource competition. |

## Resulting contribution statement

This is a student case study of incremental predictive value and measurement limitations. It combines a traceable seasonal-indicator pipeline with a precision-aware retrospective outcome panel and a fixed simple-model comparison. It does not establish a novel forecasting algorithm or first-of-its-kind subject area. Negative or inconclusive evidence is preserved.

## Methods review outcome

The frozen target panel rebuilds to its original hash; all four input hashes and the evaluation-code identity match the frozen result. Metrics recomputed from saved predictions match the reported values. No model was refitted during this review. Source-window inspection and existing software tests support implementation consistency, not independent scientific validation.

Several limitations deserve additional emphasis: precision-code 2 locations can cross state boundaries; administrative names do not prove historical territorial alignment; baseline annual NDVI means do not have a separate per-year 80% coverage gate; uncertainty histories use retrospectively assembled reports; conservative country-level uncertainty can remove many negative rows; and sparse dependent clusters make resampling intervals fragile. These are disclosed rather than silently changing the completed experiment.

A source-definition correction to an earlier informal description: the GED 26.1 codebook explains that qualifying dyads can contribute records from years before as well as after their threshold-crossing year. The report follows the release's inclusion rules rather than treating the data as a census of all violence.

Independent external methodological review remains pending. A concise reviewer brief accompanies the package. No contact or submission has been made.
