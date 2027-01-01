import json,math,pathlib
SRC=str(pathlib.Path(__file__).resolve().parent/'src')
f=json.load(open(SRC+'/faa.json')); x=json.load(open(SRC+'/xpos.json')); XP=x['XP']; OS=x['OS']
def D(a,b,c,d): return math.hypot((a-c)*111320,(b-d)*111320*math.cos(math.radians(a)))
ends={}
for e in f['end']:
    if 'LAT_DECIMAL' in e and 'LONG_DECIMAL' in e: ends.setdefault(e['ARPT_ID'],{}).setdefault(e['RWY_ID'],[]).append((float(e['LAT_DECIMAL']),float(e['LONG_DECIMAL'])))
def rd(i,la,lo):
    b=1e9
    for R in ends.get(i,{}).values():
        if len(R)<2: continue
        k=111320*math.cos(math.radians(la)); ax,ay=(R[0][1]-lo)*k,(R[0][0]-la)*111320; bx,by=(R[1][1]-lo)*k,(R[1][0]-la)*111320
        dx,dy=bx-ax,by-ay; t=max(0,min(1,-(ax*dx+ay*dy)/(dx*dx+dy*dy))); b=min(b,math.hypot(ax+t*dx,ay+t*dy))
    return b
def c(o): return o['p'] if 'p' in o else [sum(p[k] for p in o['g'])/len(o['g']) for k in(0,1)]
P={}
for b in f['base']:
    i=b['ARPT_ID']; la,lo=float(b['LAT_DECIMAL']),float(b['LONG_DECIMAL']); q={'ws':[],'bcn':[],'twr':[]}
    for r in XP.get(i,{}).get('rows',[]):
        s=r.split(); k={'19':'ws','18':'bcn','14':'twr'}.get(s[0])
        if k and D(la,lo,float(s[1]),float(s[2]))<5000: q[k].append([float(s[1]),float(s[2]),'xp',' '.join(s[3:]),round(rd(i,float(s[1]),float(s[2])))])
    for o in OS:
        t=o['t']; k='ws' if t.get('aeroway')=='windsock' else 'bcn' if 'beacon' in (t.get('aeroway',''),t.get('man_made','')) else 'twr' if ('control_tower'==t.get('aeroway') or t.get('service')=='aircraft_control' or t.get('tower:type') in('airport_control',)) else None
        if not k: continue
        p=c(o)
        if D(la,lo,*p)<3000: q[k].append([*p,'osm',t.get('name',''),round(rd(i,*p))])
    P[i]=q
if __name__=='__main__': json.dump(P,open(SRC+'/pos.json','w'))
if __name__=='__main__':
    for i,q in P.items(): print(i,XP.get(i,{}).get('when','')[:10] if XP.get(i) else '-','WS',[(w[2],w[4]) for w in q['ws']],'BCN',[(w[2],w[3],w[4]) for w in q['bcn']],'TWR',[(w[2],w[3][:22]) for w in q['twr']])
    lit={b['ARPT_ID']:b.get('BCN_LENS_COLOR') for b in f['base']}
    print('no ws',[i for i,q in P.items() if not q['ws']]); print('no bcn',[i for i,q in P.items() if not q['bcn'] and lit[i]])
