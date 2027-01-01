#!/usr/bin/env python3
"""straight_tail.py tailless_be35.glb out.glb : V-tail Bonanza -> straight-tail Bonanza (BE33, BE36), run before split_props.py.

Input is the BE35 composed without its tail parts. This lengthens the fuselage behind the cabin, adds a third side
window, and builds a fin with dorsal fillet and a tailplane from simple airfoil sections.
Real A36: 8.38 m long, 10.21 m span. The sites draw it at 1.06, so here it is 7.9 m long and 9.64 m span.
Model frame: x left, y up, z forward.
"""
import json, struct, sys
import numpy as np
ADD, Z1, Z0 = 0.375, -0.20, -1.20      # metres added between these two stations
d = open(sys.argv[1], 'rb').read()
n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = bytearray(d[28 + n:])
def view(i, t='<f4', w=3):
    A = j['accessors'][i]; v = j['bufferViews'][A['bufferView']]; assert not v.get('byteStride')
    a = np.frombuffer(B, t, A['count'] * w, v.get('byteOffset', 0) + A.get('byteOffset', 0))
    return a.reshape(-1, w) if w > 1 else a
k = 1 + ADD / (Z1 - Z0)
def warp(z): return np.where(z > Z1, z, np.where(z > Z0, Z1 + (z - Z1) * k, z - ADD)) + ADD / 2
done, skin = set(), []
for m in j['meshes']:
    for p in m['primitives']:
        a, b = p['attributes']['POSITION'], p['attributes']['NORMAL']
        if a not in done:
            done.add(a); P, N = view(a), view(b); z = P[:, 2].astype(float).copy()
            M = N.astype(float); M[:, 2] /= np.where((z < Z1) & (z > Z0), k, 1); M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
            P[:, 2] = warp(z); N[:] = M
            j['accessors'][a]['min'] = P.min(0).tolist(); j['accessors'][a]['max'] = P.max(0).tolist()
        if p.get('material') == 0:
            ct = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[j['accessors'][p['indices']]['componentType']]
            skin.append(view(a)[view(p['indices'], ct, 1).astype(int)].reshape(-1, 3, 3).astype(float))
skin = np.vstack(skin)
new = {}                               # material -> triangles
def tri(mat, *t): new.setdefault(mat, []).extend(t)
def foil(c):                           # symmetric section: (fraction back from the nose, half thickness)
    return 2.97 * np.sqrt(c) - 1.26 * c - 3.516 * c**2 + 2.843 * c**3 - 1.036 * c**4
C = (1 - np.cos(np.linspace(0, np.pi, 13))) / 2
def loop(le, te, half):                # closed outline: up one side, back down the other, as (z, offset)
    z = le + (te - le) * C; h = half * foil(C)
    return np.concatenate([np.stack([z, h], 1), np.stack([z, -h], 1)[-2:0:-1]])
def loft(rows, to3, colour):           # rows: (station, le, te, half thickness)
    L = [to3(s, loop(a, b, h)) for s, a, b, h in rows]
    for i in range(len(L) - 1):
        q = len(L[i])
        for e in range(q):
            f = (e + 1) % q; tri(colour(rows[i][0], rows[i + 1][0]), (L[i][e], L[i][f], L[i + 1][f]), (L[i][e], L[i + 1][f], L[i + 1][e]))
    c = L[-1].mean(0); [tri(colour(rows[-1][0], rows[-1][0]), (L[-1][e], L[-1][(e + 1) % len(L[-1])], c)) for e in range(len(L[-1]))]
T = skin[:, :, 2].min()                # back end of the tail cone
# fin: swept, with the dorsal fillet running forward along the spine
Y0, YT = 1.42, 2.42
rows = []
for y in np.concatenate([np.linspace(Y0, 1.95, 9), np.linspace(2.0, YT - .04, 8), [YT - .012, YT]]):
    f = (y - 1.55) / (YT - 1.55); le = T + 1.34 - .92 * f; te = T + .0 - .20 * f
    if y < 1.93: le += .95 * ((1.93 - max(y, 1.55)) / .38) ** 2.2
    r = 1 if y <= YT - .04 else (.55 if y < YT else .12)
    if r < 1: le -= .04 * (1 - r); te += .03 * (1 - r)
    rows.append((y, le, te, min(.055, .05 * (le - te)) * r))
RED_FIN = 2.20
loft(rows, lambda s, l: np.stack([l[:, 1], np.full(len(l), s), l[:, 0]], 1), lambda a, b: 'red' if a >= RED_FIN else 'white')
# tailplane, both sides
for sg in (1, -1):
    rows = []
    for x in np.concatenate([np.linspace(0, 1.5, 7), np.linspace(1.52, 1.72, 4), [1.745, 1.76]]):
        f = x / 1.76; le = T + 1.02 - .36 * f; te = T + .10 + .06 * f
        r = 1 if x <= 1.72 else (.55 if x < 1.76 else .12)
        if r < 1: le -= .05 * (1 - r); te += .03 * (1 - r)
        rows.append((x, le, te, .05 * (le - te) * r))
    loft(rows, lambda s, l, sg=sg: np.stack([np.full(len(l), s * sg), 1.47 + l[:, 1], l[:, 0]], 1), lambda a, b: 'red' if a >= 1.5 else 'white')
# third side window, laid just outside the skin
def side(z, y):
    a, b, c = skin[:, 0], skin[:, 1], skin[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 2] - c[:, 2]) + (c[:, 2] - b[:, 2]) * (a[:, 1] - c[:, 1])
    with np.errstate(all='ignore'):
        u = ((b[:, 1] - c[:, 1]) * (z - c[:, 2]) + (c[:, 2] - b[:, 2]) * (y - c[:, 1])) / den
        v = ((c[:, 1] - a[:, 1]) * (z - c[:, 2]) + (a[:, 2] - c[:, 2]) * (y - c[:, 1])) / den
        w = 1 - u - v
    ok = (u > -1e-6) & (v > -1e-6) & (w > -1e-6) & np.isfinite(u)
    return (u[ok] * a[ok, 0] + v[ok] * b[ok, 0] + w[ok] * c[ok, 0]).max()
zf, zb, yb, yt = .18 + ADD / 2, -.32 + ADD / 2, 1.465, 1.86
G = np.linspace(-1, 1, 11); grid = np.zeros((11, 11, 3))
for a, u in enumerate(G):
    for b, v in enumerate(G):          # square pushed toward a rounded shape
        rr = (abs(u) ** 5 + abs(v) ** 5) ** (1 / 5); m = max(abs(u), abs(v)); s = m / rr if rr else 0
        z = (zf + zb) / 2 + u * s * (zf - zb) / 2; y = (yb + yt) / 2 + v * s * (yt - yb) / 2 - (.05 * (1 - u) / 2 if v > 0 else 0) * abs(v)
        grid[a, b] = side(z, y) + .006, y, z
for sg in (1, -1):
    g = grid * [sg, 1, 1]
    for a in range(10):
        for b in range(10): tri('window', (g[a, b], g[a + 1, b], g[a + 1, b + 1]), (g[a, b], g[a + 1, b + 1], g[a, b + 1]))
MAT = {'white': ([.90, .885, .85, 1], .55), 'red': ([.60, .005, .005, 1], .5), 'window': ([.03, .045, .06, 1], .2)}
B = bytearray(B)                       # a copy that can grow: the numpy views still hold the old one
def add(a, target=34962):
    while len(B) % 4: B.append(0)
    j['bufferViews'].append({'buffer': 0, 'byteOffset': len(B), 'byteLength': a.nbytes, 'target': target}); B.extend(a.tobytes()); return len(j['bufferViews']) - 1
for name, t in new.items():
    t = np.array(t, float); fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); keep = np.linalg.norm(fn, axis=1) > 1e-9; t, fn = t[keep], fn[keep]
    V = t.reshape(-1, 3); key = np.round(V, 4); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    N = np.zeros_like(u); np.add.at(N, inv, np.repeat(fn, 3, 0)); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    if name == 'window': N *= np.sign(N[:, :1]) * np.sign(u[:, :1])
    else:                              # point outward: away from the surface's own mid-plane
        cen = np.where(u[:, 1:2] > 1.56, N[:, :1] * u[:, :1], N[:, 1:2] * (u[:, 1:2] - 1.47)); N *= np.where(cen < 0, -1, 1)
    t3 = inv.reshape(-1, 3); bad = np.einsum('ij,ij->i', np.cross(u[t3[:, 1]] - u[t3[:, 0]], u[t3[:, 2]] - u[t3[:, 0]]), N[t3].sum(1)) < 0
    t3[bad] = t3[bad][:, ::-1]; inv = t3.ravel(); print(' ', name, 'faces turned', bad.sum(), 'of', len(t3))   # wind faces the way they point
    u, N = u.astype('<f4'), N.astype('<f4'); idx = inv.astype('<u2'); A = j['accessors']
    A.append({'bufferView': add(u), 'componentType': 5126, 'count': len(u), 'type': 'VEC3', 'min': u.min(0).tolist(), 'max': u.max(0).tolist()})
    A.append({'bufferView': add(N), 'componentType': 5126, 'count': len(N), 'type': 'VEC3'})
    A.append({'bufferView': add(idx, 34963), 'componentType': 5123, 'count': len(idx), 'type': 'SCALAR'})
    c, rough = MAT[name]; j['materials'].append({'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': .1, 'roughnessFactor': rough}})
    j['meshes'][0]['primitives'].append({'attributes': {'POSITION': len(A) - 3, 'NORMAL': len(A) - 2}, 'indices': len(A) - 1, 'material': len(j['materials']) - 1})
while len(B) % 4: B.append(0)
j['buffers'][0]['byteLength'] = len(B)
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
print('ok', {a: len(b) for a, b in new.items()}, 'tail cone ends at z %.2f' % T, 'prop hub z moves +%.3f' % (ADD / 2))
