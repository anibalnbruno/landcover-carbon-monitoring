/**
 * Land Cover Baseline & Change Monitoring for Carbon Projects
 * Luján, Buenos Aires, Argentina — Google Earth Engine version
 *
 * Replicates the Python pipeline (github repo) in GEE:
 *  1. Cloud-free summer median composites (Sentinel-2 L2A, SCL mask)
 *  2. Random Forest classification trained on ESA WorldCover 2021
 *  3. Validation on an independent 30% holdout (confusion matrix, kappa)
 *  4. Monthly NDVI time series per land-cover class
 *
 * Author: Anibal Nicolas Bruno
 */

// ------------------------------------------------------------------ AOI ---
var aoi = ee.Geometry.Rectangle([-59.16, -34.66, -58.98, -34.51]);
Map.centerObject(aoi, 12);

// ------------------------------------------------------- Sentinel-2 prep --
var S2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED');
var BANDS = ['B2', 'B3', 'B4', 'B8', 'B11', 'B12'];

function maskSCL(img) {
  var scl = img.select('SCL');
  var keep = scl.eq(4).or(scl.eq(5)).or(scl.eq(6)).or(scl.eq(7));
  return img.updateMask(keep).divide(10000).select(BANDS)
            .copyProperties(img, ['system:time_start']);
}

function composite(start, end) {
  return S2.filterBounds(aoi)
           .filterDate(start, end)
           .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 15))
           .map(maskSCL)
           .median()
           .clip(aoi);
}

function addIndices(img) {
  var ndvi = img.normalizedDifference(['B8', 'B4']).rename('NDVI');
  var ndwi = img.normalizedDifference(['B3', 'B8']).rename('NDWI');
  var ndbi = img.normalizedDifference(['B11', 'B8']).rename('NDBI');
  return img.addBands([ndvi, ndwi, ndbi]);
}

var baseline = addIndices(composite('2020-12-01', '2021-02-28'));
var current  = addIndices(composite('2025-12-01', '2026-02-28'));

// -------------------------------------------- Training from WorldCover ----
// Remap ESA WorldCover to 6 project classes
var wc = ee.Image('ESA/WorldCover/v200/2021').clip(aoi);
var classes = wc.remap([10, 20, 30, 40, 50, 60, 80, 90],
                       [ 1,  2,  2,  3,  4,  5,  6,  2]).rename('class');

var samples = baseline.addBands(classes).stratifiedSample({
  numPoints: 2000, classBand: 'class', region: aoi, scale: 10,
  seed: 42, geometries: false
}).randomColumn('rnd', 42);

var train = samples.filter(ee.Filter.lt('rnd', 0.7));
var test  = samples.filter(ee.Filter.gte('rnd', 0.7));

// --------------------------------------------------- Random Forest --------
var features = baseline.bandNames();
var rf = ee.Classifier.smileRandomForest(300)
           .train({features: train, classProperty: 'class',
                   inputProperties: features});

var lc2021 = baseline.classify(rf);
var lc2026 = current.classify(rf);

// Validation
var validated = test.classify(rf);
var cm = validated.errorMatrix('class', 'classification');
print('Confusion matrix', cm);
print('Overall accuracy', cm.accuracy());
print('Kappa', cm.kappa());

// ------------------------------------------------------------- Display ----
var palette = ['1b6b34', 'a8d26d', 'e0c368', 'c2453b', 'b9a08c', '3a7bd5'];
var vis = {min: 1, max: 6, palette: palette};
Map.addLayer(baseline, {bands: ['B4', 'B3', 'B2'], min: 0, max: 0.3}, 'RGB 2021');
Map.addLayer(lc2021, vis, 'Land cover 2021');
Map.addLayer(lc2026, vis, 'Land cover 2026');

// ------------------------------------------------- NDVI time series -------
var monthly = S2.filterBounds(aoi)
    .filterDate('2019-01-01', '2026-06-30')
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 40))
    .map(maskSCL)
    .map(function (img) {
      return img.normalizedDifference(['B8', 'B4']).rename('NDVI')
                .copyProperties(img, ['system:time_start']);
    });

function classSeries(classId, label) {
  var series = monthly.map(function (img) {
    return img.updateMask(lc2021.eq(classId));
  });
  print(ui.Chart.image.series({
    imageCollection: series, region: aoi,
    reducer: ee.Reducer.mean(), scale: 60
  }).setOptions({title: 'Monthly NDVI — ' + label}));
}
classSeries(2, 'grassland / pasture');
classSeries(3, 'cropland');

// ------------------------------------------------------------- Exports ----
Export.image.toDrive({image: lc2021.toByte(), description: 'landcover_2021',
                      region: aoi, scale: 10, maxPixels: 1e9});
Export.image.toDrive({image: lc2026.toByte(), description: 'landcover_2026',
                      region: aoi, scale: 10, maxPixels: 1e9});
