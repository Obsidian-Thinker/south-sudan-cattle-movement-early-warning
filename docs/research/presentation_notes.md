# Presentation notes

Eight slides, approximately five minutes. Prepared with AI assistance.

## Slide 1

Notes
About 25 seconds. I started with a question about cattle and resource conditions. The completed experiment asks a narrower question: whether weather indicators add predictive information about recorded organized violence.
This is a student working paper prepared with AI assistance. Independent methodological review remains pending.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 2

Notes
About 35 seconds. A map of resource conditions does not show that cattle moved or that violence will occur. The comparison therefore starts with a history baseline.
Adding exactly two weather variables lets us ask whether they improve prediction on the same later observations. It does not identify a causal mechanism.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 3

Notes
About 40 seconds. UCDP covers a defined subset of lethal organized violence, with actor and conflict inclusion rules. It cannot independently validate herd movement.
The pipeline uses reported administrative names rather than treating centroids as precise incident locations. Country-level uncertainty can affect all states. A clear positive record takes precedence while retaining the ambiguity flag.
The 2015 boundary system and source administrative names may not perfectly align historically.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 4

Notes
About 40 seconds. Scaling and encoding use training years only. The tuning period selects decision thresholds, and the first predictive evaluation uses 2024–2025.
Weather summaries compare each seasonal window with a fixed 2001–2010 baseline. For a January target, observations cover September through November, leaving December out.
Both event histories and imagery come from retrospective releases. This lag does not recreate a real-time forecast. The 2024–2025 test has now been seen.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 5

Notes
About 45 seconds. Each state contributes 24 possible test months. Weather rules remove 72 rows. Among the remaining 168, 91 labels remain uncertain, leaving 77 known-label observations.
Selection varies across states and calendar quarters. Jonglei, Unity and Upper Nile each have only three usable test rows. All eight usable first-quarter rows are positive, illustrating how selective this comparison is.
These are sequential counts, not three independent populations.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 6

Notes
About 45 seconds. Lower log loss slightly favors adding weather, while both ranking measures slightly favor the history baseline. These differences do not provide a convincing benefit.
Paired state resampling and quarter resampling both span zero. With ten state clusters and eight quarters, their uncertainty estimates remain fragile.
At the tuning-selected threshold the weather model has 27 false positives and misses five of nineteen positives. A statistical threshold is not an intervention policy.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 7

Notes
About 40 seconds. The main analysis leaves uncertainty unresolved. This slide asks how the comparison changes under two extreme assumptions for the quality-accepted rows with unknown labels.
Assigning all zero reverses the small apparent benefit. Assigning all one favors weather. Neither scenario supplies true labels or formal best and worst bounds. Their purpose is to make the unresolved outcomes visible.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json

## Slide 8

Notes
About 35 seconds. The defensible conclusion concerns this specification and selected observations. It does not show that climate has no relationship with violence.
The next useful step is methodological review and better independent observations. Changing countries or adding model complexity would not repair the present measurement gap.
The package acknowledges the original challenge context and AI assistance. It establishes no field deployment, prospective warning skill or independent livestock validation.


Sources
UCDP GED 26.1: https://ucdp.uu.se/downloads/; codebook: https://ucdp.uu.se/downloads/ged/ged261.pdf
Frozen results: docs/artifacts/state_month_exploratory_comparison.json; coverage: docs/artifacts/package_evidence_audit.json
Related-work and source-access matrix: docs/research/literature_review.md
UCDP licensing: https://ucdp.uu.se/downloads/; CC BY 4.0. Administrative geography: FAO GAUL 2015.

Full dataset references: Sundberg and Melander (2013), Introducing the UCDP Georeferenced Event Dataset, Journal of Peace Research 50(4); Davies, Pettersson and Öberg (2026), Organized violence 1989–2025, and violent political protests, https://doi.org/10.1093/jopres/xjag046. UCDP is part of DEMSCORE, Swedish Research Council infrastructure grant 2021-00162.
Administrative boundaries: The Global Administrative Unit Layers (GAUL) dataset, implemented by FAO within the CountrySTAT and Agricultural Market Information System (AMIS) projects. No boundary files are distributed.
