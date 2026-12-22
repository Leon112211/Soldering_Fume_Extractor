from pathlib import Path
from playwright.sync_api import sync_playwright
from hashlib import sha256
import sys
root=Path.cwd()
sys.path.insert(0,str(root/'test'))
import os;os.chdir(root/'test')
from build import *
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--enable-unsafe-swiftshader'])
 errors=[]
 p=b.new_page(offline=True,viewport={'width':1120,'height':710})
 p.on('pageerror',lambda er:(print('JS ERROR',er),errors.append(str(er))))
 p.set_default_timeout(8000)
 def load(f):
  p.goto((root/f).as_uri());p.wait_for_function('window.twin?.list.length>0')
 def snap(f):
  p.wait_for_timeout(150);p.screenshot(path=str(root/(f+'.png')))
 def thick(t):
  p.click(f'[data-depth="{t}"]');p.wait_for_function('twin.thick==='+str(t))
 def scene(key):
  p.click('#more');p.click('[data-scene="'+key+'"]')
  p.wait_for_function(f'twin.focus==="{key}"||twin.mode==="{key}"')
 load('Pads.html')
 for t in [20,30]:
  thick(t)
  p.wait_for_function('twin.focus==="pads"')
  for angle,note in [(105,'长脚居中'),(0,'外移 0.15 mm'),(-105,'R3.00')]:
   p.click(f'[data-leg="{angle}"]')
   p.wait_for_function(f'twin.leg==={angle}')
   assert 'R3.00' in p.inner_text('#gasketNote') and note in p.inner_text('#gasketNote') and '含胶 2 mm' in p.inner_text('#gasketNote')
   if t==20:snap('Pads'+str(angle))
  print('PAD-003 / PAD-002',t,'folded / short / long PASS')
 load('Preview.html')
 scene('gasket')
 for val in ('0','100'):
  p.fill('#travel',val)
  p.wait_for_function('twin.progress==='+val)
  assert '3 mm' in p.inner_text('#gasketNote')
  assert p.evaluate("twin.list.some(([o])=>o.i===144 && o.name.startsWith('A10'))")
  snap('seal'+val)
 p.click('#home')
 load('Preview.html')
 p.click('#more')
 p.hover('[data-brim="12"]');p.wait_for_function('twin.rim===12')
 p.hover('#quickImage');p.wait_for_function('twin.rim===8')
 p.click('[data-brim="10"]');p.click('#close')
 p.wait_for_function('twin.rim===10')
 p.click('[data-rim="8"]');p.wait_for_function('twin.rim===8')
 scene('cob');snap('lamp')
 for key in ['cobWide','cobPath','cob']:
  p.click('[data-cob='+key+']')
  p.wait_for_function('twin.focus==="'+key+'"')
  snap(key)
 p.click('[data-cob=cobCut]');snap('cut')
 p.click('#home')
 for t in (20,30):
  thick(t)
  scene('mountFan')
  p.fill('#travel','0')
  p.wait_for_function("twin.progress===0")
  assert 'Ø3.5 × Ø8 × 0.8' in p.inner_text('#gasketNote')
  p.click('[data-mount=mountFanCut]')
  p.wait_for_function("twin.focus==='mountFanCut'")
  assert '螺尖余 1.5' in p.inner_text('#gasketNote')
  assert p.evaluate('''()=>{let q=twin.list.find(([o])=>o.i===243)[0].v.filter((_,k)=>k%3===2);return Math.abs(Math.min(...q)+40.3)<.001&&Math.abs(Math.max(...q)+39.5)<.001}''')
  assert 'Ø3.0 mm' in p.inner_text('#gasketNote')
  snap('FanSection'+str(t))
  scene('mountBase')
  p.click('[data-mount=mountBoltCut]')
  p.wait_for_function("twin.focus==='mountBoltCut'")
  assert 'Ø3.0 mm' in p.inner_text('#gasketNote')
  snap('CaseSection'+str(t))
  p.click('#home')
  for size in [0,75,80,100,125,0]:
   p.click('#more');p.click(f'[data-option=outlet][data-value="{size}"]');p.click('#close')
   p.wait_for_function('twin.outlet==='+str(size)+'&&twin.list.length==='+str(134 if size else 133))
   data=p.evaluate("""async()=>{async function sha(a){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),x=>x.toString(16).padStart(2,'0')).join('')};return Promise.all(twin.list.map(async ([p])=>[p.i,await sha(p.v),await sha(p.ind)]))}""")
   f=('Duct-'+str(size) if size else 'Desktop')+'-A.glb'
   solids=dict(zip(ids(f),read_glb(root/('test' if t==30 else 'twenty')/'GLB'/f)))
   err=[i for i,v,ix in data if v!=digest(solids[i][3]*1000) or ix!=digest(solids[i][4])]
   assert not err,(t,size,err)
   for rim in (10,12,8):
    p.click(f'[data-rim="{rim}"]')
    p.wait_for_function('twin.rim==='+str(rim))
    a=p.evaluate("""()=>{let v=twin.parts.find(p=>p.i===4).v;return [0,1].map(j=>{let r=v.filter((_,i)=>i%3===j);return Math.max(...r)-Math.min(...r)})}""")
    assert np.allclose(a,[200-2*rim,90-2*rim],atol=.001)
   print(t,f,'mesh and 3 rims OK')
  p.click('#reset');snap('home'+str(t))
  for key in ('evaFace','slotClip','filter','emptyClip'):
   scene(key);snap(key+str(t))
   if key=='filter':
    p.fill('#travel','616');p.wait_for_function('twin.s.sy===96');snap('lift'+str(t))
  p.click('#explode')
  for k in ['tray','base','air','housing','panel','all']:
   p.select_option('#group',k);p.wait_for_function('twin.scope==="'+k+'"')
   p.fill('#travel','76');p.wait_for_function('twin.progress===76')
   if k=='tray':snap('tray'+str(t))
  p.click('#home')
 p.click('#more');p.click('[data-option=upper][data-value="30105"]');p.click('#close')
 p.click('#pull');p.wait_for_function("twin.s.dx===135")
 p.click('#in');p.wait_for_timeout(300)
 pose="()=>[twin.ax,twin.ay,twin.zoom,twin.progress,twin.s.dx,document.getElementById('upper').value]"
 initial=p.evaluate(pose)
 assert initial[-1]=='30105'
 for r in (12,10,8):
  p.click(f'[data-rim="{r}"]');p.wait_for_function("twin.rim==="+str(r))
  assert p.evaluate(pose)==initial
 p.click('#detail');p.check('#markRim');snap('detail')
 for page in ('Preview','Filter','ThreeSides','SideEVA'):
  load(page+'.html')
  assert p.evaluate('twin.thick===20 && twin.rim===8'),page
  thick(30)
  p.click('[data-rim="12"]')
  p.wait_for_function('twin.thick===30 && twin.rim===12')
  p.reload()
  p.wait_for_function('window.twin?.thick===20 && twin.rim===8')
  print(page,'20 mm / 8 mm defaults OK')
 assert p.evaluate("twin.focus==='evaFace'")
 snap('Side')
 for w,h in [(390,844),(320,568),(844,390)]:
  p.set_viewport_size({'width':w,'height':h})
  for t in [20,30]:
   thick(t);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.querySelector("footer").getBoundingClientRect().bottom<=innerHeight+1')
  snap('Mobile'+str(w))
 assert not errors,errors
 print('PASS: 2 thicknesses, 3 rim widths, 10 assemblies, 6 explodes, 4 sizes')
 b.close()
