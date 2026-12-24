"""Brightens the dark end of the baked colours. Glasses add light, so black parts would be see-through.
Usage: tone.py <raw folder> <Assets folder>"""
import sys,json,struct,re
import numpy as np
raw,out=sys.argv[1:3]; FLOOR,GAMMA=.045,.5
f=lambda c:FLOOR+(1-FLOOR)*np.clip(c,0,1)**GAMMA
b=bytearray(open(raw+'/PressModel.glb','rb').read())
n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); base=20+n+8; seen=set()
for m in j['meshes']:
  for p in m['primitives']:
    for k,i in p['attributes'].items():
      if not k.startswith('COLOR') or i in seen: continue
      seen.add(i); a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]
      o=base+v.get('byteOffset',0)+a.get('byteOffset',0); c=4 if a['type']=='VEC4' else 3
      t,mx={5126:('<f4',1),5123:('<u2',65535),5121:('u1',255)}[a['componentType']]
      s=v.get('byteStride',c*np.dtype(t).itemsize); assert s==c*np.dtype(t).itemsize
      x=np.frombuffer(b,t,a['count']*c,o).reshape(-1,c).copy()
      y=f(x[:,:3]/mx)*mx; x[:,:3]=y if mx==1 else y.round(); b[o:o+x.nbytes]=x.tobytes()
      if len(seen)==1: print('type',t,c)
# The brand picture lost its image in the baking; the Lens draws it itself, so its two triangles go.
gone=0
for nd in j['nodes']:
  if nd.get('name')!='L_frame': continue
  for p in j['meshes'][nd['mesh']]['primitives']:
    def view(i,t,c):
      a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=base+v.get('byteOffset',0)+a.get('byteOffset',0); return np.frombuffer(b,t,a['count']*c,o).copy(),o
    P,_=view(p['attributes']['POSITION'],'<f4',3); P=P.reshape(-1,3)
    q=np.where((abs(P[:,2]-4.18)<.005)&(abs(abs(P[:,0])-4)<.005)&(abs(abs(P[:,1]-59.55)-1.5375)<.01))[0]
    I,o=view(p['indices'],{5123:'<u2',5125:'<u4'}[j['accessors'][p['indices']]['componentType']],1); T=I.reshape(-1,3)
    m=np.isin(T,q).all(1); T[m]=T[m][:,:1]; gone+=int(m.sum()); b[o:o+I.nbytes]=I.tobytes()
assert gone in(0,2),gone     # none when lens.py already left it out
open(out+'/Models/PressModel.glb','wb').write(b)
s=open(raw+'/PressData.ts',encoding='utf-8').read()
i=s.index('{'); d=json.loads(s[i:].rstrip().rstrip(';'))
for k,v in d['plugMesh'].items():
  x=np.array(v).reshape(-1,9); x[:,6:]=f(x[:,6:]); d['plugMesh'][k]=[round(float(q),3) for q in x.ravel()]
open(out+'/Scripts/PressData.ts','w',encoding='utf-8',newline='\n').write(s[:i]+json.dumps(d,separators=(',',':'))+'\n')
print('colour sets',len(seen))
