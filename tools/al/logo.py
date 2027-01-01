# Draws the Bama Skies logo (tools/al/logo.svg): Alabama's crimson St. Andrew's cross on white, with the same jet-and-contrail ring as Volunteer Skies
import math, pathlib
P=lambda r,a,cx=100,cy=100:(cx+r*math.cos(math.radians(a)),cy-r*math.sin(math.radians(a)))
f=lambda pts:'M'+' L'.join('%.1f %.1f'%p for p in pts)+'Z'
JET="M0 -30C1.9 -30 3.1 -26.5 3.1 -22.5L3.1 -10.5L26 6.5L26 11L3.1 4.2L2.5 17.5L9.6 23.2L9.6 26.6L0 24L-9.6 26.6L-9.6 23.2L-2.5 17.5L-3.1 4.2L-26 11L-26 6.5L-3.1 -10.5L-3.1 -22.5C-3.1 -26.5 -1.9 -30 0 -30Z"
R,W=69,12.5; c=math.sqrt(R*R-W*W)
band=f'M{-c:.1f} {-W}L{c:.1f} {-W}A{R} {R} 0 0 1 {c:.1f} {W}L{-c:.1f} {W}A{R} {R} 0 0 1 {-c:.1f} {-W}Z'
o,i=[],[]
for k in range(91):
    t=k/90; a=78+t*(352-78); w=.4+5.6*t**.8; o.append(P(82+w,a)); i.append(P(82-w,a))
x,y=P(88,12); j=f'transform="translate({x:.1f} {y-1:.1f}) rotate(6) scale(.94)" d="{JET}"'
ART=(f'<defs><mask id="mal"><rect x="-10" y="-10" width="240" height="220" fill="#fff"/><path {j} fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask></defs>'
 f'<g mask="url(#mal)"><circle cx="100" cy="100" r="{R}" fill="#fff"/><g fill="#b10021" transform="translate(100 100)"><path transform="rotate(45)" d="{band}"/><path transform="rotate(-45)" d="{band}"/></g>'
 f'<path fill="#fff" d="{f(o+i[::-1])}"/></g><path {j} fill="#e0283a"/>')
CHOICE='b'          # which option from logo_options.py is in use
if __name__=='__main__':
    import subprocess, sys
    sys.path.insert(0, str(pathlib.Path(__file__).parent)); from logo_options import V; ART = V[sys.argv[1] if len(sys.argv) > 1 else CHOICE]
    R0=pathlib.Path(__file__).resolve().parents[2]; (R0/'tools/al/logo.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="7 -3 206 206">{ART}</svg>')
    for name,px,k in(('apple-touch-icon',180,.84),('icon-192',192,.9),('icon-512',512,.86),('icon-maskable-512',512,.66)):   # art centred on a dark square
        t=206/k; q=(t-206)/2; box=f'{7-q} {-3-q} {t} {t}'
        pathlib.Path('/tmp/i.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}"><rect x="{7-q}" y="{-3-q}" width="{t}" height="{t}" fill="#121216"/>{ART}</svg>')
        subprocess.run(['rsvg-convert','-w',str(px),'-h',str(px),'/tmp/i.svg','-o',str(R0/f'al/{name}.png')],check=True)
