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
  for (const rd of roads){ for (const p of rd.pts) p.h = blendGround(p.lat, p.lon); roadOk(rd); }
  for (const w of WS){ w.g = groundAt(w.lat, w.lon); wsPlace(w); }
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
    } else if (nb) for (let k=0; k<nb/2; k++){ const w = lat0 + (k - (nb/2-1)/2)*4; box(dist, w, gs-0.25); box(end.e.vf || dist + 91, w, gs+0.25); }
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
//@@SNAPROADS
function roadOk(rd){ rd.cart = null; rd.ok = true; for (const d of rd.pool || []) for (const c of d.cars) c.p.show = c.on; }
// Ground heights measured under one road: fill the gaps, then take the lower edge so a tree or a bridge over the road doesn't lift
// it (no road climbs more than about 12%)
function roadHeights(rd, H){
  const n = H.length, at = rd.cum, good = []; for (let i = 0; i < n; i++) if (Number.isFinite(H[i])) good.push(i);
  if (!good.length) return null;
  const h = H.map((v, i) => { if (Number.isFinite(v)) return v; const b = good.find(k => k > i), a = good.findLast(k => k < i);
    return a == null ? H[b] : b == null ? H[a] : H[a] + (H[b] - H[a])*(at[i] - at[a])/Math.max(1, at[b] - at[a]); });
  for (let i = 1; i < n; i++) h[i] = Math.min(h[i], h[i-1] + 0.5 + 0.12*(at[i] - at[i-1]));
  for (let i = n - 2; i >= 0; i--) h[i] = Math.min(h[i], h[i+1] + 0.5 + 0.12*(at[i+1] - at[i]));
  return h;
}
async function snapRoads(){ // seat the roads on the real 3D ground once tiles are up, nearest to the airport first
  const mine = roadsFor, all = roads, ok = rds => { for (const rd of rds) roadOk(rd); };
  if (!REAL || !CONFIG.GOOGLE_KEY) return ok(all);
  for (let w = 0; w < 40 && !tilesReady && !backupGround; w++) await new Promise(r => setTimeout(r, 1000));
  if (roadsFor !== mine) return;
  if (backupGround){ for (const rd of all) for (const p of rd.pts) p.h = blendGround(p.lat, p.lon); return ok(all); }
  if (mine === 'KMEM'){ await loadBaked(); if (roadsFor !== mine) return;
    for (const rd of all) for (const p of rd.pts){ const h = baked(p.lat, p.lon); if (h != null && Math.abs(h - p.h) < 40) p.h = h; }
    return ok(all); }
  // measured on an earlier visit: use those right away
  const ck = 'tnRoadH_v1_' + mine, nv = all.reduce((a, rd) => a + rd.pts.length, 0), sig = nv + ':' + Math.round(all.reduce((a, rd) => a + rd.len, 0));
  try{ const c = JSON.parse(localStorage.getItem(ck) || 'null');
    if (c && c.sig === sig && c.h.length === nv){ let k = 0; for (const rd of all){ const v = c.h.slice(k, k += rd.pts.length); if (v[0] == null) continue; rd.pts.forEach((p, i) => { p.h = v[i]/10; }); roadOk(rd); } }
  }catch(e){}
  const near = rd => Math.min(mDist(rd.pts[0], APT), mDist(rd.pts[rd.pts.length >> 1], APT), mDist(rd.pts[rd.pts.length-1], APT));
  const todo = all.filter(rd => !rd.ok).map(rd => [near(rd), rd]).sort((a, b) => a[0] - b[0]).map(x => x[1]); if (!todo.length) return;
  for (let i = 0; i < todo.length;){
    const batch = []; let n = 0; while (i < todo.length && (!n || n + todo[i].pts.length <= 120)){ n += todo[i].pts.length; batch.push(todo[i++]); }
    // background work only: wait until the view on screen has finished loading, so road measurements never compete with the 3D scene
    await viewIdle(); if (roadsFor !== mine || backupGround) return;
    try{ const P = batch.flatMap(rd => rd.pts), res = await scene.sampleHeightMostDetailed(P.map(p => Cesium.Cartographic.fromDegrees(p.lon, p.lat)), sampleExcl());
      if (roadsFor !== mine || backupGround) return;
      let k = 0; for (const rd of batch){ const H = rd.pts.map(p => { const c = res[k++]; return c && Number.isFinite(c.height) && Math.abs(c.height - p.h) < 500 ? c.height : NaN; });
        const h = roadHeights(rd, H); if (h){ rd.pts.forEach((p, j) => { p.h = h[j]; }); roadOk(rd); } }
    }catch(e){ await new Promise(r => setTimeout(r, 1000)); }
  }
  try{ localStorage.setItem(ck, JSON.stringify({sig, h:all.flatMap(rd => rd.pts.map(p => rd.ok ? Math.round(p.h*10) : null))})); }catch(e){}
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
// The outline and the airport dots belong to the picture from high up. Close in, looking across the ground, they hang in the sky, so
// they go away below about 50 km (with a gap between off and on, so they don't flicker at the edge)
let MARKS = false;
function stateMarks(){ const on = !!APT.all && cam.positionCartographic.height > (MARKS ? 45000 : 55000);
  if (on !== MARKS){ MARKS = on; for (const e of [...APT_ENTS, ...BORDER.ents]) e.show = on; } }
scene.preRender.addEventListener(stateMarks);
fetch('/tn/data/border.json?v=1').then(r => r.ok ? r.json() : null).then(j => { if (!j) return; BORDER.rings = j;
  for (const r of j){ const p = []; for (let i = 0; i < r.length; i += 2) p.push(r[i], r[i+1], 900);
    const c = C('#f2c46b'); BORDER.ents.push(viewer.entities.add({show:MARKS, polyline:{positions:Cesium.Cartesian3.fromDegreesArrayHeights(p), width:3, arcType:Cesium.ArcType.NONE, material:c, depthFailMaterial:c}})); }
  border2d(); }).catch(() => {});
// the three Grand Divisions (West, Middle, East), along the county lines set in state law: dashed, so they read as lighter than the state line
const DIVS = {lines:null, names:[['WEST TENNESSEE',-89.15,34.72],['MIDDLE TENNESSEE',-86.9,34.72],['EAST TENNESSEE',-83.5,34.86]]};
fetch('/tn/data/divisions.json?v=1').then(r => r.ok ? r.json() : null).then(j => { if (!j) return; DIVS.lines = j;
  const c = C('#f1ede6').withAlpha(0.75), dash = new Cesium.PolylineDashMaterialProperty({color:c, gapColor:Cesium.Color.TRANSPARENT, dashLength:14});
  for (const r of j){ const p = []; for (let i = 0; i < r.length; i += 2) p.push(r[i], r[i+1], 900);
    BORDER.ents.push(viewer.entities.add({show:MARKS, polyline:{positions:Cesium.Cartesian3.fromDegreesArrayHeights(p), width:2, arcType:Cesium.ArcType.NONE, material:dash, depthFailMaterial:dash}})); }
  for (const [t, lon, lat] of DIVS.names) BORDER.ents.push(viewer.entities.add({show:MARKS, position:Cesium.Cartesian3.fromDegrees(lon, lat, 900),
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
  stateMarks();
  border2d();
  infoDraw(); WX.key = ''; renderNas(); renderList(); updateWx(); windsockWind(); loadRoads(APT); updateDaylight();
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
//@@INFOCSS
#bInfo{font-size:13px;font-weight:700;min-height:32px;padding:5px 12px;border-radius:9px;color:var(--amb);border-color:rgba(242,196,107,.45);white-space:nowrap}
#bInfo.on{color:#16161a;border-color:var(--amb)}
#ainf{top:66px;bottom:auto;max-height:calc(100vh - 166px);z-index:7;background:rgba(18,18,22,.98);animation:ainfIn .22s ease-out}
@keyframes ainfIn{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){#ainf{animation:none}}
#ainf .sc{flex:0 1 auto;min-height:0} #ainf .hd{padding-right:44px;flex:none} #ainf .bt{flex:none} #ainf .hd .al{font-size:15px;font-weight:700} #ainf .hd .op{margin-top:2px;line-height:1.45}
#ainf .ph{aspect-ratio:340/190;overflow:hidden} #ainf .ph img{height:100%;object-fit:cover} #ainf .ph svg{position:absolute;inset:0;width:100%;height:100%}
#ainf .big{display:grid;grid-template-columns:repeat(3,1fr);text-align:center;padding:12px 6px;gap:4px}
#ainf .big b{display:block;font-size:20px;font-weight:800;color:var(--amb);line-height:1.15} #ainf .big span{font-size:10px;color:var(--dim);letter-spacing:.3px}
#ainf .gr .v{font-size:13px;line-height:1.4} #ainf .gr .v small{display:block;font-weight:400;color:var(--dim);font-size:11px}
#ainf .dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
#ainf .tags{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px 12px} #ainf .tags span{font-size:11px;padding:3px 8px;border-radius:20px;background:#25252c;border:1px solid var(--line)}
#ainf .fq{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;padding:10px 14px 12px;font-size:13px} #ainf .fq span{color:var(--dim);font-size:12px} #ainf .fq b{text-align:right}
#ainf .v small{margin-top:3px} #ainf .v small b{color:var(--amb)} #ainf .v small u{color:#ffb347;text-decoration:none;font-weight:700}
#ainf .rk{padding:10px 14px 4px;font-size:11px;line-height:1.5} #ainf .rk p{margin:0 0 8px} #ainf .src a{color:var(--amb)}
#ainf .src{padding:8px 14px 12px;font-size:10px;color:var(--dim);line-height:1.5}
#ainf .bt a{display:flex;align-items:center;justify-content:center;color:var(--ink);text-decoration:none;padding:10px 2px;font:600 12px "JetBrains Mono",monospace} #ainf .bt a:hover{color:var(--amb)}
#ainf .hd .x{width:36px;height:36px;min-height:0;padding:0;right:6px;top:6px}
@media (max-width:820px){#ainf{left:0;right:0;width:auto;top:auto;bottom:0;max-height:74vh;z-index:25;border-radius:16px 16px 0 0;padding-bottom:env(safe-area-inset-bottom)} #bInfo{font-size:12px;min-height:30px;padding:4px 9px} #top>button{padding:6px 8px;font-size:12px}
  @keyframes ainfIn{from{transform:translateY(40px);opacity:0}to{transform:none;opacity:1}}}
//@@INFO
/* ===================== AIRPORT INFO CARD ===================== */
// A pilot's quick look at the field: current weather worked out against its runways, frequencies, runway details and services.
// Facts come from the FAA airport record (ap.inf and the runway ends)
var INFO = {open:false, html:''};      // var: the first airport is set up before this line runs
const SVC = {INSTR:'Flight instruction', RNTL:'Aircraft rental', CHTR:'Charter', AMB:'Air ambulance', CARGO:'Cargo', AFRT:'Air freight', PAJA:'Parachute jumping', AGRI:'Ag ops', GLD:'Glider ops', TOW:'Glider tow', SALES:'Aircraft sales', SURV:'Aerial survey', AVNCS:'Avionics'};
const FUEL = {'100':'100', '100LL':'100LL', A:'Jet A', 'A+':'Jet A+', 'A++':'Jet A++', 'A1+':'Jet A-1+', MOGAS:'MOGAS'};
const DIRW = {N:'north', NE:'northeast', E:'east', SE:'southeast', S:'south', SW:'southwest', W:'west', NW:'northwest'};
const longest = ap => Math.max(...ap.rwys.map(r => r.len));
const zoneOf = ap => ap.tz === 'E' ? 'America/New_York' : 'America/Chicago';
const clockAt = (t, ap) => new Intl.DateTimeFormat('en-US', {hour:'numeric', minute:'2-digit', timeZone:zoneOf(ap)}).format(t);
// Sunrise and sunset (NOAA's short formula, good to about a minute) for the airport's own calendar day
function sunTimes(ap){
  const [y, m, d] = new Intl.DateTimeFormat('en-CA', {timeZone:zoneOf(ap)}).format(new Date()).split('-').map(Number), day = Date.UTC(y, m-1, d);
  const at = rise => { let min = 720 - 4*ap.lon;
    for (let i = 0; i < 2; i++){ const g = 2*Math.PI/365*((day - Date.UTC(y, 0, 1))/864e5 + (min/60 - 12)/24);
      const eq = 229.18*(0.000075 + 0.001868*Math.cos(g) - 0.032077*Math.sin(g) - 0.014615*Math.cos(2*g) - 0.040849*Math.sin(2*g));
      const dec = 0.006918 - 0.399912*Math.cos(g) + 0.070257*Math.sin(g) - 0.006758*Math.cos(2*g) + 0.000907*Math.sin(2*g) - 0.002697*Math.cos(3*g) + 0.00148*Math.sin(3*g), la = ap.lat*D2R;
      const ha = Math.acos(Math.cos(90.833*D2R)/(Math.cos(la)*Math.cos(dec)) - Math.tan(la)*Math.tan(dec))/D2R; min = 720 - 4*(ap.lon + (rise ? ha : -ha)) - eq; }
    return new Date(day + (min + 0.5)*60000); };
  return [at(true), at(false)];
}
const CATC = {VFR:'#3ddc6a', MVFR:'#58a6ff', IFR:'#ff5b4d', LIFR:'#e070ff'};
const rwyHdg = (p, q) => brgTo(p.lat, p.lon, q);
// Runway ends with the most headwind (parallels together), worked in true degrees: both the METAR wind and the surveyed runway are true
function windRwys(ap, o){
  if (o.wspd == null || !/^\d+$/.test(o.wdir || '') || o.wspd < 1) return null;
  const e = ap.rwys.flatMap(r => [[r.a, r.b, r], [r.b, r.a, r]]).map(([p, q, r]) => { const d = angDiff(+o.wdir, rwyHdg(p, q))*D2R; return {id:p.id, h:o.wspd*Math.cos(d), x:o.wspd*Math.sin(d), len:r.len}; }).sort((a, b) => b.h - a.h);
  const top = e.filter(x => x.h > e[0].h - 0.6 && Math.sign(x.x) === Math.sign(e[0].x)), x = Math.round(Math.abs(e[0].x));
  return {ids:top.sort((a, b) => b.len - a.len).map(x => x.id).join(', '), txt:`${Math.round(e[0].h)} kt headwind${x ? `, ${x} kt ${e[0].x > 0 ? 'right' : 'left'} crosswind` : ', no crosswind'}`};
}
// Density altitude: pressure altitude from the altimeter setting, plus 120 ft for each °C above standard
function densityAlt(ap, o){ if (o.temp == null || o.altim == null) return null; const pa = ap.elevFt + (29.92 - o.altim)*1000; return Math.round((pa + 120*(o.temp - (15 - 1.98*pa/1000)))/10)*10; }
function infoPhoto(ap){        // aerial photo with the runways traced on it
  const la = ap.rwys.flatMap(r => [r.a.lat, r.b.lat]), lo = ap.rwys.flatMap(r => [r.a.lon, r.b.lon]), c = {lat:(Math.min(...la) + Math.max(...la))/2, lon:(Math.min(...lo) + Math.max(...lo))/2}, k = Math.cos(c.lat*D2R), W = 680, H = 380;
  const half = Math.max((Math.max(...la) - c.lat)*1.36, (Math.max(...lo) - c.lon)*k*1.2*H/W, 0.0045), dx = half*W/H/k;
  const X = p => (W/2 + (p.lon - c.lon)/dx*W/2).toFixed(1), Y = p => (H/2 - (p.lat - c.lat)/half*H/2).toFixed(1);
  const lbl = (p, q) => { const ux = (p.lon - q.lon)*k, uy = p.lat - q.lat, L = Math.hypot(ux, uy); return `<text x="${(+X(p) + ux/L*22).toFixed(1)}" y="${(+Y(p) - uy/L*22 + 7).toFixed(1)}">${esc(p.id)}</text>`; };
  return `<img alt="Aerial photo of ${esc(ap.name)}" src="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=${(c.lon-dx).toFixed(5)},${(c.lat-half).toFixed(5)},${(c.lon+dx).toFixed(5)},${(c.lat+half).toFixed(5)}&bboxSR=4326&imageSR=3857&size=${W},${H}&format=jpg&f=image">
    <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><g stroke="#f2c46b" stroke-width="5" stroke-linecap="round" opacity=".9">${ap.rwys.map(r => `<line x1="${X(r.a)}" y1="${Y(r.a)}" x2="${X(r.b)}" y2="${Y(r.b)}"/>`).join('')}</g>
    <g fill="#fff" stroke="#000" stroke-width="5" paint-order="stroke" font-family="JetBrains Mono,monospace" font-weight="800" font-size="20" text-anchor="middle">${ap.rwys.map(r => lbl(r.a, r.b) + lbl(r.b, r.a)).join('')}</g></svg><div class="cr">Photo © Esri, Maxar</div>`;
}
const cell = (k, v, sub, wide) => `<div${wide ? ' class="w"' : ''}><div class="k">${k}</div><div class="v">${v}${sub ? `<small>${sub}</small>` : ''}</div></div>`;
const nfmt = n => Math.round(n).toLocaleString();
function infoCount(){ let inn = 0, out = 0, gnd = 0;
  for (const a of ac.values()){ if (isVehicle(a) || (!APT.all && !a.mem)) continue; if (a.ground) gnd++; else if (/FINAL|DESCENT/.test(a.phase)) inn++; else if (a.phase === 'CLIMB') out++; }
  return {inn, out, gnd}; }
function infoState(){          // the card for the whole state
  const by = (f, d = -1) => [...APT_LIST].sort((a, b) => d*(f(a) - f(b)))[0], L = by(longest), S = by(longest, 1), hi = by(a => a.elevFt), lo = by(a => a.elevFt, 1), n = infoCount(), cnt = f => APT_LIST.filter(f).length, fuel = re => cnt(a => (a.inf.fuel || []).some(x => re.test(x)));
  const ils = cnt(a => a.rwys.some(r => [r.a, r.b].some(e => e.ils && e.ils[0] !== 'LOC'))), id = a => `${esc(a.id)} ${esc(a.name)}`;
  return `<div class="hd"><span class="cs">TENNESSEE</span><div class="al">74 paved public-use airports</div><button class="x" aria-label="Close" id="infX">✕</button></div>
  <div class="sc"><div class="big"><div><b>${APT_LIST.length}</b><span>AIRPORTS</span></div><div><b>${cnt(a => a.inf.twr)}</b><span>TOWERED</span></div><div><b>${ils}</b><span>WITH ILS</span></div></div>
  <h5>TRAFFIC NOW</h5><div class="gr">${cell('ARRIVING', n.inn)}${cell('DEPARTING', n.out)}</div>
  <h5>FUEL &amp; TRAINING</h5><div class="gr">${cell('100LL', `${fuel(/^100LL/)} fields`)}${cell('JET A', `${fuel(/^A/)} fields`)}${cell('FLIGHT INSTRUCTION', `${cnt(a => (a.inf.svc || []).includes('INSTR'))} fields`)}${cell('WEATHER STATION', `${cnt(a => a.awos)} fields`, 'AWOS or ASOS')}</div>
  <h5>EXTREMES</h5><div class="gr">${cell('LONGEST RUNWAY', id(L), nfmt(longest(L)) + ' ft', 1)}${cell('SHORTEST', id(S), nfmt(longest(S)) + ' ft', 1)}${cell('HIGHEST FIELD', id(hi), nfmt(hi.elevFt) + ' ft MSL', 1)}${cell('LOWEST FIELD', id(lo), nfmt(lo.elevFt) + ' ft MSL', 1)}</div>
  <div class="src">FAA airport data, effective 24 Dec 2026. Not for flight planning.</div></div>`;
}
function rwyCell(r){
  const SF = r.sfc.split('-').map(x => ({ASPH:'asphalt', CONC:'concrete', PEM:'asphalt'}[x] || x.toLowerCase())).join('/'), LG = {HIGH:'HIRL', MED:'MIRL', LOW:'LIRL', NSTD:'nonstandard lights'};
  const end = e => { const x = [e.ils && `${e.ils[0]}${e.ils[1] ? ' CAT ' + e.ils[1] : ''} ${e.ils[2]}`, e.app, e.tdz && 'TDZL', e.reil && 'REIL', e.papi && `${{P:'PAPI', V:'VASI', S:'SAVASI'}[e.vt]} ${e.gs.toFixed(2)}° (${e.side})`, e.dt && `displaced ${nfmt(e.dt/0.3048)} ft`, e.tp && (e.tp === 'R' ? '<u>right traffic</u>' : 'left traffic'), e.ob && `obstacle: ${esc(e.ob[0])}, ${e.ob[1]} ft, ${nfmt(e.ob[2])} ft from thr`].filter(Boolean);
    return x.length ? `<small><b>${esc(e.id)}</b> ${x.join(' · ')}</small>` : ''; };
  return `<div class="w"><div class="k">RWY ${esc(r.a.id)}/${esc(r.b.id)}</div><div class="v">${nfmt(r.len)} x ${r.wft} ft<small>${SF}${r.grv ? ', grooved' : ''}${r.cond ? `, ${esc(r.cond)} condition` : ''} · ${r.lgt ? LG[r.lgt] : 'unlighted'}${r.cl ? ', centerline lights' : ''}</small>${end(r.a)}${end(r.b)}</div></div>`;
}
function infoHtml(ap){
  const f = ap.inf, n = infoCount(), [up, dn] = sunTimes(ap), now = Date.now(), cur = WXS.cur && WXS.cur.id === ap.id ? WXS.cur : null, o = cur && cur.o, own = cur && (cur.stn === ap.id || cur.stn === 'K' + ap.faa);
  const da = o ? densityAlt(ap, o) : null, wr = o ? windRwys(ap, o) : null, zulu = new Date(now).toISOString().slice(11, 16).replace(':', '') + 'Z';
  const badge = f.cls ? `CLASS ${f.cls}${f.cls === 'D' ? ' WHEN TOWER OPEN' : ''}` : 'NON-TOWERED';
  const where = f.mi ? `${f.mi} NM ${f.dir} of ${esc(ap.city)}` : esc(ap.city);
  const fuel = (f.fuel || []).map(x => FUEL[x] || x).join(', '), svc = [...new Set((f.svc || []).map(x => SVC[x] || x))];
  const fix = f.af || f.pp ? [f.af && `Airframe ${f.af.toLowerCase()}`, f.pp && `powerplant ${f.pp.toLowerCase()}`].filter(Boolean).join(', ') : '', park = [f.tie && 'tie-downs', f.hgr && 'hangars'].filter(Boolean).join(', ');
  const o2 = [f.o2b && `bottled ${f.o2b.toLowerCase()}`, f.o2k && `bulk ${f.o2k.toLowerCase()}`].filter(Boolean).join(', '), cap = t => t.charAt(0).toUpperCase() + t.slice(1);
  const nas = ap.big && NAS.data && !NAS.err ? $('nasTtl').textContent.replace(/^[^:]*:\s*/, '') : '', ceil = o && o.ceiling, lay = o ? o.clouds.map(c => `${c.cover} ${c.base.toLocaleString()}`).join(', ') : '';
  const wind = !o || o.wspd == null ? 'N/A' : o.wspd === 0 ? 'Calm' : `${o.wdir === 'VRB' ? 'Variable' : o.wdir + '°'} at ${o.wspd}${o.wgst ? ' G' + o.wgst : ''} kt`;
  const rmk = [...(ap.closed ? [`RWY ${ap.closed.join(', ')} CLSD`] : []), ...(ap.lgtNote ? [ap.lgtNote] : []), ...(f.rmk || [])];
  return `<div class="hd"><span class="cs">${esc(ap.id)}</span><span class="bd">${badge}</span><div class="al">${esc(ap.name)}</div><div class="op">${where} · ${esc(f.cty)} County</div><button class="x" aria-label="Close" id="infX">✕</button></div>
  <div class="sc"><div class="ph">${infoPhoto(ap)}</div>
  <div class="big"><div><b>${nfmt(longest(ap))}</b><span>LONGEST RWY, FT</span></div><div><b>${nfmt(ap.elevFt)}</b><span>FIELD ELEV, MSL</span></div><div><b>${da == null ? 'N/A' : nfmt(da)}</b><span>DENSITY ALT, FT</span></div></div>
  <h5>CURRENT CONDITIONS</h5><div class="gr">
    ${o ? `${cell('CATEGORY', `<i class="dot" style="background:${CATC[o.cat]}"></i>${o.cat}`, `${own ? '' : 'Nearest station: '}${esc(cur.stn || '')}${o.time ? ' at ' + o.time : ''}`)}${cell('WIND', wind)}
    ${cell('VISIBILITY', o.visTxt ? esc(o.visTxt) + ' SM' : 'N/A', o.wx ? esc(o.wx) : '')}${cell('CEILING', ceil ? `${ceil.cover} ${ceil.base.toLocaleString()} ft` : 'None', o.clouds.length > 1 || (!ceil && lay) ? lay : o.clear ? 'Sky clear' : '')}
    ${cell('TEMP / DEWPOINT', o.temp != null ? `${o.temp}° / ${o.dewp ?? '--'}°C` : 'N/A')}${cell('ALTIMETER', o.altim != null ? o.altim.toFixed(2) : 'N/A')}
    ${cell('WIND FAVORS', wr ? `RWY ${esc(wr.ids)}` : o.wspd == null ? 'N/A' : o.wspd === 0 ? 'Calm, no preference' : 'Variable wind', wr ? wr.txt : '', 1)}` : cell('METAR', 'No report available', '', 1)}
    ${cell('LOCAL / ZULU', clockAt(now, ap), zulu)}${cell('SUNRISE / SUNSET', `${clockAt(up, ap).replace(/ .M/, '')} / ${clockAt(dn, ap).replace(/ .M/, '')}`, `Night currency from ${clockAt(+dn + 36e5, ap)}`)}
    ${cell('TRAFFIC', `${n.inn} arriving · ${n.out} departing`, `${n.gnd} on the ground (ADS-B)`, 1)}${nas ? cell('FAA DELAYS', esc(cap(nas)), '', 1) : ''}</div>
  <h5>FREQUENCIES</h5><div class="fq">${f.fq.map(([l, v]) => `<span>${l}</span><b>${v.map(esc).join(', ')}</b>`).join('')}</div>
  <h5>${ap.rwys.length > 1 ? 'RUNWAYS' : 'RUNWAY'}</h5><div class="gr">${ap.rwys.map(rwyCell).join('')}</div>
  <h5>FBO &amp; SERVICES</h5><div class="gr">${cell('FUEL', fuel || 'None listed')}${cell('PARKING', park ? cap(park) : 'None listed')}${fix ? cell('MAINTENANCE', fix) : ''}${o2 ? cell('OXYGEN', cap(o2)) : ''}${f.fee != null ? cell('LANDING FEE', f.fee ? 'Yes' : 'No') : ''}${cell('BEACON', ap.bcn ? 'White-green' : 'None')}</div>
  ${svc.length ? `<div class="tags">${svc.map(t => `<span>${esc(t)}</span>`).join('')}</div>` : ''}
  ${rmk.length ? `<h5>REMARKS</h5><div class="rk">${rmk.map(t => `<p>${esc(t)}</p>`).join('')}</div>` : ''}
  <div class="src">FAA airport data, effective 24 Dec 2026.${ap.priv ? ' Privately owned, open to the public.' : ''} <a target="_blank" rel="noopener" href="https://www.google.com/maps/dir/?api=1&destination=${ap.lat.toFixed(5)},${ap.lon.toFixed(5)}">Driving directions</a><br>Check NOTAMs and the Chart Supplement. Not for flight planning or navigation.</div></div>
  <div class="bt"><button id="infO">Fly over</button><button id="infT">${ap.twr ? 'Tower' : 'Field view'}</button><button id="inf2">2D map</button><a id="infD" target="_blank" rel="noopener" href="https://www.airnav.com/airport/${encodeURIComponent(ap.id)}">AirNav</a></div>`;
}
function infoDraw(){
  if (!INFO || !INFO.open) return; const box = $('ainf'), html = APT.all ? infoState() : infoHtml(APT); if (html === INFO.html) return;
  const same = INFO.id === APT.id, sc = box.querySelector('.sc'), top = same && sc ? sc.scrollTop : 0, ph = same && box.querySelector('.ph'), foc = document.activeElement && box.contains(document.activeElement) ? document.activeElement.id : '';
  box.innerHTML = html; INFO.html = html; INFO.id = APT.id;
  if (ph) box.querySelector('.ph').replaceWith(ph);          // keep the loaded photo (no flicker)
  box.querySelector('.sc').scrollTop = top; if (foc && $(foc)) $(foc).focus({preventScroll:true});
  const on = (id, f) => { if ($(id)) $(id).onclick = f; }, phone = innerWidth <= 820;
  on('infX', () => { infoClose(); $('bInfo').focus(); });
  on('infO', () => { if (V2D.on) exit2d(); exitTowerLook(); overview(); orbitNow = true; orbitAt = Date.now() + 2300; if (phone) infoClose(); });
  on('infT', () => { if (V2D.on) exit2d(); if (phone) infoClose(); towerView(); });
  on('inf2', () => { if (!V2D.on) enter2d(); if (phone) infoClose(); });
}
function infoOpen(){ if (selected) deselect(); INFO.open = true; INFO.html = ''; INFO.id = null; $('wx').classList.remove('open'); $('wx').setAttribute('aria-expanded', 'false'); $('ainf').hidden = false; $('bInfo').classList.add('on'); $('bInfo').setAttribute('aria-expanded', 'true'); $('aptTip').hidden = true; infoDraw(); }
function infoClose(){ if (!INFO || !INFO.open) return; INFO.open = false; $('ainf').hidden = true; $('bInfo').classList.remove('on'); $('bInfo').setAttribute('aria-expanded', 'false'); }
$('bInfo').onclick = () => INFO.open ? infoClose() : infoOpen();
addEventListener('keydown', e => { if (e.key === 'Escape' && INFO.open) infoClose(); });
setInterval(infoDraw, 3000);
