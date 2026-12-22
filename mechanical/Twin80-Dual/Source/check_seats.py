"""Run from a rebuilt Flex staging directory with the Dual root as argument."""
from build import *
import sys
from pathlib import Path
import hashlib, csv
folder=Path(sys.argv[1]).resolve()

def near(x,y):
    assert np.allclose(x,y,atol=.001,rtol=0),(x,y)

def layer(m,x):
    return m.rotate((0,90,0)).slice(-x)

for t in [20,30]:
    root=folder/f'{t}mm'
    parts={}
    for r in list(csv.reader((root/'打印清单.csv').open(encoding='utf-8-sig')))[1:]:
        f=root/'STL'/r[1]
        assert hashlib.sha256(f.read_bytes()).hexdigest()==r[-1]
        body,_,nf,vol=stl_check(f)
        assert int(r[-3])==nf and abs(vol-float(r[-2]))<.01
        parts[int(f.name[:2])]=f
    assert len(parts)==23 and not {8,9}.intersection(parts)
    print(f'T{t}: 23/23 watertight, positive STL volumes and SHA256 verified')
    common=None
    paths=sorted((root/'GLB').rglob('*.glb'))
    assert len(paths)==13
    for path in paths:
        items=dict(zip(ids(path.name),read_glb(path),strict=True))
        if common is None: common=items
        assert all(same(items[j],common[j]) for j in (19,20,21,22,61,62,63,64,65,213))
        s={i:cad(items[i]) for i in (19,20,21,22,61,62,63,64,65,145,147)}
        tray=s[63]+s[64]
        shell=s[61]+s[62]
        seal=s[65]
        near(seal.bounding_box(),[105.25,-48.1,34.55-t/2,106.,52.6,54.45+t/2])
        near([s[19].min_gap(s[21],2),s[20].min_gap(s[22],2)],[.75,.75])
        for solid in (tray,shell):
            assert abs((solid^seal).volume())<.001
        footprint=layer(seal,105.6)
        for x,m,site in [(105.249,shell,s[21]+s[22]),(106.001,tray,s[19]+s[20])]:
            missing=footprint-layer(m,x)
            mouths=CS()
            for y,z in [(-32.825,50.75+t/2),(37.175,38.25-t/2)]:
                mouths+=CS.circle(2.849,96).translate((z,y))
            assert (missing-mouths).area()+(mouths-missing).area()<.01
            near(site.min_gap(seal,1),0)
        for mag,h,x0,x1 in [(19,64,108,111),(20,63,108,111),(21,62,102,103.25),(22,61,102,103.25)]:
            _,y,z=np.array(s[mag].bounding_box()).reshape(2,3).mean(0)
            for a in np.arange(96)*np.pi/48:
                pt=(y+2.54*np.cos(a),z+2.54*np.sin(a))
                near([h.position[0] for h in s[h].ray_cast((99,*pt),(113,*pt))],[x0,x1])
        desktop=path.stem.startswith('Desktop')
        if desktop:
            key=15
        else:
            key={'GLB':16,'Up':20,'Right':24}[path.parent.name]+[75,80,100,125].index(int(path.stem.split('-')[1]))
            for x,y in rear.MAG:
                # Probe centre and 96 points just inside the Ø5.10 blind floor.
                for a in [-1,*np.arange(96)*np.pi/48]:
                    u,v=(x,y) if a<0 else (x+2.54*np.cos(a),y+2.54*np.sin(a))
                    hits=[h.position[2] for h in s[147].ray_cast((u,v,-54.8),(u,v,-51.01))]
                    near(hits[-1],-53.8)
                    assert len(hits)==1 or hits[-1]-hits[-2]>.959
        gap=s[145].min_gap(cad(items[28])+cad(items[142]),2)
        near(gap,.6 if desktop else 1.1)
        tri=np.frombuffer(parts[key].read_bytes(),offset=84,dtype=[('n','3f'),('v','9f'),('a','u2')])['v'].reshape(-1,3)
        err=np.abs(tri-items[147][3][items[147][4]].reshape(-1,3)*1000).max()
        assert err<.00005,err
        print(f'PASS {path.relative_to(folder)} side 0.750 mm, pocket floors drawer/body 3.00/1.25 mm, rear magnet gap {gap:.3f} mm, STL vs GLB {err:.7f} mm')
print('PASS 26/26. Duct magnet floor backing ≥0.96 mm at sampled sections. No elastic or magnetic force test.')
