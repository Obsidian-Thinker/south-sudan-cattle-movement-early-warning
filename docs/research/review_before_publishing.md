# Your review before publishing

This checklist is for Abyad. The automated checks are complete, but they do not establish your authorship, understanding, scientific validity or permission to make personal claims. Nothing in this checklist represents a journal's approval. Tick an item only after doing it yourself.

## 1. Own the question and interpretation

Read the one-page summary, report pages 1 and 5-8, and slides 2-8. Explain these points aloud without reading the script:

- [ ] The unit is a **state-month**, not a herd, individual incident or person. UCDP records organized violence; this study does not independently observe cattle movement.
- [ ] The comparison asks whether two environmental indicators add value beyond a history/state/seasonal baseline. It does not test a causal effect of climate change.
- [ ] The test starts with 240 possible state-months. Weather rules remove 72. Uncertain labels remove 91 of the remaining 168. That leaves 77 usable rows, including 19 positive state-months. These are not 19 total incidents or deaths.
- [ ] Log loss changes from 0.5380 to 0.5346, a small difference. The paired uncertainty interval spans zero; ranking scores are slightly worse with weather. The conclusion is inconclusive added value.
- [ ] Unknown-label assignments can reverse the comparison. They are illustrative assumptions, not newly discovered outcomes or formal best/worst bounds.
- [ ] The 2024-2025 test has now been seen. No later tuning can honestly reuse it as a new untouched test.

If you cannot explain these yet, keep the public status as a working draft and use the Q&A to identify what to study. Do not replace understanding with memorizing the headline numbers.

## 2. Check the methods and original sources

Read report pages 2-4 and the relevant original source sections. Confirm that each substantive statement you retain matches what you actually read.

- [ ] Read the UCDP GED 26.1 codebook's event/inclusion definitions and precision fields (PDF sections 2-3 and relevant coding rules). Understand why a zero means no qualifying record and why imprecise points cannot all be treated as exact coordinates.
- [ ] Read the CHIRPS and MODIS catalogue descriptions and QA/scale information. Understand that rainfall and greenness do not directly measure accessible drinking water or actual livestock exposure.
- [ ] Read the relevant sections of Dahm et al. (2023) about indicator meaning. The source matrix identifies which other papers were inspected only through abstract/indexed material. Do not claim to have read inaccessible full texts.
- [ ] Walk through `research_panel.py` around the qualifying-record rule and the shifted history windows; `gee/state_month_panel.js` around `observationEnd`; and `evaluate_panel.py` around `model.fit` and threshold selection. Explain why the fitting uses training rows and threshold selection uses tuning rows.
- [ ] Understand the remaining weaknesses: uneven coverage, uncertain reporting, only three usable test rows in some states, no reconstructed historical publication availability, a fixed historical geography, and no separate per-year 80% area gate for baseline NDVI.

Useful source links: [UCDP codebook](https://ucdp.uu.se/downloads/ged/ged261.pdf), [CHIRPS](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY), [MODIS](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD13Q1), [Dahm et al.](https://doi.org/10.1007/s10584-023-03617-x).

## 3. Settle authorship and personal claims

- [ ] Confirm which parts you personally conceived, wrote, coded, checked and interpreted. Remove or revise any first-person sentence that overstates your role.
- [ ] Confirm the early challenge/team attribution. Identify contributors who need named acknowledgement or authorship and confirm their preference before adding their names. Do not infer consent from a group discussion.
- [ ] Keep an accurate AI disclosure. Assistance here included substantive planning, coding, analysis/interpretation and drafting, not only grammar correction. Do not describe the work as entirely independently conducted.
- [ ] Confirm the public author name and any affiliation. Do not imply UN, FAO, UCDP, ACLED, school or mentor endorsement without actual authorization.
- [ ] Remove unsupported awards, hours, deployment, users, humanitarian impact, GPS validation, improved prediction and publication claims. None is established by this experiment.

## 4. Review the actual public materials

- [ ] Open the report, summary, eight-slide PDF, portfolio description and proposed repository README. Check that they tell the same story and preserve the inconclusive result.
- [ ] Inspect the GitHub-ready file list and report citations. The v2 diff must add no raw events, combined input rows, row-level predictions, credentials, private correspondence or source rasters/boundaries. Earlier tracked legacy artifacts remain clearly disclaimed.
- [ ] Keep UCDP/source credits and data-license distinctions. The completed study uses no ACLED observations or CAST forecasts. Code being MIT does not relicense external data.
- [ ] Accept the explicit replication limit: exact refitting needs the privately archived input exports. The public package contains retrieval instructions and hashes, not those combined inputs.
- [ ] Confirm that public links resolve to the **new reviewed study**, not an older demonstration or an unavailable proposed repository. Check that download buttons point to the correct PDF files.

## 5. Choose the publication action

Destination: the existing `Obsidian-Thinker/south-sudan-cattle-movement-early-warning` repository, through the `codex/cattle-v2-research` draft PR. Branch push and draft PR are authorized; merge, v2 release and website publication remain pending.

- [ ] Review the PR diff, PDFs, contribution statement and CI results before merge.
- [ ] Confirm any additional collaborators who need credit. Abyad's architectural design and research direction are credited; retain substantive AI disclosure.
- [ ] Treat the older tracked CSV, plots and log as unverified historical artifacts, not v2 evidence. The v2 additions exclude private inputs and row-level predictions.
- [ ] Approve merging, publishing a versioned release and publishing website changes as separate actions.

## Strongly recommended external review

Ask a statistics/data-science teacher or conflict/geospatial researcher to review `docs/research/reviewer_brief.md`, especially the selected 77-row test and event precision rules. This is a recommendation for scientific confidence, not a claim that GitHub universally requires a mentor. If no review occurs, keep **independent methods review pending** and do not say peer-reviewed or externally validated.

Any confirmed numerical error should produce a separately documented correction while preserving the first result. A preference for another model does not justify silently optimizing the evaluated test.
