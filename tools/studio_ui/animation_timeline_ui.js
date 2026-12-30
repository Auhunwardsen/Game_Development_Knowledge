/* V24 timeline: view-only controls call the established V23 scrub method;
   playback remains owned by the existing animation clock. */
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const canvas=$('animTimeline'),status=$('animTimelineStatus'),trackLabels=$('animTimelineTracks'),zoom=$('animTimelineZoom'),scroll=$('animTimelineScroll');
const fit=$('animTimelineFit'),start=$('animTimelineStart'),end=$('animTimelineEnd');
if(!canvas||!status||!trackLabels||!zoom||!scroll||!fit||!start||!end)return;
const T=GDKAnimationTimeline;
const lanes=[{label:'Samples',height:24,color:'#91a7bf'},{label:'Release',height:24,color:'#f6c56f'},{label:'Contact',height:24,color:'#9acff9'},{label:'Audio cue',height:24,color:'#b9a9f5'},{label:'Tip speed',height:50,color:'#70d9c4'}];
const ruler=30,height=ruler+lanes.reduce((a,x)=>a+x.height,0);
let data=null,current=0,view=T.range(0),drag=null,queued=false,plot=null,plotKey='';
const active=()=>$('room-anim')?.classList.contains('active');
canvas.tabIndex=0;canvas.style.touchAction='none';
canvas.setAttribute('role','slider');canvas.setAttribute('aria-label','Animation timeline – scrub frame');canvas.setAttribute('aria-valuemin','0');
canvas.style.height=height+'px';canvas.style.width='100%';canvas.style.display='block';
trackLabels.replaceChildren();
const label=(txt,h,color)=>{const el=document.createElement('div');el.className='timeline-track-label';el.textContent=txt;el.style.height=h+'px';el.style.lineHeight=h+'px';if(color)el.style.setProperty('--timeline-track-color',color);return el;};
trackLabels.appendChild(label('Frame',ruler));
for(const x of lanes)trackLabels.appendChild(label(x.label,x.height,x.color));
function refresh(next,f){
  const n=Array.isArray(next?.frames)?next.frames.length:0;
  const old=data,oldFrame=current;
  current=T.frame(n,f);data=next;
  if(old!==next||n!==view.n){
    view=T.range(n);plot=null;plotKey='';
  }else if(oldFrame!==current)view=T.keepVisible(view,current);
  request();
}
function fallback(){
  if(typeof STUDIO!=='undefined'&&typeof curClipIdx!=='undefined'&&typeof animFrame!=='undefined')refresh(STUDIO.clips?.[curClipIdx]||null,animFrame);
}
function controls(){
  const n=view.n,maxStart=Math.max(0,n-view.shown);
  zoom.min='1';zoom.max=String(Math.min(16,Math.max(1,n)));zoom.step='.25';zoom.value=String(Math.min(Number(zoom.max),view.zoom));zoom.disabled=n<=1;
  scroll.min='0';scroll.max=String(maxStart);scroll.step='1';scroll.value=String(view.start);scroll.disabled=!maxStart;
  fit.disabled=!n;start.disabled=!n;end.disabled=!n;
  zoom.setAttribute('aria-valuetext',view.zoom.toFixed(2)+'× timeline zoom');
  scroll.setAttribute('aria-valuetext','Viewing frames '+view.start+' to '+view.end);
  canvas.setAttribute('aria-valuemax',String(Math.max(0,n-1)));canvas.setAttribute('aria-valuenow',String(current));canvas.setAttribute('aria-valuetext',n?'Frame '+current+' of '+(n-1):'No clip loaded');canvas.setAttribute('aria-disabled',String(!n));
  const fps=data?.report?.fps;
  const time=Number.isFinite(fps)&&fps>0?' · '+(current/fps).toFixed(2)+' s · '+fps+' fps':'';
  status.title='Speed plot uses original source telemetry; timing edits do not recompute speed measurements.';
  status.textContent=n?'Frame '+current+' / '+(n-1)+time+' · View '+view.start+'–'+view.end:'No animation clip loaded';
}
function request(){
  if(queued||!active())return;
  queued=true;
  requestAnimationFrame(()=>{queued=false;if(active())render();});
}
const theme=()=>({ink:'#dce6f0',muted:'#9baec1',bg:'#111923',ruler:'#182330',row:'#141e2a',line:'#2c3c4b',accent:'#f6c56f'});
function render(){
  controls();
  const rect=canvas.getBoundingClientRect(),width=Math.floor(rect.width);
  if(width<2||rect.height<2)return;
  // Match the CSS display size and cap raster memory (1.5× pixel density, <= 1.6M pixels).
  const cssH=Math.max(1,Math.floor(rect.height));
  const dpr=Math.max(.25,Math.min(1.5,window.devicePixelRatio||1,Math.sqrt(1600000/(width*cssH)),4096/width,4096/cssH));
  const pw=Math.max(1,Math.floor(width*dpr)),ph=Math.max(1,Math.floor(cssH*dpr));
  if(canvas.width!==pw)canvas.width=pw;
  if(canvas.height!==ph)canvas.height=ph;
  const ctx=canvas.getContext('2d');if(!ctx)return;
  ctx.setTransform(pw/width,0,0,ph/height,0,0);
  const P=theme();
  ctx.fillStyle=P.bg;ctx.fillRect(0,0,width,height);
  ctx.fillStyle=P.ruler;ctx.fillRect(0,0,width,ruler);
  let y=ruler;
  for(let i=0;i<lanes.length;i++){
    if(i%2===0){ctx.fillStyle=P.row;ctx.fillRect(0,y,width,lanes[i].height);}
    ctx.strokeStyle=P.line;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(0,y+.5);ctx.lineTo(width,y+.5);ctx.stroke();y+=lanes[i].height;
  }
  ctx.font='11px system-ui,sans-serif';ctx.textBaseline='middle';
  if(!view.n){ctx.fillStyle=P.muted;ctx.textAlign='center';ctx.fillText('Load a trace to inspect animation frames.',width/2,height/2);return;}
  const X=f=>T.xAt(view,f,width);
  const ticks=T.ticks(view,Math.max(2,Math.floor(width/80)));
  ctx.fillStyle=P.muted;ctx.textAlign='center';
  for(const f of ticks){
    const x=X(f);ctx.strokeStyle=P.line;ctx.beginPath();ctx.moveTo(x,20);ctx.lineTo(x,height);ctx.stroke();
    ctx.fillText(String(f),Math.max(12,Math.min(width-12,x)),12);
  }
  // Every bar represents original frame samples, not animation keyframes.
  const sy=ruler+12,left=X(view.start),right=X(view.end);
  ctx.fillStyle='#35485b';ctx.fillRect(left,sy-4,Math.max(3,right-left),8);
  if(view.shown<=180){
    ctx.strokeStyle='#8da0b4';ctx.lineWidth=1;
    for(let f=view.start;f<=view.end;f++){
      const x=X(f);ctx.beginPath();ctx.moveTo(x,sy-5);ctx.lineTo(x,sy+5);ctx.stroke();
    }
  }
  const positions={release:ruler+lanes[0].height+12,contact:ruler+lanes[0].height+lanes[1].height+12,audio:ruler+lanes[0].height+lanes[1].height+lanes[2].height+12};
  const colors={release:lanes[1].color,contact:lanes[2].color,audio:lanes[3].color};
  for(const m of T.markers(data)){
    if(m.frame<view.start||m.frame>view.end)continue;
    const x=X(m.frame),cy=positions[m.track];ctx.fillStyle=colors[m.track];ctx.beginPath();
    ctx.moveTo(x,cy-6);ctx.lineTo(x+6,cy);ctx.lineTo(x,cy+6);ctx.lineTo(x-6,cy);ctx.closePath();ctx.fill();
    ctx.textAlign=x<width-65?'left':'right';ctx.fillText('f'+m.frame,x+(x<width-65?10:-10),cy);
  }
  const speedY=height-lanes[4].height,speeds=data?.report?.telemetry?.tip_speeds_mps;
  const cols=Math.max(16,Math.min(1024,Math.floor(width)));
  const key=[view.start,view.end,cols].join(':');
  if(plotKey!==key||!plot){plot=T.envelope(speeds,view,cols);plotKey=key;}
  const graphTop=speedY+8,graphBottom=height-9,scale=plot.scale||1;
  const Y=v=>graphBottom-v/scale*(graphBottom-graphTop);
  ctx.strokeStyle=lanes[4].color;ctx.lineWidth=1.5;
  let previous=null;
  for(const b of plot.buckets){
    if(!b){previous=null;continue;}
    const x=X((b.start+b.end)/2);
    if(b.high>b.low){ctx.beginPath();ctx.moveTo(x,Y(b.low));ctx.lineTo(x,Y(b.high));ctx.stroke();}
    // Connect only consecutive fully measured samples/buckets.
    if(previous&&!previous.gap&&!b.gap){
      ctx.beginPath();ctx.moveTo(X(previous.last.frame),Y(previous.last.speed));ctx.lineTo(X(b.first.frame),Y(b.first.speed));ctx.stroke();
    }
    if(b.start===b.end){ctx.fillStyle=lanes[4].color;ctx.fillRect(X(b.first.frame)-1,Y(b.first.speed)-1,2,2);}
    previous=b;
  }
  ctx.textAlign='right';ctx.fillStyle=P.muted;
  ctx.fillText(plot.buckets.some(Boolean)?plot.scale.toFixed(2)+' m/s max · source telemetry':'No speed telemetry',width-10,speedY+8);
  if(current>=view.start&&current<=view.end){
    const x=X(current);ctx.strokeStyle=P.accent;ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(x,21);ctx.lineTo(x,height);ctx.stroke();
    ctx.fillStyle=P.accent;ctx.beginPath();ctx.moveTo(x-5,20);ctx.lineTo(x+5,20);ctx.lineTo(x,28);ctx.closePath();ctx.fill();
  }
}
function scrub(f){if(view.n&&typeof setAnimFrame==='function')setAnimFrame(T.frame(view.n,f));}
function hit(e){const r=canvas.getBoundingClientRect();scrub(T.atX(view,e.clientX-r.left,r.width));}
canvas.addEventListener('pointerdown',e=>{
  if(!view.n||(e.button!==0&&e.pointerType!=='touch'))return;
  drag=e.pointerId;canvas.setPointerCapture?.(drag);canvas.focus({preventScroll:true});hit(e);e.preventDefault();
});
canvas.addEventListener('pointermove',e=>{if(drag===e.pointerId)hit(e);});
for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,e=>{if(drag===e.pointerId)drag=null;});
canvas.addEventListener('keydown',e=>{
  const step=e.shiftKey?10:1;
  if(e.key==='ArrowLeft'||e.key==='ArrowDown')scrub(current-step);
  else if(e.key==='ArrowRight'||e.key==='ArrowUp')scrub(current+step);
  else if(e.key==='Home')scrub(0);
  else if(e.key==='End')scrub(view.n-1);
  else if(e.key==='PageUp')scrub(current+10);
  else if(e.key==='PageDown')scrub(current-10);
  else if(e.key==='+'||e.key==='='){view=T.zoomAt(view,view.zoom*1.5,current);request();}
  else if(e.key==='-'){view=T.zoomAt(view,view.zoom/1.5,current);request();}
  else return;
  e.preventDefault();
});
zoom.addEventListener('input',()=>{view=T.zoomAt(view,+zoom.value,current);request();});
scroll.addEventListener('input',()=>{view=T.range(view.n,view.zoom,+scroll.value);request();});
fit.addEventListener('click',()=>{view=T.range(view.n);request();});
start.addEventListener('click',()=>scrub(0));end.addEventListener('click',()=>scrub(view.n-1));
document.addEventListener('gdk-anim-frame',e=>{const d=e.detail||{};refresh(d.clip,d.frame);});
document.addEventListener('gdk-room-change',()=>{drag=null;if(active()){fallback();request();}});
if(typeof ResizeObserver!=='undefined')new ResizeObserver(request).observe(canvas);
else window.addEventListener('resize',request);
fallback();
})();
