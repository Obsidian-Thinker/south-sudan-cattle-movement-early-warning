# Data Sources and Access Guide

## Overview

This document provides detailed information about all datasets used in the cattle movement risk early warning model, including access procedures, data characteristics, and processing requirements.

## Primary Environmental Datasets

### 1. CHIRPS - Precipitation Data

**Full Name**: Climate Hazards Group InfraRed Precipitation with Station data

**Provider**: University of California, Santa Barbara (UCSB) Climate Hazards Center

**Access**:
- Google Earth Engine: `UCSB-CHG/CHIRPS/DAILY` or `UCSB-CHG/CHIRPS/PENTAD`
- Direct download: https://www.chc.ucsb.edu/data/chirps
- No account required for GEE access

**Characteristics**:
- Spatial Resolution: 0.05° (~5.5 km at equator)
- Temporal Resolution: Daily, pentadal, monthly
- Temporal Coverage: 1981-present (updated regularly)
- Latency: ~3 weeks
- Geographic Coverage: 50°S to 50°N (covers all of Africa)

**Use in Model**: 
- Primary precipitation input for water scarcity index
- Calculate anomalies relative to 30-year climatology
- Identify dry spells and drought conditions

**Citation**:
> Funk, C., Peterson, P., Landsfeld, M., et al. (2015). The climate hazards infrared precipitation with stations—a new environmental record for monitoring extremes. *Scientific Data*, 2, 150066.

---

### 2. JRC Global Surface Water

**Full Name**: Joint Research Centre Global Surface Water

**Provider**: European Commission Joint Research Centre

**Access**:
- Google Earth Engine: `JRC/GSW1_4/GlobalSurfaceWater` (summary stats), `JRC/GSW1_4/MonthlyHistory` (monthly)
- Direct download: https://global-surface-water.appspot.com/
- No account required

**Characteristics**:
- Spatial Resolution: 30 meters
- Temporal Coverage: 1984-2021
- Data Basis: Landsat 5, 7, 8 imagery (3+ million scenes)
- Update Frequency: Periodic (major updates every few years)

**Key Layers**:
- **Occurrence**: Frequency of water presence (0-100%)
- **Change**: Pixel-level water presence changes
- **Seasonality**: Number of months water is present
- **Transitions**: Changes in water permanence

**Use in Model**:
- Identify permanent and seasonal water bodies
- Detect changes in surface water extent
- Locate critical watering points for livestock

**Citation**:
> Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface water and its long-term changes. *Nature*, 540, 418-422.

---

### 3. Landsat 8/9 Collection 2 Level 2

**Provider**: USGS/NASA

**Access**:
- Google Earth Engine: `LANDSAT/LC08/C02/T1_L2` and `LANDSAT/LC09/C02/T1_L2`
- Dataset guide: https://developers.google.com/earth-engine/guides/landsat

**Use in Model**:
- Build current and preceding 30-day surface-reflectance composites.
- Derive an optical water proxy from MNDWI and NDWI.
- Compare the two windows as a recent water-presence change signal.

The Landsat layer complements, rather than replaces, JRC Global Surface Water.
It is affected by cloud masking, thresholds, mixed pixels, and image
availability. It is not a direct measure of livestock access or herd movement.

### 4. MODIS Vegetation Indices

**Full Name**: Moderate Resolution Imaging Spectroradiometer NDVI/EVI Products

**Provider**: NASA EOSDIS Land Processes Distributed Active Archive Center (LP DAAC)

**Access**:
- Google Earth Engine: 
  - `MODIS/061/MOD13Q1` (Terra, 16-day, 250m source product; used by the script)
- Direct download: https://lpdaac.usgs.gov/
- Free but requires NASA Earthdata login

**Characteristics**:
- Spatial Resolution: 1 km (A2 product), 250m (Q1 product)
- Temporal Resolution: 16-day composite
- Temporal Coverage: 2000-present (Terra), 2002-present (Aqua)
- Latency: ~8 days

**Key Bands**:
- **NDVI**: Normalized Difference Vegetation Index (-1 to 1, typically 0-0.9 for vegetation)
- **EVI**: Enhanced Vegetation Index (improved sensitivity in high biomass areas)

**Use in Model**:
- Assess grazing land vegetation health
- Calculate vegetation anomalies
- Identify areas of vegetation stress

The script selects the `NDVI` band from `MODIS/061/MOD13Q1`; it does not use
EVI or the older `006` collection IDs listed in some legacy examples.

**Citation**:
> Didan, K. (2015). MOD13Q1 MODIS/Terra Vegetation Indices 16-Day L3 Global 250m SIN Grid. NASA EOSDIS LP DAAC. Cite the collection version used in the GEE run.

---

### 5. NASA SMAP Soil Moisture (Optional)

**Full Name**: Soil Moisture Active Passive

**Provider**: NASA

**Access**:
- Google Earth Engine: `NASA_USDA/HSL/SMAP10KM_soil_moisture` (processed version)
- Direct download: https://nsidc.org/data/smap
- Free with NASA Earthdata account

**Characteristics**:
- Spatial Resolution: 10 km (downscaled) or 36 km (native)
- Temporal Resolution: Daily or 3-day composite
- Temporal Coverage: April 2015-present
- Latency: 1-3 days

**Use in Model**:
- Supplementary water availability indicator
- Can correlate with vegetation stress
- Useful for predicting vegetation response to rainfall

---

## Contextual Datasets

### 6. WorldPop Population Density

**Provider**: WorldPop Project (University of Southampton)

**Access**:
- Google Earth Engine: `WorldPop/GP/100m/pop`
- Direct download: https://www.worldpop.org/
- Open access, no account required

**Characteristics**:
- Spatial Resolution: 100 meters
- Temporal Coverage: 2000-2020 (annual)
- Type: Estimated population counts per pixel

**Use in Model**:
- Contextualize risk assessment with population density
- Identify settlement areas at risk of cattle-related incidents
- Weight risk by potential affected populations

---

### 7. FAO Livestock Density (GLiPHA)

**Full Name**: Global Livestock Production and Health Atlas

**Provider**: Food and Agriculture Organization (FAO)

**Access**:
- Website: http://www.fao.org/ag/againfo/resources/en/glw/home.html
- Alternative: https://dataverse.harvard.edu/dataverse/glw
- Open access

**Characteristics**:
- Spatial Resolution: ~10 km
- Species: Cattle, sheep, goats, pigs, chickens
- Year: 2010 (last major update)
- Note: South Sudan data may be limited; consider using regional estimates

**Use in Model**:
- Estimate baseline cattle density
- Identify areas with high livestock populations
- Context for conflict potential (more animals = higher stakes)

**Alternative**: Contact local ministries of agriculture or FEWS NET for more recent estimates

---

### 8. ACLED Conflict Events

**Full Name**: Armed Conflict Location & Event Data Project

**Provider**: ACLED (NGO)

**Access**:
- Website: https://acleddata.com/
- Access terms and availability depend on the user's account and intended use.
- This repository does not call the ACLED API and does not include ACLED data.
- Users must import an approved, normalized event table into a private GEE
  Asset; see [deployment.md](deployment.md).

**Characteristics**:
- Temporal Coverage: Varies by country; South Sudan from 2011-present
- Temporal Resolution: Event-level (with dates)
- Spatial Precision: Geographic coordinates for most events
- Event Types: Battles, violence against civilians, protests, explosions, etc.

**Use in Model**:
- Optional historical conflict-context input after normalization
- Independent validation labels only when separated from the feature lookback
- Event type and notes should be filtered using a documented protocol; keyword
  matching alone is not a reliable ground-truth definition

**Citation**:
> Raleigh, C., Linke, A., Hegre, H., & Karlsen, J. (2010). Introducing ACLED: An Armed Conflict Location and Event Dataset. *Journal of Peace Research*, 47(5), 651-660.

---

### 9. UCDP Conflict Data

**Full Name**: Uppsala Conflict Data Program Georeferenced Event Dataset

**Provider**: Department of Peace and Conflict Research, Uppsala University

**Access**:
- Official download center: https://ucdp.uu.se/downloads/
- GED v26.1 is used for final event-level validation through 2025.
- UCDP Candidate v26.0.7 is retained separately for provisional 2026 monitoring.
- The repository does not call the UCDP API and never stores API tokens.

**Characteristics**:
- GED records lethal organized-violence events with dates, coordinates,
  violence type, administrative names, and best/high/low fatality estimates.
- `where_prec` records geographic precision; lower values are more precise.
- GED is not equivalent to ACLED: nonfatal incidents and demonstrations may be
  absent, and the sources use different collection and coding rules.

**Use in Model**:
- Independent comparison and historical validation, not an automatically
  merged replacement for the ACLED aggregate series.
- The local preparation utility filters South Sudan (`country_id=626`) and
  writes event-level and Saturday-week Admin 1 extracts to `data/private/ucdp/`.
- 2025 remains an independent holdout; Candidate 2026 records are monitoring
  context only and must not be described as final UCDP GED observations.

**Citation**:
> Davies, S., Pettersson, T., & Öberg, M. (2026). Organized violence 1989–2025, and violent political protests. *Journal of Peace Research*. Also cite Sundberg & Melander (2013), *Introducing the UCDP Georeferenced Event Dataset*, and the exact UCDP version/codebook used.

---

## Administrative and Reference Data

### 9. South Sudan Administrative Boundaries

**Sources**:
- **Humanitarian Data Exchange (HDX)**: https://data.humdata.org/
  - Search: "South Sudan administrative boundaries"
  - Typically updated by OCHA or humanitarian partners
  
- **GADM (Database of Global Administrative Areas)**: https://gadm.org/
  - Provides state and county boundaries
  - Free for academic/non-commercial use

**Use in Model**:
- Define study area boundaries
- Aggregate risk by administrative unit
- Facilitate reporting and communication with government/UN agencies

---

### 9. Seasonal Wetlands and Flooding

**Source**: Dartmouth Flood Observatory / Global Flood Database

**Access**:
- Website: https://floodobservatory.colorado.edu/
- Google Earth Engine: Various flood detection products available

**Use in Model**:
- Important context for South Sudan, where seasonal flooding (Sudd wetlands) affects pastoral movement
- During wet season, flooding can be as problematic as drought for cattle movement
- Integrate flood risk into movement predictions

---

## Data Access Requirements Summary

| Dataset | Account Required | Cost | Update Frequency |
|---------|------------------|------|------------------|
| CHIRPS | No | Free | ~3 weeks |
| JRC Surface Water | No | Free | Irregular |
| MODIS Vegetation | Optional (for direct download) | Free | 8 days |
| SMAP Soil Moisture | Optional | Free | 1-3 days |
| WorldPop | No | Free | Annual |
| FAO Livestock | No | Free | Static (2010) |
| ACLED | Account / data-use terms vary | Check provider terms | Provider-dependent |
| UCDP GED downloads | No for bulk files | Free, CC BY 4.0 | Annual final release; Candidate monthly |
| Admin Boundaries | No | Free | As updated |

---

## Data Processing and Storage

### Google Earth Engine Advantages

Using GEE for this analysis provides:
- No need to download large datasets (petabytes of satellite imagery)
- Pre-processed, analysis-ready data
- Cloud computing for large-scale calculations
- Built-in visualization tools
- Easy sharing of scripts and results

### Local Processing Alternative

If GEE access is not available, data can be downloaded and processed locally using:
- Python: `xarray`, `rasterio`, `geopandas`
- R: `raster`, `terra`, `sf` packages
- QGIS for visualization

Note: Local processing requires significant storage and computational resources.

---

## Data Quality and Limitations

### Known Issues

1. **CHIRPS**: May underestimate extreme rainfall events; validation against station data recommended

2. **JRC Surface Water**: Based on optical imagery; cloud cover in tropics limits observation frequency

3. **MODIS**: 1km resolution may miss small but critical watering points; cloud contamination in certain seasons

4. **Livestock Data**: Global datasets are outdated for South Sudan; local ground truth essential

5. **Conflict Data (ACLED)**: Reporting bias toward accessible areas; remote pastoral conflicts may be underreported

### Validation Recommendations

- Cross-reference satellite data with local NGO reports
- Engage pastoral community representatives for ground truth
- Use multiple data sources to validate findings
- Report confidence intervals and uncertainty in predictions

---

## Data Ethics and Sensitivity

See [ethics.md](ethics.md) for detailed discussion on responsible data use, particularly regarding conflict data and community protection.

---

**Document Version**: 1.0  
**Last Updated**: February 2026  
**Maintained by**: [Your Organization]

**For Questions**: Contact [email/organization]
