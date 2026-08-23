// ============================================================================
// SOUTH SUDAN CATTLE CONVERGENCE & CONFLICT EARLY WARNING SYSTEM
// Research demonstration: environmental stress and conflict-context indicators
// ============================================================================

// === CONFIGURATION PARAMETERS ===
// Edit these values before each run. The rectangle is a study-area bounding box,
// not an authoritative national boundary and includes some border areas.
var ANALYSIS_DATE = '2024-10-01';
var ANALYSIS_WINDOW_DAYS = 90;
var LOOKBACK_DAYS = 30;
var region = ee.Geometry.Rectangle([23.5, 3.5, 35.5, 12.5]);

// Conflict data must be imported into the user's GEE Assets. GEE scripts should
// not contain API credentials. Use 'asset' only after importing a vetted,
// schema-normalized event table; 'synthetic_demo' is for code demonstrations.
var CONFLICT_DATA_MODE = 'asset'; // 'asset', 'none', or explicitly 'synthetic_demo'
var CONFLICT_ASSET_ID = 'users/your_username/acled_south_sudan_normalized';

// Dynamic optical-water monitoring. JRC Global Surface Water is a historical
// reference layer; this Landsat signal is the recent change-sensitive
// complement. It is a proxy and is not a direct measurement of livestock
// access to water.
var LANDSAT_CLOUD_COVER_MAX = 70;
var LANDSAT_WATER_MNDWI_THRESHOLD = 0.15;
var LANDSAT_WATER_NDWI_THRESHOLD = 0.20;
var LANDSAT_WATER_WINDOW_DAYS = 30;

// Optional observation support. Leave disabled unless you have an approved,
// privacy-reviewed asset of point/camp observations. This signal is displayed
// for comparison only and is deliberately not included in the EWI yet.
var CATTLE_OBSERVATIONS_MODE = 'none'; // 'none' or 'asset'
var CATTLE_OBSERVATIONS_ASSET_ID = 'users/your_username/cattle_observations';

// Public administrative boundaries used to export model summaries that can
// be joined to aggregate ACLED labels. This is an Admin 1 summary, not an
// event-location reconstruction.
var ADMIN1_BOUNDARY_DATASET = 'FAO/GAUL/2015/level1';
var ADMIN1_COUNTRY_PROPERTY = 'ADM0_NAME';
var ADMIN1_NAME_PROPERTY = 'ADM1_NAME';

// Validate browser-side configuration before constructing server-side objects.
var analysisDateMillis = Date.parse(ANALYSIS_DATE + 'T00:00:00Z');
if (isNaN(analysisDateMillis)) {
  throw new Error('ANALYSIS_DATE must use YYYY-MM-DD format.');
}
if (analysisDateMillis > Date.now()) {
  throw new Error('ANALYSIS_DATE cannot be in the future.');
}
if (ANALYSIS_WINDOW_DAYS <= 0 || LOOKBACK_DAYS <= 0) {
  throw new Error('Analysis and lookback windows must be positive.');
}

var end = ee.Date(ANALYSIS_DATE);
var start = end.advance(-ANALYSIS_WINDOW_DAYS, 'day');
var lookbackPeriod = end.advance(-LOOKBACK_DAYS, 'day');

var CONFLICT_LOOKBACK_MONTHS = 12;
var CONFLICT_BUFFER_KM = 50;
var CONFLICT_TIME_DECAY_RATE = 0.1; // Higher = more weight to recent events
var CONFLICT_PROXIMITY_WEIGHT = 0.6;
var CONFLICT_FREQUENCY_WEIGHT = 0.4;
var CONFLICT_FREQUENCY_CAP = 5; // Events per pixel used for normalization

// Early warning index weights (must sum to 1.0)
var EWI_CATTLE_CONVERGENCE_WEIGHT = 0.35;
var EWI_CONFLICT_RISK_WEIGHT = 0.35;
var EWI_RESOURCE_STRESS_WEIGHT = 0.20;
var EWI_ACCESS_CONSTRAINTS_WEIGHT = 0.10;
var EWI_WEIGHT_SUM = EWI_CATTLE_CONVERGENCE_WEIGHT +
  EWI_CONFLICT_RISK_WEIGHT + EWI_RESOURCE_STRESS_WEIGHT +
  EWI_ACCESS_CONSTRAINTS_WEIGHT;
if (Math.abs(EWI_WEIGHT_SUM - 1.0) > 1e-6) {
  throw new Error('EWI weights must sum to 1.0; got ' + EWI_WEIGHT_SUM);
}

// Thresholds are hypotheses, not calibrated probabilities.
var CRITICAL_CONVERGENCE_THRESHOLD = 0.7;
var CRITICAL_CONFLICT_THRESHOLD = 0.6;
var HIGH_ALERT_CONVERGENCE_THRESHOLD = 0.6;
var HIGH_ALERT_CONFLICT_THRESHOLD = 0.7;
var WATCH_CONVERGENCE_THRESHOLD = 0.4;
var WATCH_CONFLICT_THRESHOLD = 0.4;

var RAPID_DETERIORATION_THRESHOLD = 0.2;

// Processing and normalization parameters
var ANALYSIS_SCALE = 1000; // meters (for efficiency)
var EXPORT_SCALE = 500; // meters (higher resolution exports)
var WATER_OCCURRENCE_THRESHOLD = 50;
var PERMANENT_WATER_OCCURRENCE_THRESHOLD = 90;
var RADAR_WATER_THRESHOLD_DB = -15;
var RAINFALL_NORMALIZATION_MM = 300;
var MAX_TERRAIN_DIFFICULTY_DEGREES = 45;
var MAX_SLOPE_FOR_SUITABILITY_DEGREES = 30;

if (ANALYSIS_SCALE <= 0 || EXPORT_SCALE <= 0) {
  throw new Error('Analysis and export scales must be positive.');
}
if (LANDSAT_CLOUD_COVER_MAX < 0 || LANDSAT_CLOUD_COVER_MAX > 100) {
  throw new Error('LANDSAT_CLOUD_COVER_MAX must be between 0 and 100.');
}
if (LANDSAT_WATER_WINDOW_DAYS <= 0) {
  throw new Error('LANDSAT_WATER_WINDOW_DAYS must be positive.');
}
if (CATTLE_OBSERVATIONS_MODE !== 'none' && CATTLE_OBSERVATIONS_MODE !== 'asset') {
  throw new Error("CATTLE_OBSERVATIONS_MODE must be 'none' or 'asset'.");
}

print('═══════════════════════════════════');
print('SOUTH SUDAN EARLY WARNING SYSTEM');
print('═══════════════════════════════════');
print('Analysis date:', end);
print('Analysis window (days):', ANALYSIS_WINDOW_DAYS);
print('Conflict data mode:', CONFLICT_DATA_MODE);
if (CONFLICT_DATA_MODE === 'synthetic_demo') {
  print('WARNING: Synthetic conflict hotspots are enabled. Do not use outputs operationally.');
}
if (CONFLICT_DATA_MODE === 'none') {
  print('INFO: Conflict input disabled. This is a satellite/environmental baseline, not the full EWI.');
}

// A collection can be empty when a date window, filter, or dataset version is
// wrong. These diagnostics make that failure visible in the GEE Console.
var reportCollectionSize = function(collection, label) {
  var count = collection.size();
  print(label + ' images:', count);
  count.evaluate(function(value) {
    if (value === 0) {
      print('ERROR: ' + label + ' returned no images. Check dates, filters, or dataset availability.');
    }
  });
  return collection;
};

var medianOrFallback = function(collection, fallback, bandName) {
  return ee.Image(ee.Algorithms.If(
    collection.size().gt(0),
    collection.median(),
    fallback
  )).rename(bandName);
};

// ============================================================================
// === EXISTING DATA COLLECTION ===
// ============================================================================

// 1. RAINFALL - CHIRPS
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY')
  .filterBounds(region)
  .filterDate(start, end);
reportCollectionSize(chirps, 'CHIRPS');

// 2. SENTINEL-1 RADAR
var s1 = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterDate(start, end)
  .filterBounds(region)
  .filter(ee.Filter.eq('instrumentMode','IW'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
  .select('VV');
reportCollectionSize(s1, 'Sentinel-1');

// 3. JRC GLOBAL SURFACE WATER
var jrc = ee.Image('JRC/GSW1_4/GlobalSurfaceWater').clip(region);
var jrcOccurrence = jrc.select('occurrence');

// 4. MODIS NDVI
var modis = ee.ImageCollection('MODIS/061/MOD13Q1')
  .filterDate(start, end)
  .filterBounds(region)
  .select('NDVI');

var modisHist = ee.ImageCollection('MODIS/061/MOD13Q1')
  .filterDate(end.advance(-365-90, 'day'), end.advance(-365, 'day'))
  .filterBounds(region)
  .select('NDVI');

// NEW: MODIS for 30-day lookback (change detection)
var modisLookback = ee.ImageCollection('MODIS/061/MOD13Q1')
  .filterDate(lookbackPeriod.advance(-90, 'day'), lookbackPeriod)
  .filterBounds(region)
  .select('NDVI');
reportCollectionSize(modis, 'MODIS current');
reportCollectionSize(modisHist, 'MODIS historical baseline');
reportCollectionSize(modisLookback, 'MODIS lookback');

// 5. LANDSAT 8/9 SURFACE REFLECTANCE - DYNAMIC WATER PROXY
var landsat = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2')
  .merge(ee.ImageCollection('LANDSAT/LC09/C02/T1_L2'))
  .filterBounds(region)
  .filter(ee.Filter.lte('CLOUD_COVER', LANDSAT_CLOUD_COVER_MAX));

var maskLandsat = function(image) {
  var qa = image.select('QA_PIXEL');
  var clear = qa.bitwiseAnd(1 << 1).eq(0)
    .and(qa.bitwiseAnd(1 << 2).eq(0))
    .and(qa.bitwiseAnd(1 << 3).eq(0))
    .and(qa.bitwiseAnd(1 << 4).eq(0))
    .and(qa.bitwiseAnd(1 << 5).eq(0));
  var saturation = image.select('QA_RADSAT').eq(0);
  var optical = image.select('SR_B.*').multiply(0.0000275).add(-0.2);
  return image.addBands(optical, null, true)
    .updateMask(clear)
    .updateMask(saturation);
};

var landsatCurrentCollection = landsat
  .filterDate(end.advance(-LANDSAT_WATER_WINDOW_DAYS, 'day'), end)
  .map(maskLandsat);
var landsatPreviousCollection = landsat
  .filterDate(
    end.advance(-2 * LANDSAT_WATER_WINDOW_DAYS, 'day'),
    end.advance(-LANDSAT_WATER_WINDOW_DAYS, 'day')
  )
  .map(maskLandsat);
reportCollectionSize(landsatCurrentCollection, 'Landsat current water window');
reportCollectionSize(landsatPreviousCollection, 'Landsat previous water window');

// 6. TERRAIN - SRTM
var srtm = ee.Image('USGS/SRTMGL1_003').clip(region);
var slope = ee.Terrain.slope(srtm);

// 7. POPULATION - WorldPop
var populationCollection = ee.ImageCollection('WorldPop/GP/100m/pop')
  .filterBounds(region)
  .filterDate('2020-01-01', '2021-01-01');
print('WorldPop images:', populationCollection.size());
var population = ee.Image(ee.Algorithms.If(
  populationCollection.size().gt(0),
  populationCollection.first(),
  ee.Image.constant(0).rename('population')
)).clip(region);

// 8. LAND COVER - ESA WorldCover
var landcoverCollection = ee.ImageCollection('ESA/WorldCover/v200');
print('ESA WorldCover images:', landcoverCollection.size());
var landcover = ee.Image(ee.Algorithms.If(
  landcoverCollection.size().gt(0),
  landcoverCollection.first(),
  ee.Image.constant(0).rename('Map')
)).clip(region);

var admin1Boundaries = ee.FeatureCollection(ADMIN1_BOUNDARY_DATASET)
  .filter(ee.Filter.eq(ADMIN1_COUNTRY_PROPERTY, 'South Sudan'));
print('South Sudan Admin 1 boundary units:', admin1Boundaries.size());

// ============================================================================
// === NEW: CONFLICT DATA COLLECTION ===
// ============================================================================

var getConflictData = function() {
  var conflictStart = end.advance(-CONFLICT_LOOKBACK_MONTHS, 'month');

  if (CONFLICT_DATA_MODE === 'none') {
    return ee.FeatureCollection([]);
  }

  if (CONFLICT_DATA_MODE === 'asset') {
    if (CONFLICT_ASSET_ID.indexOf('your_username') !== -1) {
      throw new Error('Set CONFLICT_ASSET_ID to an imported, normalized GEE asset.');
    }
    // Required asset schema is documented in docs/deployment.md:
    // point geometry, numeric `date` in milliseconds, numeric `fatalities`,
    // and optional `event_type`.
    return ee.FeatureCollection(CONFLICT_ASSET_ID)
      .filterBounds(region)
      .filter(ee.Filter.gte('date', conflictStart.millis()))
      .filter(ee.Filter.lte('date', end.millis()));
  }

  if (CONFLICT_DATA_MODE !== 'synthetic_demo') {
    throw new Error("CONFLICT_DATA_MODE must be 'asset', 'none', or 'synthetic_demo'.");
  }

  // These points are intentionally synthetic and exist only to demonstrate
  // the rasterization pipeline when an ACLED asset is unavailable.

  var knownHotspots = ee.FeatureCollection([
    ee.Feature(ee.Geometry.Point([31.6, 9.5]), {date: end.millis(), fatalities: 15, event_type: 'Violence against civilians'}),
    ee.Feature(ee.Geometry.Point([30.2, 8.8]), {date: end.advance(-30, 'day').millis(), fatalities: 8, event_type: 'Battles'}),
    ee.Feature(ee.Geometry.Point([32.4, 7.2]), {date: end.advance(-60, 'day').millis(), fatalities: 12, event_type: 'Violence against civilians'}),
    ee.Feature(ee.Geometry.Point([29.8, 10.1]), {date: end.advance(-90, 'day').millis(), fatalities: 5, event_type: 'Battles'}),
    ee.Feature(ee.Geometry.Point([31.2, 6.5]), {date: end.advance(-120, 'day').millis(), fatalities: 20, event_type: 'Violence against civilians'})
  ]);

  return knownHotspots.filterBounds(region);
};

var conflictEvents = getConflictData();
print('Conflict events in analysis window:', conflictEvents.size());

// Optional cattle-observation support. This is a separate observation layer,
// not direct cattle tracking and not an EWI feature until it is validated.
var cattleObservationSignal = ee.Image(0)
  .clip(region)
  .rename('cattle_observation_signal');
if (CATTLE_OBSERVATIONS_MODE === 'asset') {
  if (CATTLE_OBSERVATIONS_ASSET_ID.indexOf('your_username') !== -1) {
    throw new Error('Set CATTLE_OBSERVATIONS_ASSET_ID to an approved observation asset.');
  }
  var cattleObservations = ee.FeatureCollection(CATTLE_OBSERVATIONS_ASSET_ID)
    .filterBounds(region)
    .filter(ee.Filter.gte('date', start.millis()))
    .filter(ee.Filter.lte('date', end.millis()));
  print('Cattle observations in analysis window:', cattleObservations.size());
  cattleObservationSignal = cattleObservations.reduceToImage({
    properties: ['weight'],
    reducer: ee.Reducer.max()
  }).unmask(0).clip(region).clamp(0, 1)
    .rename('cattle_observation_signal');
}

// ============================================================================
// === EXISTING DERIVED INDICATORS ===
// ============================================================================

// --- A. WATER AVAILABILITY INDICATORS ---
var s1median = medianOrFallback(s1, ee.Image.constant(-20), 'VV');
var s1Water = s1median.lt(RADAR_WATER_THRESHOLD_DB).unmask(0);

var reliableWaterMask = jrcOccurrence.gt(WATER_OCCURRENCE_THRESHOLD).unmask(0);
var distToWater = reliableWaterMask
  .fastDistanceTransform()
  .sqrt()
  .multiply(ee.Image.pixelArea().sqrt())
  .divide(1000)
  .unmask(50);

var waterProximity = ee.Image(1)
  .divide(distToWater.add(1))
  .pow(2);

// Landsat dynamic water proxy: MNDWI is more resistant to built-up land, while
// NDWI provides a second optical signal. Empty windows use a zero-valued
// fallback and remain visible through the collection diagnostics above.
var landsatFallback = ee.Image.constant([0, 0, 0, 0, 0, 0])
  .rename(['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']);
var landsatCompositeOrFallback = function(collection) {
  return ee.Image(ee.Algorithms.If(
    collection.size().gt(0),
    collection.median(),
    landsatFallback
  ));
};
var landsatCurrent = landsatCompositeOrFallback(landsatCurrentCollection);
var landsatPrevious = landsatCompositeOrFallback(landsatPreviousCollection);
var landsatCurrentNdwi = landsatCurrent
  .normalizedDifference(['SR_B3', 'SR_B5']).unmask(0);
var landsatCurrentMndwi = landsatCurrent
  .normalizedDifference(['SR_B3', 'SR_B6']).unmask(0);
var landsatPreviousNdwi = landsatPrevious
  .normalizedDifference(['SR_B3', 'SR_B5']).unmask(0);
var landsatPreviousMndwi = landsatPrevious
  .normalizedDifference(['SR_B3', 'SR_B6']).unmask(0);
var landsatWaterCurrent = landsatCurrentMndwi.gt(LANDSAT_WATER_MNDWI_THRESHOLD)
  .or(landsatCurrentNdwi.gt(LANDSAT_WATER_NDWI_THRESHOLD))
  .rename('landsat_water_current');
var landsatWaterPrevious = landsatPreviousMndwi.gt(LANDSAT_WATER_MNDWI_THRESHOLD)
  .or(landsatPreviousNdwi.gt(LANDSAT_WATER_NDWI_THRESHOLD))
  .rename('landsat_water_previous');
var landsatWaterChange = landsatWaterCurrent.subtract(landsatWaterPrevious)
  .rename('landsat_water_change_30d');

// --- B. RAINFALL INDICATORS ---
var start30 = end.advance(-30, 'day');
var rain30 = chirps.filterDate(start30, end).sum().unmask(0);

var start60 = end.advance(-60, 'day');
var rainPrev30 = chirps.filterDate(start60, start30).sum().unmask(0);

var rain30Norm = rain30.divide(RAINFALL_NORMALIZATION_MM).clamp(0, 1);

var rainDecline = rainPrev30.subtract(rain30)
  .divide(rainPrev30.add(1))
  .add(1).divide(2)
  .clamp(0, 1);

// --- C. VEGETATION / FORAGE INDICATORS ---
var ndviNow = medianOrFallback(modis, ee.Image.constant(3000), 'NDVI')
  .divide(10000)
  .clamp(0, 1)
  .unmask(0.3);

var ndviHist = medianOrFallback(modisHist, ee.Image.constant(3000), 'NDVI')
  .divide(10000)
  .clamp(0, 1)
  .unmask(0.3);

var ndviAnom = ndviNow.subtract(ndviHist);

var forageScore = ndviNow.multiply(0.7)
  .add(ndviAnom.add(0.5).multiply(0.3))
  .clamp(0, 1);

// NEW: Lookback NDVI for change detection
var ndviLookback = medianOrFallback(modisLookback, ee.Image.constant(3000), 'NDVI')
  .divide(10000)
  .clamp(0, 1)
  .unmask(0.3);

// --- D. HABITAT SUITABILITY ---
var grassland = landcover.eq(30).or(landcover.eq(40));
var shrubland = landcover.eq(20);

var habitatScore = grassland.multiply(1.0)
  .add(shrubland.multiply(0.7))
  .unmask(0.5);

// --- E. TERRAIN SUITABILITY ---
var slopeScore = ee.Image(1)
  .subtract(slope.divide(MAX_SLOPE_FOR_SUITABILITY_DEGREES).clamp(0, 1));

// --- F. HUMAN INFLUENCE ---
var popDensity = population.divide(100).clamp(0, 20).unmask(0);

// --- G. COMPOSITE INDICATORS ---
var waterScore = waterProximity.multiply(0.5)
  .add(s1Water.multiply(0.2))
  .add(landsatWaterCurrent.multiply(0.2))
  .add(rain30Norm.multiply(0.1))
  .clamp(0, 1);

var rdci = rainDecline.multiply(0.5)
  .add(waterProximity.multiply(0.3))
  .add(forageScore.multiply(0.2))
  .clamp(0, 1);

// --- H. EXISTING CATTLE CONVERGENCE MODEL ---
var cattleConvergence = waterScore.multiply(0.45)
  .add(forageScore.multiply(0.25))
  .add(habitatScore.multiply(0.15))
  .add(slopeScore.multiply(0.10))
  .add(rdci.multiply(0.05))
  .clamp(0, 1);

// Apply exclusion zones
var urbanMask = popDensity.lt(10);
var waterExclude = jrcOccurrence.lt(PERMANENT_WATER_OCCURRENCE_THRESHOLD);

cattleConvergence = cattleConvergence
  .where(urbanMask.not(), 0)
  .where(waterExclude.not(), 0)
  .rename('cattle_convergence');

// ============================================================================
// === NEW: CONFLICT RISK LAYER ===
// ============================================================================

print('═══════════════════════════════════');
print('🚨 BUILDING CONFLICT RISK LAYER');
print('═══════════════════════════════════');

// Function to create conflict proximity layer with time decay
var createConflictProximityLayer = function(events, bufferKm, timeDecayRate) {
  // Create buffer zones around each event with time decay
  var buffered = events.map(function(feature) {
    var eventTime = ee.Date(feature.getNumber('date'));
    var daysAgo = end.difference(eventTime, 'day');

    // Time decay weight: more recent = higher weight
    var timeWeight = ee.Number(1).divide(
      ee.Number(1).add(daysAgo.multiply(timeDecayRate))
    );

    // Create buffer and rasterize
    var buffer = feature.buffer(bufferKm * 1000); // km to meters
    return buffer.set('weight', timeWeight);
  });

  // Rasterize with weights
  var conflictProximity = buffered.reduceToImage({
    properties: ['weight'],
    reducer: ee.Reducer.max()
  }).unmask(0).clip(region);

  return conflictProximity;
};

// Create conflict context scores. In aggregate-only baseline mode, keep these
// as explicit zero images so the script can run without inventing event
// coordinates or relying on an empty FeatureCollection rasterization.
var conflictProximity;
var conflictFrequency;
if (CONFLICT_DATA_MODE === 'none') {
  conflictProximity = ee.Image.constant(0).clip(region).rename('conflict_proximity');
  conflictFrequency = ee.Image.constant(0).clip(region).rename('conflict_frequency');
} else {
  conflictProximity = createConflictProximityLayer(
    conflictEvents,
    CONFLICT_BUFFER_KM,
    CONFLICT_TIME_DECAY_RATE
  ).rename('conflict_proximity');

  // Normalize to 0-1
  conflictProximity = conflictProximity.unitScale(0, 1).clamp(0, 1);

  // Calculate conflict frequency (event count; spatial meaning depends on export scale)
  conflictFrequency = conflictEvents.reduceToImage({
    properties: ['fatalities'],
    reducer: ee.Reducer.count()
  }).unmask(0).clip(region);

  conflictFrequency = conflictFrequency.unitScale(0, CONFLICT_FREQUENCY_CAP)
    .clamp(0, 1)
    .rename('conflict_frequency');
}

// Ethnic territory and identity data are intentionally not modeled. Adding a
// uniform or inferred ethnic-risk surface would create false precision and
// increase the risk of stigmatizing communities.

// COMPOSITE CONFLICT RISK SCORE
var conflictRisk = conflictProximity.multiply(CONFLICT_PROXIMITY_WEIGHT)
  .add(conflictFrequency.multiply(CONFLICT_FREQUENCY_WEIGHT))
  .clamp(0, 1)
  .rename('conflict_risk');

print('Conflict risk layer created');

// ============================================================================
// === NEW: RESOURCE STRESS INDICATOR ===
// ============================================================================

print('═══════════════════════════════════');
print('📊 CALCULATING RESOURCE STRESS');
print('═══════════════════════════════════');

// Resource stress = inverse of resource availability
var resourceStress = ee.Image(1).subtract(waterScore).multiply(0.6)
  .add(ee.Image(1).subtract(forageScore).multiply(0.4))
  .clamp(0, 1)
  .rename('resource_stress');

print('Resource stress calculated');

// ============================================================================
// === NEW: ACCESS CONSTRAINTS ===
// ============================================================================

// Combines population pressure and terrain difficulty
var terrainDifficulty = slope.divide(MAX_TERRAIN_DIFFICULTY_DEGREES).clamp(0, 1);

var accessConstraints = popDensity.divide(20).clamp(0, 1).multiply(0.6)
  .add(terrainDifficulty.multiply(0.4))
  .clamp(0, 1)
  .rename('access_constraints');

print('Access constraints calculated');

// ============================================================================
// === NEW: COMPOSITE EARLY WARNING INDEX (EWI) ===
// ============================================================================

print('═══════════════════════════════════');
print('⚠️ BUILDING EARLY WARNING INDEX');
print('═══════════════════════════════════');

var earlyWarningIndex = cattleConvergence.multiply(EWI_CATTLE_CONVERGENCE_WEIGHT)
  .add(conflictRisk.multiply(EWI_CONFLICT_RISK_WEIGHT))
  .add(resourceStress.multiply(EWI_RESOURCE_STRESS_WEIGHT))
  .add(accessConstraints.multiply(EWI_ACCESS_CONSTRAINTS_WEIGHT))
  .clamp(0, 1)
  .rename('early_warning_index');

print('Early Warning Index weights:');
print('  Cattle Convergence:', EWI_CATTLE_CONVERGENCE_WEIGHT);
print('  Conflict Risk:', EWI_CONFLICT_RISK_WEIGHT);
print('  Resource Stress:', EWI_RESOURCE_STRESS_WEIGHT);
print('  Access Constraints:', EWI_ACCESS_CONSTRAINTS_WEIGHT);

// ============================================================================
// === NEW: TEMPORAL CHANGE DETECTION ===
// ============================================================================

print('═══════════════════════════════════');
print('🔄 TEMPORAL CHANGE DETECTION');
print('═══════════════════════════════════');

// Calculate lookback convergence (30 days ago)
var forageLookback = ndviLookback.multiply(0.7)
  .add(ndviLookback.subtract(ndviHist).add(0.5).multiply(0.3))
  .clamp(0, 1);

var cattleConvergenceLookback = waterScore.multiply(0.45)
  .add(forageLookback.multiply(0.25))
  .add(habitatScore.multiply(0.15))
  .add(slopeScore.multiply(0.10))
  .add(rdci.multiply(0.05))
  .clamp(0, 1);

// Change in risk (positive = deteriorating)
var riskChange = cattleConvergence.subtract(cattleConvergenceLookback)
  .rename('risk_change_30d');

// Flag rapidly deteriorating zones
var rapidDeterioration = riskChange.gt(RAPID_DETERIORATION_THRESHOLD)
  .rename('rapid_deterioration');

print('Change detection: comparing', end, 'vs.', lookbackPeriod);

// ============================================================================
// === NEW: PRIORITY ZONE CLASSIFICATION ===
// ============================================================================

print('═══════════════════════════════════');
print('🎯 PRIORITY ZONE CLASSIFICATION');
print('═══════════════════════════════════');

// Class 1: CRITICAL - highest modeled priority; not an action instruction
var criticalZones = cattleConvergence.gt(CRITICAL_CONVERGENCE_THRESHOLD)
  .and(conflictRisk.gt(CRITICAL_CONFLICT_THRESHOLD));

// Class 2: HIGH ALERT - deploy monitoring
var highAlertZones = cattleConvergence.gt(HIGH_ALERT_CONVERGENCE_THRESHOLD)
  .or(conflictRisk.gt(HIGH_ALERT_CONFLICT_THRESHOLD))
  .and(criticalZones.not());

// Class 3: WATCH - early preparation
var watchZones = cattleConvergence.gt(WATCH_CONVERGENCE_THRESHOLD)
  .and(conflictRisk.gt(WATCH_CONFLICT_THRESHOLD))
  .and(criticalZones.not())
  .and(highAlertZones.not());

// Class 4: STABLE - routine monitoring
var priorityZones = ee.Image(4)
  .where(watchZones, 3)
  .where(highAlertZones, 2)
  .where(criticalZones, 1)
  .where(cattleConvergence.eq(0).and(conflictRisk.eq(0)), 0)
  .byte()
  .rename('priority_class');

print('Priority zones classified');

// ============================================================================
// === VISUALIZATION ===
// ============================================================================

Map.centerObject(region, 6);

// EXISTING LAYERS
var waterBodies = jrcOccurrence.gt(80);
Map.addLayer(waterBodies.selfMask(),
  {palette: ['0066ff']}, '1. Water Bodies', false, 0.7);

Map.addLayer(ndviNow,
  {min: 0.1, max: 0.7, palette: ['brown', 'yellow', 'green']},
  '2. NDVI (Vegetation)', false);

Map.addLayer(cattleConvergence.selfMask(),
  {min: 0, max: 1, palette: ['#440154', '#31688e', '#35b779', '#fde724']},
  '3. Cattle Convergence Risk', false);

// NEW LAYERS
Map.addLayer(conflictRisk.selfMask(),
  {min: 0, max: 1, palette: ['#ffffcc', '#ffeda0', '#fed976', '#feb24c', '#fd8d3c', '#fc4e2a', '#e31a1c', '#bd0026', '#800026']},
  '4. 🚨 CONFLICT RISK', true);

Map.addLayer(resourceStress.selfMask(),
  {min: 0, max: 1, palette: ['#2c7bb6', '#abd9e9', '#ffffbf', '#fdae61', '#d7191c']},
  '5. 📊 Resource Stress', false);

Map.addLayer(earlyWarningIndex.selfMask(),
  {min: 0, max: 1, palette: ['#1a9850', '#91cf60', '#d9ef8b', '#fee08b', '#fc8d59', '#d73027']},
  '6. ⚠️ EARLY WARNING INDEX', true);

Map.addLayer(priorityZones.selfMask(),
  {min: 1, max: 4, palette: ['#b30000', '#e34a33', '#fc8d59', '#fdcc8a']},
  '7. 🎯 PRIORITY ZONES', true);

Map.addLayer(rapidDeterioration.selfMask(),
  {palette: ['red']},
  '8. 🔴 Rapid Deterioration (30d)', true);

// Other layers (toggleable)
Map.addLayer(riskChange,
  {min: -0.3, max: 0.3, palette: ['blue', 'white', 'red']},
  '9. Risk Change (30d)', false);

Map.addLayer(waterScore.selfMask(),
  {min: 0, max: 1, palette: ['red', 'orange', 'cyan', 'blue']},
  '10. Water Availability', false);

Map.addLayer(forageScore.selfMask(),
  {min: 0, max: 1, palette: ['brown', 'yellow', 'lightgreen', 'darkgreen']},
  '11. Forage Quality', false);

Map.addLayer(landsatWaterCurrent.selfMask(),
  {palette: ['00aaff']},
  '12. Landsat Dynamic Water (current 30d)', false);

Map.addLayer(landsatWaterChange,
  {min: -1, max: 1, palette: ['red', 'white', 'blue']},
  '13. Landsat Water Change (30d)', false);

Map.addLayer(cattleObservationSignal.selfMask(),
  {min: 0, max: 1, palette: ['yellow', 'orange', 'red']},
  '14. Cattle Observations (optional; not in EWI)', false);

// ============================================================================
// === NEW: ENHANCED STATISTICS (FIXED) ===
// ============================================================================

print('═══════════════════════════════════');
print('📈 EARLY WARNING STATISTICS');
print('═══════════════════════════════════');

// Basic statistics
var ewiStats = earlyWarningIndex.reduceRegion({
  reducer: ee.Reducer.mean()
    .combine({reducer2: ee.Reducer.stdDev(), sharedInputs: true})
    .combine({reducer2: ee.Reducer.min(), sharedInputs: true})
    .combine({reducer2: ee.Reducer.max(), sharedInputs: true}),
  geometry: region,
  scale: ANALYSIS_SCALE,
  maxPixels: 1e10,
  bestEffort: true
});

print('Early Warning Index (EWI):');
print('  Mean:', ewiStats.get('early_warning_index_mean'));
print('  Std Dev:', ewiStats.get('early_warning_index_stdDev'));
print('  Min:', ewiStats.get('early_warning_index_min'));
print('  Max:', ewiStats.get('early_warning_index_max'));

// FIXED: Area by priority class
var priorityAreaStats = priorityZones.addBands(ee.Image.pixelArea().divide(1e6))
  .reduceRegion({
    reducer: ee.Reducer.sum().group({
      groupField: 0,
      groupName: 'priority_class'
    }),
    geometry: region,
    scale: ANALYSIS_SCALE,
    maxPixels: 1e10,
    bestEffort: true
  });

print('═══════════════════════════════════');
print('Area by Priority Class (km²):');
print(priorityAreaStats.get('groups'));

// FIXED: High-risk cluster analysis
var highRiskMask = earlyWarningIndex.gt(0.7).selfMask();
var clusters = highRiskMask.connectedComponents({
  connectedness: ee.Kernel.plus(1),
  maxSize: 1024
});

var clusterArea = clusters.select('labels')
  .addBands(ee.Image.pixelArea().divide(1e6))
  .reduceConnectedComponents({
    reducer: ee.Reducer.sum(),
    labelBand: 'labels'
  });

var largeClustersMask = clusterArea.gte(100); // >= 100 km²

// Count large clusters properly
var largeClusterCount = largeClustersMask.selfMask().connectedComponents({
  connectedness: ee.Kernel.plus(1),
  maxSize: 256
}).select('labels').reduceRegion({
  reducer: ee.Reducer.countDistinctNonNull(),
  geometry: region,
  scale: ANALYSIS_SCALE,
  maxPixels: 1e10,
  bestEffort: true
});

print('Large high-risk clusters (>100 km²):', largeClusterCount.get('labels'));

// FIXED: Conflict risk in top convergence zones
var convergencePercentile = cattleConvergence.reduceRegion({
  reducer: ee.Reducer.percentile([90]),
  geometry: region,
  scale: ANALYSIS_SCALE,
  maxPixels: 1e10,
  bestEffort: true
});

// Convert to Image constant for comparison
var p90Value = ee.Number(convergencePercentile.get('cattle_convergence'));
var topConvergenceZones = cattleConvergence.gt(ee.Image.constant(p90Value));

var conflictInTopZones = conflictRisk.updateMask(topConvergenceZones)
  .reduceRegion({
    reducer: ee.Reducer.mean(),
    geometry: region,
    scale: ANALYSIS_SCALE,
    maxPixels: 1e10,
    bestEffort: true
  });

print('Mean conflict risk in top 10% convergence zones:',
  conflictInTopZones.get('conflict_risk'));

// NEW: Trend analysis
var deterioratingArea = rapidDeterioration.multiply(ee.Image.pixelArea()).divide(1e6)
  .reduceRegion({
    reducer: ee.Reducer.sum(),
    geometry: region,
    scale: ANALYSIS_SCALE,
    maxPixels: 1e10,
    bestEffort: true
  });

print('Rapidly deteriorating area (30d change >0.2):',
  deterioratingArea.get('rapid_deterioration'), 'km²');

print('═══════════════════════════════════');

// ============================================================================
// === NEW: METADATA JSON EXPORT (FIXED) ===
// ============================================================================

var metadata = ee.Dictionary({
  analysis_date: end.format('YYYY-MM-dd'),
  lookback_period_days: 30,
  conflict_lookback_months: CONFLICT_LOOKBACK_MONTHS,
  priority_thresholds: {
    critical_convergence: CRITICAL_CONVERGENCE_THRESHOLD,
    critical_conflict: CRITICAL_CONFLICT_THRESHOLD,
    high_alert_convergence: HIGH_ALERT_CONVERGENCE_THRESHOLD,
    high_alert_conflict: HIGH_ALERT_CONFLICT_THRESHOLD
  },
  early_warning_weights: {
    cattle_convergence: EWI_CATTLE_CONVERGENCE_WEIGHT,
    conflict_risk: EWI_CONFLICT_RISK_WEIGHT,
    resource_stress: EWI_RESOURCE_STRESS_WEIGHT,
    access_constraints: EWI_ACCESS_CONSTRAINTS_WEIGHT
  },
  dynamic_water: {
    landsat_cloud_cover_max: LANDSAT_CLOUD_COVER_MAX,
    landsat_water_window_days: LANDSAT_WATER_WINDOW_DAYS,
    landsat_mndwi_threshold: LANDSAT_WATER_MNDWI_THRESHOLD,
    landsat_ndwi_threshold: LANDSAT_WATER_NDWI_THRESHOLD
  },
  cattle_observations_mode: CATTLE_OBSERVATIONS_MODE,
  statistics: {
    ewi_mean: ewiStats.get('early_warning_index_mean'),
    ewi_max: ewiStats.get('early_warning_index_max'),
    large_cluster_count: largeClusterCount.get('labels'),
    deteriorating_area_km2: deterioratingArea.get('rapid_deterioration'),
    conflict_risk_in_top_convergence: conflictInTopZones.get('conflict_risk')
  }
});

print('═══════════════════════════════════');
print('📋 METADATA FOR EXPORT:');
print(metadata);
print('═══════════════════════════════════');

// ============================================================================
// === EXPORTS ===
// ============================================================================

print('═══════════════════════════════════');
print('💾 PREPARING EXPORTS');
print('═══════════════════════════════════');

// 1. Main: Early Warning Composite
Export.image.toDrive({
  image: earlyWarningIndex.float(),
  description: 'south_sudan_early_warning_index',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 2. Supporting: Conflict Risk Layer
Export.image.toDrive({
  image: conflictRisk.float(),
  description: 'south_sudan_conflict_risk',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 3. Supporting: Resource Stress Layer
Export.image.toDrive({
  image: resourceStress.float(),
  description: 'south_sudan_resource_stress',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 4. Priority Zones (classified)
Export.image.toDrive({
  image: priorityZones,
  description: 'south_sudan_priority_zones',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 5. Cattle Convergence (for comparison)
Export.image.toDrive({
  image: cattleConvergence.float(),
  description: 'south_sudan_cattle_convergence',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 6. Rapid Deterioration Mask
Export.image.toDrive({
  image: rapidDeterioration.byte(),
  description: 'south_sudan_rapid_deterioration',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 7. Large Clusters Layer
Export.image.toDrive({
  image: largeClustersMask.byte().rename('large_clusters'),
  description: 'south_sudan_large_clusters',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 8. Dynamic Landsat water signal
Export.image.toDrive({
  image: landsatWaterCurrent.byte(),
  description: 'south_sudan_landsat_water_current',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 9. Dynamic Landsat water change signal
Export.image.toDrive({
  image: landsatWaterChange.float(),
  description: 'south_sudan_landsat_water_change_30d',
  folder: 'GEE_Early_Warning',
  region: region,
  scale: EXPORT_SCALE,
  maxPixels: 1e11,
  crs: 'EPSG:4326',
  fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true}
});

// 10. Admin 1 summary for aggregate-data validation
var admin1SummaryImage = earlyWarningIndex
  .addBands(cattleConvergence)
  .addBands(conflictRisk)
  .addBands(resourceStress)
  .addBands(accessConstraints)
  .addBands(landsatWaterCurrent)
  .addBands(rapidDeterioration)
  .rename([
  'early_warning_index_mean',
  'cattle_convergence_mean',
  'conflict_risk_mean',
  'resource_stress_mean',
  'access_constraints_mean',
  'landsat_water_current_mean',
  'rapid_deterioration_fraction'
]);

var admin1Summary = admin1Boundaries.map(function(unit) {
  var statistics = admin1SummaryImage.reduceRegion({
    reducer: ee.Reducer.mean(),
    geometry: unit.geometry(),
    scale: ANALYSIS_SCALE,
    maxPixels: 1e10,
    bestEffort: true
  });
  return unit.set(statistics).set({
    analysis_date: end.format('YYYY-MM-dd'),
    admin_unit_id: unit.get('ADM1_CODE'),
    admin_unit_name: unit.get(ADMIN1_NAME_PROPERTY),
    admin_level: 'admin1'
  });
});

Export.table.toDrive({
  collection: admin1Summary,
  description: 'south_sudan_admin1_model_summary',
  folder: 'GEE_Early_Warning',
  fileFormat: 'CSV'
});

print('10 exports prepared - review each task before starting it.');

// ============================================================================
// === INTERPRETATION GUIDE ===
// ============================================================================

print('═══════════════════════════════════');
print('📖 INTERPRETATION GUIDE');
print('═══════════════════════════════════');
print('');
print('EARLY WARNING INDEX (0-1):');
print('  0.0-0.3 = LOW DISPLAY BAND');
print('  0.3-0.5 = MODERATE DISPLAY BAND');
print('  0.5-0.7 = HIGH DISPLAY BAND');
print('  0.7-1.0 = CRITICAL DISPLAY BAND');
print('  Bands are descriptive and not calibrated probabilities or action triggers.');
print('');
print('PRIORITY ZONES:');
print('  Class 1 (CRITICAL) = Red - Highest modeled priority');
print('  Class 2 (HIGH ALERT) = Orange - Elevated modeled priority');
print('  Class 3 (WATCH) = Yellow - Watch modeled conditions');
print('  Class 4 (STABLE) = Light orange - Lower modeled priority');
print('  Classes do not prescribe interventions.');
print('');
print('CONFLICT RISK (0-1):');
print('  Based on proximity + frequency of recent events');
print('  Higher values = closer to recent violence');
print('');
print('RESOURCE STRESS (0-1):');
print('  0 = Abundant water + forage');
print('  1 = Severe scarcity → competition likely');
print('═══════════════════════════════════');
print('');
print('RESEARCH RUN COMPLETE - NOT VALIDATED FOR OPERATIONAL DECISIONS');
print('Review docs/ethics.md, docs/limitations.md, and docs/validation.md before sharing outputs.');
print('═══════════════════════════════════');
