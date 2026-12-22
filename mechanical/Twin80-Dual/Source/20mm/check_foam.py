"""From Twin80-Astra-Flex:
uv run --offline --no-project --with-requirements requirements.txt python -B check_foam.py
Read-only inspection of exports. Exit 1 for geometry mismatches. Values in mm.
"""
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree
import numpy as np
from manifold3d import Manifold as M, CrossSection as CS

sys.path.insert(0, str(Path.cwd()))
from Source.Rear.meshio80 import read_glb, cad, stl_check  # mesh I/O only

D = Path('Parts/Drawer')
EPS = .0002   # ignore float32 surface noise
failures, warnings = [], []

def check(ok, message):
    print(' OK ' if ok else 'FAIL', message)
    if not ok:
        failures.append(message)

def warn(condition, message):
    if condition:
        warnings.append(message)
        print('WARN', message)

def box(x,X,y,Y,z,Z):
    return M.cube((X-x,Y-y,Z-z)).translate((x,y,z))

def near(a,b):
    return np.allclose(a,b,rtol=0,atol=EPS)

def hits(m,axis,p,a,b):
    v,w=list(p),list(p)
    v[axis],w[axis]=a,b
    return sorted(set(round(h.position[axis],5) for h in m.ray_cast(v,w)))

def edge(m,x,z,up):
    p=hits(m,1,(x,0,z),0,55 if up else -52)
    return (min(p) if up else max(p)) if p else float('nan')

def clear(m,obstacles,tag,contact=False):
    report=[]
    ok=True
    for name,other in obstacles.items():
        g=m.min_gap(other,4)
        v=abs((m^other).volume()) if g<EPS else 0.
        ok &= v<.001 and (contact or g>EPS/2)
        report.append(f'{name} {g:.4f}' + (f' (相交 {v:.5f} mm³)' if v>.0001 else ''))
    check(ok,tag+'  '+'  '.join(report))

def mesh_equal(a,b):
    return all(np.array_equal(a[i],b[i]) for i in (3,4))

mapping=json.loads((D/'nodes.json').read_text())['index0_to_design_id']
names=['Desktop-A.glb',*[f'Duct-{d}-A.glb' for d in [75,80,100,125]]]
def load(name):
    return dict(zip([i for i in mapping[name] if i not in (1,2)],read_glb(Path('GLB')/name),strict=True))

nodes=load(names[0])
ids=(0,3,4,7,19,20,21,22,61,62,63,64,65,213)
old=read_glb(Path('Source/Inputs/CleanFront.glb'))
frame=cad(nodes[3])
paper=cad(nodes[4])
loops=sorted(frame.slice(44.5).simplify(.001).to_polygons(),key=lambda p:np.ptp(p[:,0]))
window=loops[0]
check(len(loops)==2 and near(window.min(0),(-92,-34.25)) and near(window.max(0),(92,39.75)),
      '内窗 184 × 74 mm，四周飞边各 8 mm')
check(near(np.array(paper.bounding_box()).reshape(2,3)[:,:2],[[-92,-34.25],[92,39.75]]),
      '褶纸边界与内窗一致')
check(abs((frame^paper).volume())<.001,'飞边与褶纸无体积干涉')
for name in names[1:]:
    alt=load(name)
    different=[i for i in ids if not mesh_equal(nodes[i],alt[i])]
    check(not different,f'{name} 相关节点与桌面版差异 {different}')
s={i:cad(nodes[i]) for i in ids}
check(near(s[3].bounding_box(),(-100,-42.25,34.5,100,47.75,54.5)),
      '裸框 200×90×20，中心 (0, 2.75, 44.5)')
check(near(s[213].bounding_box(),(-100.7,-42.95,34.5,100.7,48.45,54.5)),
      '四侧密封实体 201.4×91.4×20，前后无垫')
check(len(s[213].decompose())==1 and len(s[213].slice(44.43).to_polygons())==2,
      '四侧密封为连续单环')
clear(s[213],{'裸框':s[3],'抽屉':s[63]+s[64],'上壳':s[61]},'GLB 目标压缩态，未验证实际装入',True)
tray,upper,lower=[stl_check(p)[0] for p in
     (D/'DRW-001J.stl',Path('Parts/Rear/01-upper.stl'),Path('Parts/Rear/01-lower.stl'))]
for name,m,n in [('抽屉',tray,s[63]+s[64]),('上壳',upper,s[61]),('下壳',lower,s[62])]:
    delta=abs((m-n).volume())+abs((n-m).volume())
    check(delta<.5 and len(n.decompose())==1,f'{name} STL 单体，GLB 合体与 STL 双向差体积 {delta:.5f} mm³')

print('\n配合面与实体厚度')
seat=hits(tray,1,(.13,0,44.43),-46,0)
bottom,deck=seat[0],seat[-1]
top=edge(upper,.13,44.43,True)
xs=hits(tray,0,(0,1.23,44.43),-112,112)
left=max(x for x in xs if x<0)
right=min(x for x in xs if x>0)
zs=hits(tray,2,(96.37,1.23,0),30,60)
back,front=zs[1],zs[-2]
check(near([left,right,deck,top,back,front],[-100.7,100.7,-42.95,48.45,33.5,55.5]),
      f'X {left}…{right}  Y {deck}…{top}  Z {back}…{front}  净尺寸 {right-left:.3f}×{top-deck:.3f}×{front-back:.3f}')
gaps=np.array([-100-left,right-100,-42.25-deck,top-47.75])
check(near(gaps,.70),f'左、右、下、上密封厚度 {gaps}，按标厚 3 mm 需压缩 {np.round(100*(1-gaps/3),2)}%，待试贴试抽拉')
# Check full
# straight contact lands across a centred 20 mm seal and the entire floor.
e=EPS
for name,m,block in [
 ('上轨直段',upper,box(-95,95,48.45+e,48.55,34.5,54.5)),
 ('左侧直段',tray,box(-100.8,-100.7-e,-37.25,42.75,34.5,54.5)),
 ('右侧直段',tray,box(100.7+e,100.8,-37.25,42.75,34.5,54.5)),
 ('实底',tray,box(-100.7,100.7,bottom+e,deck-e,32.5+e,56.5-e))]:
    loss=abs((block-m).volume())
    check(loss<.001,f'{name} 缺料 {loss:.6f} mm³')
for x in (.13,99.9,100.55,102.5,104.5,105.2):
    low=edge(lower,x,44.43,False)
    high=edge(upper,x,44.43,True)
    print(f'X {x:7.2f}   下沿 {low:.4f}  对实底间隙 {bottom-low:.4f}   上沿 {high:.4f}  对压后顶面余量 {high-48.45:.4f}')
print(f'外底 {bottom:.4f}  实底厚 {deck-bottom:.4f}  底搭 {hits(tray,1,(0,0,33.01),-46,0)[-1]+42.25:.4f}')
# Diagnostics only. No manufacturing tolerance or minimum wall was specified.
warn(deck-bottom<1-e,'实底不足 1 mm，需核实打印强度及长跨挠度')
for y in (1.23,41.73,45.4,46.74,47.1):
    p=hits(tray,0,(0,y,44.43),-112,112)
    ends=[max((x for x in p if x<0),default=-999),min((x for x in p if x>0),default=999)]
    print(f'Y {y:6.2f}  导向面 X {ends}（±999 表示该侧已敞开）')
    warn(y>=46.74 and min(map(abs,ends))<3+100-e,'导入口局部侵入自由态侧封范围，需预压或检查刮卷')
for z in (33.59,44.43,55.41):
    span=[]
    for y in (-40,-30,-20,1.23,15,40,42.4):
        p=hits(tray,0,(0,y,z),98,112)
        if len(p)>1: span.append(p[1]-p[0])
    if span:
        print(f'Z {z:.2f}  右壁 X 向最小采样厚度 {min(span):.4f}')
        warn(min(span)<.8-e,'右壁局部薄，结合端盖背衬范围检查切片')
print('\n侧口与刀线')
eva=s[65]
x0,y0,z0,x1,y1,z1=eva.bounding_box()
section=eva.rotate((0,90,0)).slice(-(x0+x1)/2).simplify(.00001)
loops=sorted(section.to_polygons(),key=lambda p:np.ptp(p[:,1]),reverse=True)
outer,inner=loops
print('EVA 中孔 Z,Y',np.round(inner.min(0),4),np.round(inner.max(0),4),
      '下、上边宽',np.round([inner[:,1].min()-y0,y1-inner[:,1].max()],4))
check(near([x0,x1],[105.25,106.00]),f'侧口 EVA 压后 {x1-x0:.4f}')
path=ElementTree.parse(D/'Port-Full-EVA.svg').find(".//*[@id='cut']").get('d')
cut=[]
for line in re.findall(r'M([^Z]+)Z',path):
    xy=np.array([list(map(float,p.split(','))) for p in line.split('L')])
    cut.append(np.c_[xy[:,0]-104+(z0+z1)/2,5+y1-xy[:,1]])
svg=CS(cut)
area=(section-svg).area()+(svg-section).area()
check(len(cut)==2 and area<.02,f'侧口 EVA 刀线与 GLB 双向差面积 {area:.5f} mm²')
# Check actual support under the narrow EVA strips, away from magnets.
port_zone=CS.square((25.5,101.1)).translate((31.75,-48.15))
for label,parts,x in [('机壳',[upper,lower],x0-.01),('端盖',[tray],x1+.01)]:
    backing=CS()
    for m in parts:
        backing+=m.rotate((0,90,0)).slice(-x)
    loss=(section^port_zone)-backing
    warn(loss.area()>.001,f'{label}侧 EVA 孔周悬空 {loss.area():.5f} mm²，单片位置 Z,Y '+
         str([np.round(p.bounds(),3).tolist() for p in loss.decompose() if p.area()>.001]))
# Free top must enter without catching the port before the compression ramp.
port=edge(upper,105.2,44.43,True)
warn(min(port,inner[:,1].max())<50.75-e,'自由顶封先于上轨在侧口受压')
print('\n连续扫掠与净距，≥4 mm 以 4 记')
free=eva.translate((-x0,0,0)).scale((1/(x1-x0),1,1)).translate((x0,0,0))
obstacles={'进风':s[0],'负压腔':s[7],'上壳':upper,'下壳':lower,'自由EVA':free,
           '下磁铁':s[21],'上磁铁':s[22]}
# Collapse the full sliding cross-section onto ZY, then extrude through all X
# positions. Exclude the stationary stop contact and the outboard cap flange.
slide=tray^box(-103+e,x1-e,-50,54,23,66)
profile=slide.rotate((0,90,0)).project().simplify(.00001)
sweep=profile.extrude(x1+226+103-e).translate((0,0,-x1-226)).rotate((0,-90,0))
clear(sweep,obstacles,'抽屉滑动段 0…226 投影外包')
for y in (-30,30):
    for z in (39.5,50):
        stop=box(-103.35,123,y-1.75,y+1.75,z-1.75,z+1.75)
        clear(stop,obstacles,f'止挡 Y{y} Z{z}',True)
clear(tray,{'上壳':upper,'下壳':lower,'压后EVA':eva},'整件就位，允许止挡和端盖接触',True)
gap=sweep.min_gap(lower,2)
warn(gap<.30-e,f'下轨或口底最小间隙 {gap:.4f}，小于原 0.30')
# Rigid and compressed gauges with axial ±1 play. Inset contact planes by EPS.
print("以下量规在接触面内收 0.0002 mm 去除网格误差，读数 0.0002 视为贴合")
for name,x,y,Y in [('裸框',100,-42.25,47.75),('压后四侧',100.7,-42.95,48.45)]:
    # Sweep the actual rounded outline, retaining the bottom fillets.
    outline=s[3 if name=='裸框' else 213].project().hull().offset(-e)
    xy=CS.batch_hull([outline,outline.translate((0,96))])
    lift=xy.extrude(22-2*e).translate((0,0,33.5+e))
    clear(lift,{'抽屉':tray},name+' 上提 0…96，含前后游隙')
    travel=box(-x+e,226+x-e,y+e,Y-e,33.5+e,55.5-e)
    clear(travel,obstacles,name+' 抽出 0…226，含前后游隙')
# Only the top seal can recover as the loaded cartridge leaves the rail.
# This is a nominal free-height comparison, not an elastic contact simulation.
print(f'自由顶面 Y50.75 超过上轨 {50.75-top:.3f}、口顶 {50.75-port:.3f}、EVA 孔顶 {50.75-inner[:,1].max():.3f}（正值需压缩）')
print('限名义网格；上提按圆角、抽出按外包矩形，未验证转角密合、摩擦、形变、公差和气密。')
print(f'{"FAIL" if failures else "PASS"}  {len(failures)} 项不符，{len(warnings)} 项提示')
sys.exit(int(bool(failures)))
