# ACLED access follow-up email

Replace the remaining `[FILL IN]` fields and send this to
`access@acleddata.com`. The registration wording below explains that you used
your school email rather than personal Google/Gmail authentication.

**Subject:** Research Data Access Request — South Sudan Cattle Movement and Conflict Early Warning Project

```text
Dear ACLED Access Team,

Thank you for your response. I registered on myACLED using my school-issued
AISD email address rather than a personal Google/Gmail account. Your message
indicated that my registration was not visible in your system, so I would be
grateful if you could verify whether the registration has been received or let
me know whether I need to activate the account again.

My name is Abyad Zaman, and I am an AISD student developing a non-commercial
research and educational project titled the South Sudan Cattle Movement and
Conflict Early Warning System.

Project purpose
---------------

The project investigates whether environmental stress—such as reduced rainfall,
surface-water change, vegetation decline, and difficult terrain—is associated
with increased cattle movement and possible resource-convergence pressure in
South Sudan. The model uses Google Earth Engine and publicly available satellite
datasets including CHIRPS, MODIS, Landsat, Sentinel-1, JRC Global Surface Water,
SRTM, ESA WorldCover, and population-context data.

The model does not track individual herds or identify individual people. It
produces research indicators of environmental conditions that may be associated
with cattle movement and resource competition. It is not intended to direct
military activity, target communities, identify vulnerable individuals, or make
automated intervention decisions.

Intended publication and format
-------------------------------

This is primarily a college admissions and educational portfolio project that I
am upgrading into a more rigorous research demonstration. I plan to publish the
code and documentation in a public GitHub repository and may prepare a short
educational report or presentation. The public repository will contain the
model code, data schemas, methods, limitations, ethics guidance, and
reproducibility instructions.

I will not publish or redistribute raw ACLED data, row-level event records,
precise event coordinates, source articles, API credentials, or private GEE
assets. Raw and detailed ACLED-derived files will remain in a private local
workspace or private research asset. Any public map, table, or summary derived
from ACLED data will be aggregated or spatially coarsened and will only be
published after confirming that it is permitted under ACLED's terms.

Data transformation process
---------------------------

For the current aggregate-data workflow, I plan to:

1. Filter the authorized data to South Sudan.
2. Analyze 2021–2024 as the historical development period and retain 2025 as
   an independent holdout period. Any partial 2026 data will be labeled as
   monitoring context rather than a complete validation year.
3. Use ACLED's documented event categories and definitions rather than creating
   an alternative conflict definition from headlines or keywords.
4. Aggregate permitted records by administrative unit and weekly period.
5. Preserve event counts, fatalities, and permitted exposure/context fields.
6. Keep explicit zero-event periods separate from missing data.
7. Join the aggregate conflict labels to administrative-level satellite model
   summaries for a leakage-safe historical evaluation.

The conflict labels will refer to a declared future prediction horizon, while
any conflict-history feature will use only information available before the
model's analysis date. This is intended to prevent accidentally evaluating the
model on the same events used to construct its predictors.

I am also using UCDP GED as a separate, independently documented comparison
source. I will not merge UCDP and ACLED records into one supposedly identical
dataset; differences between the sources will be documented as part of the
limitations and robustness analysis.

Public information and access controls
---------------------------------------

The public repository will not include ACLED raw files or downloadable
ACLED-derived event tables. It will include code and documentation so that
authorized researchers can obtain and process their own data under the
applicable terms. I will keep private GEE assets and exported detailed results
restricted, and I will not publish live or near-real-time risk maps.

For the public portfolio, I plan to emphasize reproducible methodology,
historical validation, false-positive and false-negative analysis, uncertainty,
ethical safeguards, and limitations rather than presenting the output as a
deployable operational alert system.

Request
-------

Could you please confirm:

1. Whether my myACLED registration is active and correctly associated with my
   AISD email address.
2. Whether the aggregate South Sudan data product I currently have is the
   appropriate product for this administrative-level historical validation.
3. Whether there is a recommended current aggregate export or update process
   for extending the dataset through the latest available period.
4. Whether aggregated or spatially coarsened derived summaries may be shown in
   a public educational portfolio, and what restrictions apply.
5. What ACLED attribution, citation, versioning, and data-retention language I
   should include in the repository and research report.
6. If the aggregate product is insufficient for a future, more spatially
   detailed research question, whether you would recommend a particular
   research access level. I am not requesting raw event-level access at this
   stage unless ACLED considers it appropriate.
7. Whether there are any additional safeguards you recommend for a project
   involving conflict-sensitive and pastoral-movement indicators.

Repository: [FILL IN: GitHub URL, if you are ready to share it]
Project contact: [FILL IN: your email address]

Thank you for your guidance. I want to ensure that the project is useful for
research and education while respecting ACLED's data-use requirements and the
safety of affected communities.

Kind regards,

Abyad Zaman
AISD
```

## Before sending

- Confirm that your AISD registration has been activated.
- Add the public GitHub URL only after the repository no longer exposes the
  tracked validation coordinates, labels, old log, and result images.
- Add your preferred contact email.

The strongest version of this project is a transparent, independently evaluated
research demonstration with private sensitive inputs—not a public live alert
map. Its value comes from reproducibility, honest validation, data-source
comparison, safety controls, and a clear explanation of what the satellite
signals can and cannot infer.
