import json,struct,numpy as np,sys
def load(f):
    b=open(f,'rb').read(); l=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+l]); bl=struct.unpack('<I',b[20+l:24+l])[0]; bin_=b[28+l:28+l+bl]
    return j,bin_
def acc(j,bin_,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    dt={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0); st=bv.get('byteStride')
    if st and st!=n*np.dtype(dt).itemsize:
        raw=np.frombuffer(bin_,dtype=np.uint8,count=st*a['count'],offset=off).reshape(a['count'],st)[:,:n*np.dtype(dt).itemsize]
        return raw.copy().view(dt).reshape(a['count'],n)
    return np.frombuffer(bin_,dtype=dt,count=a['count']*n,offset=off).reshape(a['count'],n) if n>1 else np.frombuffer(bin_,dtype=dt,count=a['count'],offset=off)
j,b=load(sys.argv[1])
for mi,m in enumerate(j['meshes']):
    P=np.vstack([acc(j,b,p['attributes']['POSITION']) for p in m['primitives']])
    print(mi,len(m['primitives']),P.min(0).round(2),P.max(0).round(2))
print(j['nodes'])
