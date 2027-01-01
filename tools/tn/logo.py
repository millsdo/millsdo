# Draws the Volunteer Skies logo options; the chosen one is "b", saved as tools/tn/logo.svg (port.py and the icons use it)
import math
P=lambda r,a,cx=0,cy=0:(cx+r*math.cos(math.radians(a)),cy-r*math.sin(math.radians(a)))
f=lambda pts:'M'+' L'.join('%.1f %.1f'%p for p in pts)+'Z'
def star(cx,cy,R,a):  # a = direction of one point
    r=R*.382; return f([P(R if i%2==0 else r,a+36*i,cx,cy) for i in range(10)])
def tri(cx,cy,R,col):  # exact Tennessee flag layout: centers .511R out at 132/12/252 deg, one point of each star aimed at the middle
    return '<path fill="%s" d="%s"/>'%(col,' '.join(star(*P(.511*R,a,cx,cy),.476*R,a+180) for a in(132,12,252)))
JET="M0 -30C1.9 -30 3.1 -26.5 3.1 -22.5L3.1 -10.5L26 6.5L26 11L3.1 4.2L2.5 17.5L9.6 23.2L9.6 26.6L0 24L-9.6 26.6L-9.6 23.2L-2.5 17.5L-3.1 4.2L-26 11L-26 6.5L-3.1 -10.5L-3.1 -22.5C-3.1 -26.5 -1.9 -30 0 -30Z"
def jet(x,y,hdg,s,col,extra=''): return f'<path transform="translate({x:.1f} {y:.1f}) rotate({90-hdg:.1f}) scale({s})" fill="{col}" d="{JET}" {extra}/>'
def contrail(disc,stars,trail,plane,edge=None):
    o,i=[],[]; N=90
    for k in range(N+1):
        t=k/N; a=78+t*(352-78); w=.4+5.6*t**.8; r=82
        o.append(P(r+w,a,100,100)); i.append(P(r-w,a,100,100))
    x,y=P(88,12,100,100)
    j=f'transform="translate({x:.1f} {y-1:.1f}) rotate(6) scale(.94)" d="{JET}"'
    m='m'+disc[1:]
    return (f'<defs><mask id="{m}"><rect x="-10" y="-10" width="240" height="220" fill="#fff"/><path {j} fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask></defs>'
      f'<g mask="url(#{m})"><circle cx="100" cy="100" r="69" fill="{disc}"/>'+tri(97.5,100,60,stars)+f'<path fill="{trail}" d="{f(o+i[::-1])}"/></g><path {j} fill="{plane}"/>')
def runway():
    s='<defs><clipPath id="c"><circle cx="100" cy="100" r="86"/></clipPath></defs><circle cx="100" cy="100" r="92" fill="#f2c46b"/><circle cx="100" cy="100" r="86" fill="#143a73"/>'
    s+=f'<g clip-path="url(#c)"><path d="M0 132H200V200H0Z" fill="#16161a"/><path d="M92 132H108L146 200H54Z" fill="#f1ede6"/><path d="M99.2 138h1.6l.8 8h-3.2zM98 152h4l1 11h-6zM96.4 170h7.2l1.4 16h-10z" fill="#16161a"/></g>'
    s+=f'<path d="M14 132H186" stroke="#f2c46b" stroke-width="3"/>'
    for k in range(1,4):
        for sg in(-1,1): s+=f'<circle cx="{100+sg*(13+k*k*2.6+k*3):.1f}" cy="{133+k*k*2.9:.1f}" r="{.9+k*.45:.1f}" fill="#f2c46b"/>'
    return s+tri(100,80,46,'#f1ede6')
def wings():
    s=''
    for sg in(1,-1):
        g=''
        for y,L,h in((-26,112,13),(-10,94,12),(5,74,11),(19,52,9)):
            g+=f'<path d="M30 {y}L{30+L} {y-7}C{30+L-2} {y+1} {30+L-9} {y+h-2} {30+L-22} {y+h-1}L30 {y+h}Z"/>'
        s+=f'<g transform="translate(150 62) scale({sg} 1)" fill="#f2c46b">{g}</g>'
    return s+'<circle cx="150" cy="62" r="57" fill="#16161a"/><circle cx="150" cy="62" r="53" fill="#f2c46b"/><circle cx="150" cy="62" r="48" fill="#143a73"/>'+tri(150,62,45,'#f1ede6')
V={'a':('7 -3 206 206',contrail('#143a73','#f1ede6','#f2c46b','#f2c46b')),
'b':('7 -3 206 206',contrail('#002d65','#ffffff','#ffffff','#e0283a')),
'c':('0 0 200 200',runway()),'d':('0 0 300 124',wings())}
if __name__=='__main__': open(__file__.replace('logo.py','logo.svg'),'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{V["b"][0]}">{V["b"][1]}</svg>')
