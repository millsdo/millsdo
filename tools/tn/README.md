# Tennessee Approach (memapproach.com/tn/)

Statewide version of MEM Approach: all 74 paved public-use airports in Tennessee.

- `port.py` + `parts.js`: turn the live `index.html` into `tn/index.html`. Rerun after changing MEM Approach; it stops with an error if a spot it edits has changed.
- `build_tn.py` + `pos.py` + `src/`: build `tn/airports.js` and `tn/data/*.json`. Needs `pip install egm96`.
  - `src/faa.json`: FAA NASR, effective 24 Dec 2026 (runways, lighting, VGSI, beacon, frequencies, lighting remarks)
  - `src/dofp.json`: FAA Digital Obstacle File (control towers, beacon structures)
  - `src/xpos.json`: X-Plane Scenery Gateway rows (windsocks, beacons, PAPIs; GPL) and OpenStreetMap (ODbL)
  - `PHOTO` in `build_tn.py`: windsocks measured at the segmented circle on aerial photos
- `wsSrc` and `bcn.src` in `airports.js` say how each position was found; `estimate` ones should be corrected when known.
