"""Astra FullFrame. Source and STL axes in mm, glTF meshes in metres, identity transforms."""
from Source.Rear.meshio80 import *
import csv,sys,os,gzip,base64
import dual_locate, fanpass, front, flatbase, magnetic as rear
HOME=Path(__file__).resolve().parent
os.chdir(HOME)
S=Path('Source')
C=Path('Checks')
BASE=S/'WireFit/Twin80-IntegratedRear.glb'
I=S/'Inputs'
P=Path('Parts/Drawer')
outlets=['Desktop','Duct-75','Duct-80','Duct-100','Duct-125']
feet=json.loads((S/'Pads/node-map.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
def same(a,b):return a[:3]==b[:3] and all(np.array_equal(a[k],b[k]) for k in (3,4))
def diff(a,b):
    assert len(a)==len(b)
    return [i for i,(x,y) in enumerate(zip(a,b)) if not same(x,y)]
def csvout(path,headers,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as file:
        wr=csv.writer(file)
        wr.writerow(headers)
        wr.writerows(rows)
def readcsv(path):return list(csv.DictReader(path.open(encoding='utf-8-sig')))
# One compact cover and five exhaust configurations.
def originals():
    inp=json.loads((I/'CleanFront.json').read_text())
    common=read_glb(I/'CleanFront.glb')
    assert sha(I/'CleanFront.glb')==inp['Desktop-A.glb'] and len(common)==148
    v=read_glb(I/'Variants.glb')
    assert len(v)==4
    for j,label in enumerate(outlets):
        f=f'{label}-A.glb'
        unit=common.copy()
        if j:unit[147]=v[j-1]
        assert hashlib.sha256(encode_original(unit)).hexdigest()==inp[f],f
        yield f,unit
PALETTE=[(r['色号'],r['名称'],r['近似sRGB'][1:]) for r in readcsv(Path('Palette.csv'))]
INK={n:c for n,_,c in PALETTE}
assert len(INK)==17
COLOR_PARTS={'upper':[61,63,99],'lower':[25,62,64,*range(83,91)],'trim':[0,1,7,100,147],'knob':[134]}
DEFAULTS=dict(upper='30106',lower='30108',trim='30105',knob='red')
KNOBS=[(r['选项'],r['颜色'],r['近似sRGB'][1:],int(r['高度mm'])) for r in readcsv(Path('Knobs.csv'))]
assert len(KNOBS)==6 and [k[3] for k in KNOBS]==[16,16,16,16,15,15]
INK.update({k:c for k,n,c,h in KNOBS})
FINISH={i:INK[DEFAULTS[k]] for k,g in COLOR_PARTS.items() for i in g}
FINISH.update({135:INK['30106'],141:INK['30106']})
MASK=INK['30105']
def mask(n):
    assert n[0] in ('顶面阻焊','背面阻焊')
    return tint(n,MASK)
def tint(n,color):
    name,extras,material,v,f=n
    pbr=material['pbrMetallicRoughness']
    c=[(int(color[k:k+2],16)/255)**2.2 for k in (0,2,4)]
    return (name,{**extras,'c':color},{**material,'pbrMetallicRoughness':{**pbr,'baseColorFactor':c+[1.]}},v,f)

def encode_original(unit):
    payload=write_glb(unit)
    size=struct.unpack_from('<I',payload,12)[0]
    tail=payload[20+size:]
    raw=payload[20:20+size].rstrip(b' ').replace(b'Twin80 / Astra FullFrame',b'Twin80 / Astra full assembly')
    raw+=b' '*(-len(raw)%4)
    return struct.pack('<4sIIII',b'glTF',2,20+len(raw)+len(tail),len(raw),0x4e4f534a)+raw+tail
def box(x,X,y,Y,z,Z):
    return M.cube((X-x,Y-y,Z-z)).translate((x,y,z))
def slab(section,lo,hi):return section.extrude(hi-lo).translate((0,0,lo))
def entry(n,m,name):
    q=m.to_mesh()
    return (name,*n[1:3],(q.vert_properties[:,:3]*.001).astype('<f4'),q.tri_verts.astype('<u4'))
# Dimensions in mm. The frame and pleat nodes are read-only on every path.
SIDE=5.50
BOTTOM=5.70
FOAM=.70
WALL=100+FOAM
BED=-42.25-FOAM
DECK=BED-1.35
CROWN=47.75+FOAM
RIGHT=102.05
TOP=46.75
BASE_Y=-42.25
Z0,Z1=33.5,55.5
PLAY=0.
LIP=1.00
RISE=1.25
A,B=Z0-RISE,Z1+RISE
CHANGED=[0,7,19,20,21,22,61,62,63,64,65,*range(67,75),*range(83,91),1,99,100,25,26,8,13,18]
HARDWARE=[210,211,212]
def ids(label):
    return [i for i in range(148) if i not in (5,6,23,27,29,143,146,66,75,76,77,78,79,80,81,82) and (i!=144 or not label.startswith('Desktop'))]+HARDWARE+[213]
def byid(label):
    raw=read_glb(Path('GLB')/label)
    assert len(raw)==len(ids(label))
    return dict(zip(ids(label),raw))

def rr(x,y,X,Y,r,n=16):
    return CS([np.array([(u+r*math.cos(t),v+r*math.sin(t))
               for u,v,a in [(X-r,y+r,-90),(X-r,Y-r,0),(x+r,Y-r,90),(x+r,y+r,180)]
               for t in np.radians(np.linspace(a,a+90,n+1))])])
def lip_section():
    # A zero-radius inner window would still leave the full frame corners
    # covered. R0.18 softens the two lower internal corners.
    return quad(-103,DECK,RIGHT,42.75)-rr(-100+SIDE,BASE_Y+BOTTOM,100-SIDE,50,.18,8)
def channel():
    z=Z0-PLAY-LIP;Z=Z1+PLAY+LIP
    profile=lip_section()
    # Rounded seat follows the lower two corners of the installed foam.
    pocket=rr(-WALL,BED,WALL,60.,5+FOAM,12)
    sides=slab(quad(-103,DECK,RIGHT,42.75)-pocket,z,Z)
    guard=slab(profile,Z1+PLAY,Z)+slab(profile,z,Z0-PLAY)
    # Carry the left/right lips to the entry chamfer, open across the full window.
    for za,zb in [(z,Z0),(Z1,Z)]:
        for xa,xb in [(-103,-100+SIDE),(100-SIDE,RIGHT)]:
            guard+=box(xa,xb,42.75,45.5,za,zb)
    flare=M.hull_points([(x,y,44.5+j*w) for y,w in [(44.75,11),(45.5,11.25),(46.,11.25)] for x in (-100.71,100.71) for j in (-1,1)])
    guard-=flare
    ears=box(-103,-WALL,42.5,TOP,33.7,55.3)+box(WALL,RIGHT,42.5,TOP,33.7,55.3)
    lead=M.hull_points([(i*x,y,44.5+j*11) for y,x in [(44.75,WALL),(TOP,WALL+.40)] for i in (-1,1) for j in (-1,1)])
    return ((sides+guard+ears)-lead).as_original().simplify(.00001)
# (Y,Z) on the two diagonal pairs. Both new pockets are 2.00 deep.
PAIRS=[(-32.825,60.75),(37.175,28.25)]
def reseat(m,drawer_side):
    face=float(np.float32(106.10)) if drawer_side else 105.25
    angle=90 if drawer_side else -90
    # Refill only the old 5.24 diameter pockets, from the original flat faces.
    fill=cyl(0,0,2.65,0,1.62 if drawer_side else 2.27).rotate((0,angle,0))
    cut=rear.pocket(2.00).rotate((0,angle,0))
    out=m
    for y,z in PAIRS:
        if drawer_side or m.bounding_box()[1]<y<m.bounding_box()[4]:
            pos=(face,y,z)
            out=(out+fill.translate(pos))-cut.translate(pos)
    out=out.as_original().simplify(.00001)
    assert out.volume()>0
    return out
# Shared AX-001, end cap remains on its original gasket land.
RX=108.50
def ring_bore():
    return (cyl(RX,15,1.85,23,33.70)+cyl(RX,15,1.74,33.6,36.35)
            +M.cylinder(.35,1.74,1.85,96).translate((RX,15,36.0))
            +cyl(RX,15,1.85,36.35,66))
def close_old_drill():
    # Stop at the actual floating-point ear faces. Preserve the free space between them.
    f=lambda z:float(np.float32(z))
    return cyl(107.7,15,1.25,34,f(36.35))+cyl(107.7,15,1.25,f(52.65),f(64.45))
def handle(m):
    # Retain the pull loop, rebuild only the journal inside the end-cap envelope.
    a,b=m.bounding_box()[2::3]
    boss=cyl(RX,15,2.86,a,b)^box(105,110.99,11,19,36,53)
    return ((m+boss)-cyl(RX,15,1.90,36,53)).as_original().simplify(.00001)
def drawer():
    cap=stl_check(I/'CleanFront-drawer.stl')[0]^box(100.8,115,-55,55,12,75)
    cap=(reseat(cap,True)+close_old_drill())-ring_bore()
    # Clear the complete gasket land. Keep four axial stops at the internal end.
    for y in (-42.,46.35):
        for z in (28.25,60.75):
            cap-=box(105.1,float(np.float32(106.1)),y-2.1,y+2.1,z-2.1,z+2.1)
    # Open a 202.20 mm funnel through the back of the original handle boss too.
    cap-=box(100.6,101.10,44.74,48.1,33.49,55.51)
    tray=cap+channel()
    for y in (-30.,30.):
        for z in (39.5,50.):
            tray+=box(-103.35,-102.9,y-1.75,y+1.75,z-1.75,z+1.75)
    return tray.as_original().simplify(.00001)
def port():
    # Cross section in Z,Y, reversed on extrusion to give a +X-facing seal.
    return rr(24.55,-46.,64.45,50.35,3.,8)-rr(31.85,-44.80,57.15,49.30,.40)
def duct(m,front):
    # Reface to the same plane as the slipped-on packing. Broaden the lower
    # seal land under the pre-existing pad, with a ramp back to the old lumen.
    trim=box(-110,110,-55,70,55.,B) if front else box(-110,110,-55,70,A,34.)
    z=B if front else A
    dz=1 if front else -1
    land=M.hull_points([(i*x,y,z+dz*a) for a,h in [(0,-38.20),(.65,-38.20),(3.0,-40.45)] for y,x in [(-41.4,93.25),(h,95.8)] for i in (-1,1)])
    return ((m-trim)+land).as_original().simplify(.00001)
def design(old):
    q=drawer()
    # Only the right-hand slot throat and the local side ribs need machining.
    relief=box(100.45,105.27,-44.65,49.15,31.95,57.05)+box(-103.35,-100.45,-21.05,21.05,55.0,56.85)
    items={0:duct(cad(old[0]),True),7:duct(cad(old[7]),False)}
    for i in range(19,23):
        items[i]=cad(old[i]).translate((.50 if i<21 else .15,0,0))
    for i in (61,62):items[i]=(reseat(cad(old[i]),False)-relief).as_original().simplify(.00001)
    rail=cad(old[23])
    items[61]=(items[61]+rail+box(-103.8,103.8,51.9,52.8,33.5,55.5)).as_original().simplify(.00001)
    # Full 91.40 height, plus a shallow compression ramp at the side entry.
    items[62]-=box(-103.81,103.81,-44.60,-43.,33.49,55.51)
    entry_cut=slab(CS([np.array([[-103.81,47.95],[104.,47.95],[104.,49.15],
                   [103.8,49.15],[100.75,CROWN],[-103.81,CROWN]])]),33.49,55.51)
    items[61]-=entry_cut
    for i,y,Y in [(63,0,58),(64,-58,0)]:
        items[i]=(q^box(-120,120,y,Y,20,70)).as_original().simplify(1e-5)
    items[65]=slab(port(),-106.10,-105.25).rotate((0,-90,0))
    items[25]=handle(cad(old[25]))
    items[26]=flatbase.pivot()[0].rotate((0,90,0)).translate((RX,15,44.5))
    assert list(items)==CHANGED[:11]+[25,26]
    # The upper colour partition has two posts. They join through the solid base.
    assert len(q.decompose())==1
    for i,m in items.items():
        parts=m.decompose()
        assert len(parts)==(2 if i==63 else 1) and all(p.volume()>0 for p in parts),(i,m.status(),len(parts))
    assert all(abs((post^items[64]).volume())<.001 and len((post+items[64]).decompose())==1 for post in items[63].decompose())
    return q,items
def save_cut(c,path,code,h):
    if code.startswith('EVA-6'):c=c.mirror((1,0))
    points=c.simplify(.00001).to_polygons()
    assert len(points) in (1,2,6)
    x,y,X,Y=c.bounds()
    paths=['M'+'L'.join('%.5f,%.5f'%(104+u-(X+x)/2,5+Y-v) for u,v in loop)+'Z' for loop in points]
    path.write_text(f'''<svg width="208mm" height="116mm" viewBox="0 0 208 116" xmlns="http://www.w3.org/2000/svg"><title>{code} / 1:1 mm</title>
<path id="cut" stroke-width="0.08" fill="none" stroke="#132b34" d="{' '.join(paths)}"/>
<g fill="#20776b" font-size="3" font-family="sans-serif"><text x="6" y="109">{code}  /  TOP ↑  /  {h}  /  1:1 mm</text><text x="154" y="109" text-anchor="middle">100 mm</text><path stroke="#20776b" fill="none" stroke-width="0.15" d="M104 109v3m0 -1.5h100m0 -1.5v3"/></g></svg>''')
STLS={1:'Inlet/COB-Channel.stl',0:'Inlet/Inlet-D.stl',7:'Parts/Drawer/Chamber-U.stl',61:'Parts/Rear/01-upper.stl',62:'Parts/Rear/01-lower.stl'}
def export():
    assert __debug__
    assemblies=list(originals());old=assemblies[0][1]
    assert len(assemblies)==5 and front.nose(old)==[(1,'灯槽'),(2,'扩散罩'),(24,'COB 100 mm')]
    tray,items=design(old)
    save_cut(port(),P/'Port-Full-EVA.svg','EVA-FULL x 1','+X / FRONT LEFT')
    save_cut(rear.A10,Path('Parts/Rear/A10.svg'),'A10 x 1','Duct only')
    sample=tray^box(-104,-62,-45,-5,31,58)
    top=tray^box(-104,-97,24,49,31,58)
    test=cad(old[3])^box(-105,-66,-45,-6,31,57)
    additions=flatbase.revise(items,old)
    for i,lo,hi in [(61,0,68),(62,-56,0)]:
        filler=slab(rear.G,-51,-50.1)^box(-103,103,lo,hi,-52,-49)
        items[i]=(items[i]+filler).as_original().simplify(.00001)
        assert len(items[i].decompose())==1
    items[61]=fanpass.revise(items[61],rr)
    items.update(dual_locate.transform(items))
    import cob
    cob.revise(items,cad(old[1]),box,rr,slab)
    import edge_rim, edge_shell, edge_cover
    items[0]=edge_rim.apply(items[0])
    for i in (61,62):items[i]=edge_shell.apply(items[i])
    items[99]=edge_cover.apply(cad(old[99]))
    import lid_mount,screw_mount,panel_mount
    items[61]=panel_mount.revise_upper(items[61])
    items[99],items[100]=panel_mount.apply(items[99],cad(old[100]))
    items[61],items[99],fixed,moving=lid_mount.apply(items[61],items[99])
    items[99]=lid_mount.level_lid(items[99])
    items[61],items[62],screws=screw_mount.apply(items[61],items[62])
    import lower_locate
    lower_locate.apply(items)
    import beam
    beam.apply(items)
    import fan_mount
    fan_mount.apply(items,cad(old[8]))
    for i in (61,62):items[i]=rear.renew_shell(items[i],i==61)
    prints={Path(v):items[i] for i,v in STLS.items()}
    prints[Path('Parts/Samples/Pilot.stl')]=fan_mount.coupon()
    prints[Path('Parts/Samples/Fan-seat.stl')]=max((items[7]^box(74,86,29.75,41.75,-1,14)).decompose(),key=lambda s:s.volume())
    prints[Path('Parts/Samples/Ring-seat.stl')]=tray^box(102,112,9,21,23,36.35)
    prints[Path('Parts/Control/A-Trial.stl')]=items[99]
    prints[Path('Parts/Control/Lid-Print.stl')]=lid_mount.print_pose(items[99])
    prints[Path('Parts/Control/Trim-Snap.stl')]=items[100]
    # Partial prints preserve the mating surfaces and assembly axes.
    for label,region,pair in [
        ('Lid',box(82,112,42,68,-1,16),(61,99)),
        ('Screw',box(92,111,-56,18.1,77,91),(61,62))]:
        for idx in pair:
            prints[Path(f'Parts/Samples/{label}-{idx}.stl')]=items[idx]^region
    prints[Path('Parts/Samples/Trim-seat.stl')]=items[99]^box(-62,62,54,93,76,111)
    prints[Path('Parts/Samples/FanPass.stl')]=items[61]^box(4,28,41,44.5,-40,-10)
    for idx,label in [(0,'inlet'),(1,'lamp'),(61,'upper')]:
        prints[Path('Parts/Samples/COB-'+label+'.stl')]=items[idx]^box(46,63,34,57,83,124)
    region=box(80,104,20,43,-60,-46)
    prints[Path('Parts/Samples/01-upper-sample.stl')]=(items[61]^region).simplify(.00001)
    screen=rear.flange(0).simplify(.00001)
    prints[Path("Parts/Rear/02-screen.stl")]=screen
    prints[Path("Parts/Samples/02-screen-sample.stl")]=(screen^region).simplify(.00001)
    bodies={d:rear.hood(d).simplify(.00001) for d in rear.SIZES}
    for d,obj in bodies.items():prints[Path(f'Parts/Rear/03-duct-{d}.stl')]=obj
    prints[Path('Parts/Samples/03-duct-sample.stl')]=(rear.flange(80)^region).simplify(.00001)
    save_cut(rear.A10^quad(80,20,104,43),Path('Parts/Samples/A10-sample.svg'),'A10 test','Upper corner')
    prints.update({P/'DRW-001J.stl':tray,P/'Corner-sample.stl':sample,P/'Top-sample.stl':top,P/'Hard-R5-gauge.stl':test})
    prints.update({Path(k):v for k,v in additions.items()})
    prints[Path('Parts/Base/Front-seat-sample.stl')]=flatbase.finish(items[62]^box(-92,-32,-66,-48,61,100))
    for path,obj in prints.items():
        save_stl(obj,path)
        print(path,stl_check(path)[1:])
    updates={i:entry(old[i],items[i],old[i][0]) for i in CHANGED}
    updates[7]=('负压腔 · 一体双喇叭口',*updates[7][1:])
    for i,title in [(8,'风扇 M3 平垫圈 Ø3.2 × Ø7 × 0.5'),(13,'左风扇内六角盘头自攻 Ø3 × 50'),(18,'右风扇内六角盘头自攻 Ø3 × 50')]:
        n=tint(updates[i],'B0B8BE' if i==8 else '77848F')
        updates[i]=(title,dict(n[1],g='fanWasher' if i==8 else 'fans',pieces=8 if i==8 else 4),*n[2:])
    updates[26]=('拉环贯穿销 Ø3.50 × 40',*updates[26][1:])
    updates[61]=('上壳 · 加厚自攻柱与前后双定位',*updates[61][1:])
    updates[99]=('磁吸顶盖 · 一体后横梁 · 五处共面 · 58.26 mm',*updates[99][1:])
    updates[100]=('独立饰板 · 上下对称直压双扣',*updates[100][1:])
    for i,m,name,grp,c in [
        (210,fixed,'上壳磁铁 Ø5 × 2 · N 向上','topFixed','B79A60'),
        (211,moving,'盖内磁铁 Ø5 × 2 · S 向下','topMoving','B79A60'),
        (212,screws,'合壳内六角盘头自攻 Ø3 × 30','caseBolt','939FAA')]:
        n=tint(entry(old[57],m,name),c)
        updates[i]=(name,dict(n[1],g=grp,pieces=4),*n[2:])
    # One continuous four-side strip, shown installed. No material on either face.
    frame=max(cad(old[3]).slice(44.5).simplify(.001).to_polygons(),key=lambda t:np.ptp(t[:,0]))
    seal=slab(rr(-WALL,BED,WALL,CROWN,5+FOAM,12)-CS([frame]),34.5,54.5)
    assert len(seal.decompose())==1
    part=tint(entry(old[65],seal,'滤芯四侧海绵 · 1.00 压至 0.70 mm'),'333D43')
    updates[213]=(part[0],dict(part[1],g='filterFoam',pieces=1),*part[2:])
    flatbase.appearance(updates)
    for i,c in FINISH.items():
        if i!=147:updates[i]=tint(updates.get(i,old[i]),c)
    for i in (52,56):updates[i]=mask(old[i])
    for i in range(67,71):
        n=updates[i]; toe=old[i+24]
        updates[i]=(n[0],{**n[1],'c':toe[1]['c']},toe[2],*n[3:])
    import onepad
    onepad.cut()
    seal=entry(old[144],slab(rear.A10,-51.8,-51),'外排罩内嵌 EVA · 完整覆盖八处磁铁')
    seal=(seal[0],{**seal[1],'g':'ductSeal'},*seal[2:])
    mag=rear.duct_magnets()
    duct={144:seal,145:entry(old[145],mag,'外排罩 Ø5×2 · 磁面下沉 0.90')}
    patch=P/'EVAOnly-replacement.glb'
    patch.write_bytes(write_glb(list(updates.values())))
    assert not diff(read_glb(patch),list(updates.values()))
    records=[];mapping={};oem=[]
    for filename,original in assemblies:
        path=Path('GLB')/filename
        keys=ids(filename)
        chosen=updates.copy()
        if filename.startswith('Duct'):
            d=int(filename.split('-')[1])
            chosen.update(duct)
            chosen[147]=entry(original[147],bodies[d],f'内嵌整圈 EVA 外排罩 Ø{d} · 上仰 12°')
        else:chosen[147]=entry(original[147],screen,original[147][0])
        chosen[147]=tint(chosen.get(147,original[147]),FINISH[147])
        out=[chosen[i] if i in chosen else original[i] for i in keys]
        path.write_bytes(write_glb(out))
        reread=read_glb(path)
        assert not diff(out,reread) and all(same(original[i],out[j]) for j,i in enumerate(keys) if i<148 and i not in chosen)
        assert len(out)==(135 if filename.startswith('Desktop') else 136)
        assert all(np.isfinite(n[3]).all() and n[4].max()<len(n[3]) for n in reread)
        assert np.allclose(bounds(out),bounds(original)) and np.isclose(np.ptp(np.vstack([n[3] for n in out])[:,0]),.222)
        mapping[filename]=sha(path)
        for pos,(i,n) in enumerate(zip(keys,reread)):
            records.append([filename,pos,i,i if i<148 else '',list(updates).index(i) if i in updates else '',n[1]['g'],n[0],n[1]['c'],len(n[4]),*bounds([n]),digest(n[3]),digest(n[4])])
            if i in (3,4):
                assert same(original[i],n)
                oem.append([filename,i,n[0],digest(original[i][3]),digest(n[3]),digest(original[i][4]),digest(n[4]),same(original[i],n)])
        print(filename,len(out),sha(path))
    csvout(C/'Nodes.csv','GLB index0 design_id CleanFront_index0 patch_index0 group name color triangles xmin ymin zmin xmax ymax zmax position_sha256 indices_sha256'.split(),records)
    csvout(C/'Cartridge.csv','GLB node name source_pos_sha256 pos_sha256 source_idx_sha256 idx_sha256 entire_node_identical'.split(),oem)
    (P/'nodes.json').write_text(json.dumps(dict(source='Twin80-Astra-CleanFront, 222 mm',source_sha256=json.loads((I/'CleanFront.json').read_text()),index0_to_design_id={f:ids(f) for f in mapping},assembly_sha256=mapping,units='m',index_base=0,transform='identity',removed_ids=[5,6,23,27,29,66,143,146,*range(75,83)],patch_scope='Common geometry only. Use complete duct GLBs for nodes 144 to 147.',patch=patch.name,patch_sha256=sha(patch),replace=[dict(source=i if i<148 else None,design_id=i,patch=j,group=n[1]['g'],name=n[0]) for j,(i,n) in enumerate(updates.items())]),ensure_ascii=False,indent=2))
for f in feet['feet']:
    if 71<=f['new']<=74:
        f.update(driver='fixed',sign_about_X=0,group='footpin',name=f['corner']+' · 纯圆柱销')
    if 75<=f['new']<=82:f.clear()
def preview(baseline=False):
    from palette_page import write_palette
    write_palette(PALETTE,DEFAULTS,KNOBS)
    # One real mesh per unique part. Rear modules are mutually exclusive.
    base=byid('Desktop-A.glb')
    cache=[(i,'default',p) for i,p in base.items()]
    for i in (144,145):cache.append((i,'duct',byid('Duct-75-A.glb')[i]))
    for n in [75,80,100,125]:
        cache.append((147,str(n),byid(f'Duct-{n}-A.glb')[147]))
    depths={d:float(bounds(read_glb(Path('GLB')/(name+'-A.glb')))[5]-bounds(read_glb(Path('GLB')/(name+'-A.glb')))[2]) for d,name in zip((0,75,80,100,125),outlets)}
    assert len(cache)==141 and [(i,n[0]) for i,t,n in cache if n[1]['g']=='nose']==[(1,'灯槽'),(2,'扩散罩'),(24,'COB 100 mm')]
    # Preview-only cable envelopes. Keep the production GLBs identical outside the shell.
    import harness
    for i,one in enumerate([True,False]):
        for j,obj in enumerate([harness.route(one)[0],harness.plug(one)]):
            n=entry(base[61],obj,('排线' if not j else '插头')+f' FAN{i+1} · 假设包络')
            cache.append((150+i*2+j,'illustration',(n[0],dict(g='illustration',c=['D77525','15998D'][i]),*n[2:])))
    import cob
    for j,sign in enumerate([-1,1]):
        n=entry(base[61],cob.wire(cob.route(sign)),'H4 引线示意 '+str(j+1))
        cache.append((154+j,'cob',(n[0],dict(g='cobWire',c=['E75821','136BB6'][j]),*n[2:])))
    # Sectioned presentation of the real production geometry and a cropped cable.
    for j,(idx,color) in enumerate([(0,'377D81'),(1,'D6A654'),(2,'CCDCE3'),(61,'97A7B6'),(155,'136BB6')]):
        m=cad(base[idx]) if idx<150 else cob.wire(cob.route(1))
        clip=box(49 if idx>=150 else 56.6,65,33,61.4,81,125)
        n=entry(base[61],m^clip,'灯带剖面 '+str(idx))
        cache.append((160+j,'section',(n[0],dict(g='cobSection',c=color),*n[2:])))
    # The single-corner view uses the exported rear-left sample, integral lands and integral flexures.
    def detail(i,m,name,color):
        n=entry(base[62],m,name)
        cache.append((i,'pivot',(name,dict(g='pivotDetail',c=color),*n[2:])))
    detail(180,stl_check(Path('Parts/Base/Hinge-sample.stl'))[0],'左后轴座 · 局部',FINISH[62])
    detail(187,flatbase.place(flatbase.ax(20,76,1.25),0),'退销顶杆示意','ED8A25')
    Path('Parts/Base/Corner.glb').write_bytes(write_glb([n for i,t,n in cache if i in [67,71,83,87,91,95] or i==180]))
    for k,n in enumerate(read_glb(I/'Unrounded.glb')):
        cache.append((190+k,'prior',n))
    # Cropped sections are for the viewer only, with untouched assembly coordinates.
    def section(idx,grp,region,components):
        for j,(part,color) in enumerate(components):
            m=cad(base[part])^region
            assert m.volume()>.01,(part,grp)
            if grp=='fanSlice' and part==7:
                # Isolate the tapped boss from an unrelated sliver of the chamber wall.
                m=max(m.decompose(),key=lambda a:a.volume())-cad(base[18])
            if grp=='boltSlice' and part==61:
                m-=cad(base[212])  # show the occupied tooth volume after tapping
            name=base[part][0]+' · 剖面'
            n=entry(base[part],m,name)
            cache.append((idx+j,grp,(name,dict(g=grp,c=color),*n[2:])))
    section(220,'capSlice',box(82,99,52,69,79,87),[(61,'557084'),(99,'D8DDDC'),(210,'038F88'),(211,'E69732')])
    section(224,'boltSlice',box(86,111,-56,19,-32,-22),[(61,'C6D6DC'),(62,'607B8E'),(212,'008478')])
    section(236,'frontFoot',box(78,96,-56,-35,59,67.5),[(0,'E38C30'),(62,'526D7C')])
    section(238,'rearFoot',box(78,96,-56,-35,13,21.5),[(7,'E38C30'),(62,'526D7C')])
    section(240,'fanSlice',box(72,79.75,28,42,-44,15),[(7,'607B8E'),(14,'373F49'),(17,'CCD8DA'),(8,'EDA639'),(18,'008478')])
    section(234,'ribDetail',box(84,111,-55,19,-34,-10),[(61,'DFE1DF'),(62,'8496A1')])
    import panel_mount
    section(228,'snapSlice',panel_mount.world(box(-7,-1.5,-18,16,-21,4)),[(99,'B4C3CF'),(100,'008479')])
    # Inspection geometry only. Cut the end cap and ring on the Z pivot axis.
    section(230,'plugSlice',box(104,RX,5,24,22,66),[(63,'A8B6C2'),(25,'45637C')])
    end=box(104,112,-54,54,23,66)-box(RX,113,12.5,17.5,53,66)-box(RX,113,12.5,17.5,23,36)
    section(232,'plugSite',end,[(63,'B7C5CF'),(64,'93A9BB')])
    raw=bytearray()
    meta=[]
    for i,t,(name,extras,mat,v,f) in cache:
        meta.append([i,t,name,extras['g'],extras['c'],v.size,f.size])
        raw.extend((v*1000).astype('<f4').tobytes())
        raw.extend(f.tobytes())
    renderer=(S/'Rear/renderer.js').read_text()
    renderer=renderer.replace("if(finish==5)", """if(finish==19 && localP.z < -47.001 && localP.y>64.999 && abs(localP.x)<92.201){
   col=vec3(.0,.68,.6)*(.62+.46*key+.17*bounce);
 }
 if ((finish==17||finish==18)&&localP.y< -41.){
   float r=length(vec2(abs(localP.x)-87.,abs(localP.z-44.5)-23.));
   if(finish==17 && r<5.55 && localP.y> -49.55)col=vec3(.02,.68,.60)*(.54+.52*key+.18*bounce);
   if(finish==18 && r<3.81)col=vec3(1.,.53,.085)*(.54+.52*key+.18*bounce);
 }
 if ((finish==10||finish==11)&&localP.y>49.){
   float r=length(vec2(abs(localP.x)-87.,abs(localP.z-44.5)-23.));
   if(finish==10 && r<5.45)col=vec3(.02,.68,.60)*(.54+.52*key+.18*bounce);
   if(finish==11 && r<3.2)col=vec3(1.,.53,.085)*(.54+.52*key+.18*bounce);
 }
 if(finish==9 && abs(localP.x-16.)<7.41 && abs(localP.z+25.35)<10.91 && localP.y>42.001 && localP.y<44.499){
   col=vec3(.02,.68,.60)*(.54+.52*key+.18*bounce);
 }
 if(finish==6){
   // Recess shading only, using each pleat's actual depth and side.
   float d=abs(localP.z-45.01)/8.39;
   col*=.46+.78*pow(d,3.);
   col+=vec3(.05)*pow(d,6.);
 }
 if(finish==8 && localP.x<=100.81 && abs(localP.z-44.5)>=10.999 && localP.y<=46.751) {
   col=vec3(1.,.467,.06)*(.71+.37*key+.21*bounce);
 }
 if(finish==16){
   // Same inspection light and material on both meshes.
   float keyEdge=max(dot(n,normalize(vec3(-.8,.6,.55))),0.);
   float stripe=pow(max(0.,dot(n,normalize(vec3(.17,.05,1.)))),30.);
   col=color.rgb*(.56+.66*keyEdge+.14*bounce)+vec3(.026+.22*stripe+.11*rim);
 }
 if(finish==14 || finish==15){
    float sideDist=finish==14?localP.x+51.:-56.-localP.x;
    if(sideDist>=-.53 && sideDist<=1.301 && localP.y>=-53.201 && localP.z>=-21.701 && localP.z<=-9.20)
       col=vec3(.969,.329,.071)*(.65+.42*key+.12*bounce);
 }
 if(finish==13){
   float axial=abs(localP.x+65.);
   float radius=length(localP.yz-vec2(-57.05,-19.5));
   if(radius>=1.993 && radius<2.805 && ((axial>9.075 && axial<9.30)||(axial>13.70 && axial<13.925)))
    col=vec3(.0,.74,.63)*(.58+.50*key+.16*bounce);
 }
 if(finish==12 && abs(localP.x-55.8)<3.05 && localP.z>91.76 && localP.z<114.9 && localP.y>43.6){col=vec3(.0,.75,.63)*(.6+.5*key+.15*bounce);}
 if(finish==7){
   col*=.80+.20*smoothstep(55.,105.,localP.z);
 }
 if(finish==5)""").replace("gl.uniform1i(u.finish,","gl.uniform1i(u.finish,focus==='mountBeam'&&p.i===99?19:edgeFocus[focus]?16:focus==='flexLong'?14:focus==='flexShort'?15:p.i===180?13:focus==='cobWide'&&p.i===0?12:focus==='lowerPins'?(p.i===62?17:18):mode==='locate'?(p.i===61?10:11):p.i===61&&(focus==='fanPass'||focus==='fanWide')?9:p.g==='tray'&&mode==='filter'&&highlight?8:p.i===4?6:p.i===0?7:")
    html=Path('viewer.template.html').read_text()
    js=(Path('viewer.js').read_text()+Path('lite.js').read_text()).replace('__KNOBS__',json.dumps(KNOBS,ensure_ascii=False)).replace('__PALETTE__',json.dumps(PALETTE,ensure_ascii=False)).replace('__COLOR_PARTS__',json.dumps(COLOR_PARTS)).replace('__DEFAULTS__',json.dumps(DEFAULTS)).replace('__DEPTH__',json.dumps(depths)).replace('__FEET__',json.dumps(feet['feet'],ensure_ascii=False))
    for k,v in [('__META__',json.dumps(meta,ensure_ascii=False)),('__RENDER__',renderer),('__VIEWER__',js),('__RAW__',base64.b64encode(gzip.compress(raw,mtime=0)).decode())]:
        html=html.replace(k,v)
    Path('Twin80-Flex.html').write_text(html)
    Path('Preview.html').write_text(html)
    Path('Twin80-Options.html').write_text(html)
    for page,scene in [('RingPin','plugFit'),('RingPlug','plugFit'),('ThreeSides','slotClip'),('OpenTray','emptyClip')]:
        Path(page+'.html').write_text(html.replace("location.hash==='#base'?'leg':'home'",repr(scene)))
    Path('Duct-EVA.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'gasket'"))
    Path('Locate.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'locate'"))
    Path('FanRight.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'fanPass'"))
    Path('FanPass.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'fanPass'"))
    Path('Right.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'cobWide'"))
    Path('Shoulder.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'land'"))
    Path('Flexure.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'flexLong'"))
    for page,scene in [('FanMount','mountFan'),('FanSection','mountFanCut'),('Mounts','mountLid'),('Fasteners','mountBoltCut'),('Ribs','mountRib'),('RearBeam','mountBeam'),('LowerPins','lowerPins'),('LowerInlet','lowerInlet'),('LowerChamber','lowerChamber'),('Trim','mountTrim'),('PushFit','mountTrim'),('Snap','mountSnap')]:
        Path(page+'.html').write_text(html.replace("location.hash==='#base'?'leg':'home'",repr(scene)))
    Path('Edges.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'edgeRim'"))
    Path('Hinge.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'hinge'"))
    Path('COB.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'cob'"))
    Path('Pads.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'pads'"))
    Path('Bottom.html').write_text(html.replace("location.hash==='#base'?'leg':'home'","'leg'"))
if __name__=='__main__':
    if '--preview' not in sys.argv:export()
    if '--models' not in sys.argv:preview()