"""From rebuilt twenty directory run with the path to the Dual release.
Pass --previous for the left-only release with the old Y19 detail crop.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from build import np, read_glb, digest, cad, entry, box, ids
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve()
old='--previous' in sys.argv[2:]
def upper(t):
 f=root/f'{t}mm'
 d=dict(zip(ids('Desktop-A.glb'),read_glb(f/'GLB/Desktop-A.glb'),strict=True))
 tri=np.frombuffer(next((f/'STL').glob('01*')).read_bytes(),offset=84,dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')])['v']
 e=np.max(abs(tri-d[61][3][d[61][4]]*1000))
 print('T',t,'STL vs GLB peak',e);assert e<.00005
 pairs={61:d[61],62:d[62]}
 for i,clip in [(224,box(86,111,-56,19 if old else 45,-32,-22)),(234,box(84,111,-55,19 if old else 45,-34,-10)),(220,box(82,99,52,69,79,87))]:
  obj=cad(d[61])^clip
  if i==224:obj-=cad(d[212])
  pairs[i]=entry(d[61],obj,'')
  print(i,obj.bounding_box())
 return {str(i):[digest(n[3]*1000),digest(n[4])] for i,n in pairs.items()}
expected={t:upper(t) for t in [20,30]}
print(expected,flush=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking','--enable-unsafe-swiftshader'])
 p=b.new_page(offline=True,viewport={'width':912,'height':1297})
 p.set_default_timeout(8000)
 p.on('pageerror',lambda e:print('JS ERROR',e))
 for f in sorted(root.glob('*.html')):
  p.goto(f.as_uri())
  p.wait_for_function("window.twin?.list.length>0")
  for t in [20,30]:
   if t!=p.evaluate('twin.thick'):p.locator(f'[data-depth="{t}"]').evaluate("b=>b.click()")
   p.wait_for_function(f'twin.thick==={t}')
   def verify():
    h=p.evaluate("""async()=>{async function sha(a){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),x=>x.toString(16).padStart(2,'0')).join('')};return Object.fromEntries(await Promise.all(twin.parts.filter(p=>[61,62,224,234,220].includes(p.i)).map(async p=>[p.i,[await sha(p.v),await sha(p.ind)]])))}""")
    assert h==expected[t],(f,t,h)
   if f.name=='Preview.html':
    p.click('#explode');p.fill('#travel','100');p.wait_for_function("twin.mode==='explode'&&twin.progress===100&&twin.list.some(([p])=>p.i===61)");verify()
    p.click('#more');p.click('[data-scene=mountBase]')
    for key,i in [('mountRib',234),('mountBoltCut',224)]:
     p.click('[data-mount='+key+']');p.wait_for_function(f'twin.list.some(([p])=>p.i==={i})');verify()
    p.click('#home')
    if not old:
     p.click('#more')
     p.click('[data-scene=inside]')
     for key in ('inside','insideLeft','insideRight'):
      p.click('[data-mount='+key+']')
      p.wait_for_function(f'twin.focus==="{key}"&&twin.list.length===1&&twin.list[0][0]===twin.parts.find(p=>p.i===61)')
      verify()
     print(t,'inside and both side views: original full node 61',flush=True)
     p.click('#home');p.click('#more');p.click('[data-scene=floor]')
     for key in ('floor','floorLeft','floorRight'):
      p.click('[data-mount='+key+']')
      p.wait_for_function(f'twin.focus==="{key}"&&twin.list.length===1&&twin.list[0][0]===twin.parts.find(p=>p.i===62)')
      verify()
     print(t,'lower overview and both walls: full node 62',flush=True)
     p.click('#home')
   verify()
   print(f.name,t,'61,62,224,234,220 mesh and index SHA match GLB and independent crops',flush=True)
 b.close()
