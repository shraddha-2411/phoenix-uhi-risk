// MODIS night LST export for Phoenix study area.
// Use a padded rectangle (NOT the Phoenix city polygon) so that census tracts
// straddling the city boundary still get full pixel coverage.

// --- Study area ----------------------------------------------------------
// Phoenix Place bbox (roughly): lon [-112.33, -111.92], lat [33.28, 33.92]
// Pad by ~0.15 degrees (~16 km) on every side to cover all tracts that
// touch Phoenix plus a buffer for clean zonal stats on the edges.
var PAD = 0.15;
var bbox = ee.Geometry.Rectangle([
  -112.33 - PAD,  // west
   33.28  - PAD,  // south
  -111.92 + PAD,  // east
   33.92  + PAD   // north
]);

Map.centerObject(bbox, 9);
Map.addLayer(bbox, {color: 'red'}, 'Study area (padded)');

// --- MODIS LST -----------------------------------------------------------
// MOD11A1: daily 1 km LST. Band LST_Night_1km is in Kelvin * 0.02.
var start = '2024-06-01';
var end   = '2024-09-01'; // summer night LST window — adjust as needed

var modis = ee.ImageCollection('MODIS/061/MOD11A1')
  .filterDate(start, end)
  .filterBounds(bbox)
  .select('LST_Night_1km');

// Mean over the period, convert from MODIS DN to Celsius
var lstNight = modis.mean()
  .multiply(0.02)        // scale factor
  .subtract(273.15)      // Kelvin -> Celsius
  .rename('LST_Night_C')
  .clip(bbox);

Map.addLayer(
  lstNight,
  {min: 18, max: 30, palette: ['blue', 'cyan', 'yellow', 'orange', 'red']},
  'MODIS Night LST (°C)'
);

// --- Export --------------------------------------------------------------
Export.image.toDrive({
  image: lstNight,
  description: 'MODIS_Night_LST_Phoenix_Padded',
  folder: 'phoenix_lst',
  fileNamePrefix: 'MODIS_Night_Padded',
  region: bbox,
  scale: 1000,            // MODIS LST native resolution
  crs: 'EPSG:4326',
  maxPixels: 1e9
});
