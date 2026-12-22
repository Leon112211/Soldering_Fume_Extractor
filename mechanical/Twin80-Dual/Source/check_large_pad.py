"""Audit one staged GLB set. All coordinates and clearances in mm."""
from pathlib import Path
import numpy as np
from build import M, Mesh, byid, ids, read_glb, same, bounds
from shapely import Polygon, box
from short_pad import RADIUS

def margin(land,center):
 # Exact R3 footprint is a rectangular core plus a circular dilation.
 x,y=center
 dx,dy=20.2-RADIUS,4.7-RADIUS
 core=box(x-dx,y-dy,x+dx,y+dy)
 return min(Polygon(loop).boundary.distance(core) for loop in land.to_polygons())-RADIUS


def mesh(n): return M(Mesh(n[3]*1000,n[4]))
def xyz(m): return m.to_mesh().vert_properties[:,:3].astype(float)
def move(m,p,ang): return m.translate(-p).rotate((ang,0,0)).translate(p)
def pin(k): return np.array([65*(k//2*2-1),-57.05,-19.5+99*(k%2)])
def corner(a,k):
 return {62:mesh(a[62]), **{i:mesh(a[i+k]) for i in (67,71,83,87,91,95)}}

# Maximum x cos(angle) + y sin(angle) at either endpoint or a stationary point.

def peak(x,y):
 t=np.arctan2(y,x); end=np.deg2rad(105.)
 v=np.array([x,x*np.cos(end)+y*np.sin(end),np.where((t>0)&(t<end),np.hypot(x,y),-np.inf)])
 k,j=np.unravel_index(np.argmax(v),v.shape)
 return round(v[k,j],7),round([0,105,np.rad2deg(t[j])][k],5)
def compute():
 a=byid('Desktop-A.glb')
 keys=[62,*range(67,75),*range(83,99)]
 paths=sorted(Path('GLB').rglob('*.glb'))
 assert len(paths)==13
 for fn in paths:
  b=dict(zip(ids(fn.name),read_glb(fn)))
  assert all(same(a[i],b[i]) for i in keys)
  for i,n in b.items():
   if i in keys:continue
   x,y,z,X,Y,Z=bounds([n])
   assert y>-51.34 or Z < -39 or z>99 or x>86 or X<-86,(fn,i,(x,y,z,X,Y,Z))
 print('13 assemblies verified. Corners: rear left, front left, rear right, front right.')
 for k in range(4):
  p=pin(k);sg=(-1)**k
  h=2.
  d=corner(a,k); other=corner(a,k^1)
  rot=lambda i,ang:move(d[i],p,sg*ang)
  def loc(m):return (xyz(m)-p)[:,1:].T*np.array([[1],[sg]])
  def sweep(i,j,cap,start=0):
   return min((rot(i,ang).min_gap(d[j],cap),ang) for ang in range(start,106))
  def face(i):
   return rot(i,105 if i in (83,91,87,95) else 0).translate(-p).rotate((-90,0,0))
  def bond(i,j):
   m=face(i); y=xyz(m)[:,2].min()
   land=face(j).slice(y-.0001)
   profile=m.slice(y+.0001)
   assert abs((profile^land).area()-profile.area())<.0001
   v=xyz(m);c=(v[:,:2].min(0)+v[:,:2].max(0))*.5
   assert np.max(abs(np.ptp(v,axis=0)-[40.4,9.4,h]))<.0001
   assert abs((d[i]^d[j]).volume())<.01
   # Check every arc vertex and both faces of all four corners.
   radial=np.maximum(np.abs(v[:,:2]-c)-[17.2,1.7],0)
   assert len(v)==80 and np.max(abs(np.linalg.norm(radial,axis=1)-3))<.0001
   assert abs(profile.area()-(40.4*9.4-36+162*np.sin(np.pi/18)))<.005
   assert np.max(abs(c-[0,-sg*(13.10 if i==67 else 12.44412)]))<.0001
   assert abs(y-(5.15 if i==67 else 43.95))<.0001
   edge = margin(land,c)
   assert edge > (.437 if i==67 else .533)
   return round(float(edge),6)
  def minimum_separation():
   ny,nz=np.sin(np.deg2rad(15)),-np.cos(np.deg2rad(15))
   y,z=loc(d[67]); low=(ny*y+nz*z).min()
   y,z=np.hstack([loc(d[i]) for i in (83,87,91,95)])
   out=peak(ny*y+nz*z,nz*y-ny*z)[0]
   return low-out
  def min_shell(i):
   near=min((rot(i,deg/100).min_gap(d[62],2.5),deg/100) for deg in range(101))
   rest=sweep(i,62,3,1)
   assert rest[0]-np.deg2rad(.5)*50>near[0], (rest,near)
   assert near[1]==0
   return near[0]
  def forward(i):
   y,z=loc(d[i])
   return peak(z,y)[0]
  def height(i):
   y,z=loc(d[i])
   q,alpha=peak(-y,z)
   return (round(q+2.05,6),alpha)
  def support(target):
   # endpoints; compare against all remaining near-table components.
   moved={83,91} if target==91 else {87,95} if target==95 else set()
   lowest=[(rot(i,105 if i in moved else 0).bounding_box()[1],i) for i in d]
   table,id1=min(lowest)
   assert id1==target
   clearance,id2=sorted(lowest)[1]
   return (-55-table,clearance-table,id2)
  front=max(forward(i) for i in (83,87,91,95))
  gap=99-2*front
  assert abs(gap-d[91].min_gap(other[91],4))<.00005
  assert (xyz(d[83])[:,0]-p[0]).max()<=21.001
  print('corner',k,'thickness',h,'fixed edge',bond(67,62),'long edge',bond(91,83),'fixed vs moving continuous lower bound',minimum_separation(),'opp',gap,'arm',sweep(83,67,1.5),sweep(87,67,1.5),'shell',min_shell(91),min_shell(95),'L/S heel',sweep(91,67,38),sweep(95,67,19),'folded/long/short (height, clearance, nearest ID)',[support(i) for i in (67,91,95)],'swing',height(91),height(95),flush=True)
  assert minimum_separation()>.563 and gap>1.356
  for i,clear in ((67,1.45),(91,2.),(95,2.)):
   assert abs(support(i)[1]-clear)<.0001
  for i in (83,87):
   for ang in (0,105):
    assert abs((rot(i,ang)^d[62]).volume())<.0001
  assert abs(support(95)[0]-29.2)<.0001
  assert abs(support(91)[0]-46.-h)<.0001
  assert abs(support(67)[0]-7.2-h)<.0001
  for i,j,cap in [(83,87,2),(91,95,16),(95,83,3),(91,87,17)]:
   g,ang=sweep(i,j,cap,-105)
   assert g>.5
   fine=min((rot(i,a/100).min_gap(d[j],cap),a/100) for a in range(ang*100-100,ang*100+101)) if i==91 else (g,ang)
   print('pair',i,j,fine,'folded',rot(i,0).min_gap(d[j],cap+2),flush=True)
 print('PASS. Nominal unloaded geometry, not physical measurements.')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 compute()
