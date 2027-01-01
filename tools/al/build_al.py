"""Alabama copy of tools/tn/build_tn.py. Builds al/airports.js and al/data/<id>.json (taxiways, gates) from the FAA NASR cycle of 24 Dec 2026, the FAA Digital Obstacle
File, X-Plane Scenery Gateway apt.dat rows, OpenStreetMap and positions measured on aerial photos."""
import json,math,re,egm96,sys
from pos import ends as ENDS, rd, SRC
OUT=sys.argv[1] if len(sys.argv)>1 else SRC+'/../../../al'
f=json.load(open(SRC+'/faa.json'));x=json.load(open(SRC+'/xpos.json'));P=json.load(open(SRC+'/pos.json'));DOF=json.load(open(SRC+'/dofp.json'))
XP=x['XP'];OS=x['OS']
K=111320.0
def D(a,b,c,d): return math.hypot((a-c)*K,(b-d)*K*math.cos(math.radians(a)))
def brg(a,b): return math.degrees(math.atan2((b[1]-a[1])*math.cos(math.radians(a[0])),b[0]-a[0]))%360
def off(p,h,d): r=math.radians(h); return (p[0]+d*math.cos(r)/K,p[1]+d*math.sin(r)/(K*math.cos(math.radians(p[0]))))
EAST=set()          # all of Alabama is on Central time
NAMES={'0J0': 'Abbeville Muni', 'BFZ': 'Albertville Regional (Thomas J Brumlik Field)', 'ANB': 'Anniston Regional', '26A': 'Ashland/Lineville', '0R1': 'Atmore Muni', 'AUO': 'Auburn University Regional', '1R8': 'Bay Minette Muni', 'EKY': 'Bessemer National', '0A8': 'Bibb County', 'M22': 'Bill Pugh Field', 'BHM': 'Birmingham-Shuttlesworth Intl', '12J': 'Brewton Muni', '09A': 'Butler-Choctaw County', '61A': 'Camden Muni', '14J': 'Carl Folsom', 'PYP': 'Centre-Piedmont-Cherokee County Regional', '02A': 'Chilton County', '11A': 'Clayton Muni', '9A4': 'Courtland', 'SEM': 'Craig Field', 'CMD': 'Cullman Regional (Folsom Field)', 'DYA': 'Demopolis Regional', 'DHN': 'Dothan Regional', 'EDN': 'Enterprise Muni', '3A7': 'Eutaw Muni', 'GZH': 'Evergreen Regional (Middleton Field)', '0J4': 'Florala Muni', '04A': 'Frank Sikes', '07A': 'Franklin Field', '33J': 'Geneva Muni', 'AIV': 'George Downer', '7A0': 'Greensboro Muni', 'JKA': 'Gulf Shores Intl (Jack Edwards Field)', '8A1': 'Guntersville Muni (Joe Starnes Field)', 'CQF': 'H.L. Sonny Callahan', '5M0': 'Hartselle-Morgan County Regional', 'M38': 'Hazel Green', 'HDL': 'Headland Muni', '5R4': 'Holk Field at Foley Muni', 'MDQ': 'Huntsville Executive (Tom Sharp Jr. Field)', 'HSV': 'Huntsville Intl (Carl T. Jones Field)', '4A9': 'Isbell Field', '4R3': 'Jackson Muni', '4R9': 'Jeremiah Denton', 'M55': 'Lamar County', '7A3': 'Lanett Regional', '1A4': 'Logan Field', 'PRN': 'Mac Crenshaw Memorial', 'HAB': 'Marion County-Rankin Fite', 'SCD': 'Merkel Field Sylacauga Muni', 'BFM': 'Mobile Intl', 'MOB': 'Mobile Regional', 'MVC': 'Monroe County Aeroplex', 'MGM': 'Montgomery Regional (Dannelly Field)', '06A': 'Moton Field Muni', '3M8': 'North Pickens', 'GAD': 'Northeast Alabama Regional', 'MSL': 'Northwest Alabama Regional', '71J': 'Ozark-Blackwell Field', '1M4': 'Posey Field', '1A9': 'Prattville-Grouby Field', 'DCU': 'Pryor Field Regional', 'M95': 'Richard Arthur Field', '7A5': 'Roanoke Muni (Enloe)', '20A': 'Robbins Field', '5R1': 'Roy Wilcox', '4A6': 'Scottsboro Muni-Word Field', 'EET': 'Shelby County', '79J': 'South Alabama Regional at Bill Benton Field', 'PLR': 'St. Clair County', '2R5': 'St. Elmo', '7A6': 'Stevenson', 'ASN': 'Talladega Muni', 'ALX': 'Thomas C. Russell Field', 'TOI': 'Troy Muni at N. Kenneth Campbell Field', 'TCL': 'Tuscaloosa National', 'A08': 'Vaiden Field', 'JFX': 'Walker County-Bevill Field', 'EUF': 'Weedon Field', '08A': 'Wetumpka Muni'}
# windsock / segmented circle measured on aerial photos: meters along the runway from its first-listed end, meters right of it
PHOTO={'GAD':(1510,-155),'MDQ':(485,-147),'ASN':(1071,-155),'79J':(862,-165),'07A':(1022,-135)}
KNOWN={}
# FAA record says no wind indicator at all
NO_WS={"3A7","A08"}
# FAA remarks: every airport light out of service, or just the beacon
DARK={"7A6","M55","A08"}; BCN_OTS={"3M8","7A6","A08","M55"}; PAPI_OTS={("09A","30")}
# Frank Sikes: FAA remark says the first 750 ft of runway 04 and 875 ft of runway 22 have no edge lights
UNLIT={("04A","04"):750,("04A","22"):875}
# runway ends the FAA file leaves blank: Houston County measured on the aerial photo; the others from X-Plane (checked on the photo)
FIX={}
# beacons the map sources miss: FAA obstacle-file structure of beacon height nearest the ramp (min..max ft, distance from runway m)
BCN_DOF={'DYA':(60,241),'DCU':(58,242),'TCL':(59,238)}
# beacon positions corrected by Lee
BCN_KNOWN={}
LIKELY={'DYA','DCU','TCL'}
# VASI near and far boxes measured on aerial photos: meters from the runway end, and out from the centerline. X-Plane gives the midpoint
# between the two bars, so where the photo doesn't show them they go 300 ft apart around that.
VASI={('5M0','36'):(154,245,28),('JFX','09'):(122,335,33),('JFX','27'):(183,396,33)}
by=lambda rows,k='ARPT_ID':{i:[r for r in rows if r[k]==i] for i in NAMES}
RW,EN=by(f['rwy']),by(f['end']); GS={(g['ARPT_ID'],g['RWY_END_ID']):float(g['G_S_ANGLE']) for g in f['gs'] if g.get('G_S_ANGLE')}
AW={a[5]:a[1] for a in f['awos'] if a[5]}
hard=lambda s:re.search(r'ASPH|CONC|PEM',s or '')
geo0=-29.6-egm96.undulation(35.042411,-89.976679)
air=[];report=[]
for b in f['base']:
    i=b['ARPT_ID'];la,lo=float(b['LAT_DECIMAL']),float(b['LONG_DECIMAL']);el=float(b['ELEV']);rw=[];closed=[]
    for r in RW[i]:
        rid=r['RWY_ID']
        if rid.startswith('H') or not hard(r.get('SURFACE_TYPE_CODE')): continue
        if 'WATER' in (r.get('SURFACE_TYPE_CODE') or ''): continue
        o={'len':int(float(r['RWY_LEN'])),'wft':int(float(r['RWY_WIDTH'])),'w':round(float(r['RWY_WIDTH'])*.3048,1),'sfc':r['SURFACE_TYPE_CODE'],'lgt':None if i in DARK else r.get('RWY_LGT_CODE')}
        es=[e for e in EN[i] if e['RWY_ID']==rid]; assert len(es)==2,(i,rid)
        for k,e in zip('ab',es):
            n=e['RWY_END_ID'];fx=FIX.get(i,{}).get(n)
            q={'id':n.lstrip('0') or n}
            if fx: q.update(lat=fx[0],lon=fx[1],el=fx[2])
            else: q.update(lat=float(e['LAT_DECIMAL']),lon=float(e['LONG_DECIMAL']),el=float(e.get('RWY_END_ELEV') or el))
            if e.get('DISPLACED_THR_LEN'): q['dt']=round(float(e['DISPLACED_THR_LEN'])*.3048,1)
            if (i,n) in UNLIT: q['ul']=round(UNLIT[i,n]*.3048)
            if e.get('APCH_LGT_SYSTEM_CODE') and i not in DARK: q['app']=e['APCH_LGT_SYSTEM_CODE']
            if e.get('RWY_END_LGTS_FLAG')=='Y' and i not in DARK: q['reil']=True
            v=None if i in DARK or (i,n) in PAPI_OTS else e.get('VGSI_CODE')
            if v:
                q['papi']=int(v[1]); q['side']=v[2]; q['vt']=v[0]
            ang=e.get('VISUAL_GLIDE_PATH_ANGLE'); g=GS.get((i,n))
            if v: q['gs']=float(ang) if ang else (g or 3)
            elif g: q['gs']=g
            if e.get('CNTRLN_LGTS_AVBL_FLAG')=='Y': o['cl']=True
            if e.get('TDZ_LGT_AVBL_FLAG')=='Y': q['tdz']=True
            o[k]=q
        A,B=(o['a']['lat'],o['a']['lon']),(o['b']['lat'],o['b']['lon'])
        L=D(*A,*B); 
        if abs(L/.3048-o['len'])>60: report.append(f'{i} {rid}: published {o["len"]} ft, ends measure {L/.3048:.0f} ft')
        # real PAPI spot from X-Plane where one matches this end
        for q,(S,T) in((o['a'],(A,B)),(o['b'],(B,A))):
            h=brg(S,T)
            if not q.get('papi'): continue
            for row in XP.get(i,{}).get('rows',[]):
                s=row.split()
                if s[0]!='21' or abs((float(s[4])-h+180)%360-180)>12: continue
                p=(float(s[1]),float(s[2])); d=D(*S,*p); a=math.radians(brg(S,p)-h); al=d*math.cos(a)-q.get('dt',0); lt=d*math.sin(a)
                if 60<al<750 and o['w']/2+4<abs(lt)<80:
                    q['pd']=round(al); q['pl']=round(abs(lt)); break
        for q in(o['a'],o['b']):
            if not q.get('papi') or q['vt']=='P': continue
            m=next((v for (j,n),v in VASI.items() if j==i and n.lstrip('0')==q['id']),None)
            if m: q['pd'],q['vf'],q['pl']=round(m[0]-q.get('dt',0)),round(m[1]-q.get('dt',0)),m[2]
            elif 'pd' in q: q['pd'],q['vf']=max(10,q['pd']-46),max(10,q['pd']-46)+91
        rw.append(o)
    rw.sort(key=lambda o:-o['len']); R=rw[0]; A,B=(R['a']['lat'],R['a']['lon']),(R['b']['lat'],R['b']['lon']); h=brg(A,B); L=D(*A,*B)
    def dist_r(p):
        p=p[:2]
        m=1e9
        for o in rw:
            a0,b0=(o['a']['lat'],o['a']['lon']),(o['b']['lat'],o['b']['lon']);H=brg(a0,b0);d=D(*a0,*p);t=math.radians(brg(a0,p)-H);al=d*math.cos(t);LL=D(*a0,*b0)
            m=min(m,abs(d*math.sin(t)) if 0<=al<=LL else min(d,D(*b0,*p)))
        return m
    # OSM taxiways
    c=lambda o:o['p'] if 'p' in o else [sum(p[k] for p in o['g'])/len(o['g']) for k in(0,1)]
    els=[o for o in OS if o['t'].get('aeroway') in('taxiway','taxilane','runway','gate','parking_position') and D(la,lo,*c(o))<(6000 if i in('BHM','HSV','MOB','BFM') else 3500)]
    # leave out neighbors' pavement (Nashville/Tune never overlap, but keep the nearest-airport rule)
    els=[o for o in els if min(NAMES,key=lambda j:D(*BASE[j],*c(o)))==i] if (BASE:={q['ARPT_ID']:(float(q['LAT_DECIMAL']),float(q['LONG_DECIMAL'])) for q in f['base']}) else els
    tx=[p for o in els if o['t'].get('aeroway') in('taxiway','taxilane') for p in o['g']]
    ramp=max((p for p in tx if 40<dist_r(p)<400),key=dist_r,default=None)
    # windsocks
    src='';ws=[]
    if i in NO_WS: src='none'
    elif i in KNOWN: ws=KNOWN[i];src='known'
    elif i in PHOTO:
        s,v=PHOTO[i]; 
        # PHOTO distances run from the end that was listed first in the measuring page
        E0=next(iter(v2 for v2 in [max((q for q in ENDS[i].values() if len(q)==2),key=lambda q:D(*q[0],*q[1]))]));H=brg(E0[0],E0[1]); p=off(off(E0[0],H,s),H+90,v); ws=[list(p)];src='photo'
    else:
        C=[w for w in P[i]['ws'] if not(i=='14J' or (w[2]=='xp' and w[4]>400))]; far=[w for w in C if w[2]=='osm' or dist_r(w)>=60]
        if far:
            far.sort(key=lambda w:w[2]!='osm'); src='mapped'
            for w in far:
                if all(D(*w[:2],*u)>45 for u in ws): ws.append(w[:2])
        elif C: ws=[w[:2] for w in C];src='community'
    if not ws and src!='none':
        sg=1
        if ramp: t=math.radians(brg(A,ramp)-h); sg=1 if math.sin(t)>0 else -1
        ws=[list(off(off(A,h,L/2),h+90*-sg,75))];src='estimate'
    # beacon
    bc=None
    if b.get('BCN_LENS_COLOR') and i not in BCN_OTS:
        near=[o for o in DOF if D(la,lo,o[0],o[1])<3500 and o[2] in('NAVAID','TOWER','POLE')]
        if i in BCN_KNOWN: bc=dict(zip(('lat','lon','ft'),BCN_KNOWN[i]),src='known')
        elif P[i]['bcn']:
            q=P[i]['bcn'][0]; m=[o for o in near if D(*q[:2],*o[:2])<35 and 35<=o[3]<=100]; m.sort(key=lambda o:D(*q[:2],*o[:2]))
            bc={'lat':q[0],'lon':q[1],'ft':m[0][3] if m else 50,'src':'mapped+FAA' if m else 'mapped'}
            if m: bc['lat'],bc['lon']=m[0][0],m[0][1]
        elif i in BCN_DOF:
            a,dd=BCN_DOF[i]; m=[o for o in near if o[3]==a and abs(rd(i,o[0],o[1])-dd)<3]; assert m,i
            bc={'lat':m[0][0],'lon':m[0][1],'ft':a,'src':'FAA obstacle, likely' if i in LIKELY else 'FAA obstacle'}
        else:
            if ramp: p=off(ramp,brg(A,ramp) if False else (h+90 if math.sin(math.radians(brg(A,ramp)-h))>0 else h-90),40)
            else: p=off(off(A,h,L/2),h+90,160)
            bc={'lat':p[0],'lon':p[1],'ft':50,'src':'estimate'}
        bc['lat']=round(bc['lat'],6);bc['lon']=round(bc['lon'],6)
    # tower
    tw=None;tt=b.get('TWR_TYPE_CODE','').startswith('ATCT')
    if tt:
        c2=[o for o in DOF if o[2]=='CTRL TWR' and D(la,lo,o[0],o[1])<3000]
        if c2: tw={'lat':round(c2[0][0],6),'lon':round(c2[0][1],6),'top':None,'ft':c2[0][3]}
        elif i=='AUO': tw={'lat':32.620875,'lon':-85.43413,'top':None,'ft':60}          # X-Plane position; height assumed
        elif i=='JKA': tw={'lat':30.287692,'lon':-87.673587,'top':None,'ft':105}
    fr={}
    for q in f['frq']:
        if q[0]!=i: continue
        if 'CTAF' in q[3]: fr.setdefault('CTAF',q[2])
        if q[3].startswith('LCL'): fr.setdefault('Tower',q[2])
        if 'UNICOM' in q[3]: fr.setdefault('UNICOM',q[2])
        if 'ATIS' in q[3]: fr.setdefault('ATIS',q[2])
    lg=' '.join(r[4] for r in f['rmk'] if r[0]==i and r[2]=='LGT_SKED')
    reg='North' if la>33.84 else 'Central' if la>32 else 'South'
    ID=('K'+i) if b.get('ICAO_ID') else i
    a={'id':ID,'faa':i,'name':NAMES[i],'city':b['CITY'].title().replace('St ','St. ').split('/')[0],'lat':round((A[0]+B[0])/2,7) if i in FIX else la,'lon':round((A[1]+B[1])/2,7) if i in FIX else lo,'elevFt':el,'gd':round(egm96.undulation(la,lo)+geo0,1),'reg':reg,'tz':'E' if i in EAST else 'C','rwys':rw,'ws':[[round(p[0],6),round(p[1],6)] for p in ws],'wsSrc':src,'wsLit':b.get('WIND_INDCR_FLAG')=='Y-L','bcn':bc,'awos':AW.get(b['SITE_NO']),'freq':fr}
    if b.get('ICAO_ID'): a['iata']=i
    if tw: a['twr']=tw
    ac=[q for q in f['atc'] if q[0]==i]
    a['apch']=(ac[0][4] if ac and ac[0][4] else '').title().replace('Artcc','Center'); a['ctr']=b.get('ARTCC_NAME','').title()
    if i in('BHM','HSV','MOB','BFM','MGM','DHN'): a['big']=True
    if closed: a['closed']=closed
    if i in DARK: a['lgtOts']=True          # every light out of service
    if i in BCN_OTS and b.get('BCN_LENS_COLOR'): a['bcnOts']=True
    if not any(o['lgt'] for o in rw): a['twyDark']=True
    if lg: a['lgtNote']=lg
    if b.get('OWNERSHIP_TYPE_CODE')=='PR': a['priv']=True
    # facts for the Airport Info card, straight from the FAA airport record
    cty=b['COUNTY_NAME'].title(); cty=re.sub(r'^Mc (\w)',lambda m:'Mc'+m[1].upper(),cty).replace('De Kalb','DeKalb').replace('St Clair','St. Clair')
    inf={'cty':cty,'mi':int(float(b.get('DIST_CITY_TO_AIRPORT') or 0)),'dir':b.get('DIRECTION_CODE',''),'ac':round(float(b.get('ACREAGE') or 0))}
    for k,c in(('fuel','FUEL_TYPES'),('svc','OTHER_SERVICES')):
        if b.get(c): inf[k]=b[c].split(',')
    for k,c in(('af','AIRFRAME_REPAIR_SER_CODE'),('pp','PWR_PLANT_REPAIR_SER'),('o2b','BOTTLED_OXY_TYPE'),('o2k','BULK_OXY_TYPE')):
        if b.get(c) and b[c]!='NONE': inf[k]=b[c]
    for k,c in(('hgr','TRNS_STRG_HGR_FLAG'),('tie','TRNS_STRG_TIE_FLAG')):
        if b.get(c)=='Y': inf[k]=True
    if b.get('LNDG_FEE_FLAG'): inf['fee']=b['LNDG_FEE_FLAG']=='Y'
    if b.get('FAR_139_CARRIER_SER_CODE')=='S': inf['air']=True
    if b['TWR_TYPE_CODE']!='NON-ATCT': inf['twr']=True
    own=[q for q in f['frq'] if q[0]==i]
    if inf.get('twr') and any(q[3]=='CLASS C' and q[1]=='ATCT-TRACON' for q in own): inf['cls']='C'
    elif inf.get('twr'): inf['cls']='D'
    fq={}
    for q in own:          # civil VHF only
        m=re.match(r'\d+\.\d+$',q[2]); use=q[3]
        if not m or not 118<=float(q[2])<137: continue
        lab='AWOS/ASOS' if q[1]=='ASOS_AWOS' else 'ATIS' if 'ATIS' in use else 'Clearance' if use.startswith('CD') else 'Ground' if use.startswith('GND') else 'Tower' if use.startswith('LCL') else 'CTAF' if use=='CTAF' else 'UNICOM' if use=='UNICOM' else 'Center' if q[1]=='RCAG' else None
        labs=[lab] if lab else [l for l,c in(('Approach','APCH'),('Departure','DEP')) if re.search(c+'/[PS]',use)]
        for l in labs:
            if q[2] not in fq.setdefault(l,[]): fq[l].append(q[2])
    if fq.get('Approach')==fq.get('Departure') and fq.get('Approach'): fq['App/Dep']=fq.pop('Approach'); fq.pop('Departure')
    if 'App/Dep' in fq or 'Approach' in fq: fq.pop('Center',None)
    inf['fq']=[[l,fq[l]] for l in('ATIS','AWOS/ASOS','Clearance','Ground','Tower','CTAF','UNICOM','App/Dep','Approach','Departure','Center') if l in fq]
    rm=[('ATTENDANCE: ' if r[1]=='AIRPORT_ATTEND_SCHED' else '')+re.sub(r'\s+',' ',r[4]).strip() if r[2]!='RWY_END_ID' and r[2]!='VGSI_CODE' else f"RWY {r[3]}: "+re.sub(r'\s+',' ',r[4]).strip() for r in f['rmk'] if r[0]==i and r[2] in('GENERAL_REMARK','TPA','RWY_END_ID','VGSI_CODE','DAY','MONTH')]
    if rm: inf['rmk']=list(dict.fromkeys(rm))
    for r in rw:
        R=next(x for x in RW[i] if {x['RWY_ID'].split('/')[0].lstrip('0'),x['RWY_ID'].split('/')[1].lstrip('0')}=={r['a']['id'].lstrip('0'),r['b']['id'].lstrip('0')})
        if R.get('COND'): r['cond']=R['COND'].lower()
        if R.get('TREATMENT_CODE')=='GRVD': r['grv']=True
        for e in(r['a'],r['b']):
            x=next(x for x in EN[i] if x['RWY_ID']==R['RWY_ID'] and x['RWY_END_ID'].lstrip('0')==e['id'].lstrip('0'))
            if x.get('RIGHT_HAND_TRAFFIC_PAT_FLAG'): e['tp']='R' if x['RIGHT_HAND_TRAFFIC_PAT_FLAG']=='Y' else 'L'
            if x.get('OBSTN_TYPE') and x.get('OBSTN_HGT') and x.get('DIST_FROM_THR'): e['ob']=[{'PLINE':'power line','RR':'railroad'}.get(x['OBSTN_TYPE'],x['OBSTN_TYPE'].lower()),int(float(x['OBSTN_HGT'])),int(float(x['DIST_FROM_THR']))]
            l=next((l for l in f['ils'] if l['ARPT_ID']==i and l['RWY_END_ID'].lstrip('0')==e['id'].lstrip('0')),None)
            if l: e['ils']=[{'LS':'ILS','LD':'ILS/DME','LC':'LOC','LE':'LOC/DME','LA':'LDA','DD':'LDA/DME','LG':'LOC/GS'}[l['SYSTEM_TYPE_CODE']],l.get('CATEGORY',''),l['LOC_FREQ']]
    a['inf']=inf
    air.append(a)
    ids={}
    def nid(p): return ids.setdefault((round(p[0],6),round(p[1],6)),len(ids)+1)
    E=[]
    for o in els:
        t={k:v for k,v in o['t'].items() if k in('aeroway','ref','name','width')}
        if o['y']=='n': E.append({'type':'node','lat':o['p'][0],'lon':o['p'][1],'tags':t})
        else: E.append({'type':'way','tags':t,'nodes':[nid(p) for p in o['g']],'g':[round(v,6) for p in o['g'] for v in p]})
    json.dump({'elements':E},open(f'{OUT}/data/{ID}.json','w'),separators=(',',':'))
# runway surface every ~75 m, measured on Google's 3D ground from the live page (ellipsoid meters); gaps filled, single spikes removed
import os
HT=json.load(open(SRC+'/heights.json')) if os.path.exists(SRC+'/heights.json') else None
for a in air if HT else []:
    for k,r in enumerate(a['rwys']):
        v=HT[f"{a['id']}/{k}"]; g=[i for i,x in enumerate(v) if x is not None]
        v=[x if x is not None else v[min(g,key=lambda j:abs(j-i))] for i,x in enumerate(v)]
        v=[v[0]]+[sorted(v[i-1:i+2])[1] for i in range(1,len(v)-1)]+[v[-1]]
        d=[v[0]-(r['a']['el']*.3048+a['gd']),v[-1]-(r['b']['el']*.3048+a['gd'])]
        if max(map(abs,d))>4: report.append(f"{a['id']} {r['a']['id']}: measured minus surveyed {d[0]:.1f}/{d[1]:.1f} m")
        r['h']=[round(x,1) for x in v]
# ground under each windsock, measured on Google's 3D ground with nothing of ours in the way (ellipsoid meters)
WH=json.load(open(SRC+'/ws_h.json')) if os.path.exists(SRC+'/ws_h.json') else {}
for a in air:
    if a['id'] in WH and len(WH[a['id']])==len(a['ws']): a['wsh']=WH[a['id']]
air.sort(key=lambda a:a['name'])
open(OUT+'/airports.js','w').write('// Every paved public-use airport in Alabama. Built by tools/al/build_al.py from FAA NASR (effective 24 Dec 2026), the FAA Digital\n// Obstacle File, X-Plane Scenery Gateway (GPL), OpenStreetMap (ODbL) and aerial photos. Do not edit by hand.\nwindow.AL_AIRPORTS = [\n'+',\n'.join(json.dumps(a,separators=(',',':')) for a in air)+'\n];\n')
from collections import Counter
print(len(air),Counter(a['reg'] for a in air),sum(len(a['rwys']) for a in air),'runways');print('ws',{s:[a['faa'] for a in air if a['wsSrc']==s] for s in {a['wsSrc'] for a in air}});print('bcn',{s:[a['faa'] for a in air if (a['bcn'] or {'src':'none'})['src']==s] for s in {(a['bcn'] or {'src':'none'})['src'] for a in air}})
print('papi measured',sum(1 for a in air for r in a['rwys'] for e in(r['a'],r['b']) if 'pd' in e),'of',sum(1 for a in air for r in a['rwys'] for e in(r['a'],r['b']) if e.get('papi')));print('\n'.join(report));print({a['faa']:a['twr'] for a in air if 'twr' in a});print('no runway lights',[a['faa'] for a in air if not any(r['lgt'] for r in a['rwys'])]);print([(a['faa'],a['gd']) for a in air if a.get('big')])
