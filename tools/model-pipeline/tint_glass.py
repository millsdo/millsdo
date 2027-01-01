#!/usr/bin/env python3
"""tint_glass.py file.glb ... : darkens see-through glass in place, for models without a cabin behind the windows."""
import json, struct, sys
for f in sys.argv[1:]:
    d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); rest = d[20 + n:]
    for m in j['materials']:
        if m.get('alphaMode') == 'BLEND' and 'baseColorTexture' not in m['pbrMetallicRoughness']:   # windows, not lamps
            m['pbrMetallicRoughness'].update(baseColorFactor=[0.03, 0.045, 0.06, 0.88], roughnessFactor=0.2)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(f, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest)
