"""Read back real exported assemblies. All tolerances here are numerical, not printing allowances."""
from build import *
import itertools, magnetic
log=[]
def say(s):
    log.append(s)
    print(s,flush=True)
def inter(a,b,tol=.001):
    v=abs((a^b).volume())
    assert v<tol,(v,a.bounding_box(),b.bounding_box())
    return v
def rotate(a,p,theta):
    return a.translate(tuple(-np.array(p))).rotate(theta).translate(p)
def xyz(n):return n[3].astype('float64')*1000
def solid(a,i):return cad(a[i])
def stls():
    rows=[]
    for p in sorted([*Path('Parts').rglob('*.stl'),Path('Inlet/Inlet-D.stl'),Path(STLS[1])]):
        m,v,f,V=stl_check(p)
        rows.append([str(p),v,f,round(V,5),*np.round(m.bounding_box(),4),sha(p)])
    csvout(C/'STL.csv','path vertices triangles signed_mm3 xmin ymin zmin xmax ymax zmax sha256'.split(),rows)
    say(f'{len(rows)} 件 STL 焊接复读均为单一闭合连通体，体积为正。三角面非退化，边反向两面，法线与绕序一致。')
def paired(data,s):
    # Compare each raw STL triangle in assembly coordinates, preserving point order.
    checks=[('Desktop',99,Path('Parts/Control/A-Trial.stl')),('Desktop',100,Path('Parts/Control/Trim-Snap.stl')),('Desktop',1,Path(STLS[1])),('Desktop',0,Path('Inlet/Inlet-D.stl')),('Desktop',7,Path(STLS[7])),
            ('Desktop',61,Path('Parts/Rear/01-upper.stl')),('Desktop',62,Path('Parts/Rear/01-lower.stl')),('Desktop',147,Path('Parts/Rear/02-screen.stl'))]
    checks.extend((f'Duct-{n}',147,Path(f'Parts/Rear/03-duct-{n}.stl')) for n in (75,80,100,125))
    errs=[]
    for k,i,path in checks:
        p=byid(f'{k}-A.glb')[i]
        tri=np.frombuffer(path.read_bytes(),offset=84,dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])['v']
        errs.append(float(np.max(abs(tri-p[3][p[4]]*1000))))
    assert max(errs)<.00004
    say(f'磁吸盖、分体饰板、进风口、负压腔、一体上下壳、蜂窝板及四个外排座 STL 对 GLB 三角面按原顺序比较，最大坐标差 {max(errs):.8f} mm。')
    for tag,obj,file in [('三边卡框',s[63]+s[64],'Drawer/DRW-001J')]:
        raw=stl_check(Path('Parts')/(file+'.stl'))[0]
        sym=abs((obj-raw).volume())+abs((raw-obj).volume())
        assert sym/raw.volume()<.000005
        say(f'{tag}两分色节点合体对单件 STL 双向差总量 {sym:.6f} mm³，占总体积 {sym*100/raw.volume():.6f}%。')
    # The slicer copy is in bed coordinates, the CAD copy stays in assembly mm.
    print_lid=stl_check(Path('Parts/Control/Lid-Print.stl'))[0]
    assert abs(print_lid.bounding_box()[2])<.00001
    lands=print_lid.slice(.001).decompose()
    areas=sorted(p.area() for p in lands)
    assert np.allclose(areas,[19.297]*4+[629.687],atol=.002)
    assert np.allclose(sorted([tuple(q.bounds()) for q in lands]),
                       sorted([(x-1.1,z-4.5,x+1.1,z+4.5) for x in (-97.2,97.2)
                               for z in (-7,-87)]+[(-53.8,-96.484,30,-88.970)]),atol=.001)
    assembly=stl_check(Path('Parts/Control/A-Trial.stl'))[0]
    restored=print_lid.translate((0,0,59.20)).rotate((-90,0,0))
    assert abs((assembly-restored).volume())+abs((restored-assembly).volume())<.01
    say(f'顶盖打印姿态最低 Z=0，四定位片与下扣横梁接床面积 {sum(areas):.3f} mm²。')
    a,b=[stl_check(Path('Parts/Samples')/(f+'-sample.stl'))[0] for f in ['01-upper','02-screen']]
    inter(a,b)
    c=stl_check(Path('Parts/Samples/03-duct-sample.stl'))[0]
    inter(a,c)
    inter(c,slab(magnetic.A10,-51.8,-51))
    say('定位柱与磁槽试片装配无体积干涉。')
    for f in sorted(Path('GLB').glob('*.glb')):
        a=byid(f.name)
        assert all(same(a[i],data[i]) for i in data if i not in [145,146,147])
        assert (144 in a)==f.name.startswith('Duct')
        assert abs(bounds([a[99]])[1]-59.20)<.001 and bounds([a[i] for i in a if 142<=i<=147])[-1]<=-47
    say('桌面一套 135 节点，外排四套各 136 节点。仅外排罩内嵌 A10。')
def static():
    ref=read_glb(BASE)
    contacts={}
    # Compare legacy fastener overlaps to the unmodified shell mesh.
    legacy={(i,j):abs((cad(ref[i])^cad(ref[j])).volume()) for i,j in
            [(k,61) for k in range(57,61)]}
    rows=[]
    for path in sorted(Path('GLB').glob('*.glb')):
        data=byid(path.name)
        boxes={i:bounds([n]) for i,n in data.items()}
        revisions={0,1,3,4,213,7,8,13,18,19,20,21,22,25,26,28,29,61,62,63,64,65,*range(67,99),99,100,*HARDWARE,*range(142,148)}
        solids={i:cad(n) for i,n in data.items() if i not in range(30,57)}
        assert all(m.volume()>0 for m in solids.values())
        pairs=count=pcb=0
        for i,j in itertools.combinations(data,2):
            if i not in revisions and j not in revisions:continue
            pairs+=1
            x,y=boxes[i],boxes[j]
            if (x[3:]<y[:3]).any() or (y[3:]<x[:3]).any():continue
            if i not in solids or j not in solids:
                if i==7 and 30<=j<=56:
                    # PCB surfaces may be flat. Check each expanded component envelope.
                    assert solids[7].min_gap(box(*np.column_stack([y[:3]-.001,y[3:]+.001]).ravel()),10)>.2
                    pcb+=1
                    continue
                if j in HARDWARE:
                    for component in solids[j].decompose():
                        b=np.array(component.bounding_box())
                        assert (b[3:]<x[:3]).any() or (b[:3]>x[3:]).any()
                    pcb+=1
                    continue
                if j==61:
                    # The PCB meshes are surfaces. Bound only added housing material.
                    assert x[2]>-46.7 and x[0]>-90 and x[3]<90
                    pcb+=1
                    continue
                assert j==99 and i in range(30,57)
                v=xyz(data[j])[data[j][4]]
                area=v[(v[:,:,2].min(axis=1)<=x[5])&(v[:,:,2].max(axis=1)>=x[2])]
                assert area[:,:,1].min()>x[4]
                pcb+=1
                continue
            if 83<=i<=90 and j==i+8:
                # Existing bonded end pad, .005 mm3 = <0.00003 mm mean across the patch
                value=inter(solids[i],solids[j],.005)
            elif (i,j) in legacy:
                value=abs((solids[i]^solids[j]).volume())
                assert abs(value-legacy[i,j])<.00001,(i,j,value)
            elif i==7 and j in (13,18):
                import fan_mount
                value=fan_mount.thread_contact(solids[7],solids[j],fan_mount.LEFT if j==13 else fan_mount.RIGHT)
            elif (i,j)==(61,212):
                import screw_mount
                value=screw_mount.check_thread(solids[61],solids[212])
            elif (i,j)==(26,63):
                overlap=solids[i]^solids[j]
                value=abs(overlap.volume())
                assert .232<value<.235,value
                assert abs((overlap-cyl(RX,15,1.752,33.699,36.04)).volume())<.0001
            elif i==62 and 71<=j<=74:
                # Only the fixed inner ear has a deliberately undersize bore.
                overlap=solids[i]^solids[j]
                value=abs(overlap.volume())
                assert .447<value<.452
                assert abs((overlap-flatbase.out(flatbase.ax(-13.701,-9.58,1.752),j-71)).volume())<.00001
            elif i==100 and j in (103,105,114,116,125,127,137,139):
                # Zero-gap legacy control faces. Require no intrusion outside the old panel.
                original=cad(read_glb(I/'Rounded.glb')[4])
                value=inter(solids[i],solids[j],.003)
                assert abs(((solids[i]-original)^solids[j]).volume())<.0001
            elif (i,j)==(0,1):
                # Re-triangulation at the new hole makes rounding propagate over the long bonded face.
                a,b=[M(Mesh(data[id_][3]*1000,data[id_][4])) for id_ in (0,1)]
                value=inter(a,b,.003)
                inter(*[stl_check(Path(STLS[id_]))[0] for id_ in (0,1)],.003)
            elif (i,j)==(1,2):
                # Same bonded interface as base model, within mesh roundoff.
                value=inter(solids[i],solids[j],.0015)
                assert abs(value-abs((cad(ref[1])^cad(ref[2])).volume()))<.00005
            else:
                value=inter(solids[i],solids[j],.003 if (i,j)==(0,1) else .001)
            if value>1e-7:
                contacts[(i,j)]=max(value,contacts.get((i,j),0))
                rows.append([path.name,i,j,value])
            count+=1
        say(f'{path.name}：变化件关联 {pairs} 对，{pairs-count-pcb} 包围盒分离，{pcb} 电路表面局部按三角面界限分离，{count} 布尔。')
    assert set(contacts)<=set(legacy)|{(100,j) for j in [103,105,114,116,125,127,137,139]}|{(62,u) for u in range(71,75)}|{(i,i+8) for i in range(83,91)}|{(7,13),(7,18),(61,212),(26,63),(0,1),(1,2),(99,100),(29,61),(62,143),(146,147)},contacts
    say('主板螺钉与上壳的既有相交量对比源模型差值均 <0.00001 mm³。主板另按各节点包围盒核对新增料，原紧固配合须试装。')
    csvout(C/'Contacts.csv','GLB i j intersection_mm3'.split(),rows)
    say(f'源基线 0/1 灯槽接触数值交集 {abs((cad(ref[0])^cad(ref[1])).volume()):.9f} mm³。合并后所有 >1e-7 的接触对峰值 mm³ '+', '.join(f'{k} {v:.9f}' for k,v in contacts.items())+'。7/13、7/18 和 61/212 为自攻牙在底孔内的预期咬入。99/100 为磁吸顶盖和独立饰板。')
def opening(m,z):
    return sorted([sh.Polygon(q) for q in m.slice(z).to_polygons()],key=lambda p:-p.area)[1]
def area(data,s):
    prev=read_glb(I/"CleanFront.glb")
    d=opening(s[0],83)
    assert np.allclose(d.bounds,(-90,-40,90,40)) and abs(d.area-14290)<.1
    rim,duct=opening(s[3],45),opening(s[0],B+.005)
    overlap=rim&duct
    paper=project(data[4])
    assert abs(paper.area-14664)<.01 and abs(overlap.area-14321)<1
    old,new=[(project(n[63])|project(n[64]))&paper for n in [prev,data]]
    assert old.area==new.area==0
    assert np.allclose(np.ptp(xyz(data[3]),axis=0),[200,90,20],atol=.0001)
    assert 5 not in data and 6 not in data
    say(f'沿 Z 所有三角形 XY 投影并集。4 号滤材 {paper.area:.3f}，3 号框内窗 {rim.area:.3f}，进气接口 {duct.area:.3f}，两者交集 {overlap.area:.3f} mm²。原抽屉 / 三边卡框遮纸 {old.area:.3f} / {new.area:.3f} mm²。')
    say(f'D 在 Z83 净截面 {d.area:.3f} mm²，范围 {d.bounds}；1.5 mm CFD 报告 D1.5 离散面积 '+next(r['filter_mm2'] for r in readcsv(Path('Inlet/metrics.csv')) if r['name']=='D1.5')+' mm²。未计算褶纸展开面积。')
    assert abs(overlap.area-(rim&opening(cad(prev[0]),55.51)).area)<.001
    for i in [63,64]:
        p=project(data[i]);assert (p&paper).area==0
        say(f'{i} 到纸面 XY 投影净距 {p.distance(paper):.4f}，遮挡 0。')
def trig(a,b):
    phi=np.arctan2(b,a)
    lim=np.radians(105.)
    theta=np.where((phi>0)&(phi<lim),phi,np.where(a*np.cos(lim)+b*np.sin(lim)>a,lim,0))
    v=a*np.cos(theta)+b*np.sin(theta)
    return v.max(),np.degrees(theta[v.argmax()])
def legs(data,s):
    # Use unrounded GLB positions for the stop. 0.0001 mm snapping moves its sloped face.
    s=dict(s)
    for i in [62,*range(83,91)]:
        s[i]=M(Mesh(data[i][3]*1000,data[i][4]))
    for i in range(67,71):
        assert np.allclose(np.ptp(xyz(data[i]),axis=0),[40.4,1.5,9.4],atol=.0001)
    for driver in ['short','long']:
        peak=(0,0)
        close=10
        vMax=-999
        zMin=999
        top=-999
        stop=[]
        for k in range(4):
            part=feet['feet'][k]
            p=part['pivot_mm']
            sign=1 if k%2==0 else -1
            ids=[q['new'] for q in feet['feet'] if q and q['corner']==part['corner'] and q['driver']==driver]
            cloud=np.vstack([xyz(data[i]) for i in ids])-p
            y,z=cloud[:,1],cloud[:,2]*sign
            peak=max(peak,trig(-y,z))
            top=max(top,trig(y,-z)[0]+p[1])
            zMin=min(zMin,p[2]-trig(-z,-y)[0] if sign>0 else p[2]-trig(z,y)[0])
            stop.append((np.sin(np.radians(105))*z-np.cos(np.radians(105))*y).max()+2.05)
            arm,toe,other=(83,91,[87,95]) if driver=='long' else (87,95,[83,91])
            isshort=driver=='short'
            stopball=flatbase.place(flatbase.cap(isshort),k)
            def against_shell(piece,delta,angle):
                contact=piece^s[62]
                if abs(contact.volume())<.00001:return
                cap=rotate(stopball,p,(sign*angle,0,0)).translate((delta,0,0))
                leak=abs((contact-cap).volume())
                assert leak<.0001,(driver,k,angle,delta,leak,contact.bounding_box())
                assert angle not in (0,105),(k,angle,contact.volume())
                lo,hi=np.array(contact.bounding_box())[[0,3]]-p[0]
                limit=flatbase.PROJECTION-.30+(delta if isshort else -delta)
                assert hi-lo<=limit+.0002,(driver,angle,delta,hi-lo)
            for a in range(106):
                for i in [arm+k,toe+k]:
                    m=rotate(s[i],p,(sign*a,0,0))
                    close=min(close,m.min_gap(s[67+k],5))
                    if i==arm+k:
                        for d in (-.08,.08):
                            offset=m.translate((d,0,0))
                            against_shell(offset,d,a)
                            inter(offset,s[71+k])
                            for twin in other:inter(offset,s[twin+k].translate((-d,0,0)))
                        against_shell(m,0,a)
                    else:inter(m,s[62])
                    inter(m,s[71+k])
                    for j in (67+k,other[0]+k,other[1]+k):
                        vMax=max(vMax,inter(m,s[j]))
        assert abs(max(stop)-(47.5 if driver=='long' else 28.7))<.001 and np.ptp(stop)<.0001
        assert top<-51.34 and zMin>-38 and close>.4028
        say(f'{driver}：4 角 0–105° 每度，臂与端垫对静止对臂及端垫、新垫布尔峰值 {vMax:.8f} mm³，新垫最小间隙 {close:.4f}。105° 离桌 {max(stop):.4f}。全顶点连续极值，壳底需要 {peak[0]+2.05:.4f} @ {peak[1]:.3f}°，最高 Y {top:.4f}，最小 Z {zMin:.4f}。')
    assert abs(min(xyz(t)[:,1].min() for t in data.values())+63.7)<.0001
    say('长短脚 0°、105° 端点无硬干涉。与下壳的中间角度设计接触限制在弹舌凸点，轴向偏移 ±0.08 mm，未模拟实际材料力学。')
    say('收起离桌 8.700。抽屉最低 Y −46，后部新增件 Z ≤−47，与脚运动范围分离。')
def drawer(data,s):
    body=s[63]+s[64]
    fixed=[0,7,21,22,61,62]
    moved=[3,4,213,19,20,25,26,63,64]
    for i,n in data.items():
        if i in [*fixed,*moved,65]:continue
        if i in HARDWARE:
            for piece in s[i].decompose():
                x,y,z,X,Y,Z=piece.bounding_box()
                assert y>50.35 or Z<24.50 or z>64.50,i
            continue
        x,y,z,X,Y,Z=bounds([n])
        assert X<-103.35 or x>380 or Y<-46 or y>50.35 or Z<24.50 or z>64.50,i
    for a in range(91):
        ring=rotate(s[25],[108.5,15,0],(0,0,a))
        for i in [*fixed,*moved,65]:
            if i!=25:inter(ring,s[i])
    moving=[body,ring]+[s[i] for i in (3,4,213,19,20,26)]
    vmax=0
    for x in [0,.05,.10,.15,.25,.5,*range(1,227)]:
        eva=s[65].translate((-105.25,0,0)).scale((min(1,.85+x)/.85,1,1)).translate((105.25,0,0))
        for m in moving:
            q=m.translate((x,0,0))
            for obstacle in [eva,*[s[i] for i in fixed]]:
                vmax=max(vmax,inter(q,obstacle))
    say(f'B1 绕 (108.5,15) 的 Z 轴 0–90° 每度。拉环 90° 以 +X 0/0.05/0.10/0.15/0.25/0.50/1…226 共 232 位，8 体 × 7 障碍物，EVA 0.85→1.00。交集峰值 {vmax:.8f} mm³。其余组件按扫掠包络排除。')
    tray=stl_check(P/'DRW-001J.stl')[0]
    old=read_glb(I/'CleanFront.glb')
    close=lambda a,b:abs(a-b)<.0001
    for i,j in [(19,21),(20,22)]:assert close(s[i].min_gap(s[j],1),.85)
    thick=s[65].bounding_box()[3]-s[65].bounding_box()[0]
    assert abs(thick-.85)<.00001
    face=s[65].volume()/thick
    assert abs(face-port().area())<.002 and len(port().decompose())==1
    assert (port()^rr(31.85,-44.80,57.15,49.30,.40)).area()<.0001
    for y,z in PAIRS:
        assert (CS.circle(2.99,128).translate((z,y))-port()).area()<.0001
    for i,j,x in [(19,64,106.1),(20,63,106.1),(21,62,105.25),(22,61,105.25)]:
        assert close(s[i].bounding_box()[0 if i<21 else 3],x)
        assert close(s[i].min_gap(s[j],1),0)
        inter(s[i],s[j])
        assert close(s[i].min_gap(s[65],1),0)
    for dx,ids in [(.1,[19,20,63,64]),(-.1,[21,22,61,62])]:
        contact=[abs((s[i]^s[65].translate((dx,0,0))).volume())/.1 for i in ids]
        assert all(abs(contact[k]-s[i].volume()/2)<.001 for k,i in enumerate(ids[:2]))
        # A 0.1 slice through a C0.3 opening averages the annular gap over radii 2.85 to 2.75.
        mouth=48*math.sin(math.pi/48)*(2.85**2+2.85*2.75+2.75**2)/3
        assert abs(sum(contact)-face+2*mouth-sum(contact[:2]))<.04,contact
        say(f'{ids} 前 0.10 mm 平均硬面覆盖 {sum(contact):.2f} mm²，未扣除磁位环隙的垫圈总面积 {face:.2f} mm²。')
    for i in range(71,75):
        z=-19.5 if i%2 else 79.5
        fill=box(-42.49,42.49,-54.999,-52.71,z-4.3,z+4.3)-s[62]
        k=i-71
        assert abs(fill.volume())<.001
        assert abs((s[i-4].translate((0,.1,0))^s[62]).volume()/.1-s[i-4].volume()/1.5)<.02
        barrel=flatbase.out(flatbase.ax(-20,64,1.75),k)
        tool=flatbase.out(flatbase.ax(-76,24,1.25),k)
        local=flatbase.out(flatbase.ax(-13.701,-9.58,1.752),k)
        assert abs(((barrel^s[62])-local).volume())<.0001
        for j in (62,i-4,i+12,i+16,i+20,i+24):
            inter(tool,s[j])
            if j!=62:inter(barrel,s[j])
        v=xyz(data[i])-feet['feet'][k]['pivot_mm']
        assert np.allclose(abs(v[:,0]),20,rtol=0,atol=2e-5)
        assert np.allclose(np.hypot(v[:,1],v[:,2]),1.75,rtol=0,atol=2e-5)
        assert np.allclose(np.ptp(v,axis=0),[40,3.5,3.5],rtol=0,atol=2e-5)
        ring=flatbase.place(flatbase.shoulders(),k)
        assert abs((ring-s[62]).volume())<.001
        for j in (83+k,87+k):
            assert abs(s[j].min_gap(ring,.5)-.08)<.0002
        say(f'纯圆柱销 {i}，等径 Ø3.50 × 40，端面各内收 1。Ø2.5 顶杆由内向外，退销 44。内固定耳 Ø3.48 预设直径过盈 0.02，重叠约 0.45 mm³，仅限试配区。四个挡肩均属于下壳，长短脚各侧净距 0.08。')
    original_rail=box(-103.8,103.8,48.2,52.8,33.5,55.5)
    rail=original_rail^s[61]
    assert abs((box(-103.8,100.75,48.45,52.8,33.5,55.5)-rail).volume())<.02
    assert close(s[3].min_gap(rail,2),.70) and tray.min_gap(rail,2)>.53
    runner=tray^magnetic.box(-80,-45,80,-42.96,33,56)
    assert close(runner.min_gap(s[62],1),.30)
    foam=s[213]
    assert np.allclose(foam.bounding_box(),[-100.70,-42.95,34.5,100.70,48.45,54.5],atol=.0001)
    for rigid in (tray,s[3],rail):
        # Use same-grid GLBs for exact contact, check the unsnapped STL independently.
        if rigid is tray:
            inter(foam,body)
            delta=abs((foam^tray).volume())
            assert delta<.003 and abs((foam.translate((0,.0001,0))^tray).volume())<.001,delta
            say(f'密封与抽屉 STL 圆角的网格差 {delta:.7f} mm³，向上偏移 0.0001 后无重叠。')
        else:inter(foam,rigid)
        assert foam.min_gap(rigid,1)<.0001
    say(f'侧口 EVA 面积 {face:.2f} mm²，左右宽 7.30，下宽 1.20，上宽 1.05。实底至下轨 0.30。上轨到硬框 0.70，至端盖最短距离 {tray.min_gap(rail,2):.3f}。')
    # These enclosures contain the continuous swept solids plus lateral play,
    # including the leading vertical lip as it passes both duct side lands.
    for tag,vol in [('三边槽',box(-103,328.05,-44.30,42.75,32.50,56.50)),('导向耳',box(-103,328.05,42.75,46.75,33.7,55.3)),('裸框含前后 ±1.00 游隙包络',box(-100.20,326.2,-42.25,47.75,Z0,Z1)),('两侧上端导入口',box(-103,328.05,42.75,45.5,32.50,56.50))]:
        for j in fixed:inter(vol,s[j])
        inter(vol,eva)
        gaps=[vol.min_gap(k,4) for k in [s[0],s[7],s[61],s[62],s[21],s[22],rail,eva]]
        assert min(gaps[2:])>.289
        say(f'{tag} X 0–226 连续外包扫掠（裸框按 ±0.20 横移），距进气、负压腔、上壳、下壳、两磁铁、上轨、自由 EVA 分别为 '+', '.join('%.3f'%x for x in gaps)+'。')
    # Isolate the end-cap lands, unchanged outside the channel seam.
    capregion=box(101.16,115,-55,55,12,75)-box(101.15,102.06,-44.31,46.76,32.49,56.51)
    raw=stl_check(I/'CleanFront-drawer.stl')[0]
    # Compare against the original cap after the independently checked pivot conversion.
    raw=(raw+close_old_drill())-ring_bore()
    removed=(raw-tray)^capregion
    added=(tray-raw)^capregion
    for y,z in PAIRS:
        mask=box(106.09,108.11,y-2.86,y+2.86,z-2.86,z+2.86)
        removed-=mask
        added-=mask
    assert abs(removed.volume()-4*40*2*math.sin(math.pi/20)*.85)<.08 and abs(added.volume())<.003
    for y in (-42.,46.35):
        for z in (28.25,60.75):removed-=box(105.1,106.11,y-2.1,y+2.1,z-2.1,z+2.1)
    for y in (-30.,30.):
        for z in (39.5,50.):
            pad=box(-103.35,-103,y-1.75,y+1.75,z-1.75,z+1.75)
            assert abs((pad-tray).volume())<.0001
            wall=s[61 if y>0 else 62]
            assert abs((pad.translate((-.1,0,0))^wall).volume()-.1*12.25)<.0001
            sweep=box(-103.35,123,y-1.75,y+1.75,z-1.75,z+1.75)
            for j in fixed:inter(sweep,s[j])
            inter(sweep,eva)
    say('原端盖四凸台移至左端。四处止挡 3.50 × 3.50 × 0.35，与 Y ±30 的机内壁接触，轴向全行程连续扫掠通过。')
    assert abs(removed.volume())<.003
    assert (tray^box(-99,99,46.751,53,31,58)).volume()<.0001
    # The historical Rounded reference predates the new sockets. Test their final profiles separately.
    for i in [61,62]:
        orig=cad(old[i])
        pre=read_glb(I/'Unrounded.glb')[i-60]
        # Rounding many new edge vertices to 0.0001 mm creates false slivers.
        # Establish removal on the exported floats before checking legacy additions.
        real=lambda n:M(Mesh(n[3]*1000,n[4]))
        rounded=read_glb(I/"Rounded.glb")[i-60]
        gain=abs((real(rounded)-real(pre)).volume())
        assert gain<.001,gain
        extra=(cad(rounded)^cad(pre))-orig
        say(f'{i} 壳加装紧固结构前，相对修圆前按原始 GLB 精度核对，新增 {gain:.8f} mm³。原有增料另按原网格检查。')
        if i==61:
            extra=extra-original_rail-fanpass.fills()
            for zi,_ in dual_locate.ROWS.values():
                extra-=dual_locate.rod(15,zi,4.01,52.79,55.81)
        else:
            zone=box(-80,80,-63,-51,-24,-15)+box(-80,80,-63,-51,75,84)
            for k in range(4):
                extra-=flatbase.out(flatbase.ax(-13.71,-9.29,1.93),k)
                extra-=flatbase.place(flatbase.shoulders(),k)
            added=(extra^zone).volume()
            assert 2115<added<2124+8*math.pi*1.025**2*4.4+.05,added
            say(f'独立扣除改造后底部两处平面及四组轴座增料 {added:.4f} mm³。')
            extra-=zone
            for k in range(4):
                extra-=flatbase.place(box(-20.81,20.81,-5.16,4.13,-18.26,-7.64),k)
            # New vertices split the old sloping faces. Check sub-grid drift separately.
            remesh=extra ^ box(-97,97,-63,-51,-47.1,92.1)
            # Exclude rear fill behind Z -50.2. No added solid outside seat beyond 0.0002.
            assert abs(remesh.volume())<.02
            assert abs((remesh-orig.translate((0,-.0002,0))).volume())<.001
            say(f'旧斜面重新分三角形后产生的交界余量 {remesh.volume():.6f} mm³，复核向下偏移 0.0002 mm。')
            extra-=remesh
            edge=extra^(box(-112,112,-60,-46,-47.1,94)-box(-97,97,-61,-45,-48,95))
            assert abs(edge.volume())<.06 and abs((edge-orig.translate((0,-.0002,0))-orig.translate((.0002,0,0))-orig.translate((-.0002,0,0))).volume())<.001
            say(f"平底外缘薄层 {edge.volume():.6f} mm³，已按 0.0002 mm 横向和竖向偏移复核。")
            extra-=edge
            for zc,xc in [(-22,95),(84,99)]:
                for side in [-1,1]:
                    x=xc*side
                    strip=extra^box(x-3.5,x+3.5,-51,-19,zc-3.5,zc+3.5)
                    residual=strip
                    for delta in [(.0002,0,0),(-.0002,0,0),(0,0,.0002),(0,0,-.0002)]:
                        residual-=orig.translate(delta)
                    assert abs(strip.volume())<.005 and abs(residual.volume())<1e-5
                    extra-=strip
            say('四个合壳孔外缘网格复核。圆孔侧壁重分三角形的差异均在横向 0.0002 mm 内。')
        oldslot=slab(magnetic.G,-51.001,-50.199)
        newfill=(oldslot^extra).volume()
        assert abs(newfill-(magnetic.G^quad(-100,0 if i==61 else -60,100,60 if i==61 else 0)).area()*.8)<.01
        extra-=oldslot
        vol=abs(extra.volume())
        assert abs(vol-.15*math.pi*2.62**2)<.02,vol
        y,z=PAIRS[i==61]
        assert abs((extra-box(102.99,103.16,y-2.63,y+2.63,z-2.63,z+2.63)).volume())<.001
        say(f'{i} 壳综合净去料（负值为增加） {orig.volume()-s[i].volume():.2f} mm³，排除导轨与底座后侧口新增料 {vol:.6f} mm³。')
    support=s[3].slice(45)
    for zi in (32.55,32.90,33.25,55.75,56.10,56.45):
        face=tray.slice(zi)^quad(-103.01,-43.8,100.62,42.75)
        band=face^support
        assert len(band.decompose())==1 and len(band.to_polygons())==1
        for rect in [quad(-100,-37.25,-94.50,42.75),quad(94.50,-37.25,100,42.75),quad(-95,-42.25,95,-36.55)]:
            assert (rect-band).area()<.001
        assert (face^quad(-94.499,-36.19,94.499,42.75)).area()<.0001
        assert (face^quad(-94.149,-36.549,94.149,42.75)).area()<.0001
        assert 1900<band.area()<2200
        say(f'复读 STL，Z {zi:.2f} 三边连续搭入硬框正投影 {band.area():.3f} mm²。左、右 5.50 × 80.00，底 5.70 × 190.00。')
    floor=box(-103,102.05,-44.30,-42.95,32.5,56.5)
    missing=abs((floor-tray).volume())
    assert missing<.0001
    for x in [-102,-95,-50,0,50,95,100.75]:
        assert (quad(32.50,-44.30,56.5,-42.95)-tray.rotate((0,90,0)).slice(-x)).area()<.00005
    say(f'实底 205.05 × 24 × 1.35，目标 {floor.volume():.4f} mm³，抽屉 STL 缺料 {missing:.7f} mm³。另取 7 个 X 截面全部连续。')
    for sign in (-1,1):
        for indices,shift in [([3],1.00)]:
            for i in indices:inter(s[i].translate((0,0,shift*sign)),tray)
            strike=sum(abs((s[i].translate((0,0,(shift+.01)*sign))^tray).volume()) for i in indices)
            assert strike>4.8
            say(f'单独对硬质抽屉，节点 {indices} 沿 Z {shift*sign:+.2f} 接触，继续 0.01 时相交 {strike:.4f} mm³。')
        inter(s[3].translate((.70*sign,0,0)),tray)
        assert (s[3].translate((.71*sign,0,0))^tray).volume()>10
    obstacles=[tray,ring,s[25],s[26],s[19],s[20]]
    for i in [3,4]:
        h=M.batch_hull([s[i].translate((x,y,0)) for x in (-.20,.20) for y in (0,96)])
        for obj in obstacles:
            inter(h,obj)

        g=h.min_gap(tray,10)
        if i==4:assert g>2
        say(f'{i} 连续凸包 X ±0.20、Y 0…96，Z 对中直提。中位 Z 时距抽屉 ≥{g:.4f}。')
    fixed_x=max(bounds([p])[3] for i,p in data.items() if i not in moved)
    top=max(s[i].bounding_box()[4] for i in [63,64,19,20,25,26])
    assert 226-101-fixed_x>13.9 and 96-43.25-top>2.3
    say(f'抽出 226 后按自由态外廓 202 × 92 换芯包络距固定件 X ≥{226-101-fixed_x:.2f}。上提 96 后盒底高出最高端盖 {96-43.25-top:.2f}，反向直插无需弯框或掰槽。')
    rows=[]
    # The opening must be empty on both faces through the full thickness.
    for m in (tray,s[63]+s[64]):
        assert len(m.decompose())==1
        inter(m,box(-94.5,94.5,42.75,51,32.49,56.51),.0001)
        for za,zb in [(32.5,33.5),(55.5,56.5)]:
            for xa,xb in [(-100.,-94.5),(94.5,100.)]:
                assert abs((box(xa,xb,42.75,44.74,za,zb)-m).volume())<.001
    say('前后上边中间 189 mm 均无抽屉材料。两侧保留导入口，整件单体。')
    paper=project(data[4])
    from shapely.affinity import translate
    # Frame only. No front/rear gaskets or assumed contact pressure.
    assert np.allclose(s[3].bounding_box(),[-100,-42.25,34.5,100,47.75,54.5],atol=.0001)
    for side,j,do,sign in [('front',0,56.49,1),('rear',7,32.51,-1)]:
        gap=tray.min_gap(s[j],1)
        assert abs(gap-.25)<.0001,gap
        land=tray.slice(do)
        lip=tray^box(-100,100,-42.25,42.70,do-.99 if sign>0 else do-.01,do+.01 if sign>0 else do+.99)
        assert abs(s[3].min_gap(lip,3)-1)<.0001
        for x in [-.20,0,.20]:
            for y in [0,.45]:
                band=land^support.translate((x,y))
                assert len(band.decompose())==1 and band.area()>1750
                inter(s[3].translate((x,y,sign)),tray)
                strike=(tray^s[3].translate((x,y,1.01*sign))).volume()
                assert strike>17
                paper2=translate(paper,xoff=x,yoff=y)
                distance=min(project(data[q]).distance(paper2) for q in (63,64))
                assert distance>.299
                rows.append([side,x,y,1.,round(band.area(),4),round(distance,4)])
        top=s[3]^box(-90,90,43,48,33,56)
        clearance=top.min_gap(s[j],3)
        assert abs(clearance-2.25)<.001,clearance
        say(f'{side} 风道 {j} 至居中硬框上沿 {clearance:.2f}，至抽屉 {gap:.2f}，硬框至挡唇 1.00。')
    csvout(C/'Seal.csv',['face','dx_mm','dy_mm','centered_lip_gap_mm','projected_overlap_mm2','paper_gap_mm'],rows)
    say('前后六种偏位下均有三边投影搭接，侧边至少 5.30，底部至少 5.25。名义四侧压紧量 0.30。偏位仅模拟硬框，未测压缩曲线与气密。')
    # Combine XY contour and placement errors simultaneously, including R corners.
    frame=project(data[63])|project(data[64])
    min_xy=min(frame.distance(translate(paper,xoff=x,yoff=y)) for x in (-.40,.40) for y in (-.20,.65))
    assert min_xy>.065
    say(f'侧向极值 ±0.40、竖向 −0.20/+0.65 同时施加到纸面投影，含两个内圆角最小净距 {min_xy:.5f}。')
    budgets=[['硬框直段侧搭接',SIDE,.2,.1,.1],['硬框直段底搭接',BOTTOM,.45,.1,.1],
             ['来料纸面至侧唇',6-SIDE,.20,.1,.1],['来料纸面至底唇',6-BOTTOM,0,.1,.1],
             ['居中硬框至单面挡唇',1.,0,.10,.10],['槽内长减芯长（总）',1.40,0,.10,.10],
             ['挡唇到管道',.25,0,.10,.10],['槽口至槽外壁',.55,0,.10,.10],
             ['滑条至下轨',.30,0,.10,.10],['端盖至上轨保守值',.53,0,.10,.10]]
    for r in budgets:
        r.append(round(r[1]-sum(r[2:]),3));assert r[-1]>.04
    csvout(C/'Tolerance.csv',['项目','名义','移动','一侧误差','另一侧误差','剩余'],budgets)
    say('试算以整件相对偏位及边缘误差各计 0.10，直段最少搭边 5.10 / 5.05，侧底纸面投影净距均余 0.10。22.00 槽对 20.00 厚整芯留 2.00 总游隙，四侧按 1.00 压缩到 0.70，实际偏位与回弹未知，挡唇至风道仅余 0.05（按两侧各 0.10 误差）。')
    gauge=stl_check(P/'Hard-R5-gauge.stl')[0]
    for f in ['Corner-sample','Top-sample']:
        sample=stl_check(P/(f+'.stl'))[0]
        inter(sample,M.batch_hull([gauge,gauge.translate((0,110,0))]))
        for z in (-1.01,1.01):assert (sample^gauge.translate((0,70 if f=='Top-sample' else 0,z))).volume()>.1
    say('下角与入口两小样分别对无垫 R5 角规扫掠 110 mm 无穿透，轴向前后各移 1.01 均被限位。')
def check_duct(piece,d):
    # Scan parallel to the rear plate, then perpendicular to the tilted pipe.
    rim=[]
    for z in np.linspace(.01,60,101):
        loops=piece.slice(magnetic.B-z).to_polygons()
        assert len(loops)==2
        outside,inside=sorted([sh.Polygon(q) for q in loops],key=lambda a:-a.area)
        assert outside.contains(inside)
        rim.append(outside.bounds)
    assert np.allclose(rim[0],[-90.8,-49,90.8,44.7],atol=.02)
    assert np.max(np.abs(np.diff(rim,axis=0)))<1.2
    neck=piece.rotate((-12,0,0))
    tip=neck.bounding_box()[2]
    for z in [.02,15,29.98]:
        diameters=sorted(
            [np.ptp(q,axis=0).tolist() for q in neck.slice(tip+z).to_polygons()])
        assert len(diameters)==2 and np.allclose(diameters,[[d-5.6]*2,[d-.8]*2],atol=.002)
    old=magnetic.refs['duct'+str(d)]
    saved=piece.bounding_box()[2]-(bounds([old])[2]+magnetic.K+44.4)
    assert abs(saved-6.84)<.001
    say(f'Ø{d} 从板面起 101 个截面均贯通。12° 管颈 30 mm 直段三处内外径通过。较上一版缩短 {saved:.2f} mm。')

def rear(s):
    # Both pins are integral in each half. Check the old screw position through the new wall.
    for i,sign in [(61,1),(62,-1)]:
        shell=s[i]
        assert len(shell.decompose())==1
        for x in [-1,1]:
            for test in [cyl(96.6*x,26*sign,2.2,-52.99,-50),
                         cyl(97*x,16*sign,3.1,-50.99,-47.25)]:
                assert abs((test-shell).volume())<.00001
            inter(shell,cyl(97*x,16*sign,1,-46.7,-36))
        extra=shell-cad(read_glb(BASE)[i])
        if i==61:extra=extra-fanpass.fills()-box(-103.81,103.81,48.19,52.81,33.49,55.51)
        if i==61:
            for zi,_ in dual_locate.ROWS.values():
                extra-=dual_locate.rod(15,zi,4.01,52.79,55.81)
            import lid_mount
            for x,z in lid_mount.POINTS:
                extra-=box(x-5,x+5,55.79,61.26,z-5,z+5)
            # Remove only the four defined boss envelopes from the rear-wall check.
            import screw_mount
            for x,z in screw_mount.POINTS:
                extra-=box(x-6.01,x+6.01,-.01,18.01,z-6.01,z+6.01)
        inter(extra,magnetic.box(-90,0,90,66,-46.7,130))
    s=dict(s,**{})
    s[144]=cad(byid('Duct-75-A.glb')[144])
    assert len(s[144].decompose())==1
    assert abs(s[144].volume()-magnetic.A10.area()*.8)<.02
    say('上下壳各为单一实体，各两根定位柱。四处旧螺钉位置壳壁连续，内侧原轴线通空。外排整圈 EVA 压合 0.80 mm。')
    for k in [28,142,145]:
        mag=s[k]
        assert len(mag.decompose())==(8 if k==145 else 4)
        for item in mag.decompose():
            b=np.array(item.bounding_box())
            assert np.allclose(b[3:]-b[:3],[5,5,2],atol=.001)
    assert abs((s[28]+s[142]).min_gap(s[145],2)-.6)<.001
    plug=cyl(-61,56.073,6,-240,-47.0)
    for label in outlets:
        data=byid(label+'-A.glb')
        piece=cad(data[147])
        assert len(piece.decompose())==1
        s[145]=cad(data[145])
        shell=s[61]+s[62]
        mouths=CS.batch_boolean([CS.circle(2.848,96).translate(pos) for pos in magnetic.MAG],magnetic.OpType.Add)
        def seal_land(surface):
            gaps=magnetic.A10-surface
            assert (gaps-mouths).area()+(mouths-gaps).area()<.02, gaps.area()
            return magnetic.A10.area()-gaps.area()
        seat_area=seal_land(shell.slice(-50.998))
        assert abs((s[28]+s[142]).min_gap(s[145],2)-(.6 if label=='Desktop' else 1.2))<.001
        if label=='Desktop':
            assert (magnetic.G-piece.slice(magnetic.K-.01)).area()<.001
        else:
            ring=cad(data[144])
            assert same(data[144],byid('Duct-75-A.glb')[144])
            assert np.allclose(bounds([data[144]])[[2,5]],[-51.8,-51])
            contour=ring.slice(-51.4)
            assert len(contour.to_polygons())==6 and len(contour.decompose())==1
            assert (contour-magnetic.A10).area()+(magnetic.A10-contour).area()<.01
            assert (contour^magnetic.V).area()<.001
            assert abs(seat_area-seal_land(piece.slice(-51.802)))<.02
            assert abs((magnetic.RECESS^piece.slice(-51.4)).area())<.01
            for x,y in magnetic.MAG:
                assert (CS.circle(3.2,96).translate((x,y))-contour).area()<.001
                assert abs((cyl(x,y,2.65,-54.759,-53.901)-piece).volume())<.001
            assert abs(s[145].min_gap(ring,1)-.1)<.001
            for x,y in magnetic.POST:
                assert (CS.circle(3.75,96).translate((x,y))^contour).area()<.001
            say(f'{label} A10 单片 {contour.area():.2f} mm²，距贴面 0.002 的支承投影 {seat_area:.2f} mm²，扣除八个倒角孔口。8 个磁腔投影在垫内，避开定位柱、风窗，罩磁铁离垫背 0.10，磁面间距 1.20。')
        if label!='Desktop':check_duct(piece,int(label[5:]))
        gap=piece.min_gap(plug,2)
        assert gap>1
        upper=piece.slice(magnetic.B+.56)^quad(-92,44.9,92,66.8)
        assert len(upper.to_polygons())==119
        # The full mating aperture must be open on both faces of an adapter plate.
        for z in (magnetic.K-.01,magnetic.K-1.4,magnetic.B+.01):
            covered=(piece.slice(z)^magnetic.V).area()
            if label=='Desktop': assert covered>1000
            else: assert covered<.001, (label,z,covered)
        if label=='Desktop': assert len(piece.slice(magnetic.B+.56).to_polygons())==559
        for d in [0,.05,.2,.5,1,1.5,2,2.5,4,8]:
            for m in (piece,s[145]):
                for j in [28,61,62,142]:
                    inter(m.translate((0,0,-d)),s[j])
            if label!='Desktop':
                foam=slab(magnetic.A10,-51.8,-51+min(.2,d))
                for j in [28,61,62,142]:inter(foam.translate((0,0,-d)),s[j])
                for other in (piece,s[145]):inter(foam,other)
        say(f'{label} 直拔 0–8 mm 十个位置无穿透，随后 Z 分离。Ø12 DC 直插头包络净距 {gap:.3f} mm。控制区 117 孔。排风口座面实料投影截面积 {covered:.3f} mm²。')
    say('上下壳合计与每个换件各 8 枚 Ø5×2，蜂窝磁面间距 0.60 mm，外排 1.20 mm。外排座接合窗贯通，未叠装蜂窝板。')
def main():
    say('Twin80 Astra | 导出后复读。单位 mm，GLB 米转毫米。布尔按 0.0001 mm 圆整。显著阈值 0.001 mm³，进风口与灯槽按未圆整 GLB 及 STL 分别复核 0.003 mm³，灯槽与扩散罩保留原有贴合误差。')
    assert sorted(c.name for c in Path('GLB').glob('*.glb'))==sorted(name for name,_ in originals())
    for name,old in originals():
        d=byid(name);data=list(d.values())
        assert all(same(old[i],d[i]) for i in d if i<148 and i not in CHANGED+list(FINISH)+[52,56,29,143,144,145,146,147])
        assert all(same(mask(old[i]) if i in (52,56) else old[i],d[i]) for i in range(30,57))
        assert all(d[i][1]['c']==c and same(tint(d[i],c),d[i]) for i,c in FINISH.items())
        assert all(np.array_equal(old[i][k],d[i][k]) for i in FINISH if i not in CHANGED+[147] for k in (3,4))
        assert not ({5,6,23,27,29,66,143,146,148,149}&set(d)) and {65,213}<=set(d) and (144 in d)==name.startswith("Duct") and len(data)==(135 if name.startswith('Desktop') else 136)
        assert np.array_equal(bounds(old),bounds(data))
        errors=front.surfaces(data)
        say(f'{name} · {len(data)} 节点。硬框与褶纸 3、4 保留，前后无垫，前壳最大误差 {max(errors):.8f} mm。')
    stls()
    static()
    data=byid('Desktop-A.glb')
    s={i:cad(n) for i,n in data.items() if i not in range(30,57)}
    paired(data,s)
    area(data,s)
    rear(s)
    drawer(data,s)
    legs(data,s)
    say('范围为名义网格与指定路径。静态只查变更件与相邻件，动态按共用几何复用。示意爆炸图不作运动证明。未试印、未加载、未重跑 CFD、线束假设见单独校验，未建软管。')
    (C/'Geometry.txt').write_text('\n'.join(log)+'\n')
if __name__=='__main__':main()
