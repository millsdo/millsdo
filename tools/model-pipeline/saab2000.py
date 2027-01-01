#!/usr/bin/env python3
"""saab2000.py sf34.glb out.glb : Saab 340 -> Saab 2000 (SB20), from the finished (props already split) Saab 340.

Same fuselage section with plugs ahead of and behind the wing, a bigger wing, engines farther out, a taller tail, six-blade
propellers and a row of cabin windows. Real sizes (saab.com): 27.28 m long, 24.76 m span, 7.73 m high, 3.81 m propellers.
Model frame: x left, y up, z forward, wheels on y = 0.
"""
import json, struct, sys
import numpy as np
LEN, SPAN, HIGH, PROP_R = 27.28, 24.76, 7.73, 1.905
LIFT = .07                              # the 2000 stands a little taller
F1, F0, A1, A0 = 5.00, 4.70, -2.60, -3.40   # front plug (behind the door, ahead of the propellers), rear plug (ahead of the cargo door)
NAC = 4.115                             # engine and main gear distance from the centreline
d = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = d[28 + n:]
def acc(i):
    A = j['accessors'][i]; v = j['bufferViews'][A['bufferView']]; assert not v.get('byteStride')
    t = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[A['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[A['type']]
    return np.frombuffer(B, t, A['count'] * w, v.get('byteOffset', 0) + A.get('byteOffset', 0)).reshape(-1, w)
def soup(mesh):                         # triangles as (n, 3, 8): position, normal, uv
    p, = j['meshes'][mesh]['primitives']; a = p['attributes']
    return np.hstack([acc(a['POSITION']), acc(a['NORMAL']), acc(a['TEXCOORD_0'])]).astype(float)[acc(p['indices']).ravel().astype(int)].reshape(-1, 3, 8)
def cut(T, z0):                         # split triangles that cross a station, so a plug stretches only what is between two cuts
    s = T[:, :, 2] - z0; x = (s.min(1) < -1e-6) & (s.max(1) > 1e-6); out = [T[~x]]
    for t, q in zip(T[x], s[x]):
        up = q > 0; k = [i for i in range(3) if up[i] != up[(i + 1) % 3] and up[i] != up[(i + 2) % 3]][0]
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; qa, qb, qc = q[k], q[(k + 1) % 3], q[(k + 2) % 3]
        ab, ac = a + (b - a) * qa / (qa - qb), a + (c - a) * qa / (qa - qc); out.append(np.array([[a, ab, ac], [ab, b, c], [ab, c, ac]]))
    return np.vstack(out)
body, gear = soup(0), soup(1); lo, hi = body[:, :, :3].min((0, 1)), body[:, :, :3].max((0, 1))
ADD = LEN - (hi[2] - lo[2]); FWD = 3.79; AFT = ADD - FWD; MID = (AFT - FWD) / 2   # MID keeps the model centred
K = 1.155; ZC = .70                     # wing chord, scaled about the main gear
KX = ([0, 1.3, 2.85, 3.355, 3.86, hi[0]], [0, 1.3, NAC - .57, NAC, NAC + .57, SPAN / 2])
def shape(T, legs=False, rigid=False):       # rigid: the fin with its dorsal fillet moves aft in one piece
    V = T.reshape(-1, 8).copy(); x, y, z = V[:, 0].copy(), V[:, 1].copy(), V[:, 2].copy(); ax = np.abs(x)
    wing = (ax > 1.3) & (z > -3); tail = (z < -6) & (ax > .6)
    nz = np.interp(z, [lo[2], A0, A1, F0, F1, hi[2]], [lo[2] - AFT, A0 - AFT, A1, F0, F1 + FWD, hi[2] + FWD])
    if rigid: nz = z - AFT
    w = np.clip((ax - 1.3) / .8, 0, 1); nz = np.where(wing, ZC + (z - ZC) * (1 + (K - 1) * w), nz)
    nx = np.where(wing, np.interp(ax, *KX), np.where(tail, .6 + (ax - .6) * 1.245, ax))
    fin = (ax < .3) & (z < -2) & (y > 3.5)
    ny = y + np.where(wing, .125 * (nx - ax), 0) + np.where(tail, .27 * (nx - ax), 0)
    ny = np.where(fin, 3.5 + (y - 3.5) * (HIGH - LIFT - 3.5) / (hi[1] - 3.5), ny) + LIFT
    if legs:                            # wheels stay round and on the ground, the legs take up the difference
        top = (ny - y); ny = y + top * np.clip((y - .7) / .6, 0, 1)
    V[:, 0], V[:, 1], V[:, 2] = nx * np.sign(x), ny, nz + MID
    return V.reshape(-1, 3, 8)
def pieces(P):                          # connected parts
    _, inv = np.unique(np.round(P[:, :, :3], 4).reshape(-1, 3), axis=0, return_inverse=True); inv = inv.ravel().reshape(-1, 3); par = list(range(inv.max() + 1))
    def root(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in inv: par[root(a)] = root(b); par[root(b)] = root(c)
    g = np.array([root(a) for a in inv[:, 0]]); return [P[g == k] for k in np.unique(g)]
f = (body[:, :, 1].max(1) > 3.65) & (body[:, :, 2].max(1) < -1.9) & (np.abs(body[:, :, 0]).max(1) < .4)   # everything above the cabin roof line
fin, body = body[f], body[~f]; print('fin triangles', len(fin), fin[:, :, :3].min((0, 1)).round(2), fin[:, :, :3].max((0, 1)).round(2))
for z0 in (F1, F0, A1, A0): body = cut(body, z0)
body, gear = np.vstack([shape(body), shape(fin, rigid=True)]), shape(gear, True)
# propellers: one blade and the spinner of the old four-blade propeller, six blades back on
def prop(mesh, node):
    P = soup(mesh); hub = np.array(j['nodes'][node]['translation']); P[:, :, :3] -= hub
    parts = pieces(P)
    R = lambda q: np.hypot(q[:, :, 0], q[:, :, 1]); parts.sort(key=lambda q: R(q).max()); spin, four = parts   # the four blades are one piece
    c = four[:, :, :2].mean(1); v = four.reshape(-1, 8); tip = v[np.hypot(v[:, 0], v[:, 1]) > .97 * R(four).max()]
    tip = tip[(tip[:, :2] @ tip[0, :2]) > .5 * (tip[0, :2] @ tip[0, :2])]; a0 = np.arctan2(tip[:, 1].mean(), tip[:, 0].mean())
    b = four[np.abs((np.arctan2(c[:, 1], c[:, 0]) - a0 + np.pi) % (2 * np.pi) - np.pi) < np.pi / 4]; assert len(b) * 4 == len(four), len(b)
    def turn(q, a):
        q = q.copy(); c, s = np.cos(a), np.sin(a)
        for k in (0, 3): u, v = q[:, :, k].copy(), q[:, :, k + 1].copy(); q[:, :, k], q[:, :, k + 1] = c * u - s * v, s * u + c * v
        return q
    b = turn(b, np.pi / 2 - a0); rmax = R(b).max(); r = b[:, :, 1] / rmax
    b[:, :, 0] = b[:, :, 0] * 1.15 + .16 * np.clip(r - .45, 0, 1) ** 2 * np.sign(hub[0]) * 1.0   # wider, slightly swept blades
    b[:, :, 1] *= PROP_R / rmax
    s = spin.copy(); s[:, :, :3] *= K
    return np.vstack([s] + [turn(b, k * np.pi / 3) for k in range(6)]), hub
def newhub(h): return shape(np.array([[[*h, 0, 0, 0, 0, 0]] * 3], float))[0, 0, :3]
pL, hL = prop(2, 4); pR, hR = prop(3, 6); hL, hR = newhub(hL), newhub(hR)
# cabin windows, laid just outside the skin
S = body[:, :, :3]; S = S[(np.abs(S[:, :, 0]).max(1) < 1.35)]
def side(z, y):
    a, b, c = S[:, 0], S[:, 1], S[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 2] - c[:, 2]) + (c[:, 2] - b[:, 2]) * (a[:, 1] - c[:, 1]); ok = np.abs(den) > 1e-9
    u, v = np.full(len(S), -1.), np.full(len(S), -1.)
    u[ok] = (((b[:, 1] - c[:, 1]) * (z - c[:, 2]) + (c[:, 2] - b[:, 2]) * (y - c[:, 1])))[ok] / den[ok]
    v[ok] = (((c[:, 1] - a[:, 1]) * (z - c[:, 2]) + (a[:, 2] - c[:, 2]) * (y - c[:, 1])))[ok] / den[ok]; w = 1 - u - v
    ok &= (u > -1e-6) & (v > -1e-6) & (w > -1e-6); return (u * a[:, 0] + v * b[:, 0] + w * c[:, 0])[ok].max()
W = []; WY = 2.78 + LIFT; ring = np.linspace(0, 2 * np.pi, 17)[:-1]
for z in np.linspace(F1 + FWD - .55, A0 - AFT + .75, 18) + MID:
    o = [(z, WY)] + [(z + .125 * np.sign(np.cos(t)) * abs(np.cos(t)) ** .65, WY + .175 * np.sign(np.sin(t)) * abs(np.sin(t)) ** .65) for t in ring]
    q = np.array([[side(a, b) + .012, b, a] for a, b in o])
    for sg in (1, -1):
        for k in range(16): W.append([[*(q[i] * [sg, 1, 1]), sg, 0, 0, 0, 0] for i in (0, 1 + k, 1 + (k + 1) % 16)])
W = np.array(W); bad = np.einsum('ij,ij->i', np.cross(W[:, 1, :3] - W[:, 0, :3], W[:, 2, :3] - W[:, 0, :3]), W[:, 0, 3:6]) < 0
W[bad] = W[bad][:, ::-1]                # faces must wind the way they point, or double-sided shading flips them
# write a fresh file, same node names as the other propeller airplanes
out = bytearray(); g = {'asset': j['asset'], 'scene': 0, 'scenes': j['scenes'], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'materials': [j['materials'][0],
    {'name': 'window', 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [.03, .04, .055, 1], 'metallicFactor': .1, 'roughnessFactor': .25}}],
    'textures': j['textures'], 'images': [dict(j['images'][0])], 'samplers': j.get('samplers', [{}])}
def put(a, target=None):
    while len(out) % 4: out.append(0)
    v = {'buffer': 0, 'byteOffset': len(out), 'byteLength': len(a)}; v.update({'target': target} if target else {}); g['bufferViews'].append(v); out.extend(a); return len(g['bufferViews']) - 1
def prim(T, mat):
    u, inv = np.unique(np.round(T.reshape(-1, 8), 5), axis=0, return_inverse=True); inv = inv.ravel(); assert len(u) < 65536
    u[:, 3:6] /= np.maximum(np.linalg.norm(u[:, 3:6], axis=1, keepdims=True), 1e-9); k = len(g['accessors'])
    for c, t, w in ((slice(0, 3), 'VEC3', 3), (slice(3, 6), 'VEC3', 3), (slice(6, 8), 'VEC2', 2)):
        a = u[:, c].astype('<f4'); g['accessors'].append({'bufferView': put(a.tobytes(), 34962), 'componentType': 5126, 'count': len(a), 'type': t, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if c.start == 0 else {})})
    g['accessors'].append({'bufferView': put(inv.astype('<u2').tobytes(), 34963), 'componentType': 5123, 'count': len(inv), 'type': 'SCALAR'})
    return {'attributes': {'POSITION': k, 'NORMAL': k + 1, 'TEXCOORD_0': k + 2}, 'indices': k + 3, 'material': mat}
im = j['bufferViews'][j['images'][0]['bufferView']]; g['images'][0]['bufferView'] = put(B[im.get('byteOffset', 0):im.get('byteOffset', 0) + im['byteLength']])
g['meshes'] = [{'primitives': [prim(body, 0), prim(W, 1)]}, {'primitives': [prim(gear, 0)]}, {'primitives': [prim(pL, 0)]}, {'primitives': [prim(pR, 0)]}]
g['nodes'] = [{'name': 'aircraft', 'children': [1, 2, 3, 5]}, {'name': 'body', 'mesh': 0}, {'name': 'gear', 'mesh': 1},
    {'name': 'propL', 'translation': hL.tolist(), 'children': [4]}, {'name': 'propL_geom', 'mesh': 2}, {'name': 'propR', 'translation': hR.tolist(), 'children': [6]}, {'name': 'propR_geom', 'mesh': 3}]
while len(out) % 4: out.append(0)
g['buffers'] = [{'byteLength': len(out)}]; js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(out)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
P = np.vstack([body[:, :, :3].reshape(-1, 3), gear[:, :, :3].reshape(-1, 3)]); print('ok size (span, height, length)', (P.max(0) - P.min(0)).round(2), 'lowest', P[:, 1].min().round(3), 'prop hub', hL.round(3), 'triangles', sum(map(len, (body, gear, pL, pR, W))))
