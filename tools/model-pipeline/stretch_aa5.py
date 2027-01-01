#!/usr/bin/env python3
"""stretch_aa5.py aa1.glb out.glb : Grumman AA-1 -> AA-5 (Traveler, Cheetah, Tiger), run before split_props.py.

The AA-5 is the AA-1 with a longer cabin and wing. Real sizes: AA-1 5.87 m long, 7.46 m span; AA-5 6.71 m, 9.60 m.
The length goes in between the front door post and the tail cone (rear windows, baggage area), the span goes in outboard
of the main gear, and nose, wheels, fin and cabin width keep their size. Model frame: x left, y up, z forward.
"""
import json, struct, sys
import numpy as np
LEN, SPAN = 6.71, 9.60
Z1, Z0 = 0.27, -1.76          # stretched part of the fuselage
X0 = 1.10                     # wing stretches outboard of this; the tailplane ends inside it
TAIL_Z, TAIL_K = -2.20, 1.20  # tailplane grows a little

d = open(sys.argv[1], 'rb').read()
n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = bytearray(d[28 + n:])
def view(i):
    A = j['accessors'][i]; v = j['bufferViews'][A['bufferView']]
    assert not v.get('byteStride') and A['type'] == 'VEC3' and A['componentType'] == 5126
    return np.frombuffer(B, '<f4', A['count'] * 3, v.get('byteOffset', 0) + A.get('byteOffset', 0)).reshape(-1, 3)
pairs = {(p['attributes']['POSITION'], p['attributes']['NORMAL']) for m in j['meshes'] for p in m['primitives']}
allp = np.vstack([view(a) for a, _ in pairs]); lo, hi = allp.min(0), allp.max(0)
kz = 1 + (LEN - (hi[2] - lo[2])) / (Z1 - Z0)
kx = (SPAN / 2 - X0) / (hi[0] - X0)
shift = (LEN - (hi[2] - lo[2])) / 2     # keep the model centred
for a, b in pairs:
    P, N = view(a), view(b)
    x, y, z = P.astype(float).T; ax = np.abs(x)
    wing, tail = ax > X0, (z < TAIL_Z) & (ax > 0.2)
    nx = np.where(wing, X0 + (ax - X0) * kx, np.where(tail, 0.2 + (ax - 0.2) * TAIL_K, ax)) * np.sign(x)
    ny = y + np.where(wing, (np.abs(nx) - ax) * np.tan(np.radians(5)), 0)   # keep the 5 degree dihedral
    nz = np.where(z > Z1, z, np.where(z > Z0, Z1 + (z - Z1) * kz, z - (kz - 1) * (Z1 - Z0))) + shift
    M = N.astype(float); M[:, 2] /= np.where((z < Z1) & (z > Z0), kz, 1)
    M /= np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
    P[:] = np.stack([nx, ny, nz], 1); N[:] = M
    j['accessors'][a]['min'] = P.min(0).tolist(); j['accessors'][a]['max'] = P.max(0).tolist()
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(sys.argv[2], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(B)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
print('ok: length x%.2f in the cabin, wing x%.2f, prop hub z moves +%.3f' % (kz, kx, shift))
