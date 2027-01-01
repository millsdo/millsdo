#!/usr/bin/env python3
"""Assemble a FlightGear aircraft's exterior from its model XML and convert it to one .glb.

compose.py <repo_root> <model.xml> <out.glb> [--tex orig=replacement ...] [--skip regex] [--exclude regex]
Parts referenced as Aircraft/<Name>/... are resolved inside <repo_root>.
"""
import argparse, math, os, re, sys, subprocess, json
import xml.etree.ElementTree as ET
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ac2glb as C

SKIP_DEFAULT = (r'flightdeck|cockpit|interior|cabin|operations|services|pushback|autopush|goldhofert|/lights?/|lighting|'
                r'effects|shadow|seats|panel|instrument|pedestal|followme|smoke|contrail|vaportrail|fire|rembrandt|'
                r'sound|ground/|chock|stair|catering|citerne|bus\.|chariot|cone|vehicle|yoke|pedal|glareshield|'
                r'light-cone|landinglight|beacon|strobe|nav\.xml|flash|tyre|tire|pilot|crew|passenger\.xml|exits|'
                r'wingflex|reflect|procedural|/hud|mfd|eicas|pfd|nd\.xml|fmc|cdu|clock|isfd')


def rot_matrix(h, p, r):
    """FlightGear offsets: heading about z(up), pitch about y(right), roll about x(aft) in FG body frame, degrees."""
    h, p, r = map(math.radians, (h, p, r))
    Rz = np.array([[math.cos(h), -math.sin(h), 0], [math.sin(h), math.cos(h), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    return Rz @ Ry @ Rx

# FG body (x aft, y right, z up)  <->  AC3D (x aft, y up, z left?)  AC->FG: fx=ax, fy=-az, fz=ay
A2F = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)
F2A = A2F.T


def offsets(el):
    o = el.find('offsets')
    g = lambda k: float(o.findtext(k)) if o is not None and o.findtext(k) not in (None, '') else 0.0
    t = np.array([g('x-m'), g('y-m'), g('z-m')])
    R = rot_matrix(g('heading-deg'), g('pitch-deg'), g('roll-deg'))
    return t, R


def resolve(path, xml_dir, repo_root, repo_name):
    if path.startswith('Aircraft/'):
        parts = path.split('/', 2)
        return os.path.join(repo_root, parts[2]) if len(parts) > 2 else None
    if path.startswith('Models/'):
        return None  # FlightGear shared scenery models, not shipped with the aircraft
    return os.path.normpath(os.path.join(xml_dir, path))


def walk(xml_path, repo_root, repo_name, skip, T=np.zeros(3), R=np.eye(3), depth=0, out=None):
    out = [] if out is None else out
    if depth > 6: return out
    try:
        root = ET.parse(xml_path).getroot()
    except Exception as e:
        print('  ! cannot parse', xml_path, e, file=sys.stderr); return out
    d = os.path.dirname(xml_path)
    inc = root.attrib.get('include')
    if inc:
        try:
            base = ET.parse(os.path.join(d, inc)).getroot()
            bym = {m.attrib.get('n'): m for m in base.findall('model') if m.attrib.get('n')}
            for m in root.findall('model'):
                n = m.attrib.get('n')
                if n and n in bym:
                    for child in list(m):
                        old = bym[n].find(child.tag)
                        if old is not None: bym[n].remove(old)
                        bym[n].append(child)
                    root.remove(m)
            for child in list(base):
                if child.tag == 'path' and root.find('path') is not None: continue
                root.append(child)
        except Exception as e:
            print('  ! include failed', inc, e, file=sys.stderr)
    # own geometry
    p = root.findtext('path')
    if p:
        f = resolve(p.strip(), d, repo_root, repo_name)
        if f and f.endswith('.ac') and os.path.exists(f) and not skip.search(f.lower()):
            t0, R0 = offsets(root)
            out.append((f, T + R @ t0, R @ R0))
    for m in root.findall('model'):
        mp = (m.findtext('path') or '').strip()
        if not mp: continue
        f = resolve(mp, d, repo_root, repo_name)
        if not f or skip.search(f.lower()) or skip.search((m.findtext('name') or '').lower()):
            continue
        t1, R1 = offsets(m)
        T2, R2 = T + R @ t1, R @ R1
        if f.endswith('.ac') and os.path.exists(f):
            out.append((f, T2, R2))
        elif f.endswith('.xml') and os.path.exists(f):
            walk(f, repo_root, repo_name, skip, T2, R2, depth + 1, out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('repo'); ap.add_argument('xml'); ap.add_argument('out')
    ap.add_argument('--tex', action='append', default=[])
    ap.add_argument('--skip', default='')
    ap.add_argument('--exclude', default=r'_fast|lightsphere|shadow|light\.|glow|halo|safety.?cone|^cone[lr]$|interior|seat|\.spot$|taxi.?l(amp|ight)')
    ap.add_argument('--maxtex', type=int, default=2048)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--gear', default='')
    ap.add_argument('--body', default='', help='parts that stay on the body even if their name looks like gear (doors drawn closed)')
    ap.add_argument('--nogear', action='store_true')
    ap.add_argument('--forward', default='-x')
    a = ap.parse_args()
    skip = re.compile(SKIP_DEFAULT + ('|' + a.skip if a.skip else ''), re.I)
    parts = walk(a.xml, a.repo, os.path.basename(a.repo.rstrip('/')), skip)
    # dedupe identical part+placement
    seen, uniq = set(), []
    for f, t, R in parts:
        k = (f, tuple(np.round(t, 3)), tuple(np.round(R, 3).ravel()))
        if k not in seen: seen.add(k); uniq.append((f, t, R))
    for f, t, R in uniq:
        print('  part', os.path.relpath(f, a.repo), np.round(t, 2).tolist(), file=sys.stderr)
    if a.list: return
    convert_parts(uniq, a)


GEAR = re.compile(r'link(lower|upper)|rim(lh|rh)?\b|ngrim|mg(lh|rh)|steercyl|collar|ngdoor|gdmid|damper|[LR][BF]support|FLdamper|tailsupport|compression|tyre|tire|wheel|strut|scissor|gear|lgdoor|gear.?door|bogie|oleo|torque|axle|brake|truck|(^|[/._])(left|right|nose|central|main)[._]arm|\.arm\d|maindoor|nose.?door|(left|right|nose|central)\.(main\.)?door|main\.(left|right)\.door|shock|Tarm[LU]|(^|[/._])[LR]HArm$|TrailingArm', re.I)

def convert_parts(parts, a):
    """Merge several AC files (each with an FG-frame placement) into one glb by reusing ac2glb's writer."""
    import types
    texmap = dict(t.split('=', 1) for t in a.tex)
    ex = re.compile(a.exclude, re.I) if a.exclude else None
    groups = {}
    mats_all = []
    kept = 0
    for f, t, R in parts:
        mats, world = C.parse_ac(f)
        moff = len(mats_all); mats_all += mats
        base = os.path.dirname(f)
        # placement in AC frame
        Ra = F2A @ R @ A2F
        ta = F2A @ t
        for obj, rot, loc, name in C.flatten(world):
            if obj['verts'] is None or not obj['surfs']: continue
            if obj['hidden'] or (ex and ex.search(name)): continue
            kept += 1
            V = (rot @ obj['verts'].T).T + loc
            V = (Ra @ V.T).T + ta
            tex = obj['texture']
            if tex and re.search(r'light_?spot|transparent\.png|lightcone|light-cone', tex, re.I): continue
            if tex:
                tex = texmap.get(tex, tex)
                tp = tex if os.path.isabs(tex) else os.path.normpath(os.path.join(base, tex))
                if not os.path.exists(tp):
                    alt = os.path.join(os.path.dirname(a.xml), os.path.basename(tex))
                    tp = alt if os.path.exists(alt) else tp
                tex = tp
            rep, off = obj['texrep'], obj['texoff']
            for flags, mi, refs in obj['surfs']:
                if (flags & 0xF) != 0 or len(refs) < 3: continue
                key = (moff + (mi if mi < len(mats) else 0), tex, bool(not a.nogear and not (a.body and re.search(a.body, name, re.I)) and (GEAR.search(name) or (a.gear and re.search(a.gear, name, re.I)))))
                g = groups.setdefault(key, {'pos': [], 'uv': [], 'crease': obj['crease']})
                for k in range(1, len(refs) - 1):
                    for r in (refs[0], refs[k], refs[k + 1]):
                        g['pos'].append(V[r[0]])
                        g['uv'].append((r[1] * rep[0] + off[0], 1.0 - (r[2] * rep[1] + off[1])))
    write_glb(groups, mats_all, a, kept)


def write_glb(groups, mats, a, kept):
    import io, struct
    from PIL import Image
    def conv(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        if a.forward == '-x': return np.stack([z, y, -x], 1)
        if a.forward == '+x': return np.stack([-z, y, x], 1)
        raise ValueError(a.forward)
    allP = conv(np.concatenate([np.array(g['pos']) for g in groups.values()]))
    center = np.array([(allP[:, 0].min() + allP[:, 0].max()) / 2, float(allP[:, 1].min()), (allP[:, 2].min() + allP[:, 2].max()) / 2])
    bin_chunks, views, accs, mats_out, prims, images, textures = [], [], [], [], [], [], []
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
    def get_tex(p):
        if p in tex_index: return tex_index[p]
        if not p or not os.path.exists(p):
            if p: print('  ! missing texture', p, file=sys.stderr)
            tex_index[p] = None; return None
        try:
            im = Image.open(p); im.load()
        except Exception as e:
            print('  ! bad texture', p, e, file=sys.stderr); tex_index[p] = None; return None
        if im.mode == 'P': im = im.convert('RGBA')
        has_alpha = im.mode in ('RGBA', 'LA') and im.getextrema()[-1][0] < 250
        w, h = im.size; s = min(1.0, a.maxtex / max(w, h))
        if s < 1: im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
        buf = io.BytesIO()
        if not has_alpha:
            im.convert('RGB').save(buf, 'JPEG', quality=86); mime = 'image/jpeg'
        else:
            im.convert('RGBA').save(buf, 'PNG'); mime = 'image/png'
        images.append({'bufferView': add_view(buf.getvalue()), 'mimeType': mime})
        textures.append({'source': len(images) - 1, 'sampler': 0})
        tex_index[p] = (len(textures) - 1, has_alpha); return tex_index[p]
    tris = 0
    gear_prims = []
    for (mi, tex, isgear), g in groups.items():
        P = conv(np.array(g['pos'], dtype=np.float64)) - center
        UV = np.array(g['uv'], dtype=np.float32)
        F = np.arange(len(P)).reshape(-1, 3)
        uniq, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True)
        N = C.smooth_normals(uniq, inv.reshape(-1)[F], g['crease']).reshape(-1, 3)
        allv = np.concatenate([P.astype(np.float32), N.astype(np.float32), UV], 1)
        vu, vinv = np.unique(np.round(allv, 5), axis=0, return_inverse=True)
        vinv = vinv.reshape(-1)
        Pq = vu[:, :3].astype(np.float32); Nq = vu[:, 3:6]; UVq = vu[:, 6:8].astype(np.float32)
        ln = np.linalg.norm(Nq, axis=1, keepdims=True); ln[ln == 0] = 1; Nq = (Nq / ln).astype(np.float32)
        it, ct = (np.uint16, 5123) if len(vu) < 65535 else (np.uint32, 5125)
        I = vinv.astype(it); tris += len(I) // 3
        pa = len(accs); accs.append({'bufferView': add_view(Pq.tobytes(), 34962), 'componentType': 5126, 'count': len(Pq), 'type': 'VEC3', 'min': Pq.min(0).tolist(), 'max': Pq.max(0).tolist()})
        na = len(accs); accs.append({'bufferView': add_view(Nq.tobytes(), 34962), 'componentType': 5126, 'count': len(Nq), 'type': 'VEC3'})
        attrs = {'POSITION': pa, 'NORMAL': na}
        mat = mats[mi]; rgb = mat['rgb']
        m = {'name': mat['name'], 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorFactor': [rgb[0], rgb[1], rgb[2], 1.0 - mat['trans']], 'metallicFactor': 0.1, 'roughnessFactor': 0.55}}
        t = get_tex(tex) if tex else None
        if t:
            ua = len(accs); accs.append({'bufferView': add_view(UVq.tobytes(), 34962), 'componentType': 5126, 'count': len(UVq), 'type': 'VEC2'})
            attrs['TEXCOORD_0'] = ua
            m['pbrMetallicRoughness']['baseColorTexture'] = {'index': t[0]}
            m['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, 1.0 - mat['trans']]
            if t[1]: m['alphaMode'] = 'MASK'; m['alphaCutoff'] = 0.4
        if mat['trans'] > 0.01: m['alphaMode'] = 'BLEND'
        ia = len(accs); accs.append({'bufferView': add_view(I.tobytes(), 34963), 'componentType': ct, 'count': len(I), 'type': 'SCALAR'})
        mats_out.append(m); (gear_prims if isgear else prims).append({'attributes': attrs, 'indices': ia, 'material': len(mats_out) - 1})
    gltf = {'asset': {'version': '2.0', 'generator': 'compose.py (FlightGear model, GPL)'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
            'nodes': ([{'name': 'aircraft', 'children': [1, 2]}, {'name': 'body', 'mesh': 0}, {'name': 'gear', 'mesh': 1}] if gear_prims else [{'name': 'body', 'mesh': 0}]),
            'meshes': ([{'primitives': prims}, {'primitives': gear_prims}] if gear_prims else [{'primitives': prims}]), 'materials': mats_out, 'accessors': accs,
            'bufferViews': views, 'buffers': [{'byteLength': off}]}
    if images: gltf.update(images=images, textures=textures, samplers=[{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}])
    js = json.dumps(gltf, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
    binb = b''.join(bin_chunks); total = 28 + len(js) + len(binb)
    with open(a.out, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)
    ext = allP.max(0) - allP.min(0)
    print(json.dumps({'out': a.out, 'MB': round(total / 1e6, 2), 'objects': kept, 'gear_prims': len(gear_prims), 'triangles': tris, 'span_height_length_m': [round(float(x), 1) for x in ext]}))


if __name__ == '__main__':
    main()
