"""F9 - independent dual-height fold-down modules. mm, X=hinge, Y=up, Z=inward."""
from build import *
from math import sin,cos,radians
wd=Path(__file__).resolve().parent
out=wd/'F9';out.mkdir(exist_ok=True)
def ax(a,b,y,z,r,n=48):return D(-z,y,a,b,r,n).rotate((0,90,0))
def pair(m):return m+m.mirror((1,0,0))
def side(points,w):return M.hull_points([(x,y,z)for x in (-w,w)for z,y in points])
def plan(points,a,b):return M.hull_points([(x,y,z)for y in [a,b]for x,z in points])
def corner(w,t0,t1,r,y0,y1):
 # 2D rounded rectangle with true radial corners
 return md.CrossSection.square((w-2*r,t1-t0-2*r),True).offset(r,md.JoinType.Round,quality=36).extrude(y1-y0).rotate((-90,0,0)).translate((0,y0,(t0+t1)*.5))
A=105
s,c=sin(radians(A)),cos(radians(A))
H=5.7
X0=65; Z0=-19.5
Hole=ax(-35,35,0,0,2.15,64)
def turn(m,ang):return m.rotate((ang,0,0))
# The toe and its planar, rounded elastomer insert are aligned to the desk at full opening.
def oval(w,h,r):
 for a,b in [(1,1),(-1,1),(-1,-1),(1,-1)]:
  for t in np.linspace(0,math.pi/2,11):
   yield a*(w/2-r+r*cos(t)), b*(h/2-r+r*sin(t))
def section(w,top,z,r=1.7):
 return [(x,y+(top-H)/2,z) for x,y in oval(w,top+H,r)]
def nose(w,seat,mid,height,r):
 # seat is the distance along the downward normal, mid is the centre in folded Y
 return [(x,mid+t*s,(seat+c*mid)/s+c*t) for x,t in oval(w,height,r)]
def arm(short):
 width,reach=(18.,26.65) if short else (42.,45.45)
 half=width/2
 w,mid,ht,rad=(25.4,-.13,11.10,3.45) if short else (42.,-.645,10.11/s,3.35)
 d=reach-1.5
 heel=ax(-half,half,0,0,H,64)+box(-half,half,-H,H,0,7.65)
 a0=section(width,H,7.60,.85)
 a1=section(width,4.1,12.9)
 a2=section(width,3.97,14.8 if short else 32.7,1.95)
 end=nose(w,d,mid,ht,rad)
 shoulder=section(23.0,4.55,20.8,2.65) if short else section(42,4.25,39,2.75)
 # smoothly round the outer edges, preserving a flat surface for printing
 m=heel+M.hull_points(a0+a1)+M.hull_points(a1+a2)+M.hull_points(a2+shoulder)+M.hull_points(shoulder+end)
 if short:
  window=corner(6.6,7.15,18.5,3.23,-9,9)
 else:
  window=corner(28,-18,37.5,4.95,-9,9)
  # shallow finger recess, only on the outer face of the long ribs
  notch=M.hull_points([(x,-.62+r*sin(t),z+r*cos(t)) for x,r in [(20.32,1.16),(21.12,1.88)] for z in (14,32.0) for t in np.arange(40)*math.pi/20])
  m-=pair(notch)
 m=(m-Hole-window).as_original().simplify(.00001)
 padW,padH,padR=(23.8,10,2.95) if short else (40.4,9.4,2.85)
 center=(mid+c*d)/s
 p=turn(corner(padW,center-padH/2,center+padH/2,padR,-reach,-d),-A)
 return m,p
long,lp=arm(False); short,sp=arm(True)
# Recess the black socket head at the inboard end, capture the nut on the outboard side.
# Check bought hardware, these are fit envelopes in mm, not thread models.
bore=ax(18.20,23,0,0,4.05,80)
seat=ax(-23,-17.8,0,0,7.30/math.sqrt(3),6)
long=(long-bore-seat).as_original().simplify(.00001)
head=ax(18.2,18.65,0,0,3.80)+M.hull_points([(x,r*sin(t),r*cos(t)) for x,r in [(18.64,3.8),(19.31,3.43),(19.98,2.78),(20.4,2.12)] for t in np.arange(48)*math.pi/24])
shaft=(ax(-21.8,18.20,0,0,2)+head)-ax(19.05,21.0,0,0,2.5/math.sqrt(3),6)
nut=ax(-21,-17.8,0,0,7/math.sqrt(3),6)-ax(-22,-17,0,0,2.06)
def ring(lo,hi,r):return ax(lo,hi,0,0,r)-ax(lo-1,hi+1,0,0,2.15)
shims=pair(ring(9,9.3,5)+ring(13.7,14,5))
pitch=99
def both(m):return m+m.mirror((0,0,1)).translate((0,0,pitch))
# F9 keeps the F8 pin stack and arm profiles; screw now inserted from the centre.
off=2.05
def place(m): return pair(m.translate((-X0,-55-off,Z0)))
# Clear the pivot and feet. Vary depth to leave the original drawer contact surfaces unchanged.
step=33.5-Z0
ledge=55.5-Z0
p0=corner(45,-7.5,106.5,4.4,-8,6.30)
clip=box(-48,48,5.85,9,step-2.1,ledge+2.1)
pocket=p0-clip
# Raised internal well bridges the filter runner, with a 2.0 mm nominal roof.
roof=corner(49.2,-9.6,108.6,6.5,4.6,8.30)-box(-48,48,7.85,9,step,ledge)
# A shallow open-sided entry for the socket head preserves the four existing case holes.
access=both(ax(21.92,66,0,0,4.28,64))
rib=both(box(21.7,65.3,4.5,6.40,-5.2,5.2))
# Thumb scoops only along the centre of the two long feet
scoop=pair(D(20,-48.5,-6,5.85,9,64).rotate((-90,0,0)))
roof+=pair(D(20,-48.5,4.6,7.85,11.1,64).rotate((-90,0,0)))
web=pair(box(9.3,13.7,-5.55,6.95,-7.65,6.2))-Hole
z1=-5.82;z2=(-H+c*5.55)/s
def outline(yz,w):
 return md.CrossSection([np.array([(-z,y)for z,y in yz])]).extrude(w*2).rotate((0,90,0)).translate((-w,0,0))
stop=outline([(-9.25,6.96),(-2.5,6.96),(z1,3.05),(z1,-(H+s*z1)/c),(z2,-5.55),(-12.05,-5.55),(-12.05,-1.0),(-11.82,1.4),(-10.85,3.8)],20.98)^corner(41.96,-12.05,-1.5,2.95,-6,7.2)
# Thicken ear at root, keep both moving surfaces clear.
gus=pair(side([(4.9,6.94),(4.9,-5.55),(6.2,-5.55),(12.5,5.05),(14.5,6.94)],2.2).translate((11.5,0,0)))
feet=both(web+gus+stop).as_original().simplify(.00001)
original=(rest[26]+rest[23]).as_original().simplify(.000001)
blank=original+place(roof+rib)
tray0=blank-place(pocket+access+scoop)
tray=(tray0+place(feet)).as_original().simplify(.00001)
# Trial piece with one complete pivot and the inward fastener entry.
sample=tray^box(-92,-33,-75,-48.5,-32,92)
coupon=tray^box(-92,-5,-75,-48.5,-32,11)
# One horseshoe shoe, fully supported below the stop and both cheeks.
heel=corner(40.0,-11.68,-7.78,1.88,-6.65,-5.55)+pair(corner(4.10,-10.95,5.86,1.98,-6.65,-5.55).translate((11.5,0,0)))
heel=heel.as_original().simplify(.00001)
assert abs(((heel.translate((0,.1,0))^feet).volume()*10)-heel.volume()/1.1)<.01
print('Heel pad area',round(heel.volume()/1.1,2))
fixed={'base':feet,'shims':both(shims),'heel':both(heel)}
def testparts(dic):
 checked={}
 for k,m in dic.items():
  hits=clash(m,checked,.00001)
  if hits:raise ValueError((k,hits))
  checked[k]=m
testparts({**fixed,'long':long,'bolt':shaft,'nut':nut,'short':short,'padL':lp,'padS':sp})
for k,m in [('long',long),('short',short),('coupon',coupon),('sample',sample),('integrated lower',tray)]:
 print(k,m.status(),len(m.decompose()),np.round(m.bounding_box(),3),round(m.volume(),1))
 assert m.status()==md.Error.NoError and len(m.decompose())==1


def pose(angL,angS):
 return [('long',turn(long,angL)),('short',turn(short,angS)),('lp',turn(lp,angL)),('sp',turn(sp,angS))]
for n,part,pad,other,reach in [('long',long,lp,short+sp,45.45),('short',short,sp,long+lp,26.65)]:
 assert abs(turn(part+pad,105).bounding_box()[1]+reach)<.0001
 # At full opening, moving the tread back by 0.1 should cause full face contact
 contact=turn(pad,105).translate((0,.1,0))^turn(part,105)
 assert abs(contact.volume()*10-pad.volume()/1.50)<.01
 print(n, 'contact patch mm2',round(contact.volume()*10,2),'expected min',round(pad.volume()/1.50,2))
 print('envelope, folded', (part+pad).bounding_box(),'open',turn(part+pad,105).bounding_box())
 for j in range(A+1):
  m=turn(part+pad,j)
  hits=clash(m,{**fixed,'other':other},.00002)
  assert not hits,(n,j,hits)
  assert m.bounding_box()[-1]<49.5
  assert not clash(place(both(m)),{'shell':tray},.00002),(n,j,clash(place(both(m)),{'shell':tray}))
  assert m.bounding_box()[4]<6.3
 else:print(n,'passed')
 assert clash(turn(part,A+1),{'stop':stop})
 print('stop',clash(turn(part,A+1),{'stop':stop}))

# Static checks at all three positions. Nominal interfaces have zero clearance at the contact surfaces.
allmodes={'0':(0,0),'20':(0,A),'38-8':(A,0)}

inside={k:m for k,m in rest.items() if (k<54 and k not in [23,26]) or 75<=k<=77}
for tag,(hl,hs) in allmodes.items():
 assembly={'shell':tray}
 for k,m in {'heel':heel,'shims':shims,**dict(pose(hl,hs))}.items():assembly[k]=place(both(m))
 testparts(assembly)
 print('F9',tag,round(-55-min(m.bounding_box()[1] for m in assembly.values()),3))
delta=tray-original
removed=original-tray
print('Change extents',delta.bounding_box(),removed.bounding_box())
print('New interferences',clash(delta,inside))
assert not clash(delta,inside)
skin=place((pocket+scoop).translate((0,2,0))-(pocket+scoop))
def reportSkin(s):
 m=s-tray
 print('missing roof',m.volume(),m.bounding_box())
 assert abs(m.volume())<.0001
reportSkin(skin)
reportSkin(place((access.translate((0,2,0))-access)^box(22.5,64.99,off,6.4,-6.0,105)))
# Check sliding the cartridge out through its side door with the original moving lower parts
for j in [3,4,5,6,19,20,21,22,24,75,76,77]:
 m=rest[j]
 if m.bounding_box()[1]>-48.5:continue
 for dist in range(216):
  h=clash(m.translate((dist,0,0)),{'F9':tray},.0001)
  assert not h,(j,dist,h)
print('cartridge clear')
for x in range(45):
 hits=clash(place(both(shaft.translate((x,0,0)))),{'mount':tray,'legs':place(both(long+short+shims)), 'nut':place(both(nut))})
 assert not hits,(x,hits)
print('Pin insertion clear')
# Check folded adjacent legs over motion
for k in range(106):
 for leg in (long+lp,short+sp):
  v=turn(leg,k).bounding_box()
  assert v[-1]<49.5 and v[4]<6.8
print("min folded spacing",99-2*max(turn(long+lp,k).bounding_box()[-1] for k in range(106)))

# Independent rotation. Inner arm fits within the continuous outer slot in every angle.
vp,_=facets(short+sp)
assert np.max(abs(vp[:,0]))<=12.701
max_r=np.hypot(vp[:,1],vp[:,2]).max()
ll,_=facets(long+lp)
assert max_r < 32.54 and abs(ll[abs(ll[:,2])<32.54,0]).min()>13.99
print('swept radius short',round(max_r,3),'vs first cross-member at 32.55')

st=out/'STL';st.mkdir(exist_ok=True)
mf=out/'3MF';mf.mkdir(exist_ok=True)
def export_stl(n,m):
 p=st/(n+'.stl')
 stl(m,p)
 p.write_bytes(b'Twin80 F9 mm'.ljust(80,b' ')+p.read_bytes()[80:])
 print(n,m.num_tri(),round(m.volume(),2))
def export_ref(n,rows):
 file=mf/(n+'.3mf')
 three([(k,m.translate((0,55,0)),cc)for k,m,cc in rows],file)
 with zipfile.ZipFile(file) as f: fs={n:f.read(n).replace(b'Twin80 Center R4',b'Twin80 F9') for n in f.namelist()}
 with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as f:
  for n,v in fs.items():f.writestr(n,v)
# Model dimensions are mm. Orient the large lower shell on its side to avoid bridging the entire belly.
for k,m,rot in [('01-Deep-lower-with-guide',tray,(0,90,0)),('02-Long-A',long,(90,0,0)),('02-Long-B',long.mirror((1,0,0)),(90,0,0)),('03-Short',short,(90,0,0)),('04-Single-test',coupon,(-90,0,0))]:
 export_stl(k,m.rotate(rot))
for k,v in [('Long',lp),('Short',sp)]:
 export_stl('Pad-'+k,turn(v,105+90))
export_stl('Pad-Low',turn(heel,90))
colors.extend(['53606C','78838F','414B57','9DABAE','222A30'])

# Assemble finished GLBs from the actual R5 body and the new feet. Axis and material convention matches R5.
def full_glb(rows,tag):
 raw=(wd/'R5.glb').read_bytes()
 n=struct.unpack_from('<I',raw,12)[0]
 original=json.loads(raw[20:20+n])
 src=raw[28+n:]
 assert original['nodes'][26]['name']=='下壳' and original['nodes'][38]['name']=='底板' and original['nodes'][59]['name']=='B1 拉环'
 buf=bytearray()
 doc=dict(asset={'version':'2.0','generator':'Twin80 F9'},scene=0,scenes=[dict(nodes=[])],nodes=[],meshes=[],accessors=[],bufferViews=[],materials=[],buffers=[])
 palette={}
 def acc(a,is_idx):
  if is_idx:a=a.astype('<u4').reshape((-1,1))
  else:a=a.astype('<f4')
  off=len(buf);buf.extend(a.tobytes())
  k=len(doc['accessors'])
  doc['bufferViews'].append(dict(buffer=0,byteLength=a.nbytes,byteOffset=off,target=34963 if is_idx else 34962))
  doc['accessors'].append(dict(bufferView=k,componentType=5125 if is_idx else 5126,count=len(a),type='SCALAR' if is_idx else 'VEC3',min=a.min(0).tolist(),max=a.max(0).tolist()))
  return k
 def obj(name,v,f,color,group):
  assert len(f) and np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
  if color not in palette:
   palette[color]=len(palette)
   rgb=[(q/255)**2.2 for q in bytes.fromhex(color)]
   doc['materials'].append(dict(name=color,doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1.0],metallicFactor=.26 if color=='222A30' else .07,roughnessFactor=.62)))
  j=len(doc['meshes'])
  doc['scenes'][0]['nodes'].append(j)
  doc['nodes'].append(dict(name=name,mesh=j,extras={'g':group,'c':color}))
  doc['meshes'].append(dict(name=name,primitives=[dict(attributes={'POSITION':acc(v,False)},indices=acc(f,True),material=palette[color])]))
 def read(k):
  a=original['accessors'][k];b=original['bufferViews'][a['bufferView']]
  w=3 if a['type']=='VEC3' else 1
  off=b.get('byteOffset',0)+a.get('byteOffset',0)
  assert a['componentType'] in (5125,5126) and not b.get('byteStride')
  return np.frombuffer(src,dtype='<f4' if w==3 else '<u4',offset=off,count=a['count']*w).reshape((-1,w))
 shellTone={0:'373F48',1:'414B57',21:'6D7782',36:'9DA8B3',37:'535F6B',59:'3D454E',62:'414B57',69:'414B57',71:'262D32'}
 for j,node in enumerate(original['nodes']):
  if j in (23,26) or 38<=j<59:continue
  p=original['meshes'][node['mesh']]['primitives'][0]
  v=read(p['attributes']['POSITION'])
  assert v[:,1].min()>-.05501
  obj(node['name'],v,read(p['indices']),shellTone.get(j,node['extras']['c']),node['extras']['g'])
 for name,m,col in rows:
  v,f=facets(m)
  obj(name,v/1000,f,colors[col],'F9')
 assert len(doc['nodes'])==146
 doc['buffers']=[{'byteLength':len(buf)}]
 js=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode('utf8')
 js+=b' '*((-len(js))%4)
 result=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 dst=out/'GLB';dst.mkdir(exist_ok=True)
 (dst/('Twin80-F9-'+tag+'.glb')).write_bytes(result)
 print('GLB',tag,len(doc['nodes']),len(result))
def parts(hl,hs):
 return [('收起脚垫',heel,7),('M4 × 40',turn(shaft,hl),29),('内嵌螺母',turn(nut,hl),29),('隔片',shims,28),('长脚',turn(long,hl),25),('短脚',turn(short,hs),26),('长脚垫',turn(lp,hl),7),('短脚垫',turn(sp,hs),7)]
for tag,(hl,hs) in allmodes.items():
 unit=parts(hl,hs)
 rows=[('后端 '+n,m,cc) for n,m,cc in unit]+[('前端 '+n,m.mirror((0,0,1)).translate((0,0,pitch)),cc) for n,m,cc in unit]
 ref=[('下壳与滤芯下导轨',tray,27)]
 for label,mirror in [('左',False),('右',True)]:
  for n,m,cc in rows:
   mm=m.translate((-X0,-55-off,Z0))
   ref.append((label+' '+n,mm.mirror((1,0,0)) if mirror else mm,cc))
 full_glb(ref,tag)
 export_ref('Deep-'+tag,ref)
export_ref('Trial-end',[('下壳试片',coupon,27)]+[(n,m.translate((-65,-55-off,-19.5)),cc)for n,m,cc in parts(0,0)])
# 1:1 A5 sheet (four units). Derive closed contours directly from the print meshes.
sheet=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="148mm" viewBox="0 0 210 148">',
'<rect width="210" height="148" fill="white"/>',
'<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif" fill="#1d3545">',
'<text x="13" y="14" font-size="5.4" font-weight="600">Twin80 F9　脚垫裁切样板</text>',
'<text x="197" y="14" font-size="3.7" text-anchor="end">A5 横向　/　1∶1　/　mm</text>',
'<path d="M13 19H197" stroke="#536572" stroke-width=".23"/>']
for title,m,t,y in [('01　收起　40 × 17.54　厚 1.1　共 4 片',turn(heel,90),1.1,28),
 ('02　低档　23.8 × 10　厚 1.5　共 4 片',turn(sp,A+90),1.5,63),
 ('03　高档　40.4 × 9.4　厚 1.5　共 4 片',turn(lp,A+90),1.5,92)]:
 v=m.bounding_box()
 assert abs(v[5]-v[2]-t)<1.e-5
 sect=m.slice((v[5]+v[2])*.5)
 assert abs(sect.area()-m.volume()/t)<.001
 curves=sect.to_polygons()
 assert len(curves)==1
 p=curves[0]
 xmid=(v[0]+v[3])/2
 sheet.append(f'<text x="13" y="{y}" font-size="3.7" font-weight="600">{title}</text>')
 for j in range(4):
  path='M'+'L'.join(f'{x-xmid+36+46*j:.4f} {b-v[1]+y+5:.4f}' for x,b in p)+'Z'
  sheet.append(f'<path d="{path}" stroke="#15232f" stroke-width="0.16" fill="none"/>')
sheet.extend(['<path d="M13 120H197" stroke="#536572" stroke-width=".23"/>',
'<text x="13" y="130" font-size="3.6">按实际大小打印，关闭缩放。先测右侧校准线，再沿轮廓中心裁切。</text>',
'<path d="M145 126v5m0 -2.5 h50m0 -2.5v5" fill="none" stroke="#15232f" stroke-width=".2"/>',
'<text x="170" y="137" text-anchor="middle" font-size="3.6">50 mm</text></g></svg>'])
(out/'Pads-1to1.svg').write_text('\n'.join(sheet),encoding='utf8')

data=[]
def add(m,g,c):
 v,f=facets(m)
 v=np.round(v*100).astype('<i2')
 data.append([g,c,base64.b64encode(v.tobytes()).decode(),base64.b64encode(f.astype('<u2').tobytes()).decode()])
for i in [0,2,3,21,26,36,38,78,85,86,75]:
 m=rest[i]
 if i==78:m=box(-103,103,-51,66,-51,-47.24)
 if i in [26,85,86]:continue
 add(m.as_original().simplify(.18),'body', {0:1,2:5,3:3,26:1,38:0,36:2,21:2,75:1,78:1}[i])
for n,m,c,l in panels[16]:
 if l==4 or l==3:continue
 add(m.as_original().simplify(.14),'body',{15:1,4:3,17:2,18:6,19:7,20:5,16:3}.get(c,5))
add(box(-93.5,93.5,-39,39,36.63,53.34),'body',1)
for m,g,ca in [(heel,'heel',3),(shaft,'bolt',12),(nut,'nut',12),(shims,'shim',5),(long,'L',6),(short,'S',7),(lp,'L',3),(sp,'S',3)]:
 add(m,g,ca)
add(tray.as_original().simplify(.04),'tray',0)
add((tray^box(34,94,-75,-45.4,-32,92)).translate((-65,55+off,19.5)),'skinslice',0)
(wd/'F9-data.txt').write_text(json.dumps(data,separators=(',',':')))
