// Google Earth Engine Code Editor. Start with the known one-day reference.
var startDate = '2026-11-04';
var endDate = '2026-11-05'; // Exclusive.
var orbit = 113;
var maxTileCloudPercent = 70;
var clearThreshold = 0.60;
var qaBand = 'cs';
var useTestArea = true;
var forestTableAsset = 'projects/ee-bdmorrison05/assets/rf2_earth_engine_trees';
var exportClassMap = false;
// Rectangle takes [west, south, east, north] in the specified CRS.
var aoi = useTestArea
  ? ee.Geometry.Rectangle([
      -121.84145944001804, 38.0210062645671,
      -121.78463261291684, 38.06440687456187
    ], 'EPSG:4326', false)
  : ee.FeatureCollection('projects/ee-bdmorrison05/assets/boundary_w_ss_yolo_FINAL').geometry();

var bands10m = ['B2', 'B3', 'B4', 'B8'];
var bands20m = ['B5', 'B6', 'B7', 'B8A', 'B11', 'B12'];
var spectralBands = ['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B8A', 'B11', 'B12'];
var predictorNames = ['B2', 'B3', 'B4', 'B5', 'B11', 'B12', 'mcari', 'mndwi', 'ndmi', 'vari'];

var cloudScore = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
var scenes = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterDate(startDate, endDate)
  .filterBounds(aoi)
  .filter(ee.Filter.inList('MGRS_TILE', ['10SFG', '10SFH', '10SEH']))
  .filter(ee.Filter.inList('SPACECRAFT_NAME', ['Sentinel-2A', 'Sentinel-2B', 'Sentinel-2C']))
  .filter(ee.Filter.eq('SENSING_ORBIT_NUMBER', orbit))
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', maxTileCloudPercent))
  .linkCollection(cloudScore, [qaBand]);

print('Matching tiles by MGRS tile', scenes.aggregate_histogram('MGRS_TILE'));

var resampled = scenes.map(function(scene) {
  var grid = scene.select('B2').projection();
  var reflectance20m = scene.select(bands20m)
    .resample('bilinear')
    .reproject({crs: grid, scale: 10});
  // The default nearest-neighbor resampling preserves categorical SCL values.
  var scl = scene.select('SCL').reproject({crs: grid, scale: 10});
  var clear = scene.select(qaBand).reproject({crs: grid, scale: 10})
    .gte(clearThreshold);
  var usable = scl.gte(4).and(scl.lte(7)).and(clear);
  return scene.select(bands10m).addBands(reflectance20m).updateMask(usable);
});

var maskedReflectance = resampled.mosaic()
  .select(spectralBands)
  .multiply(0.0001)
  .clip(aoi);

// Match safe_denom() in index_functions.R. Masked pixels stay masked.
function safeDenominator(image) {
  return image.where(image.eq(0), 0.0001);
}

function addModelIndices(image) {
  var blue = image.select('B2');
  var green = image.select('B3');
  var red = image.select('B4');
  var redEdge = image.select('B5');
  var narrowNir = image.select('B8A');
  var swir = image.select('B11');

  var mcari = redEdge.subtract(red).subtract(redEdge.subtract(green).multiply(0.2))
    .multiply(redEdge.divide(safeDenominator(red))).rename('mcari');
  var mndwi = green.subtract(swir)
    .divide(safeDenominator(green.add(swir))).rename('mndwi');
  var ndmi = narrowNir.subtract(swir)
    .divide(safeDenominator(narrowNir.add(swir))).rename('ndmi');
  var vari = green.subtract(red)
    .divide(safeDenominator(green.add(red).subtract(blue))).rename('vari');

  return image.addBands(mcari).addBands(mndwi).addBands(ndmi).addBands(vari);
}

var predictors = addModelIndices(maskedReflectance).select(predictorNames);
print('Random forest predictors', predictors.bandNames());

if (forestTableAsset) {
  var forestTable = ee.FeatureCollection(forestTableAsset).sort('tree_id');
  print('Fitted trees in asset (expected 250)', forestTable.size());
  var treeStrings = forestTable.aggregate_array('tree').map(function(tree) {
    return ee.String(tree).replace('#', '\n', 'g');
  });
  var classifier = ee.Classifier.decisionTreeEnsemble(treeStrings);
  var classMap = predictors.classify(classifier, 'class_id').toUint8();
  print('Class IDs', ['emergent', 'hyacinth', 'NPV', 'primrose', 'SAV', 'soil', 'water']);
  print('Class map', classMap);
  Map.centerObject(aoi, useTestArea ? 13 : 9);
  // Palette order matches the printed class IDs (0–6).
  Map.addLayer(classMap, {
    min: 0,
    max: 6,
    palette: ['22732B', '73268C', 'F2961B', 'DECC23', '188F73', '8F4E18', 'AECCF2']
  }, 'IAV class map', useTestArea);
  if (useTestArea) {
    print('Small-area classification sample', classMap.sample({
      region: aoi,
      projection: 'EPSG:32610',
      scale: 10,
      numPixels: 12,
      seed: 42
    }));
  }

  if (exportClassMap) {
    Export.image.toDrive({
      image: classMap.unmask({value: 255, sameFootprint: false}),
      description: 'IAV_classes_' + startDate.replace(/-/g, '_') + (useTestArea ? '_test' : ''),
      folder: 's2_mosaics',
      region: aoi,
      scale: 10,
      crs: 'EPSG:32610',
      maxPixels: 1e13,
      formatOptions: {noData: 255}
    });
  }
}
