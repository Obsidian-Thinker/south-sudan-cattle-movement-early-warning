# Methodology: Cattle Movement Risk Early Warning Model

## Executive Summary

This document outlines the methodological approach for predicting cattle movement risk in South Sudan using Google Earth Engine (GEE) and remote sensing data. The model is designed to provide early warning indicators for humanitarian and conflict prevention planning by identifying areas where pastoral communities are likely to move their cattle herds due to environmental stress.

## Conceptual Framework

### The Causal Logic

The model is built on the following established causal chain in pastoral conflict dynamics:

```
Water Scarcity + Vegetation Stress 
    ↓
Pastoral Herd Movement (search for resources)
    ↓
Convergence on Limited Resource Points
    ↓
Inter-community Competition
    ↓
Increased Conflict Risk
```

### Theoretical Foundation

This approach is grounded in:

1. **Resource Competition Theory**: Conflicts arise when multiple groups compete for scarce resources (Homer-Dixon, 1999; Meier et al., 2007)

2. **Pastoral Livelihoods Research**: Cattle movements in South Sudan follow predictable patterns based on seasonal water and pasture availability (Catley et al., 2016; Schomerus & Allen, 2010)

3. **Climate-Security Nexus**: Environmental stress acts as a threat multiplier in regions with existing vulnerabilities (UNEP, 2018)

## Model Components

### 1. Water Scarcity Index

**Purpose**: Quantify the availability of water resources for livestock

**Input Data**:
- **Precipitation**: CHIRPS (Climate Hazards Group InfraRed Precipitation with Station data)
  - Temporal resolution: Daily
  - Spatial resolution: 0.05° (~5.5 km)
  - Coverage: 1981-present

- **Surface Water Extent**: JRC Global Surface Water
  - Source: Landsat imagery (1984-2021)
  - Spatial resolution: 30m
  - Frequency of water occurrence mapped

- **Soil Moisture** (Optional): NASA SMAP or ESA CCI
  - For assessing below-ground water availability
  - Spatial resolution: 9-36 km

**Processing Steps**:
1. Sum CHIRPS rainfall over the current 30-day and previous 30-day windows
2. Convert JRC water occurrence, Sentinel-1 radar, recent Landsat optical water
   observations, and recent rainfall into a water-availability proxy
3. Normalize the proxy to 0-1 (0 = less available signal, 1 = more available
   signal)

The implemented availability proxy is:

```
Water_Score = 0.50 × Water_Proximity
            + 0.20 × Sentinel1_Water_Proxy
            + 0.20 × Landsat_Water_Proxy
            + 0.10 × Recent_Rainfall_Normalized
```

This is an environmental indicator, not a direct measurement of livestock
water access.

The Landsat proxy is the union of MNDWI and NDWI threshold tests on masked
Landsat 8/9 surface reflectance. The current 30-day composite is compared
with the preceding 30-day composite. Cloud cover, inundation, sediment,
vegetation, and mixed pixels can all produce false changes.

### 2. Vegetation Stress Index

**Purpose**: Assess the quality and availability of grazing resources

**Input Data**:
- **NDVI (Normalized Difference Vegetation Index)**: MODIS Terra/Aqua
  - Product: MOD13A2 (16-day composite)
  - Spatial resolution: 1 km
  - Temporal coverage: 2000-present

- **EVI (Enhanced Vegetation Index)**: Also from MODIS
  - More sensitive to high biomass areas
  - Less affected by atmospheric conditions

**Processing Steps**:
1. Calculate a median MODIS NDVI composite for the current window
2. Compare it with a same-period baseline from approximately one year earlier
3. Compute an anomaly-adjusted forage score
4. Use the inverse of water and forage scores later as the resource-stress
   indicator

The implementation uses an anomaly-adjusted forage score rather than treating
the score as a calibrated vegetation-stress probability.

### 3. Convergence Zone Identification

**Purpose**: Identify areas that will attract converging herds due to relative resource availability

**Processing Logic**:
1. Combine water, forage, habitat, slope, and rainfall/resource-change signals
2. Apply exclusion masks for dense population and persistent water pixels
3. Retain the resulting relative suitability surface as the convergence proxy

**Rationale**: 
In widespread scarcity, pastoralists move toward areas with *relatively* better conditions, not just objectively good conditions. This creates predictable convergence patterns.

### 4. Movement Risk Calculation

**Purpose**: Generate final risk map combining all factors

**Weighted Formula (seasonal)**:

The current implementation uses five environmental sub-scores:

| Factor            | Current weight |
|-------------------|:--------------:|
| Water availability| 0.45 |
| Forage quality    | 0.25 |
| Habitat suitability| 0.15 |
| Slope             | 0.10 |
| Rainfall/resource-change index | 0.05 |

```
Cattle_Likelihood = (Water_Score × W_water) +
                    (Forage_Score × W_forage) +
                    (Habitat_Score × 0.15) +
                    (Slope_Score × 0.10) +
                    (Rainfall_Resource_Change × 0.05)
```

**Weights Rationale**:
- Water is critical in South Sudan's semi-arid context, especially during the dry season
- Vegetation/grazing quality is equally important, and dominates during the wet season
- Habitat type and slope provide structural suitability constraints
- Rainfall/resource change adds a small temporal signal to the spatial resource
  suitability surface

These weights are hand-set hypotheses and have not been calibrated using
historical cattle movement observations. The current script also computes
population context as part of access constraints, rather than as a direct
cattle-convergence term.

### Conflict context and Early Warning Index

When an approved event asset is configured, each event is buffered by
`CONFLICT_BUFFER_KM` and assigned a recency weight
`1 / (1 + days_since_event × CONFLICT_TIME_DECAY_RATE)`. The maximum buffered
weight is rasterized as proximity; event counts are capped at
`CONFLICT_FREQUENCY_CAP` and normalized. Conflict context is then:

```
Conflict_Risk = 0.60 × Proximity + 0.40 × Frequency
```

The composite indicator is:

```
EWI = 0.35 × Cattle_Convergence
    + 0.35 × Conflict_Risk
    + 0.20 × Resource_Stress
    + 0.10 × Access_Constraints
```

These are relative indicators, not probabilities. In particular, a conflict
event used to construct the historical context feature must not also be used as
the future outcome label in validation.

### News and cattle observations

News articles and ACLED analysis pieces are treated as secondary context and
provenance, not as automatic event labels. Search results are not a data source:
each included item needs a canonical URL, publication date, publisher,
administrative unit, coded topic/signal, confidence, and retrospective flag.
The contract is defined in [data_contracts.md](data_contracts.md). News should
be tested through ablation and time-availability checks before entering any
score.

Likewise, a cattle camp, GPS fix, or reported route is an observation/proxy,
not complete cattle tracking. The GEE script can display an approved point
observation asset for comparison, but the signal is intentionally excluded
from the EWI until coverage, consent, and out-of-sample usefulness are
demonstrated.

### 5. Classification into Risk Classes

The current script uses a separate four-class priority rule based on cattle
convergence and conflict context:

| Class | Label | Rule |
|:-----:|:------|:-----|
| 0 | Excluded | Both convergence and conflict context are zero |
| 1 | Critical | Convergence > 0.7 **and** conflict risk > 0.6 |
| 2 | High alert | Convergence > 0.6 **or** conflict risk > 0.7, excluding class 1 |
| 3 | Watch | Convergence > 0.4 **and** conflict risk > 0.4, excluding classes 1–2 |
| 4 | Stable | Remaining modeled pixels |

The implementation starts from class 4 and applies ordered Boolean rules to
guarantee that every modeled pixel falls into exactly one class:

```
priority = 4
priority.where(watch, 3).where(high_alert, 2).where(critical, 1)
```

The implementation applies ordered `.where()` rules so the classes are
mutually exclusive. These thresholds are not calibrated probabilities.

## Spatial and Temporal Scope

### Geographic Focus

**Primary Study Area**: Northwestern South Sudan
- Unity State
- Northern Bahr el Ghazal
- Warrap State

**Rationale**: These states experience significant pastoral movement and resource-based conflicts, particularly between Dinka and Nuer communities.

### Temporal Resolution

**Recommended Analysis Periods**:
- **Dry Season (December-March)**: Highest risk period due to water scarcity
- **Early Wet Season (April-June)**: Transition period, monitoring flood vs. drought
- **Monthly updates** during high-risk seasons
- **Quarterly updates** during lower-risk periods

## Validation Approach

### Ground Truth Data Sources

1. **Conflict Event Data**: ACLED or another documented event source
   - Import a normalized, access-controlled asset for model context
   - Use future events as labels, separate from the historical lookback used as a feature

2. **Mobile Phone Survey Data**: 
   - IOM Displacement Tracking Matrix (DTM)
   - FEWS NET pastoral migration reports

3. **Expert Validation**:
   - Local NGO partner knowledge
   - UN OCHA field reports
   - Pastoral community representatives

### Accuracy Metrics

- **Spatial Accuracy**: How well do predicted high-risk zones align with reported conflict locations?
- **Temporal Accuracy**: How many days/weeks before conflict events do risk indicators appear?
- **False Positive Rate**: Areas flagged as high-risk with no subsequent conflict
- **False Negative Rate**: Conflict events in areas not flagged as high-risk

The full leakage-safe protocol, including temporal holdouts and bootstrap
uncertainty, is specified in [validation.md](validation.md).

## Model Limitations and Uncertainties

See [limitations.md](limitations.md) for detailed discussion.

## References

- Catley, A., Lind, J., & Scoones, I. (2016). *Pastoralism and Development in Africa: Dynamic Change at the Margins*. Routledge.

- Homer-Dixon, T. F. (1999). *Environment, Scarcity, and Violence*. Princeton University Press.

- Meier, P., Bond, D., & Bond, J. (2007). Environmental influences on pastoral conflict in the Horn of Africa. *Political Geography*, 26(6), 716-735.

- Schomerus, M., & Allen, T. (2010). Southern Sudan at odds with itself: Dynamics of conflict and predicaments of peace. LSE Development Studies Institute.

- UNEP (2018). Addressing the Role of Natural Resources in Conflict and Peacebuilding. United Nations Environment Programme.

---

**Document Version**: 1.1  
**Last Updated**: February 2026  
**Contact**: See main README for contact information
