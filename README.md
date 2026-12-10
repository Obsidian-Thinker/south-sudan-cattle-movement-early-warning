# Cattle v2: Environmental Indicators and Conflict Prediction in South Sudan

Exploratory student working paper, 10 December 2026. Unreleased v2 draft in the existing Cattle repository, prepared with substantive AI assistance. Independent methodological review and owner review remain pending.

## Main finding

Adding rainfall and vegetation did not establish a robust improvement over history and seasonal baselines in the first retrospective test. The study does not independently observe cattle movement or demonstrate an operational warning service.

See [the owner review checklist](<REVIEW BEFORE PUBLISHING.md>) before publishing or making personal authorship claims.

## Start here

- `deliverables/South Sudan Research Summary.pdf`: one-page overview.
- `deliverables/South Sudan Research Report.pdf`: eight-page report plus references and diagnostic appendix.
- `deliverables/South Sudan Research Presentation.pdf`: eight slides. `docs/research/presentation_notes.md` contains the speaking cues and citations. The separately delivered Spaces presentation is editable.
- `docs/research/portfolio_and_qa.md`: portfolio descriptions and presenter questions, for owner review before personal use.
- `docs/research/literature_review.md`: targeted source matrix, including access limits.
- `docs/artifacts/state_month_exploratory_comparison.json`: frozen first result.
- `CHANGELOG.md`: v2 scope and preserved earlier work.

The experiment covers ten South Sudan states and 2013-2025. Only 77 of 240 potential test observations remain usable after weather and label requirements, including 19 positives. Adding weather changes log loss from 0.5380 to 0.5346, with uncertainty spanning zero and slightly worse ranking metrics. The result is inconclusive, and does not establish cattle tracking, causality or operational warning skill.

## Run software checks

Use Python 3.13 and Node.js:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
make check
```

The bundled tests use synthetic fixtures. They establish software behavior, not scientific validity. Checks include the preserved repository and data-contract tests, new study tests and legacy-grid audit tests. The v2 lock file installs the research dependencies; the existing `requirements.txt` retains the legacy validator and plotting environment.

## Retrieve inputs and inspect them

```bash
.venv/bin/python scripts/fetch_ucdp.py
.venv/bin/python research_panel.py --report outputs/new_target_feasibility.json
.venv/bin/python scripts/render_gee_config.py --panel --check
```

The download uses the official pinned UCDP GED 26.1 bulk release, not its token-requiring API. It caches the country subset privately and prints the immutable target-run path. With the original source bytes, the target run is `d04dc7177cab13618dcda51cbb54d2a5b6b53d5fc6a9fac003ffdbdf516cd73e`. Compare source and target hashes with the frozen artifacts before claiming exact replication.

For environmental data, paste `gee/state_month_panel.js` into the Earth Engine Code Editor using a registered project. Confirm the state-name check, then start the climate, metadata and inventory exports. The first executed climate [source snapshot](https://code.earthengine.google.com/569c4c7613b97dbaca80d92b27a770bc) preserves the calculation. The maintained local script emits full scene IDs; the first inventory used collection-local indices. The inspector accepts either only after checking collection identity and timestamps.

```bash
.venv/bin/python scripts/inspect_climate_panel.py \
  --features data/private/exports/RUN_climate_panel.csv \
  --metadata data/private/exports/RUN_panel_metadata.csv \
  --inventory data/private/exports/RUN_panel_sources.csv \
  --output outputs/new_climate_coverage.json

.venv/bin/python evaluate_panel.py \
  --targets data/private/research-panel/TARGET_RUN/targets.csv \
  --features data/private/exports/RUN_climate_panel.csv \
  --metadata data/private/exports/RUN_panel_metadata.csv \
  --inventory data/private/exports/RUN_panel_sources.csv \
  --allow-retrospective --output outputs/new_comparison.json
```

Replace `RUN` and `TARGET_RUN` with the actual returned filenames. Commands never overwrite immutable study runs. Rerun in a fresh checkout to reproduce identical archived inputs rather than deleting an existing run. Provider revisions can change newly exported imagery, so a fresh export is not guaranteed to reproduce the archived result exactly. This bundle intentionally excludes the combined input matrix and per-row predictions. Exact refitting requires those archived inputs; aggregate figures can be regenerated directly from the included result JSON with `scripts/package/make_figures.py` after installing `requirements-verification.txt`.

The 2024-2025 test has now been evaluated. New parameter searches or alternative outcomes against these same years are exploratory, not new independent validation.

## Source rights and exclusions

The completed study uses UCDP, CHIRPS, MODIS and GAUL geography. No ACLED observations or CAST forecasts enter the result. Read `SOURCE RIGHTS.md` and the report references. MIT covers the code only; it does not relicense provider content.

The v2 additions exclude raw event records, private correspondence, credentials, boundary files, source rasters, combined panel and row-level predictions. Earlier tracked CSVs, plots and logs remain in this repository for continuity; they are unverified historical artifacts and are not evidence for the v2 result. No ACLED data or CAST forecast files are added.

## Citation and contribution

Abyad Zaman led the architectural design and research direction. Substantive AI assistance supported planning, implementation, auditing, analysis/interpretation and drafting. This does not imply independent expert review. Software citation metadata is in `CITATION.cff`; any additional contributor credit should be confirmed before a release. Provider citations and source rights remain separate. The included GitHub Actions workflow runs focused synthetic checks; no remote CI success is claimed before it has actually run.

## Preserved earlier demonstration and workflows

The earlier Earth Engine demonstration (`gee/cattle_movement_risk_model.js`), validator, special-event calendar, import scripts, schemas and documentation remain intact. They are separate from the completed v2 comparison. The new environmental diagnostic is `gee/environmental_research_v2.js`; its indices are uncalibrated and do not observe cattle movement. The monthly study uses `gee/state_month_panel.js`.

<details>
<summary>Earlier README (historical documentation; v2 findings above take precedence)</summary>

# South Sudan Cattle Movement Risk Early Warning Model

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Google Earth Engine](https://img.shields.io/badge/Google%20Earth%20Engine-Enabled-green)](https://earthengine.google.com/)

A research-focused demonstration of using satellite remote sensing and Google Earth Engine to predict cattle movement risk in South Sudan, based on environmental conditions that drive pastoral communities to move their herds in search of water and grazing resources.

**Target Audience**: Academic researchers, UN humanitarian agencies, conflict prevention practitioners, and development organizations working in pastoral conflict contexts.

**Status**: Research/Demonstration Repository (Not Operational)

---

## Table of Contents

- [Overview](#overview)
- [The Causal Logic](#the-causal-logic)
- [Datasets Used](#datasets-used)
- [How to Use This Model](#how-to-use-this-model)
- [Repository Structure](#repository-structure)
- [Validation Status](#validation-status)
- [Limitations](#limitations)
- [Ethics and Responsible Use](#ethics-and-responsible-use)
- [Contributing](#contributing)
- [Citation](#citation)
- [License](#license)
- [Contact](#contact)

---

## Overview

In South Sudan, pastoral communities depend on cattle for their livelihoods and cultural identity. During periods of environmental stress—particularly water scarcity and degraded grazing land—herders must move their cattle to survive. When multiple communities converge on limited resources, competition can escalate into violence.

This model uses freely available satellite data to:
1. **Identify environmental stress conditions** (water scarcity, vegetation decline)
2. **Predict likely cattle movement patterns** based on resource availability
3. **Highlight potential convergence zones** where resource competition may occur
4. **Generate risk indicators** for humanitarian early warning and conflict prevention

**This is a demonstration/research tool**, not a fully operational early warning system. It shows what is possible with Earth observation data and provides a foundation for further development in partnership with local communities and humanitarian organizations.

---

## The Causal Logic

The model is built on the following evidence-based causal chain:

```
┌──────────────────────────────────────────────────────────────────┐
│                    Environmental Stressors                       │
│  • Drought / Reduced Precipitation                               │
│  • Surface Water Depletion                                       │
│  • Vegetation Degradation / Poor Grazing                         │
└─────────────────────┬────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────┐
│                   Pastoral Response                              │
│  • Herd Movement to Find Water and Grazing                      │
│  • Departure from Traditional/Preferred Territories              │
│  • Increased Herd Mobility and Range                            │
└─────────────────────┬────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────┐
│              Resource Convergence                                │
│  • Multiple Communities Move to Same Limited Resource Points     │
│  • Concentration at Remaining Water Sources                      │
│  • Overlap in Grazing Areas                                     │
└─────────────────────┬────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────────────────────────────────────────┐
│              Increased Conflict Risk                             │
│  • Competition Over Water and Pasture                            │
│  • Territorial Disputes                                          │
│  • Cattle Raiding                                               │
│  • Inter-community Violence                                      │
└──────────────────────────────────────────────────────────────────┘
```

**Key Insight**: Environmental stress doesn't *cause* conflict directly, but it acts as a **threat multiplier** by forcing movements that increase the likelihood of resource competition, especially in contexts with existing ethnic tensions, weak governance, and proliferation of weapons.

**Evidence Base**: This logic is supported by extensive research on pastoral conflicts in East Africa (see [docs/methodology.md](docs/methodology.md) for references).

---

## Datasets Used

This model leverages multiple free, publicly available satellite datasets:

| Dataset | Purpose | Resolution | Provider |
|---------|---------|------------|----------|
| **CHIRPS** | Precipitation & drought monitoring | 5.5 km, daily | UC Santa Barbara |
| **JRC Global Surface Water** | Surface water extent & change | 30 m | European Commission JRC |
| **Landsat 8/9 Collection 2 L2** | Recent optical water proxy and 30-day change | 30 m source, summarized here | USGS/NASA |
| **MODIS NDVI** | Vegetation health & grazing quality | 250 m product, composited here | NASA |
| **Sentinel-1** | Radar water proxy | 10 m source, summarized here | ESA/Copernicus |
| **SRTM** | Slope and terrain | 30 m | USGS/NASA |
| **ESA WorldCover** | Habitat suitability | 10 m | ESA |
| **WorldPop** | Population-pressure context | 100 m | WorldPop Project |
| **ACLED or another vetted event table** | Historical conflict context and validation | Event-level | Data provider |
| **UCDP GED v26.1** | Independent event-level validation through 2025 | Event-level | Uppsala University |
| **UCDP Candidate v26.0.7** | Provisional 2026 monitoring context | Event-level | Uppsala University |
| **Aggregate conflict export** | State/county-period validation totals when event points are unavailable | Administrative unit and period | Data provider |
| **News/context metadata** | Auditable secondary context; not yet an EWI feature | Article and administrative unit | Publisher |
| **Cattle observations** | Optional camp/GPS/route comparison layer; not yet EWI feature | Point observations | Approved partner/source |

All environmental datasets are accessed through Google Earth Engine. Conflict data is not downloaded by the script: it must be imported as a normalized private GEE Asset, or the script can be run with clearly labeled synthetic demonstration points. See [docs/data_sources.md](docs/data_sources.md) and [docs/deployment.md](docs/deployment.md).

---

## How to Use This Model

### Prerequisites

1. **Google Earth Engine access**: Sign up at [earthengine.google.com](https://earthengine.google.com) and confirm that the Code Editor can access the public datasets listed above.

2. **Basic JavaScript Knowledge**: GEE uses JavaScript for scripting (basic familiarity helpful but not required)

3. **Context and safety review**: Read [ethics.md](docs/ethics.md), [limitations.md](docs/limitations.md), and [validation.md](docs/validation.md) before running or sharing outputs.

### Running the Model

**Option 1: Demonstration run**

1. Open the [Google Earth Engine Code Editor](https://code.earthengine.google.com)

2. Copy the contents of [`gee/cattle_movement_risk_model.js`](gee/cattle_movement_risk_model.js)

3. Paste into the Code Editor

4. Review the configuration section at the top of the script. At minimum, set `ANALYSIS_DATE` to a completed date in the past.

5. The default `CONFLICT_DATA_MODE = 'asset'` requires an imported point-event conflict asset. With aggregate-only access, set it to `'none'` to run the satellite/environmental baseline and export Admin 1 summaries; conflict risk will be zero and must not be interpreted as measured absence of violence. Set it to `'synthetic_demo'` only for a code-only pipeline check; the Console will warn and those outputs must not be treated as evidence.

6. Click **Run**, inspect the Console for empty-collection errors, and review the generated Tasks before starting exports.

7. Use the Map panel to inspect the environmental indicators, conflict-context layer, composite index, change detection, and priority classes.

8. Start exports only for an approved research or humanitarian workflow. Public-facing products should be aggregated and spatially coarsened as described in [docs/ethics.md](docs/ethics.md).

The script also adds current and preceding 30-day Landsat 8/9 optical water
composites. If no usable image is found, a zero fallback is used and the
Console prints a warning; inspect this before interpreting results. Optional
cattle observations can be enabled only after importing an approved asset and
remain a comparison layer rather than an EWI feature.

**Option 2: Run with an imported conflict asset**

1. Obtain conflict data under an appropriate agreement; do not put API keys or restricted source files in this repository.
2. Normalize it to the schema in [docs/deployment.md](docs/deployment.md) and import it into your private GEE Assets.
3. Set `CONFLICT_DATA_MODE = 'asset'` and replace `CONFLICT_ASSET_ID` with the imported asset ID.
4. Run a historical, out-of-sample validation before interpreting the conflict-context layer as a predictor.

The script is functional in the GEE Code Editor, but it is a research demonstration—not a deployed service. It does not call the ACLED API, schedule jobs, send alerts, or provide an operational dashboard.

---

## Repository Structure

```
south-sudan-cattle-movement-early-warning/
│
├── README.md                          # This file - main documentation
├── LICENSE                            # MIT License
│
├── gee/
│   └── cattle_movement_risk_model.js  # Main GEE research model
├── validate_model.py                  # Guarded validation/diagnostics script
├── scripts/check_data_contracts.py    # Dependency-free input CSV checker
├── scripts/prepare_acled_aggregate.py # XLSX-to-canonical aggregate converter
├── scripts/prepare_ucdp_data.py       # Private UCDP South Sudan extractor
├── requirements.txt                   # Python validation dependencies
├── schemas/                            # Header-only input contract examples
├── data/special_events_2021_2026.csv   # Sourced calendar context features
├── tests/                             # Dependency-free repository checks
├── validation_dataset_full.csv        # Incomplete provisional export; not benchmark evidence
├── validation_run.log                 # Historical run log; do not treat as current results
│
└── docs/
    ├── architecture.md                # Processing flow and component boundaries
    ├── data_dictionary.md             # Output layers, units, ranges, sensitivity
    ├── data_sources.md                # Dataset provenance and access
    ├── data_contracts.md               # Aggregate/news/cattle input schemas
    ├── ucdp_api_access_request.md      # Fill-in template for UCDP access
    ├── acled_access_followup_email.md  # ACLED use-case and publication draft
    ├── special_events.md               # Calendar hypotheses and evaluation
    ├── deployment.md                  # GEE setup and conflict-asset schema
    ├── ethics.md                      # Responsible-use and governance guidance
    ├── limitations.md                 # Failure modes and uncertainty
    ├── methodology.md                 # Methods and equations
    └── validation.md                  # Reproducible validation protocol and status
```

---

## Validation Status

The checked-in CSV is not a valid performance benchmark yet. It contains 532 rows, but EWI is missing for 411 rows and all conflict-positive rows in the current export lack EWI. The previous validator filled those values with an unweighted mean and reported an overstated AUC; that behavior has been removed.

Run the validator only after exporting a complete dataset with an EWI value for every labeled sample:

```bash
python3 -m pip install -r requirements.txt
python3 validate_model.py --input validation_dataset_full.csv
```

The default command now fails on incomplete data instead of silently imputing scores. The historical `validation_run.log` and image files are retained as provenance of an earlier run, not as claims that the current model is validated. See [docs/validation.md](docs/validation.md) for the required temporal split, leakage checks, uncertainty reporting, and acceptance criteria.

When the ACLED response arrives, validate the aggregate export before any
normalization:

```bash
python3 scripts/check_data_contracts.py \
  --contract aggregate-conflict path/to/aggregate_conflict.csv
```

See [docs/data_contracts.md](docs/data_contracts.md). Do not convert
administrative totals into invented event coordinates.

The current derived files are intentionally separated by evaluation role:

```text
data/private/acled_south_sudan_admin1_weekly_2021_2024.csv  # historical backtest
data/private/acled_south_sudan_admin1_weekly_2025.csv       # independent holdout
data/private/acled_south_sudan_admin1_weekly_2026_partial.csv # monitoring only
```

## Limitations

This model has important limitations that users must understand:

### Technical Limitations

- **Spatial Resolution**: 1-5 km resolution may miss small but critical water points
- **Temporal Lag**: Satellite data has 3-21 day processing lag; not for real-time response
- **Cloud Cover**: Optical satellite data affected by clouds, especially in wet season
- **Validation Data**: Limited ground truth data for model calibration

### Conceptual Limitations

- **Correlation ≠ Causation**: Environmental stress is associated with conflict risk but doesn't directly cause it
- **Oversimplification**: Pastoral decision-making is complex; model doesn't capture social, political, cultural factors
- **Non-Stationarity**: Climate change and conflict are altering historical patterns

### Use Case Limitations

- ✅ **Good for**: Seasonal risk assessment (weeks-months ahead), broad spatial patterns, humanitarian preparedness
- ❌ **Not suitable for**: Real-time emergency response, pinpoint location predictions, resource allocation decisions alone

**See [docs/limitations.md](docs/limitations.md) for comprehensive discussion of all limitations and how to work within them.**

---

## Ethics and Responsible Use

### ⚠️ Critical Ethical Considerations

Using predictive models in conflict contexts carries significant ethical responsibilities:

1. **Do No Harm**: Risk maps could be misused for targeting or surveillance
   - Share detailed outputs only with vetted humanitarian partners
   - Limit spatial precision in public materials
   - Never identify specific ethnic groups in risk assessments

2. **Community Participation**: Affected communities should have voice in how they are represented
   - This is currently a top-down model; community co-design is needed for operational use
   - Local knowledge should validate and complement, not be replaced by, satellite data

3. **Data Security**: Conflict-related data must be protected
   - Require data use agreements for detailed outputs
   - Encrypt sensitive information
   - Implement access controls

4. **Conflict Sensitivity**: Interventions can have unintended consequences
   - Frame issues in terms of environmental conditions, not ethnic identities
   - Work with peacebuilding actors, not just humanitarian ones
   - Avoid stigmatizing pastoral livelihoods

**See [docs/ethics.md](docs/ethics.md) for detailed ethical guidelines, governance recommendations, and responsible communication practices.**

---

## Contributing

This is a research demonstration repository. Contributions are welcome, particularly:

- **Validation Data**: Ground truth cattle movement or conflict data (with ethical safeguards)
- **Model Improvements**: Enhanced algorithms, additional datasets, calibration methods
- **Documentation**: Clearer explanations, translations, case studies
- **Ethical Review**: Feedback from conflict-sensitive programming experts and community representatives

**Before contributing**, please:
1. Read the [ethics guidelines](docs/ethics.md)
2. Open an issue to discuss proposed changes
3. Ensure any data shared has appropriate permissions and protections

---

## Citation

If you use this model or methodology in your research or operational work, please cite:

```
Obsidian-Thinker (2026). South Sudan Cattle Movement Risk Early Warning Model. 
GitHub repository: https://github.com/Obsidian-Thinker/south-sudan-cattle-movement-early-warning
```

**Academic/Technical References**: See bibliography in [docs/methodology.md](docs/methodology.md)

---

## Future Development

Potential enhancements for operational implementation:

- [ ] Calibrate model weights using GPS tracking data from pastoral communities (with consent)
- [ ] Integrate near-term weather forecasts for 1-2 week ahead predictions
- [ ] Develop mobile/SMS-based two-way information system with communities
- [ ] Create separate wet season model focusing on flooding dynamics
- [ ] Implement uncertainty quantification framework
- [ ] Replace demonstration conflict points with a vetted, normalized event asset
- [ ] Re-export complete, time-indexed validation data and run out-of-sample tests
- [ ] Add forecast rainfall and flood/access indicators for prospective use
- [ ] Build partnerships with local peace committees and NGOs
- [ ] Develop governance structure with ethics oversight and community representation

---

## Related Work

- **FEWS NET**: Famine Early Warning Systems Network (food security focus)
- **ICPAC**: IGAD Climate Prediction and Applications Centre (regional climate services)
- **IOM DTM**: Displacement Tracking Matrix (population mobility)
- **UNOSAT**: UN satellite analysis for humanitarian action

This model complements existing systems by focusing specifically on the environmental drivers of pastoral mobility and resource competition.

---

## Acknowledgments

This demonstration model is inspired by the work of humanitarian organizations, conflict researchers, and pastoral communities working toward peace in South Sudan. 

**Datasets**: We gratefully acknowledge the providers of open satellite data (NASA, European Commission JRC, UCSB, WorldPop) that make this analysis possible.

**Context**: Our understanding is informed by extensive research on pastoral livelihoods and conflicts in South Sudan by organizations including Mercy Corps, Saferworld, Conciliation Resources, and many others.

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**Note**: While the code is open source, please review the [ethics guidelines](docs/ethics.md) for responsible use of model outputs, particularly regarding data sharing and conflict sensitivity.

---

## Contact

**Repository Maintainer**: Obsidian-Thinker

**For Questions or Collaboration**:
- Open an issue in this repository
- For sensitive topics (security, ethics): [Contact through private channels]

**For Operational Use Inquiries**:
If you are a humanitarian organization or researcher interested in adapting this model for operational use, please reach out to discuss partnership, ethical safeguards, and community engagement requirements.

---

**Disclaimer**: This model is a research demonstration tool. It is not a fully operational early warning system and has not been validated for operational decision-making. Users must understand the limitations and ethical considerations before using model outputs to inform any interventions. The authors and contributors assume no liability for decisions made based on model outputs.

</details>
