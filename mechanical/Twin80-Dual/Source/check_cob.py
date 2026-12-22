"""Read back the built geometry rather than relying on design coordinates."""
from build import *
import cob,harness
def verify():
    d=byid('Desktop-A.glb')
    parts={i:cad(d[i]) for i in d if i not in range(30,57)}
    for i in range(30,57):
        b=bounds([d[i]])
        parts[i]=box(*np.column_stack([b[:3]-.001,b[3:]+.001]).ravel())
    for i in [0,61]:
        parts[i]=stl_check(Path(STLS[i]))[0]
        print('STL',STLS[i],sha(Path(STLS[i])))
    for j,one in enumerate([False,True]):
        parts[201+j]=harness.route(one)[0]+harness.plug(one)
    print('单位 mm。两条 Ø1 假设引线，灯带端面外 0.03 至 H4 外侧 Z=8.5。不计端子及焊点。')
    for z in [93,96,100,104,106]:
        # Entire cable bay above the restored flare must be empty.
        region=quad(52,60,43.35,46.70)
        assert (region^parts[0].slice(z)).area()<.001
        assert (region^parts[61].slice(z)).area()<.001
        print('自由走线空间 Z',z,'Y43.35 至 46.70 无障碍')
    for y in [53.2,54.3,55.4]:
        q=quad(51,-93,60,-85)-parts[61].rotate((90,0,0)).slice(y)
        assert np.allclose(q.bounds(),[53.7,-91.5,57.9,-86.5])
        print('上壳孔 Y',y,'X,−Z',q.bounds())
    # Check the common components once, then the variant-specific parts in every GLB.
    paths=sorted(Path('GLB').rglob('*.glb'))
    assert len(paths)==13
    lines=[]
    for sign in [-1,1]:
        p=cob.route(sign);wire=cob.wire(p)
        assert len(wire.decompose())==1
        length=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
        print('端点',p[-1],'中心线长',round(length,3))
        near={i:round(wire.min_gap(m,12),5) for i,m in parts.items() if wire.min_gap(m,12)<11}
        print('11 mm 内设计号及净距，201/202 风扇线',near)
        assert near[24]>=.029 and min(g for i,g in near.items() if i!=24)>.23
        assert (wire^parts[0]).is_empty()
        # Axis-aligned box hull over all tray translations, including the grip.
        drawer=box(-104,340,-47,50.36,24,65)
        print('抽拉全行程包围盒净距',wire.min_gap(drawer,15))
        assert wire.min_gap(drawer,15)>6
        lines.append(wire)
    rows=[]
    for path in paths:
        nodes=dict(zip(ids(path.name),read_glb(path),strict=True))
        assert set(nodes)==set(d)|({144} if path.name.startswith('Duct') else set())
        assert [i for i,n in nodes.items() if n[1]['g']=='nose']==[24]
        for k,n in nodes.items():
            if k in (144,145,147):
                assert min(cad(n).min_gap(w,3) for w in lines)>2
            else:
                assert same(n,d[k]),(path,k)
        rows.extend([[str(path.relative_to('GLB')),i,k,n[0],*bounds([n])] for i,(k,n) in enumerate(nodes.items())])
        print(path,'COB / H3 / PCB / H4 PASS')
    csvout(Path('Checks/Nodes.csv'),'整机 网格序号 设计编号 名称 Xmin Ymin Zmin Xmax Ymax Zmax'.split(),rows)
    print('两线净距',lines[0].min_gap(lines[1],2))
    assert lines[0].min_gap(lines[1],2)>.26
    sample=parts[0]^box(51,60,42,50,91,111)
    print('进风口右上区域到上壳净距',sample.min_gap(parts[61],3))
    assert sample.min_gap(parts[61],3)>2.0
    print('仅核对假定走形。合上上壳前引线末端直立，穿裸尾后再压接。未验证焊点、线材弯折及尺寸公差。')
if __name__=='__main__':verify()
