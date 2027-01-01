# Bama Skies (bamaskies.com)

Alabama version of Volunteer Skies: all 80 paved public-use airports in the state.

- `port.py`: turns `tn/index.html` into `al/index.html`. After changing MEM Approach or Volunteer Skies, run `tools/tn/port.py`, then this.
  It stops with an error if a spot it edits has changed.
- `build_al.py` + `pos.py` + `src/`: build `al/airports.js` and `al/data/*.json` (needs `pip install egm96`). Same sources as `tools/tn`.
  FAA remarks are honored: `DARK` (all lights out of service), `BCN_OTS`, `PAPI_OTS`, `UNLIT` runway ends, `NO_WS` (no windsock listed).
- `logo_options.py` draws logo options a-d; `CHOICE` in `logo.py` is the one in use (writes `logo.svg` and the icons).
- bamaskies.com is a parked domain on the memapproach.com hosting; `.htaccess` makes `al/index.html` its front page.
  The Google Maps key must list `https://bamaskies.com/*`. Once it does, redirect memapproach.com/al/ there.
- Filed FAA plans: relay posts `?area=al` to `swim.php`.

Aubie Tracker: shows only flights with an AUB callsign (Auburn University's flight school), statewide. It is added by tools/al/port.py, opens at bamaskies.com/aubie (or /#aubie), and uses tools/al/paw.svg, an original paw drawing.
