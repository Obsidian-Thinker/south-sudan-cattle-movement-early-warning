Update my existing portfolio with a carefully bounded research project about South Sudan. Preserve the site's current typography, components, navigation and visual style. Do not redesign unrelated pages or deploy/publish automatically.

First inspect the existing project content and data model. If an entry already exists under Cattle, South Sudan, cattle-movement early warning or a similar name, update that entry rather than adding a duplicate. Preserve a concise account of its original motivation, while correcting the current scientific claim.

Use the provided research release as the source of truth. If local access is available, read its `docs/research/summary.md`, `report.md`, `portfolio_and_qa.md` and `docs/artifacts/state_month_exploratory_comparison.json`. Do not use the old public repository's demonstration claims as evidence of measured performance.

Project title: Environmental Indicators and Conflict Prediction in South Sudan
Status: Exploratory retrospective research; independent methods review pending
Tools: Google Earth Engine, Python, UCDP GED 26.1, CHIRPS, MODIS

Suggested card copy:
“An AI-assisted study testing whether rainfall and vegetation indicators improve retrospective prediction of recorded organized violence in South Sudan. The comparison found no robust added benefit and exposed substantial uncertainty in the available observations.”

Build a concise project detail page or expand the existing one using the site's established pattern:

1. Question: Do lagged environmental indicators add predictive information beyond recorded conflict history and seasonality?
2. Motivation: The project began with questions about cattle-related resource pressures. The completed study uses recorded organized violence because it has no independent observations of herd movement.
3. Method: Ten states, 2013–2025. Fit the baseline and the same model plus rainfall/vegetation on 2013–2020, select thresholds on 2021–2023 and evaluate the first predictive test on 2024–2025. All models use the same comparison rows.
4. Coverage: 1,560 designed state-months. In the test, 240 potential observations reduce to 168 with accepted weather, then 77 with known labels, including 19 positive state-months. These are not counts of individual incidents or people.
5. Finding: Log loss is 0.5380 for history versus 0.5346 with weather. The paired difference is −0.00341 with an exploratory state interval of [−0.01800, +0.01559]. Ranking metrics are slightly worse with weather. Unknown-label assumptions reverse the comparison. Say the added value is inconclusive.
6. Limitations: Sparse, unevenly selected observations; uncertain reporting and geographical precision; retrospective releases; no cattle movement validation, causal finding, field deployment or demonstrated operational warning skill. The holdout is now seen.
7. Contribution and disclosure: Abyad Zaman led the architectural design and research direction. Substantive AI assistance supported planning, implementation, auditing, analysis/interpretation and drafting. Independent methodological review remains pending. Keep this disclosure visible in a short methods/credits paragraph. Do not invent collaborators, sole authorship, hours, awards, affiliations, users or impact.

Use a simple evidence figure, preferably `docs/figures/coverage_attrition.svg` or `paired_uncertainty.svg`, with alt text explaining the actual chart. Reuse supplied figures; do not generate documentary imagery or an incident map. Keep exact values and denominators with the chart. Provide a readable mobile layout and accessible links.

Assets to copy into the site's established public-asset directory:
- `deliverables/South Sudan Research Summary.pdf`
- `deliverables/South Sudan Research Report.pdf`
- `deliverables/South Sudan Research Presentation.pdf`
- The selected supplied figure, with its source credit.

Link labels: Read summary, Read full report, View presentation, View code. Verify that the PDFs exist and the links work. The existing GitHub destination is `https://github.com/Obsidian-Thinker/south-sudan-cattle-movement-early-warning`. The v2 work is in a draft PR until merged. Link the reviewed v2 branch or PR while it is pending; do not label the main branch as the completed v2 experiment before merge. Website publication remains a separate action.

Source credit: UCDP GED 26.1, CC BY 4.0, with the required release references in the report; CHIRPS v2; MODIS V6.1; FAO GAUL 2015 administrative geography. State that the analysis does not imply provider endorsement. No ACLED observations or CAST forecasts enter the completed experiment.

Keep all raw/private data, row-level predictions, combined inputs, credentials and correspondence out of website assets. Never restore the old 0.967 AUC claim, a validated cattle-tracking claim, or operational deployment language. Do not describe a working paper as a peer-reviewed publication.

Run the site's existing checks and build, inspect desktop/mobile layouts and confirm accessible link labels and figure alt text. Report the changed files and any missing assets or unverified links. Leave the result as a reviewable draft. Do not push, deploy or publish without a separate explicit instruction.
