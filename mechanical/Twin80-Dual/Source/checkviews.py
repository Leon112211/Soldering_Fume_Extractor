from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
root=Path.cwd()
sys.path.insert(0,str(root/'test'))
os.chdir(root/'test')
from build import *
scratch=Path(str(root))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--enable-unsafe-swiftshader'])
 errors=[]
 p=b.new_page(offline=True,viewport={'width':1100,'height':818},device_scale_factor=1.5)
 p.on('pageerror',lambda er:(print('JS ERROR',er),errors.append(str(er))))
 p.set_default_timeout(6000)
 p.goto((root/'Exhaust.html').as_uri())
 p.wait_for_function("window.twin?.turn==='Right' && twin.outlet===125")
 p.screenshot(path=str(root/'outlet.png'),scale='css')
 for t in [20,30]:
  p.click(f'[data-depth="{t}"]');p.wait_for_function('twin.thick==='+str(t))
  for turn in ['Right','Up','']:
   p.click(f'#direction button[data-dir="{turn}"]')
   for d in (125,100,80,75):
    p.select_option('#sizePick',str(d))
    p.wait_for_function(f'twin.turn==="{turn}" && twin.outlet==={d}')
    data=p.evaluate("""async()=>{async function sha(a){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),x=>x.toString(16).padStart(2,'0')).join('')};return Promise.all(twin.list.map(async ([p])=>[p.i,await sha(p.v),await sha(p.ind)]))}""")
    f='Duct-'+str(d)+'-A.glb'
    solids=dict(zip(ids(f),read_glb(root/('test' if t==30 else 'twenty')/'GLB'/turn/f)))
    err=[i for i,v,ix in data if v!=digest(solids[i][3]*1000) or ix!=digest(solids[i][4])]
    assert not err and len(data)==134,(t,d,turn,err)
    print(t,d,turn or 'Rear','PASS')
    if t==20:
     p.locator('main').screenshot(path=str(scratch/f'twin85-k3-{turn or "Rear"}-{d}.png'))
 p.click('#more');p.click('#quickDir [data-dir=Right]');p.click('#close');p.wait_for_function("twin.turn==='Right'")
 p.click('#pull');p.fill('#travel','316');p.wait_for_function("twin.s.dx===226");p.screenshot(path=str(root/'pulled.png'),scale='css')
 p.click('#home')
 for w,h in [(390,844),(320,568),(844,390)]:
  p.set_viewport_size({'width':w,'height':h})
  p.click('#direction [data-dir=Up]')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth&&document.querySelector("footer").getBoundingClientRect().bottom<=innerHeight+1')
  p.screenshot(path=str(root/f'turn{w}.png'),scale='css')
 assert not errors
 b.close()
