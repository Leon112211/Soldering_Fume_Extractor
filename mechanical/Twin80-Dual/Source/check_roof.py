"""From a rebuilt staging directory: python -B check_roof.py previous_Dual current_Dual."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from build import (np, cad, bounds, box, diff, ids, quad, read_glb, sha, slab, stl_check, same)
import harness,cob
before,after = (Path(p).resolve() for p in sys.argv[1:])

def face_area(m):
    a=m.to_mesh()
    tri=a.vert_properties[a.tri_verts,:3].astype(float)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])/2
    def area(y,x):
        return normal[(abs(tri[:,:,1]-y)<.00001).all(1)&
                      (tri[:,:,0].mean(1)<x)&(normal[:,1]>0),1].sum()
    return area(63.4,112),area(18,112)-area(18,88)

def check_axes(body):
    for x,z,last in [(-95,-22,44.5),(-99,84,55.8),(95,-22,44.5),(99,84,55.8)]:
        ys=[p.position[1] for p in body.ray_cast((x,-1,z),(x,last+1,z))]
        assert np.allclose(ys,[11.5,last],atol=.0001,rtol=0)
        for y in (.1,6,11.4):
            for dx,dz in ((2,0),(-2,0),(0,2),(0,-2)):
                hit=body.ray_cast((x,y,z),(x+dx,y,z+dz))[0]
                assert abs(2*hit.distance-1.5)<.0001

def check_layers(m):
    # +Y points toward the bed. Compare each new section with the previous
    # one enlarged by one layer in X. These ramps grow only along X.
    q=m.rotate((-90,0,0))
    largest=0
    for x,z,Z,low,high in [(-97,-46.79,-44,27,42),(-88.9,-29,-15,18,42),
                            (-100,.4,31.6,21,52.8),(-102,36,53,34,52.8),
                            (-100,55,59,21,52.8),(-93,77,91,18,52.8),
                            (88.9,-29,-15,18,42),(93,77,91,18,52.8)]:
        window=quad(-108.,z,x,Z) if x<0 else quad(x,z,108.,Z)
        prev=q.slice(-high-.1)^window
        for y in np.arange(high-.1,low-.15,-.2):
            here=q.slice(-y)^window
            miss=(here-(prev+prev.translate((.2001,0)))).area()
            if miss>.001:print("layer",x,y,miss, (here-(prev+prev.translate((.2001,0)))).bounds())
            largest=max(largest,miss)
            prev=here
    print('Local 0.20 layer test, peak growth beyond 1:1 (mm²)',largest)
    assert largest<.001

for t in ('20mm','30mm'):
    print(t,'assembly mm, mm² and mm³. Baseline: five left supports, short right posts.')
    src,dst=before/t,after/t
    paths=sorted((dst/'STL').glob('*.stl'))
    assert len(paths)==23
    assert [f.name[:2] for f in paths if sha(f)!=sha(src/'STL'/f.name)]==['01']
    for f in paths:
        assert len(stl_check(f)[0].decompose())==1
    print('23 single closed STL, 22 byte-identical. Only 01 changed.')
    f=paths[0]
    m,n=[stl_check(base/'STL'/f.name)[0] for base in (src,dst)]
    a=n-m
    assert (m-n).volume()<.001 and m.bounding_box()==n.bounding_box()
    print('01',sha(src/'STL'/f.name),'->',sha(f))
    print('Loss %.7f, gain %.5f. Same bounds.'%((m-n).volume(),a.volume()))
    (u,h),(v,H)=map(face_area,[m,n])
    assert abs(u-v)<.001 and h>309 and H<.001
    print('Bed %.3f -> %.3f. Right horizontal starts Y18 %.3f -> %.3f'%(u,v,h,H))
    check_layers(n)
    check_axes(n)
    files=sorted((dst/'GLB').rglob('*.glb'))
    assert len(files)==13
    common=None
    for path in files:
        rel=path.relative_to(dst)
        old,new=read_glb(src/rel),read_glb(path)
        keys=ids(path.name)
        d=dict(zip(keys,new,strict=True))
        assert [keys[j] for j in diff(old,new)]==[61]
        assert np.array_equal(bounds(old),bounds(new)) and old[keys.index(61)][:3]==d[61][:3]
        # Every non-exhaust node must be identical across all 13 assemblies.
        fixed={i:node for i,node in d.items() if i not in (144,145,147)}
        if common is None: common=fixed
        assert fixed.keys()==common.keys() and all(same(fixed[i],common[i]) for i in fixed)
        body=cad(d[61])
        check_axes(body)
        assert len(body.decompose())==1
        assert abs(body.volume()-n.volume())<.1
        for j in [144,145,147]:
            if j in d: assert a.min_gap(cad(d[j]),10)>4
        print(rel,len(keys),'nodes. Only 61 geometry changed. Same envelope, rear clear.')
    solids={i:cad(d[i]) for i in d if i!=61 and i not in range(30,57)}
    for i in range(30,57):
        b=bounds([d[i]])
        solids[i]=box(*np.column_stack([b[:3]-.001,b[3:]+.001]).ravel())
    assert max(abs((a^o).volume()) for o in solids.values())<.001
    print("Four Ø3 x 11.5 pilots in STL and 13 GLB. Axial stock past floor: both rear 33, both front 44.3.")
    print('Minimum added-stock gap to lid, top magnets, PCB, COB',
          [round(min(a.min_gap(solids[i],100) for i in group),4)
           for group in ([99],[210,211],range(30,57),[24])])
    for label,wires in [('fan',[harness.route(k)[0] for k in (0,1)]),
                        ('plug',[harness.plug(k) for k in (0,1)]),
                        ('H4',[cob.wire(cob.route(k)) for k in (-1,1)])]:
        gap=min(a.min_gap(w,150) for w in wires)
        print(label,'route / envelope gap %.4f'%gap)
        assert gap>13
    regions=sorted([s for s in a.decompose() if s.volume()>.001],key=lambda s:s.bounding_box()[2])
    assert len(regions)==2
    for r,tag,j,limit in zip(regions,['right rear','right front'],[14,0],[4.85,1.073],strict=True):
        x,y,z,X,Y,Z=r.bounding_box()
        assert x>=89 and X<=107.501 and y>=18 and Y<52.801
        # Conservative continuous lift of the new volume relative to inlet,
        # chamber, fan, filter and drawer (project along the assembly axis).
        sweep=slab(r.rotate((-90,0,0)).project().simplify(.00001),-160,-y).rotate((90,0,0))
        for k in (0,3,4,7,14,63,213):
            assert abs((sweep^solids[k]).volume())<.001
        gap=r.min_gap(solids[j],10)
        assert gap>=limit-.0001
        print(tag,'V %.4f'%r.volume(),np.round(r.bounding_box(),4),'gap to node',j,'%.5f'%gap)
    assert abs(a.volume()-8846.062)<.01
    for j in (63,65,22):
        gap=a.min_gap(solids[j],40)
        print('Right addition gap to',j,round(gap,4))
        assert gap>8.2
    # X travel leaves the Z extents unchanged, including both lever and side cap.
    moving=[solids[j].bounding_box() for j in (3,4,19,20,25,26,63,64,65,213)]
    separation=min(min(b[2] for b in moving)+16,78-max(b[5] for b in moving))
    assert separation>8.
    print('Axial Z separation throughout drawer translation',separation)
    print('Left side unmodified: no material removed, all additions X >= 89.')
    assert (a^box(-88.4,88.4,-46.6,42.3,-60,0)).volume()<.001
    print('Rear 176.8 x 87.3 air window clear, fan and inlet outside added stock.')
    print('PASS. Geometric checks only. No measured print time, fit, airflow or thermal test.')
