# Draws the Bama Skies logo options a-d for comparison (/tmp/logos). The one in use is tools/al/logo.svg (logo.py)
import json, math, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import logo as L
B=json.load(open(L.pathlib.Path(__file__).resolve().parents[2]/'al/data/border.json'))[0]
def state(cx,cy,h):      # state outline, h units tall
    la=B[1::2];lo=B[::2];m=(max(la)+min(la))/2;n=(max(lo)+min(lo))/2;k=h/(max(la)-min(la));c=math.cos(math.radians(32.6))
    return L.f([(cx+(x-n)*c*k,cy-(y-m)*k) for x,y in zip(lo,la)])
ring=L.f(L.o+L.i[::-1])
def wrap(inner,disc,trail='#fff',jet='#e0283a',defs=''):
    return (f'<defs>{defs}<mask id="mal"><rect x="-10" y="-10" width="240" height="220" fill="#fff"/><path {L.j} fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask><clipPath id="cd"><circle cx="100" cy="100" r="69"/></clipPath></defs>'
      f'<g mask="url(#mal)"><circle cx="100" cy="100" r="69" fill="{disc}"/><g clip-path="url(#cd)">{inner}</g><path fill="{trail}" d="{ring}"/></g><path {L.j} fill="{jet}"/>')
cross=lambda col:f'<g fill="{col}" transform="translate(100 100)"><path transform="rotate(45)" d="{L.band}"/><path transform="rotate(-45)" d="{L.band}"/></g>'
S=state(100,100,112)
rw='<path d="M0 128H200V200H0Z" fill="#16161a"/><path d="M95 128H105L134 172H66Z" fill="#3a3a42"/><path d="M99.3 133h1.4l.7 7h-2.8zM98.4 145h3.2l1 10h-5.2zM97 160h6l1.2 11h-8.4z" fill="#fff"/>'
for k in range(5):
    for sg in(-1,1): rw+=f'<circle cx="{100+sg*(7+k*7.2):.1f}" cy="{130+k*9}" r="{1+k*.45:.1f}" fill="#ffd27a"/>'
V={'a':L.ART,
'b':wrap(f'<path d="{S}" fill="#fff"/>','#b10021',jet='#fff'),
'c':wrap(f'<clipPath id="st"><path d="{S}"/></clipPath><path d="{S}" fill="#fff"/><g clip-path="url(#st)">{cross("#b10021")}</g>','#1b2a44'),
'd':wrap('<rect width="200" height="130" fill="url(#sk)"/><circle cx="100" cy="122" r="27" fill="#ffd27a"/>'+rw,'#b10021',defs='<linearGradient id="sk" x1="0" y1="30" x2="0" y2="130" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#5a0a22"/><stop offset=".6" stop-color="#b10021"/><stop offset="1" stop-color="#f0702e"/></linearGradient>')}
if __name__=='__main__':
    out=pathlib.Path('/tmp/logos'); out.mkdir(exist_ok=True); g=''
    for n,(k,a) in enumerate(V.items()):
        (out/f'{k}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="7 -3 206 206">{a}</svg>')
        for px in(400,44): subprocess.run(['rsvg-convert','-w',str(px),'-h',str(px),str(out/f'{k}.svg'),'-o',str(out/f'{k}{px}.png')],check=True)
    from PIL import Image,ImageDraw,ImageFont
    import glob
    F=lambda z:ImageFont.truetype((glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf',recursive=True) or glob.glob('/usr/share/fonts/**/*Bold.ttf',recursive=True))[0],z)
    c=Image.new('RGB',(1840,640),'#121216');d=ImageDraw.Draw(c)
    for n,k in enumerate(V):
        x=20+n*455; i=Image.open(out/f'{k}400.png'); c.paste(i,(x+20,20),i); d.text((x+30,16),k.upper(),font=F(34),fill='#f2c46b')
        d.text((x+220,450),'BAMA',font=F(40),fill='#f1ede6',anchor='rt'); d.text((x+234,450),'SKIES',font=F(40),fill='#ff5c68',anchor='lt')
        j=Image.open(out/f'{k}44.png'); c.paste(j,(x+110,545),j); d.text((x+166,554),'small size',font=F(20),fill='#9a9aa5')
    c.save(out/'bama-skies-logo-options.png')
