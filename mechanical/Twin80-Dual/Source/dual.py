"""Create one offline viewer, with two sets of geometry in the same coordinate system."""
from pathlib import Path
import re,base64,gzip,json
def change(x,old,new):
 assert old in x,old
 return x.replace(old,new)
def meshpage(d):
 s=(d/'Preview.html').read_text()
 raw=gzip.decompress(base64.b64decode(s.split('id="asset" type="application/octet-stream">')[1].split('</script>')[0]))
 q=s.split('const parts=')[1].split('.map(([i,t,name,g,c,n,m])')[0]
 meta=json.loads(q)
 off=0;rows=[]
 for node in meta:
  n=4*sum(node[-2:])
  rows.append((node,raw[off:off+n]));off+=n
 assert len(raw)==off
 return s,rows
def pad_colors(s):
 # Extend the shared Flex viewer here so its original inputs stay unchanged.
 s=change(s,'<select id="knob"></select></label>',
          '<select id="knob"></select></label><label>脚垫<select id="pad"></select></label>')
 s=change(s,"knob:'旋钮'}","knob:'旋钮',pad:'脚垫'}")
 s=change(s,'const colors=new Map([...palette,...grips]',"""// Keep pad codes distinct from the knob and filament palettes.
const padPalette=[['padIvory','乳白色','DED5C7'],['padGray','灰色','86878B'],['padBlack','黑色','141318']];
colorParts.pad=[67,68,69,70,91,92,93,94,95,96,97,98];
defaults.pad='padBlack';
const colors=new Map([...palette,...grips,...padPalette]""")
 # Folded and deployed contact pads must keep their material in the leg view.
 s=change(s,"  if(mode==='leg'&&((s.legAngle===0&&p.g==='footheel')||(s.legAngle===105&&p.g==='footpadL')||(s.legAngle===-105&&p.g==='footpadS')))c=[.03,.68,.50];\n",'')
 s=change(s,"(id==='knob'?grips:palette)","(id==='pad'?padPalette:id==='knob'?grips:palette)")
 s=change(s,"new Option(height?", "new Option(id==='pad'?name:height?")
 # Inline the controls at build time. The finished viewer has no network dependencies.
 here=Path(__file__).parent
 start=s.index('function quickValue(id){')
 end=s.index("const dirRow=document.createElement",start)
 s=s[:start]+(here/'finishes.js').read_text()+'\n'+s[end:]
 s=change(s,'</style>',(here/'finishes.css').read_text()+'\n</style>')
 s=change(s," chosenView=activeSlot;showOptions();"," showOptions();")
 s=change(s,'恢复初始四种颜色','恢复初始配色')
 s=change(s,'记住当前选中的四处配色','记住当前选中的五处配色')
 # Frame the front left fixed pad in the thumbnail. Only rotate the full
 # assembly on the home screen, never disturb a detail view or animation.
 s=change(s,"if(quickView==='knob'){center=", """if(quickView==='pad'){center=[-65,-63,92.6];spanX=57;spanY=38}
  if(quickView==='knob'){center=""")
 s=change(s,"quickView==='rim'?cam.flat:", "quickView==='pad'?cam.pads:quickView==='rim'?cam.flat:")
 return s

def combine(t20,t30,out):
 s,m20=meshpage(t20);_,m30=meshpage(t30)
 assert len(m20)==len(m30)
 meta=[];raw=bytearray()
 for k,((a,r),(b,w)) in enumerate(zip(m20,m30)):
  assert a[:2]==b[:2]
  if r!=w or a!=b:
   meta.append([k,*b]);raw.extend(w)
 extended=json.loads((t20/'turns.json').read_text())
 assert extended==json.loads((t30/'turns.json').read_text()) and len(extended)==8
 for tag,buf in extended:
  meta.append([-1,*tag]);raw.extend(base64.b64decode(buf))
 print('Switchable meshes:',[row[1] for row in meta])
 data=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
 s=change(s,'Twin80 Astra Flex · 一体负压腔与后装风扇','Twin80 · 整机预览 · 流线进风口 · 8 / 10 / 12 mm 飞边')
 s=change(s,'</style>', '''#depthSwitch{border:0;padding:0;margin:0;display:flex;align-items:center;gap:2px;background:#edf3f4;border-radius:10px}
#depthSwitch button{font-size:13px;padding:0 10px}
@media(max-width:760px){header{grid-template-columns:auto 1fr auto;gap:6px}nav{gap:1px;justify-self:center}nav button,#depthSwitch button{padding:0 7px;font-size:12px}header strong{font-size:14px}}
@media(max-width:400px){header{padding:8px 6px 2px;gap:3px}header strong{font-size:12px;letter-spacing:-.5px}nav button,#depthSwitch button{padding:0 5px}#more{min-width:30px;padding:0 5px}}
#rimPanel{display:grid;grid-template-columns:42px repeat(3,1fr);gap:5px;align-items:center;font-size:13px}
#rimPanel button{display:flex;gap:2px;flex-direction:column;font-size:12px;padding:4px;background:#edf3f4}
#rimPanel button[aria-pressed=true]{background:var(--accent)}
#rimPanel button:hover{box-shadow:inset 0 0 0 1px #00ad95}
#rimPanel svg{width:54px;height:24px;stroke:none}
#rimPanel .paper{fill:url(#paperPattern)}
#installed{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;gap:8px 15px;padding:8px 6px 4px}
#installed .bar{padding:3px;gap:2px;border-radius:12px}
#installed button{font-size:13px;min-height:32px}
#installed b{padding:0 8px;font-size:13px}
#readout{color:#426070;font-size:13px;font-variant-numeric:tabular-nums}
#installed label{font-size:13px;cursor:pointer}
#installed input{accent-color:var(--accent)}
@media(max-width:800px){#installed{gap:4px 9px}#installed b,#installed button{padding:0 6px;min-width:0;font-size:12px}#readout,#installed label{font-size:12px}#installed b{display:none}}
@media(max-width:600px){header strong{font-size:13px}header strong span{display:none}#installed{padding-top:4px}#installed button{min-height:29px;padding:0 5px}#installed .bar{padding:2px}#installed{gap:4px 6px}#installed b{display:inline}#installed label{margin:0}#installed input{margin:0}}
@media(max-width:370px){header strong,#installed b{display:none}header{display:flex;justify-content:space-evenly}#installed button{padding:0 4px}}
@media(max-height:460px){#installed{padding:2px;gap:4px}#installed b,#readout{display:none}#installed button{padding:0 5px;min-height:24px}}
</style>''')
 s=s.replace('Astra · Flex','Dual')
 s=change(s,'COB 线槽','COB 直贴')
 s=change(s,'>灯槽</button>','>右端出线</button>')
 s=change(s,'面对进风口 · 青色为右侧走线槽，中心距中线 55.8 mm','100 × 3 mm COB 居中贴在上沿内斜面，焊线端朝右')
 s=change(s,'进风口右侧 · 净宽 3.6 mm，槽深 1.8 mm · 已隐藏上壳','双线从右端小孔穿出，沿进风口与上壳间隙布置')
 s=change(s,'通过单根引线的剖面 · 金色灯槽，青色进风口，灰色上壳','贴合剖面 · 黄色 COB 直贴青色进风口，灰色为上壳')
 s=change(s,'[0,1,2,24,154,155]','[0,24,154,155]')
 s=change(s,"focus==='cobCut'&&(p.i!==164||$('wires').checked)","focus==='cobCut'")
 s=change(s,"parentElement.hidden=key==='cobWide'","parentElement.hidden=['cobWide','cobCut'].includes(key)")
 s=change(s,"if(focus==='cobWide')return i===0?", "if(focus==='cobWide')return [0,24].includes(i)?")
 s=change(s,'cobWide:[0,72],cob:[23,64],cobCut:[-90,4]', 'cobWide:[0,-24],cob:[-24,-28],cobCut:[-85,-5]')
 s=change(s,'cobWide:[[0,41,90],228,95],cob:[[55.8,45,102],44,40],cobCut:[[56.6,47,102],52,34]', 'cobWide:[[0,40,110],148,43],cob:[[51,41,110],30,19],cobCut:[[47,43,110],29,16]')
 thumbs=''.join(f'<button data-brim="{b}" title="净开口 {200-2*b} × {90-2*b} mm"><svg viewBox="0 0 200 90" aria-hidden="true"><rect width="200" height="90" rx="5" fill="#8897a0"/><rect class="paper" x="{b}" y="{b}" width="{200-2*b}" height="{90-2*b}"/></svg>{b} mm</button>' for b in (8,10,12))
 panel='''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><pattern id="paperPattern" width="8" height="90" patternUnits="userSpaceOnUse"><rect width="8" height="90" fill="#202e34"/><rect width="2" height="90" fill="#58656a"/></pattern></defs></svg><div id="rimPanel" role="group" aria-label="飞边尺寸"><b>飞边</b>'''+thumbs+'</div>'
 s=change(s,'</div></section>', '</div>'+panel+'</section>')
 s=change(s,' if(!on&&trial)showOptions();',' if(!on&&rim!==pickedRim)selectRim(pickedRim);\n if(!on&&trial)showOptions();')
 s=change(s,"quickView==='outlet'?cam.back:quickView==='knob'?", "quickView==='rim'?cam.flat:quickView==='outlet'?cam.back:quickView==='knob'?")
 s=change(s,'<main><canvas','''<div id="installed">
<div class="bar" role="group" aria-label="飞边宽度"><b>飞边</b><button data-rim="8">8 mm</button><button data-rim="10">10 mm</button><button data-rim="12">12 mm</button></div>
<div class="bar" role="group" aria-label="整机视角"><button id="faceOn">正面</button><button id="angled">斜视</button><button id="detail">放大</button><button id="pull">抽拉</button></div>
<label><input id="markRim" type="checkbox">高亮飞边</label><span id="readout"></span></div>
<main><canvas''')
 s=change(s,'<nav aria-label="模型显示">','''<nav aria-label="模型显示"><div role="group" id="depthSwitch" aria-label="滤芯厚度"><button data-depth="20">20 mm</button><button data-depth="30">30 mm</button></div>''')
 s=change(s,"if(offset!==buf.byteLength)","""const choices = [];
const moreData = Uint8Array.from(atob('ALT_BYTES'), c=>c.charCodeAt(0));
const moreBuf=await new Response(new Blob([moreData]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
let at=0;
for (const [k,i,t,name,g,c,n,m] of ALT_META) {
 const a=parts[k], v=new Float32Array(moreBuf,at,n),ind=new Uint32Array(moreBuf,at+4*n,m);
 const b={i,t,name,g,v,ind,raw:c,rgb:rgb(c),rest:v.slice()};
 at+=4*(n+m);
 if(k<0)parts.push(b);else choices.push([k,a,b]);
}
if(at!==moreBuf.byteLength)throw Error('备用网格不完整');
let thick=20,rim=8,pickedRim=8;
const pinTravel=()=>thick===30?50:44;
if(offset!==buf.byteLength)""".replace('ALT_BYTES',data).replace('ALT_META',json.dumps(meta,ensure_ascii=False)))
 s=change(s,'for(let p of parts){\n  p.vao','for(let p of [...parts,...choices.map(a=>a[2])]){\n  p.vao')
 s=change(s,"paintModel();go(location.hash==='#base'?'leg':'home')","""// The manufacturing mesh has an 8 mm rim. Always deform from that stock mesh.
function fitRim(){
 const width=200-2*rim,height=90-2*rim;
 for(const p of parts){
  if(p.i!==3&&p.i!==4)continue;
  const {v,rest}=p;
  v.set(rest);
  if(rim!==8)for(let j=0;j<v.length;j+=3){
   if(p.i===3&&Math.abs(rest[j])>92.01)continue;
   v[j]=rest[j]*width/184;
   v[j+1]=2.75+(rest[j+1]-2.75)*height/74;
  }
  p.name=p.i===3?'滤芯硬框 200 × 90 × '+thick+' · 飞边 '+rim+' mm':'褶纸示意 · '+width+' × '+height+' mm';
  if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,p.vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,v)}
 }
 check('rim',rim);check('brim',rim);
 $('readout').textContent='开口 '+width+' × '+height+' mm'+(rim===8?' · 现版':' · 对比');
 quickDirty=true;
}
function selectRim(value,commit=false){
 if(commit)pickedRim=value;
 rim=value;fitRim();noteSize();update()
}
for(const b of all('[data-rim]'))b.onclick=()=>selectRim(+b.dataset.rim,true);
for(const btn of all('[data-brim]')){
 const choose=commit=>{quickView='rim';selectRim(+btn.dataset.brim,commit)};
 btn.onpointerenter=e=>{if(e.pointerType==='mouse'&&!e.buttons)choose(false)};
 btn.onpointerleave=()=>{if(rim!==pickedRim)selectRim(pickedRim)};
 btn.onclick=()=>choose(true)
}
$('markRim').onchange=()=>{quickDirty=true;update()};
$('faceOn').onclick=()=>go('home');
$('angled').onclick=()=>{go('home');ax=12*D;ay=7*D;update()};
$('detail').onclick=()=>{
 go('home');zoom=2.6;draw();
 panX=scale*62;panY=-scale*44;update()
};
$('pull').onclick=()=>{go('filter');move(225);ax=12*D;ay=7*D;update()};
function applyDepth(value,init=false){
  if(!init){stop();toggle(false)}
  thick=value;
  for(const [k,a,b] of choices)parts[k]=value===20?a:b;
  for(const b of all('[data-depth]'))b.setAttribute('aria-pressed',String(+b.dataset.depth===value));
  fitRim();paintModel();
  if(!init){sync();noteSize();update()}
}
for(const b of all('[data-depth]'))b.onclick=()=>applyDepth(+b.dataset.depth);
function noteSize(){
 const el=$('gasketNote');
 if(scene==='evaFace'||scene==='eva'){
  el.hidden=false;el.textContent='EVA-001 上下各 3.30 mm · 含胶 1 mm · 闭合 0.75 mm（25%） · 外宽 '+(thick===30?'49.90':'39.90')+' mm';
 }else if(scene==='slotClip'||scene==='filter'||(mode==='explode'&&scope==='tray')){
  el.hidden=false;el.textContent='滤芯 200 × 90 × '+thick+' mm　·　飞边 '+rim+' mm　·　净开口 '+(200-2*rim)+' × '+(90-2*rim)+' mm';
  el.textContent+=thick===20?' ｜ EVA-002 米乐奇黑色低密度轻弹单面背胶海绵 · 宽 20 mm / 标厚 3 mm · 每芯 600 mm · 单侧仅 0.70 mm，需压缩约 77%，待试贴试抽拉':' ｜ 四侧条宽 30 mm · 含胶厚 1 mm · 单侧 0.70 mm';
 }
}
const hash=location.hash.slice(1).split('-');
applyDepth(hash[0]==='30'?30:20,true);
go(hash[0]==='base'?'leg':['filter','slotClip','evaFace','eva','emptyClip'].includes(hash[1])?hash[1]:'home')""")
 s=change(s,' setMode()\n}', ' noteSize();setMode()\n}')
 s=change(s,'drift:44*','drift:pinTravel()*')
 s=change(s,'drift:44-drift','drift:pinTravel()-drift')
 s=change(s,'drift<39.95','drift<(thick===30?44.95:39.95)')
 s=change(s,'i===26?44:0','i===26?pinTravel():0')
 s=change(s,'site?85:50+s.plug.drift','site?91:62+s.plug.drift')
 s=change(s,'2.175,44.5','2.25,44.5')
 s=change(s,'evaFace:[76,5]','evaFace:[83,4]')
 s=change(s,'evaFace:[[105.25,2.25,44.5],100,119]','evaFace:[[105.25,2.25,44.5],96,130]')
 s=change(s,'const {z,e,dx,sy,net,shell,lid,wind,E,air,whole}=s,{i,g}=p;', 'const {z,e,dx,sy,net,shell,lid,wind,E,air,whole}=s,{i,g}=p;')
 s=change(s,'window.twin={mode,','window.twin={rim,thick,mode,')
 s=change(s,"home:'front',explode:","home:'flat',explode:")
 s=change(s,"  list.push([p,move,c]);","  if(p.i===3&&$('markRim').checked)c=rgb('FF9929');\n  list.push([p,move,c]);")
 s=change(s,'uniform float fillLight;', 'uniform float fillLight; uniform float filterExtra;')
 s=change(s,'pan color clipX fillLight finish','pan color clipX fillLight filterExtra finish')
 s=change(s,'gl.uniform1f(u.fillLight,light);','gl.uniform1f(u.fillLight,light);gl.uniform1f(u.filterExtra,(thick-20)*.5);')
 s=change(s,'44.875,16.95','47.35,16.95+filterExtra')
 s=change(s,'abs(localP.z-44.5)>=10.999','abs(localP.z-44.5)>=10.999+filterExtra')
 s=change(s,'abs(localP.z-45.01)/8.39','abs(localP.z-44.5-.51*(1.+filterExtra/10.))/(8.39*(1.+filterExtra/10.))')
 s=change(s,'<button data-scene="evaFace">侧口 EVA</button>', '<button data-scene="evaFace">侧口 EVA</button>')
 s=change(s,'金色为 M3 平垫圈','金色为 304 平垫 Ø3.5 × Ø8 × 0.8 mm')
 s=change(s,'螺尖余 1.2 mm','入柱 9.7 mm · 螺尖余 1.5 mm')
 s=change(s,'38.9,-39.75','38.9,-39.9')
 s=change(s,'M3 平垫圈 · 厚 0.5 mm','304 平垫圈 · 厚 0.8 mm')
 s=s.replace('盘头自攻','圆柱头自攻').replace('试孔 Ø2.5 深','底孔 Ø3.0 mm，深').replace('内六角对边 2 ·','内六角对边 2.5 mm ·')
 s=s.replace('从右往左 · 内六角圆柱头自攻 Ø3 × 50 ·','304 圆柱头自攻 M3 × 50 mm · 对边 2.5 mm ·').replace('机底向上 · 内六角圆柱头自攻 Ø3 × 30 · 头下长 30 mm','机底向上 · 304 圆柱头自攻 M3 × 30 mm · 头径 5.2 mm，头厚 3 mm')
 s=s.replace('平底沉孔 Ø6.8 ·','平底沉孔 Ø6.8 mm ·').replace('深 11.2 ·','深 11.2 mm ·').replace('深 11.5 ·','深 11.5 mm ·').replace('风扇孔 Ø4.4 ·','风扇孔 Ø4.4 mm ·')
 s=change(s,"if(mode==='gasket'&&p.i===145)c=rgb('E59540');","if(mode==='gasket'&&p.i===145)c=rgb('158595');if(mode==='gasket'&&p.i===144)c=rgb('FF8B16');")
 s=change(s,'橙色为八枚 Ø5 磁铁，座孔 Ø5.10，免胶保持力待试装','橙色 A10 上下各 3 mm · 孔外 2 mm · 上角 C1 · 槽深 0.70 mm（30%） · 青色为八枚磁铁')
 s=change(s,'罩内侧  ·  1 mm 垫圈嵌入 0.8 mm，凸出 0.2 mm','A10 宽 204.80 mm · 上下各 3 mm · 孔外 2 mm · 含胶厚 1 mm，槽深 0.70 mm（30%）')
 s=change(s,"'eva','emptyClip'].includes(hash[1])","'eva','emptyClip','gasket','pads','cob','cobWide','cobPath','cobCut','mountBeam'].includes(hash[1])")
 s=change(s,"let outlet=0","let turn='',outlet=0")
 s=change(s,"p.t===(outlet?String(outlet):'default')","p.t===(outlet?turn+String(outlet):'default')")
 s=change(s,"window.twin={rim","window.twin={turn,rim")
 s=change(s,'</style>', '''#direction{display:flex;justify-content:center;align-items:center;gap:5px;flex-wrap:wrap;margin:2px 0}
#direction button,#direction select,#quickDir button{font-size:13px;min-height:31px;background:#fff;border:1px solid var(--border);padding:0 9px}
#direction button[aria-pressed=true],#quickDir button[aria-pressed=true]{background:var(--accent)}
#quickDir{display:grid;grid-template-columns:41px repeat(3,1fr);align-items:center;gap:4px;font-size:13px}
#quickDir button{padding:0 3px}
#dirnote{font-size:12px;color:#436470}
@media(max-width:610px){#direction button,#direction select{font-size:12px;padding:0 5px}#dirnote{width:100%;text-align:center}}
@media(max-height:485px){#dirnote{display:none}#direction button,#direction select{min-height:26px}}
</style>''')
 buttons='''<button data-dir="">后出 12°</button><button data-dir="Up">垂直向上</button><button data-dir="Right">水平向右</button>'''
 s=change(s,'<main><canvas','''<div id="direction" hidden><select id="sizePick" aria-label="外排管径"><option value="75">Ø75 mm</option><option value="80">Ø80 mm</option><option value="100">Ø100 mm</option><option value="125">Ø125 mm</option></select>'''+buttons+'''<span id="dirnote"></span></div><main><canvas''')
 s=change(s,'const prefTools=document.createElement', '''const dirRow=document.createElement('div');
dirRow.id='quickDir';
dirRow.innerHTML='<span>朝向</span>'''+buttons+'''';
const prefTools=document.createElement''')
 s=change(s,"quick.insertBefore(prefTools,quick.lastElementChild);",'''quick.insertBefore(prefTools,quick.lastElementChild);
quick.append(dirRow);
function displayDir(){
 $('direction').hidden=!outlet||!['home','rear','gasket','filter','explode'].includes(scene);
 if(outlet)$('sizePick').value=String(outlet);
 check('dir',turn);
 $('dirnote').textContent=turn==='Right'?'面对正面向右 · 管口离桌 '+({75:'32.1',80:'30.6',100:'24.6',125:'19.1'}[outlet]||'')+' mm（收脚）':turn==='Up'?'管口垂直向上 · 软管需独立支撑':'向后上仰 12°';
}
function chooseDir(t,size=outlet||80){
 turn=t;outlet=+size;$('outlet').value=String(outlet);
 chosenView='outlet';quickDirty=true;
 if(scene==='home'){
   [ax,ay]=(turn==='Right'?[126,19]:turn==='Up'?[121,20]:cam.back).map(a=>a*D);
   zoom=1;panX=panY=0;
 }
 if(!panel.hidden)showOptions();
 displayDir();update()
}
for(const b of all('[data-dir]')) b.onclick=()=>chooseDir(b.dataset.dir);
$('sizePick').onchange=e=>chooseDir(turn,+e.target.value);
''')
 s=change(s,' relative=mul(center,-1);render(list);tag(list,s);sync();',' relative=mul(center,-1);render(list);tag(list,s);sync();')
 s=change(s,'function draw(mini=false){','function draw(mini=false){if(!mini)displayDir();')
 s=change(s,'low=-63.7','low=-64.2')
 s=change(s,'固定座与长脚各一片　·　40.4 × 9.4 × 1.5 mm　·　R2.85','PAD-003 · 40.4 × 9.4 mm · R3.00 · 含胶 2 mm · 长脚居中')
 s=change(s,"check('leg',goal);","""check('leg',goal);
 if(focus==='pads')$('gasketNote').textContent=goal<0
  ?'PAD-002 · 23.8 × 9.8 mm · 含胶 2 mm · R3.00 · 居中'
  :'PAD-003 · 40.4 × 9.4 mm · R3.00 · 含胶 2 mm · '+(goal>0?'长脚居中':'固定座远离轴外移 0.15 mm');""")
 s=change(s,"port?'外排 Ø'+port","port?(turn==='Right'?'右出':turn==='Up'?'上出':'后出')+' Ø'+port")
 s=change(s,"quickView==='outlet'?cam.back","quickView==='outlet'?(turn?[126,19]:cam.back)")
 s=change(s,"const pose=id==='outlet'?'back':'front';","const pose=id==='outlet'?'back':'front';")
 s=change(s,"[ax,ay]=cam[pose].map", "[ax,ay]=(id==='outlet'&&turn?[126,19]:cam[pose]).map")
 s=change(s,"hash[1]:'home')", "hash[1]:'home');if(hash[1]==='right'||hash[1]==='up')chooseDir(hash[1]==='up'?'Up':'Right',[75,80,100,125].includes(+hash[2])?+hash[2]:125)")
 s=change(s,"if(p.i===213&&", "if(p.i===213&&thick===30&&")
 s=change(s,"青色为四侧海绵 · 1 mm 压至 0.7 mm · 前后无垫","四侧按 0.70 mm 空间示意，前后无垫")
 # Free recovery is limited by the actual separation, measured from the bonded face.
 s=change(s,'bonded at -51.8','bonded at -51.7')
 s=change(s,'Math.min(.2,-(shift(p,s)','Math.min(.3,-(shift(p,s)')
 s=change(s,'Math.min(.2,pull)','Math.min(.3,pull)')
 s=change(s,'Math.min(.15,s.dx)',"Math.min(.25,['evaFace','eva','evaParts'].includes(focus)?1:s.dx)")
 s=change(s,'(.85+a)/.85','(.75+a)/.75')
 s=change(s,'青色横梁随磁吸顶盖提起 · 两端及机背各留 0.30 mm · 后板隐藏','橙色后窗斜角和青色横梁随 03 顶盖提起 · 柱顶和后板各留 0.30 mm · 后板隐藏')
 s=change(s,'if(finish==19 && localP.z < -47.001 && localP.y>64.999 && abs(localP.x)<92.201){','if(finish==19 && localP.z < -47.001 && abs(localP.x)>92.2){ col=vec3(1.,.40,.045)*(.62+.46*key+.17*bounce); } else if(finish==19 && localP.z < -47.001){')
 s=pad_colors(s)
 from inside import add
 s=add(s,change)
 from lower_view import add as add_lower
 s=add_lower(s,change)
 (out/'Exhaust.html').write_text(s.replace('const hash=location.hash.slice(1).split','const hash=(location.hash.slice(1)||"20-right-125").split'))
 (out/'Preview.html').write_text(s)
 for fn,key in [('Lower','floor'),('Pads','pads'),('SideEVA','evaFace'),('ThreeSides','slotClip'),('Filter','filter')]:
  if fn=='Lower':
   (out/'Lower.html').write_text(s.replace('const hash=location.hash.slice(1).split','const hash=(location.hash.slice(1)||"20-floor").split').replace('Twin80 · 整机预览 · 流线进风口 · 8 / 10 / 12 mm 飞边','Twin80 · 02 下壳内侧 · T20 / T30'))
   continue
  (out/(fn+'.html')).write_text(s.replace("const hash=location.hash.slice(1).split('-');","const hash=(location.hash.slice(1)||'20-"+key+"').split('-');"))
if __name__=='__main__':combine(Path('twenty'),Path('test'),Path('.'))
