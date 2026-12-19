import sys,json,struct
exec(open('/tmp/glbpeek.py').read().split("j,b=load")[0])
f=sys.argv[1]; j,bb=load(f)
for pi in (25,26,28):
    p=j['meshes'][0]['primitives'][pi]; P=acc(j,bb,p['attributes']['POSITION']); print('body',pi,P.min(0).round(1),P.max(0).round(1))
if len(sys.argv)>2:
    raw=open(f,'rb').read(); l=struct.unpack('<I',raw[12:16])[0]; rest=raw[20+l:]
    body,gear=j['meshes'][0]['primitives'],j['meshes'][1]['primitives']
    tog=[body[i] for i in (25,26,28)]; tob=[gear[0]]
    j['meshes'][0]['primitives']=[p for i,p in enumerate(body) if i not in (25,26,28)]+tob
    j['meshes'][1]['primitives']=gear[1:]+tog
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*((4-len(js)%4)%4)
    out=raw[:12]+struct.pack('<I',len(js))+b'JSON'+js+rest; out=out[:8]+struct.pack('<I',len(out))+out[12:]
    open(f,'wb').write(out); print('fixed',f)
