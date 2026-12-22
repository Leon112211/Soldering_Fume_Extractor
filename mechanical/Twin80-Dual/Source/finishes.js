// Five keys per finish, using the exact codes in the viewer's material lists.
const finishes = [
 {name:'原厂瓷白',values:{...defaults}},
 {name:'石墨黑',values:{upper:'30105',lower:'30107',trim:'30105',knob:'silver',pad:'padBlack'}},
 {name:'雾海蓝',values:{upper:'30108',lower:'30603',trim:'30106',knob:'blue',pad:'padGray'}},
 {name:'松石绿',values:{upper:'30503',lower:'30503',trim:'30403',knob:'gold',pad:'padIvory'}},
 {name:'暖沙橙',values:{upper:'30403',lower:'30800',trim:'30301',knob:'gunmetal',pad:'padIvory'}}
];
const keys=Object.keys(slots);
function quickValue(id){
 const data=trial?.dataset;
 if(data?.preset!==undefined && keys.includes(id))return finishes[data.preset].values[id];
 return data?.option===id?data.value:$(id).value;
}
function showOptions(btn=null){
 trial=btn;
 const preview=finishes[btn?.dataset.preset];
 const current=finishes.find(f=>keys.every(k=>$(k).value===f.values[k]));
 quickView=preview?'finish':btn?.dataset.option||chosenView;
 const port=+quickValue('outlet');
 const slot=quickView==='pad'?'pad':activeSlot;
 const code=quickValue(slot);
 const spec=slot==='pad'?'含胶 2 mm':slot==='knob'?'Ø15 × '+colors.get(code).height+' mm':code;
 const outletName=port?(turn==='Right'?'右出':turn==='Up'?'上出':'后出')+' Ø'+port:'蜂窝板';
 $('quickStatus').textContent=trial?'试看 · 点击选用':'当前组合';
 $('quickColors').textContent=quickView==='finish'?(preview||current)?.name||'自定义':slots[slot]+' · '+colors.get(code).label;
 $('quickSpec').textContent=(quickView==='finish'?thick+' mm':spec)+'  /  '+outletName;
 $('finishName').textContent=current?'已选 · '+current.name:'自定义';
 for(const el of all('[data-preset]')){
  el.setAttribute('aria-pressed',finishes[el.dataset.preset]===current);
  el.classList.toggle('try',el===btn);
 }
 for(const el of all('[data-slot]')){
  const k=el.dataset.slot;
  el.setAttribute('aria-pressed',k==='pad'?chosenView==='pad':k===activeSlot);
  el.firstChild.style.background='#'+fabric(k);
  el.title=slots[k]+' · '+$(k).selectedOptions[0].text;
 }
 for(const el of options){
  const selected=$(el.dataset.option).value===el.dataset.value;
  el.setAttribute('aria-pressed',selected);
  el.classList.toggle('try',el===btn&&!selected);
 }
 // A finish only repaints. Keep the exact camera, scene and all specifications.
 if(scene==='home'){
  if(btn&&!returnCamera)returnCamera=[ax,ay,panX,panY,zoom];
  if(returnCamera)[ax,ay,panX,panY,zoom]=returnCamera;
  if(!btn)returnCamera=null;
  else if(!preview){
   [ax,ay]=(quickView==='pad'?cam.under:quickView==='outlet'?(turn?[126,19]:cam.back):cam.front).map(a=>a*D);
   panX=panY=0;zoom=1;
  }
 }
 outlet=scene==='gasket'&&!port?+$('outlet').value:port;
 quickDirty=true;
 paintModel();
}
function chooseOption(btn){
 const {option:id,value,preset}=btn.dataset;
 if(id!=='outlet')feedback('');
 if(preset!==undefined){
  applyColors(finishes[preset].values);
  chosenView='finish';showOptions();return
 }
 $(id).value=value;
 chosenView=id;showOptions();
 if(id==='outlet'&&scene==='gasket'&&!outlet){go('home');return}
 if(scene==='home'){
  const pose=id==='pad'?'under':id==='outlet'?'back':'front';
  [ax,ay]=(id==='outlet'&&turn?[126,19]:cam[pose]).map(a=>a*D);
  zoom=1;panX=panY=0;$('angle').value=pose;update();
 }
}
function previewEvents(btn){
 btn.onpointerenter=e=>{if(e.pointerType==='mouse'&&!e.buttons)showOptions(btn)};
 btn.onpointerleave=btn.onblur=()=>{if(trial===btn)showOptions()};
 btn.onfocus=()=>{if(btn.matches(':focus-visible'))showOptions(btn)};
 btn.onclick=()=>chooseOption(btn);
}
function colorChip(code){
 const chip=document.createElement('i');
 chip.style.background='#'+colors.get(code).value;
 chip.setAttribute('aria-hidden','true');
 return chip
}
const title=document.createElement('div');
title.id='finishTitle';
title.innerHTML='<b>成品配色</b><span id="finishName"></span>';
const cards=document.createElement('div');
cards.id='finishes';cards.setAttribute('role','group');cards.setAttribute('aria-label','成品配色');
finishes.forEach(({name,values},index)=>{
 const btn=document.createElement('button'),swatches=document.createElement('span');
 btn.dataset.preset=index;
 btn.title=keys.map(k=>slots[k]+' · '+colors.get(values[k]).label).join(' / ');
 for(const k of keys)swatches.append(colorChip(values[k]));
 btn.append(swatches,name);previewEvents(btn);cards.append(btn);
});
quick.insertBefore(title,$('rimPanel'));
quick.insertBefore(cards,$('rimPanel'));
const buttons=document.createElement('div');
buttons.className='optionRow slots';
for(const [key,name] of Object.entries(slots)){
 const b=document.createElement('button');b.dataset.slot=key;b.append(colorChip($(key).value),name);
 b.onclick=()=>{
  chosenView=key;
  if(key!=='pad'){
   activeSlot=key;
   $('bodyPalette').hidden=key==='knob';
   $('gripPalette').hidden=key!=='knob';
   for(const el of all('#bodyPalette button'))el.dataset.option=key==='knob'?'upper':key;
  }
  showOptions()
 };
 buttons.append(b)
}
quick.append(buttons);
for(const id of ['upper','knob','pad','outlet']){
 const row=document.createElement('div'),values=Array.from($(id).options);
 row.className='optionRow';row.style.setProperty('--count',values.length);
 row.setAttribute('role','group');
 row.setAttribute('aria-label',({upper:'材料色卡',knob:'铝合金旋钮',pad:'脚垫颜色',outlet:'排风'})[id]);
 if(id==='outlet'){const label=document.createElement('span');label.textContent='排风';row.append(label)}
 else {
  row.classList.add('palette');row.id=id==='pad'?'padPalette':id==='knob'?'gripPalette':'bodyPalette';
  row.hidden=id==='knob';
 }
 for(const opt of values){
  const btn=document.createElement('button');
  btn.dataset.option=id;btn.dataset.value=opt.value;
  btn.setAttribute('aria-label',opt.text);btn.title=opt.text;
  if(id!=='outlet'){
   btn.className='color';btn.append(colorChip(opt.value));
   if(id==='knob'||id==='pad')btn.append(colors.get(opt.value).label);
  }else btn.textContent=opt.text;
  previewEvents(btn);
  row.append(btn);options.push(btn)
 }
 quick.append(row)
}
// The pad row is always visible, even when editing a shell, trim or knob.
$('padPalette').prepend(buttons.querySelector('[data-slot=pad]'));
quick.insertBefore($('padPalette'),$('rimPanel'));
quick.insertBefore($('rimPanel'),quick.lastElementChild);
