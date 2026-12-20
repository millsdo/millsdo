// Paste into a browser console with HEIGHTS set to the contents of heights.txt; returns the airport-bldg.json text.
async function buildAirportBldg(HEIGHTS){
  const H = new Map(HEIGHTS.trim().split(',').map(s => { const [id, g, h, k] = s.split(':'); return [Number(id), {g:+g, h:+h, k:{t:'terminal', h:'hangar', i:'industrial'}[k]}]; }));
  const q = `[out:json][timeout:90];way(id:${[...H.keys()].join(',')});out geom;`;
  const r = await fetch('https://overpass-api.de/api/interpreter', {method:'POST', body:'data=' + encodeURIComponent(q)});
  const j = await r.json(), b = [];
  for (const e of j.elements){ const m = H.get(e.id); if (!m || !e.geometry) continue;
    b.push({r:e.geometry.map(p => [Math.round(p.lat*1e6), Math.round(p.lon*1e6)]), g:m.g, h:m.h, k:m.k}); }
  return JSON.stringify({v:1, src:'Footprints (c) OpenStreetMap contributors, ODbL; heights measured from Google 3D tiles', b});
}
