const panel=$('panel'),slide=$('travel'),action=$('action'),group=$('group');
const poses={locate:'locate',gasket:'gasket',home:'front',explode:'explode',filter:'filter',leg:'leg',rear:'rear'};
const actions={mountFan:['风扇',100,0],mountBeam:['横梁',100,100],lowerPins:['下定位',100,100],lowerInlet:['进风口',100,0],lowerChamber:['负压腔',100,0],plugSite:['拉环',100,0],plugFit:['穿销',100,100],plugFree:['退销',100,100],mountLid:['顶盖',100,100],mountTrim:['饰板',100,0],mountSnap:['剖面',100,100],mountBase:['螺钉',100,100],locate:['定位孔',100,0],gasket:['外排 EVA',100,0],filter:['换芯',616,316],rear:['换板',100,100],explode:['拆解',100,100]};
let scene='home',view='front',normalLabels=false,pinLabels=true;
const moreButton=$('more'),moreHint=$('moreHint');
let morePinned=false,openMoreTimer=0,closeMoreTimer=0;
function cancelMoreTimers(){
 clearTimeout(openMoreTimer);clearTimeout(closeMoreTimer);
 openMoreTimer=closeMoreTimer=0;
}
function toggle(on,pin=false){
 cancelMoreTimers();
 if(!on&&trial)showOptions();
 const opening=on&&panel.hidden;
 if(opening)showOptions()
 if(!on&&!panel.hidden)inhibitHover=moreButton.matches(':hover');
 morePinned=on&&pin;
 panel.hidden=!on;
 if(!on)update();else if(opening)panel.scrollTop=0;
 moreButton.setAttribute('aria-expanded',String(on));
 moreButton.title=morePinned?'收起选项':on?'点击固定':'更多';
 moreHint.textContent=morePinned?'已固定':'点「更多」固定';
}
const slots={upper:'上壳',lower:'下壳',trim:'饰板',knob:'旋钮'};
const partSlot=new Map(Object.entries(colorParts).flatMap(([k,ids])=>ids.map(i=>[i,k])));
function fabric(k){return colors.get(quickValue(k)).value}
function contrast(k){return colors.get(dot(rgb(fabric(k)),[.21,.72,.07])>.56?'30105':'30106').value}
function paintModel(){
 for(const p of parts){
  const k=partSlot.get(p.t==='prior'?[0,61,62,99][p.i-190]:p.i);
  if(p.i===134||p.i===135)fitGrip(p,colors.get(quickValue('knob')).height===15);
  p.rgb=rgb(k?fabric(k):p.i===141?contrast('trim'):p.raw)
 }
 update()
}
function setMode(){
 [ax,ay]=cam[view].map(a=>a*D);
 zoom=1;panX=panY=0;
 $('angle').value='';update()
}
function sync(){
 if(action.hidden)return;
 const n=progress+(mode==='leg'?105:0);
 slide.value=n;
 $('pct').textContent=mode==='leg'?(progress===0?'收起':progress===105?'长脚':progress===-105?'短脚':Math.abs(Math.round(progress))+'°'):Math.round(n*100/slide.max)+'%';
 if(mode==='explode'&&scope==='base'){
  check('step',Math.round(n));
  $('gasketNote').textContent=n===0?'左后角 · 长短脚共用一根圆柱销':n<=46?'01  收平脚架，从内向外顶出圆柱销':n<=71?'02  抽回顶杆，取走销钉':'03  取下长短脚，挡肩与轴耳一体成型';
 }
 if(mode==='plug'){
  const {angle,drift}=plugPose(focus,n);
  const site=focus==='plugSite',free=focus==='plugFree';
  $('task').textContent=site?'拉环':free?'退销':'穿销';
  $('pct').textContent=site?Math.round(angle)+'°':(free?drift:44-drift).toFixed(1)+' mm';
  $('play').textContent=animation?'暂停':site?(n===100?'收回':'翻开'):free?(n===100?'演示退销':'继续退销'):(n===100?'演示穿销':'继续穿销');
  $('gasketNote').textContent=site?'端盖局部剖开 · 拉环绕直销翻转，销轴固定在端盖上':
   free?(drift<27.8?'先取出抽屉，托住拉环，从压配端向另一侧顶出直销':drift<39.95?'直销已脱离拉环 · 继续顶出':'取下直销 · 与四个脚架共用同一规格'):
   drift>11.85?'抽屉取出后，对齐拉环与端盖两侧轴孔，从左向右穿销':drift>0?'压入固定耳 · 托住端盖，缓慢压至居中':'全机同规格 5 根 · 拉环用 1 根，四角各 1 根';
  return
 }
 if(mode==='mount'){
  const names={mountFan:['装入','拆开'],mountBeam:['提盖','合盖'],mountLid:['提盖','合盖'],mountTrim:['装入','重播'],mountSnap:['装入','重播'],mountBase:['退钉','装入']};
  if(focus==='mountTrim')$('gasketNote').textContent=n<36?'01  对准上、下卡槽 · 先装空饰板':n<92?'02  沿面板法向直压，两个长扣依次向内让位':'03  双扣回弹锁住 · 再装按键和旋钮';
  if(focus==='mountSnap')$('gasketNote').textContent=n===100?mountNotes.mountSnap:'双扣剖面 · 从左向右直压，卡齿经过承台后回弹';
  $('play').textContent=animation?'暂停':names[focus][+(n===100)];
  return
 }
 if(mode==='locate'&&focus){
  $('play').textContent=animation?'暂停':n===100?'落座':'提起';
  $('gasketNote').textContent=focus==='lowerPins'?'下端四处定位 · 橙色为短柱，青色为下壳盲孔座':(focus==='lowerInlet'?'进风口 · 插入 3.65 mm':'负压腔 · 插入 1.75 mm')+' · 孔底余 0.35 mm';
  return
 }
 if(mode==='locate'){
  $('play').textContent=animation?'暂停':n===100?'合上外壳':'抬起上壳';
  $('gasketNote').textContent='橙色实心柱 Ø6 · 顶端 C0.5 · 根部 R0.8 · 青色孔位 Ø7.6';
  return
 }
 if(mode==='gasket'){
  $('task').textContent='Ø'+outlet+' · EVA';
  $('play').textContent=animation?'暂停':n===100?'贴回垫圈':'移开垫圈';
  $('gasketNote').textContent=n===0?'罩内侧  ·  1 mm 垫圈嵌入 0.8 mm，凸出 0.2 mm':'橙色为八枚 Ø5 磁铁，座孔 Ø5.10，免胶保持力待试装';
  return
 }
 $('play').textContent=animation?'暂停':n===+slide.max?'收回':mode==='explode'?'展开':'演示';
}
function stop(){
 cancelAnimationFrame(animation);animation=0;update()
}
function move(n){
 progress=n-(mode==='leg'?105:0);
 if(mode==='leg')leg=progress;
 update()
}
function fanNote(){
 $('gasketNote').textContent=$('harness').checked?'橙色 FAN1 · 青色 FAN2　｜　线长与插头为假设':'PCB 右侧 · FAN1 / FAN2 共用孔 14 × 21 mm · R2';
}
$('harness').onchange=()=>{fanNote();setMode()};
all('[data-cob]').forEach(btn=>btn.onclick=()=>go(btn.dataset.cob));
$('wires').onchange=()=>update();
all('[data-step]').forEach(b=>b.onclick=()=>{stop();move(+b.dataset.step)});
function edgeState(){
 $('beforeEdges').setAttribute('aria-pressed',String(beforeEdges));
 $('beforeEdges').textContent=beforeEdges?'看新版':'看改前';
 $('gasketNote').textContent=beforeEdges?'改前 · '+edgeFocus[scene][2].split(' · ')[0]+' · 蓝灰对比':'新版 · '+edgeFocus[scene][2]+' · 蓝灰对比';
 update()
}
$('beforeEdges').onclick=()=>{beforeEdges=!beforeEdges;edgeState()};
all('[data-loc]').forEach(b=>b.onclick=()=>go(b.dataset.loc));
all('[data-mount]').forEach(b=>b.onclick=()=>go(b.dataset.mount));
all('[data-plug]').forEach(b=>b.onclick=()=>go(b.dataset.plug));
let lastFoot='flexLong';
$('toFlex').onclick=()=>go(lastFoot);
function go(key){
 if(key==='flexShort'||key==='flexLong')lastFoot=key;
 if(key==='hinge'){group.value='base';key='explode'}
 stop();toggle(false);
 if(key==='gasket'&&!outlet){outlet=80;$('outlet').value='80'}
 const edges=Boolean(edgeFocus[key]);
 $('edgeTools').hidden=!edges;
 beforeEdges=false;
 const pads=key==='pads';
 if(pads)$('gasketNote').textContent='固定座与长脚各一片　·　40.4 × 9.4 × 1.5 mm　·　R2.85';
 const cob=key.startsWith('cob');
 $('cobTools').hidden=!cob;
 if(cob){
  if(!scene.startsWith('cob'))$('wires').checked=true;
  check('cob',key);
  $('wires').parentElement.hidden=key==='cobWide';
  $('gasketNote').textContent=({cobWide:'面对进风口 · 青色为右侧走线槽，中心距中线 55.8 mm',cob:'进风口右侧 · 净宽 3.6 mm，槽深 1.8 mm · 已隐藏上壳',cobCut:'通过单根引线的剖面 · 金色灯槽，青色进风口，灰色上壳',cobPath:'灯带右端 → 上壳过线孔 → H4 · 双线外径各 1 mm，插头未建模'})[key];
 }
 const isLand=key.startsWith('land')||key.startsWith('flex');
 $('landTools').hidden=!isLand;
 if(isLand){
   $('gasketNote').textContent=key.startsWith('flex')?'橙色高亮为脚臂自身的弹舌和卡点 · 舌厚 1.30 mm，凸起 0.52 mm':'青色为一体挡肩 · 高 0.22 mm · 单侧间隙 0.08 mm';
   all('#landTools [data-scene]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.scene===key));
 }
 const fan=key==='fanPass'||key==='fanWide';
 $('gasketNote').hidden=key!=='gasket'&&key!=='locate'&&!fan&&!cob&&!pads&&!isLand;
 $('fanTools').hidden=!fan;$('harness').checked=false;
 if(fan)fanNote();
 if(scope==='base')pinLabels=$('labels').checked;else normalLabels=$('labels').checked;
 scene=key;scope=key==='explode'?group.value:'all';
 $('labels').checked=scope==='base'?pinLabels:normalLabels;
 $('pinSteps').hidden=scope!=='base';
 if(scope==='base')$('gasketNote').hidden=false;
 focus=poses[key]?'':key;
 if(edges){
  $('gasketNote').hidden=false;
  all('#edgeTools [data-scene]').forEach(el=>el.setAttribute('aria-pressed',el.dataset.scene===key));
  edgeState()
 }
 const loc=['locate','lowerPins','lowerInlet','lowerChamber'].includes(key);
 $('locTools').hidden=!loc;
 if(loc){check('loc',key);$('gasketNote').hidden=false}
 const mount=!!mountNotes[key];
 const fitting=key==='mountFan'||key==='mountFanCut';
 $('mountTools').hidden=!mount||fitting;
 $('fanFitTools').hidden=!fitting;
 if(mount){
  check('mount',key);
  $('gasketNote').hidden=false;
  $('gasketNote').textContent=mountNotes[key]
 }
 const plug=key.startsWith('plug');
 document.querySelector('header strong span').textContent=plug?'Astra · 拉环穿销':fitting?'Astra · 风扇安装':'Astra · Flex';
 $('plugTools').hidden=!plug;
 if(plug){
  $('gasketNote').hidden=false;
  check('plug',key)
 }
 mode=loc?'locate':plug?'plug':mount?'mount':poses[key]?key:edges||fan||pads||cob||isLand||key==='evaFace'?'home':'filter';
 highlight=key==='slotClip';
 if(highlight||key==='filter'||(mode==='explode'&&scope==='tray')){
  $('gasketNote').hidden=false;
  $('gasketNote').textContent='青色为四侧海绵 · 1 mm 压至 0.7 mm · 前后无垫';
 }
 leg=pads?105:0;
 view=focus||(scope==='all'?poses[mode]:scope);
 $('home').setAttribute('aria-pressed',key==='home');$('explode').setAttribute('aria-pressed',mode==='explode');
 $('feetTools').hidden=key!=='leg'&&!pads;check('leg',leg);
 action.hidden=!actions[key];
 if(!action.hidden){
  const [name,limit,n]=actions[key];
  $('task').hidden=mode==='explode';group.hidden=mode!=='explode';
  $('task').textContent=name;slide.max=limit;
  slide.setAttribute('aria-label',name+'进度');move(n)
 }else progress=mount||key==='home'||edges||fan||cob||pads?0:key==='emptyClip'?616:316;
 setMode()
}
$('home').onclick=()=>go('home');
$('explode').onclick=()=>{group.value='all';go('explode')};
group.onchange=()=>go('explode');
// Hover previews the menu. A click takes ownership until explicit dismissal.
let draggedToMore=false;
cv.addEventListener('pointerup',e=>{
 if(e.pointerType!=='mouse')return;
 const r=moreButton.getBoundingClientRect();
 draggedToMore=e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom;
});
function enterMore(e){
 if(e.pointerType!=='mouse'||e.buttons||points.size||draggedToMore||inhibitHover)return;
 cancelMoreTimers();
 if(panel.hidden)openMoreTimer=setTimeout(()=>{
  openMoreTimer=0;
  if(!points.size&&!draggedToMore)toggle(true);
 },150);
}
moreButton.addEventListener('pointerenter',enterMore);
moreButton.addEventListener('mouseenter',e=>{
 if(!e.sourceCapabilities?.firesTouchEvents&&matchMedia('(any-hover:hover)').matches&&!openMoreTimer&&panel.hidden)
  enterMore({pointerType:'mouse',buttons:e.buttons});
});
// Embedded windows may gain focus while the cursor is already over the trigger.
moreButton.addEventListener('pointermove',e=>{
 if(panel.hidden&&!openMoreTimer&&!inhibitHover)enterMore(e)
});
let inhibitHover=false;
panel.addEventListener('pointerenter',cancelMoreTimers);
function leaveMore(e){
 inhibitHover=false;
 if(e.pointerType!=='mouse')return;
 draggedToMore=false;
 cancelMoreTimers();
 if(panel.hidden||morePinned)return;
 closeMoreTimer=setTimeout(()=>{
  closeMoreTimer=0;
  if(morePinned)return;
  toggle(false);
 },300);
}
for(const el of [moreButton,panel])el.addEventListener('pointerleave',leaveMore);
moreButton.onclick=e=>{
 toggle(!morePinned,true);
 if(morePinned&&e.detail===0)$('close').focus({preventScroll:true});
};
$('close').onclick=()=>{toggle(false);moreButton.focus({preventScroll:true})};
document.addEventListener('pointerdown',e=>{
 draggedToMore=false;
 cancelMoreTimers();
 if(!panel.hidden&&!panel.contains(e.target)&&!moreButton.contains(e.target))toggle(false);
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){
  if(!panel.hidden)$('close').click();
  else if(openMoreTimer)cancelMoreTimers();
  else go('home');
 }else if(e.key==='Tab'&&!panel.hidden&&!morePinned){
  toggle(true,true);
  if(!panel.contains(document.activeElement)){e.preventDefault();$('close').focus()}
 }
});
window.addEventListener('blur',()=>{
 draggedToMore=false;
 cancelMoreTimers();
 if(!morePinned&&!panel.contains(document.activeElement))toggle(false);
});
all('[data-scene]').forEach(b=>b.onclick=()=>go(b.dataset.scene));
$('labels').onchange=()=>{toggle(false);update()};
$('angle').onchange=e=>{
 const key=e.target.value;
 if(!key){setMode();return}
 [ax,ay]=cam[key].map(a=>a*D);panX=panY=0;zoom=1;update()
};
cv.addEventListener('pointermove',()=>{if(points.size)$('angle').value=''});
all('[data-leg]').forEach(btn=>btn.onclick=()=>{
 stop();
 const current=leg,goal=+btn.dataset.leg,ts=performance.now();
 check('leg',goal);
 function fold(now){
  const u=clamp((now-ts)/Math.max(1,Math.abs(goal-current)*7),0,1);
  leg=progress=u===1?goal:current+(goal-current)*(.5-.5*Math.cos(u*Math.PI));
  animation=u===1?0:requestAnimationFrame(fold);update()
 }
 animation=requestAnimationFrame(fold)
});
slide.oninput=()=>{stop();move(+slide.value)};
$('play').onclick=()=>{
 if(animation){stop();return}
 if((focus==='mountTrim'||focus==='mountSnap'||focus==='plugFit'||focus==='plugFree')&&+slide.value===100)slide.value=0;
 const start=performance.now(),a=+slide.value,b=a===+slide.max?0:+slide.max;
 const duration=Math.max(190,Math.abs(b-a)/slide.max*(mode==='plug'?4400:focus==='mountTrim'||focus==='mountSnap'?3800:scope==='base'?4800:mode==='filter'?3200:1950));
 function frame(now){
  const t=clamp((now-start)/duration,0,1);
  move(t===1?b:a+(b-a)*(.5-.5*Math.cos(t*Math.PI)));
  animation=t===1?0:requestAnimationFrame(frame)
 }
 animation=requestAnimationFrame(frame)
};
const prefKey='twin80.colors.v1';
function readColors(){
 try{
  const raw=JSON.parse(localStorage.getItem(prefKey));
  if(!raw||typeof raw!=='object')return defaults;
  const restored={...defaults};
  for(const id of Object.keys(slots)){
   if(Array.from($(id).options).some(o=>o.value===raw[id]))restored[id]=raw[id]
  }
  return restored
 }catch{return defaults}
}
for(const id of Object.keys(slots)){
 for(const [code,name,,height] of (id==='knob'?grips:palette)){
  $(id).add(new Option(height?name+' Ø15 × '+height+' mm':name+' '+code,code))
 }
 $(id).onchange=()=>showOptions()
}
function applyColors(prefs){for(const id of Object.keys(slots))$(id).value=prefs[id]}
applyColors(readColors());
$('outlet').onchange=e=>{outlet=+e.target.value;if(!outlet&&scene==='gasket'){go('home');return}if(scene==='home'){[ax,ay]=cam.back.map(a=>a*D);panX=panY=0;zoom=1;$('angle').value='back'}update()};
// Keep the selected values in the controls. Hover never writes to them.
const quick=$('quickConfig'),options=[];
let quickDirty=false,activeSlot='upper',quickView='upper',chosenView='upper',trial=null,returnCamera=null;
function drawQuick(){
 quickDirty=false;
 const saved=[mode,scope,focus,progress,leg,ax,ay,panX,panY,zoom,outlet];
 try{
  mode='home';scope='all';focus='';progress=leg=panX=panY=0;zoom=1;
  [ax,ay]=(quickView==='outlet'?cam.back:quickView==='knob'?[20,22]:cam.front).map(a=>a*D);
  outlet=+quickValue('outlet');
  draw(true);
 }finally{
  [mode,scope,focus,progress,leg,ax,ay,panX,panY,zoom,outlet]=saved;
 }
}
function quickValue(id){
 return trial?.dataset.option===id?trial.dataset.value:$(id).value;
}
function showOptions(btn=null){
 trial=btn;
 quickView=btn?.dataset.option||chosenView;
 const port=+quickValue('outlet');
 const code=quickValue(activeSlot);
 $('quickStatus').textContent=trial?'试看 · 点击选用':'当前组合';
 $('quickColors').textContent=slots[activeSlot]+' · '+colors.get(code).label;
 $('quickSpec').textContent=(activeSlot==='knob'?'Ø15 × '+colors.get(code).height+' mm':code)+'  /  '+(port?'外排 Ø'+port:'蜂窝板');
 for(const el of all('[data-slot]')){
  const k=el.dataset.slot;
  el.setAttribute('aria-pressed',k===activeSlot);
  el.firstChild.style.background='#'+fabric(k);
  el.title=slots[k]+' · '+$(k).selectedOptions[0].text;
 }
 for(const el of options){
  const selected=$(el.dataset.option).value===el.dataset.value;
  el.setAttribute('aria-pressed',String(selected));
  el.classList.toggle('try',el===btn&&!selected);
 }
 if(scene==='home'){
  if(btn&&!returnCamera)returnCamera=[ax,ay,panX,panY,zoom];
  if(returnCamera)[ax,ay,panX,panY,zoom]=returnCamera;
  if(btn){
   [ax,ay]=(quickView==='outlet'?cam.back:cam.front).map(a=>a*D);
   panX=panY=0;zoom=1;
  }else returnCamera=null;
 }
 outlet=scene==='gasket'&&!port?+$('outlet').value:port;
 quickDirty=true;
 paintModel();
}
function chooseOption(btn){
 const {option:id,value}=btn.dataset;
 if(id!=='outlet')feedback('');
 $(id).value=value;
 chosenView=id;showOptions();
 if(id==='outlet'&&scene==='gasket'&&!outlet){go('home');return}
 if(scene==='home'){
  const pose=id==='outlet'?'back':'front';
  [ax,ay]=cam[pose].map(a=>a*D);
  zoom=1;panX=panY=0;$('angle').value=pose;update();
 }
}
const buttons=document.createElement('div');
buttons.className='optionRow slots';
for(const [key,name] of Object.entries(slots)){
 const b=document.createElement('button');b.dataset.slot=key;b.append(document.createElement('i'),name);
 b.onclick=()=>{
  activeSlot=chosenView=key;
  $('bodyPalette').hidden=key==='knob';$('gripPalette').hidden=key!=='knob';
  for(const el of options){
   if(el.closest('#bodyPalette'))el.dataset.option=key==='knob'?'upper':key
  }
  showOptions()
 };
 buttons.append(b)
}
quick.append(buttons);
for(const id of ['upper','knob','outlet']){
 const row=document.createElement('div'),values=Array.from($(id).options);
 row.className='optionRow';row.style.setProperty('--count',values.length);
 row.setAttribute('role','group');row.setAttribute('aria-label',id==='outlet'?'排风':'材料色卡');
 if(id==='outlet'){const title=document.createElement('span');title.textContent='排风';row.append(title)}
 else {
  row.classList.add('palette');row.id=id==='knob'?'gripPalette':'bodyPalette';
  if(id==='knob'){row.hidden=true;row.setAttribute('aria-label','铝合金旋钮')}
 }
 for(const opt of values){
  const btn=document.createElement('button');
  btn.dataset.option=id;btn.dataset.value=opt.value;
  btn.setAttribute('aria-label',opt.text);btn.title=opt.text;
  if(id!=='outlet'){
   const chip=document.createElement('i');
   chip.style.background='#'+colors.get(opt.value).value;
   btn.className='color';btn.append(chip);
   if(id==='knob')btn.append(colors.get(opt.value).label);
  }else btn.textContent=opt.text;
  btn.onpointerenter=e=>{if(e.pointerType==='mouse'&&!e.buttons)showOptions(btn)};
  btn.onpointerleave=()=>{if(trial===btn)showOptions()};
  btn.onfocus=()=>{if(btn.matches(':focus-visible'))showOptions(btn)};
  btn.onblur=()=>{if(trial===btn)showOptions()};
  btn.onclick=()=>chooseOption(btn);
  row.append(btn);options.push(btn)
 }
 quick.append(row)
}
const prefTools=document.createElement('div');
prefTools.id='prefTools';
prefTools.innerHTML='<button id="restoreColors" title="清除已保存配色，恢复初始四种颜色">恢复初始</button><button id="saveColors" title="记住当前选中的四处配色">设为默认</button><span id="prefStatus" role="status" hidden></span>';
quick.insertBefore(prefTools,quick.lastElementChild);
function feedback(text){
 const area=$('prefStatus');area.hidden=!text;area.textContent=text
}
$('saveColors').onclick=()=>{
 chosenView=activeSlot;showOptions();
 const prefs=Object.fromEntries(Object.keys(slots).map(k=>[k,$(k).value]));
 try{
  const value=JSON.stringify(prefs);
  localStorage.setItem(prefKey,value);
  if(localStorage.getItem(prefKey)!==value)throw Error();
  feedback('已保存，下次打开此预览时生效')
 }catch{feedback('浏览器未允许本地保存，配色仅本次生效')}
};
$('restoreColors').onclick=()=>{
 applyColors(defaults);chosenView=activeSlot;showOptions();
 try{
  localStorage.removeItem(prefKey);
  feedback('已恢复初始配色')
 }catch{feedback('本次已恢复，浏览器未允许清除保存记录')}
};
new ResizeObserver(update).observe(cv);
paintModel();go(location.hash==='#base'?'leg':'home')
