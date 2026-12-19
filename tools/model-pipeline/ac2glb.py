#!/usr/bin/env python3
"""Convert a FlightGear AC3D (.ac) model into a web-ready binary glTF (.glb).

Output convention (matches the MEM Approach site): meters, nose toward +Z, up +Y.
Usage: ac2glb.py model.ac out.glb --tex default.png=livery.png --exclude regex --maxtex 2048
"""
import argparse, io, json, math, os, re, struct, sys
import numpy as np
from PIL import Image


def tokenize_ac(path):
    with open(path, 'r', encoding='latin-1') as f:
        return f.read().splitlines()


def parse_ac(path):
    lines = tokenize_ac(path)
    i = 0
    if not lines[0].startswith('AC3D'):
        raise ValueError('not an AC3D file')
    i = 1
    mats = []
    mre = re.compile(r'MATERIAL\s+"?([^"]*)"?\s+rgb\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+).*?trans\s+([\d.eE+-]+)')
    while i < len(lines) and lines[i].startswith('MATERIAL'):
        m = mre.search(lines[i])
        if m:
            mats.append({'name': m.group(1), 'rgb': [float(m.group(k)) for k in (2, 3, 4)], 'trans': float(m.group(5))})
        else:
            mats.append({'name': 'x', 'rgb': [0.8, 0.8, 0.8], 'trans': 0.0})
        i += 1

    def read_object(i):
        obj = {'name': '', 'texture': None, 'texrep': (1.0, 1.0), 'texoff': (0.0, 0.0), 'loc': np.zeros(3),
               'rot': np.eye(3), 'verts': None, 'surfs': [], 'kids': [], 'crease': 61.0, 'hidden': False}
        hdr = lines[i].split()
        obj['type'] = hdr[1] if len(hdr) > 1 else 'poly'
        i += 1
        while i < len(lines):
            ln = lines[i].strip()
            if not ln:
                i += 1; continue
            t = ln.split()
            k = t[0]
            if k == 'name':
                obj['name'] = ln[5:].strip().strip('"')
            elif k == 'texture':
                obj['texture'] = ln[8:].strip().strip('"')
            elif k == 'texrep':
                obj['texrep'] = (float(t[1]), float(t[2]))
            elif k == 'texoff':
                obj['texoff'] = (float(t[1]), float(t[2]))
            elif k == 'loc':
                obj['loc'] = np.array([float(x) for x in t[1:4]])
            elif k == 'rot':
                obj['rot'] = np.array([float(x) for x in t[1:10]]).reshape(3, 3)
            elif k == 'crease':
                obj['crease'] = float(t[1])
            elif k == 'hidden':
                obj['hidden'] = True
            elif k == 'data':
                n = int(t[1]); i += 1
                # data may span lines; skip enough characters
                got = 0
                while got < n and i < len(lines):
                    got += len(lines[i]) + 1; i += 1
                continue
            elif k == 'numvert':
                n = int(t[1])
                v = np.array([[float(x) for x in lines[i + 1 + j].split()[:3]] for j in range(n)], dtype=np.float64) if n else np.zeros((0, 3))
                obj['verts'] = v
                i += n
            elif k == 'numsurf':
                ns = int(t[1]); i += 1
                for _ in range(ns):
                    flags = int(lines[i].split()[1], 0); i += 1
                    mat = 0
                    if lines[i].strip().startswith('mat'):
                        mat = int(lines[i].split()[1]); i += 1
                    nr = int(lines[i].split()[1]); i += 1
                    refs = []
                    for _r in range(nr):
                        p = lines[i].split(); i += 1
                        refs.append((int(p[0]), float(p[1]) if len(p) > 1 else 0.0, float(p[2]) if len(p) > 2 else 0.0))
                    obj['surfs'].append((flags, mat, refs))
                continue
            elif k == 'kids':
                nk = int(t[1]); i += 1
                for _ in range(nk):
                    kid, i = read_object(i)
                    obj['kids'].append(kid)
                return obj, i
            i += 1
        return obj, i

    world, _ = read_object(i)
    return mats, world


def flatten(obj, parent_rot=np.eye(3), parent_loc=np.zeros(3), path=''):
    # AC3D: child vertices are relative to parent loc; rot applies to own verts
    rot = parent_rot @ obj['rot']
    loc = parent_loc + parent_rot @ obj['loc']
    name = (path + '/' + obj['name']).strip('/')
    yield obj, rot, loc, name
    for kid in obj['kids']:
        yield from flatten(kid, rot, loc, name)


def smooth_normals(P, F, crease_deg):
    """P: (n,3) positions per corner-vertex index, F: (m,3) faces into P (unique positions). Returns per-corner normals (m,3,3)."""
    a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    fn = np.cross(b - a, c - a)
    ln = np.linalg.norm(fn, axis=1, keepdims=True)
    ln[ln == 0] = 1
    fn = fn / ln
    # accumulate per vertex
    acc = np.zeros_like(P)
    for k in range(3):
        np.add.at(acc, F[:, k], fn)
    la = np.linalg.norm(acc, axis=1, keepdims=True); la[la == 0] = 1
    vn = acc / la
    cosc = math.cos(math.radians(crease_deg))
    out = np.empty((len(F), 3, 3))
    for k in range(3):
        n = vn[F[:, k]]
        use = np.sum(n * fn, axis=1) >= cosc
        out[:, k] = np.where(use[:, None], n, fn)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ac'); ap.add_argument('out')
    ap.add_argument('--tex', action='append', default=[], help='orig.png=replacement.png')
    ap.add_argument('--exclude', default='', help='regex of object paths to drop')
    ap.add_argument('--maxtex', type=int, default=2048)
    ap.add_argument('--forward', default='-x', help='axis the nose points along in the AC file')
    ap.add_argument('--jpeg', action='store_true', help='store opaque textures as JPEG')
    a = ap.parse_args()

    base = os.path.dirname(os.path.abspath(a.ac))
    texmap = dict(t.split('=', 1) for t in a.tex)
    mats, world = parse_ac(a.ac)
    ex = re.compile(a.exclude, re.I) if a.exclude else None

    groups = {}  # (mat_idx, texture) -> lists
    kept = dropped = 0
    for obj, rot, loc, name in flatten(world):
        if obj['verts'] is None or not obj['surfs']:
            continue
        if obj['hidden'] or (ex and ex.search(name)):
            dropped += 1; continue
        kept += 1
        V = (rot @ obj['verts'].T).T + loc
        tex = obj['texture']
        tex = texmap.get(tex, tex) if tex else None
        rep, off = obj['texrep'], obj['texoff']
        for flags, mi, refs in obj['surfs']:
            if (flags & 0xF) != 0 or len(refs) < 3:
                continue  # lines
            key = (mi if mi < len(mats) else 0, tex)
            g = groups.setdefault(key, {'pos': [], 'uv': [], 'two': False, 'crease': obj['crease']})
            if flags & 0x20:
                g['two'] = True
            idx = [r[0] for r in refs]
            for t in range(1, len(refs) - 1):
                for r in (refs[0], refs[t], refs[t + 1]):
                    g['pos'].append(V[r[0]])
                    g['uv'].append((r[1] * rep[0] + off[0], 1.0 - (r[2] * rep[1] + off[1])))

    # Axis conversion to: nose +Z, up +Y.  AC3D is Y-up already.
    fw = a.forward
    def conv(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        if fw == '-x':  return np.stack([z, y, -x], 1)  # nose at -x -> +z ; right-handed (x'=z)
        if fw == '+x':  return np.stack([-z, y, x], 1)
        if fw == '-z':  return np.stack([-x, y, -z], 1)
        if fw == '+z':  return np.stack([x, y, z], 1)
        raise ValueError(fw)

    allP = np.concatenate([np.array(g['pos']) for g in groups.values()]) if groups else np.zeros((0, 3))
    allP = conv(allP)
    center = np.array([(allP[:, 0].min() + allP[:, 0].max()) / 2, 0.0, (allP[:, 2].min() + allP[:, 2].max()) / 2])
    # vertical: put origin at the fuselage centreline height ~ midpoint between gear bottom and fin top is wrong; use median Y
    center[1] = float(allP[:, 1].min())  # origin at the wheels

    bin_chunks, views, accs, mats_out, prims, images, textures, samplers = [], [], [], [], [], [], [], []
    off = 0
    def add_view(b, target=None):
        nonlocal off
        pad = (4 - len(b) % 4) % 4
        bin_chunks.append(b + b'\x00' * pad)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(b)}
        if target: v['target'] = target
        views.append(v); off += len(b) + pad
        return len(views) - 1

    tex_index = {}
    def get_tex(fn):
        if fn in tex_index: return tex_index[fn]
        p = os.path.join(base, fn)
        if not os.path.exists(p):
            tex_index[fn] = None; return None
        im = Image.open(p)
        im.load()
        has_alpha = im.mode in ('RGBA', 'LA') and im.getextrema()[-1][0] < 250
        w, h = im.size
        s = min(1.0, a.maxtex / max(w, h))
        if s < 1: im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
        buf = io.BytesIO()
        if a.jpeg and not has_alpha:
            im.convert('RGB').save(buf, 'JPEG', quality=86); mime = 'image/jpeg'
        else:
            (im if has_alpha else im.convert('RGB')).save(buf, 'PNG'); mime = 'image/png'
        bv = add_view(buf.getvalue())
        images.append({'bufferView': bv, 'mimeType': mime})
        textures.append({'source': len(images) - 1, 'sampler': 0})
        tex_index[fn] = (len(textures) - 1, has_alpha)
        return tex_index[fn]

    samplers.append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497})
    tri_total = 0
    for (mi, tex), g in groups.items():
        P = conv(np.array(g['pos'], dtype=np.float64)) - center
        UV = np.array(g['uv'], dtype=np.float32)
        n = len(P); F = np.arange(n).reshape(-1, 3)
        # weld identical positions to compute smooth normals
        key = np.round(P, 4)
        uniq, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        Fw = inv[F]
        N = smooth_normals(uniq, Fw, g['crease']).reshape(-1, 3)
        P32 = P.astype(np.float32); N32 = N.astype(np.float32)
        # index buffer: dedupe identical (pos,normal,uv)
        allv = np.concatenate([P32, N32, UV], 1)
        vu, vinv = np.unique(np.round(allv, 5), axis=0, return_inverse=True)
        vinv = vinv.reshape(-1)
        Pq, Nq, UVq = vu[:, :3].astype(np.float32), vu[:, 3:6].astype(np.float32), vu[:, 6:8].astype(np.float32)
        ln = np.linalg.norm(Nq, axis=1, keepdims=True); ln[ln == 0] = 1; Nq = (Nq / ln).astype(np.float32)
        idx_dtype, ctype = (np.uint16, 5123) if len(vu) < 65535 else (np.uint32, 5125)
        I = vinv.astype(idx_dtype)
        tri_total += len(I) // 3
        pa = len(accs); accs.append({'bufferView': add_view(Pq.tobytes(), 34962), 'componentType': 5126, 'count': len(Pq), 'type': 'VEC3', 'min': Pq.min(0).tolist(), 'max': Pq.max(0).tolist()})
        na = len(accs); accs.append({'bufferView': add_view(Nq.tobytes(), 34962), 'componentType': 5126, 'count': len(Nq), 'type': 'VEC3'})
        attrs = {'POSITION': pa, 'NORMAL': na}
        mat = mats[mi]
        rgb = mat['rgb']
        m = {'name': mat['name'], 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [rgb[0], rgb[1], rgb[2], 1.0 - mat['trans']], 'metallicFactor': 0.1, 'roughnessFactor': 0.55}}
        t = get_tex(tex) if tex else None
        if t:
            ua = len(accs); accs.append({'bufferView': add_view(UVq.tobytes(), 34962), 'componentType': 5126, 'count': len(UVq), 'type': 'VEC2'})
            attrs['TEXCOORD_0'] = ua
            m['pbrMetallicRoughness']['baseColorTexture'] = {'index': t[0]}
            m['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1.0 - mat['trans']]
            if t[1]: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.4
        if mat['trans'] > 0.01:
            m['alphaMode'] = 'BLEND'
        ia = len(accs); accs.append({'bufferView': add_view(I.tobytes(), 34963), 'componentType': ctype, 'count': len(I), 'type': 'SCALAR'})
        mats_out.append(m)
        prims.append({'attributes': attrs, 'indices': ia, 'material': len(mats_out) - 1})

    gltf = {'asset': {'version': '2.0', 'generator': 'ac2glb (FlightGear model, GPL)'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
            'nodes': [{'mesh': 0}], 'meshes': [{'primitives': prims}], 'materials': mats_out, 'accessors': accs,
            'bufferViews': views, 'buffers': [{'byteLength': off}]}
    if images: gltf.update(images=images, textures=textures, samplers=samplers)
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    binb = b''.join(bin_chunks)
    total = 12 + 8 + len(js) + 8 + len(binb)
    with open(a.out, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)
    ext = allP.max(0) - allP.min(0)
    print(json.dumps({'out': a.out, 'bytes': total, 'objects_kept': kept, 'objects_dropped': dropped, 'triangles': tri_total,
                      'extent_xyz_m': [round(float(x), 1) for x in ext], 'primitives': len(prims)}))


if __name__ == '__main__':
    main()
