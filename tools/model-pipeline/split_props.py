#!/usr/bin/env python3
"""Cut propellers out of a .glb's body mesh into their own spinning nodes.

split_props.py in.glb out.glb [--png check.png] name:cx,cy,cz:R:back:front [name:...]

Model frame is the site's: x left, y up, z forward. Every body triangle whose three corners lie inside the
cylinder around the hub (radius R, from cz-back to cz+front along z) moves to node <name>, whose translation
is the hub, with a child holding the geometry offset by -hub. The site spins <name> about z.
Only new index lists are written; the vertex data is shared, so the file barely grows.
"""
import json, struct, sys, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out'); ap.add_argument('props', nargs='+')
ap.add_argument('--png'); ap.add_argument('--mesh', type=int, default=0)
a = ap.parse_args()

d = open(a.src, 'rb').read()
n = struct.unpack('<I', d[12:16])[0]
j = json.loads(d[20:20 + n])
binlen = struct.unpack('<I', d[20 + n:24 + n])[0]
B = bytearray(d[28 + n:28 + n + binlen])

def acc(i):
    A = j['accessors'][i]; bv = j['bufferViews'][A['bufferView']]
    comp = {5126: 'f4', 5125: 'u4', 5123: 'u2', 5121: 'u1'}[A['componentType']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[A['type']]
    off = bv.get('byteOffset', 0) + A.get('byteOffset', 0); st = bv.get('byteStride', 0); sz = np.dtype(comp).itemsize * nc
    if st and st != sz:
        raw = np.frombuffer(bytes(B), dtype='u1', count=st * A['count'], offset=off).reshape(-1, st)
        return raw[:, :sz].copy().view(comp).reshape(-1, nc)
    return np.frombuffer(bytes(B), dtype=comp, count=A['count'] * nc, offset=off).reshape(-1, nc)

def add_indices(idx):
    idx = np.ascontiguousarray(idx.astype('<u4').ravel())
    while len(B) % 4: B.append(0)
    off = len(B); B.extend(idx.tobytes())
    j['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': idx.nbytes, 'target': 34963})
    j['accessors'].append({'bufferView': len(j['bufferViews']) - 1, 'componentType': 5125, 'count': int(idx.size), 'type': 'SCALAR'})
    return len(j['accessors']) - 1

props = []
for s in a.props:
    name, c, R, back, front = s.split(':')
    props.append((name, np.array([float(v) for v in c.split(',')]), float(R), float(back), float(front)))

mesh = j['meshes'][a.mesh]
newprims = {p[0]: [] for p in props}
moved = {p[0]: 0 for p in props}
dbg = []
for prim in mesh['primitives']:
    if prim.get('mode', 4) != 4: continue
    P = acc(prim['attributes']['POSITION'])
    T = acc(prim['indices']).reshape(-1, 3).astype(np.int64) if 'indices' in prim else np.arange(len(P)).reshape(-1, 3)
    keep = np.ones(len(T), bool)
    for name, c, R, back, front in props:
        V = P[T]                                              # (k,3,3)
        rad = np.hypot(V[..., 0] - c[0], V[..., 1] - c[1])
        dz = V[..., 2] - c[2]
        m = keep & np.all((rad < R) & (dz > -back) & (dz < front), axis=1)
        if m.any():
            q = dict(prim); q['indices'] = add_indices(T[m]); newprims[name].append(q)
            moved[name] += int(m.sum()); keep &= ~m
            dbg.append((V[m], True))
    if not keep.all():
        prim['indices'] = add_indices(T[keep])
    dbg.append((P[T[keep]], False))

parent = next((i for i, nd in enumerate(j['nodes']) if nd.get('name') == 'aircraft'), None)
root = j['scenes'][j.get('scene', 0)]['nodes']
for name, c, R, back, front in props:
    if not newprims[name]: print('!! nothing found for', name); continue
    j['meshes'].append({'name': name, 'primitives': newprims[name]})
    j['nodes'].append({'name': name + '_geom', 'mesh': len(j['meshes']) - 1, 'translation': [float(-v) for v in c]})
    j['nodes'].append({'name': name, 'translation': [float(v) for v in c], 'children': [len(j['nodes']) - 1]})
    (j['nodes'][parent].setdefault('children', []) if parent is not None else root).append(len(j['nodes']) - 1)

while len(B) % 4: B.append(0)
j['buffers'][0]['byteLength'] = len(B)
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B)
open(a.out, 'wb').write(out)
print('ok', moved)

if a.png:
    from PIL import Image, ImageDraw
    allv = np.vstack([v.reshape(-1, 3) for v, _ in dbg]); lo, hi = allv.min(0), allv.max(0)
    S = 600; ims = []
    for ax1, ax2, zsel in ((0, 1, True), (2, 1, False), (0, 2, False)):   # front (nose half), side, top
        sc = (S - 20) / max(hi[ax1] - lo[ax1], hi[ax2] - lo[ax2], 1e-6)
        im = Image.new('RGB', (S, S), 'white'); dr = ImageDraw.Draw(im)
        zcut = hi[2] - (hi[2] - lo[2]) * 0.4
        for V, isprop in sorted(dbg, key=lambda t: t[1]):
            for tri in V:
                if zsel and not isprop and tri[:, 2].max() < zcut: continue
                pts = [((v[ax1] - lo[ax1]) * sc + 10, S - ((v[ax2] - lo[ax2]) * sc + 10)) for v in tri]
                if isprop: dr.polygon(pts, fill=(230, 30, 30))
                else: dr.polygon(pts, outline=(170, 170, 170))
        ims.append(im)
    big = Image.new('RGB', (S * 3, S), 'white')
    for i, im in enumerate(ims): big.paste(im, (i * S, 0))
    big.save(a.png)
