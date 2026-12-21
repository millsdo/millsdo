#!/usr/bin/env python3
"""Split rotor primitives out of a single-mesh .glb into spinning nodes.
split_rotor.py in.glb out.glb name:px,py,pz:i,j,k-l [name:...]
Each group becomes node <name> (translation = pivot) with a child holding the primitives offset by -pivot,
so the site can spin the part by setting <name>'s matrix to translate(pivot) * rotation."""
import json, struct, sys
d = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); rest = d[20+n:]
body = j['meshes'][0]['primitives']; take = set(); groups = []
for g in sys.argv[3:]:
    name, piv, idx = g.split(':'); piv = [float(v) for v in piv.split(',')]; ids = []
    for part in idx.split(','):
        a, _, b = part.partition('-'); ids += list(range(int(a), int(b or a) + 1))
    groups.append((name, piv, ids)); take |= set(ids)
root = j['scenes'][0]['nodes']
for name, piv, ids in groups:
    j['meshes'].append({'name': name, 'primitives': [body[i] for i in ids]})
    j['nodes'].append({'name': name + '_geom', 'mesh': len(j['meshes']) - 1, 'translation': [-v for v in piv]})
    j['nodes'].append({'name': name, 'translation': piv, 'children': [len(j['nodes']) - 1]})
    root.append(len(j['nodes']) - 1)
j['meshes'][0]['primitives'] = [p for i, p in enumerate(body) if i not in take]
js = json.dumps(j).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
open(sys.argv[2], 'wb').write(out); print('ok', [(g[0], len(g[2])) for g in groups])
