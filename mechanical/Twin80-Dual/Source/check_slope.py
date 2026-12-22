"""Run from rebuilt twenty, arguments previous and current Dual directories."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from build import *
import harness,cob
previous,D=[Path(f).resolve() for f in sys.argv[1:]]
def stl(t,k):
 return next((D/f'{t}mm/STL').glob(f'{k:02}*'))
from hashlib import sha256
def tri(path):
 return np.frombuffer(path.read_bytes(),offset=84,dtype=[('n','3f'),('v','9f'),('att','u2')])['v'].reshape(-1,3,3)
def flat(a):return a.rotate((-90,0,0))
def area(m,y,window=None):
 q=m.to_mesh()
 a=q.vert_properties[q.tri_verts,:3].astype(float)
 n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])/2
 sel=(abs(a[:,:,1]-y)<.00001).all(1)&(n[:,1]>0)
 if window:sel&=(a[:,:,0].mean(1)>99)&(a[:,:,2].mean(1)>0)&(a[:,:,2].mean(1)<32)
 return n[sel,1].sum()
def checksum(f):return sha256(f.read_bytes()).hexdigest()
for t in [20,30]:
 folder=D/f'{t}mm'
 src=previous/f'{t}mm'
 m=stl_check(src/'STL'/stl(t,1).name)[0]
 d=dict(zip(ids('Desktop-A.glb'),read_glb(folder/'GLB/Desktop-A.glb'),strict=True))
 files=sorted((folder/'STL').glob('*.stl'))
 assert len(files)==23 and all(len(stl_check(f)[0].decompose())==1 for f in files)
 assert [f.name[:2] for f in files if checksum(f)!=checksum(src/'STL'/f.name)]==['01']
 print('23 single watertight meshes. Only 01 changed.')
 print('T',t)
 for k in [1,2,6,10]:
  f=stl(t,k)
  mirror=D.parent.parent/'STL_Total'/f'{t}mm'/f.name
  if mirror.exists():assert f.read_bytes()==mirror.read_bytes()
  assert checksum(f) in (D/f'{t}mm'/'打印清单.csv').read_text()
  print(k,checksum(f),len(tri(f)))
 body=stl_check(stl(t,6))[0];base=stl_check(stl(t,2))[0];tray=stl_check(stl(t,10))[0]
 oldplate=area(m,63.4);w=quad(99,0,111,32)
 prof=((flat(m).slice(-20.9)-flat(m).slice(-21.1))^w).simplify(.00001)
 print('bed',oldplate,'old horizontal',area(m,21,True),'shape',prof.to_polygons())
 z=38.25-t/2
 q=stl_check(stl(t,1))[0]
 g=q-m
 print('01 slope single',q.status(),len(q.decompose()),'loss',(m-q).volume(),'added',g.volume(),'bounds',g.bounding_box())
 assert len(q.decompose())==1 and (m-q).volume()<.0001
 print('bed',area(q,63.4),'new horizontal',area(q,21,True))
 flatq=flat(q)
 excess=[]
 for y in np.arange(27.7,20.8,-.2):
  prev=flatq.slice(-y-.2)
  sec=flatq.slice(-y)^prof
  miss=sec-(prev+prev.translate((-.2001,0)))
  if miss.area()>.00001:excess.append([round(float(y),3),miss.area(),miss.bounds()])
 assert not excess and area(q,21,True)<.00001 and abs(area(q,63.4)-oldplate)<.00001
 assert abs(g.volume()-(513.5625 if t==20 else 403.10252))<.0001
 print('0.20 mm layers pass 1:1 local growth test at the shoulder')
 solids={i:cad(n) for i,n in d.items() if i!=61 and i not in range(30,57)}
 for i in range(30,57):assert bounds([d[i]])[1]>40
 assert max(abs((g^o).volume()) for o in solids.values())<.00001
 print('static pass','new 02 gap',g.min_gap(base,60),'06 gap',g.min_gap(body,1),'06 body +Y.2', (g^box(100,110,21.2,53,0,33)).min_gap(body,1),'EVA',g.min_gap(solids[65],10))
 print('gaps',[(i,round(g.min_gap(solids[i],100),5)) for i in (0,3,4,7,9,14,22,20,99,210,212,213)])
 print('seal magnetic gap',solids[20].min_gap(solids[22],2))
 print('wires',min(g.min_gap(wire,150) for wire in [harness.route(k)[0] for k in (0,1)]+[harness.plug(k) for k in (0,1)]+[cob.wire(cob.route(k)) for k in (-1,1)]))
 # Upper magnet installed from outside prior to EVA application.
 mag=M.cylinder(30,2.5,2.5,128).rotate((0,90,0)).translate((103.25,37.175,z))
 print('mag seating',g.min_gap(mag,20),(mag^q).volume(),[hit.position[0] for hit in q.ray_cast((99,37.175,z),(115,37.175,z))])
 assert (mag^q).volume()<.0001
 for theta in np.arange(96)*np.pi/48:
  y0,z0=37.175+2.54*np.cos(theta),z+2.54*np.sin(theta)
  assert np.allclose([hit.position[0] for hit in q.ray_cast((99,y0,z0),(115,y0,z0))],[102,103.25],atol=.0001)
 # Sweep to close upper shell. The cap and upper-side magnet travel with the upper shell.
 sweep=slab(flat(g).project().simplify(.00001),-155,-21).rotate((90,0,0))
 for tag,n in [('06',body),('02',base),('tray',tray),*[(i,solids[i]) for i in (0,3,4,9,14,213,13,18)]]:
  assert abs((sweep^n).volume())<.0001,(tag,(sweep^n).volume())
 bore=M.cylinder(120,3.8,3.8,32).rotate((-90,0,0)).translate((87,0,21.5))
 tool=M.cylinder(100,3.4,3.4,96).rotate((-90,0,0)).translate((95,-100,-22))
 print('assembly sweep ok; alignment bore, screwdriver gap',g.min_gap(bore,50),g.min_gap(tool,50))
 print('06 push 0.001 penetration volume', (g^body.translate((.001,0,0))).volume())
 print('screw', [hit.position[1] for hit in q.ray_cast((95,-1,-22),(95,60,-22))])
 ring=lambda angle:solids[25].translate((-108.5,-15,0)).rotate((0,0,angle)).translate((108.5,15,0))
 print('rotating handle gap',min(g.min_gap(ring(a),30) for a in range(91)))
 steps=[0,.05,.1,.15,.25,.5,*range(1,227)]
 print('motion samples',len(steps))
 for label,objects in [('tray',[tray]),('others',[ring(90),*[solids[i] for i in [3,4,19,20,26,213]]])]:
  distance=min((g.min_gap(obj.translate((x,0,0)),15),x) for obj in objects for x in steps)
  print(label,distance)
  assert distance[0]>=(1 if t==20 else .3)-.0001
 print('EVA relaxation min',min(g.min_gap(solids[65].translate((-105.25,0,0)).scale((min(1,.75+x)/.75,1,1)).translate((105.25,0,0)),10) for x in steps[:6]))
 files=sorted((D/f'{t}mm/GLB').rglob('*.glb'))
 for f in files:
  raw=read_glb(f)
  old=read_glb(src/f.relative_to(folder))
  assert [ids(f.name)[i] for i in diff(old,raw)]==[61]
  assert np.array_equal(bounds(old),bounds(raw))
  v=dict(zip(ids(f.name),raw,strict=True))
  assert all(same(n,v[i]) for i,n in d.items() if i not in [144,145,147])
  for i in (61,62):
   assert abs(tri(stl(t,i-60))-v[i][3][v[i][4]]*1000).max()<.00005
  for i in (144,145,147):
   if i in v:
    assert g.min_gap(cad(v[i]),10)>5
 assert len(files)==13
 print('GLB passed',len(files),'only node 61 changed, same bounds')
