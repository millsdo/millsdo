"""Builds tn/data/divisions.json: the county lines between West, Middle and East Tennessee (the Grand Divisions set in state law, TCA 4-1-201 to 204).
Usage: divisions.py county.json   (Census cartographic county boundaries)"""
import json,sys,math,pathlib
W='Benton Carroll Chester Crockett Decatur Dyer Fayette Gibson Hardeman Hardin Haywood Henderson Henry Lake Lauderdale Madison McNairy Obion Shelby Tipton Weakley'.split()
E='Anderson Bledsoe Blount Bradley Campbell Carter Claiborne Cocke Cumberland Grainger Greene Hamblen Hamilton Hancock Hawkins Jefferson Johnson Knox Loudon McMinn Marion Meigs Monroe Morgan Polk Rhea Roane Scott Sevier Sullivan Unicoi Union Washington'.split()
F=[f for f in json.load(open(sys.argv[1]))['features'] if f['properties'].get('STATEFP',f['properties'].get('STATE'))=='47']
names={f['properties']['NAME'] for f in F}; assert len(F)==95 and len(W)==21 and len(E)==33 and set(W+E)<=names,(len(F),set(W+E)-names)
seg={}
for f in F:
    n=f['properties']['NAME'];d='W' if n in W else 'E' if n in E else 'M';g=f['geometry']
    for poly in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
        for r in poly:
            p=[(round(c[0],6),round(c[1],6)) for c in r]
            for a,b in zip(p,p[1:]):
                if a!=b: seg.setdefault(frozenset((a,b)),set()).add(d)
def chain(pair):
    adj={}
    for s,d in seg.items():
        if d==pair: a,b=tuple(s); adj.setdefault(a,set()).add(b); adj.setdefault(b,set()).add(a)
    out=[]
    while adj:
        st=next((k for k,v in adj.items() if len(v)==1),next(iter(adj))); l=[st]
        while adj.get(l[-1]):
            a=l[-1]; b=adj[a].pop(); adj[b].discard(a); l.append(b)
            if not adj[a]: del adj[a]
        adj.pop(l[-1],None) if not adj.get(l[-1]) else None
        out.append(l)
    return out
def simp(p,t):
    keep={0,len(p)-1};st=[(0,len(p)-1)]
    while st:
        a,b=st.pop();m=0;k=None;(ax,ay),(bx,by)=p[a],p[b];L=math.hypot(bx-ax,by-ay)
        for i in range(a+1,b):
            x,y=p[i];dd=abs((bx-ax)*(ay-y)-(ax-x)*(by-ay))/L if L else math.hypot(x-ax,y-ay)
            if dd>m:m,k=dd,i
        if m>t: keep.add(k);st+=[(a,k),(k,b)]
    return [p[i] for i in sorted(keep)]
res=[]
for pr in({'W','M'},{'M','E'}):
    c=[l for l in chain(pr) if len(l)>1]; print(pr,[len(l) for l in c],[(l[0],l[-1]) for l in c]); res+=[[round(v,4) for q in simp(l,.0008) for v in q] for l in c]
json.dump(res,open(pathlib.Path(__file__).resolve().parents[2]/'tn/data/divisions.json','w'),separators=(',',':'))
f=pathlib.Path(__file__).resolve().parent/'src/faa.json'; A=pathlib.Path(__file__).resolve().parents[2]/'tn/airports.js'
t=A.read_text();reg={a['faa']:a['reg'] for a in json.loads(t[t.index('= [')+2:t.rindex(']')+1])}
for b in json.load(open(f))['base']:
    n=b['COUNTY_NAME'].title().replace('Mc ','Mc');n={'Mcminn':'McMinn','Mcnairy':'McNairy','De Kalb':'DeKalb'}.get(n,n); d='West' if n.lower() in map(str.lower,W) else 'East' if n.lower() in map(str.lower,E) else 'Middle'
    if reg[b['ARPT_ID']]!=d: print('region mismatch',b['ARPT_ID'],n,reg[b['ARPT_ID']],d)
