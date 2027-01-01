#!/usr/bin/env python3
"""Turns the finished Volunteer Skies page (tn/index.html) into Bama Skies (al/index.html). Run tools/tn/port.py first if MEM Approach changed.
Every change is an exact-match replacement that fails loudly if the Tennessee page has changed underneath it:  python3 tools/al/port.py"""
import re, pathlib, json
ROOT = pathlib.Path(__file__).resolve().parents[2]
s = (ROOT/'tn/index.html').read_text()
t = (ROOT/'al/airports.js').read_text(); N = len(json.loads(t[t.index('= [')+2:t.rindex(']')+1]))
def sub(a, b, n=1):
    global s
    c = s.count(a); assert c == n if n else c, f'expected {n}, found {c}: {a[:110]!r}'
    s = s.replace(a, b)
def cut(a, b, r, incl=False):
    global s
    assert s.count(a) == 1, f'{s.count(a)}: {a[:90]!r}'
    i = s.index(a); j = s.index(b, i + len(a)); j += len(b) if incl else 0
    s = s[:i] + r + s[j:]
# ---- logo
LOGO = (ROOT/'tools/al/logo.svg').read_text().replace(' xmlns="http://www.w3.org/2000/svg"', ' aria-hidden="true"')
for old, new in (('lgA', 'alA'), ('lgB', 'alB')):
    k = s.index(f'<mask id="{old}">'); i = s.rindex('<svg', 0, k); j = s.index('</svg>', k) + 6
    s = s[:i] + LOGO.replace('"mal"', f'"{new}"').replace('#mal', '#' + new).replace('"cd"', f'"{new}c"').replace('#cd', '#' + new + 'c') + s[j:]
# ---- state facts
cut("const AREA = {id:'ALL'", '\n', "const AREA = {id:'ALL', faa:'AL', name:'All Alabama', lat:32.65, lon:-86.80, elevFt:400, gd:-30.3, tz:'C', rwys:[], ws:[], all:true};")
cut('const LANDMARKS = [', '];', """const LANDMARKS = [
  ['Space & Rocket Center',34.7114,-86.6542],['Wilson Dam',34.8008,-87.6258],['Guntersville Dam',34.4211,-86.3931],['Little River Canyon',34.4406,-85.5956],['Noccalula Falls',34.0415,-86.0213],
  ['Vulcan',33.4917,-86.7955],['Sloss Furnaces',33.5207,-86.7913],['Protective Stadium',33.5278,-86.8092],['Barber Motorsports Park',33.5325,-86.6189],['Talladega Superspeedway',33.5661,-86.0700],
  ['Cheaha Mountain (2,407 ft)',33.4855,-85.8087,730],['Bryant-Denny Stadium',33.2083,-87.5503],['Moundville',33.0047,-87.6311],['Jordan-Hare Stadium',32.6022,-85.4892],
  ['Tuskegee Airmen Site',32.4592,-85.6800],['Edmund Pettus Bridge',32.4056,-87.0186],['State Capitol',32.3778,-86.3006],['Army Aviation Museum',31.3242,-85.7131],
  ['USS Alabama',30.6818,-88.0145],['RSA Battle House Tower',30.6931,-88.0397],['Bellingrath Gardens',30.4303,-88.1406],['Fort Morgan',30.2281,-88.0231],['Gulf State Park',30.2603,-87.6633]
];""", True)
sub('Points of interest (Graceland, Neyland…)', 'Points of interest (Vulcan, USS Alabama…)')
cut('const TAFS = [', '\n', "const TAFS = ['KAUO','KBHM','KDHN','KEET','KHSV','KJKA','KMGM','KMOB','KMSL','KTCL'];")
sub('bbox=34.5,-90.6,37.0,-81.4', 'bbox=29.9,-88.8,35.4,-84.6'); sub('network=TN_ASOS', 'network=AL_ASOS')
# ---- FAA feeds: no ground radar here; filed plans for Alabama, then whatever the other two snapshots have
cut('  // FAA surface radar and filed plans: our relay covers Memphis only\n', '\n  const ', '  const swimP = null;                              // FAA surface radar: Memphis only')
sub("for (const u of ['/api/swim?area=tn', '/api/swim'])", "for (const u of ['/api/swim?area=al', '/api/swim?area=tn', '/api/swim'])")
cut('const RAMPS = {', '\n', 'const RAMPS = {};')
# ---- framing: Alabama is taller than it is wide, so fit its height (30.14 to 35.01 N) as well as its width, clear of the flight list
sub("const v = stateFit(), wide = innerWidth >= innerHeight ? 1 : innerWidth/innerHeight;     // the whole state beside the flight list, tilted a little\n    const h = v.deg*90.3e3/(1.155*wide)*Math.sin(60*D2R); return cam.flyTo({destination:Cesium.Cartesian3.fromDegrees(v.lon, 35.75 - h/111320*Math.tan(30*D2R), h), orientation:{heading:0, pitch:-60*D2R, roll:0}, duration:1.8}); }",
    "const v = stateFit(); return cam.flyTo({destination:Cesium.Cartesian3.fromDegrees(v.lon, v.camLat, v.h), orientation:{heading:0, pitch:-v.p*D2R, roll:0}, duration:1.8}); }")
cut('// How many degrees of longitude the window must span', 'async function ensureMap(){', """// Where to put the camera (3D) and the map (2D) so all of Alabama fits beside the flight list (on phones: above it)
function stateFit(){
  const S = 30.10, N = 35.05, W = -88.50, E = -84.85, w = innerWidth, hh = innerHeight, pn = $('panel'), open = !pn.classList.contains('hide'), side = w > 820;
  const f = side && open ? Math.min(0.45, (pn.offsetWidth + 20)/w) : 0, b = (side ? 90 : open ? hh*0.31 + 88 : 150)/hh, tp = 70/hh;   // share of the window covered: right, bottom, top
  const big = Math.tan(30*D2R), ty = w >= hh ? big*hh/w : big, tx = w >= hh ? big : big*w/hh, p = 72;          // Cesium's 60 degree view is across the longer side
  const at = y => { const a = p*D2R + Math.atan(ty*y); return Math.cos(a)/Math.sin(a); };                      // ground distance ahead per meter of height, at screen height y (-1 top, 1 bottom)
  const far = at(-(1 - 2*tp)), near = at(1 - 2*b), hV = (N - S)*111000*1.04/(far - near);
  const kx = 111320*Math.cos(32.6*D2R), hW = (E - W)*kx*1.08/(2*tx*(1 - f))*Math.sin(p*D2R)*1.06, h = Math.max(hV, hW);
  const mid = h*(far + near)/2, deg = 2*tx*h/Math.sin(p*D2R)/kx, lon = (W + E)/2 + deg*f/2;
  const my = la => Math.log(Math.tan(Math.PI/4 + la*D2R/2))/(2*Math.PI), z = Math.min(Math.log2(hh*(1 - b - tp)/(512*(my(N) - my(S))*1.04)), Math.log2(w*(1 - f)*360/(512*(E - W)*1.1)));
  const px = 512*2**z, yc = (my(N) + my(S))/2 - hh*(b - tp)/2/px, lat2 = (2*Math.atan(Math.exp(yc*2*Math.PI)) - Math.PI/2)/D2R;
  return {p, h, lon, camLat:(N + S)/2 - mid/111000, c:[(W + E)/2 + w*f/2/px*360, lat2], z};
}
function view2d(){ return APT.all ? stateFit() : {c:[APT.lon, APT.lat], z:APT.big ? 13.1 : 14.3}; }
""")
sub("/^K(MEM|BNA)$/.test(APT.id)", "/^K(BHM|HSV)$/.test(APT.id)")
sub("{lat:35.8, lon:-86.1}", "{lat:32.6, lon:-86.7}"); sub("ap.all ? 2.2 : ap.big", "ap.all ? 2.7 : ap.big")
s = s.replace('AIRPORTS.KBNA', 'AIRPORTS.KBHM'); sub("applyWeather({clouds:[]}, 'KBNA')", "applyWeather({clouds:[]}, 'KBHM')"); sub("APT.all ? 'Nashville'", "APT.all ? 'Birmingham'")
# ---- regions: Alabama has no official divisions, so there are no lines to draw; the airport list is just grouped north to south
cut("// the three Grand Divisions (West, Middle, East)", 'function border2d(){', "const DIVS = {lines:null, names:[]};\n")
sub("for (const g of ['West', 'Middle', 'East'])", "for (const g of ['North', 'Central', 'South'])")
# ---- lights and windsocks the FAA lists as out of service or missing; runway ends without edge lights
sub("for (let s = 0; s <= L+0.1; s += step){ const c", "for (let s = 0; s <= L+0.1; s += step){ if (s < (r.a.ul || 0) || s > L - (r.b.ul || 0)) continue; const c")
sub("r.lgt ? LG[r.lgt] : 'no lights'", "r.lgt ? LG[r.lgt] : ap.lgtOts ? 'lights out of service' : 'no lights'")
sub(": 'Beacon: none');", ": ap.bcnOts ? 'Beacon: out of service' : 'Beacon: none');")
sub("out.push(`Windsock: ${ap.wsLit", "out.push(!ap.ws.length ? 'Windsock: none listed' : `Windsock: ${ap.wsLit")
sub("ap.bcn ? 'White-green' : 'None')", "ap.bcn ? 'White-green' : ap.bcnOts ? 'Out of service' : 'None')")
sub("r.lgt ? LG[r.lgt] : 'unlighted'", "r.lgt ? LG[r.lgt] : ots ? 'lights out of service' : 'unlighted'"); sub("function rwyCell(r){", "function rwyCell(r, ots){"); sub("ap.rwys.map(rwyCell)", "ap.rwys.map(r => rwyCell(r, ap.lgtOts))")
# ---- backup map (only seen when Google's 3D scenery can't load): always the daytime photo, darkened at night, never the night-lights picture
cut("  const night = viewer.imageryLayers.addImageryProvider(", "  scene.globe.baseColor", "")
sub("// Darken daytime imagery at night and fade in real city lights (NASA Black Marble)", "// Darken the daytime photo at night")
# ---- a plane descending far away isn't arriving at a big airport just because it points at it (the statewide view checks every airport)
sub("if (a.vs < -300 && off < 70) return true;", "if (a.vs < -300 && off < 70 && d < 45) return true;")
sub(' · night lights: NASA Black Marble', '')
# ---- names, text, files
sub("location.origin}/tn/#", "location.origin}/#"); sub("APT.all ? 'TN' : APT.faa", "APT.all ? 'AL' : APT.faa")
sub('/tn/airports.js?v=6', '/al/airports.js?v=2'); s = s.replace('tools/tn/build_tn.py', 'tools/al/build_al.py').replace('/tn/', '/al/')
s = re.sub(r"'tn(Opts|OptsV|View|Clock|AptTip|Roads_v2_|div)?'", lambda m: "'al" + (m[1] or '') + "'", s)
s = s.replace('TN_AIRPORTS', 'AL_AIRPORTS').replace('TN_FAA', 'AL_FAA').replace('nearTnField', 'nearField').replace('tnPlans', 'statePlans')
s = s.replace('>VOLUNTEER <span>', '>BAMA <span>').replace('Volunteer Skies', 'Bama Skies').replace('TENNESSEE', 'ALABAMA').replace('Tennessee', 'Alabama')
s = re.sub(r'\b74\b(?= (paved|airports))', str(N), s)
(ROOT/'al').mkdir(exist_ok=True); (ROOT/'al/index.html').write_text(s)
for m, url in (('manifest', '/al/'), ('bamaskies', '/')):
    q = (ROOT/'tn'/('volunteerskies.webmanifest' if url == '/' else 'manifest.webmanifest')).read_text().replace('/tn/', '/al/').replace('Volunteer Skies', 'Bama Skies').replace('Tennessee', 'Alabama'); json.loads(q)
    (ROOT/'al'/(m + '.webmanifest')).write_text(q)
for i, l in enumerate(s.split('\n')):
    if re.search(r"[Tt]enn|TENN|[Vv]olunteer|/tn|'tn|Nashville|KBNA|\b74\b|TCA", l) and len(l) < 2000: print(i+1, l.strip()[:170])
