"""Real node 62, three camera presets. Highlight only in this inspection mode."""
def add(s,change):
    def patch(old,new):
        nonlocal s
        s=change(s,old,new)
    patch('<button data-scene="inside">上壳内侧</button>',
          '<button data-scene="inside">上壳内侧</button><button data-scene="floor">下壳内侧</button>')
    patch('<div class="bar" id="insideTools"', '''<div class="bar" id="floorTools" hidden><button data-mount="floor">下壳总览</button><button data-mount="floorLeft">左壁筋台</button><button data-mount="floorRight">右壁抽屉口</button></div>
<div class="bar" id="insideTools"''')
    patch('</style>', '''#floorTools button{font-size:13px;padding:0 10px}
@media(max-width:580px){#floorTools button{padding:0 6px;font-size:12px}footer:has(#floorTools:not([hidden])){flex-direction:column}}
</style>''')
    patch("const cam={","const cam={floor:[0,55],floorLeft:[59,19],floorRight:[-74,26],")
    patch(" inside:'01 上壳", """ floor:'02 下壳内侧 · 橙色为斜撑，青色为直补，珊瑚色为磁座托底',
 floorLeft:'左壁 · ① 前窄筋　② 抽屉止挡　③ 负压腔定位台　④ 后窗侧筋',
 floorRight:'右壁 · ① 负压腔定位台　② 进风口窄筋　③ 下磁座托底',
 inside:'01 上壳""")
    patch("if(focus.startsWith('inside'))return","if(focus.startsWith('floor'))return i===62?[0,0,0]:undefined;\n  if(focus.startsWith('inside'))return")
    patch(" $('insideTools').hidden=", " $('floorTools').hidden=!key.startsWith('floor');\n $('insideTools').hidden=")
    patch("!mount||fitting||key.startsWith('inside')","!mount||fitting||key.startsWith('inside')||key.startsWith('floor')")
    patch("function noteSize(){","""function noteSize(){
 if(scene.startsWith('floor')){
   $('gasketNote').textContent=thick===30&&scene==='floorRight'?'右壁 · ① 负压腔定位台　② 留空供宽抽屉通过　③ 下磁座托底':mountNotes[scene];return
 }""")
    patch("if(focus==='inside'){scale=", """if(focus==='floor'){scale=zoom*Math.min(.92*w/(x1-x0),.88*Math.max(h*.55,h-74)/(y1-y0))}
  if(focus==='floorLeft'||focus==='floorRight'){
   center=[focus==='floorLeft'?-98:98,-27,29];scale=zoom*Math.min(w/181,Math.max(h*.52,h-82)/113)
  }
  if(focus==='inside'){scale=""")
    patch("focus.startsWith('inside')&&p.i===61?", "focus.startsWith('floor')&&p.i===62?(focus==='floorLeft'?24:focus==='floorRight'?25:23):focus.startsWith('inside')&&p.i===61?")
    patch(' if(finish>=20){',''' if(finish>=23 && finish<=25){
   if((finish==24 && localP.x> -56.) || (finish==25 && localP.x<56.))discard;
   float x=abs(localP.x),y=localP.y,z=localP.z;
   bool left=localP.x<0.,wide=filterExtra>2.;
   bool inner=x<107.499 && y<=-20.999 && y>x-150.999;
   float light=.67+.47*key+.14*bounce;
   col=col*.79+vec3(.057,.077,.10);
   bool outline=left || (wide ? z<18.001 || x<=103.601 || (z<19.251 && x>=105.249) : z<23.001 || x<=104.001);
   bool chamber=inner && outline && y>=80.349-x && x>=101.349 && z>.499 && z<(left||!wide?31.501:26.951);
   bool lip=inner && y>=79.849-x && !wide && x>=100.849 && z<57.951 && (left?z>55.549:(z>57.049 && x<=104.001));
   bool stop=inner && left && x>=103.349 && y>=-47.201 && ((z>36.999 && z<52.001 && y<=-33.999) || (wide && z>55.549 && z<57.951));
   bool back=left && x>=98.199 && x<=101.864 && z>=-46.801 && z<=-44.599 && y<=-26.999 && y>=-44.511;
   bool magnet=!left && x>=101.999 && x<=(wide?103.601:104.001) && abs(z-60.75-filterExtra)<(wide?3.721:3.551) && y<=-32.824 && y>=-49.001 && length(vec2(z-60.75-filterExtra,y+32.825))>=(wide?3.718:3.548);
   if(chamber||lip)col=vec3(1.,.52,.075)*light;
   if(stop||back)col=vec3(.02,.79,.64)*light;
   if(magnet)col=vec3(1.,.32,.235)*light;
 }else if(finish>=20){''')
    patch("'mountRib'].includes(hash[1])","'mountRib','floor','floorLeft','floorRight'].includes(hash[1])")
    patch(" if(focus==='inside'){\n  if(Math.abs(ax)", """ if(focus.startsWith('floor')){
  if(focus==='floor'){
    if(Math.abs(ax)>.28||ay<.68||ay>1.25||scale<1.2)return;
    const wide=thick===30;
    const marks=[[-1,57,1,'前窄筋',wide?1:0],[-1,44,2,'内止挡',1],[-1,14,3,'定位台',0],[-1,-45,4,'后窗筋',1],
                 [1,14,1,'定位台',0],[1,57.5,2,'前窄筋',0],[1,wide?65.75:60.75,3,'磁座',2]];
    for(const [side,z,id,name,tint] of marks){
      if(wide&&side>0&&id===2)continue;
      const pos=add([side*(id===4?99.5:tint===2?102:104),tint===2?-32.825:0,z],relative);
      const x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
      const dy=side<0?(id===1?16:id===2?-9:0):(id===2?-9:0);
      const tx=x-side*scale*(id===1&&side<0?57:44),ty=y+dy;
      const col=['#9a4704','#006459','#a3342c'][tint],text=scale<2.1?id:id+'  '+name,r=scale<2.1?12:36;
      if(tx<r||tx>w-r||ty<14||ty>h-19)continue;
      svg.insertAdjacentHTML('beforeend','<g><path d="M'+x+' '+y+'L'+tx+' '+ty+'" stroke="white" stroke-width="3"/><path d="M'+x+' '+y+'L'+tx+' '+ty+'" stroke="'+col+'" stroke-width="1.6"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="'+col+'" stroke="white"/><rect x="'+(tx-r)+'" y="'+(ty-12)+'" width="'+2*r+'" height="24" rx="8" fill="'+col+'" stroke="white"/><text x="'+tx+'" y="'+(ty+4)+'" font-size="12" text-anchor="middle" fill="white">'+text+'</text></g>');
    }
    return
  }
  if(Math.abs(ax-cam[focus][0]*D)>.24||Math.abs(ay-cam[focus][1]*D)>.21)return;
  const left=focus==='floorLeft',wide=thick===30;
  const pins=left?[[1,wide?-103.35:-100.5,-15,57.4,-.072],[2,-103.35,-21,44.5,-.018],[3,-101,-14,15,.018],[4,-99.5,-15,-44.6,.015]]:
    [[1,101,-14,14,-.04],[2,100.5,-13,57.5,.01],[3,102,-32.825,60.75+(wide?5:0),.105]];
  for(const [id,X,Y,Z,off] of pins){
    if(!left&&wide&&id===2)continue;
    const pos=add([X,Y,Z],relative),x=w/2+panX+scale*dot(pos,right),y=h/2+panY-scale*dot(pos,up);
    const tx=x+off*w,ty=!left&&id===3?y+4:h/2+panY-scale*(left?45:48);
    if(tx<14||tx>w-14||ty<15||ty>h-16||y<0||y>h)continue;
    svg.insertAdjacentHTML('beforeend','<g stroke="#fff"><path d="M'+x+' '+y+'L'+tx+' '+ty+'" stroke-width="3"/><path d="M'+x+' '+y+'L'+tx+' '+ty+'" stroke="#163846" stroke-width="1.4"/><circle cx="'+x+'" cy="'+y+'" r="3" fill="#163846"/><circle cx="'+tx+'" cy="'+ty+'" r="12" fill="#163846"/><text x="'+tx+'" y="'+(ty+4.5)+'" text-anchor="middle" stroke="none" font-weight="600" font-size="13" fill="white">'+id+'</text></g>');
  }
  return
 }
 if(focus==='inside'){
  if(Math.abs(ax)""")
    return s
