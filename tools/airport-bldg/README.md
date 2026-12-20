# Clean airport buildings (airport-bldg.json)

heights.txt: one entry per OpenStreetMap building way inside the Memphis-area aerodromes:
`wayId:ground:height:kind` (ground = ellipsoid height in decimetres, height in decimetres,
kind t=terminal h=hangar i=other). Heights were measured on 2026-12-19 by sampling Google's 3D tiles
(scene.sampleHeightMostDetailed) inside each footprint (60th percentile) and around it (25th percentile).
Skipped: canopies (building=roof), jet bridges, towers, and anything under 2 m or over 60 m.

build.js runs in any browser console: it fetches the footprints from Overpass and writes airport-bldg.json
({b:[{r:[[lat*1e6,lon*1e6],...], g, h, k}]}).
