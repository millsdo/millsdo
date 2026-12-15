#!/usr/bin/env python3
"""Tiny software renderer for checking a .glb: textured, lit, z-buffered. preview.py in.glb out.png [view]"""
import io, json, struct, sys
import numpy as np
from PIL import Image

def load(path):
    b = open(path, 'rb').read()
    jl = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20 + jl]); binb = b[28 + jl:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a['componentType']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
        return np.frombuffer(binb, dt, a['count'] * n, v['byteOffset']).reshape(-1, n) if n > 1 else np.frombuffer(binb, dt, a['count'], v['byteOffset'])
    imgs = []
    for im in g.get('images', []):
        v = g['bufferViews'][im['bufferView']]
        imgs.append(np.asarray(Image.open(io.BytesIO(binb[v['byteOffset']:v['byteOffset'] + v['byteLength']])).convert('RGB'), dtype=np.float32) / 255)
    prims = []
    for p in g['meshes'][0]['primitives']:
        m = g['materials'][p['material']]['pbrMetallicRoughness']
        tex = m.get('baseColorTexture', {}).get('index')
        img = imgs[g['textures'][tex]['source']] if tex is not None else None
        prims.append((acc(p['attributes']['POSITION']), acc(p['attributes']['NORMAL']),
                      acc(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else None,
                      acc(p['indices']).astype(np.int64), img, np.array(m['baseColorFactor'][:3], np.float32)))
    return prims

def render(prims, view, W=900, H=420):
    # view: 'side' (looking from +X i.e. left side), 'top', 'front', 'q' (3/4)
    R = {'side': np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]]),    # screen x = -z? we want nose to the left
         'side2': np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
         'top': np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]]),
         'front': np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]])}.get(view)
    if view == 'q':
        a, e = np.radians(35), np.radians(20)
        Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        Rx = np.array([[1, 0, 0], [0, np.cos(e), -np.sin(e)], [0, np.sin(e), np.cos(e)]])
        R = Rx @ Ry @ np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]])
    allp = np.concatenate([p[0] for p in prims]) @ R.T
    mn, mx = allp.min(0), allp.max(0)
    s = 0.92 * min(W / (mx[0] - mn[0]), H / (mx[1] - mn[1]))
    img = np.full((H, W, 3), 0.85, np.float32); zb = np.full((H, W), -1e9, np.float32)
    light = np.array([0.3, 0.8, 0.5]); light /= np.linalg.norm(light)
    for P, N, UV, I, tex, col in prims:
        Q = P @ R.T; Nn = N @ R.T
        X = (Q[:, 0] - (mn[0] + mx[0]) / 2) * s + W / 2; Y = H / 2 - (Q[:, 1] - (mn[1] + mx[1]) / 2) * s; Z = Q[:, 2]
        T = I.reshape(-1, 3)
        for t in T:
            xs, ys = X[t], Y[t]
            x0, x1 = int(max(0, np.floor(xs.min()))), int(min(W - 1, np.ceil(xs.max())))
            y0, y1 = int(max(0, np.floor(ys.min()))), int(min(H - 1, np.ceil(ys.max())))
            if x1 < x0 or y1 < y0: continue
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not m.any(): continue
            z = w0 * Z[t[0]] + w1 * Z[t[1]] + w2 * Z[t[2]]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            m &= z > sub
            if not m.any(): continue
            n = Nn[t].mean(0); n /= (np.linalg.norm(n) + 1e-9)
            sh = 0.45 + 0.55 * abs(float(n @ light))
            if tex is not None and UV is not None:
                u = w0 * UV[t[0], 0] + w1 * UV[t[1], 0] + w2 * UV[t[2], 0]
                v = w0 * UV[t[0], 1] + w1 * UV[t[1], 1] + w2 * UV[t[2], 1]
                th, tw = tex.shape[:2]
                c = tex[(np.mod(v, 1) * (th - 1)).astype(int), (np.mod(u, 1) * (tw - 1)).astype(int)]
            else:
                c = np.broadcast_to(col, gx.shape + (3,))
            sub[m] = z[m]
            img[y0:y1 + 1, x0:x1 + 1][m] = c[m] * sh
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))

if __name__ == '__main__':
    prims = load(sys.argv[1])
    views = sys.argv[3].split(',') if len(sys.argv) > 3 else ['side']
    ims = [render(prims, v) for v in views]
    out = Image.new('RGB', (ims[0].width, sum(i.height for i in ims)))
    y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(sys.argv[2])
