/* One on-demand camera and scene for both original geometry and GPU material renderers. */
const GDKViewUI=(()=>{
'use strict';const V=GDKViewport,$=id=>document.getElementById(id),stage=$('modelStage'),cpu=$('modelCanvas'),gpu=$('prodCanvas');
let camera=V.home(),mode='geometry',scene=null,bounds=null,version=0,modelIndex=-1,sceneDirty=true,panMode=false;
const quality=()=>$('prodQuality').value,active=()=>$('room-model').classList.contains('active');
const cpuBudget=()=>({low:2500,standard:8000,high:18000}[quality()]||8000);
function prepare(){if(!sceneDirty)return;const model=STUDIO.models[curModelIdx];scene=V.scene(model,PATCH.models[model?.file]||{},partHidden,selPartName);if(modelIndex!==curModelIdx||!bounds){bounds=V.bounds(model?.parts||[]);modelIndex=curModelIdx;camera=V.home();}sceneDirty=false;version++;}
function state(){prepare();return {camera,mode,scene,bounds,version};}
function resize(c){const r=c.getBoundingClientRect(),size=V.resolution(r.width,r.height,window.devicePixelRatio,quality());if(!size)return false;if(c.width!==size.width)c.width=size.width;if(c.height!==size.height)c.height=size.height;return true;}
function frame(){if(!active())return;$('modelQuality').value=quality();prepare();const c=mode==='geometry'?cpu:gpu;if(!resize(c))return;orbitYaw=camera.yaw;orbitPitch=camera.pitch;orbitZoom=camera.zoom;
 if(mode==='geometry'){const t=performance.now();renderModelNow();$('modelViewStatus').textContent='Geometry · '+(scene.parts.length)+' visible parts · '+(performance.now()-t).toFixed(1)+' ms CPU draw';}
 else document.dispatchEvent(new CustomEvent('gdk-viewport-render',{detail:state()}));
}
const request=V.coalescer(requestAnimationFrame,frame);
function sceneChanged(){sceneDirty=true;request();}
function setCamera(c){camera=V.sanitize(c);request();}
function reset(){camera=V.home();bounds=V.bounds(STUDIO.models[curModelIdx]?.parts||[]);$('modelViewPreset').value='iso';request();}
function fit(selection=false){prepare();const parts=selection?scene.parts.filter(p=>p.selected):scene.parts;if(selection&&!parts.length){$('modelViewStatus').textContent='Select a visible part first.';return;}bounds=V.bounds(parts);camera=V.sanitize({...camera,zoom:1,x:0,y:0});request();}
function switchMode(next){mode=next;cpu.hidden=next!=='geometry';gpu.hidden=next!=='material';$('modelGeometryTools').hidden=cpu.hidden;$('modelMaterialTools').hidden=gpu.hidden;$('prodGPUStatus').hidden=gpu.hidden;$('viewGeometry').setAttribute('aria-pressed',String(!cpu.hidden));$('viewMaterial').setAttribute('aria-pressed',String(!gpu.hidden));request();}
$('viewGeometry').onclick=()=>switchMode('geometry');$('viewMaterial').onclick=()=>{$('modelAlert').hidden=true;switchMode('material');};$('modelFit').onclick=()=>fit();$('modelFrameSelection').onclick=()=>fit(true);
$('modelViewPreset').onchange=e=>setCamera(V.preset(camera,e.target.value));$('modelZoomIn').onclick=()=>setCamera(V.zoom(camera,1.25));$('modelZoomOut').onclick=()=>setCamera(V.zoom(camera,.8));
$('modelPan').onclick=()=>{panMode=!panMode;$('modelPan').setAttribute('aria-pressed',String(panMode));cpu.style.cursor=gpu.style.cursor=panMode?'move':'grab';};
$('modelFullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else if(stage.requestFullscreen)await stage.requestFullscreen();else $('modelViewStatus').textContent='Fullscreen unavailable in this browser.';}catch{$('modelViewStatus').textContent='Fullscreen unavailable in this browser.';}};
$('modelPartSearch').oninput=renderPartList;
const pointers=new Map();
function distance(a,b){return Math.hypot(a.x-b.x,a.y-b.y);}
for(const c of [cpu,gpu]){
 c.addEventListener('contextmenu',e=>e.preventDefault());
 c.addEventListener('pointerdown',e=>{if(pointers.size>=2)return;pointers.set(e.pointerId,{x:e.clientX,y:e.clientY,pan:e.shiftKey||e.button===1||e.button===2||panMode});c.setPointerCapture(e.pointerId);c.focus({preventScroll:true});e.preventDefault();});
 c.addEventListener('pointermove',e=>{const previous=pointers.get(e.pointerId);if(!previous)return;const next={...previous,x:e.clientX,y:e.clientY};const r=c.getBoundingClientRect();if(pointers.size===2){const other=[...pointers.entries()].find(([id])=>id!==e.pointerId)[1];const before=distance(previous,other),after=distance(next,other);let cam=V.pan(camera,(next.x-previous.x)/2,(next.y-previous.y)/2,r.width,r.height);if(before>4&&after>4)cam=V.zoom(cam,after/before);setCamera(cam);}else if(previous.pan||e.shiftKey||panMode)setCamera(V.pan(camera,next.x-previous.x,next.y-previous.y,r.width,r.height));else setCamera(V.orbit(camera,next.x-previous.x,next.y-previous.y));pointers.set(e.pointerId,next);});
 for(const event of ['pointerup','pointercancel','lostpointercapture'])c.addEventListener(event,e=>pointers.delete(e.pointerId));
 c.addEventListener('wheel',e=>{e.preventDefault();const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?c.clientHeight:1);setCamera(V.zoom(camera,Math.exp(-Math.max(-600,Math.min(600,delta))*.0015)));},{passive:false});
 c.addEventListener('keydown',e=>{const arrows={ArrowLeft:[-20,0],ArrowRight:[20,0],ArrowUp:[0,-20],ArrowDown:[0,20]};if(arrows[e.key]){const [x,y]=arrows[e.key];setCamera(e.shiftKey?V.pan(camera,x,y,c.clientWidth,c.clientHeight):V.orbit(camera,x,y));}else if(['+','='].includes(e.key))setCamera(V.zoom(camera,1.25));else if(e.key==='-')setCamera(V.zoom(camera,.8));else if(e.key.toLowerCase()==='f')fit();else if(e.key==='Home')reset();else return;e.preventDefault();});
}
document.addEventListener('gdk-room-change',e=>{pointers.clear();if(e.detail==='model')request();});
document.addEventListener('fullscreenchange',request);
if(typeof ResizeObserver!=='undefined')new ResizeObserver(request).observe(stage);else window.addEventListener('resize',request);
$('prodQuality').addEventListener('input',request);$('modelQuality').onchange=e=>{$('prodQuality').value=e.target.value;$('prodQuality').dispatchEvent(new Event('input'));request();};
document.addEventListener('gdk-viewport-fallback',e=>{switchMode('geometry');$('modelAlert').hidden=false;$('modelAlert').textContent='Material renderer unavailable: '+e.detail+' · Geometry mode remains available.';});
viewportReady=true;request();
return {state,request,sceneChanged,reset,fit,cpuBudget,switchMode};
})();
