"""20 mm version. Preserve the original frame, journal, guides, throat and magnets."""
from build import *
import short_pad
import wide_seal, flush_rear
from filter_frame import cartridge
import smooth_wall,lamp_fit,fan_mount,screw_mount as sm
src=Path(os.environ['BASE20']).resolve()
assert src!=Path.cwd().resolve()
def stock(file):
    return dict(zip(flex_ids(file),read_glb(src/'GLB'/file)))
old=stock('Desktop-A.glb')
def solid(i):return cad(old[i])
def clean(m):return m.as_original().simplify(.00001)
def side(cs,x,X):return slab(cs,-X,-x).rotate((0,-90,0))
def poly(a):return CS([np.array(a)])
def port20():
    return rr(24.55,-48.10,64.45,52.60,3,12)-rr(31.85,-44.80,57.15,49.30,.4)
def shell(i):
    m=solid(i) if i==61 else stl_check(src/STLS[62])[0]
    if i==61:
        m+=box(104.,108.15,52.40,52.85,23.,66.)
    else:
        m+=box(103.65,105.25,-49.6,-44.65,23.,66.)
    m-=side(rr(24.25,-48.40,64.75,52.90,3.3,12),105.25,112)
    return clean(m)
def tray20():
    # Replace just the two ends of the cover and leave the spigot/pin intact.
    tray=solid(63)+solid(64)
    rim=side(rr(24.55,-48.10,64.45,52.60,3.,12),106.1,110.82)
    a=side(rr(24.55,-48.10,64.45,52.60,3.,12),110.81,110.82)
    b=side(rr(24.73,-47.92,64.27,52.42,2.82,12),110.99,111)
    rim+=(a+b).hull()
    rim-=slab(poly([[105,-54],[112,-54],[112,-45],[105,-52]]),17,72)
    ends=box(106.0999,112,-52,-42.1,18,71)+box(106.0999,112,46.6,54,18,71)
    return clean((tray-ends)+(rim^ends))
def seal_land(tray):
    # Grow only the moving contact face. Retain the spigot, guides, pin and outer stop.
    tray+=side(port20(),106.00,106.12)
    for y,z in [(-32.825,60.75),(37.175,28.25)]:
        tray+=cyl(0,0,3.05,106.0,108.15).rotate((0,90,0)).translate((0,y,z))
        tray-=rear.pocket(2.).rotate((0,90,0)).translate((106.,y,z))
    return clean(tray)
def make():
    tray=seal_land(tray20())
    objs={61:shell(61),62:shell(62),65:side(port20(),105.25,106.00)}
    for i,lo,hi in [(63,0,60),(64,-60,0)]:objs[i]=clean(tray^box(-120,120,lo,hi,17,72))
    objs[3],objs[4]=cartridge(solid(3),solid(4),20)
    for i in (19,20):objs[i]=(objs[i] if i in objs else solid(i)).translate((-.10,0,0))
    objs[0]=lamp_fit.restore(smooth_wall.apply(solid(0)))
    objs[24]=lamp_fit.strip()
    # Ø3 mm print trial; preserve bearing faces and blind ends.
    objs[61]=clean(objs[61]-sm._four(sm._ax(-.1,sm.DEPTH,sm.PILOT_R,n=96)))
    chamber=objs[7] if 7 in objs else stl_check(src/STLS[7])[0]
    objs[7]=clean(chamber-fan_mount.array(cyl(0,0,1.5,-.1,11.2)))
    objs[212]=sm._four(sm.cap_screw(30).rotate((-90,0,0)).translate((0,-20,0)))
    save_stl(fan_mount.coupon(),Path('Parts/Samples/Pilot.stl'))
    save_stl(objs[7]^box(74.5,85,30,41,0,13),Path('Parts/Samples/Fan-seat.stl'))
    screws,washer=fan_mount.hardware()
    objs[8]=fan_mount.array(washer)
    objs[13]=fan_mount.array(screws,fan_mount.LEFT)
    objs[18]=fan_mount.array(screws,fan_mount.RIGHT)
    objs[61]=wide_seal.top(objs[61])
    for i in (61,62):objs[i]=flush_rear.apply(objs[i])
    import rear_corners
    rear_corners.build_pair(objs, src)
    import roof
    objs[61]=roof.extend(objs[61])
    # Match the original STL contact edge exactly before adding the 45° slope.
    save_stl(objs[61],Path(STLS[61]))
    objs[61]=roof.port_slope(stl_check(Path(STLS[61]))[0],20)
    import lower
    # Use original printable precision and topology for the shoulder sections.
    save_stl(objs[62],Path(STLS[62]))
    objs[62]=lower.reinforce(stl_check(Path(STLS[62]))[0],20)
    objs.update(short_pad.pads())
    objs.update(short_pad.large_pads())
    foam,hoods=wide_seal.build_set()
    for i,obj in [(66,tray),*objs.items()]:
        print(i,obj.status(),len(obj.decompose()),np.round(obj.bounding_box(),3),round(obj.volume(),3))
    for path,obj in [(P/'DRW-001J.stl',tray),*[(Path(STLS[i]),objs[i]) for i in (61,62,0,7)]]:
        save_stl(obj,path)
        print(path,stl_check(path)[1:])
    save_cut(port20(),P/'Port-Full-EVA.svg','EVA-001 / T20','TOP / OUTSIDE')
    for label in outlets:
        file=label+'-A.glb'
        d=stock(file)
        del d[1],d[2]
        assert list(d)==ids(file)
        # 213 stays at the compressed gauge. The 3 mm stock has not been test-fitted.
        d[213]=tint(('EVA-002 · 米乐奇黑色低密度轻弹单面背胶海绵 · 20 × 3 mm · 每芯预留 600 mm · 单侧仅 0.70 mm，约 77% 压缩，待试贴试抽拉',*d[213][1:]),'1D1E20')
        wide_seal.set_nodes(d,file,foam,hoods)
        for i,m in objs.items():d[i]=entry(d[i],m,'EVA-001 侧口 · 上下各 3.30 · 闭合 0.75 mm（25%）' if i==65 else d[i][0])
        for i,name in [(13,'左风扇 304 内六角圆柱头自攻 M3 × 50 mm'),(18,'右风扇 304 内六角圆柱头自攻 M3 × 50 mm'),(212,'合壳 304 内六角圆柱头自攻 M3 × 30 mm'),(8,'风扇 304 不锈钢平垫圈 Ø3.5 × Ø8 × 0.8'),(3,'滤芯硬框 200 × 90 × 20 · 飞边 8 mm'),(4,'褶纸示意 · 184 × 74 mm')]:
            d[i]=(name,*d[i][1:])
        (Path('GLB')/file).write_bytes(write_glb(list(d.values())))
if __name__=='__main__':make()
