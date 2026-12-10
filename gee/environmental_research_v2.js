// CATTLE RESEARCH v2 — retrospective environmental monitoring, not a forecast.
// Paste this entire file into the Earth Engine Code Editor. Requires a registered
// Cloud project. Edit config/research.json locally, then render_gee_config.py.
// No synthetic events, combined conflict index, priority alerts, or deployment gate.
// BEGIN GENERATED CONFIG
var CONFIG = {
  "model_version": "research-v2",
  "analysis_date": "2024-10-01",
  "country": "South Sudan",
  "boundary_asset": "USDOS/LSIB_SIMPLE/2017",
  "boundary_version": "LSIB_SIMPLE_2017",
  "crs": "EPSG:6933",
  "scale_m": 5000,
  "transform": [
    5000,
    0,
    0,
    0,
    -5000,
    0
  ],
  "window_days": 90,
  "observation_lag_days": 30,
  "baseline_years": 10,
  "minimum_baseline_years": 8,
  "minimum_ndvi_observations": 2,
  "minimum_valid_fraction": 0.8,
  "water_distance_limit_m": 50000,
  "change_days": 30,
  "target_days": 30,
  "conflict_lookback_days": 365,
  "conflict_radius_m": 50000,
  "conflict_event_types": [
    "Battles",
    "Violence against civilians",
    "Explosions/Remote violence"
  ],
  "suitability_weights": {
    "water": 0.45,
    "forage": 0.35,
    "habitat": 0.15,
    "terrain": 0.05
  },
  "stress_weights": {
    "rainfall": 0.6,
    "vegetation": 0.4
  },
  "conflict_mode": "disabled",
  "export_folder": "Cattle_Research",
  "sample_tile_m": 100000,
  "static_sample_m": 100
};
var CONFIG_SHA256 = "700a32fdaf349d2941b7c68ead1222aa141059b64db59a75547b5a9b6ac16e2c";
var EXPERIMENT_SHA256 = "e98224caf1c27696fe712a327645686762368ce1a9501ab0450842b3dc99b837";
var CRS_WKT = "PROJCS[\"WGS 84 / NSIDC EASE-Grid 2.0 Global\",GEOGCS[\"WGS 84\",DATUM[\"WGS_1984\",SPHEROID[\"WGS 84\",6378137,298.257223563]],PRIMEM[\"Greenwich\",0],UNIT[\"degree\",0.0174532925199433]],PROJECTION[\"Cylindrical_Equal_Area\"],PARAMETER[\"standard_parallel_1\",30],PARAMETER[\"central_meridian\",0],PARAMETER[\"false_easting\",0],PARAMETER[\"false_northing\",0],UNIT[\"metre\",1]]";
// END GENERATED CONFIG

if (CONFIG.analysis_date < '2022-02-01') {
  throw new Error('Static 2021 sources require a cutoff after January 2022.');
}
if (CONFIG.conflict_mode !== 'disabled') {
  throw new Error('Conflict context is built separately from authorized snapshots in Python.');
}
var grid = ee.Projection(CRS_WKT, CONFIG.transform);
var boundary = ee.FeatureCollection(CONFIG.boundary_asset)
  .filter(ee.Filter.eq('country_na', CONFIG.country));
var region = boundary.geometry();
var cutoff = ee.Date(CONFIG.analysis_date);
var runId = CONFIG.model_version + '_' + CONFIG.analysis_date + '_' + CONFIG_SHA256.slice(0, 12);
var exportName = runId.replace(/[^A-Za-z0-9_-]/g, '_');
var sourceInventoryId = runId + '_sources';
var rainSource = ee.ImageCollection('UCSB-CHG/CHIRPS/DAILY');
var ndviSource = ee.ImageCollection('MODIS/061/MOD13Q1');
var rainProjection = ee.Image(rainSource.first()).projection();
var ndviProjection = ee.Image(ndviSource.first()).select('NDVI').projection();
var sources = {
  rainfall: 'UCSB-CHG/CHIRPS/DAILY', vegetation: 'MODIS/061/MOD13Q1',
  water_reference: 'JRC/GSW1_4/GlobalSurfaceWater', terrain: 'USGS/SRTMGL1_003',
  population: 'WorldPop/GP/100m/pop', landcover: 'ESA/WorldCover/v200'
};

function meanToGrid(image) {
  return image.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 65536})
    .reproject(grid);
}
// Two stages keep 10 m inputs below reduceResolution's input-pixel limit.
function fineMeanToGrid(image) {
  return meanToGrid(image.reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 65536})
    .reproject({crs: CRS_WKT, scale: 1000}));
}
function qualityNDVI(image) {
  return image.select('NDVI').multiply(0.0001)
    .updateMask(image.select('SummaryQA').eq(0))
    .updateMask(image.select('NDVI').gte(-2000).and(image.select('NDVI').lte(10000)))
    .copyProperties(image, ['system:time_start', 'system:index']);
}
function seasonalWindow(endDate) {
  var startDate = endDate.advance(-CONFIG.window_days, 'day');
  var rainfall = rainSource.filterBounds(region).filterDate(startDate, endDate);
  // A 16-day NDVI composite must finish before the observation cutoff.
  var vegetation = ndviSource.filterBounds(region)
    .filterDate(startDate, endDate.advance(-16, 'day')).map(qualityNDVI);
  // Masked fallback images preserve band schemas if a collection is empty.
  var emptyRain = ee.Image.constant(0).rename('precipitation').updateMask(ee.Image(0))
    .setDefaultProjection(rainProjection);
  var emptyNDVI = ee.Image.constant(0).rename('NDVI').updateMask(ee.Image(0))
    .setDefaultProjection(ndviProjection);
  var rainSafe = rainfall.merge(ee.ImageCollection([emptyRain]));
  var vegetationSafe = vegetation.merge(ee.ImageCollection([emptyNDVI]));
  var rainDays = rainSafe.count().setDefaultProjection(rainProjection);
  var ndviCount = vegetationSafe.count().setDefaultProjection(ndviProjection);
  return {
    rainfall: rainSafe.sum().setDefaultProjection(rainProjection)
      .updateMask(rainDays.eq(CONFIG.window_days)),
    rainDays: rainDays,
    ndvi: vegetationSafe.mean().setDefaultProjection(ndviProjection)
      .updateMask(ndviCount.gte(CONFIG.minimum_ndvi_observations)),
    ndviCount: ndviCount,
    validNDVI: ndviCount.gte(CONFIG.minimum_ndvi_observations).unmask(0)
  };
}

// Historical occurrence is a structural reference, not a current water report.
// No-water within the search radius is capped, not assigned a made-up distance.
var jrc = ee.Image(sources.water_reference).select('occurrence');
var permanentWater = jrc.unmask(0).clip(region.buffer(60000, 100))
  .reproject({crs: 'EPSG:32636', scale: CONFIG.static_sample_m}).gt(50).reduceResolution({
  reducer: ee.Reducer.max(), maxPixels: 65536
}).reproject({crs: 'EPSG:32636', scale: 1000});
var distanceKm = permanentWater.distance(
  ee.Kernel.euclidean(CONFIG.water_distance_limit_m, 'meters'), false)
  .unmask(CONFIG.water_distance_limit_m).divide(1000).rename('historical_water_distance_km');
var waterAttraction = meanToGrid(distanceKm.divide(10).multiply(-1).exp())
  .rename('historical_water_proximity');
// Sample categorical land cover at 100 m before fractions to bound regional cost.
var landcover = ee.ImageCollection(sources.landcover).first().select('Map').clip(region.buffer(10000, 100))
  .reproject({crs: CRS_WKT, scale: CONFIG.static_sample_m});
// Cropland is kept distinct from grassland; access to cropland is not presumed.
var habitat = fineMeanToGrid(landcover.eq(30).add(landcover.eq(20).multiply(0.7)))
  .rename('habitat_score');
var landFraction = fineMeanToGrid(landcover.mask().unmask(0));
var excludedFraction = fineMeanToGrid(landcover.eq(50).or(landcover.eq(80)));
var terrain = fineMeanToGrid(ee.Terrain.slope(ee.Image(sources.terrain).clip(region.buffer(10000, 100))
  .reproject({crs: CRS_WKT, scale: CONFIG.static_sample_m})))
  .divide(30).clamp(0, 1).multiply(-1).add(1).rename('terrain_score');
var populationCollection = ee.ImageCollection(sources.population)
  .filter(ee.Filter.eq('country', 'SSD')).filter(ee.Filter.eq('year', 2020));
var population = ee.Image(populationCollection.first()).select('population');
// Convert people/cell to people/km² BEFORE weighted spatial averaging.
var populationDensity = meanToGrid(population.divide(ee.Image.pixelArea()).multiply(1e6))
  .rename('population_per_km2_2020');

function computeIndicators(featureCutoff) {
  var observationEnd = featureCutoff.advance(-CONFIG.observation_lag_days, 'day');
  var now = seasonalWindow(observationEnd);
  var years = ee.List.sequence(1, CONFIG.baseline_years);
  var historicalRain = ee.ImageCollection.fromImages(years.map(function(year) {
    return seasonalWindow(observationEnd.advance(ee.Number(year).multiply(-1), 'year')).rainfall;
  }));
  var historicalNDVI = ee.ImageCollection.fromImages(years.map(function(year) {
    return seasonalWindow(observationEnd.advance(ee.Number(year).multiply(-1), 'year')).ndvi;
  }));
  var baselineRain = historicalRain.mean().setDefaultProjection(rainProjection);
  var baselineNDVI = historicalNDVI.mean().setDefaultProjection(ndviProjection);
  var rainYears = historicalRain.count().setDefaultProjection(rainProjection);
  var ndviYears = historicalNDVI.count().setDefaultProjection(ndviProjection);
  // CHIRPS is sampled onto this grid; this does not create finer rainfall detail.
  var rainfall = now.rainfall.reproject(grid).rename('rainfall_mm');
  var rainReference = baselineRain.reproject(grid).rename('rainfall_baseline_mm');
  var ndvi = meanToGrid(now.ndvi).rename('ndvi');
  var ndviReference = meanToGrid(baselineNDVI).rename('ndvi_baseline');
  var validFraction = meanToGrid(now.validNDVI).rename('ndvi_valid_fraction');
  var baselineFraction = meanToGrid(ndviYears.gte(CONFIG.minimum_baseline_years).unmask(0))
    .rename('baseline_ndvi_valid_fraction');
  var rainQuality = now.rainDays.eq(CONFIG.window_days)
    .and(rainYears.gte(CONFIG.minimum_baseline_years)).reproject(grid);
  var quality = rainQuality.and(validFraction.gte(CONFIG.minimum_valid_fraction))
    .and(baselineFraction.gte(CONFIG.minimum_valid_fraction))
    .and(landFraction.gte(CONFIG.minimum_valid_fraction))
    .and(excludedFraction.lt(0.5)).unmask(0).rename('quality_ok');
  var rainfallDeficit = rainReference.subtract(rainfall).divide(rainReference.max(1))
    .clamp(0, 1).rename('rainfall_deficit');
  var ndviDeficit = ndviReference.subtract(ndvi).divide(ndviReference.max(0.1))
    .clamp(0, 1).rename('vegetation_deficit');
  var weights = CONFIG.suitability_weights;
  var suitability = waterAttraction.multiply(weights.water)
    .add(ndvi.clamp(0, 1).multiply(weights.forage))
    .add(habitat.multiply(weights.habitat)).add(terrain.multiply(weights.terrain))
    .clamp(0, 1).updateMask(quality).rename('resource_suitability');
  var stress = rainfallDeficit.multiply(CONFIG.stress_weights.rainfall)
    .add(ndviDeficit.multiply(CONFIG.stress_weights.vegetation))
    .clamp(0, 1).updateMask(quality).rename('resource_stress');
  // Preserve raw observations and counts even when scores are masked.
  return ee.Image.cat([suitability, stress, rainfall, rainReference, ndvi, ndviReference,
    rainfallDeficit, ndviDeficit, validFraction, baselineFraction,
    now.rainDays.reproject(grid).rename('rain_observation_days'),
    meanToGrid(now.ndviCount).rename('mean_ndvi_observations'),
    rainYears.reproject(grid).rename('rain_baseline_years'),
    waterAttraction, habitat, terrain, populationDensity, quality]).clip(region);
}

var current = computeIndicators(cutoff);
// Exactly the same calculation, thresholds, exclusions and baselines at both dates.
var previous = computeIndicators(cutoff.advance(-CONFIG.change_days, 'day'));
var stressChange = current.select('resource_stress').subtract(previous.select('resource_stress'))
  .rename('stress_change_30d');
var features = current.addBands(stressChange);
var gridCoordinates = ee.Image.pixelCoordinates(grid).floor().toInt32().rename(['grid_x', 'grid_y']);
var exportImage = features.addBands(gridCoordinates).addBands(ee.Image.pixelLonLat())
  .unmask(-9999).clip(region);
var sourceDescription = JSON.stringify(sources);
var metadata = {
  run_id: runId, model_version: CONFIG.model_version, config_sha256: CONFIG_SHA256,
  experiment_sha256: EXPERIMENT_SHA256,
  boundary_version: CONFIG.boundary_version, feature_cutoff: CONFIG.analysis_date,
  observation_end: cutoff.advance(-CONFIG.observation_lag_days, 'day').format('YYYY-MM-dd'),
  availability_status: 'retrospective', source_snapshot_ids: sourceInventoryId,
  crs: CONFIG.crs, projection_wkt: CRS_WKT, transform: JSON.stringify(CONFIG.transform),
  source_collections: sourceDescription, config_json: JSON.stringify(CONFIG),
  status: 'UNVALIDATED_RESEARCH_ONLY', sentinel_nodata: -9999,
  caveat: 'Collection inventories do not establish historical as-of availability; archive all exports.'
};
// Bound each request rather than forcing a full-country fine-resolution reprojection.
var sampleTiles = region.coveringGrid(ee.Projection(CRS_WKT), CONFIG.sample_tile_m);
var samples = sampleTiles.map(function(tile) {
  return exportImage.sample({region: tile.geometry().intersection(region, 100),
    projection: grid, dropNulls: false, geometries: false, tileScale: 4});
}).flatten().map(function(feature) {
    return feature.set({run_id: runId, model_version: CONFIG.model_version,
      boundary_version: CONFIG.boundary_version, feature_cutoff: CONFIG.analysis_date,
      observation_end: metadata.observation_end, availability_status: 'retrospective',
      source_snapshot_ids: sourceInventoryId, config_sha256: CONFIG_SHA256,
      experiment_sha256: EXPERIMENT_SHA256});
});
// Inventory dynamic scenes used for both cutoffs and every historical season.
var inventory = ee.FeatureCollection([]);
[cutoff, cutoff.advance(-CONFIG.change_days, 'day')].forEach(function(date) {
  var observationEnd = date.advance(-CONFIG.observation_lag_days, 'day');
  for (var year = 0; year <= CONFIG.baseline_years; year++) {
    var end = observationEnd.advance(-year, 'year');
    var start = end.advance(-CONFIG.window_days, 'day');
    [[rainSource, sources.rainfall, end], [ndviSource, sources.vegetation, end.advance(-16, 'day')]]
      .forEach(function(item) {
        var collection = item[0].filterBounds(region).filterDate(start, item[2]);
        var rows = collection.toList(collection.size()).map(function(image) {
          image = ee.Image(image);
          return ee.Feature(null, {collection: item[1], scene_id: image.get('system:index'),
            scene_time: image.date().format('YYYY-MM-dd'), inventory_id: sourceInventoryId});
        });
        inventory = inventory.merge(ee.FeatureCollection(rows));
      });
  }
});
inventory = inventory.distinct(['collection', 'scene_id']);

Map.centerObject(boundary, 6);
Map.addLayer(current.select('resource_suitability'),
  {min: 0, max: 1, palette: ['440154', '31688e', '35b779', 'fde724']},
  'RESEARCH: resource suitability (not cattle locations)');
Map.addLayer(current.select('resource_stress'),
  {min: 0, max: 1, palette: ['1a9850', 'fee08b', 'd73027']},
  'RESEARCH: environmental stress');
Map.addLayer(current.select('quality_ok').eq(0).selfMask(), {palette: ['888888']},
  'Unavailable or excluded scores', true);
Map.addLayer(stressChange, {min: -0.3, max: 0.3, palette: ['2166ac', 'ffffff', 'b2182b']},
  'RESEARCH: stress change (positive = increase)', false);
print('RESEARCH ONLY: no validated movement or conflict forecasts.');
print('Boundary features (must be non-zero):', boundary.size());
print('Population country/year matches (must be one):', populationCollection.size());
print('Metadata:', metadata);
print('Export rows including missing-data flags:', samples.size());
Export.image.toDrive({image: exportImage.float(), description: exportName + '_features',
  folder: CONFIG.export_folder, region: region, crs: CRS_WKT,
  crsTransform: CONFIG.transform, shardSize: 32, maxPixels: 1e10, fileFormat: 'GeoTIFF',
  formatOptions: {cloudOptimized: true, noData: -9999}});
Export.table.toDrive({collection: samples, description: exportName + '_samples',
  folder: CONFIG.export_folder, fileFormat: 'CSV'});
Export.table.toDrive({collection: ee.FeatureCollection([ee.Feature(null, metadata)]),
  description: exportName + '_metadata', folder: CONFIG.export_folder, fileFormat: 'CSV'});
Export.table.toDrive({collection: inventory, description: exportName + '_sources',
  folder: CONFIG.export_folder, fileFormat: 'CSV'});
print('Four export tasks prepared. Execute and archive all four; execution is not verified by this message.');
