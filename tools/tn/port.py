#!/usr/bin/env python3
"""Turns the live MEM Approach page (index.html) into the statewide Volunteer Skies page (tn/index.html).
Every change is an exact-match replacement that fails loudly if the Memphis page has changed underneath it, so fixes made to
MEM Approach can be carried over by running this again:  python3 tools/tn/port.py"""
import re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
s = (ROOT/'index.html').read_text()
new = (ROOT/'tools/tn/parts.js').read_text()
PART = dict(re.findall(r'//@@(\w+)\n(.*?)(?=//@@|\Z)', new, re.S))
def sub(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n if n else c, f'expected {n}, found {c}: {a[:110]!r}'
    s = s.replace(a, b)
def cut(a, b, r, incl=False):            # replace from the first a up to (not including, unless incl) the next b
    global s
    i = s.index(a); j = s.index(b, i + len(a)); j += len(b) if incl else 0
    s = s[:i] + r + s[j:]

# ---- page head, brand, text
sub('<title>MEM Approach | Live Memphis flights in 3D</title>', '<title>Volunteer Skies | Live Tennessee flights in 3D</title>')
cut('<meta name="description"', '>', '<meta name="description" content="Live flights in 3D at all 74 paved public-use airports in Tennessee, with real runway lighting, beacons, windsocks and weather.">', True)
sub('href="/manifest.webmanifest"', 'href="/tn/manifest.webmanifest"')
sub('content="MEM Approach">', 'content="Volunteer Skies">')
sub('src="loading-kmem.jpg"', 'src=""')
sub('<div class="wm">MEM <span>APPROACH</span></div>', '<div class="wm">VOLUNTEER <span>SKIES</span></div>')
sub('<div class="tag">Memphis Area Flights in 3D</div>', '<div class="tag">Tennessee Flights in 3D</div>')
sub("<!-- Memphis's three parallel runways, seen from final approach -->", '<!-- three parallel runways, seen from final approach -->')
sub('<b id="ldName">KMEM</b>', '<b id="ldName">Tennessee</b>')
cut('<select id="apt"', '</select>', '<button id="apt" aria-haspopup="dialog" aria-label="Choose an airport">KMEM</button>', True)
cut('<div id="aptTip"', '</div>', '<div id="aptTip" hidden role="dialog"><b>74 airports to pick from</b>Tap the airport name in the top left corner to search by code, name or city, or see all of Tennessee.<br><button id="aptTipOk">Got it</button></div>' + PART['DIALOG'].strip(), True)
sub('#apt option{background:#222;font-size:15px}', PART['CSS'].strip())
cut('#hub{padding', '/* ' if False else '#hub .nt{', ''); cut('#hub .nt{', '}', '', True)
sub('#fFdx[hidden]{display:none}', '')
sub('<button id="fFdx">FedEx</button>', ''); sub('<div id="hub" hidden></div>', '')
sub('Points of interest (Graceland, Pyramid…)', 'Points of interest (Graceland, Neyland…)')
sub('<div class="more"><h4 id="wxMh">', '<div class="more"><h4>AIRPORT</h4><pre id="apInfo"></pre><h4 id="wxMh">')
sub('title="Tap for raw METAR and TAF"', 'title="Tap for airport facts, raw METAR and TAF"')
sub('aviationweather.gov (KMEM, KNQA, KOLV, KAWM, KFYE, TAF) and Iowa Environmental Mesonet (2M8, M01 AWOS). Not for flight planning.', 'FAA airport data effective 24 Dec 2026, aviationweather.gov, Iowa Environmental Mesonet. Not for flight planning.')
sub('Live Memphis-area flights in 3D. Not for operational use.', 'Live flights at every paved public-use airport in Tennessee. Not for operational use.')
sub('Switch between KMEM, KNQA, 2M8, M01, KOLV, KAWM, KFYE or the whole area', 'Search all 74 airports by code, name or city, or see the whole state')
sub('<td>Look out from the control tower</td>', '<td>Look out from the control tower, or from beside the runway where there is none</td>')
sub('<td>Tap for the raw METAR and TAF</td>', '<td>Tap for runways, lighting, frequencies, and the raw METAR and TAF</td>')
sub('<tr><td>MEM: FAA status</td><td>Tap for ground stops and delays at Memphis</td></tr>', '<tr><td>FAA status</td><td>Tap for ground stops and delays at the airport</td></tr>')
sub('<tr><td>Weather</td><td>', '<tr><td>Airport data</td><td>FAA NASR (24 Dec 2026) and Digital Obstacle File · windsock, beacon and PAPI spots: <a href="https://gateway.x-plane.com" target="_blank" rel="noopener">X-Plane Scenery Gateway</a> (GPL) and OpenStreetMap. Some beacon and windsock spots are estimates, marked in the weather box</td></tr>\n    <tr><td>Weather</td><td>')
sub('Tap to switch between UTC and Memphis local time', 'Tap to switch between UTC and the airport’s local time')
s = s.replace('MEM Approach', 'Volunteer Skies')
# own saved settings (both sites share one address); shared files live at the site root
s = re.sub(r"'mem(Opts|OptsV|View|Clock|Apt|AptTip|Roads_v2_)'", r"'tn\1'", s)
s = s.replace("fetch('stars.json')", "fetch('/stars.json')").replace("fetch('constellations.json')", "fetch('/constellations.json')").replace("fetch('heights-", "fetch('/heights-")
n = len(re.findall(r"(?<![/\w])models/\$\{|(?<![/\w])models/'", s)); s = re.sub(r"(?<=[`'])models/", '/models/', s); print('model paths', n)
sub('<script src="https://cdn.jsdelivr.net/npm/cesium@1.123.0/Build/Cesium/Cesium.js"></script>', '<script src="/tn/airports.js?v=6"></script>\n<script src="https://cdn.jsdelivr.net/npm/cesium@1.123.0/Build/Cesium/Cesium.js"></script>')

# ---- airports, ground heights, feeds
cut('const KMEM = {lat:35.042411', 'const REAL = ', PART['AIRPORTS'])
cut('const GEOID = -29.6;', '// height samples from the 3D city', PART['GROUND'])
cut('function groundAt(lat, lon = -89.976679){', "const altToH", PART['GROUNDAT'])
# never measure our own lights and cars as if they were ground (the windsock's lamp made it climb a little at every check)
sub("function sampleExcl(){ return [", "function sampleExcl(){ return [lights, cars, ")
cut('const FEEDS = [', '];', PART['FEEDS'].strip(), True)
sub('for (const p of APT_LIST) if (inApt(a, p))', 'for (const p of NEAR) if (inApt(a, p))')
sub("const THRESH = APT_LIST.flatMap(p => p.rwys.flatMap(r => [r.a, r.b]));", '')
sub("for (const t of THRESH){", "for (const t of NEAR_THR){")
sub("a.fieldFt = nd < 6 ? np.elevFt : 300;", "a.fieldFt = np.elevFt;")
sub("const res = await Promise.allSettled(FEEDS.map(", "const forApt = APT.id, res = await Promise.allSettled(feedUrls().map(")
sub("  const swim = await swimP;\n", "  const swim = await swimP;\n  if (APT.id !== forApt) return;                 // switched airports while these were loading\n")
sub("const swimP = fetch('/api/swim', {cache:'no-store', signal:tmo(8000)}).then(r => r.ok ? r.json() : null).catch(() => null);",
    "// FAA surface radar and filed plans: our relay covers Memphis only\n  const swimP = !APT.all && distTo(APT.lat, APT.lon, AIRPORTS.KMEM) < 45 ? fetch('/api/swim', {cache:'no-store', signal:tmo(8000)}).then(r => r.ok ? r.json() : null).catch(() => null) : null;")
sub("const fe = KMEM.elevFt, onGround", "const fe = AIRPORTS.KMEM.elevFt, onGround")
sub("if (ok){ ingest([...best.values()]);", "if (ok){ ingest(APT.all ? [...best.values()].filter(nearTnField) : [...best.values()]);")
sub("Math.max(document.hidden ? 15000 : 0, fails ? Math.min(30000, 5000*fails) : CONFIG.POLL_MS)", "Math.max(document.hidden ? 15000 : 0, fails ? Math.min(30000, 5000*fails) : APT.all ? 10000 : CONFIG.POLL_MS)")
sub("POLL_MS:3000", "POLL_MS:4000")      # a little gentler: shares the same free feeds as MEM Approach

# ---- airport model and lighting
cut('const M_LAT = 111320, M_LON', 'const hEl = ', PART['PROJ'])
cut('const flashers = [], papis = [], reils = [];', '// Landmarks around Memphis', PART['LIGHTS'])
cut('// Taxiways, terminals, hangars and the tower location from OpenStreetMap', "  const taxiLines = TAXI_LINES = new TaxiPaint();", PART['OSM'])
sub("setTimeout(() => { taxiLines.build(", "setTimeout(() => { if (gen !== GEN) return; taxiLines.build(")
sub("setTimeout(() => { osmReady = true; snapLights(); }, 1500);", "setTimeout(() => { if (gen !== GEN) return; osmReady = true; snapLights(); }, 1500);")
cut("    if (t.aeroway === 'control_tower' ||", "    if (!el.geometry) continue;", "")
sub("if (t.aeroway === 'taxilane') continue;", "if (t.aeroway === 'taxilane' || ap.twyDark) continue;")
sub("lat = KMEM.lat + y/M_LAT, lon2 = KMEM.lon + x/M_LON, el2", "[lat, lon2] = toLL(x, y), el2")
sub("if (k%4 === 0) light(x,y,el2,COL.grn,2.2);", "if (ap.tcl && k%4 === 0) light(x,y,el2,COL.grn,2.2);")
sub("asynchronous:true}));\n}\nloadOsm();", "asynchronous:true}));\n}")
cut("  for (const seq of flashers){ const k", "  { const on = (t % 1) < 0.07;", PART['ANIM'])
sub("groundAt(35.04)+60)", "(h ?? groundAt(lat, lon)) + 60)")
sub("for (const [name,lat,lon] of LANDMARKS){", "for (const [name,lat,lon,h] of LANDMARKS){")
sub("// Landmarks around Memphis", "// Landmarks around the state")
# ---- heights
sub("bakedReady = Promise.all([", "bakedReady = APT.id !== 'KMEM' ? Promise.resolve() : Promise.all([")
sub("function loadBaked(){\n", "function loadBaked(){\n  if (APT.id !== 'KMEM') return Promise.resolve();\n")
sub("loadBaked();\nasync function snapLights(){", "async function snapLights(){")
sub("  snapping = true; await loadBaked();\n", "  snapping = true; const gen = GEN; await loadBaked();\n  for (const b of beacons) if (b.g == null) beaconGround(b);\n")
sub("if (!p._ll || p._snapped) continue;", "if (!p._ll || p._snapped || p._far) continue;")
sub("    else if (!BAKED.size || APT.id !== 'KMEM') all.push(p); }", "    else all.push(p); }")
sub("    if (!loaderShown) await viewIdle();\n", "    if (!loaderShown) await viewIdle();\n    if (gen !== GEN) break;\n")
sub("  snapPavement();\n  snapping = false;", "  snapping = false;\n  if (gen !== GEN) return snapLights();            // switched airports meanwhile: start on the new one\n  snapPavement();")
sub("  for (const r of AIRPORTS.KMEM.rwys) for (const [t, o] of [[r.a, r.b], [r.b, r.a]]){\n    const hdg = brgTo(t.lat, t.lon, o);                                // landing", "  for (const r of (a.near || APT).rwys) for (const [t, o] of [[r.a, r.b], [r.b, r.a]]){\n    const hdg = brgTo(t.lat, t.lon, o);                                // landing")
sub("|| !REAL || !CONFIG.GOOGLE_KEY) return; paving = true;\n", "|| !REAL || !CONFIG.GOOGLE_KEY) return; paving = true; const gen = GEN;\n")
sub("    else if (!BAKED.size) nodes.push(q); }", "    else if (!BAKED.size || APT.id !== 'KMEM') nodes.push(q); }")
sub("  for (let i = 0; i < nodes.length; i += 150){\n    await viewIdle();\n", "  for (let i = 0; i < nodes.length; i += 150){\n    await viewIdle(); if (gen !== GEN) break;\n")
sub("  paving = false;\n}", "  paving = false; if (gen !== GEN) snapPavement();\n}")
sub("else if (!BAKED.size) verts.push(p); }", "else if (!BAKED.size || APT.id !== 'KMEM') verts.push(p); }")
# taxiway lights evenly spaced along the whole taxiway (they used to restart, and bunch up, at every bend)
sub("      let carry = 0;\n", "      let carry = 0, kk = 0;\n"); sub("const k = Math.round((s-carry)/15);", "const k = kk++;")
# ---- approach paths
cut("const GP_DEG = 3, GP_TCH", "// Which runway end an arrival is lined up with", PART['GP'])
sub("OPT.app && APT.id === 'KMEM' && !V2D.on", "OPT.app && !APT.all && !V2D.on"); sub("OPT.app && APT.id === 'KMEM' && gpFor", "OPT.app && !APT.all && gpFor")
sub("glidepath down to each Memphis runway", "(or published) glidepath down to each runway with a PAPI, VASI or glideslope")
sub("Approach paths (3° glidepaths)", "Approach paths (published glidepaths)")
# ---- taxi estimates: airline airports only, where there are mapped gates and good receiver coverage
sub("const RAMPS = {FDX:{lat:35.0600, lon:-89.9640, r:900}, CARGO:{lat:35.0350, lon:-89.9605, r:700}};", "const RAMPS = {KMEM:[{lat:35.0600, lon:-89.9640, r:900}, {lat:35.0350, lon:-89.9605, r:700}]};   // main cargo ramps at Memphis")
sub("  const fedex = op === 'FDX' || FEEDER.test(a.cs);\n  const cargo = fedex || ", "  const main = op === 'FDX' || FEEDER.test(a.cs);\n  const cargo = RAMPS[APT.id] && (main || ")
sub("|CLX)$/.test(op);", "|CLX)$/.test(op));")
sub("const ramp = fedex ? RAMPS.FDX : RAMPS.CARGO;", "const ramp = RAMPS[APT.id][main ? 0 : 1];")
sub("ref:fedex ? 'FedEx ramp' : 'cargo ramp'", "ref:'cargo ramp'")
sub("a.near && a.near.id === 'KMEM'){", "a.near && a.near.id === APT.id && APT.big){")
sub("if (landing && a.near && a.near.id === 'KMEM') startTaxi(a, now);", "if (landing && a.near && a.near.id === APT.id && APT.big) startTaxi(a, now);")
# ---- FedEx hub tracker and filter: not in this version
sub("filters = {fdx:false, arr", "filters = {arr"); sub("const isFdx = a => /^FDX/.test(a.cs);\n", "")
sub("  if (filters.fdx && !isFdx(a)) return false;\n", "")
cut("/* ===================== FEDEX HUB", "/* ===================== FLIGHT DETAILS PANEL", "")
sub("  if (r.apt === 'KMEM' && /^FDX\\d/.test(a.cs)) hubLog(kind, a.cs);\n", "")
sub(" if (key === 'fdx') renderHub();", ""); sub("tog('fFdx','fdx'); ", "")
# ---- routes
cut("const APT_CITY = {", "};", "const APT_CITY = Object.fromEntries(APT_LIST.map(p => [p.id, p.city]));", True)
sub("filter(x => x !== 'KMEM')", "filter(x => x !== APT.id)")
# Only trust filed plans, or a looked-up route that fits where the plane is really flying. The free route list is often stale, so anything
# else is shown as unknown instead of guessed.
sub("return r ? {icao:r.txt.replace(/ → /g,'-'), cities:'', tag:'UNVERIFIED'} : null;", "return null;")
sub("  if (!here) return {icao:r.icao, cities:r.cities, tag:'UNVERIFIED'};", "  if (!here) return null;")
sub("    if (!r.dp) return {icao:r.icao, cities:r.cities, tag:'UNVERIFIED'};", "    if (!r.dp) return unknown;")
sub("    return {icao:r.icao, cities:r.cities, tag: dist > 6 ? 'LIKELY' : 'UNVERIFIED'};", "    return dist > 15 ? {icao:r.icao, cities:r.cities, tag:'LIKELY'} : unknown;")
cut("    if (!r.dp || !(dist > 25 && posBrg", "  }\n", "    return unknown;\n")
sub("  return {icao:r.icao, cities:r.cities, tag: dist > 25 ? 'LIKELY' : 'UNVERIFIED'};", "  return r.op && dist > 25 ? {icao:r.icao, cities:r.cities, tag:'LIKELY'} : unknown;")
sub("const lv = a.livery || {}, r = routes.get(a.cs) || {}, lg = legFor(a);", "const lv = a.livery || {}, lg = legFor(a), r = lg && lg.tag !== 'ROUTE UNKNOWN' && routes.get(a.cs) || {};")
sub("    const r = selected && routes.get(selected.cs);\n", "    const lg2 = selected && legFor(selected), r = lg2 && lg2.tag !== 'ROUTE UNKNOWN' && routes.get(selected.cs);\n")
# which airport a plane belongs to: its filed plan decides; a looked-up route never does
sub("  if (r && ap.iata && new RegExp('\\\\b'+ap.iata+'\\\\b').test(r.txt)) return true;   // route database can be stale: otherwise judge by position\n", "  if (r && r.filed && !(a.ground && d < 1.5)){ const [o, e] = r.icao.split('-'); return o === ap.id || e === ap.id; }   // otherwise judge by position\n")
sub("${location.origin}/#${APT", "${location.origin}/tn/#${APT")
sub("function view2d(){", PART['FIT'].strip() + "\nfunction view2d(){")
sub("let pollT = 0, polling = false;", PART['PLANS'].strip() + "\nlet pollT = 0, polling = false;")
# ---- FAA status
cut("  // Memphis Intl only, whichever airport is picked\n", "  const box = $('nas');", "")
sub("  const box = $('nas');\n", "  const box = $('nas'), F = APT.all ? 'TN' : APT.faa, mineOf = x => APT.all ? TN_FAA.has(x.a.toUpperCase()) : x.a.toUpperCase() === F;\n")
sub("'FAA status for MEM unavailable right now' : 'Checking FAA status for MEM…'", "`FAA status for ${F} unavailable right now` : `Checking FAA status for ${F}…`")
sub("NAS.data.list.filter(x => x.a.toUpperCase() === 'MEM')", "NAS.data.list.filter(mineOf)")
sub("`<b>MEM: ${esc(NAS_KIND[mine[0].k])}</b>", "`<b>${esc(mine[0].a)}: ${esc(NAS_KIND[mine[0].k])}</b>")
sub("'<b>MEM: no FAA delays</b>'", "`<b>${F}: no FAA delays</b>`")
sub("mine.map(x => `<b>${esc(NAS_KIND[x.k])}</b>", "mine.map(x => `<b>${esc(x.a)} ${esc(NAS_KIND[x.k])}</b>")
sub("reported for Memphis Intl.</div>`", "reported for ${APT.all ? 'Tennessee airports' : esc(APT.name)}.</div>`")
# ---- details panel, list, count
sub("'Memphis Ground / Tower' : (a.altFt < 17000 && a.dist < 45) ? 'Memphis Approach (TRACON)' : 'Memphis Center (ZME)'", "esc(atcGround(a)) : esc(atcAir(a))")
sub("APT.all ? 'Memphis area' : APT.id} flights`", "APT.all ? 'Tennessee' : APT.id} flights`")
sub("`No ${APT.all ? 'Memphis area' : APT.name} arrivals or departures right now. ${ac.size} aircraft are in the area.${APT.id==='KMEM' ? \" FedEx's overnight push usually starts around 10:30 PM.\" : ''}`", "`No ${APT.all ? 'Tennessee' : APT.name} arrivals or departures right now. ${ac.size} aircraft are in the area.`")
sub("nm of KMEM`", "nm of ${APT.id}`"); sub("APT.all ? 'Memphis area' : APT.id} arrivals", "APT.all ? 'Tennessee' : APT.id} arrivals")
sub("APT.all ? 'AREA' : APT.id} FLIGHTS", "APT.all ? 'TENNESSEE' : APT.id} FLIGHTS")
sub("APT.all || r.apt !== 'KMEM' ? ' at ' + r.apt : ''", "APT.all ? ' at ' + r.apt : ''")
# ---- towers
cut("let towerTop = null; // measured", "function fieldView(ap){", "")
sub("  if (mode === 'tower' && CONFIG.GOOGLE_KEY && towerTop == null) measureTower();\n", "")
cut("  if (CONFIG.GOOGLE_KEY && towerTop == null) measureTower()", "\n", "", True)
sub("step = 3, R = 60, pts", "step = 3, R = t.ft && APT.id !== 'KNQA' ? 30 : 60, pts")
sub("t.top != null ? t.top + 2 : (t.g ?? groundAt(t.lat, t.lon)) + 28)", "t.top != null ? t.top + 2 : (t.g ?? groundAt(t.lat, t.lon)) + Math.max(20, (t.ft || 100)*FT - 2))")
cut("  if (!APT.big && !APT.all){ const v = fieldView(APT);", "};", "  const v = fieldView(APT.all ? AIRPORTS.KBNA : APT); return Cesium.Cartesian3.fromDegrees(v.lon, v.lat, v.h);\n")
sub("if (APT.big || APT.all){   // eye at the cab window", "const TOWER = APT.twr && (APT.twr.at || APT.twr);\n    if (TOWER){   // eye at the cab window")
sub("off = 16;\n", "off = APT.id === 'KMEM' ? 16 : 7;\n"); sub("c.height - 4);\n    }", "c.height - (APT.id === 'KMEM' ? 4 : 2));\n    }")
sub("const lk = APT.twr ? brgTo(", "const lk = APT.id === 'KMEM' ? 180 : APT.twr ? brgTo("); sub("(!APT.big && !APT.all) ? fieldView(APT).look : 180;", "fieldView(APT.all ? AIRPORTS.KBNA : APT).look;")
# ---- camera framing
sub("const c = APT.all ? KMEM : APT.big ? KMEM : rwyMid(APT), cg", "const c = APT.big || APT.all ? HOME : rwyMid(APT), cg")
cut("  if (APT.all) return cam.flyTo(", "  const m = rwyMid(APT);\n  cam.flyTo", PART['OVERVIEW'])
sub("const c = APT.all ? {lat:35.20, lon:-89.95} : APT.big ? KMEM : rwyMid(APT);", "const c = APT.big ? HOME : rwyMid(APT);")
sub("    if (ME.on || selected || towerLook || loaderShown", "    if (APT.all || ME.on || selected || towerLook || loaderShown")
sub("APT.all ? 60000 : APT.big ? 9000 : 3800", "APT.big ? 9000 : 3800")
sub("{c:[-89.82, 35.16], z:9.6}", "(() => { const v = stateFit(); return {c:[v.lon, 35.75], z:Math.log2(innerWidth*360/(512*v.deg))}; })()"); 
sub("const c = ap.all ? {lat:35.20, lon:-89.95} : ap.big ? KMEM : rwyMid(ap);", "const c = ap.all ? {lat:35.8, lon:-86.1} : ap.big ? ap : rwyMid(ap);")
sub("ap.all ? 0.22 : ap.big", "ap.all ? 2.2 : ap.big")
sub("$('ldImg').src = (ap.id === 'KMEM' && !ap.all) ? 'loading-kmem.jpg' : overheadUrl(ap); $('ldName').textContent = ap.all ? 'Memphis area' : ap.id;", "$('ldImg').src = ap.id === 'KMEM' ? '/loading-kmem.jpg' : overheadUrl(ap); $('ldName').textContent = ap.all ? 'Tennessee' : ap.id;")
sub("ap.all ? 'KMEM · KNQA · 2M8 · M01 · KOLV · KAWM · KFYE' : ap.name", "ap.all ? '74 airports' : ap.name"); sub("APT.all ? 'Memphis area' : APT.name} · ${step}…", "APT.all ? 'Tennessee' : APT.name} · ${step}…")
sub("You're about ${Math.round(nm*1.151)} miles from Memphis", "You're about ${Math.round(nm*1.151)} miles from ${APT.all ? 'Nashville' : APT.name}")
# 2D map: airport names open that airport
sub("ae.className = 'apl'; ae.textContent = p.id;", "ae.className = 'apl'; ae.textContent = p.id; ae.title = p.name; ae.onclick = e => { e.stopPropagation(); setApt(p.id); };")
sub("#map2d.zlo .rw{display:none}", ".apl{pointer-events:auto!important;cursor:pointer}#map2d.zlo .rw{display:none}")
sub("    // runway end numbers and airport names\n", "    border2d();\n    // runway end numbers and airport names\n")
sub("<tr><td>Map data</td><td>", "<tr><td>State and division lines</td><td>US Census Bureau</td></tr>\n    <tr><td>Map data</td><td>")
# ---- clock
cut("const LOCAL_FMT = new Intl", "\n", "const LOCAL_FMTS = Object.fromEntries([['C','America/Chicago'],['E','America/New_York']].map(([k, timeZone]) => [k, new Intl.DateTimeFormat('en-US', {timeZone, hour:'2-digit', minute:'2-digit', second:'2-digit', hourCycle:'h23', timeZoneName:'short'})]));", False)
sub("LOCAL_FMT.formatToParts(d)", "LOCAL_FMTS[APT.tz || 'C'].formatToParts(d)")
# ---- weather
cut("// KMEM/KNQA/KOLV/KAWM/KFYE from aviationweather.gov;", "const wxCache = {};", PART['WXSRC'])
cut("async function getMetar(id){", "async function getTaf(id){", PART['METAR'])
sub("const box = $('wx'), id = APT.all ? 'KMEM' : APT.id, tok = ++wxTok;", "const box = $('wx'), id = APT.id, tok = ++wxTok;\n  if (APT.all){ box.hidden = true; applyWeather({clouds:[]}, 'KBNA'); return; }   // no single report speaks for the whole state\n  $('apInfo').textContent = airportFacts(APT);")
sub("if (!raw){ box.hidden = true; return; }", "if (!raw) throw new Error('no report');")
sub("`${stn} (nearest, ${id} AWOS offline)`", "`${stn} (nearest report${APT.awos ? `, ${id} ${APT.awos.split('-')[0]} offline` : ''})`")
sub("/ AUTO /.test(raw) && WX_SRC[id] === 'iem'", "APT.awos && /^AWOS/.test(APT.awos)")
sub("const tafId = TAF_STATIONS.includes(id) ? id : 'KMEM';", "const tafId = nearestTaf(APT);")
sub("  }catch(e){ if (tok === wxTok) box.hidden = true; }\n}\n{ const box = $('wx');", "  }catch(e){ if (tok === wxTok){                  // no report at all: still show the airport facts, under a clear sky\n    $('wxTop').textContent = id + ' · weather unavailable right now'; $('wxRaw').textContent = $('wxTaf').textContent = ''; applyWeather({clouds:[]}, id); box.hidden = false; } }\n}\n{ const box = $('wx');")
# ---- night city lights (only seen when Google's 3D scenery can't load): about 500 m a pixel, so blurred blobs up close. Fade them out below 120 km.
sub("  night.dayAlpha = 0; night.nightAlpha = 0.85; night.brightness = 1.6;\n", "  night.dayAlpha = 0; night.brightness = 1.6;\n  const fade = () => { const h = viewer.camera.positionCartographic.height, k = Math.max(0, Math.min(1, (h - 120000)/130000)); night.nightAlpha = 0.85*k; night.show = k > 0; };\n  scene.preRender.addEventListener(fade); fade();\n  scene.globe.baseColor = Cesium.Color.fromCssColorString('#06080f');   // dark ground under the dimmed photo (Cesium's default is bright blue)\n")
# ---- options that start off: approach paths, airport vehicles, points of interest (v3 also turns them off once for browsers with saved settings)
sub("vehicles:true, cars:true, wx:false, lights:true, app:true, poi:true,", "vehicles:false, cars:true, wx:false, lights:true, app:false, poi:false,")
sub("// v2: weather effects now start off, including for visitors whose earlier settings were saved with them on\n", "// v2: weather effects start off; v3: approach paths, airport vehicles and points of interest too. Applied once to settings saved before then\n")
sub("try{ if (localStorage.getItem('tnOptsV') !== '2'){ OPT.wx = false; localStorage.setItem('tnOptsV', '2'); } }catch(e){}", "try{ const v = localStorage.getItem('tnOptsV'); if (v !== '3'){ if (v !== '2') OPT.wx = false; OPT.app = OPT.vehicles = OPT.poi = false; localStorage.setItem('tnOpts', JSON.stringify(OPT)); localStorage.setItem('tnOptsV', '3'); } }catch(e){}")
# ---- no Google scenery: shape the plain map so lights, cars and planes sit on it
sub("  }).catch(e => console.warn('Google 3D tiles unavailable', e));", "  }).catch(e => { console.warn('Google 3D tiles unavailable', e); useBackupGround(); });")
sub("  for (let w = 0; w < 40 && !tilesReady; w++) await new Promise(r => setTimeout(r, 1000));\n  await loadBaked();", "  for (let w = 0; w < 40 && !tilesReady && !backupGround; w++) await new Promise(r => setTimeout(r, 1000));\n  if (backupGround) return;\n  await loadBaked();")
# ---- windsocks
cut("const WS_KNOWN = {", "const WS_WIND = {};", "const WS_FIX = [];\n")
cut("function wsSpots(ap){", "const WS = [];", "const wsSpots = ap => ap.ws || [];\n")
sub("  for (const ap of APT_LIST) for (const [lat, lon] of wsSpots(ap)){\n    const H", "  for (const w of WS){ for (const p of [w.pole, w.sock]) scene.primitives.remove(p); if (w.lamp) lights.remove(w.lamp); }\n  WS.length = 0; WSG.pos = null;\n  for (const ap of APT.all ? [] : [APT]) for (const [lat, lon] of wsSpots(ap)){\n    const H")
sub("    wsPlace(w); WS.push(w);\n", "    if (ap.wsLit){ w.lamp = lights.add({color:COL.edge, pixelSize:3, scaleByDistance:LSCALE, translucencyByDistance:LFADE}); w.lamp._ll = [lat, lon]; w.lamp._snapped = true; }\n    wsPlace(w); WS.push(w);\n")
sub("  w.pole.modelMatrix = w.enuPole;\n", "  w.pole.modelMatrix = w.enuPole;\n  if (w.lamp) w.lamp.position = Cesium.Cartesian3.fromDegrees(w.lon, w.lat, w.g + w.H + 0.5);\n")
sub("WS_WIND[WS_WIND_SRC[w.id]] ||", "WS_WIND[w.id] ||")
sub("if (WS_KNOWN[w.id] || clear(w.lat, w.lon)) continue;", "if (APT.wsSrc !== 'estimate' || clear(w.lat, w.lon)) continue;")
sub("const WSG = {pos:null, n:0};\n", "")
sub("const WS = [];\n", "const WS = [], WSG = {pos:null, n:0};\n")
cut("let wsWindAt = 0;", "try{ buildWindsocks(); }", PART['WIND'])
sub("// each runway end about 1,000 ft in from the threshold and 400 ft off the left side (one midfield sock at the small fields).\n", "")
cut("// that, with flutter in gusts. Positions:", "const WS_FIX", "// that, with flutter in gusts. Positions come with the airport data (airports.js); wsSrc says how each was found.\n")
# ---- runway used: compare against the landing threshold's airport only
sub("for (const ap of APT_LIST){ if (aptId && ap.id !== aptId) continue;", "for (const ap of aptId ? [AIRPORTS[aptId]].filter(Boolean) : NEAR){")
sub("      res.forEach((c, k) => { const q = chunk[k];\n", "      if (gen !== GEN) break;\n      res.forEach((c, k) => { const q = chunk[k];\n")
sub("  if (a) select(a);\n}, Cesium.ScreenSpaceEventType.LEFT_CLICK", "  if (a) select(a);\n  else if (p && p.id && /^apt:/.test(p.id.id || '')) setApt(p.id.id.slice(4));\n}, Cesium.ScreenSpaceEventType.LEFT_CLICK")
# ---- roads
sub("const key = ap.all ? 'KMEM' : ap.id; if (roadsFor === key) return; roadsFor = key;\n  cars.removeAll(); carList = []; roads = [];", "const key = ap.id; if (roadsFor === key) return; roadsFor = key;\n  cars.removeAll(); carList = []; roads = [];\n  if (ap.all){ loadStep('roads'); return; }")
sub("r = key === 'KMEM' ? 0.07 : 0.035;", "r = ap.big ? 0.07 : 0.035;")
# these airports have hills around them: measure the real ground under every road (Memphis comes pre-measured), and keep a road's cars
# hidden until it is done, so they never float at the airport's elevation
sub("    const pts = g.map(p => ({lat:p.lat, lon:p.lon, h:groundAt(p.lat,p.lon)}));", """    const pts = [];
    g.forEach((p, i) => { const q = g[i-1], n = q && ap.id !== 'KMEM' ? Math.ceil(mDist(q, p)/120) : 1;     // long straight stretches follow the hills too
      for (let k = q ? 1 : n; k <= n; k++){ const f = k/n, lat = q ? q.lat + (p.lat - q.lat)*f : p.lat, lon = q ? q.lon + (p.lon - q.lon)*f : p.lon; pts.push({lat, lon, h:groundAt(lat, lon)}); } });""")
cut("async function snapRoads(){", "const carTmp = ", PART['SNAPROADS'])
sub("    if (!c.on) continue;\n    const rd = c.rd;", "    if (!c.on || !c.rd.ok) continue;\n    const rd = c.rd;")
sub("c.on = on; c.p.show = on; }", "c.on = on; c.p.show = on && !!rd.ok; }")
# ---- switching airports
cut("function setApt(id, fly=true){", "/* ===================== COMPASS", PART['SETAPT'])
# every remaining use of the old Memphis origin is the picked airport
s = re.sub(r"(?<![\w.'#])KMEM(?=[\s.,);:?\]])(?!:)", 'HOME', s)
s = s.replace('AIRPORTS.KMEM.rwys', 'AIRPORTS.KMEM.rwys')
# ---- pavement heights: measured ahead of time at every taxiway and gate (data/pave.json, built by tools/tn/pave.py), so taxiing and
# parked planes sit on the pavement right away. Memphis keeps its own denser tables while it is the open airport.
sub("function paveHeight(lat, lon){\n  if (!PAVE.size) return null;\n", PART['PAVE'] + "function paveHeight(lat, lon){\n  if (!PAVE.size) return pavedAt(lat, lon);\n")
sub("  if (paving || PAVE.size ||", "  if (APT.id !== 'KMEM') return;                   // the rest come from data/pave.json\n  if (paving || PAVE.size ||")
sub("    else all.push(p); }", "    else { const g = pavedAt(p._ll[0], p._ll[1]); if (g != null) p.position = Cesium.Cartesian3.fromDegrees(p._ll[1], p._ll[0], g + 0.6); all.push(p); } }")
# ---- gates: the mapped gate points are on the terminal wall, so an estimated arrival stops short of it, nose in, instead of inside the building
sub("function startTaxi(a, now){\n", PART['STAND'] + "function startTaxi(a, now){\n")
sub("  const n1 = nearestNode(g, 500); if (!n0 || !n1) return false;\n  const path = route(n0, n1); if (!path || path.length < 2) return false;\n",
    "  if (!n0) return false;\n  let st = null, path = null;\n  if (g.kind === 'gate') for (const x of standsFor(g, (a.scale || 1)*40)){ path = route(n0, x.node); if (path && path.length > 1){ st = x; break; } path = null; }\n  if (!path){ const n1 = nearestNode(g, 500); path = n1 && route(n0, n1); }\n  if (!path || path.length < 2) return false;\n  if (st && path.length > 2 && path[path.length-2] === st.far) path.pop();   // came in along that taxilane: turn off before its end\n")
sub("  const pts = [p0, ...path, {lat:g.lat, lon:g.lon}];", "  const pts = [p0, ...path, ...(st ? st.end : [{lat:g.lat, lon:g.lon}])];")
# ---- windsocks stand on their measured ground (wsh) and are never re-measured: the old live check could hit the sock's own lamp and lift it
# a little more each time. Only the few estimated spots that get nudged off pavement are measured, once, with the lamp out of the way.
sub("WS.flatMap(x => [x.pole, x.sock])", "WS.flatMap(x => [x.pole, x.sock, x.lamp])")
sub("for (const ap of APT.all ? [] : [APT]) for (const [lat, lon] of wsSpots(ap)){", "for (const ap of APT.all ? [] : [APT]) for (const [k, [lat, lon]] of wsSpots(ap).entries()){")
sub("len, lat, lon, g:groundAt(lat, lon), ph:", "len, lat, lon, g:!backupGround && ap.wsh ? ap.wsh[k] : groundAt(lat, lon), set:!!ap.wsh, ph:")
sub("    w.lat = best[0]; w.lon = best[1]; w.g = groundAt(w.lat, w.lon);", "    w.lat = best[0]; w.lon = best[1]; w.g = groundAt(w.lat, w.lon); w.set = false;")
sub("  const near = WS.filter(w => distTo(", "  if (backupGround || !tilesReady) return;\n  const near = WS.filter(w => !w.set && distTo(")
sub("if (c && c.height != null && Math.abs(c.height - w.g) < 60){ w.g = c.height;", "if (c && c.height != null && Math.abs(c.height - groundAt(w.lat, w.lon)) < 15){ w.g = c.height; w.set = true;")
# ---- Airport Info card: a button beside the airport name opens a plain-language card, styled like the plane card
i = s.index('#det{position:fixed'); j = s.index('@media (max-width:820px){#det{display:none!important}}')
s = s[:i] + s[i:j].replace('#det', ':is(#det,#ainf)') + s[j:]
sub('@media (max-width:820px){#det{display:none!important}}', '@media (max-width:820px){#det{display:none!important}}\n' + PART['INFOCSS'].strip())
sub('<button id="apt" aria-haspopup="dialog" aria-label="Choose an airport">KMEM</button>', '<button id="apt" aria-haspopup="dialog" aria-label="Choose an airport">KMEM</button>\n    <button id="bInfo" aria-expanded="false" aria-controls="ainf">Airport Info</button>')
sub('<aside id="det" hidden aria-label="Flight details"></aside>', '<aside id="det" hidden aria-label="Flight details"></aside>\n<aside id="ainf" hidden aria-label="Airport information"></aside>')
sub("    applyWeather(o, id);\n", "    applyWeather(o, id); WXS.cur = {id, o, stn:(/^(?:METAR |SPECI )?([A-Z0-9]{3,4}) /.exec(raw) || [])[1]}; infoDraw();\n")
sub("  if (V2D.on) V2D.follow = true;\n  towerZoom = 1;\n", "  if (V2D.on) V2D.follow = true;\n  infoClose(); towerZoom = 1;\n")
cut("/* ===================== COMPASS", "\n", PART['INFO'] + "/* ===================== COMPASS ===================== */")
# ---- logo: Tennessee tri-star with a jet drawing the ring (tools/tn/logo.svg); own mask ids, as the load screen's copy gets hidden
LOGO = (ROOT/'tools/tn/logo.svg').read_text().replace(' xmlns="http://www.w3.org/2000/svg"', ' aria-hidden="true"')
def logo(i): return re.sub(r'(id="|url\(#)m\w+', lambda m: m[1] + i, LOGO)
cut('<svg viewBox="0 0 200 200"', '</svg>', logo('lgA'), True)
cut('<svg viewBox="0 0 34 22"', '</svg>', logo('lgB'), True)
sub('#brand svg{width:34px;height:22px}', '#brand svg{width:34px;height:34px;flex:none}')
sub('#loader .logo .wm span{color:var(--amb)}', '#loader .logo .wm span{color:#ff5c68}')
sub('href="/apple-touch-icon.png"', 'href="/tn/apple-touch-icon.png"')
sub('sizes="192x192" href="/icon-192.png"', 'sizes="192x192" href="/tn/icon-192.png"')
(ROOT/'tn').mkdir(exist_ok=True)
(ROOT/'tn/index.html').write_text(s)
left = [(i+1, l.strip()[:170]) for i, l in enumerate(s.split('\n')) if re.search(r'Memphis|KMEM|FedEx|hub', l) and not l.strip().startswith('//')]
for x in left: print(*x)
