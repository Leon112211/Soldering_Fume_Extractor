"""Read back both rear corners, magnetic cover and all 13 interchangeable modules."""
from build import *
from validate import inter
import harness,cob,lid_mount

def contact(m):
    q=m.to_mesh()
    t=q.vert_properties[q.tri_verts,:3].astype(float)
    t=t[(t[:,:,1]==t[:,:,1].max()).all(axis=1)]
    return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2

d=byid('Desktop-A.glb')
u,l=[cad(d[i]) for i in (61,99)]
bar=box(-92.2,92.2,65,67,-50.7,-47)
rise=box(-98.09,98.09,63.7,200,-50.7,-47)
for upper,lid in [(u,l),(stl_check(Path(STLS[61]))[0],stl_check(Path('Parts/Control/A-Trial.stl'))[0])]:
    assert abs(upper.bounding_box()[4]-63.4)<.0001
    assert abs(contact(upper)-1952.71)<.2
    assert (bar-lid).volume()<.002
    assert abs(rise.min_gap(upper,1)-.30)<.0001
    for side in (-1,1):
        for z in (-50.69,-49,-47.01):
            def hits(m,x):
                return [h.position[1] for h in m.ray_cast((side*x,62,z),(side*x,69,z))]
            for x in (92.51,94.,96.,97.75):
                assert np.allclose(hits(upper,x),[63.4],atol=.0001)
                assert np.allclose(hits(lid,x),[63.7,min(67,161.7863-x)],atol=.0001)
            assert np.allclose(hits(lid,92.35),[65,67],atol=.0001)
    pm=lid_mount.print_pose(lid)
    assert len(pm.slice(.001).decompose())==5 and abs(pm.slice(.001).area()-706.875)<.01
    assert abs((pm^box(-90,90,47.1,50.5,0,10)).bounding_box()[2]-5.8)<.0001
    print('01 height 63.4, planar contact %.3f mm2. 03 five lands, corner underside 4.50, rail 5.80, post clearance 0.30.'%contact(upper))
for dy in [0,.05,.15,.3,.6,1,2,3,4,5,6,7,15,32,60,100]:
    for m in (l,cad(d[211])):
        for j in (61,210,0,7):
            inter(m.translate((0,dy,0)),cad(d[j]))
print('Lift 0..100 mm, 16 positions clear. Magnet face gap',cad(d[210]).min_gap(cad(d[211]),1))
files=sorted(Path('GLB').rglob('*.glb'))
assert len(files)==13
for path in files:
    a=dict(zip(ids(path.name),read_glb(path),strict=True))
    assert all(same(a[i],d[i]) for i in (61,99,210,211))
    plate=cad(a[147])
    assert abs(rise.min_gap(plate,1)-.3)<.0001
    for i in (144,145,146,147):
        if i in a: assert bounds([a[i]])[5]<=-51+.0001
    for dz in [0,-.05,-.2,-.5,-1,-1.5,-2,-2.5,-4,-8]:
        moved=plate.translate((0,0,dz))
        inter(l,moved)
        inter(u,moved)
    # Independent of Y translation. Rearward withdrawal can only increase Z separation.
    assert abs(l.bounding_box()[2]-plate.bounding_box()[5]-.3)<.0001
    vents=quad(-92,44.9,92,66.8)-plate.slice(-54)
    assert (vents^quad(-92.2,65,92.2,67)).area()<1e-6
    assert 65-vents.bounds()[3]>.57
    print(path,'0.30 rear clearance, full lift sweep clear, 10 removal poses, vents clear')
dc=cyl(-61,56.073,6,-240,-47)
assert bar.min_gap(dc,10)>2.92 and l.min_gap(dc,10)>1.92
print('DC gap to bar and complete lid',bar.min_gap(dc,10),l.min_gap(dc,10))
for n in (1,0):
    for what,w in [('fan',harness.route(n)[0]),('plug',harness.plug(n)),('H4',cob.wire(cob.route(1 if n else -1)))]:
        gap=rise.min_gap(w,100)
        print(n,what,'gap to conservative corner and rail sweep',gap,'to complete lid',l.min_gap(w,100))
        assert gap>10 and l.min_gap(w,100)>0
for i in range(30,57):
    b=bounds([d[i]])
    assert rise.min_gap(box(*np.column_stack([b[:3]-.001,b[3:]+.001]).ravel()),30)>3
print('DC plug and PCB envelope passed.')
