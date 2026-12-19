import json,math,re
raw=open('/tmp/rwyh_vals.txt').read().strip()
vals=[int(v)+500 for v in raw.split(',')]
R=[[35.0545948,-89.9761710,35.0240501,-89.9755271],[35.0494858,-89.9874420,35.0238848,-89.9868923],[35.0488167,-89.9729508,35.0240938,-89.9724318],[35.0586239,-89.9857371,35.0577813,-89.9558560]]
pts=[]
for la1,lo1,la2,lo2 in R:
    dy=(la2-la1)*111320; dx=(lo2-lo1)*91200; L=math.hypot(dx,dy); ux=dx/L; uy=dy/L; n=math.ceil((L+120)/25)
    for k in range(n+1):
        s=-60+k*25
        for o in (-22,-11,0,11,22):
            x=ux*s-uy*o; y=uy*s+ux*o; pts.append((la1+y/111320, lo1+x/91200))
miss={1509,1514,1638,1643,1762,1767,1931}
keep=[p for i,p in enumerate(pts) if i not in miss]
assert len(keep)==len(vals),(len(keep),len(vals))
out=[[round(p[0]*1e5),round(p[1]*1e5),v] for p,v in zip(keep,vals)]
json.dump({'note':'Runway surface heights (m above ellipsoid x10), measured from the Google 3D tiles at full detail, 2026-12-18','p':out},open('heights-rwy.json','w'),separators=(',',':'))
print(len(out), out[0], out[-1])
