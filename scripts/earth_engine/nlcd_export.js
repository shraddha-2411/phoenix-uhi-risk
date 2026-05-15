// NLCD 2021 Tree Canopy Cover + Impervious Surface export for Phoenix.
// Mirrors the bbox + padding convention of modis_export.js / viirs_dnb_export.js.

// --- Study area ---
var PAD = 0.15;
var bbox = ee.Geometry.Rectangle([
  -112.33 - PAD,
   33.28  - PAD,
  -111.92 + PAD,
   33.92  + PAD
]);

Map.centerObject(bbox, 9);
Map.addLayer(bbox, {color: 'red'}, 'Study area (padded)');

// --- NLCD Tree Canopy Cover (2021, USFS) ---
// Asset path: USGS/NLCD_RELEASES/2021_REL/TCC/v2021-4
// Pixel value: % tree canopy cover (0-100).
var tccCollection = ee.ImageCollection('USGS/NLCD_RELEASES/2021_REL/TCC/v2021-4')
  .filterBounds(bbox)
  .filter(ee.Filter.eq('year', 2021));
var tcc = tccCollection.mosaic().select('NLCD_Percent_Tree_Canopy_Cover').clip(bbox);

Map.addLayer(
  tcc,
  {min: 0, max: 60, palette: ['white', 'yellow', 'green', 'darkgreen']},
  'NLCD 2021 Tree Canopy Cover (%)'
);

// --- NLCD Imperviousness (2021) ---
// Asset path: USGS/NLCD_RELEASES/2021_REL/NLCD
// Band: impervious (0-100, % impervious surface)
var nlcd = ee.ImageCollection('USGS/NLCD_RELEASES/2021_REL/NLCD')
  .filter(ee.Filter.eq('system:index', '2021'))
  .first();
var impervious = nlcd.select('impervious').clip(bbox);

Map.addLayer(
  impervious,
  {min: 0, max: 100, palette: ['white', 'red', 'darkred']},
  'NLCD 2021 Imperviousness (%)'
);

// --- Exports ---
Export.image.toDrive({
  image: tcc,
  description: 'NLCD2021_TreeCanopy_Phoenix',
  folder: 'phoenix_lst',
  fileNamePrefix: 'nlcd_tree_canopy_2021_phoenix',
  region: bbox,
  scale: 30,
  crs: 'EPSG:4326',
  maxPixels: 1e9
});

Export.image.toDrive({
  image: impervious,
  description: 'NLCD2021_Impervious_Phoenix',
  folder: 'phoenix_lst',
  fileNamePrefix: 'nlcd_impervious_2021_phoenix',
  region: bbox,
  scale: 30,
  crs: 'EPSG:4326',
  maxPixels: 1e9
});
