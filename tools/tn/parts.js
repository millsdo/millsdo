// New code for the Tennessee page, dropped into index.html by port.py. Each //@@NAME block is one insert.
//@@CSS
#aptDlg{position:fixed;inset:0;z-index:40;background:rgba(8,9,12,.55);display:flex;justify-content:flex-start;align-items:flex-start;padding:56px 12px 12px}
#aptDlg[hidden]{display:none}
#aptDlg .box{width:min(400px,100%);max-height:100%;display:flex;flex-direction:column;background:#1b1b20;border:1px solid var(--line);border-radius:14px;box-shadow:0 16px 40px rgba(0,0,0,.6);overflow:hidden}
#aptDlg .hd{display:flex;gap:8px;padding:12px;border-bottom:1px solid var(--line)}
#aptQ{flex:1;background:#101014;border:1px solid var(--line);border-radius:10px;padding:10px 12px;font-size:16px}
#aptL{overflow-y:auto;overscroll-behavior:contain;padding:4px 0 10px}
#aptL h5{margin:12px 14px 4px;font-size:11px;letter-spacing:.08em;color:var(--dim);font-weight:600}
#aptL button{display:grid;grid-template-columns:62px 1fr;gap:0 10px;width:100%;text-align:left;background:none;border:0;border-radius:0;padding:8px 14px;min-height:44px;align-items:center}
#aptL button:hover,#aptL button:focus-visible{background:rgba(255,255,255,.07)}
#aptL button.cur{background:rgba(242,196,107,.14)}
#aptL b{color:var(--amb);font-size:15px} #aptL span{font-size:13px} #aptL small{display:block;color:var(--dim);font-size:11px}
#aptL .none{padding:18px 14px;color:var(--dim)}
.dvl{color:#f2c46b;font:800 15px "JetBrains Mono",monospace;letter-spacing:.06em;opacity:.8;text-shadow:0 0 4px #000,0 0 4px #000;pointer-events:none;white-space:nowrap}
@media(max-width:819px){.dvl{font-size:10px}}
//@@DIALOG
<div id="aptDlg" hidden role="dialog" aria-modal="true" aria-label="Choose an airport"><div class="box"><div class="hd"><input id="aptQ" placeholder="Code, airport or city" autocomplete="off" aria-label="Search airports"><button id="aptX" aria-label="Close">✕</button></div><div id="aptL"></div></div></div>
//@@AIRPORTS
// Every paved public-use airport in Tennessee (airports.js, built from FAA data by tools/tn/build_tn.py).
const AIRPORTS = Object.fromEntries(window.TN_AIRPORTS.map(a => [a.id, a]));
const APT_LIST = Object.values(AIRPORTS), TN_FAA = new Set(APT_LIST.map(a => a.faa));
const AREA = {id:'ALL', faa:'TN', name:'All Tennessee', lat:35.80, lon:-86.30, elevFt:600, gd:-31.3, tz:'C', rwys:[], ws:[], all:true};
// landing threshold of each runway end (moved down the runway where it's displaced)
for (const p of APT_LIST) for (const r of p.rwys) for (const [e, o] of [[r.a, r.b], [r.b, r.a]]){
  const k = Math.cos(e.lat*Math.PI/180), L = Math.hypot((o.lat - e.lat)*111320, (o.lon - e.lon)*111320*k), f = (e.dt || 0)/L;
  e.tl = {id:e.id, gs:e.gs, lat:e.lat + (o.lat - e.lat)*f, lon:e.lon + (o.lon - e.lon)*f, el:e.el + (o.el - e.el)*f};
}
// always opens on the whole state; only a shared plane link (#kbna/a1b2c3) opens at its airport
let APT = (() => { const m = location.hash.match(/^#(\w+)\/[0-9a-f]{6}$/i), x = m && m[1].toUpperCase(); return x && (AIRPORTS[x] || AIRPORTS['K' + x]) || AREA; })();
// The picked airport is the origin for the light layout, distances and the flight feed. NEAR: airports close enough to matter to its traffic.
const HOME = {}; let GEOID = -31, NEAR = [], NEAR_THR = [];
function setHome(){
  Object.assign(HOME, {lat:APT.lat, lon:APT.lon, elevFt:APT.elevFt, mLon:111320*Math.cos(APT.lat*Math.PI/180)}); GEOID = APT.gd;
  const nm = p => Math.hypot((p.lat - HOME.lat)*60, (p.lon - HOME.lon)*HOME.mLon/1852);
  NEAR = APT.all ? APT_LIST : APT_LIST.filter(p => nm(p) < 55).sort((a, b) => nm(a) - nm(b));
  NEAR_THR = NEAR.flatMap(p => p.rwys.flatMap(r => [r.a, r.b]));
}
setHome();
const LANDMARKS = [
  ['Graceland',35.0476,-90.0260],['Bass Pro Pyramid',35.1556,-90.0517],['Downtown Memphis',35.1460,-90.0490],['Liberty Stadium',35.1213,-89.9772],
  ['Reelfoot Lake',36.3900,-89.3900],['Shiloh Battlefield',35.1517,-88.3217],
  ['Nissan Stadium',36.1665,-86.7713],['Ryman Auditorium',36.1613,-86.7785],['Parthenon',36.1497,-86.8133],['Grand Ole Opry',36.2069,-86.6921],
  ["Jack Daniel's Distillery",35.2847,-86.3680],['Tennessee Aquarium',35.0558,-85.3111],['Lookout Mountain',35.0190,-85.3394],
  ['Neyland Stadium',35.9550,-83.9250],['Sunsphere',35.9620,-83.9242],['Norris Dam',36.2243,-84.0917],['Dollywood',35.7954,-83.5305],
  ['Kuwohi (6,643 ft)',35.5629,-83.4985,2000],['Cumberland Gap',36.6042,-83.6875,500],['Bristol Motor Speedway',36.5157,-82.2570]
];
//@@GROUND
// Ground height (ellipsoid meters) at a point, from the nearest airport's surveyed runway ends. GEOID is set per airport (setHome).
function nearestApt(lat,lon){ let best=null, bd=1e9; const k = 60*Math.cos(lat*D2R); for (const p of NEAR.length ? NEAR : APT_LIST){ const d=Math.hypot((lat-p.lat)*60,(lon-p.lon)*k); if (d<bd){bd=d;best=p;} } return [best,bd]; }
// runway surface at a fraction t along it: measured on the 3D ground (r.h, built by tools/tn), else straight between the surveyed ends
function rwyFt(p, r, t){
  if (!r.h) return r.a.el + (r.b.el - r.a.el)*t;
  const x = t*(r.h.length - 1), i = Math.min(r.h.length - 2, Math.floor(x)); return (r.h[i] + (r.h[i+1] - r.h[i])*(x - i) - p.gd)/FT;
}
// field surface elevation near a point: along the closest runway's own slope
function surfFt(p, lat, lon){
  let best = p.elevFt, bd = 1e9; const k = Math.cos(lat*D2R);
  for (const r of p.rwys){ const {a, b} = r, dx = (b.lon-a.lon)*k, dy = b.lat-a.lat, px = (lon-a.lon)*k, py = lat-a.lat, L2 = dx*dx + dy*dy;
    const t = Math.max(0, Math.min(1, (px*dx + py*dy)/L2)), d = Math.hypot(px - t*dx, py - t*dy); if (d < bd){ bd = d; best = rwyFt(p, r, t); } }
  return best;
}
//@@STAND
// Where a plane of this length parks at a gate: straight in from the nearest taxilane, nose about 5 m from the gate point. Lanes on the far
// side of a narrow pier are ruled out because the way in would pass other gates. Returns the choices, best first.
function standsFor(g, len){
  const K = 111320*Math.cos(g.lat*D2R), c = [];
  const oth = TG.gates.filter(o => o !== g && o.kind === 'gate' && mDist(o, g) > 1 && mDist(o, g) < 300).map(o => [(o.lon-g.lon)*K, (o.lat-g.lat)*111320]);
  for (const [u, vs] of TG.adj){ if (TG.rwy.has(u)) continue; const p = TG.pos.get(u), ax = (p.lon-g.lon)*K, ay = (p.lat-g.lat)*111320; if (ax*ax + ay*ay > 700*700) continue;
    for (const [v] of vs){ if (TG.rwy.has(v)) continue; const q = TG.pos.get(v), dx = (q.lon-g.lon)*K - ax, dy = (q.lat-g.lat)*111320 - ay, L = dx*dx + dy*dy;
      const t = L ? Math.max(0, Math.min(1, -(ax*dx + ay*dy)/L)) : 0, x = ax + t*dx, y = ay + t*dy, d = Math.hypot(x, y); if (t > 0.5 || d > 350 || d < 1) continue;
      const ux = x/d, uy = y/d, off = Math.min(len/2 + 5, d*0.9); let clr = 99;
      for (const [ox, oy] of oth){ const s = ox*ux + oy*uy; if (s > 8 && s < d) clr = Math.min(clr, Math.abs(ox*uy - oy*ux)); }   // other gates beside the way in
      c.push({d:d + (clr < 14 ? 1000 : 0), ux, uy, r:d, off, node:u, far:q}); } }
  const at = (b, m) => ({lat:g.lat + b.uy*m/111320, lon:g.lon + b.ux*m/K}), out = [], seen = new Set();
  for (const b of c.sort((a, b) => a.d - b.d)){ if (seen.has(b.node)) continue; seen.add(b.node); out.push({node:b.node, far:b.far, end:[at(b, b.r), at(b, b.off)]}); if (out.length > 7) break; }
  return out;
}
//@@PAVE
const PAVED = new Map();
fetch('/tn/data/pave.json?v=1').then(r => r.ok ? r.json() : null).then(j => { if (!j) return;
  for (const v of Object.values(j)) for (let i = 0; i < v.length; i += 3){ const la = v[i]/1e5, lo = v[i+1]/1e5, k = paveKey(la, lo); if (!PAVED.has(k)) PAVED.set(k, []); PAVED.get(k).push([la, lo, v[i+2]/10]); }
}).catch(() => {});
// On a runway: the runway's own measured surface. Elsewhere: the measured points around the spot, nearest ones counting most.
function pavedAt(lat, lon){
  if (backupGround) return groundAt(lat, lon);
  const [p, d] = nearestApt(lat, lon); if (!p || d > 4) return null;
  const K = 111320*Math.cos(lat*D2R);
  for (const r of p.rwys){ if (!r.h) continue;
    const dx = (r.b.lon-r.a.lon)*K, dy = (r.b.lat-r.a.lat)*111320, L = Math.hypot(dx, dy), px = (lon-r.a.lon)*K, py = (lat-r.a.lat)*111320, s = (px*dx + py*dy)/L;
    if (s > -20 && s < L + 20 && Math.abs(px*dy - py*dx)/L < r.w/2 + 6) return rwyFt(p, r, Math.max(0, Math.min(1, s/L)))*FT + p.gd; }
  const ki = Math.round(lat*400), kj = Math.round(lon*400); let sw = 0, sh = 0;
  for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) for (const [la, lo, h] of PAVED.get((ki+i) + ',' + (kj+j)) || []){
    const D = ((la-lat)*111320)**2 + ((lo-lon)*K)**2; if (D > 220*220) continue;
    const w = 1/(D + 36)**2; sw += w; sh += w*h; }
  return sw ? sh/sw : null;
}
//@@GROUNDAT
// When Google's 3D scenery can't load, the plain photo map is the ground. It gets its shape from the airports' surveyed
// elevations, blended smoothly between fields, and everything else (lights, cars, planes) uses the same heights.
let backupGround = false;
function blendGround(lat, lon){
  const k = 60*Math.cos(lat*D2R); let sw = 0, sh = 0;
  for (const p of APT_LIST){ const d2 = ((lat-p.lat)*60)**2 + ((lon-p.lon)*k)**2, w = 1/(d2 + 0.01)**2; sw += w; sh += w*((d2 < 9 ? surfFt(p, lat, lon) : p.elevFt)*FT + p.gd); }
  return sh/sw;
}
function useBackupGround(){
  backupGround = true; loadStep('tiles');
  const N = 32, ts = new Cesium.GeographicTilingScheme();
  scene.terrainProvider = new Cesium.CustomHeightmapTerrainProvider({width:N, height:N, tilingScheme:ts, callback:(x, y, level) => {
    const r = ts.tileXYToRectangle(x, y, level), out = new Float32Array(N*N);
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) out[j*N + i] = blendGround((r.north - (r.north - r.south)*j/(N-1))/D2R, (r.west + (r.east - r.west)*i/(N-1))/D2R);
    return out; }});
  for (const rd of roads){ for (const p of rd.pts) p.h = blendGround(p.lat, p.lon); rd.cart = null; }
}
function groundAt(lat, lon = HOME.lon){
  if (!REAL) return 0;
  if (backupGround) return blendGround(lat, lon);
  const [p,d] = nearestApt(lat,lon);
  return (d < 3 ? surfFt(p, lat, lon) : p.elevFt)*FT + p.gd;
}
//@@FEEDS
// live positions around the picked airport (or the whole state), from two community networks
function feedUrls(){
  const la = HOME.lat.toFixed(4), lo = HOME.lon.toFixed(4), r = APT.all ? 220 : CONFIG.RADIUS_NM;
  return [`/api/adsb/v2/point/${la}/${lo}/${r}`, `/api/adsbfi/api/v2/lat/${la}/lon/${lo}/dist/${r}`];
}
// statewide view: only aircraft on the ground at, or low near, one of the airports (not everything cruising over Tennessee)
function nearTnField(s){
  if (!Number.isFinite(s.lat) || !Number.isFinite(s.lon)) return false;
  const [p, d] = nearestApt(s.lat, s.lon); return s.alt_baro === 'ground' ? d < 4 : d < 25 && Number(s.alt_baro ?? s.alt_geom) - p.elevFt < 9000;
}
function atcGround(a){ const p = a.near; return p.twr ? `${p.name} Ground / Tower` : `${p.name} CTAF${p.freq.CTAF ? ' ' + p.freq.CTAF : ''} (no control tower)`; }
function atcAir(a){ const p = a.near; if (a.altFt < 15000 && a.ndist < 40 && p.apch) return /Center$/.test(p.apch) ? p.apch : p.apch + ' Approach (TRACON)'; return p.ctr + ' Center'; }
//@@FIT
// How many degrees of longitude the window must span to show all of Tennessee (90.31 W to 81.65 W) clear of the flight list, and where to center it
function stateFit(){ const pn = $('panel'), f = innerWidth >= 820 && !pn.classList.contains('hide') ? Math.min(0.45, (pn.offsetWidth + 20)/innerWidth) : 0, deg = 8.66*1.1/(1 - f); return {deg, lon:-85.98 + deg*f/2}; }
//@@PLANS
// Filed FAA flight plans for the whole state, from our relay (every 20 s); until that feed is up, whatever the Memphis one has
async function tnPlans(){
  if (document.hidden) return;
  for (const u of ['/api/swim?area=tn', '/api/swim']) try{
    const r = await fetch(u, {cache:'no-store', signal:tmo(10000)}); if (!r.ok) continue;
    const j = await r.json(); if (!j.plans) continue;
    for (const [cs, p] of Object.entries(j.plans)) if (p.dep && p.dest) setPlanRoute(cs, p.dep, p.dest);
    renderList(); return;
  }catch(e){}
}
setInterval(tnPlans, 20000); setTimeout(tnPlans, 1500);
//@@PROJ
const M_LAT = 111320;
const toXY = (lat,lon) => [(lon-HOME.lon)*HOME.mLon, (lat-HOME.lat)*M_LAT];
const toLL = (x,y) => [HOME.lat + y/M_LAT, HOME.lon + x/HOME.mLon];
//@@LIGHTS
const flashers = [], papis = [], reils = [], beacons = [];
let GEN = 0;                                       // goes up at every airport change; background measuring from the last one stops
function clearAirport(){
  GEN++; lights.removeAll(); flashers.length = papis.length = reils.length = beacons.length = 0;
  for (const w of WS) w.lamp = null;               // removed with the lights
  LGRID = null; LHID.clear(); lightN = -1; osmReady = false;
  TG.pos.clear(); TG.adj.clear(); TG.rwy.clear(); TG.gates.length = 0; SEGG = null; PAVE.clear(); takenGates.clear();
  if (TAXI_LINES && TAXI_LINES.prim) scene.groundPrimitives.remove(TAXI_LINES.prim); TAXI_LINES = null;
}
// Lights exactly as the FAA lists them for each runway: edge-light intensity (none = the runway stays dark), centerline and touchdown zone
// lights, the approach light system, REILs, and the PAPI/VASI's box count, side and glide path angle.
function buildRunways(){
  const nm = p => Math.hypot((p.lat - HOME.lat)*60, (p.lon - HOME.lon)*HOME.mLon/1852);
  for (const ap of APT.all ? [] : NEAR.filter(p => p === APT || nm(p) < 14)){
    const n0 = lights.length;
    for (const r of ap.rwys) runwayLights(ap, r);
    if (ap.bcn) addBeacon(ap);
    if (ap !== APT) for (let i = n0; i < lights.length; i++) lights.get(i)._far = true;   // neighbors: lit, but not measured against the 3D ground
  }
}
function runwayLights(ap, r){
  const A = toXY(r.a.lat,r.a.lon), B = toXY(r.b.lat,r.b.lon);
  const L = Math.hypot(B[0]-A[0],B[1]-A[1]), u = [(B[0]-A[0])/L,(B[1]-A[1])/L], n = [-u[1],u[0]];
  const hw = r.w/2 + 1, at = (s,lat) => { const t = Math.max(0, Math.min(1, s/L)); return [A[0]+u[0]*s+n[0]*lat, A[1]+u[1]*s+n[1]*lat, rwyFt(ap, r, t) + (APT.gd === ap.gd ? 0 : (ap.gd - APT.gd)/FT)]; };
  const put = (s,lat,c,z) => { const p=at(s,lat); const q = light(p[0],p[1],p[2],c,z); if (r.h && s >= -5 && s <= L+5 && Math.abs(lat) < hw + 8) q._snapped = true; return q; };   // on the runway: already at its measured height
  const hi = r.lgt === 'HIGH', lo = r.lgt === 'LOW' || r.lgt === 'NSTD';
  const ta = r.a.dt || 0, tb = L - (r.b.dt || 0);                    // landing thresholds, meters from end a
  if (r.lgt){
    const z = hi ? 3.4 : lo ? 2.1 : 2.6, step = L/Math.round(L/61);  // every 200 ft; high-intensity runways show amber in the last 2,000 ft
    for (let s = 0; s <= L+0.1; s += step){ const c = (hi && (s > L-610 || s < 610)) ? COL.amber : COL.edge; put(s,hw,c,z); put(s,-hw,c,z); }
    for (const [end, thr, sg] of [[0, ta, 1], [L, tb, -1]]){         // green threshold bar (at the displaced threshold where there is one), red runway end
      const tstep = hi ? 3.25 : 3;
      for (let w = -hw; w <= hw+0.01; w += tstep) put(end + sg*3, w, COL.red, 2.4);
      if (thr === end) for (let w = -hw; w <= hw+0.01; w += tstep) put(thr, w, COL.grn, hi ? 3.4 : 2.8);
      else for (const k of [0,1,2,3,4]) for (const q of [1,-1]) put(thr, q*(hw + 1 + k*2.5), COL.grn, hi ? 3.4 : 2.8);   // displaced: bars outside the edges
    }
  }
  if (r.cl){ let i = 0; for (let s=15; s<L; s+=30, i++){ const e = Math.min(s, L-s); put(s,0, e<305 ? COL.red : (e<915 && i%2) ? COL.red : COL.cl, 2.6); } }
  for (const end of [{s:ta,dir:-1,e:r.a},{s:tb,dir:1,e:r.b}]){
    const app = end.e.app, into = -end.dir, FTM = 0.3048;
    if (end.e.tdz) for (let d=30; d<=915; d+=30) for (const w of [10.7,12.2,13.7]) for (const sg of [1,-1]) put(end.s + into*d, sg*w, COL.cl, 2.2);
    if (/^(ALSF2|MALSR|MALSF|MALS)$/.test(app || '')){
      // ALSF-2: bars every 100 ft to 2,400 ft with red side rows. MALS family: bars every 200 ft to 1,400 ft; the R adds flashers out to
      // 2,400 ft, the F flashes the outer three bars, plain MALS has none
      const seq = [], alsf = app === 'ALSF2';
      for (let d=30.5; d<=(alsf || app === 'MALSR' ? 732 : 428); d+=30.5){
        const s = end.s + end.dir*d;
        if (alsf || (d <= 428 && Math.round(d/30.5) % 2 === 0)) for (let w=-2; w<=2; w++) put(s,w,COL.cl,3.6);
        if (Math.abs(d-305)<1) for (let w=-15; w<=15; w+=1.5) put(s,w,COL.cl,3.6);
        if (alsf && Math.abs(d-152.5)<1) for (const w of [6,7,8,9,10]) { put(s,w,COL.cl,3.4); put(s,-w,COL.cl,3.4); }
        if (alsf && d<=305) for (const w of [10.5,11.5,12.5]) { put(s,w,COL.red,3); put(s,-w,COL.red,3); }
        if (alsf ? d >= 335 : app === 'MALSR' ? d >= 487 && Math.round(d/30.5) % 2 === 0 : app === 'MALSF' && d >= 304 && Math.round(d/30.5) % 2 === 0) seq.push([put(s,0,COL.flash,8)]);
      }
      if (seq.length) flashers.push({g:seq.reverse(), hz:2});
    }
    if (app === 'ODALS'){                            // five flashers 300 ft apart leading in, then a pair beside the threshold, once a second
      const g = []; for (let k=5; k>=1; k--) g.push([put(end.s + end.dir*k*300*FTM, 0, COL.flash, 8)]);
      g.push([put(end.s, hw+12, COL.flash, 8), put(end.s, -hw-12, COL.flash, 8)]); flashers.push({g, hz:1});
    }
    if (end.e.reil) for (const sg of [1,-1]) { const p = put(end.s, sg*(hw+10), COL.flash, 7); p.show = false; reils.push(p); }
    // PAPI (boxes side by side) or VASI/SAVASI (a near and a far bar), on the side the FAA lists, at its real spot where that's mapped
    const nb = end.e.papi || 0, gs = end.e.gs || 3, side = (into > 0 ? 1 : -1) * (end.e.side === 'R' ? -1 : 1);
    const dist = end.e.pd || (ap.big || hi ? 305 : 200), lat0 = end.e.pl || hw + 15 + (nb-1)*4.5;
    const box = (d, w, a) => { const s = end.s + into*d, p = at(s, side*w), [lat,lon] = toLL(p[0],p[1]);
      papis.push({pt:put(s, side*w, COL.red, hi?4.5:3.8), cart:Cesium.Cartesian3.fromDegrees(lon,lat,hEl(p[2])+1), ang:a}); };
    if (nb && end.e.vt === 'P'){
      const ang = nb === 4 ? [gs+0.5, gs+1/6, gs-1/6, gs-0.5] : [gs+0.25, gs-0.25];   // the box nearest the runway needs the steepest view to turn white
      for (let k=0; k<nb; k++) box(dist, lat0 + (k - (nb-1)/2)*9, ang[k]);
    } else if (nb) for (let k=0; k<nb/2; k++){ box(dist, lat0 + k*5, gs-0.25); box(dist + 210, lat0 + k*5, gs+0.25); }
  }
}
// Rotating beacon: white then green, 24 flashes a minute (FAA standard for a lighted civil airport), at its surveyed height where known
function addBeacon(ap){
  const q = ap.bcn, b = {ap, lat:q.lat, lon:q.lon, h:q.ft*FT, g:null, ph:Math.random(), p:lights.add({pixelSize:9, scaleByDistance:LSCALE, color:COL.grn, disableDepthTestDistance:10000})};
  b.p._ll = [q.lat, q.lon]; b.p._snapped = true;
  b.set = g => { b.p.position = Cesium.Cartesian3.fromDegrees(b.lon, b.lat, g + b.h); };
  b.set(groundAt(q.lat, q.lon)); beacons.push(b); if (ap !== APT) b.g = groundAt(q.lat, q.lon);
}
async function beaconGround(b){                     // ground around the beacon's foot (the lowest of four points, so its own tower or a hangar doesn't count)
  if (b.busy) return; b.busy = true;
  try{ const d = 14/111320, pts = [[d,0],[-d,0],[0,d],[0,-d]].map(([y,x]) => Cesium.Cartographic.fromDegrees(b.lon + x*1.23, b.lat + y));
    const r = (await scene.sampleHeightMostDetailed(pts, sampleExcl())).map(c => c && c.height).filter(Number.isFinite);
    const g = Math.min(...r); if (r.length && Math.abs(g - groundAt(b.lat, b.lon)) < 60){ b.g = g; b.set(g); } }catch(e){} finally{ b.busy = false; }
}

//@@OSM
// Taxiways and gates from OpenStreetMap, saved with the site (one small file per airport), so they load at once.
const OVERPASS = ['/api/osm','https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter'];   // road map only
async function loadOsm(){
  const gen = GEN, ap = APT; let data = null;
  if (ap.all){ loadStep('map'); return; }
  await new Promise(r => setTimeout(r, 0));          // let the rest of the script (taxi graph) initialise first
  for (let i = 0; i < 3 && !data && gen === GEN; i++) try{ const r = await fetch(`/tn/data/${ap.id}.json?v=1`, {signal:tmo(20000)}); if (r.ok) data = await r.json(); else throw 0; }catch(e){ await new Promise(r => setTimeout(r, 2000)); }
  if (gen !== GEN) return;
  if (!data){ loadStep('map'); osmReady = true; snapLights(); return; }
  for (const e of data.elements) if (e.g){ e.geometry = []; for (let i = 0; i < e.g.length; i += 2) e.geometry.push({lat:e.g[i], lon:e.g[i+1]}); }
//@@ANIM
  for (const f of flashers){ const k = Math.floor((t*f.hz % 1) * f.g.length * (f.hz === 1 ? 1.6 : 1)); f.g.forEach((ps,i) => { for (const p of ps) p.show = i===k; }); }
  for (const b of beacons){ const ph = (t/5 + b.ph) % 1; b.p.show = ph < 0.05 || (ph > 0.5 && ph < 0.55); b.p.color = ph < 0.5 ? COL.flash : COL.grn; }
//@@GP
const GP_TCH = 50, GP_NM = 10;
const gpFt = (t, dNm) => t.el + GP_TCH + dNm*6076.1*Math.tan((t.gs || 3)*D2R);       // path altitude, ft MSL, dNm out from the threshold
function llOut(t, brg, dNm){ const b = brg*D2R, r = dNm/60; return {lat:t.lat + r*Math.cos(b), lon:t.lon + r*Math.sin(b)/Math.cos(t.lat*D2R)}; }
const GP = [];
function buildGP(){
  for (const g of GP) for (const e of g.ents) viewer.entities.remove(e); GP.length = 0;
  for (const r of APT.rwys) for (const [e, o] of [[r.a, r.b], [r.b, r.a]]){
    const t = e.tl; if (!t.gs) continue;
    const len = APT.big ? GP_NM : 5, hdg = brgTo(t.lat, t.lon, o), back = (hdg + 180) % 360, pts = [];
    for (let d = 0; d <= len; d += 0.5){ const p = llOut(t, back, d); pts.push(Cesium.Cartesian3.fromDegrees(p.lon, p.lat, altToH(gpFt(t, d)))); }
    const col = Cesium.Color.fromCssColorString('#5fd3ff');
    const ents = [viewer.entities.add({show:false, polyline:{positions:pts, width:2.5, arcType:Cesium.ArcType.NONE,
      material:new Cesium.PolylineDashMaterialProperty({color:col.withAlpha(0.85), gapColor:Cesium.Color.TRANSPARENT, dashLength:18})}})];
    for (const d of APT.big ? [2, 5, 10] : [1, 3, 5]){ const p = llOut(t, back, d), ft = gpFt(t, d);
      ents.push(viewer.entities.add({show:false, position:Cesium.Cartesian3.fromDegrees(p.lon, p.lat, altToH(ft)),
        point:{pixelSize:5, color:col, disableDepthTestDistance:Number.POSITIVE_INFINITY},
        label:{text:`${d} NM · ${(Math.round(ft/10)*10).toLocaleString()}`, font:'600 11px "JetBrains Mono", monospace', fillColor:col,
          outlineColor:Cesium.Color.BLACK, outlineWidth:3, style:Cesium.LabelStyle.FILL_AND_OUTLINE, pixelOffset:new Cesium.Cartesian2(8, -8),
          horizontalOrigin:Cesium.HorizontalOrigin.LEFT, disableDepthTestDistance:Number.POSITIVE_INFINITY,
          distanceDisplayCondition:new Cesium.DistanceDisplayCondition(0, 30000)}}));
    }
    GP.push({id:t.id, t, hdg, ents, used:0});
  }
}
//@@OVERVIEW
  if (APT.all){ const v = stateFit(), wide = innerWidth >= innerHeight ? 1 : innerWidth/innerHeight;     // the whole state beside the flight list, tilted a little
    const h = v.deg*90.3e3/(1.155*wide)*Math.sin(60*D2R); return cam.flyTo({destination:Cesium.Cartesian3.fromDegrees(v.lon, 35.75 - h/111320*Math.tan(30*D2R), h), orientation:{heading:0, pitch:-60*D2R, roll:0}, duration:1.8}); }
  if (APT.big){ const k = /^K(MEM|BNA)$/.test(APT.id) ? 1 : 0.55;
    return cam.flyTo({destination:Cesium.Cartesian3.fromDegrees(HOME.lon+0.02*k, HOME.lat-0.30*k, groundAt(HOME.lat, HOME.lon)+24000*k), orientation:{heading:-4*D2R,pitch:-38*D2R,roll:0}, duration:1.8}); }
//@@WXSRC
// One request covers every reporting airport in and around the state; fields without their own station use the nearest one, labeled as such.
const WXS = {map:new Map(), at:0, p:null};
function wxAll(){
  if (WXS.map.size && Date.now() - WXS.at < 4*60000) return Promise.resolve(WXS.map);
  return WXS.p ||= (async () => {
    try{
      const r = await fetch('/api/wx/metar?bbox=34.5,-90.6,37.0,-81.4&format=json', {cache:'no-store', signal:tmo(15000)}); if (!r.ok) throw new Error('HTTP ' + r.status);
      const m = new Map();
      for (const x of await r.json()){ const t = typeof x.obsTime === 'number' ? x.obsTime*1000 : Date.parse(x.reportTime);
        if (x.icaoId && x.rawOb && Date.now() - t < 2.5*3600e3 && (!m.has(x.icaoId) || t > m.get(x.icaoId).t)) m.set(x.icaoId, {id:x.icaoId, raw:x.rawOb, lat:+x.lat, lon:+x.lon, t}); }
      if (m.size){ WXS.map = m; WXS.at = Date.now(); }
    } finally { WXS.p = null; }
    return WXS.map;
  })();
}
function wxNear(map, ap, test = () => true){ let b = null, bd = 1e9; for (const x of map.values()) if (test(x)){ const d = distTo(x.lat, x.lon, ap); if (d < bd){ bd = d; b = x; } } return b; }
const TAFS = ['KMEM','KMKL','KCKV','KBNA','KMQY','KSRB','KCSV','KCHA','KTYS','KTRI'];
const nearestTaf = ap => TAFS.reduce((a, b) => distTo(AIRPORTS[b].lat, AIRPORTS[b].lon, ap) < distTo(AIRPORTS[a].lat, AIRPORTS[a].lon, ap) ? b : a);
// The airport's own facts, as the FAA publishes them
function airportFacts(ap){
  const LG = {HIGH:'high intensity lights', MED:'medium intensity lights', LOW:'low intensity lights', NSTD:'nonstandard low lights'}, VT = {P:'PAPI', V:'VASI', S:'SAVASI'};
  const SF = s => s.split('-').map(x => ({ASPH:'asphalt', CONC:'concrete', PEM:'asphalt'}[x] || x.toLowerCase())).join('/');
  const out = [`${ap.name}, ${ap.city} · elevation ${Math.round(ap.elevFt).toLocaleString()} ft`];
  for (const r of ap.rwys){ out.push(`Runway ${r.a.id}/${r.b.id}: ${r.len.toLocaleString()} x ${r.wft} ft ${SF(r.sfc)}, ${r.lgt ? LG[r.lgt] : 'no lights'}${r.cl ? ', centerline lights' : ''}`);
    for (const e of [r.a, r.b]){ const x = [e.app, e.tdz && 'TDZ lights', e.reil && 'REIL', e.papi && `${e.papi}-box ${VT[e.vt]} ${e.side === 'R' ? 'right' : 'left'} ${e.gs.toFixed(2)}°`, e.dt && `threshold displaced ${Math.round(e.dt/0.3048)} ft`].filter(Boolean); if (x.length) out.push(`  ${e.id}: ${x.join(', ')}`); } }
  if (ap.closed) out.push(`Closed: runway ${ap.closed.join(', ')}`);
  out.push(ap.bcn ? `Beacon: white-green, dusk to dawn${ap.bcn.src === 'estimate' ? ' (position estimated)' : /likely/.test(ap.bcn.src) ? ' (position likely)' : ''}` : 'Beacon: none');
  out.push(`Windsock: ${ap.wsLit ? 'lighted' : 'unlighted'}${ap.wsSrc === 'estimate' ? ' (position estimated)' : ''}`);
  const f = Object.entries(ap.freq).filter(([k, v], i, a) => a.findIndex(x => x[1] === v) === i).map(([k, v]) => `${k} ${v}`); if (f.length) out.push(f.join(' · '));
  if (ap.lgtNote) out.push(`FAA lighting note: ${ap.lgtNote}`);
  return out.join('\n');
}
//@@METAR
async function getMetar(id){
  const ap = AIRPORTS[id], map = await wxAll(), own = map.get('K' + ap.faa); if (own) return own.raw;
  if (ap.awos) try{ const raw = await cached('m'+id, async () => {     // has a station but isn't in the FAA list: try Iowa State's mesonet
    const r = await fetch(`/api/iem/json/current.py?station=${encodeURIComponent(ap.faa)}&network=TN_ASOS`, {cache:'no-store', signal:tmo(10000)}); if (!r.ok) return null;
    const x = findRaw(await r.json()), m = x && / (\d{2})(\d{2})(\d{2})Z/.exec(x), n = new Date(); if (!m) return null;
    let t = Date.UTC(n.getUTCFullYear(), n.getUTCMonth(), +m[1], +m[2], +m[3]); if (t - n > 864e5) t = Date.UTC(n.getUTCFullYear(), n.getUTCMonth() - 1, +m[1], +m[2], +m[3]);
    return n - t < 2.5*3600e3 ? x : null; }); if (raw) return raw; }catch(e){}
  const near = wxNear(map, ap); return near ? near.raw : null;
}
//@@WIND
let wsWindAt = 0;
async function windsockWind(){
  if (document.hidden || APT.all) return;
  wsWindAt = Date.now(); const ap = APT;
  try{ await wxAll(); const raw = await getMetar(ap.id); let o = raw && parseMetar(raw);
    if (!o || o.wspd == null){ const n = wxNear(WXS.map, ap, x => parseMetar(x.raw).wspd != null); o = n && parseMetar(n.raw); }   // station without a wind reading: next nearest
    if (o) WS_WIND[ap.id] = {dir:o.wdir === 'VRB' ? null : +o.wdir, spd:o.wspd, gst:o.wgst || 0}; }catch(e){}
}
//@@SETAPT
function dropPlane(hex, a){ endTaxi(a); viewer.entities.remove(a.entity); if (a.lt) for (const k in a.lt) acPts.remove(a.lt[k]); ac.delete(hex); }
// airport names over the statewide view; tap one to go there
const APT_ENTS = APT_LIST.map(p => viewer.entities.add({id:'apt:' + p.id, show:false, position:Cesium.Cartesian3.fromDegrees(p.lon, p.lat, p.elevFt*FT + 120),
  point:{pixelSize:p.big ? 8 : 5, color:C('#f2c46b'), outlineColor:Cesium.Color.BLACK, outlineWidth:1, disableDepthTestDistance:Number.POSITIVE_INFINITY},
  label:{text:p.id, font:`700 ${p.big ? 14 : 11}px "JetBrains Mono", monospace`, fillColor:C('#f1ede6'), outlineColor:Cesium.Color.BLACK, outlineWidth:3, style:Cesium.LabelStyle.FILL_AND_OUTLINE,
    pixelOffset:new Cesium.Cartesian2(0, -13), disableDepthTestDistance:Number.POSITIVE_INFINITY}}));
// Tennessee state line (US Census), on the statewide view only: drawn in 3D here and as a layer on the 2D map
const BORDER = {rings:null, ents:[]};
fetch('/tn/data/border.json?v=1').then(r => r.ok ? r.json() : null).then(j => { if (!j) return; BORDER.rings = j;
  for (const r of j){ const p = []; for (let i = 0; i < r.length; i += 2) p.push(r[i], r[i+1], 900);
    const c = C('#f2c46b'); BORDER.ents.push(viewer.entities.add({show:!!APT.all, polyline:{positions:Cesium.Cartesian3.fromDegreesArrayHeights(p), width:3, arcType:Cesium.ArcType.NONE, material:c, depthFailMaterial:c}})); }
  border2d(); }).catch(() => {});
// the three Grand Divisions (West, Middle, East), along the county lines set in state law: dashed, so they read as lighter than the state line
const DIVS = {lines:null, names:[['WEST TENNESSEE',-89.15,34.72],['MIDDLE TENNESSEE',-86.9,34.72],['EAST TENNESSEE',-83.5,34.86]]};
fetch('/tn/data/divisions.json?v=1').then(r => r.ok ? r.json() : null).then(j => { if (!j) return; DIVS.lines = j;
  const c = C('#f1ede6').withAlpha(0.75), dash = new Cesium.PolylineDashMaterialProperty({color:c, gapColor:Cesium.Color.TRANSPARENT, dashLength:14});
  for (const r of j){ const p = []; for (let i = 0; i < r.length; i += 2) p.push(r[i], r[i+1], 900);
    BORDER.ents.push(viewer.entities.add({show:!!APT.all, polyline:{positions:Cesium.Cartesian3.fromDegreesArrayHeights(p), width:2, arcType:Cesium.ArcType.NONE, material:dash, depthFailMaterial:dash}})); }
  for (const [t, lon, lat] of DIVS.names) BORDER.ents.push(viewer.entities.add({show:!!APT.all, position:Cesium.Cartesian3.fromDegrees(lon, lat, 900),
    label:{text:t, font:`800 ${innerWidth < 820 ? 10 : 15}px "JetBrains Mono", monospace`, fillColor:C('#f2c46b').withAlpha(0.8), outlineColor:Cesium.Color.BLACK, outlineWidth:4, style:Cesium.LabelStyle.FILL_AND_OUTLINE, disableDepthTestDistance:Number.POSITIVE_INFINITY}}));
  border2d(); }).catch(() => {});
function border2d(){
  divs2d();
  const map = V2D.map; if (!map || !BORDER.rings || !map.getSource('rt')) return;
  if (!map.getSource('tn')){ const lines = BORDER.rings.map(r => { const o = []; for (let i = 0; i < r.length; i += 2) o.push([r[i], r[i+1]]); return o; });
    map.addSource('tn', {type:'geojson', data:{type:'Feature', geometry:{type:'MultiLineString', coordinates:lines}}});
    map.addLayer({id:'tn', type:'line', source:'tn', paint:{'line-color':'#f2c46b', 'line-width':2.5, 'line-opacity':0.9}}, 'rt'); }
  map.setLayoutProperty('tn', 'visibility', APT.all ? 'visible' : 'none');
}
function divs2d(){
  const map = V2D.map; if (!map || !DIVS.lines || !map.getSource('rt')) return;
  if (!map.getSource('tndiv')){
    const lines = DIVS.lines.map(r => { const o = []; for (let i = 0; i < r.length; i += 2) o.push([r[i], r[i+1]]); return o; });
    map.addSource('tndiv', {type:'geojson', data:{type:'Feature', geometry:{type:'MultiLineString', coordinates:lines}}});
    map.addLayer({id:'tndiv', type:'line', source:'tndiv', paint:{'line-color':'#f1ede6', 'line-width':1.8, 'line-opacity':0.7, 'line-dasharray':[4, 3]}}, 'rt');
    DIVS.mk = DIVS.names.map(([t, lon, lat]) => { const el = document.createElement('div'); el.className = 'dvl'; el.textContent = t; new maplibregl.Marker({element:el, anchor:'center'}).setLngLat([lon, lat]).addTo(map); return el; });
  }
  map.setLayoutProperty('tndiv', 'visibility', APT.all ? 'visible' : 'none'); for (const el of DIVS.mk) el.style.display = APT.all ? '' : 'none';
}
function setApt(id, fly=true){
  if (fly && ME.on) meStop();
  APT = id === 'ALL' ? AREA : (AIRPORTS[id] || AIRPORTS.KBNA); setHome();
  $('apt').textContent = APT.all ? 'TENNESSEE' : APT.id; $('apt').title = APT.name;
  if (location.hash && !PEND_HEX) history.replaceState(null, '', location.pathname + location.search);   // a refresh or bookmark goes back to the whole state
  document.title = `${APT.all ? 'All Tennessee' : APT.id + ' ' + APT.name} | Volunteer Skies`;
  $('bTower').title = APT.twr ? 'View from the tower' : 'View from beside the runway'; $('bTower').hidden = !!APT.all;
  if (fly && selected) deselect();
  for (const [hex, a] of ac) if (!APT.all && distTo(a.lat, a.lon, APT) > CONFIG.RADIUS_NM*1.3) dropPlane(hex, a);
  clearAirport(); buildRunways(); buildGP(); buildWindsocks(); loadOsm();
  for (const e of [...APT_ENTS, ...BORDER.ents]) e.show = !!APT.all;
  border2d();
  WX.key = ''; renderNas(); renderList(); updateWx(); windsockWind(); loadRoads(APT); updateDaylight();
  if (fly){ setTimeout(poll, 50); setTimeout(windsockGround, 4000, true); }
  if (innerWidth < 820 && fly) $('panel').classList.remove('hide');
  if (fly && V2D.on){ const v = view2d(); V2D.follow = false; V2D.map.flyTo({center:v.c, zoom:v.z, duration:1200}); }
  else if (fly){ orbit = null; overview(); orbitNow = true; orbitAt = Date.now() + 2300; }
}
/* ---- airport picker: type a code, name or city, or scroll by region ---- */
{
  const dlg = $('aptDlg'), q = $('aptQ'), list = $('aptL'), norm = t => t.toLowerCase().replace(/[^a-z0-9 ]/g, '');
  const row = (a, sub) => { const b = document.createElement('button'), c = document.createElement('b'), n = document.createElement('span'), s = document.createElement('small');
    c.textContent = a.all ? 'ALL' : a.id; n.textContent = a.name; s.textContent = sub; n.append(s); b.append(c, n); if (a === APT) b.className = 'cur';
    b.onclick = () => { close(); if (a !== APT) setApt(a.id); }; return b; };
  const info = a => `${a.city} · ${Math.max(...a.rwys.map(r => r.len)).toLocaleString()} ft${a.twr ? ' · tower' : ''}${a.rwys.some(r => r.lgt) ? '' : ' · unlighted'}`;
  const draw = () => {
    const w = norm(q.value).split(' ').filter(Boolean); list.textContent = '';
    const hit = a => { const t = norm(`${a.id} ${a.faa} ${a.name} ${a.city}`); return w.every(x => t.includes(x)); };
    if (!w.length) list.append(row(AREA, 'Every airport on one map'));
    let n = 0;
    for (const g of ['West', 'Middle', 'East']){ const as = APT_LIST.filter(a => a.reg === g && hit(a)); if (!as.length) continue; n += as.length;
      const h = document.createElement('h5'); h.textContent = `${g.toUpperCase()} TENNESSEE`; list.append(h, ...as.map(a => row(a, info(a)))); }
    if (!n){ const d = document.createElement('div'); d.className = 'none'; d.textContent = 'No paved public airport in Tennessee matches that.'; list.append(d); }
  };
  const close = () => { dlg.hidden = true; $('apt').focus(); };
  const open = () => { q.value = ''; draw(); dlg.hidden = false; list.scrollTop = 0; if (!matchMedia('(pointer:coarse)').matches) q.focus(); };
  $('apt').onclick = open; $('aptX').onclick = close; q.oninput = draw;
  q.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter'){ e.preventDefault(); const b = list.querySelector('button'); if (b) b.click(); } if (e.key === 'Escape') close(); };
  dlg.addEventListener('click', e => { if (e.target === dlg) close(); });
  addEventListener('keydown', e => { if (e.key === 'Escape' && !dlg.hidden){ close(); e.stopImmediatePropagation(); } }, true);
}
addEventListener('hashchange', () => { const h = location.hash.slice(1).split('/')[0].toUpperCase(); if (h !== APT.id && (h === 'ALL' || AIRPORTS[h])) setApt(h); });
Object.assign(window.MEMV, {setApt, paveHeight, AIRPORTS, lights, beacons, papis, flashers, reils, GP, WXS, TG, apt:() => APT, snap:() => ({gen:GEN, n:lights.length, snapped:[...Array(lights.length).keys()].filter(i => lights.get(i)._snapped).length, pave:PAVE.size})});
setApt(APT.id, false); showLoader(APT); preloadModels();


