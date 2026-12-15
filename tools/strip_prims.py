#!/usr/bin/env python3
"""Drop mesh primitives from a .glb whose bounding box matches: strip_prims.py in.glb out.glb 'minx,miny,minz,maxx,maxy,maxz' [...]"""
import json, struct, sys
d = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); rest = d[20+n:]
boxes = [[float(v) for v in b.split(',')] for b in sys.argv[3:]]
def hit(a):
    mn, mx = a['min'], a['max']
    return any(all(abs(mn[i]-b[i]) < 0.02 and abs(mx[i]-b[3+i]) < 0.02 for i in range(3)) for b in boxes)
dropped = 0
for m in j['meshes']:
    keep = [p for p in m['primitives'] if not hit(j['accessors'][p['attributes']['POSITION']])]
    dropped += len(m['primitives']) - len(keep); m['primitives'] = keep
js = json.dumps(j).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
open(sys.argv[2], 'wb').write(out); print('dropped', dropped)
