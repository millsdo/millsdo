# MEM Approach

Live 3D view of flights at Memphis-area airports (KMEM, KNQA, 2M8, M01), built with CesiumJS.

- Live site: https://cerulean-crostata-65a87c.netlify.app
- Flight data: adsb.lol (proxied through Netlify, see `_redirects`)
- 3D city: Google Photorealistic 3D Tiles
- Aircraft models in `models/`: converted from FlightGear aircraft (GPL), see `models/LICENSE.txt`
- Conversion tools in `tools/` (rebuild the models from FlightGear sources)
- Weather: aviationweather.gov (KMEM, KNQA, TAF) and Iowa Environmental Mesonet (2M8, M01 AWOS)
- Airport map data: OpenStreetMap (taxiways, gates) for the estimated taxi-to-gate
