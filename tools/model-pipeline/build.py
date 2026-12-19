import subprocess, json, sys
S = [
 # id, repo, xml, {orig: replacement}, extra skip
 ('md11f_fdx','MD-11','MD-11/Models/MD-11F.xml',{},'door'),
 ('md11f_ups','MD-11','MD-11/Models/MD-11F.xml',{'FED.png':'Liveries/MD-11F/UPS.png'},'door'),
 ('b777f_fdx','777','777/Models/777-200F.xml',{'Liveries-200/paint1.png':'Liveries-F/FDX.png'},''),
 ('atr72f_fdx','ATR72','ATR72/Models/ATR72-500C.xml',{'ATR72-cargo.png':'Liveries/ATR72-500C/FDX.png'},''),
 ('b738_dal','737-800','737-800/Models/_web.xml',{'737-800.png':'Liveries-800/DAL.png'},''),
 ('b738_aal','737-800','737-800/Models/_web.xml',{'737-800.png':'Liveries-800/AAL.png'},''),
 ('b738_ual','737-800','737-800/Models/_web.xml',{'737-800.png':'Liveries-800/UAL.png'},''),
 ('b738_blank','737-800','737-800/Models/_web.xml',{},''),
 ('b737_swa','737NG','737NG/Models/737-700.xml',{'737-700.png':'Liveries-700/SWA-700.png','737-800.png':'Liveries-700/SWA-700.png'},''),
 ('b737_dal','737NG','737NG/Models/737-700.xml',{'737-700.png':'Liveries-700/DAL-700.png','737-800.png':'Liveries-700/DAL-700.png'},''),
 ('crj9_skw','CRJ700-family','CRJ700-family/Models/CRJ900.xml',{'CRJ900-Blank.png':'Liveries/CRJ900/SKW.png'},''),
 ('crj9_blank','CRJ700-family','CRJ700-family/Models/CRJ900.xml',{},''),
 ('b752_ual','757-200','757-200/Models/757-200.xml',{'FIN.png':'Liveries/UAL.png'},'PWengines|winglet'),
 ('b752_white','757-200','757-200/Models/757-200.xml',{'FIN.png':'_white.png'},'PWengines|winglet'),
 ('b763_dal','767-300','767-300/Models/767-300.xml',{'TFL.png':'DAL.png'},'door|winglet'),
 ('b763_ual','767-300','767-300/Models/767-300.xml',{'TFL.png':'UAL.png'},'door|winglet'),
 ('b763_aal','767-300','767-300/Models/767-300.xml',{'TFL.png':'AAL.png'},'door|winglet'),
 ('b763_fdx','767-300','767-300/Models/767-300.xml',{'TFL.png':'_FDX.png'},'door|winglet'),
 ('b752_fdx','757-200','757-200/Models/757-200.xml',{'FIN.png':'_FDX.png'},'PWengines|winglet'),
 ('crj9_aal','CRJ700-family','CRJ700-family/Models/CRJ900.xml',{'CRJ900-Blank.png':'Liveries/CRJ900/AAL-web.png'},''),
 ('crj9_ual','CRJ700-family','CRJ700-family/Models/CRJ900.xml',{'CRJ900-Blank.png':'Liveries/CRJ900/UAL-web.png'},''),
 ('b763_ups','767-300','767-300/Models/767-300.xml',{'TFL.png':'_UPS.png'},'door|winglet'),
 ('b763_white','767-300','767-300/Models/767-300.xml',{'TFL.png':'_white.png'},'door|winglet'),
]
only = set(sys.argv[1:])
for i,repo,xml,tex,skip in S:
    if only and i not in only: continue
    cmd=['python3','compose.py',repo,xml,f'out/{i}.glb']
    for k,v in tex.items(): cmd+=['--tex',f'{k}={v}']
    if skip: cmd+=['--skip',skip]
    r=subprocess.run(cmd,capture_output=True,text=True)
    miss=[l for l in r.stderr.splitlines() if '!' in l]
    print(i, r.stdout.strip()[-200:] or r.stderr[-400:], miss[:3])
