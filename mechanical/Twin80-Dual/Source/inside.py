"""Detail uses the same node 61 as assembly and explosion. Never substitute a proxy."""
def add(s,change):
    def patch(a,b):
        nonlocal s
        s=change(s,a,b)
    patch('<div class="links"><button data-scene="mountLid">','<div class="links"><button data-scene="inside">上壳内侧</button><button data-scene="mountLid">')
    patch('<div class="bar" id="mountTools"', '''<div class="bar" id="insideTools" hidden><button data-mount="inside">四柱总览</button><button data-mount="insideLeft">左壁筋台</button><button data-mount="insideRight">右壁侧口</button><button data-scene="mountBoltCut">后柱剖面</button></div>
<div class="bar" id="mountTools"''')
    patch('</style>', '''#insideTools button{font-size:13px;padding:0 8px}
@media(max-width:540px){#insideTools{display:grid;grid-template-columns:repeat(4,1fr);width:min(100%,370px)}#insideTools button{padding:0 2px;font-size:12px;min-width:0}}
</style>''')
    patch("const cam={","const cam={inside:[0,-57],insideLeft:[75,-28],insideRight:[-68,-19],")
    patch("mountRib:[-45,33]","mountRib:[-45,29]")
    patch(" mountBeam:'橙色", """ inside:'01 上壳内侧 · 左右各两根合壳柱 · 上方为进风口',
 insideLeft:'左内壁 · 三道筋托住负压腔侧台，两道筋托住抽屉止挡',
 insideRight:'右内壁 · 青色为抽屉口后缘 45° 斜面，橙色为接顶螺柱',
 mountBeam:'橙色""")
    patch('后角分离视图 · 下壳连墙筋厚 3 mm · 上壳柱 Ø12 高 18 mm，连接宽 9 mm','右后角分离 · 上壳柱 Ø12 接至 Y42 顶板，连接宽 9 mm · 下壳筋厚 3 mm')
    patch('平底沉孔 Ø6.8 mm · 内六角对边 2.5 mm · 底孔 Ø3.0 mm，深 11.5 mm · 入塑 10 mm','右后柱接顶 · 平底沉孔 Ø6.8 mm · 内六角 2.5 mm · 底孔 Ø3.0 mm，深 11.5 mm · 入塑 10 mm')
    patch("if(focus==='mountBeam')return","if(focus.startsWith('inside'))return i===61?[0,0,0]:undefined;\n  if(focus==='mountBeam')return")
    patch(" $('mountTools').hidden=!mount||fitting;", """ $('insideTools').hidden=!key.startsWith('inside');
 $('mountTools').hidden=!mount||fitting||key.startsWith('inside');""")
    patch("if(focus==='mountBeam'){center", """if(focus==='inside'){scale=zoom*Math.min(.92*w/(x1-x0),.84*Math.max(h*.52,h-74)/(y1-y0))}
  if(focus==='insideLeft'||focus==='insideRight'){
   center=[focus==='insideLeft'?-97:97,27,32];scale=zoom*Math.min(w/192,Math.max(h*.52,h-76)/116)
  }
  if(focus==='mountBeam'){center""")
    patch("center=[98,-7,-22];scale=zoom*Math.min(w/49,(h-62)/96)","center=[98,4,-22];scale=zoom*Math.min(w/56,(h-62)/132)")
    patch("center=[98,-4,-22];scale=zoom*Math.min(w/33,(h-64)/49)","center=[98,-11,-22];scale=zoom*Math.min(w/40,Math.max(.42*h,h-95)/104)")
    patch("focus==='mountBeam'&&p.i===99?19:", "focus.startsWith('inside')&&p.i===61?(focus==='insideLeft'?21:focus==='insideRight'?22:20):focus==='mountBeam'&&p.i===99?19:")
    patch(' if(finish==5)col=', ''' if(finish>=20){
   if((finish==21 && localP.x> -60.) || (finish==22 && localP.x<60.))discard;
   col=col*.84+vec3(.015,.043,.06);
   float x=abs(localP.x),y=localP.y,z=localP.z;
   float dz=abs(z-(z<0.?-22.:84.));
   bool post=(length(vec2(x-(z<0.?95.:100.),dz))<6.01 || (x>=(z<0.?98.:103.) && dz<4.51)) && x<107.499 && y<(z<0.?41.999:52.799);
   bool ribs=localP.x< -98.19 && x<107.499 && ((z>=.49 && z<31.51 && y<52.799) || (z>=36.99 && z<52.01 && y<52.799 && (y<48.449 || x>103.81)) || (z>=55.54 && z<57.96 && y<52.799 && (y<48.449 || x>103.81)) || (z> -46.799 && z< -44.59 && x<101.87 && y<41.999));
   bool wide=filterExtra>2.;
   bool ramp=localP.x>=100.999 && x<107.499 && y>21. && z>.499 && (
    (z<(wide?18.001:23.001) && y<=x-79.999) ||
    (z<(wide?26.951:31.501) && x<(wide?103.599:103.999) && y<=x-79.999) ||
    (wide && z<19.251 && x>=105.25 && y<=x-84.249));
   if(ramp)col=vec3(.02,.83,.71)*(.82+.30*key+.10*bounce);
   if(post||ribs)col=(post?vec3(1.,.48,.09):vec3(.04,.72,.64))*(.54+.48*key+.18*bounce)+vec3(.06*rim);
 }
 if(finish==5)col=''')
    patch("'mountBeam'].includes(hash[1])","'mountBeam','inside','insideLeft','insideRight','mountBoltCut','mountRib'].includes(hash[1])")
    patch(" if(s.plug||focus==='mountFanCut'){", """ if(focus==='inside'){
  if(Math.abs(ax)<.5 && ay<-.48 && Math.min(w,h)>280){
   for(const side of [-1,1])for(const front of [true,false]){
    const pos=add([side*(front?100:95),front?26:21,front?84:-22],relative);
    const x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
    const tx=x-side*Math.min(118,scale*36),label=(side<0?'左':'右')+(front?'前柱':'后柱');
    if(tx<42||tx>w-42||y<20||y>h-64||Math.abs(tx-x)<46)continue;
    svg.insertAdjacentHTML('beforeend','<g><path d="M'+x+' '+y+'H'+tx+'" stroke="#124251" stroke-width="1.5"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="#124251" stroke="white"/><rect x="'+(tx-28)+'" y="'+(y-12)+'" width="56" height="24" rx="7" fill="#123543"/><text x="'+tx+'" y="'+(y+4)+'" text-anchor="middle" font-size="12" fill="white">'+label+'</text></g>');
   }
  }
  return
 }
 if(s.plug||focus==='mountFanCut'){""")
    # Match the inverted print view only on the drawer side. Invert drag with the axes.
    patch(' cut=999;light=.025;', """ if(focus==='insideRight'){right=mul(right,-1);up=mul(up,-1)}
 cut=999;light=.025;""")
    patch('else{ax-=dx*.009;ay=clamp(ay+dy*.009,-1.56,1.56)}',
          "else{const step=focus==='insideRight'?-.009:.009;ax-=dx*step;ay=clamp(ay+dy*step,-1.56,1.56)}")
    patch(" if(s.plug||focus==='mountFanCut'){", """ if(focus==='insideRight'&&Math.abs(ax-cam.insideRight[0]*D)<.19&&Math.abs(ay-cam.insideRight[1]*D)<.19){
   const pos=add([104,24,thick===20?14:12],relative);
   const x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
   const top=y-Math.min(122,scale*30);
   if(x>54&&x<w-54&&top>20&&y<h-36){
    svg.insertAdjacentHTML('beforeend','<g><path d="M'+x+' '+y+'V'+top+'" stroke="#113c4d" stroke-width="1.6"/><circle cx="'+x+'" cy="'+y+'" r="3.5" fill="#113c4d" stroke="white"/><rect x="'+(x-42)+'" y="'+(top-12)+'" width="84" height="25" rx="7" fill="#113c4d"/><text text-anchor="middle" fill="white" font-size="13" x="'+x+'" y="'+(top+5)+'">45° 斜面</text></g>');
   }
   return
 }
 if(s.plug||focus==='mountFanCut'){""")
    return s
