#!/usr/bin/env python3
"""tools/al/src/pave_raw.json ({airport:[[lat,lon,height m or null]...]}, measured on Google's 3D ground from the live page at every
taxiway point and gate) -> al/data/pave.json {airport:[lat*1e5, lon*1e5, height*10, ...]}, without the points that landed on
a parked aircraft, jet bridge or roof (well above what real pavement could climb from its neighbors)."""
import json, math, pathlib
R=pathlib.Path(__file__).resolve().parents[2]
raw=json.load(open(R/'tools/al/src/pave_raw.json')); out={}; drop={}
for a,pts in raw.items():
    P=[p for p in pts if p[2] is not None]; n0=len(P)
    def nb(i,S):
        la,lo,h=P[i]; k=math.cos(math.radians(la))
        for j in S:
            if j!=i:
                d=math.hypot((P[j][0]-la)*111320,(P[j][1]-lo)*111320*k)
                if d<130: yield h-P[j][2],1.0+.03*d
    S=set(range(n0))
    while True:      # worst offender first: too high above at least two neighbors
        v={i:sum(1 for dh,t in nb(i,S) if dh>t) for i in S}; w={i:max([dh-t for dh,t in nb(i,S)],default=0) for i in S if v[i]>=2}
        if not w: break
        S.discard(max(w,key=w.get))
    S-={i for i in list(S) if sum(1 for dh,t in nb(i,S) if -dh>t)>=3}      # holes
    out[a]=[x for i in sorted(S) for x in (round(P[i][0]*1e5),round(P[i][1]*1e5),round(P[i][2]*10))]
    drop[a]=n0-len(S)
json.dump(out,open(R/'al/data/pave.json','w'),separators=(',',':'))
print(sum(len(v)//3 for v in out.values()),'points kept;','dropped',sum(drop.values()),{k:v for k,v in drop.items() if v>2})
