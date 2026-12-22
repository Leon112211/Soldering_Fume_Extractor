// Renderer and interaction from Twin80-R8-F9/source/viewer.html + fallback.js
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],add=(a,b)=>a.map((x,i)=>x+b[i]),mul=(a,b)=>a.map(x=>x*b),clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
let w,h,scale,panX,panY,ax,ay,zoom,right,up,forward,center,mode,amt,cut,render,relative,light;
if(gl){
 const program=gl.createProgram();
 function shader(type,source){let sh=gl.createShader(type);gl.shaderSource(sh,source);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(program,sh)}
 shader(gl.VERTEX_SHADER,`#version 300 es
 precision highp float;
 layout(location=0) in vec3 p;
 uniform vec3 origin,X,Y,Z,shift;
 uniform vec2 size,pan;
 out vec3 q;out float x;out vec3 localP;
 void main(){
 localP=p;vec3 d=p+shift-origin;
 x=p.x+shift.x;
 q=vec3(dot(d,X),dot(d,Y),dot(d,Z));
 gl_Position=vec4(q.xy*size+pan,-q.z*.0014,1.);
 }`);
 shader(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 in vec3 q;in float x;in vec3 localP;uniform int finish;
 uniform vec4 color;uniform float clipX;uniform float fillLight;
 out vec4 pixel;
 void main(){
 if(x>clipX)discard;
 vec3 n=normalize(cross(dFdx(q),dFdy(q)));
 if(n.z<0.) n=-n;
 float key=max(0.,dot(n,normalize(vec3(-.4,.76,.63))));
 float bounce=max(0.,dot(n,normalize(vec3(.75,.31,.29))));
 float rim=pow(1.-clamp(n.z,0.,1.),3.);
 float spec=pow(max(0.,dot(n,normalize(vec3(-.3,.43,1.)))),28.);
 vec3 col=color.rgb*(.52+.49*key+.21*bounce)+vec3(.016+fillLight+.075*spec+.073*rim);
 // Approximate occlusion from the recess walls at the opening and finger well.
 if(finish==3){
   col+=vec3(.21,.21,.21)*pow(max(0.,dot(n,normalize(vec3(-.48,.42,1.)))),18.);
   col+=color.rgb*.20*pow(max(0.,dot(n,normalize(vec3(.62,.33,.62)))),8.);
 }
 if(finish==1||finish==2){
   vec2 yz=abs(localP.yz-vec2(2.175,44.5));
   vec2 b=yz-vec2(44.875,16.95);
   float sd=length(max(b,vec2(0.)))+min(max(b.x,b.y),0.)-3.;
   float depth=111.-localP.x;
   if(finish==1 && depth>=0. && depth<6.05 && sd<0.35){
     float edge=1.-smoothstep(0.025,0.54,abs(sd-.27));
     col*=1.-edge*(.15+.40*smoothstep(.0,.45,depth))-.24*smoothstep(.05,3.,depth);
   }
   if(finish==2){
     float seam=1.-smoothstep(0.,.37,abs(sd));
     col*=1.-.45*seam;
     if(yz.y<8.36 && localP.y<20.18 && localP.y>-31.55 && depth<=8.25)
       col*=1.-.45*smoothstep(0.,4.5,depth);
   }
 }
 if(finish==5)col=vec3(1.);
 pixel=vec4(col,color.a);
 }`);
 gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 const u=Object.fromEntries('origin X Y Z shift size pan color clipX fillLight finish'.split(' ').map(n=>[n,gl.getUniformLocation(program,n)]));
 for(let p of parts){
  p.vao=gl.createVertexArray();gl.bindVertexArray(p.vao);
  for(let [tar,arr] of [[gl.ARRAY_BUFFER,p.v],[gl.ELEMENT_ARRAY_BUFFER,p.ind]]){
   const buffer=gl.createBuffer();if(tar===gl.ARRAY_BUFFER)p.vertexBuffer=buffer;gl.bindBuffer(tar,buffer);gl.bufferData(tar,arr,gl.STATIC_DRAW)
  }
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,12,0)
 }
 gl.enable(gl.DEPTH_TEST);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
 render=list=>{
  gl.viewport(0,0,cv.width,cv.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  for(let [k,v] of [['origin',center],['X',right],['Y',up],['Z',forward]])gl.uniform3fv(u[k],v);
  gl.uniform2f(u.size,scale*2/w,scale*2/h);gl.uniform2f(u.pan,panX*2/w,-panY*2/h);gl.uniform1f(u.clipX,cut);gl.uniform1f(u.fillLight,light);
  for(let [p,s,c] of list){
   if(p.g==='space'){gl.enable(gl.BLEND);gl.depthMask(false)}
   const id=p.g.split('-').pop();
   gl.uniform1i(u.finish,p.g.startsWith('slice')?0:p.name.endsWith('照明 16 mm 短款 光圈')?5:p.name.includes('红色滚花')?3:id==='tray'?2:(id==='upper'||id==='lower')?1:0);
   gl.bindVertexArray(p.vao);gl.uniform3fv(u.shift,s);gl.uniform4f(u.color,...c,p.g==='space'?.29:1);
   gl.drawElements(gl.TRIANGLES,p.ind.length,gl.UNSIGNED_INT,0)
  }
  gl.disable(gl.BLEND);gl.depthMask(true)
 }
}else{
  const ctx=cv.getContext('2d');
 let img,zbuf;
 render=list=>{
  const W=cv.width,H=cv.height,ratio=W/w,S=scale*ratio;
  if(!img||W!==img.width||H!==img.height){img=ctx.createImageData(W,H);zbuf=new Float32Array(W*H)}
  const out=img.data;out.fill(0);zbuf.fill(-1e9);
  for(const [p,shift,c] of list){
   let {v,ind}=p, q=p.screen??=new Float32Array(v.length);
   let [dx,dy,dz]=add(shift,relative);
   for(let j=0;j<v.length;j+=3){
    let x=v[j]+dx,y=v[j+1]+dy,z=v[j+2]+dz;
    q[j]=W*.5+panX*ratio+S*(x*right[0]+z*right[2]);
    q[j+1]=H*.5+panY*ratio-S*(x*up[0]+y*up[1]+z*up[2]);
    q[j+2]=x*forward[0]+y*forward[1]+z*forward[2]
   }
   for(let i=0;i<ind.length;i+=3){
    const a=ind[i]*3,b=ind[i+1]*3,d=ind[i+2]*3,x=q[a],y=q[a+1],z=q[a+2],ux=q[b]-x,uy=q[b+1]-y,uz=q[b+2]-z,vx=q[d]-x,vy=q[d+1]-y,vz=q[d+2]-z,det=ux*vy-uy*vx;
    if(Math.abs(det)<.001)continue;
    const l=Math.max(0,Math.ceil(x+Math.min(0,ux,vx))),r=Math.min(W-1,Math.floor(x+Math.max(0,ux,vx))),top=Math.max(0,Math.ceil(y+Math.min(0,uy,vy))),bot=Math.min(H-1,Math.floor(y+Math.max(0,uy,vy)));
    if(l>r||top>bot)continue;
    const nx=(uy*vz-uz*vy)*S/det,ny=(ux*vz-uz*vx)*S/det,inv=1/Math.sqrt(nx*nx+ny*ny+1);
    const lum=.54+.48*Math.max(0,(-.38*nx+.72*ny+.6)*inv)+.20*Math.max(0,(.84*nx+.35*ny+.31)*inv),base=.016+light+.08*(1-inv)**3;
    let R=255*(c[0]*lum+base),G=255*(c[1]*lum+base),B=255*(c[2]*lum+base);
    for(let iy=top;iy<=bot;iy++)for(let ix=l;ix<=r;ix++){
     const u=((ix-x)*vy-(iy-y)*vx)/det,t=((iy-y)*ux-(ix-x)*uy)/det;
     if(u<0||t<0||u+t>1)continue;
     const k=iy*W+ix,depth=z+u*uz+t*vz;
     if(depth<zbuf[k]||v[a]+shift[0]+u*(v[b]-v[a])+t*(v[d]-v[a])>cut)continue;
     zbuf[k]=depth;
     const j=k*4;
     if(p.g==='space'&&out[j+3]){out[j]=out[j]*.7+R*.3;out[j+1]=out[j+1]*.7+G*.3;out[j+2]=out[j+2]*.7+B*.3}
     else{out[j]=R;out[j+1]=G;out[j+2]=B;out[j+3]=p.g==='space'?100:255}
    }
   }
  }
  ctx.putImageData(img,0,0)
 }

}
let tick=0;
function update(){if(!tick)tick=requestAnimationFrame(()=>{tick=0;draw()})}
function magnify(f,x=w/2,y=h/2){
 const z=clamp(zoom*f,.25,9);
 panX+=(x-w/2-panX)*(1-z/zoom);panY+=(y-h/2-panY)*(1-z/zoom);zoom=z;update()
}
const points=new Map();
cv.oncontextmenu=e=>e.preventDefault();
cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);points.set(e.pointerId,[e.clientX,e.clientY,!!e.button||e.shiftKey]);cv.style.cursor='grabbing'};
cv.onpointermove=e=>{
 const last=points.get(e.pointerId);if(!last)return;
 const dx=e.clientX-last[0],dy=e.clientY-last[1];
 if(points.size===2){
  const [x,y]=[...points.values()].find(p=>p!==last);
  const rect=cv.getBoundingClientRect();
  magnify(Math.hypot(e.clientX-x,e.clientY-y)/Math.max(1,Math.hypot(last[0]-x,last[1]-y)),(x+last[0])/2-rect.left,(y+last[1])/2-rect.top);
  panX+=dx/2;panY+=dy/2
 }else if(last[2]){panX+=dx;panY+=dy}
 else{ax-=dx*.009;ay=clamp(ay+dy*.009,-1.56,1.56)}
 points.set(e.pointerId,[e.clientX,e.clientY,last[2]]);update()
};
cv.onlostpointercapture=cv.onpointercancel=cv.onpointerup=e=>{points.delete(e.pointerId);cv.style.cursor=''};
cv.addEventListener('wheel',e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*(e.deltaMode?0.04:.0016)),e.offsetX,e.offsetY)},{passive:false});
cv.ondblclick=$('reset').onclick=()=>setMode(mode);
$('in').onclick=()=>magnify(1.23);$('out').onclick=()=>magnify(1/1.23);
