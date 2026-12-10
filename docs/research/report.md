# Do Environmental Indicators Improve Conflict Prediction in South Sudan?

## A retrospective study of recorded violence, 2013-2025

**Abyad Zaman** | Student research working paper | 10 December 2026

Prepared with AI coding and writing assistance. Independent methodological review remains pending. This working paper reports the first fixed comparison and a subsequent evidence audit. It is not a publicly preregistered study.

## Abstract

This project asks whether lagged rainfall and vegetation anomalies add predictive information about recorded lethal organized violence in South Sudan beyond event history and seasonality. The initial motivation concerned pastoral resource pressures and cattle movement. The completed experiment uses a narrower outcome because the available conflict records do not independently observe livestock movements.

The design covers ten states and 156 months from 2013 through 2025. UCDP GED 26.1 supplies event records. A precision-aware transformation preserves unresolved observations as uncertain labels. Earth Engine supplies CHIRPS precipitation and QA-filtered MODIS vegetation summaries against a fixed pre-study seasonal baseline. Both logistic models use training-only preprocessing. Training covers 2013-2020, tuning covers 2021-2023, and the first predictive test covers 2024-2025.

Only 77 of 240 potential test observations have accepted weather and known labels, including 19 positives. Adding weather changes test log loss from 0.5380 to 0.5346, while average precision and ROC-AUC decrease slightly. The paired difference is -0.00341, with an exploratory state-resampling interval from -0.01800 to +0.01559. Scenarios for uncertain labels reverse the comparison.

The experiment provides no convincing added-value evidence for this specification. It demonstrates a traceable test and substantial measurement limits, rather than useful cattle tracking or an operational conflict-warning service. The evaluated test is now seen. Further tuning against these years would be exploratory.

**Keywords:** South Sudan; recorded organized violence; seasonal variability; remote sensing; predictive comparison; uncertain labels.
---PAGE---
# 1. Motivation and related work

The motivating hypothesis is that environmental conditions may help describe pressures relevant to pastoral livelihoods. Several links separate that hypothesis from the data: rainfall affects vegetation and water conditions, people and herds respond to resources, and institutions and political conditions shape whether disputes become violence. This experiment observes only part of that chain. It neither measures herds nor identifies a causal pathway.

Prior work already links satellite observations and changing conditions in the Sudd to conflict. Sosnowski and colleagues' 2016 study establishes that the broad subject is not new [1]. Publisher-indexed material and author records were available, but the full article was inaccessible during this review. This report therefore makes no detailed claim of methodological novelty relative to that paper.

Dahm and colleagues emphasize that environmental indicators need to match the phenomenon they purport to measure [2]. Here, rainfall and greenness anomalies represent seasonal variability. They do not estimate climate change, drinking-water access or livestock exposure. Weidmann's reporting-bias analysis provides a separate reason to distinguish recorded events from the events that actually occurred [3]. Hegre and colleagues' assessment of published forecasts motivates separating retrospective evaluation from genuinely future prediction [4]. Their scores are not direct benchmarks for this different scale and outcome.

The contribution is deliberately modest: a reproducible student case study testing incremental predictive value while making precision rules, missing observations and uncertainty visible. It introduces no new learning algorithm. The related-work review is targeted, not systematic; access levels and unresolved comparisons appear in the accompanying source matrix.

## Research question

Do lagged three-month rainfall and vegetation anomalies improve retrospective prediction of a qualifying recorded organized-violence event in a South Sudan state-month, compared with a baseline using recorded history, state and calendar month?

The comparison concerns this outcome, geography, observation window and model specification. An inconclusive result cannot establish that environmental conditions never affect violence.
---PAGE---
# 2. Outcome construction and its limits

The official UCDP GED 26.1 archive yields 1,054 South Sudan records across 2011-2025. Of these, 964 overlap the main study interval. The release's inclusion universe concerns lethal organized violence and qualifying actors/dyads, rather than every dispute or local raid [5]. Records from a qualifying dyad can also occur in years before or after a threshold-crossing year. This retrospective inclusion is another reason not to claim real-time availability.

The implemented target transformation uses reported administrative names and possible date intervals. A qualifying record resolves to one calendar month, a configured state, date precision codes 1-4, geography precision codes 1-4 and event clarity 1. A state-month with at least one qualifying record is positive. An unresolved record marks every plausible month and, where necessary, every state as uncertain. A clear positive takes precedence, while the uncertainty count remains available.

A zero therefore means no qualifying source record. It does not independently verify absence of violence. Counts describe provider records, not necessarily individual acts or deaths. All three violence categories enter this outcome; the experiment does not isolate cattle-related violence.

| Flag among 964 overlapping source records | Records |
|---|---:|
| Date precision code 5 | 74 |
| Aggregated/lower-clarity reporting | 231 |
| Geography precision above code 4 | 42 |
| Possible date interval crosses a month | 92 |

These flags overlap and must not be summed as a partition. They explain why event ambiguity is analytically consequential. The rule is conservative: ambiguous country-wide records can remove many potential negatives, and doing so can select a distinctive subset of observations.

The fixed 2015 GAUL geography uses ten canonical state names. Name harmonization is checked, but historical territorial correspondence is not independently adjudicated. Even a location within a reported 25 km uncertainty radius can cross a state boundary. This analysis retains the source state assignment rather than pretending to resolve that ambiguity spatially.
---PAGE---
# 3. Environmental indicators and experiment

For target month M, the weather window ends at the start of M-1 and spans the preceding three calendar months. A January 2024 target therefore uses September-November 2023 observations, leaving December out. Rainfall requires complete daily source coverage. NDVI uses good-quality MODIS composites and at least two valid observations at the source-pixel level. The implementation excludes composites whose nominal duration might reach the observation endpoint.

Indicators compare observations with corresponding seasonal windows from 2001-2010. Valid grid cells require at least eight baseline years. Current NDVI observation coverage and the final state-level valid fraction must satisfy the configured 80% rules. The annual baseline NDVI means do not have a separate per-year 80% area gate; this is a remaining quality limitation. State means summarize accepted cells on an equal-area 5 km grid. Resampling does not create finer rainfall information or observe household access.

![Figure 1. Fixed study periods and an example weather window](../figures/study_timeline.png)

Both logistic models include state, calendar month, log-transformed prior recorded-event counts over 1, 3 and 12 months, and corresponding prior uncertain-month counts. The augmented model adds signed rainfall and NDVI anomalies. Scaling and encoding fit only training observations. Regularization is fixed at C=1, with no class weighting or nonlinear search. Both models use identical complete, known-label rows. The prevalence reference uses the training positive fraction.

Training covers 2013-2020. The 2021-2023 period selects thresholds by maximum F1, resolving ties toward higher thresholds. The first predictive test uses 2024-2025. The local plan preceded fitted results, but label and feature coverage had already been inspected. No independent timestamped preregistration establishes those choices. Both imagery and event histories are retrospective releases, so observation lags do not establish operational information availability.
---PAGE---
# 4. Observation coverage and selection

The exported panel contains all 1,560 expected state-month keys exactly once. Weather rules accept 1,233 rows and withhold 327. A scene inventory identifies 26,509 selections across 276 study and climatology windows. The inspector checks collection identities, scene timestamps and complete rainfall windows. These checks do not independently archive source pixels or reconstruct publication dates.

| Split | Possible rows | Weather accepted | Known-label comparison | Positive comparison |
|---|---:|---:|---:|---:|
| Train | 960 | 780 | 576 | 197 |
| Tune | 360 | 285 | 143 | 40 |
| Test | 240 | 168 | 77 | 19 |

![Figure 2. Exclusive test-row exclusions by state and calendar quarter](../figures/coverage_attrition.png)

The test partition is sequential: weather rules remove 72 rows, and uncertain labels remove 91 of the remaining 168. Thus 77/240, or 32.1%, enter the main comparison. The unknown-label and weather-withheld categories in Figure 2 are mutually exclusive by this ordering.

Selection varies substantially. Eastern Equatoria contributes 15 usable test rows, while Jonglei, Unity and Upper Nile each contribute three. Only eight first-quarter rows remain usable across both test years, and all eight are positive. A combined held-out score therefore describes a selected sample with uneven state and seasonal representation. It should not be generalized to all South Sudan state-months.
---PAGE---
# 5. First predictive result

All models below use the same 77 test observations and 19 positives. Lower log loss and Brier score indicate better probability scores. Average precision and ROC-AUC assess ranking. None measures real-world intervention benefit.

| Test metric | Prevalence reference | History baseline | With weather |
|---|---:|---:|---:|
| Log loss | 0.5800 | 0.5380 | 0.5346 |
| Brier score | 0.1949 | 0.1788 | 0.1774 |
| Average precision | 0.2468 | 0.3926 | 0.3895 |
| ROC-AUC | 0.5000 | 0.6670 | 0.6642 |
| Precision at tuned threshold | 0.2468 | 0.3488 | 0.3415 |
| Recall at tuned threshold | 1.0000 | 0.7895 | 0.7368 |

Adding weather yields a small improvement in probability scores and a small decrease in ranking scores. The primary paired log-loss difference, augmented minus baseline, is -0.00341. Negative favors weather. State-cluster and quarter-block resampling both produce intervals that span zero.

![Figure 3. Paired log-loss difference and exploratory resampling intervals](../figures/paired_uncertainty.png)

These percentile intervals use 2,000 paired resamples. Ten state clusters and eight quarter blocks provide limited information, with dependence both within and across groups. They are exploratory diagnostics, not proof of benefit, equivalence or a well-powered null finding.

At its tuning-selected threshold, the weather model predicts 41 positives, including 27 false positives, and misses five of 19 positives. The prevalence reference predicts every test row positive at its selected threshold. These are statistical comparisons, not proposed alert policies or evidence of acceptable humanitarian decision costs.
---PAGE---
# 6. Heterogeneity and unresolved outcomes

The direction of the mean paired difference varies across states, with five favoring each model. Samples are too sparse for confident state-specific conclusions. Figure 4 labels the number of usable test observations so that a large difference based on three rows is not mistaken for stable evidence.

![Figure 4. State differences, conditional on the available comparison rows](../figures/state_differences.png)

The main analysis leaves 91 weather-accepted test labels unresolved. Two illustrative scenarios assign all of those labels zero or all one while retaining frozen predictions. The paired difference changes to +0.03185 under the first assumption and -0.05766 under the second.

![Figure 5. Illustrative assignments to unknown labels](../figures/unknown_label_scenarios.png)

These assignments are not observed outcomes, plausible probabilities or formal identification bounds. Their opposite signs show how strongly the interpretation can depend on outcomes the dataset does not resolve. Selecting a favorable scenario would misrepresent the evidence. Neither this exercise nor the complete-row analysis corrects reporting bias.
---PAGE---
# 7. Interpretation, reproducibility and contribution

The completed specification supplies no convincing evidence of useful incremental prediction from the two environmental indicators. This conclusion is conditional on the outcome definition, selected observations, lag choice, linear model and retrospective releases. It does not disprove broader climate-conflict relationships or establish why violence occurred.

The main limitations concern observation and interpretation: missing labels select the comparison population; satellite quality loss varies over geography and season; broad organized violence need not follow pastoral mechanisms; administrative units average local conditions; and historical reports can include revisions unavailable at the original date. Prior uncertainty counts may also represent the reporting process. No independent livestock observations, causal design, prospective warning trial or field adoption are established.

The evidence audit rebuilt targets to their frozen hash, checked all input hashes and scene windows, and recalculated reported probability metrics from saved predictions. It did not refit models. Software tests verify implementation behavior rather than scientific validity. The public review bundle includes code, configurations, aggregate results and figures. It excludes raw events, boundary files, row-level predictions and the combined input panel. Exact refitting requires the archived inputs; current source retrieval may differ because of revisions. This is an explicit reproduction limit.

UCDP permits use and redistribution with attribution under CC BY 4.0 [6]. The completed comparison uses no ACLED observations or CAST forecasts. The release bundle does not redistribute GAUL boundary files or apply the code license to external data. The sources and transformation notes follow separately.

Abyad Zaman led the architectural design and research direction. Substantive AI assistance supported planning, implementation, auditing, analysis/interpretation and drafting. Independent methodological review remains pending. The author should be able to explain and verify the final work, and confirm credit for any additional collaborators before release.

The useful next step is independent methodological review. Any model or label changes after this evaluation are exploratory and require a new validation design for stronger claims. An actual livestock-focused study would first need independent livestock or resource-access observations. There is no evidence-based reason to expand countries or model complexity merely to obtain a higher score.
---PAGE---
# References and source rights

[1] Sosnowski, A., Ghoneim, E., Burke, J. J., Hines, E. and Halls, J. (2016). Remote regions, remote data: A spatial investigation of precipitation, dynamic land covers, and conflict in the Sudd wetland of South Sudan. Applied Geography 69, 51-64. [DOI and publisher](https://doi.org/10.1016/j.apgeog.2016.02.007). Bibliographic/indexed material inspected; full text not reviewed.

[2] Dahm, R., Meijer, K., Kuneman, E. and van Schaik, L. (2023). What climate? The different meaning of climate indicators in violent conflict studies. Climatic Change 176, 145. [Open article](https://doi.org/10.1007/s10584-023-03617-x). Selected full-text sections reviewed.

[3] Weidmann, N. B. (2016). A Closer Look at Reporting Bias in Conflict Event Data. American Journal of Political Science 60(1), 206-218. [Publisher](https://doi.org/10.1111/ajps.12196). Abstract inspected.

[4] Hegre, H., Nygård, H. M. and Landsverk, P. (2021). Can We Predict Armed Conflict? How the First 9 Years of Published Forecasts Stand Up to Reality. International Studies Quarterly 65(3), 660-668. [Publisher](https://doi.org/10.1093/isq/sqaa094). Indexed abstract/discussion inspected; no replication performed.

[5] UCDP (2026). UCDP Georeferenced Event Dataset, Global version 26.1. [Download centre](https://ucdp.uu.se/downloads/) and [codebook](https://ucdp.uu.se/downloads/ged/ged261.pdf). Required release references: Sundberg, R. and Melander, E. (2013), Introducing the UCDP Georeferenced Event Dataset, Journal of Peace Research 50(4); and Davies, S., Pettersson, T. and Öberg, M. (2026), Organized violence 1989-2025, and violent political protests, [Journal of Peace Research](https://doi.org/10.1093/jopres/xjag046). UCDP is part of DEMSCORE, Swedish Research Council infrastructure grant 2021-00162.

[6] [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The UCDP records were filtered and transformed; this report's interpretations are the author's and imply no provider endorsement.

[7] Environmental observations: [CHIRPS v2 daily](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY), [MODIS MOD13Q1 V6.1](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD13Q1). Reported collection IDs, configuration hashes and source-scene metadata identify the executed inputs.

[8] Administrative geography: [FAO GAUL 2015, level 1](https://developers.google.com/earth-engine/datasets/catalog/FAO_GAUL_2015_level1), pinned for this experiment. Source of Administrative boundaries: The Global Administrative Unit Layers (GAUL) dataset, implemented by FAO within the CountrySTAT and Agricultural Market Information System (AMIS) projects. State aliases were harmonized; no boundary geometry was redistributed. [GAUL license](https://developers.google.com/earth-engine/datasets/catalog/DataLicenseGAUL2015.pdf).

Source pages checked 10 December 2026. External data retains its own terms. Original report prose and project code do not create rights in provider data.
---PAGE---
# Appendix. Environmental prototype and audit record

The earlier environmental prototype computes uncalibrated resource suitability and seasonal stress on a 5 km grid for a 1 October 2024 cutoff. It is separate from the state-month comparison. Of 25,688 sampled cells, 15,062 pass its quality rules. The raster and sample CSV agree across all 23 exported bands at comparable cell centers. Agreement verifies output consistency, not ground-truth resource suitability, cattle presence or conflict prediction.

![Environmental prototype, separate from the evaluated state-month model](../artifacts/environmental_diagnostics_2024-10-01.png)

The legacy validation CSV has 532 rows and 411 missing original EWI scores, including every positive row. Earlier validation substituted another score and lacked sufficient outcome provenance. Its AUC is therefore not accepted as forecasting evidence. Legacy files remain preserved locally and are excluded from the public release bundle.

This appendix image uses a fixed historical country outline and environmental observations, with missing/failed-quality scores left blank. Additional source credits: [LSIB 2017](https://developers.google.com/earth-engine/datasets/catalog/USDOS_LSIB_SIMPLE_2017), [JRC Global Surface Water 1.4](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater), [SRTM](https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003), [ESA WorldCover 2021](https://developers.google.com/earth-engine/datasets/catalog/ESA_WorldCover_v200), and [WorldPop 2020 legacy collection](https://developers.google.com/earth-engine/datasets/catalog/WorldPop_GP_100m_pop), alongside CHIRPS and MODIS. These inputs have separate source terms; no raster data is bundled.

## Verification record

- Frozen comparison: bbe0f03f76609181bbdfe9bfdf46fdc7b327ef1f6a0fc1333f8fdc8e54b53d8b.
- Aggregate audit: package_evidence_audit.json. It records target regeneration, input hashes and prediction-based metric checks without model fitting.
- Local synthetic tests cover temporal separation, missing data, unknown-label handling, snapshot checks and source-window validation.
- Independent methodological review, prospective information availability and livestock ground truth remain unverified.
