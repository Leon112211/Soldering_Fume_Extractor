const D=Math.PI/180,feet=__FEET__,all=s=>Array.from(document.querySelectorAll(s)),chip=i=>i===3||i===4||i===213,drawer=i=>chip(i)||[19,20,25,26,63,64].includes(i),foot=i=>i>=67&&i<=98;
const grips=__KNOBS__,palette=__PALETTE__,colorParts=__COLOR_PARTS__,defaults=__DEFAULTS__;
const colors=new Map([...palette,...grips].map(([code,label,value,height])=>[code,{label,value,height}]));
let outlet=0,leg=0,progress=0,focus='',camera='',animation=0,dir=1,footAnimation=0,scope='all';
const edgeFocus={edgeRim:[0,190,'进风口外沿 · R0.8'],edgeShell:[62,192,'机身下角 · 大倒角两侧 R1'],edgeUpper:[61,191,'机身上角 · 大倒角两侧 R1'],edgeCover:[99,193,'顶板与侧坡 · R1.5']};
let beforeEdges=false;
const mountNotes={
 mountFan:'从右往左 · 内六角盘头自攻 Ø3 × 50 · 金色为 M3 平垫圈',
 mountFanCut:'风扇孔 Ø4.4 · 试孔 Ø2.5 深 11.2 · 螺尖余 1.2 mm · 牙型示意',
 mountLid:'顶盖直提 · 四对 Ø5 × 2 磁铁，四片定位片与下扣横梁共面',
 mountLidCut:'磁座剖面 · Ø5.10 深 2.10，入口 C0.3，磁面间距 0.50 mm',
 mountTrim:'装按键前，先扣合独立饰板',
 mountBack:'饰板背面 · 上下两条 74 mm 镜像长扣，留出调速器安装空间',
 mountSnap:'双扣剖面 · 青色为饰板，上下同时锁入，顶部无外凸筋',
 mountBase:'机底向上 · 内六角盘头自攻 Ø3 × 30 · 头下长 30 mm',
 mountBoltCut:'平底沉孔 Ø6.8 · 内六角对边 2 · 试孔 Ø2.5 深 11.5 · 入塑 10 mm',
 mountBeam:'青色横梁随磁吸顶盖提起 · 两端及机背各留 0.30 mm · 后板隐藏',
 mountRib:'后角分离视图 · 下壳连墙筋厚 3 mm · 上壳柱 Ø12 高 18 mm，连接宽 9 mm'
};
// Distances in the isolated drawer frame. Positive Z points out of the bore.
function plugPose(key,t){
 if(key==='plugSite')return {angle:.9*t,drift:0};
 return {angle:0,drift:44*(key==='plugFree'?t:100-t)/100}
}
const cam={mountFan:[110,9],mountFanCut:[90,0],mountBeam:[169,12],lowerPins:[-10,-18],lowerInlet:[0,0],lowerChamber:[0,0],plugFit:[86,7],plugFree:[86,7],plugSite:[62,19],mountLid:[25,29],mountLidCut:[-2,0],mountTrim:[-54,29],mountBack:[147,14],mountSnap:[90,0],mountBase:[19,-47],mountRib:[-45,33],mountBoltCut:[0,0],edgeRim:[64,4],edgeShell:[72,-39],edgeUpper:[74,32],edgeCover:[48,55],flexLong:[-65,35],flexShort:[65,35],land:[-48,-26],landBack:[48,-26],pads:[11,-57],cobWide:[0,72],cob:[23,64],cobCut:[-90,4],cobPath:[-8,77],locate:[6,66],fanPass:[-5,82],fanWide:[-7,76],gasket:[-12,7],eva:[90,0],evaParts:[51,8],evaFace:[76,5],front:[26,15],flat:[0,0],inlet:[6.7,1.8],right:[90,0],back:[154,15],under:[0,-90],leg:[13,-63],filter:[17,12],rear:[124,17],explode:[51,19],cover:[90,4],topClip:[-90.24,89.85],endClip:[-89.76,.82],otherClip:[-25,27],slotClip:[6,19],leftClip:[25,30],rightClip:[-27,32],bottomClip:[23.4,4.85],sampleClip:[28,27],bareClip:[0,0],backClip:[180,0],emptyClip:[15,39],joint:[90,0],seat:[170,6],housing:[129,12],air:[61,26],panel:[25,44],base:[-24,-16],tray:[19,15]};
const depth=__DEPTH__;
let highlight=false;
let lastDuct=100;
function moduleName(n=outlet){return n?'Ø'+n+' 磁吸外排座':'磁吸一体蜂窝板'}
function check(key,val){all('[data-'+key+']').forEach(el=>el.setAttribute('aria-pressed',el.dataset[key]===String(val)))}
// WireFit / IntegratedRear appearance.js. Mounted origin [41.5,77,103.5] mm.
function fitGrip(p,short){
 if(p.short===short)return;
 const sn=Math.sin(10*D),cs=Math.cos(10*D),v=p.v;
 v.set(p.rest);p.short=short;
 if(short)for(let j=0;j<v.length;j+=3){
  const x=v[j]-41.5,y=v[j+1]-77,z=v[j+2]-103.5,d=y*sn+z*cs;
  if(Math.hypot(x,y*cs-z*sn)<4||d<8.59)continue;
  const k=clamp((d-8.6)/11.7,0,1);
  v[j+1]-=sn*k;v[j+2]-=cs*k
 }
 if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,p.vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,v)}
}
function active(p){
 if(mode==='plug'){
  if(focus==='plugSite')return [25,26,232,233].includes(p.i);
  return [230,231,26].includes(p.i)
 }
 if(p.i>=220)return p.t===({mountFanCut:'fanSlice',lowerInlet:'frontFoot',lowerChamber:'rearFoot',mountLidCut:'capSlice',mountRib:'ribDetail',mountBoltCut:'boltSlice',mountSnap:'snapSlice'})[focus];
 if(edgeFocus[focus])return p.i===edgeFocus[focus][beforeEdges?1:0];
 if(p.t==='prior')return false;
 if(p.g==='pivotDetail'&&focus.startsWith('land'))return p.i===180;
 if(p.g==='pivotDetail')return mode==='explode'&&scope==='base';
 if(p.g==='cobWire')return ['cob','cobPath'].includes(focus)&&$('wires').checked;
 if(p.g==='cobSection')return focus==='cobCut'&&(p.i!==164||$('wires').checked);

 if(p.g==='illustration')return focus==='fanPass'&&$('harness').checked;
 if(p.i===144)return outlet!==0;
 if(p.i===145)return p.t===(outlet?'duct':'default');
 return p.i!==147||p.t===(outlet?String(outlet):'default')
}
function state(){
 if(mode==='plug'){
  const plug=plugPose(focus,progress);
  return {plug,ring:plug.angle,legAngle:0,dx:0}
 }
 const slide=mode==='filter'||mode==='home'?progress:0;
 const u=(p,a,b)=>clamp((p-a)/(b-a),0,1);
 const tray=mode==='explode'&&scope==='tray';
 const service=tray?316+300*u(progress,0,75):slide;
 const E=mode==='explode',whole=E&&scope==='all',air=E&&scope==='air';
 const z=(E||mode==='gasket')?progress/100:0;
 const group=(a,b)=>u(z,a,b);
 const e=whole?group(.2,.4):air?z:mode==='rear'?progress/100:0;
 const t=whole?group(0,.2):0;
 const ring=whole?90*u(t,0,.2):Math.min(90,slide);
 const dx=whole?226*u(t,.2,1):clamp(slide-90,0,226),sy=96*u(service,316,616);
 const net=e;
 const lid=whole?group(.4,.6):0,shell=whole?group(.6,.8):0,wind=whole?group(.8,1):0;
 const legAngle=E?0:leg;
 return {z,e,ring,dx,sy,net,lid,shell,wind,legAngle,whole,air,E}
}
// Installation of the empty fascia, in its tilted local frame. Reverse
// scrubbing is only to inspect stages. The physical snap is one-way.
function fitTrim(p){
 const stage=focus==='mountTrim'||focus==='mountSnap'?progress:-1;
 if((p.trimStage??-1)===stage)return;
 p.trimStage=stage;
 const v=p.v,r=p.rest;
 v.set(r);
 if(stage>=0&&stage<100){
  const step=(a,b)=>clamp((stage-a)/(b-a),0,1);
  const stand=(focus==='mountSnap'?0:37*(1-step(0,29)))+17.82*(1-step(focus==='mountSnap'?0:29,87))+.18*(1-step(96,100));
  const deflect=offset=>clamp((15.85-stand-offset)*.42,0,.63)*(1-step(87,96));
  const upperBend=deflect(0),lowerBend=deflect(10);
  const c=Math.cos(10*D),s=Math.sin(10*D);
  for(let j=0;j<v.length;j+=3){
   const y0=r[j+1],z0=r[j+2];
   let y=c*y0-s*z0-57.85762,z=s*y0+c*z0-115.29852;
   if(Math.abs(y)>11&&z<0&&p.i!==141){
    const sign=Math.sign(y),dy=Math.abs(y)-12.13,bend=y>0?upperBend:lowerBend;
    const t=clamp(-z/14.2,0,1),extra=Math.max(-z-14.2,0);
    const slope=1.5*bend/14.2*t*(2-t),co=1/Math.sqrt(1+slope*slope);
    z+=1.125*bend*bend/14.2*(4*t**3/3-t**4+t**5/5)+.5*slope*slope*extra-dy*slope*co;
    y+=sign*(dy*(co-1)-bend*t*t*(3-t)/2-slope*extra)
   }
   const Y=y+57.85762,Z=z+stand+115.29852;
   v[j+1]=Y*c+Z*s;v[j+2]=Z*c-Y*s
  }
 }
 if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,p.vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,v)}
}
function deform(p,s){
 if(p.i===100||p.i===141||p.i===229)fitTrim(p);
 const {i,v,rest:r}=p;
 if(i===144){
   // Back face is bonded at -51.8; the outer face recovers as the duct is removed.
   const pull=mode==='gasket'?1:Math.min(.2,-(shift(p,s)?.[2]||0));
   const rebound=Math.min(.2,pull);
   if(p.rebound===rebound)return;
   p.rebound=rebound;v.set(r);
   for(let j=2;j<v.length;j+=3)if(r[j]>-51.4)v[j]+=rebound;
   if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,p.vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,v)}
   return
 }
 const ft=foot(i)?feet[i-67]:null;
 let a=ft?ft.sign_about_X*(ft.driver==='long'?Math.max(0,s.legAngle):ft.driver==='short'?Math.max(0,-s.legAngle):0):
 i===25?s.ring:i===65?Math.min(.15,s.dx):0;
 if((p.degree??0)===a)return;
 p.degree=a;
 const co=Math.cos(a*D),si=Math.sin(a*D);
 v.set(r);
 if(a)for(let j=0;j<v.length;j+=3){
  const x=r[j],y=r[j+1],z=r[j+2];
  if(ft){
   const [,y0,z0]=ft.pivot_mm;
   // Illustrative tongue travel only. The two end poses retain the measured mesh.
   if(i>=83&&i<=90){
    const short=i>=87,lx=x-ft.pivot_mm[0],d=short?9-lx:lx-14,lz=(z-z0)*ft.sign_about_X;
    if(d>=-.53&&d<=1.301&&y-y0>=3.849&&lz>=-2.201&&lz<=10.3){
     const u=clamp((10.3-lz)/11.4,0,1);
     v[j]=x+(short?-1:1)*.22*u*u*(3-u)/2*clamp(Math.min(Math.abs(a),105-Math.abs(a))/6,0,1)
    }
   }
   v[j+1]=y0+(y-y0)*co-(z-z0)*si;v[j+2]=z0+(y-y0)*si+(z-z0)*co
  }else if(i===65)v[j]=105.25+(x-105.25)*(.85+a)/.85;
  else{
   const x0=108.5,y0=15;
   v[j]=x0+(x-x0)*co-(y-y0)*si;v[j+1]=y0+(x-x0)*si+(y-y0)*co
  }
 }
 if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,p.vertexBuffer);gl.bufferSubData(gl.ARRAY_BUFFER,0,v)}
}
function shift(p,s){
 const {z,e,dx,sy,net,shell,lid,wind,E,air,whole}=s,{i,g}=p;
 if(s.plug)return [0,0,i===26?s.plug.drift:0];
 if(edgeFocus[focus])return [0,0,0];
 if(mountNotes[focus]){
  const t=progress/100;
  if(focus==='mountFanCut')return i>=240?[0,0,0]:undefined;
  if(focus==='mountFan'){
   if(i<7||i>18)return;
   const q=1-t;
   return [0,0,-(i===7?0:i===8?57*q:i===13||i===18?115*q:34*q)]
  }
  if(focus==='mountBeam')return i===99?[0,28*t,0]:i===61?[0,0,0]:undefined;
  if(focus==='mountRib')return i===234?[0,17,0]:i===235?[0,0,0]:undefined;
  if(focus==='mountLidCut'||focus==='mountBoltCut'||focus==='mountSnap')return i>=220?[0,0,0]:undefined;
  if(focus==='mountLid'){
   if(i===211||i>=99&&i<=141)return [0,78*t,0];
   return i===61||i===210||i>=30&&i<=60?[0,0,0]:undefined
  }
  if(focus==='mountBase')return i===212?[0,-67*t,0]:i===62||foot(i)?[0,0,0]:undefined;
  if(focus==='mountBack')return i===100?[0,0,0]:undefined;
  if(focus==='mountTrim')return [99,100,141].includes(i)?[0,0,0]:undefined
 }
 if(i>=210&&i<=212){
  if(whole)return [0,i===211?229*lid:i===212?-92*shell-75*clamp((z-.4)/.2,0,1):106*shell,0];
  if(E&&scope==='housing')return i===211?undefined:[0,(i===212?-1:1)*42*clamp((z-.32)/.68,0,1)-(i===212?75*clamp(z/.3,0,1):0),0];
  if(E)return scope==='panel'&&i===211?[0,0,0]:undefined;
  if(mode==='locate')return;
  if(mode==='gasket'||focus&&focus!=='pads'&&focus!=='evaFace'&&focus!=='slotClip')return;
  return [0,0,0]
 }
 if(focus==='flexLong'||focus==='flexShort')return i===(focus==='flexLong'?83:87)?[0,0,0]:undefined;
 if(focus.startsWith('land'))return i===180?[0,0,0]:undefined;
 if(focus==='cobWide')return i===0?[0,0,0]:undefined;
 if(focus==='cobCut')return g==='cobSection'?[0,0,0]:undefined;
 if(focus==='cob')return [0,1,2,24,154,155].includes(i)?[0,0,0]:undefined;
 if(focus==='cobPath')return (i>=30&&i<=61||[0,1,2,24,154,155].includes(i))?[0,0,0]:undefined;
 if(mode==='locate'){
  if(focus==='lowerPins')return i===62?[0,0,0]:i===0||i===7?[0,progress*.8,0]:undefined;
  if(focus==='lowerInlet'||focus==='lowerChamber')return i>=236?[0,i%2?0:progress*.065,0]:undefined;
  if(i===61)return [0,75*progress/100,-130*clamp((progress-20)/80,0,1)];
  if(i===0||i===7)return [0,0,0];
  return
 }
 if(focus==='fanPass'||focus==='fanWide')return (i>=7&&i<=18||i>=30&&i<=61||g==='illustration')?[0,0,0]:undefined;
 if(mode==='gasket'){
   if(i<144||i===213)return;
   const lift=clamp(z*5,0,1),away=clamp((z-.2)/.8,0,1);
   return i===144?(w<580?[0,140*away,22*lift]:[-225*away,0,22*lift]):[0,0,0]
 }
 if(focus==='evaParts')return i===65?[0,0,0]:i===21||i===22?[-46,0,0]:i===19||i===20?[46,0,0]:undefined;
 if(focus==='eva')return i===65?[0,0,0]:undefined;
 if(focus==='evaFace'&&drawer(i))return;
 const axial=d=>[0,d*z*Math.sin(10*D),d*z*Math.cos(10*D)];
 if(E&&scope==='housing'){
  // Separate the plate and EVA before showing the split shells and recessed magnets.
  const split=clamp((z-.32)/.68,0,1),lift=clamp((z-.48)/.52,0,1);
  if(i>=144&&i<=147)return [0,0,-390*Math.min(z*1.7,1)];
  if([61,62,28,29,142,143].includes(i))
   return [0,([61,28,29].includes(i)?1:-1)*42*split,i===61||i===62?0:-39*lift];
  return
 }
 if(E&&scope==='base'){
  const step=(a,b)=>clamp((z-a)/(b-a),0,1),free=step(.73,.95);
  if(i===180||i===67)return [0,0,0];
  if(i===71)return [-44*step(.08,.46)-9*step(.6,.71),-11*step(.6,.71),0];
  if(i===187)return z>.015&&z<.599?[-44*step(.08,.46)+46*step(.46,.6),0,0]:undefined;
  if(i===83||i===91)return [0,-54*free,0];
  if(i===87||i===95)return [0,-30*free,0];

  return
 }
 if(E&&scope==='panel'){
  if(i<99||i>141)return;
  if(i===100||i===141)return axial(14);
  if(i>=101&&i<=133)return axial(p.name.endsWith('螺母')?-40:p.name.endsWith('垫圈')?-20:55);
  return axial(i===134||i===135?72:i===136?38:i===137?20:i>=138&&i<=140?-55:0)
 }
 if(E&&scope==='tray'){
  if(!drawer(i)&&![21,22,65].includes(i))return;
  const sep=clamp((z-.75)/.25,0,1);
  if(chip(i))return [25*z,sy+21*sep,0];
  return [(i===25?75:i===65?12:i===21||i===22?0:25)*z,0,(i===26?44:0)*z]
 }
 if(air){
  if(i===0||g==='nose')return [0,0,245*z];
  if(chip(i))return [0,0,121*z];
  if(i===7||i===8||g==='fans')return [0,0,(i===7?0:i===8?-142:i===13||i===18?-205:-112)*z];
  if(i<144)return
 }
 if(i>=144&&i<=147){

  return [0,0,-(mode==='rear'?218*net:air?395*z:143*net+185*wind+20*shell)]
 }
 if(drawer(i))return [dx,chip(i)?sy:0,0];
 if(whole){
  if(i>=99&&i<=141)return [0,229*lid,0];
  if(i>=30&&i<=60)return [0,(i>=57?177:151)*lid,-63*lid];
  if([61,28,29,22].includes(i))return [0,106*shell,0];
  if([62,142,143,21].includes(i)||foot(i))return [0,-92*shell,0];
  if(i===0||g==='nose')return [0,0,169*wind];
  if(i===8)return [0,0,-126*wind];
  if(i===13||i===18)return [0,0,-186*wind];
  if(g==='fans')return [0,0,-103*wind]
 }
 return [0,0,0]
}
function tag(list,s){
 const svg=$('tags');svg.replaceChildren();
 if(s.plug||focus==='mountFanCut'){
  const site=focus==='plugSite';
  const show=(point,label,frac,top,color)=>{
   const pos=add(point,relative);
   const x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
   if(x<0||x>w||y<0||y>h)return;
   const tx=frac*w,ty=top?Math.max(25,h*.095):h-Math.max(67,h*.14);
   const ey=ty+(top?10:-13);
   svg.insertAdjacentHTML('beforeend',`<g><path d="M${x} ${y} L${tx} ${ey+(top?15:-15)} V${ey}" stroke="${color}" fill="none" stroke-width="1.2"/><circle cx="${x}" cy="${y}" r="3.4" stroke="white" fill="${color}"/><text x="${tx}" y="${ty+3}" font-weight="600" font-size="${w<480?12:14}" text-anchor="middle" stroke="#f7fafb" stroke-width="5" paint-order="stroke" fill="${color}">${label}</text></g>`)
  };
  if(focus==='mountFanCut'){
   if(h>250){
    show([79.75,38.4,7],w<500?'一体柱':'一体螺丝柱',.16,true,'#425E76');
    show([79.75,38.9,-39.75],w<500?'M3 平垫圈':'M3 平垫圈 · 厚 0.5 mm',.81,true,'#965508');
    show([79.75,35.75,-23],w<500?'盘头自攻':'内六角盘头自攻  Ø3 × 50',.61,false,'#006D62');
   }
   return
  }
  const {drift,angle}=s.plug;
  show([110.22,15,56+drift],w<510?'Ø3.5 × 40':'共用直销  Ø3.5 × 40',.23,true,'#006D62');
  if(!site)show([108.5,16.77,34.85],w<510?'压配段':'固定耳  Ø3.48 试配',.77,true,'#B6470A');
  if(h>260){
   const a=angle*D;
   show(site?[108.5+35*Math.sin(a),15-35*Math.cos(a),44.5]:[108.5,11,44.5],'隐藏拉环',site?.78:.69,false,'#37546F');
   if(!site)show([108.5,8,57],'抽屉端盖',.29,false,'#526775')
  }
  return
 }
 if(!$('labels').checked||focus)return;
 if(mode==='explode'&&scope==='base'&&(w<=610||h<=300)){
  if(h<265)return;
  for(const [id,word,side] of [[71,'圆柱销',0],[87,'短脚',0],[83,'长脚',1]]){
   if(id===87&&s.z<.9)continue;
   const [p,m]=list.find(([p])=>p.i===id),a=[0,0,0];
   for(let j=0;j<p.v.length;j+=3)for(let k=0;k<3;k++)a[k]+=3*p.v[j+k]/p.v.length;
   if(id===71)a.splice(0,3,-84,-57,-19.5);
   if(id===83)a.splice(0,3,-50,-58,-5);
   const pos=add(add(a,m),relative),x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
   const tx=(id===71?.17:id===87?.77:.7)*w,ty=side?h-52:24;
   if(x<5||x>w-5||y<30||y>h-60)continue;
   svg.insertAdjacentHTML('beforeend',`<path d="M${x} ${y} L${tx} ${ty}" stroke="#608985" fill="none"/><circle cx="${x}" cy="${y}" r="3" fill="#00786D" stroke="white"/><text x="${tx}" y="${side?ty+14:ty-5}" text-anchor="middle" fill="#254750" font-size="12">${word}</text>`)
  }
  return
 }
 if(mode==='explode'&&scope==='base'){
  const layout=[[180,'一体挡肩',1,[-55.92,-59.45,-19.5]],[87,'短脚',1],[83,'长脚',1],[71,'圆柱销  Ø3.5 × 40',0,[-84,-57.05,-19.5]],[187,'退销顶杆',1,[-12,-57.05,-19.5]]];
  const bucket=[[],[]];
  for(const [id,name,side,point] of layout){
   const item=list.find(([p])=>p.i===id);if(!item)continue;
   const [p,m]=item;
   if(s.z<.74&&id===87)continue;
   let a=point||[0,0,0];
   if(!point)for(let j=0;j<p.v.length;j+=3)for(let k=0;k<3;k++)a[k]+=3*p.v[j+k]/p.v.length;
   if(id===83)a=[-50,-58,-5];
   if(id===87)a=[-62,-58,-6];
   const pos=add(add(a,m),relative),x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
   if(x<14||x>w-14||y<12||y>h-30)continue;
   bucket[side].push({name,x,y})
  }
  for(let d=0;d<2;d++){
   const dir=d?1:-1,items=bucket[d].sort((a,b)=>a.y-b.y);
   const left=w/2+dir*Math.min(w/2-116,Math.max(195,scale*66));
   let prev=10;
   for(let j=0;j<items.length;j++){
    const {name,x,y}=items[j],yy=Math.min(h-46-(items.length-1-j)*37,Math.max(y,prev+37));prev=yy;
    const elbow=left-dir*23,tx=left+dir*7;
    svg.insertAdjacentHTML('beforeend',`<g><path d="M${x} ${y} L${elbow} ${yy} H${left}" fill="none" stroke="#508780" stroke-width="1.1"/><circle cx="${x}" cy="${y}" r="3.2" fill="#00786D" stroke="white"/><text x="${tx}" y="${yy+4.7}" font-size="13" font-weight="550" text-anchor="${d?'start':'end'}" fill="#254750" stroke="#f6f9fa" stroke-width="4" paint-order="stroke">${name}</text></g>`)
   }
  }
  return
 }
 const labels=mode==='gasket'?[[144,'外排 EVA'],[147,'外排罩']]:mode==='explode'&&scope==='housing'?[[61,'上壳定位柱'],[62,'下壳定位柱'],[144,'整圈 EVA'],[147,outlet?'外排座':'蜂窝板'],[28,'上壳磁铁'],[142,'下壳磁铁']]:mode==='explode'&&scope==='base'?[[67,'整片圆角垫'],[71,'圆柱销'],[83,'长脚'],[87,'短脚']]:mode==='explode'&&scope==='tray'?[[25,'B1 拉环'],[4,'滤材'],[63,'抽屉'],[213,'四侧海绵'],[65,'侧口 EVA']]:mode==='explode'&&scope==='panel'?[[99,'磁吸顶盖'],[100,'卡扣饰板'],[134,'旋钮'],[106,'总电源'],[117,'风扇'],[128,'照明'],[139,'调速器']]:mode==='leg'?[[67,'整片圆角垫'],[83,'长脚'],[88,'短脚']]:mode==='filter'?[[25,'B1 拉环'],[4,'滤材'],[64,'三边卡框']]:mode==='rear'?[[147,outlet?'外排座':'一体蜂窝板'],...(s.net>.1?[[61,'一体定位柱'],[144,'EVA 密封圈'],[9,'双风扇']]:[])]:[[0,'进风口 D'],[99,'控制罩'],[4,'滤芯'],[9,'双风扇'],[147,outlet?'磁吸外排座':'一体蜂窝板'],[61,'一体定位柱'],[62,'下壳']];
 const ends=[[],[]];
 for(const [id,label] of labels){
  const item=list.find(t=>t[0].i===id);if(!item)continue;
  const [p,m]=item,v=p.v;
  let a=[0,0,0];for(let j=0;j<v.length;j+=3)for(let k=0;k<3;k++)a[k]+=3*v[j+k]/v.length;
  if(id===213)a=[-60,48.45,44.5];
  if(id===64&&mode==='filter')a=[-97,-41,55];
  if(id===61||id===62)a=[96.6,id===61?26:-26,-53];
  if(id===28||id===142)a=[-96.6,id===28?37.5:-37.5,-51];
  if(id===144)a=[-30,-47.9,-51];
  if(id===147)a=outlet?[0,36,-62]:[0,24,-55];
  const pos=add(add(a,m),relative),x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
  const side=y>h/2?1:0,y1=side?h-28:30;
  if(x<45||x>w-45||Math.abs(y1-y)<18||ends[side].some(q=>Math.abs(q-x)<79))continue;
  ends[side].push(x);
  svg.insertAdjacentHTML('beforeend','<g><path d="M'+x+' '+y+'V'+y1+'" stroke="#188c82"/><circle cx="'+x+'" cy="'+y+'" r="3.1" fill="#188c82" stroke="white"/><text x="'+x+'" y="'+(y1+(side?15:-7))+'" font-size="12" text-anchor="middle" fill="#245c61" stroke="#f4f7f8" stroke-width="4" paint-order="stroke">'+label+'</text></g>')
 }
}
function draw(mini=false){
 if(!mini&&quickDirty&&!panel.hidden)drawQuick();
 const ratio=Math.min(gl?2.5:1.4,devicePixelRatio||1);
 w=cv.clientWidth;h=cv.clientHeight;if(!w||!h)return;
 if(cv.width!==Math.round(w*ratio)||cv.height!==Math.round(h*ratio)){cv.width=Math.round(w*ratio);cv.height=Math.round(h*ratio)}
 right=[Math.cos(ax),0,-Math.sin(ax)];up=[-Math.sin(ax)*Math.sin(ay),Math.cos(ay),-Math.cos(ax)*Math.sin(ay)];forward=[Math.sin(ax)*Math.cos(ay),Math.sin(ay),Math.cos(ax)*Math.cos(ay)];
 cut=999;light=.025;
 const s=state(),list=[];let x0=1e4,x1=-1e4,y0=1e4,y1=-1e4,low=-63.7;
 for(const p of parts){
  if(!active(p))continue;
  deform(p,s);
  if(foot(p.i))for(let j=1;j<p.v.length;j+=3)if(p.v[j]<low)low=p.v[j];
  const move=shift(p,s);if(!move)continue;
  const [dx,dy,dz]=move,v=p.v;
  let c=s.plug&&[25,26].includes(p.i)?rgb(({25:'45637C',26:'00897E'})[p.i]):edgeFocus[focus]?rgb(colors.get('30108').value):p.rgb;
  if(mode==='explode'&&scope==='base'){
   if(p.i===71)c=rgb('008E84');
   if(p.i===187)c=rgb('E69A3D');
   if(p.i===180)c=rgb(fabric('lower'));
  }
  if(focus==='mountFan'&&[8,13,18].includes(p.i))c=rgb(p.i===8?'E5A534':'00998B');
  if(mountNotes[focus]&&[210,211,212].includes(p.i))c=rgb(p.i===211?'F2A735':'008579');
  if(focus==='mountBack')c=rgb('627C8E');
  if(focus==='cob'&&p.i===0)c=rgb('398083');
  if(mode==='gasket'&&p.i===145)c=rgb('E59540');
  if(mode==='leg'&&((s.legAngle===0&&p.g==='footheel')||(s.legAngle===105&&p.g==='footpadL')||(s.legAngle===-105&&p.g==='footpadS')))c=[.03,.68,.50];
  if(focus==='seat'&&p.i>=145&&p.i<=147)continue;
  if([28,142].includes(p.i))c=[1,.56,.04];
  if([28,142].includes(p.i))c=[.92,.52,.15];
  if(focus.endsWith('Clip')&&focus!=='slotClip'&&!drawer(p.i))continue;
  if(focus==='emptyClip'&&s.sy===96&&chip(p.i))continue;
  if(focus==='bareClip'&&!chip(p.i))continue;
  if(p.i===213&&(mode==='filter'||(mode==='explode'&&scope==='tray')))c=rgb('00BAA9');
  if(mode==='filter'&&highlight){
   if(p.i===3)c=rgb('171E24');
   if(p.i===4)c=rgb('E7E7DB');
   if(!gl&&p.g==='tray')c=rgb('FF841C')
  }
  list.push([p,move,c]);
  for(let j=0;j<v.length;j+=3){
   let x=v[j]+dx,y=v[j+1]+dy,z=v[j+2]+dz;
   const a=x*right[0]+z*right[2],b=x*up[0]+y*up[1]+z*up[2];
   if(a<x0)x0=a;if(a>x1)x1=a;if(b<y0)y0=b;if(b>y1)y1=b;
  }
 }
 center=add(mul(right,(x0+x1)/2),mul(up,(y0+y1)/2));
 const margin=$('labels').checked?78:24;
 scale=zoom*Math.min(w*(w<650?.90:.83)/(x1-x0),Math.min(h*(w<650?.92:.87),Math.max(h*.65,h-margin-12))/(y1-y0));
 if(mountNotes[focus]){
  scale*=Math.min(.98,Math.max(.56,(h-54)/h));
  if(focus==='mountTrim'){center=[0,76,84];scale=zoom*Math.min(w/208,Math.max(h-58,h*.5)/176)}
  if(focus==='mountSnap'){center=[-1.5,76,104];scale=zoom*Math.min(w/54,Math.max(h-52,h*.5)/44)}
  if(focus==='mountBeam'){center=[0,65,-47];scale=zoom*Math.min(w/242,(h-65)/102)}
  if(focus==='mountFanCut'){center=[79.75,35.75,-15];scale=zoom*Math.min(w/68,(h-62)/21)}
  if(focus==='mountRib'){center=[98,-7,-22];scale=zoom*Math.min(w/49,(h-62)/96)}
  if(focus==='mountBoltCut'){center=[98,-4,-22];scale=zoom*Math.min(w/33,(h-64)/49)}
 }
 if(s.plug){
  const site=focus==='plugSite';
  center=site?[112,2,44.5]:[108.5,14.5,44.5+s.plug.drift*.5];
  scale=zoom*Math.min(w/(site?85:50+s.plug.drift),Math.max(h*.55,h-96)/(site?120:32))
 }
 if(focus==='lowerInlet'||focus==='lowerChamber'){
  center=[87,-44,focus==='lowerInlet'?67.5:21.5];scale=zoom*Math.min(w/27,(h-55)/31)
 }
 if(focus&&mode!=='locate'&&!mountNotes[focus]&&!s.plug){
  const [a,m,n]=({edgeRim:[[102.8,0,109],7,5],edgeShell:[[107,-51,16],22,18],edgeUpper:[[107.3,59.7,16],22,18],edgeCover:[[100,67,47],11,8],flexLong:[[-50.8,-53.5,-15.5],23,19],flexShort:[[-56.5,-53.5,-15.5],23,19],land:[[-76.8,-57.05,-20.5],19,14],landBack:[[-53.2,-57.05,-20.5],19,14],pads:[[-65,-67-14*Math.abs(leg/105),67+25*Math.abs(leg/105)],78,74],cobWide:[[0,41,90],228,95],cob:[[55.8,45,102],44,40],cobCut:[[56.6,47,102],52,34],cobPath:[[6,54,50],165,163],fanPass:[w<580?[1,47,-24]:[-24,47,-24],w<580?66:125,86],fanWide:[[0,45,-16],248,150],eva:[[105.75,2.175,44.5],62,112],evaParts:[[105.75,2.175,44.5],124,120],evaFace:[[105.25,2.175,44.5],100,119],inlet:[[9.5,-6.5,108],268,96],cover:[[0,76.5,76],129,60],slotClip:[[s.dx+17,2+s.sy/2,44.5],290,115+s.sy],leftClip:[[-99+s.dx,40,44.5],44,36],rightClip:[[99+s.dx,40,44.5],44,36],topClip:[[4,4,44.5],82,252],endClip:[[4,4,44.5],82,131],sampleClip:[[-95+s.dx,-38,44.5],44,32],bottomClip:[[-95.46+s.dx,-33.49,54.8],20.1,19.095],bareClip:[[s.dx,2.75+s.sy,44.5],220,106],backClip:[[s.dx+15,2+s.sy/2,44.5],285,114+s.sy],otherClip:[[95+s.dx,-38,44.5],45,34],emptyClip:[[s.dx+16,2,44.5],280,155],joint:[[0,8,-93],212,161],seat:[[0,7,-51],241,160]})[focus];
  center=a;scale=zoom*Math.min(w/m,h/n)
 }
 if(mode==='explode'&&scope==='base'){
  const rod=clamp(s.z/.05,0,1)*(1-clamp((s.z-.6)/.09,0,1));
  const spread=clamp((s.z-.08)/.45,0,1);
  center=[-62-15*spread+rod*6,-65-11*clamp((s.z-.72)/.23,0,1),-12];
  scale=zoom*Math.min(w/(110+spread*29+43*rod),(h-56)/(72+spread*31+6*rod));
 }
 if(mini){
  const image=$('quickImage'),ctx=image.getContext('2d');
  const cw=Math.min(w,h*image.width/image.height),ch=cw*image.height/image.width;
  let spanX=x1-x0,spanY=y1-y0;
  if(quickView==='knob'){center=[37,76,104];spanX=70;spanY=44}
  scale=.92*Math.min(cw/spanX,ch/spanY);
  relative=mul(center,-1);render(list);
  const sw=cv.width*cw/w,sh=cv.height*ch/h;
  ctx.clearRect(0,0,image.width,image.height);
  ctx.drawImage(cv,(cv.width-sw)/2,(cv.height-sh)/2,sw,sh,0,0,image.width,image.height);
  return
 }
 // Fit the assembly in the unobstructed part of the canvas while comparing.
 const cameraPanX=panX;
 if(!panel.hidden&&scene==='home'&&w>=600){
  const available=panel.getBoundingClientRect().left-cv.getBoundingClientRect().left;
  scale=Math.min(scale,.89*available/(x1-x0));
  panX=(available-w)/2;
 }
 relative=mul(center,-1);render(list);tag(list,s);sync();
 panX=cameraPanX;
 $('load').hidden=true;
 window.twin={mode,outlet,cover:'A',scope,progress,leg,focus,renderer:gl?'WebGL 2':'CPU',s,highlight,low,ax,ay,zoom,panX,panY,center,scale,list,parts};
}
