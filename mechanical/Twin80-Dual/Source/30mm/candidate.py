"""Work inside a separate copy of the 20 mm Flex release only."""
from build import *
import short_pad
import wide_seal, flush_rear
from filter_frame import cartridge
import smooth_wall,lamp_fit,fan_mount,screw_mount as sm
import build as base
import shutil
src=Path(os.environ['BASE20']).resolve()
assert src!=Path.cwd().resolve()
def stock(file):
    return dict(zip(flex_ids(file),read_glb(src/'GLB'/file)))
old=stock('Desktop-A.glb')
def solid(i):return cad(old[i])
def clean(m):return m.as_original().simplify(.00001)
def side(cs,x,X):return slab(cs,-X,-x).rotate((0,-90,0))
def poly(a):return CS([np.array(a)])
def port30():
    return rr(19.55,-48.10,69.45,52.60,3,12)-rr(26.85,-44.80,62.15,49.30,.4)
slots=[(-32.825,65.75),(37.175,23.25)]
def drill(k,sign):
    y,z=slots[k]
    return rear.pocket(2.).rotate((0,sign*90,0)).translate((106.10 if sign>0 else 105.25,y,z))
def boxseal():
    return box(-103.81,103.81,-44.6,48.45,28.5,60.5)
def shell(i):
    up=i==61
    m=solid(i) if up else stl_check(src/STLS[62])[0]
    # Seat band backed by the casing, with the full original lateral opening clearance.
    wall=box(103.6,105.25,-49.6,53.45,18.,71.)
    for y,z in slots:
        wall+=cyl(0,0,3.72,102,105.25).rotate((0,90,0)).translate((0,y,z))
    if up:
        wall+=box(104.,108.15,52.40,52.85,18.,71.)
        wall+=box(-103.8,103.8,48.45,52.8,28.5,60.5)
    else:
        # Fill only voids connected to the inside, never fill the folding-foot pockets.
        blank=box(-103.8,103.8,-52.2,-44.6,28.5,60.5)
        for cell in (blank-m).decompose():
            if cell.bounding_box()[4]>-44.61 and cell.volume()>1e-5:wall+=cell
    wall^=box(-120,120,0 if up else -60,70 if up else 0,16,73)
    m+=wall
    m-=side(rr(19.25,-48.40,69.75,52.90,3.3,12),105.25,112)
    m-=box(100.45,105.27,-44.65,49.15,26.95,62.05)
    m-=box(-103.35,-99,-44.60,48.40,27.05,61.95)
    if up:
        m-=slab(poly([[100.75,48.45],[103.8,49.15],[104,49.15],[104,47.8],[100.75,47.8]]),28.49,60.51)
    m-=drill(int(up),-1)
    return clean(m)
def cap30():
    # Existing recessed loop seat, journal and 40 mm pin stay centred.
    oldtray=solid(63)+solid(64)
    core=oldtray^box(102.035,112,-40,42.5,33.75,55.25)
    ring=side(rr(19.55,-48.10,69.45,52.60,3.,12)-quad(33.95,-39.8,55.05,42.30),106.1,110.82)
    # 0.18 mm lead around exterior.
    a=side(rr(19.55,-48.10,69.45,52.60,3.,12),110.81,110.82)
    b=side(rr(19.73,-47.92,69.27,52.42,2.82,12),110.99,111)
    ring+=(a+b).hull()-box(105,112,-39.8,42.3,33.95,55.05)
    # Keep the heel inside the original lower side bevel.
    ring-=slab(poly([[105,-54],[112,-54],[112,-45],[105,-52]]),17,72)
    cap=ring+core
    for z,Z in [(28.7,34.1),(54.9,60.3)]:
        cap+=box(101.95,106.25,-43.51,47.91,z,Z)
    cap-=cyl(RX,15,1.85,18,33.70)+cyl(RX,15,1.85,52.65,71)
    cap-=ring_bore()
    for k in (0,1):cap-=drill(k,1)
    return cap
def tray30():
    # Extend only the two edges of the channel. Do not scale the latching loop or side magnets.
    tray=channel()
    mid=slab(tray.slice(44.5),39.45,49.55)
    a=tray^box(-104,103,-46,49,31,44.51)
    b=tray^box(-104,103,-46,49,44.49,58)
    tray=a.translate((0,0,-5))+mid+b.translate((0,0,5))+cap30()
    for y in (-30.,30.):
        for z in (39.5,50.):
            tray+=box(-103.35,-102.9,y-1.75,y+1.75,z-1.75,z+1.75)
    return clean(tray)
def air(i):
    front=i==0
    z=61.75 if front else 27.25
    keep=box(-110,110,-55,70,z,130) if front else box(-110,110,-55,70,-1,z)
    m=solid(i)^keep
    direction=1 if front else -1
    ledge=M.hull_points([(i*x,y,z+direction*a) for a,h in [(0,-38.20),(.65,-38.20),(3.0,-40.45)] for y,x in [(-41.4,93.25),(h,95.8)] for i in (-1,1)])
    outer=CS([max(m.slice(z+direction*.1).to_polygons(),key=lambda p:np.ptp(p[:,0]))])
    ledge^=slab(outer,0,130)
    return clean(m+ledge)
def seal_land(tray):
    # Grow only the moving contact face. Retain the spigot, guides, pin and outer stop.
    tray+=side(port30(),106.00,106.12)
    for y,z in [(-32.825,65.75),(37.175,23.25)]:
        tray+=cyl(0,0,3.05,106.0,108.15).rotate((0,90,0)).translate((0,y,z))
        tray-=rear.pocket(2.).rotate((0,90,0)).translate((106.,y,z))
    return clean(tray)
def make():
    tray=seal_land(tray30())
    objs={0:air(0),7:air(7),61:shell(61),62:shell(62),65:side(port30(),105.25,106.00)}
    for i,lo,hi in [(63,0,60),(64,-60,0)]:objs[i]=clean(tray^box(-120,120,lo,hi,17,72))
    for i in (19,20,21,22):objs[i]=solid(i).translate((0,0,5 if i in (19,21) else -5))
    for i in (213,):
        objs[i]=solid(i).translate((0,0,-44.5)).scale((1,1,1.5)).translate((0,0,44.5))
    objs[3],objs[4]=cartridge(solid(3),solid(4),30)
    for i in (19,20):objs[i]=(objs[i] if i in objs else solid(i)).translate((-.10,0,0))
    objs[0]=lamp_fit.restore(smooth_wall.apply(cad(entry(old[0],objs[0],old[0][0]))))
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
    objs[61]=roof.port_slope(stl_check(Path(STLS[61]))[0],30)
    import lower
    # Use original printable precision and topology for the shoulder sections.
    save_stl(objs[62],Path(STLS[62]))
    objs[62]=lower.reinforce(stl_check(Path(STLS[62]))[0],30)
    objs.update(short_pad.pads())
    objs.update(short_pad.large_pads())
    foam,hoods=wide_seal.build_set()
    for i,obj in [(66,tray),*objs.items()]:
        print(i,obj.status(),len(obj.decompose()),np.round(obj.bounding_box(),3),round(obj.volume(),3))
    for path,obj in [(P/'DRW-001J.stl',tray),*[(Path(STLS[i]),objs[i]) for i in (61,62,0,7)]]:
        save_stl(obj,path)
        print(path,stl_check(path)[1:])
    save_cut(port30(),P/'Port-Full-EVA.svg','EVA-001 / T30','TOP / OUTSIDE')
    for label in outlets:
        file=label+'-A.glb'
        d=stock(file)
        del d[1],d[2]
        assert list(d)==ids(file)
        wide_seal.set_nodes(d,file,foam,hoods)
        names={3:'滤芯硬框 200 × 90 × 30',4:'30 mm 滤芯褶纸示意',65:'EVA-001 侧口 · 上下各 3.30 · 闭合 0.75 mm（25%）',213:'四侧密封条 · 宽 30 mm'}
        for i,m in objs.items():d[i]=entry(d[i],m,names.get(i,d[i][0]))
        for i,name in [(13,'左风扇 304 内六角圆柱头自攻 M3 × 50 mm'),(18,'右风扇 304 内六角圆柱头自攻 M3 × 50 mm'),(212,'合壳 304 内六角圆柱头自攻 M3 × 30 mm'),(8,'风扇 304 不锈钢平垫圈 Ø3.5 × Ø8 × 0.8'),(3,'滤芯硬框 200 × 90 × 30 · 飞边 8 mm'),(4,'褶纸示意 · 184 × 74 mm')]:
            d[i]=(name,*d[i][1:])
        (Path('GLB')/file).write_bytes(write_glb(list(d.values())))
        assert np.allclose(bounds(list(stock(file).values()))+[0,-.5,0,0,0,0],bounds(list(byid(file).values())),rtol=0,atol=.0001)
if __name__=='__main__':make()
