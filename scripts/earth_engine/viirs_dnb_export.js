// VIIRS Black Marble DNB (anthropogenic-heat proxy) export for Phoenix study area.
// Mirrors the bbox + padding convention used in modis_export.js so DNB and LST
// align in space when both are zonal-aggregated to the 387 Phoenix tracts.

// --- Study area ----------------------------------------------------------
// Same padded Phoenix bbox as modis_export.js.
var PAD = 0.15;
var bbox = ee.Geometry.Rectangle([
  -112.33 - PAD,  // west
   33.28  - PAD,  // south
  -111.92 + PAD,  // east
   33.92  + PAD   // north
]);

Map.centerObject(bbox, 9);
Map.addLayer(bbox, {color: 'red'}, 'Study area (padded)');

// --- VIIRS Black Marble VNP46A2 -----------------------------------------
// Daily DNB radiance, BRDF-corrected, atmospheric-corrected, gap-filled.
// Band Gap_Filled_DNB_BRDF_Corrected_NTL is in nW/cm^2/sr.
//
// Window: 1 May - 30 Sep 2023 (summer-night composite for the record-breaking
// 2023 Phoenix heat season; matches the temporal frame in section 2 of the
// blueprint).
var start = '2023-05-01';
var end   = '2023-09-30';

var dnb = ee.ImageCollection('NASA/VIIRS/002/VNP46A2')
  .filterDate(start, end)
  .filterBounds(bbox)
  .select('Gap_Filled_DNB_BRDF_Corrected_NTL');

var dnbMean = dnb.mean()
  .rename('DNB_radiance_nW_cm2_sr')
  .clip(bbox);

Map.addLayer(
  dnbMean,
  {min: 0, max: 100, palette: ['black', 'purple', 'orange', 'yellow', 'white']},
  'VIIRS DNB mean (nW/cm^2/sr)'
);

// --- Export --------------------------------------------------------------
Export.image.toDrive({
  image: dnbMean,
  description: 'VIIRS_DNB_Phoenix_Summer2023',
  folder: 'phoenix_lst',
  fileNamePrefix: 'viirs_dnb_summer_2023',
  region: bbox,
  scale: 500,             // VIIRS DNB native ~500 m
  crs: 'EPSG:4326',
  maxPixels: 1e9
});
