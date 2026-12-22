"""Compare two complete Dual releases. Run from rebuilt twenty with old/new paths."""
import sys
from pathlib import Path
old,new = (Path(x).resolve() for x in sys.argv[1:])
sys.path.insert(0,str(Path.cwd()))
from build import *
import harness,cob
from lower import supports
from manifold3d import OpType

def union(parts):
    return M.batch_boolean(list(parts),OpType.Add)

def check_gap(name,parts,limit):
    gap=min(gain.min_gap(s,200) for s in parts)
    print('  ',name,round(gap,5))
    assert gap>limit-.0001,(name,gap,limit)

for t in (20,30):
    src,dst=[root/f'{t}mm' for root in (old,new)]
    print(f'T{t}, mm and mm³')
    stls=sorted((dst/'STL').glob('*.stl'))
    assert len(stls)==23
    assert [p.name[:2] for p in stls if sha(p)!=sha(src/'STL'/p.name)]==['02']
    a,b=[stl_check(root/'STL'/stls[1].name)[0] for root in (src,dst)]
    gain=b-a
    expected=dict(supports(a,t))
    nominal=union(expected.values())
    assert len(b.decompose())==1 and a.bounding_box()==b.bounding_box()
    assert abs((a-b).volume())<.001
    assert abs((nominal-gain).volume())+abs((gain-nominal).volume())<.01
    print('  22 identical STLs. 02 single closed mesh',b.num_tri(),'triangles, change',round(gain.volume(),6),'removed',round((a-b).volume(),6))
    assert abs(gain.volume()-(2072.497 if t==20 else 2140.889))<.01
    for k,r in expected.items():
        print(' ',k,round(r.volume(),4),np.round(r.bounding_box(),4))
    tri=np.frombuffer(stls[1].read_bytes(),offset=84,dtype=[('n','3f'),('v','9f'),('att','u2')])['v']
    common=None
    files=sorted((dst/'GLB').rglob('*.glb'))
    assert len(files)==13
    for f in files:
        before,after=[read_glb(root/f.relative_to(dst)) for root in (src,dst)]
        keys=ids(f.name)
        assert [keys[i] for i in diff(before,after)]==[62]
        current=dict(zip(keys,after,strict=True))
        fixed={i:v for i,v in current.items() if i not in (144,145,147)}
        if common is None:common=fixed
        assert common.keys()==fixed.keys() and all(same(fixed[k],common[k]) for k in fixed)
        q=current[62]
        err=np.abs(tri.reshape(-1,3,3)-q[3][q[4]]*1000).max()
        assert err<.00005
        assert len(cad(q).decompose())==1
        for k in (144,145,147):
            if k in current:assert gain.min_gap(cad(current[k]),20)>4
        print(' ',f.relative_to(dst),'only 62 changed, STL/GLB max',round(float(err),7))
    d={k:cad(v) for k,v in common.items() if k not in range(30,57)}
    for k in range(30,57):
        assert bounds([common[k]])[1]>40
    for k,r in d.items():
        if k!=62:assert abs((gain^r).volume())<.001,k
    for k,id in [(0,5),(7,6),(64,10)]:d[k]=stl_check(next((dst/'STL').glob(f'{id:02}*')))[0]
    print('  Minimum distances from added material only')
    check_gap('inlet',[d[0]],.35)
    check_gap('chamber',[d[7]],.35)
    check_gap('fans',[d[9],d[14]],14.94)
    check_gap('upper',[d[61]],21)
    check_gap('side EVA',[d[65]],.3)
    check_gap('filter seals',[d[213]],2.35)
    check_gap('fan screws',[d[13],d[18]],15.9)
    check_gap('case screws',[d[212]],15.69)
    check_gap('harness',[harness.route(k)[0] for k in [0,1]]+[harness.plug(k) for k in [0,1]],68.5)
    check_gap('H4 leads',[cob.wire(cob.route(k)) for k in [-1,1]],85.0)
    check_gap('shaft and tool Ø6.8',[M.cylinder(100,3.4,3.4,96).rotate((-90,0,0)).translate((x,-100,z)) for x,z in [(-95,-22),(95,-22),(-99,84),(99,84)]],11.43)
    check_gap('lower locating seats',[M.cylinder(25,rad,rad,128).rotate((-90,0,0)).translate((x,-60,z)) for x in [-87,87] for z,rad in [(21.5,5.3),(67.5,5.5)]],9.49)
    check_gap('side magnet insertion Ø5',[M.cylinder(25,2.5,2.5,128).rotate((0,90,0)).translate((103.25,-32.825,50.75+t/2))],1.04)
    check_gap('rear magnet insertion Ø5',[cyl(x,y,2.5,-83.7,-48.7) for x in [-96.6,96.6] for y in [-37.5,-8.]],1.9)
    check_gap('folded legs and pads',[d[i] for i in range(83,99)],16.34)
    assert min(abs(gain.to_mesh().vert_properties[:,0]))>98.19
    assert max(max(abs(d[i].bounding_box()[j]) for j in (0,3)) for i in range(83,99))<=86.001
    print('  Continuous leg rotation about X, X separation >= 12.19')
    for r in expected.values():
        y=r.bounding_box()[4]
        sweep=slab(r.rotate((-90,0,0)).project().simplify(.00001),-y,130).rotate((90,0,0))
        for i in [0,7,9,14,61,13,18]:assert abs((sweep^d[i]).volume())<.0001
    print('  Continuous vertical assembly sweep PASS')
    closest=min((gain.min_gap(d[64].translate((j,0,0)),2),j) for j in [0,.05,.1,.15,.25,.5,*range(1,227)])
    print('  232 positions, 0..226 mm. Minimum to drawer',round(closest[0],5),'at',closest[1])
    assert closest[0]>(.3499 if t==20 else .2999)
    print('  Original contact faces retained. Model checks only.')
print('PASS 26/26 assemblies, 46 STL. Only 02 changes.')
