from pathlib import Path
import sys,json,base64,gzip,struct,math,zipfile,os
vd=Path(__file__).resolve().parent
import numpy as np,manifold3d as md
M=md.Manifold
cad,colors=json.loads((vd/'R2.json').read_text('utf8'))
raw=gzip.decompress((vd/'R2.mesh.gz').read_bytes())
offset=0
mesh={}
for i,sz,layer,col,n,k in cad:
 v=np.frombuffer(raw,dtype='<i4',count=3*n,offset=offset).reshape(3,-1).T/10000
 offset+=n*12
 f=np.frombuffer(raw,dtype='<u2',count=3*k,offset=offset).reshape(-1,3)
 offset+=k*6
 v=v[:,[0,2,1]]*[1,1,-1]
 mesh[i]=M(md.Mesh64(np.ascontiguousarray(v),np.ascontiguousarray(f,dtype='uint64')))
assert offset==len(raw)

def box(xl,xh,yl,yh,zl,zh):
 return M.cube((xh-xl,yh-yl,zh-zl)).translate((xl,yl,zl))
def D(x,y,a,b,r,n=64):return M.cylinder(b-a,r,r,n).translate((x,y,a))
def rr(w,h,r,a,b):
 return M.hull_points([(x*(w/2-r)+r*math.cos(t),y*(h/2-r)+r*math.sin(t),z)for x in (1,-1)for y in (1,-1)for z in (a,b)for t in np.arange(48)*np.pi/24])
def join(*m):return M.batch_boolean(m,md.OpType.Add)
X,Y,Z=0,79.5,103.0
def P(m):return m.rotate((-10,0,0)).translate((X,Y,Z))
def inv(m):return m.translate((-X,-Y,-Z)).rotate((10,0,0))
def clash(m,parts,eps=.00001):
 rv={}
 for k,o in parts.items():
  a=m.bounding_box();b=o.bounding_box()
  if any(a[i]>=b[i+3]-1e-5 or a[i+3]<=b[i]+1e-5 for i in range(3)):continue
  vol=abs((m^o).volume())
  if vol>eps:rv[k]=round(vol,5)
 return rv

# Coordinates transverse / up / toward the user. Tilted front panel local Z=0 at rear face.
def ridge(w,h,r,end,front,offset):
 m=P(rr(w,h,r,end,front))
 return m.trim_by_plane((0,-1,1),(-38+offset)/math.sqrt(2))
outer=ridge(146,35,6,-83,0,0)
outer=(outer.trim_by_plane((0,1,0),63.7)+outer.trim_by_plane((0,1,1),166.92/math.sqrt(2)))
inner=ridge(140.4,29.6,4,-81,4,3.95)
lid=(outer+mesh[36])-inner
# rear access to harness through floor
lid-=box(-60,60,61,70,45,56)
for x in [-68,68]:
 ear=P(D(x,0,-10,0,4.05))
 lid+=ear
 lid-=P(D(x,0,-7.3,1,1.25))
def plate(size):
 panel=rr(145.8,34.8,6,0,3)
 for x in [-68,68]:
  panel=panel-D(x,0,-1,5,1.7)-D(x,0,1.9,4,3.1)
 for x in [-49,-19,11]:
  panel-=D(x,0,-1,4,(size+.2)/2,96)
 panel-=D(49,0,-1,4,3.6,72)
 return P(panel)
rest={i:m for i,m in mesh.items() if i!=36 and i<=86}
rest[36]=lid
for idx in [37,50,51,52,53]:del rest[idx]
# Restore the original sloped skin at the former speed knob position.
def oldpos(m): return m.rotate((-45,0,0)).translate((61,56.5,110))
fill=oldpos(box(-5,5,-5,5,-3.5,0))
rest[38]=(mesh[38]+fill).as_original().simplify(.00016)
assert (oldpos(D(0,0,-3.48,-.02,4.5))-rest[38]).volume()<1.e-5
assert not clash(lid,{i:m for i,m in rest.items() if i!=36})
assert not clash(rest[38],{i:m for i,m in rest.items() if i!=38},.02)

# Existing diffuser and COB channel retained, emitting strip updated to 100 mm.
rest[27]=mesh[27].scale((100/140,.999,.999)).translate((0,.039,.114))
colors+=['252733','444854','EAF6FF','65D5FF','FFDC99','ABB5C3','30343C','B7C4CF','46505D','E49745']
# Centered 146 mm housing, left three keys and a protruding knob.
def dial(m):return P(m.translate((49,0,0)))
def speed():
 radius=np.where(np.arange(180)%3==0,10.52,11.0)
 aa=np.arange(180)*math.pi/90
 ring=md.CrossSection([np.stack((radius*np.cos(aa),radius*np.sin(aa)),axis=1)]).extrude(10.8).translate((0,0,4))
 grip=ring+M.cylinder(.95,10.5,9.55,80).translate((0,0,14.8))
 grip=grip-D(0,0,3.5,7,7.2)-D(0,0,6.9,14,3.05)
 index=box(-.6,.6,3.6,9.12,15.5,15.76)
 return [(n,dial(m),col,layer) for n,m,col,layer in [
 ('黑色滚花调速旋钮',grip-index,4,2),('白色指示线',index,17,2),
 ('定位螺母',D(0,0,3.5,5.5,5.8,6)-D(0,0,3,6,3.6),6,2),
 ('旋钮垫片',D(0,0,3,3.5,6)-D(0,0,2.5,4,3.6),5,2),
 ('套筒及转轴占位',D(0,0,0,6.4,3.5)+D(0,0,6.4,13.6,3),6,3),
 ('调速器占位',D(0,0,-16,0,9),5,3),
 ('调速器端子占位',box(-6,6,-4,4,-23,-16),23,3),
 ('调速器出线空间',D(0,0,-38,-23,5),24,4)]]
def icon(size):
 v=size/19
 loop=D(0,-.4,4.62,4.86,4.85)-D(0,-.4,4.60,5,3.65)
 tri=md.CrossSection([np.array([[0,0],[6,10],[-6,10]])]).extrude(1).translate((0,-.4,4.4))
 stem=rr(1.35,6.7,.66,4.62,4.86).translate((0,2.35,0))
 return ((loop-tri)+stem).scale((v,v,1))
dims={12:(15,14),16:(19,19),19:(22,22),22:(25,25)}
def module(d):
 head,af=dims[d]
 out=[]
 def add(name,m,col,group=2):
  out.append((name,m,col,group))
 add('居中一体面板 '+str(d),plate(d),15,1)
 out.extend(speed())
 for side in (-68,68):
  screw=D(side,0,-5,1.9,1.24,32)+D(side,0,1.9,2.95,2.75,48)
  screw-=D(side,0,2.32,3.5,1.24,6)
  add('面板固定螺钉占位',P(screw),5,1)
 for j,x in enumerate((-49,-19,11)):
  name=['电源','风扇','COB'][j]
  def put(tag,m,col,group=2):
   add(name+tag,P(m.translate((x,0,0))),col,group)
  r=d/2
  # 3 mm mounting plate. A 40 mm connector envelope is measured from the plate back.
  put(' 自锁开关',D(0,0,-16,3,r,72),5,3)
  nut=D(0,0,-4,-.2,af/math.sqrt(3),6)-D(0,0,-5,1,r+.12)
  put(' 螺母',nut,20,3)
  put(' 垫圈',D(0,0,-.2,0,r+1.25)-D(0,0,-.3,1,r+.12),4,3)
  put(' 壳体',D(0,0,-29,-16,r-.2,48),21,3)
  put(' 接插件包络',D(0,0,-40,-29,r+1,48),23,3)
  put(' 线束避让空间',D(0,0,-52,-40,5.9,32),24,4)
  metal=D(0,0,3,3.86,head/2,80)+M.cylinder(.94,head/2,head/2-.9,80).translate((0,0,3.86))
  rb=d*.416
  metal-=D(0,0,3.36,6,rb+.2,80)
  put(' 金属面圈',metal,20)
  if j:
   put(' 环形灯',D(0,0,3.36,4.77,rb,80)-D(0,0,3.3,5,rb-1.25,80),17+j)
   put(' 按帽',D(0,0,3.36,4.79,rb-1.43,80),16)
  else:
   put(' 按帽',D(0,0,3.36,4.79,rb,80)-icon(d),16)
   put(' 电源符号灯',icon(d),17)
 for k,(name,m,col,group) in enumerate(out):
  assert m.volume()>0 and not m.is_empty(),name
  hits=clash(m,{**rest,**{str(i)+s:o for i,(s,o,*_) in enumerate(out[:k])}})
  assert not hits,(d,k,name,hits)
  if name.endswith(' 螺母'):
   x=round((m.bounding_box()[0]+m.bounding_box()[3])/2-X)
   assert not clash(P(D(x,0,-4,0,af/math.sqrt(3),96)),rest)
 print('checked',d,'mm',len(out),'solids; head gap',30-head,'nut sweep gap',round(30-2*af/math.sqrt(3),2))
 return out
panels={d:module(d) for d in dims}
for size,parts in panels.items():
 for name,m,col,group in parts:
  for delta in (1,5,12,20,32,45,55):
   assert not clash(m.translate((0,delta*math.sin(math.radians(10)),delta*math.cos(math.radians(10)))),rest),(size,name,delta)
 # Full rotational envelope of the dial, plus a 12 mm finger-space allowance.
 neighbors={n:m for n,m,*_ in parts if 'COB' in n}
 assert not clash(dial(D(0,0,4,16,23)),neighbors)
 print('COB to knob edge gap',size,38-11-dims[size][0]/2)

from collections import Counter
def facets(m):
 a=m.to_mesh64()
 return np.array(a.vert_properties[:,:3]),np.asarray(a.tri_verts,dtype=np.int32)

from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
def stl(m,p):
 v,f=facets(m)
 v=(v-v.min(0)).astype('<f4')
 t=v[f]
 norm=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 lens=np.linalg.norm(norm,axis=1)
 assert lens.min()>0 and len(m.decompose())==1
 edge=Counter((tuple(a),tuple(b)) for face in t for a,b in zip(face,np.roll(face,-1,axis=0)))
 assert all(edge[a,b]==edge[b,a]==1 for a,b in edge)
 with p.open('wb') as fp:
  fp.write(b'Twin80 Center R4 mm'.ljust(80,b' ')+struct.pack('<I',len(t)))
  for n,tri in zip(norm/lens[:,None],t):fp.write(struct.pack('<12fH',*n,*tri.ravel(),0))
def three(rows,p):
 text=['<?xml version="1.0" encoding="UTF-8"?><model unit="millimeter" xml:lang="zh-CN" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><basematerials id="1000">']
 text.extend(f'<base name="Colour {i}" displaycolor="#{s}"/>' for i,s in enumerate(colors))
 text.append('</basematerials>')
 for i,(name,m,col,*_) in enumerate(rows,1):
  v,f=facets(m)
  text.append(f'<object id="{i}" name="{escape(name)}" type="model" pid="1000" pindex="{col}"><mesh><vertices>')
  text.extend(f'<vertex x="{x:.7f}" y="{-z:.7f}" z="{y+62:.7f}"/>' for x,y,z in v)
  text.append('</vertices><triangles>')
  text.extend(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in f)
  text.append('</triangles></mesh></object>')
 text.append('<object id="2000" type="model" name="Twin80 Center R4"><components>')
 text.extend(f'<component objectid="{i}"/>' for i in range(1,len(rows)+1))
 text.append('</components></object></resources><build><item objectid="2000"/></build></model>')
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
  z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
  z.writestr('3D/3dmodel.model',''.join(text))
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  assert len(ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}mesh'))==len(rows)
 print(p.name,len(rows))
names={0:'固定进风口',1:'灯槽',2:'扩散罩',3:'滤芯框',4:'褶皱滤材',7:'共用负压腔',8:'双喇叭口',9:'左风扇',14:'右风扇',21:'滤芯抽屉',26:'下壳',27:'COB 100 mm',36:'居中一体顶盖',37:'旋钮电控占位',38:'上壳',39:'J1 头部',40:'J1 座体',41:'J1 针脚',42:'旧版 PCB 空间参考',50:'旋钮底圈',51:'黑色滚花旋钮',52:'黑色端面',53:'白色刻线',75:'B1 拉环',78:'后框',85:'磁吸蜂窝板'}
def baseRows(tail):
 ids=[q for q in range(85) if q not in [37,50,51,52,53]]+[i for i,size,layer,*_ in cad if size==tail and layer in (1,2)]
 return [(names.get(i,('外排接管 '+str(tail) if i in (87,90,93,96) else f'R2 参考 {i:02d}')),rest.get(i,mesh[i]),{50:15,51:7,52:21,53:17,27:19}.get(i,cad[i][3]),0) for i in ids]
if __name__=='__main__':
 out=Path(__file__).resolve().parent
 st=out/'STL';ass=out/'3MF'
 st.mkdir(exist_ok=True);ass.mkdir(exist_ok=True)
 stl(lid.rotate((90,0,0)),st/'01-Lid.stl')
 stl(rest[38].rotate((90,0,0)),st/'04-Upper-closed.stl')
 for d in dims:
  stl(inv(plate(d)),st/f'02-Plate-{d}.stl')
  three(baseRows(0)+[r for r in panels[d] if r[3]!=4],ass/f'Twin80-{d}-Honeycomb.3mf')
 for tail in (75,80,100,125):
  three(baseRows(tail)+[r for r in panels[19] if r[3]!=4],ass/f'Twin80-19-Duct-{tail}.3mf')
 sample=rr(120,34,4,0,3)
 for i,d in enumerate(dims):
  sample-=D(i*30-45,0,-1,5,(d+.2)/2,96)
 stl(sample,st/'03-Hole-test-12-16-19-22.stl')
 three([('顶盖',lid,2,0),*panels[19]],ass/'Panel-19-depth-check.3mf')
