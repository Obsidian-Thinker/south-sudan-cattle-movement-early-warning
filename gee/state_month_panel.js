// State-month research panel. No cattle movement inference or operational alerts.
// Generate with scripts/render_gee_config.py --panel. Runtime verification status
// is recorded in docs/implementation_status.md; syntax checks do not prove execution.
// BEGIN GENERATED CONFIG
var CONFIG = {
  "study_id": "ssudan-state-month-v1",
  "country": "South Sudan",
  "event_source": "UCDP GED",
  "event_version": "26.1",
  "start": "2013-01-01",
  "end_exclusive": "2026-01-01",
  "training_end_exclusive": "2021-01-01",
  "tuning_end_exclusive": "2024-01-01",
  "baseline_start_year": 2001,
  "baseline_end_year": 2010,
  "observation_lag_months": 1,
  "feature_window_months": 3,
  "minimum_baseline_years": 8,
  "minimum_ndvi_observations": 2,
  "minimum_state_coverage": 0.8,
  "rainfall_sd_floor_mm": 1.0,
  "ndvi_sd_floor": 0.01,
  "boundary_asset": "FAO/GAUL/2015/level1",
  "scale_m": 5000,
  "crs": "EPSG:6933",
  "transform": [
    5000,
    0,
    0,
    0,
    -5000,
    0
  ],
  "target": "recorded_state_month_lethal_organized_violence",
  "where_precision_max": 4,
  "event_clarity": 1,
  "states": [
    "Central Equatoria",
    "Eastern Equatoria",
    "Western Equatoria",
    "Jonglei",
    "Unity",
    "Upper Nile",
    "Lakes",
    "Warrap",
    "Northern Bahr el Ghazal",
    "Western Bahr el Ghazal"
  ]
};
var CONFIG_SHA256 = "c1112394fc41324c522513d1d63dfad16b7ad0e39f9f1c73431797d43e0ed35e";
var EXPERIMENT_SHA256 = "c1112394fc41324c522513d1d63dfad16b7ad0e39f9f1c73431797d43e0ed35e";
var CRS_WKT = "PROJCS[\"WGS 84 / NSIDC EASE-Grid 2.0 Global\",GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563]],PRIMEM[\"Greenwich\",0],UNIT[\"degree\",0.0174532925199433]],PROJECTION[\"Cylindrical_Equal_Area\"],PARAMETER[\"standard_parallel_1\",30],PARAMETER[\"central_meridian\",0],PARAMETER[\"false_easting\",0],PARAMETER[\"false_northing\",0],UNIT[\"metre\",1]]";
// END GENERATED CONFIG
var grid = ee.Projection(CRS_WKT, CONFIG.transform);
var nameMap = ee.Dictionary({
  'Central Equatoria': 'Central Equatoria', 'Central Equatoria State': 'Central Equatoria',
  'East Equatoria': 'Eastern Equatoria', 'Eastern Equatoria': 'Eastern Equatoria',
  'West Equatoria': 'Western Equatoria', 'Western Equatoria': 'Western Equatoria',
  'Jonglei': 'Jonglei', 'Unity': 'Unity', 'Upper Nile': 'Upper Nile', 'Lakes': 'Lakes',
  'Warap': 'Warrap', 'Warab': 'Warrap', 'Warrap': 'Warrap',
  'El Buheyrat': 'Lakes',
  'North Bahr-al-Ghazal': 'Northern Bahr el Ghazal', 'Northern Bahr el Ghazal': 'Northern Bahr el Ghazal',
  'Northern Bahr El Ghazal': 'Northern Bahr el Ghazal',
  'West Bahr-al-Ghazal': 'Western Bahr el Ghazal', 'Western Bahr el Ghazal': 'Western Bahr el Ghazal',
  'Western Bahr El Ghazal': 'Western Bahr el Ghazal'
});
var rawStates = ee.FeatureCollection(CONFIG.boundary_asset)
  .filter(ee.Filter.eq('ADM0_NAME', CONFIG.country));
var states = rawStates.map(function(feature) {
  var rawName = ee.String(feature.get('ADM1_NAME'));
  return feature.set('state', nameMap.get(rawName, rawName));
});
var region = states.geometry();
var rain = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY').filterBounds(region);
var vegetation = ee.ImageCollection('MODIS/061/MOD13Q1').filterBounds(region);
var rainProjection = ee.Image(rain.first()).projection();
var ndviProjection = ee.Image(vegetation.first()).select('NDVI').projection();
function toGrid(image) {
  return image.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 65536}).reproject(grid);
}
function windowAt(end) {
  var start = end.advance(-CONFIG.feature_window_months, 'month');
  var days = end.difference(start, 'day');
  var rainWindow = rain.filterDate(start, end);
  var ndviWindow = vegetation.filterDate(start, end.advance(-16, 'day')).map(function(image) {
    return image.select('NDVI').multiply(0.0001).updateMask(image.select('SummaryQA').eq(0))
      .updateMask(image.select('NDVI').gte(-2000).and(image.select('NDVI').lte(10000)));
  });
  var emptyRain = ee.Image.constant(0).rename('precipitation').updateMask(ee.Image(0))
    .setDefaultProjection(rainProjection);
  var emptyNDVI = ee.Image.constant(0).rename('NDVI').updateMask(ee.Image(0))
    .setDefaultProjection(ndviProjection);
  rainWindow = rainWindow.merge(ee.ImageCollection([emptyRain]));
  ndviWindow = ndviWindow.merge(ee.ImageCollection([emptyNDVI]));
  var rainCount = rainWindow.count().setDefaultProjection(rainProjection);
  var ndviCount = ndviWindow.count().setDefaultProjection(ndviProjection);
  var rainfall = rainWindow.sum().setDefaultProjection(rainProjection)
    .updateMask(rainCount.eq(days)).reproject(grid).rename('rainfall_mm');
  var ndvi = toGrid(ndviWindow.mean().setDefaultProjection(ndviProjection)
    .updateMask(ndviCount.gte(CONFIG.minimum_ndvi_observations))).rename('ndvi');
  var coverage = toGrid(ndviCount.gte(CONFIG.minimum_ndvi_observations).unmask(0))
    .rename('ndvi_coverage');
  return ee.Image.cat([rainfall, ndvi, coverage]).clip(region);
}
// Frozen pre-study climatology avoids using future study years as the baseline.
var baselines = ee.ImageCollection.fromImages(ee.List.sequence(1, 12).map(function(month) {
  var annual = ee.ImageCollection.fromImages(
    ee.List.sequence(CONFIG.baseline_start_year, CONFIG.baseline_end_year).map(function(year) {
      return windowAt(ee.Date.fromYMD(year, month, 1));
    }));
  return annual.select(['rainfall_mm', 'ndvi']).mean().rename(['rain_mean', 'ndvi_mean'])
    .addBands(annual.select(['rainfall_mm', 'ndvi']).reduce(ee.Reducer.stdDev())
      .rename(['rain_sd', 'ndvi_sd']))
    .addBands(annual.select(['rainfall_mm', 'ndvi']).count().rename(['rain_years', 'ndvi_years']))
    .setDefaultProjection(grid).set('month', month);
}));
var first = ee.Date(CONFIG.start);
var last = ee.Date(CONFIG.end_exclusive);
var offsets = ee.List.sequence(0, last.difference(first, 'month').round().subtract(1));
var runId = CONFIG.study_id + '_' + CONFIG_SHA256.slice(0, 12);
var panel = ee.FeatureCollection(offsets.map(function(offset) {
  var cutoff = first.advance(offset, 'month');
  var observationEnd = cutoff.advance(-CONFIG.observation_lag_months, 'month');
  var current = windowAt(observationEnd);
  var baseline = ee.Image(baselines.filter(ee.Filter.eq('month', observationEnd.get('month'))).first());
  var valid = current.select('rainfall_mm').mask().and(current.select('ndvi').mask())
    .and(current.select('ndvi_coverage').gte(CONFIG.minimum_state_coverage))
    .and(baseline.select('rain_years').gte(CONFIG.minimum_baseline_years))
    .and(baseline.select('ndvi_years').gte(CONFIG.minimum_baseline_years));
  var rainZ = current.select('rainfall_mm').subtract(baseline.select('rain_mean'))
    .divide(baseline.select('rain_sd').max(CONFIG.rainfall_sd_floor_mm))
    .updateMask(valid).rename('rainfall_anomaly_z');
  var ndviZ = current.select('ndvi').subtract(baseline.select('ndvi_mean'))
    .divide(baseline.select('ndvi_sd').max(CONFIG.ndvi_sd_floor))
    .updateMask(valid).rename('ndvi_anomaly_z');
  var stack = ee.Image.cat([rainZ, ndviZ, valid.unmask(0).rename('climate_valid_fraction')]);
  return stack.reduceRegions({collection: states, reducer: ee.Reducer.mean(),
    crs: CRS_WKT, crsTransform: CONFIG.transform, tileScale: 4}).map(function(feature) {
      var coverage = ee.Number(feature.get('climate_valid_fraction'));
      var accepted = coverage.gte(CONFIG.minimum_state_coverage);
      return ee.Feature(null, {
        state: feature.get('state'), month: cutoff.format('YYYY-MM'),
        feature_cutoff: cutoff.format('YYYY-MM-dd'), observation_end: observationEnd.format('YYYY-MM-dd'),
        rainfall_anomaly_z: ee.Algorithms.If(accepted, feature.get('rainfall_anomaly_z'), null),
        ndvi_anomaly_z: ee.Algorithms.If(accepted, feature.get('ndvi_anomaly_z'), null),
        climate_valid_fraction: coverage, quality_ok: accepted.int(),
        availability_status: 'retrospective', run_id: runId, study_sha256: CONFIG_SHA256
      });
    });
})).flatten();
var metadata = ee.FeatureCollection([ee.Feature(null, {
  study_id: CONFIG.study_id, study_sha256: CONFIG_SHA256, config_json: JSON.stringify(CONFIG),
  boundary_asset: CONFIG.boundary_asset, crs: CONFIG.crs, projection_wkt: CRS_WKT,
  availability_status: 'retrospective', expected_rows: offsets.size().multiply(CONFIG.states.length),
  note: 'Weather observations only. Join separately to precision-aware UCDP state-month labels.'
})]);
// Record the exact scenes selected by every study and climatology window.
// Scene identities/version metadata do not establish historical publication time.
function sourcesForWindow(end, role, windowId) {
  var start = end.advance(-CONFIG.feature_window_months, 'month');
  function records(collection, collectionId, stop) {
    var selected = collection.filterDate(start, stop);
    return ee.FeatureCollection(selected.toList(selected.size()).map(function(item) {
      var image = ee.Image(item);
      return ee.Feature(null, {
        role: role, window_id: windowId, observation_start: start.format('YYYY-MM-dd'),
        observation_end: end.format('YYYY-MM-dd'), collection_id: collectionId,
        scene_id: ee.String(collectionId).cat('/').cat(ee.String(image.get('system:index'))),
        scene_time_start: image.get('system:time_start'),
        scene_version: image.get('system:version'), study_sha256: CONFIG_SHA256, run_id: runId
      });
    }));
  }
  return records(rain, 'UCSB-CHG/CHIRPS/DAILY', end)
    .merge(records(vegetation, 'MODIS/061/MOD13Q1', end.advance(-16, 'day')));
}
var studySources = ee.FeatureCollection(offsets.map(function(offset) {
  var cutoff = first.advance(offset, 'month');
  return sourcesForWindow(cutoff.advance(-CONFIG.observation_lag_months, 'month'),
    'study', cutoff.format('YYYY-MM'));
})).flatten();
var baselineSources = ee.FeatureCollection(ee.List.sequence(CONFIG.baseline_start_year,
  CONFIG.baseline_end_year).map(function(year) {
    return ee.FeatureCollection(ee.List.sequence(1, 12).map(function(month) {
      var end = ee.Date.fromYMD(year, month, 1);
      return sourcesForWindow(end, 'climatology', end.format('YYYY-MM'));
    })).flatten();
  })).flatten();
var sourceInventory = studySources.merge(baselineSources);
print('Raw state names (verify canonical matching):', rawStates.aggregate_array('ADM1_NAME'));
print('Canonical state names (must match configured ten states):', states.aggregate_array('state'));
print('Expected rows:', offsets.size().multiply(CONFIG.states.length));
print('RESEARCH ONLY. No accuracy metrics or movement claims.');
// Fail before starting tasks if the remotely resolved state identities differ.
// Asynchronous evaluation avoids accepting an unmatched polygon as a named state.
states.aggregate_array('state').evaluate(function(names, error) {
  if (error) { print('BOUNDARY CHECK FAILED:', error); return; }
  if (JSON.stringify(names.slice().sort()) !== JSON.stringify(CONFIG.states.slice().sort())) {
    print('BOUNDARY CHECK FAILED: reconcile source names before exporting.'); return;
  }
  Export.table.toDrive({collection: panel, description: runId + '_climate_panel',
    folder: 'Cattle_Research', fileFormat: 'CSV'});
  Export.table.toDrive({collection: metadata, description: runId + '_panel_metadata',
    folder: 'Cattle_Research', fileFormat: 'CSV'});
  Export.table.toDrive({collection: sourceInventory, description: runId + '_panel_sources',
    folder: 'Cattle_Research', fileFormat: 'CSV'});
  print('Three export tasks prepared after state-name verification. Start them in Tasks.');
});
