from pathlib import Path
import os

w=Path(__file__).parent
out=Path.cwd()

s=Path('Preview.html').read_text()
s=s.replace('<title>Twin80 · 整机预览 · 流线进风口 · 8 / 10 / 12 mm 飞边</title>','<title>Twin80 · A10 外排罩密封垫</title>')
s=s.replace('</style>',"""header,#installed,footer,#panel,#gasketNote,#tags{display:none!important}
#strip{padding:14px 12px 4px;text-align:center;font-size:18px;font-weight:700}
#strip span{color:#b44a08}
#options,#bottom{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px;padding:8px 6px}
#options button,#bottom button,#bottom select{background:white;box-shadow:0 1px 4px #1232;font-size:14px}
#options button[aria-pressed=true]{background:#006e63}
#explain{text-align:center;padding:4px 14px 12px;font-size:15px;color:#1b3947}
#bottom{padding-bottom:14px}#bottom input{accent-color:#067766;max-width:30vw}
main{mask-image:none;background:none}#cv{filter:drop-shadow(0 8px 7px #102c4124)}
@media(max-width:650px){#options button,#bottom button,#bottom select{font-size:12px;padding:0 7px}#strip{font-size:16px}}
</style>""")
s=s.replace('<main><canvas','''<div id="strip">Twin80　<span>A10 外排罩密封垫 · 上下各 3 mm · 孔外 2 mm</span></div>
<div id="options"><button data-stage="0">单看垫片</button><button data-stage="1">贴合位置</button><button data-stage="2">移开垫片</button><button data-stage="3">机背装配</button><button data-stage="4">合上外罩</button></div>
<main><canvas''').replace('</main>','''</main><div id="explain"></div><div id="bottom"><select id="diam" aria-label="排风管径"><option value="75">Ø75 mm</option><option selected value="80">Ø80 mm</option><option value="100">Ø100 mm</option><option value="125">Ø125 mm</option></select><button id="resetA">复位</button><button id="smaller">−</button><button id="bigger">＋</button><span>合拢</span><input type="range" min="0" max="100" value="0" id="sep" aria-label="机背拆分程度"><span>拆开</span></div>''')
s=s.replace("let turn='',outlet=0","let stageA=1,amount=0;let turn='',outlet=0")
s=s.replace("function shift(p,s){","""function shift(p,s){
 const num=p.i,ductA=num>=144&&num<=147;
 if(stageA===0)return num===144?[0,0,0]:undefined;
 if(stageA<=2)return ductA?[0,0,num===144&&stageA===2?68:0]:undefined;
 if(ductA)return [0,0,-amount*(num===144?108:216)];
""")
s=s.replace("const pull=mode==='gasket'?1:", "const pull=stageA<=2?1:")
s=s.replace('  list.push([p,move,c]);',"""  if(p.i===144)c=rgb('FF8B16');
  if(p.i===145)c=rgb('198FA0');
  if(p.i===147)c=rgb('465E70');
  list.push([p,move,c]);""")
s=s.replace('const hash=location.hash',"""const stA=(id,sep=id===3?1:0)=>{
 stageA=id;amount=sep;outlet=+$('diam').value;$('outlet').value=String(outlet);go('home');
 [ax,ay]=[[0,0],[9,8],[54,17],[112,15],[148,16]][id].map(x=>x*D);
 $('sep').value=100*amount;
 $('explain').textContent=['外框 204.80 × 94.55 mm，内孔 178 × 88.55 mm，含胶厚 1 mm，上角 C1，下角 C9.1。','孔外留宽 2.00 mm，左右各宽 13.40 mm。橙色垫片贴入外排罩内侧 0.70 mm 深槽，闭合压缩 30%。','橙色垫片移开后，可看到槽内的八颗磁铁（青色）。','A10 夹在机背与外排罩之间。拖动滑杆可查看合拢过程。','合上后垫片夹在接缝里，从外面看不到。'][id];
 for(const b of all('[data-stage]'))b.setAttribute('aria-pressed',+b.dataset.stage===id);
 update();
};
for(const b of all('[data-stage]'))b.onclick=()=>stA(+b.dataset.stage);
$('diam').onchange=$('resetA').onclick=()=>stA(stageA,amount);
$('sep').oninput=()=>{let a=+$('sep').value/100;stA(a?3:4,a)};
$('smaller').onclick=()=>magnify(.8);$('bigger').onclick=()=>magnify(1.25);
document.addEventListener('keydown',e=>{if(e.key==='Escape')stA(stageA,amount)});
const hash=location.hash""")
s=s.replace("})().catch(e=>","stA(1);\n})().catch(e=>")
s=s.replace('#strip{padding:', '#direction{display:none!important}#strip{padding:')
s=s.replace('<select id="diam"', '<select id="aDir" aria-label="出管方向"><option value="">后出 12°</option><option value="Up">垂直向上</option><option value="Right">水平向右</option></select><select id="diam"')
s=s.replace("stageA=id;amount=sep;","stageA=id;amount=sep;turn=$('aDir').value;").replace("$('diam').onchange=$('resetA')","$('aDir').onchange=$('diam').onchange=$('resetA')")
s=s.replace('window.twin={turn,rim','window.twin={stageA,turn,rim')
file=out/'A10.html';file.write_text(s)
