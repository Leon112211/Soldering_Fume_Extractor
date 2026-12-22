"""Project actual STL and its material delta. Run from rebuilt twenty with previous and new roots. Requires Pillow and macOS Heiti."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from build import *
from PIL import Image,ImageDraw,ImageFont
before,out=[Path(x).resolve() for x in sys.argv[1:]]
navy='#152d40'; grey='#405969'; green='#017360';amber='#aa5106'; red='#aa3029'; paper='#f5f8fa'
S=2
W=1600; H=1080
def render(n):
 global pic,pen
 isleft=(n==1)
 sign=1 if isleft else -1
 angle,tilt=np.deg2rad([31,19] if isleft else [16,26])
 u=np.array([np.sin(angle),0,-sign*np.cos(angle)])
 f=np.array([sign*np.cos(angle),0,np.sin(angle)])
 v=f*np.sin(tilt)-[0,np.cos(tilt),0]
 dep=f*np.cos(tilt)+[0,np.sin(tilt),0]
 origin=np.array([-sign*107.5,0,28.])
 mat=np.array([u,v,dep]).T
 scale=9.45 if isleft else 8.85
 def proj(pt):return (np.array(pt)-origin)@mat*scale+[765 if isleft else 810,285 if isleft else 253,0]
 # Orthographic depth-buffer plot of the source triangles and proposed supports.
 size=(660*S,W*S)
 buf=np.full(size,-1e8,dtype='float32');rgb=np.full((*size,3),[233,239,242],dtype=np.uint8)
 def drawMesh(m,color):
  mesh=m.to_mesh()
  xyz=mesh.vert_properties[mesh.tri_verts].astype(float)
  xyz=xyz[xyz[:,:,0].mean(1)*sign<-47]
  q=proj(xyz); q[:,:,1]-=140;q*=S
  norms=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
  norms/=np.maximum(1.e-14,np.linalg.norm(norms,axis=1))[:,None]
  for tri,no in zip(q,norms):
   if no@dep<.00001:continue
   lx,ly=np.maximum(np.floor(tri[:,:2].min(0)).astype(int),0)
   hx,hy=np.minimum(np.ceil(tri[:,:2].max(0)).astype(int)+1,size[::-1])
   if hx<=lx or hy<=ly:continue
   x0,y0,z0=tri[0]; x1,y1,z1=tri[1]-tri[0];x2,y2,z2=tri[2]-tri[0]
   det=x1*y2-x2*y1
   if abs(det)<1e-8:continue
   y,x=np.ogrid[ly:hy,lx:hx];x=x-x0;y=y-y0
   b=(x*y2-y*x2)/det;c=(y*x1-x*y1)/det
   z=z0+b*z1+c*z2
   sub=buf[ly:hy,lx:hx]
   mask=(b>=-1.e-7)&(c>=-1.e-7)&(b+c<=1.0000001)&(sub<z)
   sub[mask]=z[mask]
   lum=.65+.20*no[1]+.12*sign*no[0]+.10*no[2]+.13*max(no[1],0)
   rgb[ly:hy,lx:hx][mask]=np.minimum(255,np.array(color)*lum)
 drawMesh(a^box(*((-115,-48) if isleft else (48,115)),-65,1,-55,110),[211,222,231])
 for k in ('ABCD' if isleft else ('EFG' if t==20 else 'EG')):drawMesh(p[k], [24,196,158] if k in 'BD' or (k=='A' and t==30) else ([244,111,99] if k=='G' else [255,164,39]))
 for axis in [0,1]:
  delta=np.roll(buf,1,axis)-buf
  mask=(abs(delta)>1.4*S)&(buf>-1e6)
  rgb[mask]=(rgb[mask]*.63).astype('uint8')
 pic=Image.new('RGB',(W*S,H*S),'white');pic.paste(Image.fromarray(rgb),(0,140*S))
 pen=ImageDraw.Draw(pic)
 def txt(x,y,s,sz,color=navy,anchor='lm',bold=False):
  font=ImageFont.truetype('/System/Library/Fonts/STHeiti '+('Medium' if bold else 'Light')+'.ttc',sz*S)
  pen.text((x*S,y*S),s,font=font,fill=color,anchor=anchor,stroke_width=1 if bold else 0,stroke_fill=color)
 def line(pts,fill,width):pen.line([(int(x*S),int(y*S)) for x,y in pts],fill=fill,width=width*S,joint='curve')
 def dot(x,y,r,fill):pen.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill)
 def label(num,color,pnt,xy):
  x,y=xy;px,py=proj(pnt)[:2]; print(num,round(px),round(py))
  pts=[(x,y),(px,py)]
  line(pts,'white',7);line(pts,color,3)
  dot(px,py,7,'white');dot(px,py,4,color)
  dot(x,y,28,'white');dot(x,y,25,color);txt(x,y-1,num,30,'white','mm',True)
 def key(x,y,num,color,head,desc):
  dot(x+17,y,17,color);txt(x+17,y-1,num,21,'white','mm',True)
  txt(x+46,y,head,28,color,'lm',True);txt(x+46,y+43,desc,23,grey)
 txt(46,48,'图 '+str(n)+'    /    02 下壳    '+('整面左壁' if isleft else '抽屉口右壁'),38,navy,'lm',True)
 txt(46,102,('进风口在左，后窗在右' if isleft else '后窗在左，进风口在右')+'    ·    灰色是 原壳，彩色为新增实体',25,grey)
 txt(1554,50,f'T{t}    /    实物网格',29,grey,'rm',True)
 txt(1554,101,'沿 −Y 向内底面补料    ·    尺寸单位 mm',23,grey,'rm')
 if isleft:
  label('1',amber if t==20 else green,[-101 if t==20 else -103.35,-15,57.4],(390,249))
  label('2',green,[-103.35,-22,44.5],(540,215))
  label('3',amber,[-101,-14,15],(927,201))
  label('4',green,[-99.6,-16,-44.6],(1480,248))
  key(38,856,'1',amber if t==20 else green,'前窄筋','退 0.35 做 45° 斜面' if t==20 else '沿浅筋直补到内底')
  txt(84,937,'保留原抽屉通道',23,grey)
  key(428,856,'2',green,'抽屉内止挡','沿原宽直补到内底')
  txt(474,937,'保留上方止挡接触面',23,grey)
  key(812,856,'3',amber,'负压腔定位台','退 0.35 做 45° 斜面')
  txt(858,937,'保留靠抽屉的台阶',23,grey)
  key(1210,856,'4',green,'后窗侧筋','沿侧筋直补到内倒角')
  txt(1256,937,'距后磁铁 1.90',23,grey)
  txt(46,1022,'保留止挡原接触面和台阶间的空隙，斜面只加在定位面下方。',27,red,'lm',True)
 else:
  label('1',amber,[101,-15,15],(602,179))
  label('2',amber if t==20 else grey,[100.5,-13,57.5] if t==20 else [103,-13,59],(1184,218))
  label('3',red,[102,-32.825,50.75+t/2],(1250,574))
  key(43,856,'1',amber,'负压腔定位台','沿台阶退 0.35 做 45° 斜面')
  txt(89,937,'保留开口边和 EVA 贴合面',23,grey)
  key(560,856,'2',amber if t==20 else grey,'进风口窄筋' if t==20 else '进风口侧留空','退 0.35 做 45° 斜面' if t==20 else '保留加宽抽屉通道')
  txt(606,937,'保留原开口宽度',23,grey)
  key(1070,856,'3',red,'侧口下磁座','只托住圆座下缘，孔内留空')
  txt(1116,937,'磁铁从外侧沿 −X 装入',23,grey)
  txt(46,1022,'圆点是磁座背面。红色标出孔外托底，保留 1.25 孔底厚度和磁铁装入通道。',27,red,'lm',True)
 line([(46,981),(1554,981)],'#d8e1e8',2)
 name='Lower'+('Left' if isleft else 'Right')+('30' if t==30 else '')
 pic.resize((W,H),Image.Resampling.LANCZOS).save(out/(name+'.png'))
for t in (20,30):
 a,b=[stl_check(next((root/f'{t}mm/STL').glob('02*')))[0] for root in [before,out]]
 regions=sorted((b-a).decompose(),key=lambda r:(r.bounding_box()[0]>0,r.bounding_box()[2]))
 keys='DCBAEFG' if t==20 else 'DCBAEG'
 p=dict(zip(keys,regions,strict=True))
 for n in (1,2):render(n)

