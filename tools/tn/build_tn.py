"""Builds tn/airports.js and tn/data/<id>.json (taxiways, gates) from the FAA NASR cycle of 24 Dec 2026, the FAA Digital Obstacle
File, X-Plane Scenery Gateway apt.dat rows, OpenStreetMap and positions measured on aerial photos."""
import json,math,re,egm96,sys
from pos import ends as ENDS, rd, SRC
OUT=sys.argv[1] if len(sys.argv)>1 else SRC+'/../../../tn'
f=json.load(open(SRC+'/faa.json'));x=json.load(open(SRC+'/xpos.json'));P=json.load(open(SRC+'/pos.json'));DOF=json.load(open(SRC+'/dofp.json'))
XP=x['XP'];OS=x['OS']
K=111320.0
def D(a,b,c,d): return math.hypot((a-c)*K,(b-d)*K*math.cos(math.radians(a)))
def brg(a,b): return math.degrees(math.atan2((b[1]-a[1])*math.cos(math.radians(a[0])),b[0]-a[0]))%360
def off(p,h,d): r=math.radians(h); return (p[0]+d*math.cos(r)/K,p[1]+d*math.sin(r)/(K*math.cos(math.radians(p[0]))))
EAST=set('TRI CHA RZR FGU 1A3 2A0 0A9 GCY JAU 0A4 DKX TYS MNV MOR 6A4 SCX RKW RVN GKT 3A2 MMI'.split())
NAMES={'GZS':'Abernathy Field','PVE':'Beech River Regional','0M4':'Benton County','SYI':'Shelbyville Muni (Bomar Field)','GHM':'Centerville Muni','2M8':'Charles W. Baker','RZR':'Cleveland Regional Jetport','FGU':'Collegedale Muni','JAU':'Col. Tommy C. Stiner Airfield','M04':'Covington Muni','CSV':'Crossville Memorial-Whitson Field','M02':'Dickson Muni','1M5':'Portland (Douglas Hunter Field)','DYR':'Dyersburg Regional','LUG':'Ellington','UCY':'Everett-Stewart Regional','FYE':'Fayette County','FYM':'Fayetteville Muni','UOS':'Franklin County','MEM':'Memphis Intl (Frederick W. Smith)','GKT':'Gatlinburg-Pigeon Forge','M01':'General DeWitt Spain','TGC':'Gibson County','GCY':'Greeneville Muni','M29':'Hassell Field','RVN':'Hawkins County','PHT':'Henry County','M93':'Houston County','M53':'Humboldt Muni','0M5':'Humphreys County','1A7':'Jackson County','MKL':'Jackson Regional','M15':'James Tucker','2A1':'Jamestown Muni','JWN':'John C. Tune','0A4':'Johnson City','6A4':'Johnson County','DKX':'Knoxville Downtown Island','3M7':'Lafayette Muni','2M2':'Lawrenceburg-Lawrence County','M54':'Lebanon Muni','8A3':'Livingston Muni','CHA':'Chattanooga (Lovell Field)','APT':'Marion County-Brown Field','2A0':'Mark Anton','1A3':'Martin Campbell Field','MRC':'Maury County Regional','TYS':'McGhee Tyson','MMI':'McMinn County','NQA':'Millington-Memphis','MNV':'Monroe County','MOR':'Moore-Murrell','MBT':'Murfreesboro Muni','XNX':'Music City Executive','BNA':'Nashville Intl','CKV':'Clarksville (Outlaw Field)','0M3':'Paul Bridges Field','0M2':'Reelfoot Lake','SZY':'Robert Sibley','RKW':'Rockwood Muni','SNH':'Savannah-Hardin County','SCX':'Scott Muni','HZD':'Carroll County (Sgt. Lee Russell)','0A3':'Smithville Muni','MQY':'Smyrna','M91':'Springfield Robertson County','3A2':'New Tazewell (Wayne Coffey Muni)','TRI':'Tri-Cities','THA':'Tullahoma Regional (Wm Northern Field)','SRB':'Upper Cumberland Regional','RNC':'Warren County Memorial','0A9':'William B. Greene Jr. Regional','M08':'William L. Whitehurst Field','BGF':'Winchester Muni'}
# windsock / segmented circle measured on aerial photos: meters along the runway from its first-listed end, meters right of it
PHOTO={'M08':(860,-55),'M29':(1134,-88),'M04':(1101,169),'0A9':(423,-111),'M53':(182,113),'JAU':(1034,-87),'DKX':(532,-100),'3M7':(562,78),'PVE':(918,123),'RVN':(781,54),'TGC':(1223,83),'BGF':(642,-75),'GHM':(804,92),'0M3':(806,-96),'M15':(515,-121),'MMI':(1170,-148),'UCY':(1369,-138),'MKL':(1225,-218)}
KNOWN={'NQA':[[35.354804,-89.869663]],'M01':[[35.200587,-90.054624]],'2M8':[[35.277395,-89.930686]],'FYE':[[35.205347,-89.396206]],
 'MEM':[[35.059130,-89.983867],[35.056960,-89.960277],[35.047213,-89.986637],[35.051112,-89.975392],[35.046307,-89.971555],[35.038537,-89.970120],[35.027773,-89.976226],[35.027773,-89.971889],[35.027471,-89.987471]]}
# runway ends the FAA file leaves blank: Houston County measured on the aerial photo; the others from X-Plane (checked on the photo)
FIX={'M93':{'08':(36.31259,-87.91909,370),'26':(36.31382,-87.90892,370)},'UOS':{'07':(35.20269814,-85.90433885,1950),'25':(35.20711257,-85.89316804,1953.3)},'0A4':{'04':(36.36000184,-82.31234993,1550),'22':(36.36671923,-82.30627857,1540)}}
# beacons the map sources miss: FAA obstacle-file structure of beacon height nearest the ramp (min..max ft, distance from runway m)
BCN_DOF={'2A0':(57,219),'XNX':(56,197),'DKX':(62,216),'RNC':(57,218),'M01':(59,636),'RVN':(73,191),'M91':(64,272),'MKL':(63,689),'TYS':(65,416),'BNA':(64,305)}
# beacon positions corrected by Lee
BCN_KNOWN={'1A3':(35.016015,-84.344733,29)}
LIKELY={'MKL','TYS','BNA','M01'}
# VASI near and far boxes measured on aerial photos: meters from the runway end, and out from the centerline. X-Plane gives the midpoint
# between the two bars, so where the photo doesn't show them they go 300 ft apart around that.
VASI={('FGU','03'):(180,301,23),('FGU','21'):(56,240,23),('CSV','08'):(197,410,34),('0A9','06'):(120,272,28)}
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
        if (i,rid) in(('2M8','18U/36U'),('DYR','16/34')): closed.append(rid); continue
        o={'len':int(float(r['RWY_LEN'])),'wft':int(float(r['RWY_WIDTH'])),'w':round(float(r['RWY_WIDTH'])*.3048,1),'sfc':r['SURFACE_TYPE_CODE'],'lgt':r.get('RWY_LGT_CODE')}
        es=[e for e in EN[i] if e['RWY_ID']==rid]; assert len(es)==2,(i,rid)
        for k,e in zip('ab',es):
            n=e['RWY_END_ID'];fx=FIX.get(i,{}).get(n)
            q={'id':n.lstrip('0') or n}
            if fx: q.update(lat=fx[0],lon=fx[1],el=fx[2])
            else: q.update(lat=float(e['LAT_DECIMAL']),lon=float(e['LONG_DECIMAL']),el=float(e.get('RWY_END_ELEV') or el))
            if e.get('DISPLACED_THR_LEN'): q['dt']=round(float(e['DISPLACED_THR_LEN'])*.3048,1)
            if i=='0A4' and n=='04': q['dt']=185
            if e.get('APCH_LGT_SYSTEM_CODE'): q['app']=e['APCH_LGT_SYSTEM_CODE']
            if e.get('RWY_END_LGTS_FLAG')=='Y' and (i,n)!=('0A3','24'): q['reil']=True
            v=e.get('VGSI_CODE')
            if v and not (i=='M54' and n=='01'):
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
    els=[o for o in OS if o['t'].get('aeroway') in('taxiway','taxilane','runway','gate','parking_position') and D(la,lo,*c(o))<(6000 if i in('MEM','BNA','TYS') else 3500)]
    # leave out neighbors' pavement (Nashville/Tune never overlap, but keep the nearest-airport rule)
    els=[o for o in els if min(NAMES,key=lambda j:D(*BASE[j],*c(o)))==i] if (BASE:={q['ARPT_ID']:(float(q['LAT_DECIMAL']),float(q['LONG_DECIMAL'])) for q in f['base']}) else els
    tx=[p for o in els if o['t'].get('aeroway') in('taxiway','taxilane') for p in o['g']]
    ramp=max((p for p in tx if 40<dist_r(p)<400),key=dist_r,default=None)
    # windsocks
    src='';ws=[]
    if i in KNOWN: ws=KNOWN[i];src='known'
    elif i in PHOTO:
        s,v=PHOTO[i]; 
        # PHOTO distances run from the end that was listed first in the measuring page
        E0=next(iter(v2 for v2 in [max((q for q in ENDS[i].values() if len(q)==2),key=lambda q:D(*q[0],*q[1]))]));H=brg(E0[0],E0[1]); p=off(off(E0[0],H,s),H+90,v); ws=[list(p)];src='photo'
    else:
        C=[w for w in P[i]['ws'] if i!='M93']; far=[w for w in C if w[2]=='osm' or dist_r(w)>=60]
        if far:
            far.sort(key=lambda w:w[2]!='osm'); src='mapped'
            for w in far:
                if all(D(*w[:2],*u)>45 for u in ws): ws.append(w[:2])
        elif C and i!='SZY': ws=[w[:2] for w in C];src='community'
    if not ws:
        sg=1
        if ramp: t=math.radians(brg(A,ramp)-h); sg=1 if math.sin(t)>0 else -1
        ws=[list(off(off(A,h,L/2),h+90*-sg,75))];src='estimate'
    # beacon
    bc=None
    if b.get('BCN_LENS_COLOR'):
        near=[o for o in DOF if D(la,lo,o[0],o[1])<3500 and o[2] in('NAVAID','TOWER','POLE')]
        if i=='MEM': bc={'lat':35.049635,'lon':-89.98159,'ft':337,'src':'tower'}
        elif i in BCN_KNOWN: bc=dict(zip(('lat','lon','ft'),BCN_KNOWN[i]),src='known')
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
        if i=='MEM': tw={'lat':35.049635,'lon':-89.98159,'top':157.7,'ft':337}
        elif i=='NQA': tw={'lat':35.3495921,'lon':-89.8698095,'top':None,'ft':100}
        elif c2: tw={'lat':round(c2[0][0],6),'lon':round(c2[0][1],6),'top':None,'ft':c2[0][3]}
        elif i=='MQY': tw={'lat':36.006401,'lon':-86.507998,'top':None,'ft':100}
        elif i=='JWN': tw={'lat':36.182927,'lon':-86.883613,'top':None,'ft':80}
    fr={}
    for q in f['frq']:
        if q[0]!=i: continue
        if 'CTAF' in q[3]: fr.setdefault('CTAF',q[2])
        if q[3].startswith('LCL'): fr.setdefault('Tower',q[2])
        if 'UNICOM' in q[3]: fr.setdefault('UNICOM',q[2])
        if 'ATIS' in q[3]: fr.setdefault('ATIS',q[2])
    lg=' '.join(r[4] for r in f['rmk'] if r[0]==i and r[2]=='LGT_SKED')
    west=lo<-88.04 or i in('0M4',); reg='West' if west else 'East' if i in EAST or i in('CSV','APT') else 'Middle'
    ID=('K'+i) if b.get('ICAO_ID') else i
    a={'id':ID,'faa':i,'name':NAMES[i],'city':b['CITY'].title().replace('Mc Minnville','McMinnville').replace('Mc Kinnon','McKinnon').split('/')[0] if i!='TRI' else 'Bristol/Johnson City/Kingsport','lat':round((A[0]+B[0])/2,7) if i in FIX else la,'lon':round((A[1]+B[1])/2,7) if i in FIX else lo,'elevFt':el,'gd':round(egm96.undulation(la,lo)+geo0,1),'reg':reg,'tz':'E' if i in EAST else 'C','rwys':rw,'ws':[[round(p[0],6),round(p[1],6)] for p in ws],'wsSrc':src,'wsLit':b.get('WIND_INDCR_FLAG')=='Y-L','bcn':bc,'awos':AW.get(b['SITE_NO']),'freq':fr}
    if b.get('ICAO_ID'): a['iata']=i
    if tw: a['twr']=tw
    ac=[q for q in f['atc'] if q[0]==i]
    a['apch']=(ac[0][4] if ac and ac[0][4] else '').title().replace('Artcc','Center').replace('Tri City','Tri-Cities').replace('Campbell','Fort Campbell'); a['ctr']=b.get('ARTCC_NAME','').title()
    if i in('MEM','BNA','TYS','CHA','TRI'): a['big']=True
    if i in('MEM','BNA'): a['tcl']=True          # green taxiway centerline lights
    if closed: a['closed']=closed
    if i=='PHT' or not any(o['lgt'] for o in rw): a['twyDark']=True
    if lg: a['lgtNote']=lg
    if b.get('OWNERSHIP_TYPE_CODE')=='PR': a['priv']=True
    # facts for the Airport Info card, straight from the FAA airport record
    cty=b['COUNTY_NAME'].title(); cty=re.sub(r'^Mc (\w)',lambda m:'Mc'+m[1].upper(),cty).replace('De Kalb','DeKalb')
    inf={'cty':cty,'mi':int(float(b['DIST_CITY_TO_AIRPORT'])),'dir':b['DIRECTION_CODE'],'ac':round(float(b['ACREAGE']))}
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
    if i=='MEM': inf['cls']='B'
    elif any(q[3]=='CLASS C' and q[1]=='ATCT-TRACON' for q in own): inf['cls']='C'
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
            if l: e['ils']=[{'LS':'ILS','LD':'ILS/DME','LC':'LOC','LG':'LOC/GS'}[l['SYSTEM_TYPE_CODE']],l.get('CATEGORY',''),l['LOC_FREQ']]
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
HT=json.load(open(SRC+'/heights.json'))
for a in air:
    for k,r in enumerate(a['rwys']):
        v=HT[f"{a['id']}/{k}"]; g=[i for i,x in enumerate(v) if x is not None]
        v=[x if x is not None else v[min(g,key=lambda j:abs(j-i))] for i,x in enumerate(v)]
        v=[v[0]]+[sorted(v[i-1:i+2])[1] for i in range(1,len(v)-1)]+[v[-1]]
        d=[v[0]-(r['a']['el']*.3048+a['gd']),v[-1]-(r['b']['el']*.3048+a['gd'])]
        if max(map(abs,d))>4: report.append(f"{a['id']} {r['a']['id']}: measured minus surveyed {d[0]:.1f}/{d[1]:.1f} m")
        r['h']=[round(x,1) for x in v]
# ground under each windsock, measured on Google's 3D ground with nothing of ours in the way (ellipsoid meters)
WH=json.load(open(SRC+'/ws_h.json'))
for a in air:
    if a['id'] in WH and len(WH[a['id']])==len(a['ws']): a['wsh']=WH[a['id']]
air.sort(key=lambda a:a['name'])
open(OUT+'/airports.js','w').write('// Every paved public-use airport in Tennessee. Built by tools/tn/build_tn.py from FAA NASR (effective 24 Dec 2026), the FAA Digital\n// Obstacle File, X-Plane Scenery Gateway (GPL), OpenStreetMap (ODbL) and aerial photos. Do not edit by hand.\nwindow.TN_AIRPORTS = [\n'+',\n'.join(json.dumps(a,separators=(',',':')) for a in air)+'\n];\n')
from collections import Counter
print(len(air),Counter(a['reg'] for a in air),sum(len(a['rwys']) for a in air),'runways');print('ws',{s:[a['faa'] for a in air if a['wsSrc']==s] for s in {a['wsSrc'] for a in air}});print('bcn',{s:[a['faa'] for a in air if (a['bcn'] or {'src':'none'})['src']==s] for s in {(a['bcn'] or {'src':'none'})['src'] for a in air}})
print('papi measured',sum(1 for a in air for r in a['rwys'] for e in(r['a'],r['b']) if 'pd' in e),'of',sum(1 for a in air for r in a['rwys'] for e in(r['a'],r['b']) if e.get('papi')));print('\n'.join(report));print({a['faa']:a['twr'] for a in air if 'twr' in a});print('no runway lights',[a['faa'] for a in air if not any(r['lgt'] for r in a['rwys'])]);print([(a['faa'],a['gd']) for a in air if a['faa'] in('MEM','BNA','TYS','TRI','CHA')])
