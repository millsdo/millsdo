# Yellow airport ops pickup truck, glTF binary. +Z forward, +Y up, origin at ground under the middle.
import json, struct, math, numpy as np
parts = []   # (positions, normals, indices, material index)
def box(cx, cy, cz, sx, sy, sz, m):
    hx, hy, hz = sx/2, sy/2, sz/2
    P=[];N=[];I=[]
    faces = [((1,0,0),[(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)]),((-1,0,0),[(-1,-1,1),(-1,1,1),(-1,1,-1),(-1,-1,-1)]),
             ((0,1,0),[(-1,1,-1),(-1,1,1),(1,1,1),(1,1,-1)]),((0,-1,0),[(-1,-1,1),(-1,-1,-1),(1,-1,-1),(1,-1,1)]),
             ((0,0,1),[(1,-1,1),(1,1,1),(-1,1,1),(-1,-1,1)]),((0,0,-1),[(-1,-1,-1),(-1,1,-1),(1,1,-1),(1,-1,-1)])]
    for n,vs in faces:
        b=len(P)
        for v in vs: P.append((cx+v[0]*hx, cy+v[1]*hy, cz+v[2]*hz)); N.append(n)
        I += [b,b+1,b+2,b,b+2,b+3]
    parts.append((P,N,I,m))
def wheel(cx, cz, r=0.38, w=0.28, m=2, seg=16):
    P=[];N=[];I=[]
    for side in (-1,1):
        x = cx + side*w/2; c=len(P); P.append((x, r, cz)); N.append((side,0,0))
        for k in range(seg):
            a=2*math.pi*k/seg; P.append((x, r+r*math.sin(a), cz+r*math.cos(a))); N.append((side,0,0))
        for k in range(seg): I += [c, c+1+k, c+1+(k+1)%seg] if side>0 else [c, c+1+(k+1)%seg, c+1+k]
    b=len(P)
    for k in range(seg+1):
        a=2*math.pi*k/seg; n=(0, math.sin(a), math.cos(a))
        for side in (-1,1): P.append((cx+side*w/2, r+r*n[1], cz+r*n[2])); N.append(n)
    for k in range(seg): i=b+2*k; I += [i,i+1,i+3,i,i+3,i+2]
    parts.append((P,N,I,m))
Y,DK,TIRE,GLASS,AMB,RED,WHT = range(7)
# chassis & body (length ~5.6 m)
box(0, 0.62, 0.0, 1.95, 0.5, 5.5, Y)            # lower body
box(0, 1.05, 1.75, 1.9, 0.4, 1.9, Y)            # hood
box(0, 1.35, 0.25, 1.9, 1.1, 1.6, Y)            # cab
box(0, 1.55, 0.25, 1.92, 0.5, 1.45, GLASS)      # side windows band
box(0, 1.5, 1.07, 1.8, 0.6, 0.05, GLASS)        # windshield
box(0, 1.5, -0.56, 1.8, 0.45, 0.05, GLASS)      # rear window
box(0.92, 1.15, -1.75, 0.1, 0.6, 2.1, Y); box(-0.92, 1.15, -1.75, 0.1, 0.6, 2.1, Y)   # bed side walls
box(0, 1.15, -2.75, 1.95, 0.6, 0.1, Y); box(0, 1.15, -0.75, 1.95, 0.6, 0.1, Y)        # tailgate, front wall
box(0, 0.9, -1.75, 1.75, 0.08, 1.9, DK)        # bed floor
box(0, 0.55, 2.77, 1.9, 0.35, 0.08, DK)         # front bumper/grille
box(0, 0.55, -2.77, 1.9, 0.25, 0.08, DK)        # rear bumper
box(0, 1.98, 0.25, 1.4, 0.14, 0.32, AMB)        # amber light bar
box(0.95, 1.0, -2.78, 0.12, 0.2, 0.04, RED); box(-0.95, 1.0, -2.78, 0.12, 0.2, 0.04, RED)   # tail lights
box(0.7, 0.9, 2.79, 0.35, 0.15, 0.04, WHT); box(-0.7, 0.9, 2.79, 0.35, 0.15, 0.04, WHT)     # headlights
box(0, 1.0, 0.0, 1.97, 0.12, 5.3, DK)           # checker stripe band
for x in (-0.86, 0.86):
    for z in (1.75, -1.75): wheel(x, z, m=TIRE)
mats = [([1.0,0.80,0.05,1],0.45,0.0,None),([0.12,0.12,0.13,1],0.7,0,None),([0.05,0.05,0.05,1],0.9,0,None),
        ([0.15,0.22,0.3,1],0.1,0.3,None),([1.0,0.55,0.0,1],0.4,0,[1.0,0.6,0.0]),([0.9,0.05,0.05,1],0.4,0,[0.8,0,0]),([1,1,0.95,1],0.3,0,[0.9,0.9,0.8])]
bin=b''; bvs=[]; accs=[]; prims=[]
def add(arr, target, comp, typ, mn=None, mx=None):
    global bin
    while len(bin)%4: bin+=b'\0'
    off=len(bin); data=arr.tobytes(); bin+=data
    bvs.append({"buffer":0,"byteOffset":off,"byteLength":len(data),"target":target})
    a={"bufferView":len(bvs)-1,"componentType":comp,"count":len(arr),"type":typ}
    if mn is not None: a["min"]=mn; a["max"]=mx
    accs.append(a); return len(accs)-1
for P,N,I,m in parts:
    P=np.array(P,np.float32); N=np.array(N,np.float32); I=np.array(I,np.uint16)
    pa=add(P,34962,5126,"VEC3",P.min(0).tolist(),P.max(0).tolist()); na=add(N,34962,5126,"VEC3"); ia=add(I,34963,5123,"SCALAR")
    prims.append({"attributes":{"POSITION":pa,"NORMAL":na},"indices":ia,"material":m})
materials=[]
for c,r,mt,e in mats:
    d={"pbrMetallicRoughness":{"baseColorFactor":c,"roughnessFactor":r,"metallicFactor":mt}}
    if e: d["emissiveFactor"]=e
    materials.append(d)
while len(bin)%4: bin+=b'\0'
g={"asset":{"version":"2.0","generator":"MEM Approach truck"},"scene":0,"scenes":[{"nodes":[0]}],
   "nodes":[{"mesh":0,"name":"truck"}],"meshes":[{"primitives":prims}],"materials":materials,
   "accessors":accs,"bufferViews":bvs,"buffers":[{"byteLength":len(bin)}]}
js=json.dumps(g).encode(); js+=b' '*((4-len(js)%4)%4)
out=struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(bin))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin),0x004E4942)+bin
open('/home/claude/millsdo/models/ops_truck.glb','wb').write(out); print(len(out))
