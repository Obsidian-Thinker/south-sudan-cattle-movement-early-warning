# Source rights and attribution

Reviewed 10 December 2026. The v2 additions contain original analysis and aggregate research outputs. Earlier tracked artifacts are preserved separately from the v2 evidence. It does not distribute source event records, GAUL boundary files, source rasters, the combined input panel or row-level predictions. Rights in provider material remain with the provider.

| Component | Terms / source | Treatment in review bundle |
|---|---|---|
| Project code | MIT, see `LICENSE` | Included with copyright notice. The code license does not extend to provider data. |
| UCDP GED 26.1 | [Download centre](https://ucdp.uu.se/downloads/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Attribution, transformation description and aggregate results included. Keeping raw files private is a repository choice, not a statement that UCDP bans redistribution. |
| CHIRPS v2 daily | [Catalogue and public-domain notice](https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRPS_DAILY) | Source reference and original derived analysis included. No raw imagery. V2 production is scheduled to end after December 2026; do not silently substitute V3 for this frozen experiment. |
| MODIS MOD13Q1 V6.1 | [Catalogue and use notice](https://developers.google.com/earth-engine/datasets/catalog/MODIS_061_MOD13Q1) | QA rules and source credit included. No raw imagery. |
| GAUL 2015 | [Catalogue](https://developers.google.com/earth-engine/datasets/catalog/FAO_GAUL_2015_level1), [full license](https://developers.google.com/earth-engine/datasets/catalog/DataLicenseGAUL2015.pdf) | Fixed study geography credited. No boundary data or combined geospatial input panel distributed. Noncommercial/reuse conditions are distinct from the code's MIT license. |
| ACLED / CAST | [EULA](https://acleddata.com/eula), [usage terms](https://acleddata.com/contentusage) | No data, forecast files, CAST visuals or benchmark results included. Research account access does not itself settle all model-training and external-use permissions. |
| Legacy environmental diagnostic image | Source list in report appendix: LSIB, JRC, SRTM, ESA WorldCover, WorldPop, CHIRPS and MODIS | Original analytical visualization only, clearly separate from the evaluated panel. No source rasters distributed. |

## UCDP references and modification notice

Conflict records: UCDP Georeferenced Event Dataset, Global version 26.1, CC BY 4.0. Records were filtered to South Sudan and transformed into a precision-aware state-month panel. Analysis and conclusions are the author's and do not imply provider endorsement.

Required references: Sundberg, Ralph and Erik Melander (2013), *Introducing the UCDP Georeferenced Event Dataset*, Journal of Peace Research 50(4); Davies, Shawn, Therése Pettersson and Magnus Öberg (2026), *Organized violence 1989-2025, and violent political protests*, Journal of Peace Research, [DOI](https://doi.org/10.1093/jopres/xjag046). UCDP is part of DEMSCORE, Swedish Research Council infrastructure grant 2021-00162.

Administrative geography: FAO's Global Administrative Unit Layers (GAUL), implemented within CountrySTAT and AMIS. The report carries the full source attribution. Names were harmonized; no geometry changes or data redistribution are claimed.

## Release status

This is an unreleased v2 draft proposed through the existing repository. Branch push and draft PR are authorized; merge, a versioned release and website publication remain pending. No conference/journal submission, permission change or reviewer communication is part of this PR. The owner should review the diff and final presentation before release. Any future distribution of excluded input data needs a separate source-by-source review. No provider endorses this study.
