#!/usr/bin/env python3
"""swap_tex.py in.glb out.glb <image_index> new.png|jpg   (or: swap_tex.py in.glb --list)
Replaces one embedded texture in a .glb and rebuilds the binary chunk."""
import json, struct, sys, io
from PIL import Image
def load(p):
    b = open(p, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]
    g = json.loads(b[20:20+jl]); bl = struct.unpack('<I', b[20+jl:24+jl])[0]; binb = b[28+jl:28+jl+bl]
    return g, binb
g, binb = load(sys.argv[1])
if sys.argv[2] == '--list':
    for i, im in enumerate(g['images']):
        v = g['bufferViews'][im['bufferView']]; d = binb[v['byteOffset']:v['byteOffset']+v['byteLength']]
        print(i, im.get('mimeType'), Image.open(io.BytesIO(d)).size, v['byteLength'])
    sys.exit()
out, idx, newf = sys.argv[2], int(sys.argv[3]), sys.argv[4]
im = g['images'][idx]; nb = open(newf, 'rb').read()
im['mimeType'] = 'image/jpeg' if newf.lower().endswith(('.jpg', '.jpeg')) else 'image/png'
chunks = []; off = 0
for vi, v in enumerate(g['bufferViews']):
    d = nb if vi == im['bufferView'] else binb[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]
    pad = (-off) % 4; chunks.append(b'\0' * pad); off += pad
    v['byteOffset'] = off; v['byteLength'] = len(d); chunks.append(d); off += len(d)
nbin = b''.join(chunks); nbin += b'\0' * ((-len(nbin)) % 4)
g['buffers'][0]['byteLength'] = len(nbin)
js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
total = 12 + 8 + len(js) + 8 + len(nbin)
open(out, 'wb').write(struct.pack('<III', 0x46546C67, 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(nbin), 0x004E4942) + nbin)
print('ok', out, total)
