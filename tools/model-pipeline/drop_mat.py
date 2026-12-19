#!/usr/bin/env python3
"""Drop primitives whose material name matches a regex: drop_mat.py in.glb out.glb REGEX"""
import json, struct, sys, re
d = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); rest = d[20+n:]
rx = re.compile(sys.argv[3], re.I); dropped = 0
for m in j['meshes']:
    keep = [p for p in m['primitives'] if not ('material' in p and rx.search(j['materials'][p['material']].get('name','')))]
    dropped += len(m['primitives']) - len(keep); m['primitives'] = keep
js = json.dumps(j).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
open(sys.argv[2], 'wb').write(out); print('dropped', dropped)
