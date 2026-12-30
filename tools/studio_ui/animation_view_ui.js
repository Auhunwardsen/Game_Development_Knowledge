/* Original animation orbit desk; on-demand CPU viewport, no inferred capture depth. */
const GDKAnimationViewUI=(()=>{
'use strict';
const V=GDKViewport,A=GDKAnimationView,$=id=>document.getElementById(id);
const canvas=$('animOrbitCanvas'),flat=$('animCanvas'),room=$('room-anim'),modelSelect=$('animViewModel'),status=$('animViewStatus');
if(!canvas||!flat||!room)return null;
let camera=V.home(),mode='orbit',clip=null,frameNo=0,layers={},onion=true,bounds=null,path=[],model=null,panMode=false,scaleMark=null;
const active=()=>room.classList.contains('active'),ground=()=>Number.isFinite(clip?.ground)?clip.ground:0;
const btn=id=>$(id);
function refreshBounds(){bounds=A.traceBounds(clip,model);path=A.trajectory(clip);scaleMark=clip?._hboxScale;}
function fit(){refreshBounds();camera=V.sanitize({...camera,zoom:1,x:0,y:0});request();}
function setCamera(c){camera=V.sanitize(c);request();}
function setStatus(s){if(status&&status.textContent!==s)status.textContent=s;}
function setMode(next){mode=next;flat.hidden=next!=='planar';canvas.hidden=next!=='orbit';btn('animViewPlanar')?.setAttribute('aria-pressed',String(next==='planar'));btn('animViewOrbit')?.setAttribute('aria-pressed',String(next==='orbit'));
 for(const id of ['animViewFit','animViewPreset','animViewZoomIn','animViewZoomOut','animViewPan'])if(btn(id))btn(id).disabled=next!=='orbit';
 if(modelSelect)modelSelect.disabled=next!=='orbit'||!A.prop(clip);
 if(next==='planar'){setStatus('Planar trace · original diagnostic view');if(active()&&typeof drawAnim==='function')drawAnim();}request();
}
function loadModelOptions(){
 if(!modelSelect)return;modelSelect.replaceChildren();
 modelSelect.add(new Option('Trace only',''));if(A.prop(clip))STUDIO.models.forEach((m,i)=>{if(Array.isArray(m.parts)&&m.parts.some(p=>p.v?.length&&p.f?.length))modelSelect.add(new Option(m.file||m.id||('Model '+(i+1)),String(i)));});
 const i=A.pairedIndex(clip,STUDIO.models,STUDIO.animation_preview_pair);modelSelect.value=i>=0?String(i):'';modelSelect.disabled=mode!=='orbit'||!A.prop(clip);model=i>=0?STUDIO.models[i]:null;
}
function setFrame(d){
 const next=d?.clip||null;
 if(next!==clip){clip=next;loadModelOptions();camera=V.home();if(btn('animViewPreset'))btn('animViewPreset').value='iso';refreshBounds();}
 frameNo=A.clampedFrame(clip,d?.frame);layers=d?.layers||{};onion=d?.onion!==false;
 if(scaleMark!==clip?._hboxScale)refreshBounds();
 request();
}
function resize(){const r=canvas.getBoundingClientRect(),quality=$('prodQuality')?.value||'standard',size=V.resolution(r.width,r.height,window.devicePixelRatio||1,quality);if(!size)return null;if(canvas.width!==size.width)canvas.width=size.width;if(canvas.height!==size.height)canvas.height=size.height;return Math.max(.5,canvas.width/r.width);}
function draw(){
 if(mode!=='orbit'||!active())return;
 const px=resize();if(!px)return;
 const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;if(!ctx)return;
 ctx.clearRect(0,0,w,h);const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,'#19232e');g.addColorStop(1,'#0d141d');ctx.fillStyle=g;ctx.fillRect(0,0,w,h);
 const text=(s,x,y,color='#aabdca',size=12)=>{ctx.fillStyle=color;ctx.font=(size*px)+'px system-ui, sans-serif';ctx.fillText(s,x,y);};
 if(!clip||!clip.frames?.length){text('No action trace available.',24*px,38*px);setStatus('Load a trace to inspect its motion.');return;}
 if(!bounds)refreshBounds();
 const P=A.projector(bounds,camera,w,h),scale=P.scale;
 const line=(a,b,color,width=1,alpha=1,dash=[])=>{const p=P.at(a),q=P.at(b);if(!p.every(Number.isFinite)||!q.every(Number.isFinite))return;ctx.save();ctx.globalAlpha=alpha;ctx.strokeStyle=color;ctx.lineWidth=width*px;ctx.lineCap='round';ctx.setLineDash(dash.map(n=>n*px));ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(q[0],q[1]);ctx.stroke();ctx.restore();};
 const circle=(at,r,color,alpha=1,dash=[],fill=false)=>{if(!(r>0))return;ctx.save();ctx.globalAlpha=alpha;ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=1.4*px;ctx.setLineDash(dash.map(n=>n*px));ctx.beginPath();for(let i=0;i<=48;i++){const a=i*Math.PI/24,p=P.at([at[0]+r*Math.cos(a),at[1]+r*Math.sin(a),0]);if(i===0)ctx.moveTo(p[0],p[1]);else ctx.lineTo(p[0],p[1]);}ctx.closePath();if(fill)ctx.fill();else ctx.stroke();ctx.restore();};
 const dot=(at,color,r,alpha=1)=>{if(!at)return;const p=P.at(at);ctx.save();ctx.globalAlpha=alpha;ctx.fillStyle=color;ctx.beginPath();ctx.arc(p[0],p[1],r*px,0,2*Math.PI);ctx.fill();ctx.restore();};
 const gridOn=btn('animGrid')?.checked!==false;
 if(gridOn){const gy=ground(),span=Math.max(1,bounds.span*1.45),step=10**Math.floor(Math.log10(span/6)),half=Math.ceil(span/(2*step))*step,xc=Math.round(bounds.center[0]/step)*step,zc=Math.round(bounds.center[2]/step)*step;
  for(let a=0;a<=Math.min(80,Math.round(2*half/step));a++){const q=-half+a*step;line([xc+q,gy,zc-half],[xc+q,gy,zc+half],'#435363',.65,.55);line([xc-half,gy,zc+q],[xc+half,gy,zc+q],'#435363',.65,.55);}
  line([xc-half,gy,0],[xc+half,gy,0],'#b76c64',1.1,.85);line([0,gy,zc-half],[0,gy,zc+half],'#4d9fbd',1.1,.8);
  // Reference-only display plane: measured points lie in Z=0.
  line([bounds.lo[0],gy,0],[bounds.hi[0],gy,0],'#93a8b9',1.8,1);
 }
 const stride=Math.max(1,Math.ceil(path.length/1200));let prev=null;for(let i=0;i<path.length;i+=stride){const p=path[i];if(p&&prev)line(prev,p,'#e5b36a',1.3,.75,[3,4]);prev=p;}if(path.length>1&&prev&&path[path.length-1])line(prev,path[path.length-1],'#e5b36a',1.3,.75,[3,4]);
 if(path[0])dot(path[0],'#7ddac7',3);if(path[path.length-1])dot(path[path.length-1],'#edbc71',3);
 function pose(n,a,ghost,hasMesh){if(n<0||n>=clip.frames.length)return;const f=A.pose(clip,n,layers);if(!f)return;
  if(f.aoe){circle(f.aoe.at,f.aoe.visual,ghost||'#6ebcda',a,[5,4]);circle(f.aoe.at,f.aoe.hitbox,ghost||'#f28b97',a);}
  if(f.target)circle(f.target.at,f.target.r,ghost||'#f28b97',a,[3,3]);
  for(const p of f.parts){const col=ghost||(p.name.includes('bell')?'#efbd74':'#8bc8dc');line(p.a,p.b,col,hasMesh?2:Math.max(2,Math.min(18,p.r*scale*.8/px)),a*(hasMesh?.65:1));dot(p.a,col,2.5,a);dot(p.b,col,2.5,a);}
  if(f.weapon)line(f.weapon.a,f.weapon.b,ghost||'#f3c76e',3.5,a);
  if(f.projectile){circle(f.projectile.at,f.projectile.r,ghost||'#edbc71',a,[],true);dot(f.projectile.at,ghost||'#edbc71',3,a);}
  if(!ghost){dot(f.com,'#f0e4b0',3.3,a);for(const ft of f.feet)dot(ft.at,ft.planted?'#78dfbd':'#efbd74',3.5,a);}
 }
 if(onion){pose(frameNo-2,.16,'#8296aa',false);pose(frameNo-1,.32,'#94a9bd',false);pose(frameNo+1,.22,'#79c8e0',false);}
 const d=model?A.delta(clip,frameNo):null;
 const shadeColor=(hex,k)=>'#'+[1,3,5].map(i=>Math.min(255,Math.max(0,Math.round(parseInt(hex.slice(i,i+2),16)*k))).toString(16).padStart(2,'0')).join('');
 if(model&&d&&layers.crate!==false){for(const t of A.meshTriangles(model,d,P)){ctx.fillStyle=shadeColor(t.color,t.shade);ctx.globalAlpha=1;ctx.beginPath();ctx.moveTo(t.p[0][0],t.p[0][1]);ctx.lineTo(t.p[1][0],t.p[1][1]);ctx.lineTo(t.p[2][0],t.p[2][1]);ctx.closePath();ctx.fill();}ctx.globalAlpha=1;}
 pose(frameNo,1,null,!!model&&!!d);
 // Axis orientation widget drawn at a fixed screen position.
 const ox=w-56*px,oy=56*px,origin=P.at(bounds.center),r=Math.max(.65,bounds.span)*.12;
 for(const [axis,col,label] of [[0,'#e17f7d','X'],[1,'#92dbb2','Y'],[2,'#65bce4','Z']]){const q=[...bounds.center];q[axis]+=r;const v=P.at(q),len=Math.max(1,Math.hypot(v[0]-origin[0],v[1]-origin[1])),dx=(v[0]-origin[0])/len*20*px,dy=(v[1]-origin[1])/len*20*px;ctx.strokeStyle=col;ctx.lineWidth=1.8*px;ctx.beginPath();ctx.moveTo(ox,oy);ctx.lineTo(ox+dx,oy+dy);ctx.stroke();text(label,ox+dx+3*px,oy+dy-3*px,col,10);}
 text('ORTHOGRAPHIC',15*px,23*px,'#e8f1f7',11);text('XY TRACE · DISPLAY Z = 0',15*px,40*px,'#acbccb',10);
 if(model&&d)text('MESH PREVIEW · XY DELTA ONLY',15*px,57*px,'#edbc71',10);
 const fps=Number.isFinite(clip.report?.fps)&&clip.report.fps>0?clip.report.fps:0,spd=clip.report?.telemetry?.tip_speeds_mps?.[frameNo];
 text('Frame '+frameNo+' / '+(clip.frames.length-1)+(fps?'  ·  '+(frameNo/fps).toFixed(2)+' s':'')+(Number.isFinite(spd)?'  ·  '+spd.toFixed(2)+' m/s':''),15*px,h-18*px,'#d5e3ed',11);
 setStatus(model&&d?'Selected asset mesh with XY trace delta; source depth and deformation not measured.':'Measured planar trace in orbit space · depth unmeasured');
}
const request=V.coalescer(requestAnimationFrame,draw);
btn('animViewPlanar')?.addEventListener('click',()=>setMode('planar'));btn('animViewOrbit')?.addEventListener('click',()=>setMode('orbit'));
btn('animViewFit')?.addEventListener('click',fit);btn('animViewPreset')?.addEventListener('change',e=>setCamera(V.preset(camera,e.target.value)));
btn('animViewZoomIn')?.addEventListener('click',()=>setCamera(V.zoom(camera,1.25)));btn('animViewZoomOut')?.addEventListener('click',()=>setCamera(V.zoom(camera,.8)));
btn('animViewPan')?.addEventListener('click',()=>{panMode=!panMode;btn('animViewPan').setAttribute('aria-pressed',String(panMode));canvas.style.cursor=panMode?'move':'grab';});
btn('animGrid')?.addEventListener('change',request);
modelSelect?.addEventListener('change',()=>{const i=Number(modelSelect.value);model=modelSelect.value!==''&&A.prop(clip)&&Number.isInteger(i)?STUDIO.models[i]||null:null;fit();});
const pointers=new Map(),dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
canvas.addEventListener('contextmenu',e=>e.preventDefault());
canvas.addEventListener('pointerdown',e=>{if(pointers.size>=2)return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,pan:e.shiftKey||e.button===2||panMode});canvas.setPointerCapture?.(e.pointerId);canvas.focus({preventScroll:true});e.preventDefault();});
canvas.addEventListener('pointermove',e=>{const p=pointers.get(e.pointerId);if(!p)return;const n={...p,x:e.clientX,y:e.clientY},r=canvas.getBoundingClientRect();if(pointers.size===2){const other=[...pointers.entries()].find(([i])=>i!==e.pointerId)[1],a=dist(p,other),b=dist(n,other);let c=V.pan(camera,(n.x-p.x)/2,(n.y-p.y)/2,r.width,r.height);if(a>4&&b>4)c=V.zoom(c,b/a);setCamera(c);}else if(p.pan||panMode||e.shiftKey)setCamera(V.pan(camera,n.x-p.x,n.y-p.y,r.width,r.height));else setCamera(V.orbit(camera,n.x-p.x,n.y-p.y));pointers.set(e.pointerId,n);});
for(const k of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(k,e=>pointers.delete(e.pointerId));
canvas.addEventListener('wheel',e=>{e.preventDefault();const d=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?canvas.clientHeight:1);setCamera(V.zoom(camera,Math.exp(-Math.max(-600,Math.min(600,d))*.0015)));},{passive:false});
canvas.addEventListener('keydown',e=>{const keys={ArrowLeft:[-20,0],ArrowRight:[20,0],ArrowUp:[0,-20],ArrowDown:[0,20]};if(keys[e.key]){const [x,y]=keys[e.key];setCamera(e.shiftKey||panMode?V.pan(camera,x,y,canvas.clientWidth,canvas.clientHeight):V.orbit(camera,x,y));}else if(e.key==='+'||e.key==='=')setCamera(V.zoom(camera,1.25));else if(e.key==='-')setCamera(V.zoom(camera,.8));else if(e.key.toLowerCase()==='f')fit();else if(e.key==='Home'){camera=V.home();if(btn('animViewPreset'))btn('animViewPreset').value='iso';request();}else return;e.preventDefault();});
document.addEventListener('gdk-anim-frame',e=>setFrame(e.detail));
document.addEventListener('gdk-room-change',e=>{pointers.clear();if(e.detail==='anim')request();});
$('prodQuality')?.addEventListener('change',request);
document.addEventListener('fullscreenchange',request);
if(typeof ResizeObserver!=='undefined')new ResizeObserver(request).observe(canvas.parentElement||canvas);else window.addEventListener('resize',request);
if(typeof curClipIdx!=='undefined'&&typeof animFrame!=='undefined')setFrame({clip:STUDIO.clips[curClipIdx],frame:animFrame,layers:typeof layerVis!=='undefined'?layerVis:{},onion:$('animOnion')?.checked!==false});
setMode('orbit');
return {setFrame,fit,setMode,getState:()=>({mode,camera:{...camera},frame:frameNo,model:!!model})};
})();
