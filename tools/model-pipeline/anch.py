import sys,glob,json
exec(open('/tmp/glbpeek.py').read().split("j,b=load")[0])
import numpy as np
out={}
for f in sorted(glob.glob('*.glb')):
    try:
        j,b=load(f)
        P=[]
        for m in j['meshes'][:1]:   # body only (gear mesh is index 1)
            for p in m['primitives']: P.append(acc(j,b,p['attributes']['POSITION']))
        P=np.vstack(P)
        x,y,z=P[:,0],P[:,1],P[:,2]; L=z.max()-z.min()
        l=P[x.argmax()]; r=P[x.argmin()]
        c=P[np.abs(x)<max(0.6,0.03*(x.max()-x.min()))]
        nose=c[c[:,2].argmax()]
        mid=c[(c[:,2]>z.min()+0.3*L)&(c[:,2]<z.max()-0.3*L)]
        top=mid[mid[:,1].argmax()] if len(mid) else c[c[:,1].argmax()]
        lowc=c[c[:,1]<=top[1]+0.05]
        tail=lowc[lowc[:,2].argmin()] if len(lowc) else c[c[:,2].argmin()]
        bot=mid[mid[:,1].argmin()] if len(mid) else c[c[:,1].argmin()]
        R=lambda v:[round(float(t),2) for t in v]
        out[f[:-4]]={'l':R(l),'r':R(r),'t':R(tail),'b':R(top),'n':R(nose),'u':R(bot)}
    except Exception as e: print(f,e,file=sys.stderr)
print(json.dumps(out,separators=(',',':')))
