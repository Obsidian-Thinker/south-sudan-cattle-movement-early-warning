# UCDP API access request template

Use the following template to request an API token from the UCDP API maintainer.
Replace every `[FILL IN]` field before sending. Do not include an API token in
this repository, email thread, screenshot, or public portfolio.

**To:** mertcan.yilmaz@pcr.uu.se  
**Subject:** UCDP API Access Request — South Sudan Cattle Movement Early Warning Research

```text
Hello Mr. Yilmaz,

I am writing to request an access token for the UCDP API.

Name: [FILL IN: your full name]
Affiliation: [FILL IN: school, university, organization, or independent researcher]
Role: [FILL IN: student / independent researcher / other]
Email: [FILL IN: the email address associated with this request]

Project / intended use:

I am developing a research and educational demonstration called the South Sudan
Cattle Movement and Conflict Early Warning System. The project combines Google
Earth Engine satellite indicators—including rainfall, surface water, recent
Landsat water patterns, vegetation condition, terrain, and optional approved
cattle observations—with historical conflict context for South Sudan.

I would like to use UCDP data as an independent conflict-data source for
historical validation and comparison. Specifically, I am interested in the UCDP
Georeferenced Event Dataset (gedevents), using a fixed versioned API endpoint,
for events located in South Sudan from 2021 through 2025 and, if available and
permitted, the latest available 2026 observations. The data would be used to
aggregate conflict events and reported deaths by time period and administrative
area, compare them with environmental and cattle-movement indicators, and
document model limitations, false positives, and false negatives.

This is a non-commercial, research/college-portfolio project. It is not an
operational alerting service, does not identify individuals, and will not be
used to direct military activity, target communities, or make decisions about
individual people. Any public write-up will describe the data source, cite UCDP
according to its requirements, preserve the API version used, and report the
model as experimental rather than validated for operational deployment.

Requested access:
- UCDP Georeferenced Event Dataset (gedevents)
- A versioned API endpoint suitable for reproducible research
- South Sudan records for 2021–2025, plus 2026 if available under the access
  terms
- The relevant codebook and guidance on citation/attribution

I will keep the token private, use it only for this project, respect the API
request limits and UCDP terms, and avoid redistributing restricted raw data.

Please let me know if you need any additional information about the project,
my affiliation, or the intended use of the data.

Kind regards,
[FILL IN: your name]
[FILL IN: affiliation, if applicable]
[FILL IN: optional project or portfolio URL]
```

## Before sending

- Replace all `[FILL IN]` fields.
- If you are unaffiliated, write `Independent student researcher` rather than
  inventing an institution.
- Keep the request focused on `gedevents`; ask for additional yearly datasets
  only if UCDP says they are necessary for the proposed validation.
- Save the sent email and UCDP response privately as provenance records.
- Never commit the token. Store it locally as an environment variable such as
  `UCDP_ACCESS_TOKEN` if access is granted.

## After access is granted

Record these items in the private research log:

1. The exact UCDP dataset version and codebook version.
2. The date the token/access was received.
3. The filters and date range used for every extraction.
4. The UCDP citation and attribution text required by the access terms.
5. The checksum or other identifier of any private derived file, if permitted.

The first extraction should be limited to South Sudan and the agreed date range.
Do not download the entire global GED when a country- and date-filtered query
is sufficient.
