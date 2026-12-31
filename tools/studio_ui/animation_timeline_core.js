/* V24: a bounded, evidence-only animation timeline. Frames are sample indices, not fabricated keys. */
const GDKAnimationTimeline=(()=>{
'use strict';
const finite=(v,otherwise=0)=>Number.isFinite(v)?v:otherwise;
const clamp=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
const count=n=>clamp(Math.floor(finite(n)),0,Number.MAX_SAFE_INTEGER);
const frame=(n,v)=>clamp(Math.round(finite(v)),0,Math.max(0,count(n)-1));
function range(n,zoom=1,start=0){
  n=count(n);
  zoom=clamp(finite(zoom,1),1,Math.min(16,Math.max(1,n)));
  if(!n)return {n:0,zoom:1,start:0,end:0,shown:0};
  const shown=n===1?1:clamp(Math.ceil(n/zoom),2,n);
  start=clamp(Math.round(finite(start)),0,n-shown);
  return {n,zoom,start,end:start+shown-1,shown};
}
function zoomAt(v,zoom,anchor){
  const next=range(v.n,zoom);
  let f=frame(v.n,anchor);
  if(f<v.start||f>v.end)f=Math.round((v.start+v.end)/2);
  const ratio=v.end>v.start?clamp((f-v.start)/(v.end-v.start),0,1):.5;
  return range(v.n,zoom,f-ratio*(next.shown-1));
}
function keepVisible(v,f){
  f=frame(v.n,f);
  // Page with a little preceding context, rather than re-binning the whole plot every playback frame.
  const margin=Math.floor(Math.max(0,v.shown-1)*.15);
  if(f<v.start)return range(v.n,v.zoom,f-(v.shown-1)+margin);
  if(f>v.end)return range(v.n,v.zoom,f-margin);
  return v;
}
function edges(width,pad=10){
  width=Math.max(1,finite(width,1));
  const inset=Math.min(Math.max(0,pad),width*.2);
  return {left:inset,right:width-inset,span:Math.max(1,width-2*inset)};
}
function xAt(v,f,width){
  const g=edges(width);
  return v.shown>1?g.left+(f-v.start)/(v.end-v.start)*g.span:(g.left+g.right)/2;
}
function atX(v,x,width){
  const g=edges(width);
  return v.shown?frame(v.n,v.start+clamp((finite(x)-g.left)/g.span,0,1)*Math.max(0,v.shown-1)):0;
}
function ticks(v,target=8){
  if(!v.shown)return [];
  if(v.shown===1)return [v.start];
  target=clamp(Math.floor(finite(target,8)),2,20);
  const wanted=(v.end-v.start)/target,base=10**Math.floor(Math.log10(Math.max(1,wanted)));
  const step=[1,2,5,10].map(x=>x*base).find(x=>x>=wanted)||1;
  const out=[];
  for(let f=Math.ceil(v.start/step)*step;f<=v.end&&out.length<22;f+=step)out.push(f);
  return out;
}
function markers(clip){
  const n=Array.isArray(clip?.frames)?clip.frames.length:0,ev=clip?.events||{};
  return [{track:'release',frame:ev.release??ev.active_start,label:'Release / active start'},
          {track:'contact',frame:ev.contact??ev.active_end,label:'Contact / active end'},
          {track:'audio',frame:clip?.sfx_frame,label:clip?.linked_audio?'Audio cue':'Audio preview cue (unlinked)'}]
    .filter(m=>Number.isInteger(m.frame)&&m.frame>=0&&m.frame<n);
}
/* Exact samples are returned for small ranges. Long ranges use min/max envelopes per pixel bucket.
   Empty/invalid values never become zero or bridge gaps in the polyline. */
function envelope(values,v,columns=512){
  if(!Array.isArray(values)||!values.length||!v.shown||v.start>=values.length)return {scale:0,buckets:[]};
  columns=clamp(Math.floor(finite(columns,512)),1,2048);
  const stride=Math.max(1,Math.ceil(v.shown/columns)),buckets=[];
  let scale=0;
  for(let s=v.start;s<=v.end;s+=stride){
    const e=Math.min(v.end,s+stride-1);
    let low=Infinity,high=-Infinity,first=null,last=null,valid=0;
    for(let f=s;f<=Math.min(e,values.length-1);f++){
      const k=values[f];
      if(typeof k!=='number'||!Number.isFinite(k)||k<0)continue;
      low=Math.min(low,k);high=Math.max(high,k);valid++;
      if(first===null)first={frame:f,speed:k};
      last={frame:f,speed:k};
    }
    if(valid){
      scale=Math.max(scale,high);
      buckets.push({start:s,end:e,low,high,first,last,gap:valid<e-s+1});
    }else buckets.push(null);
  }
  return {scale,buckets};
}
return {frame,range,zoomAt,keepVisible,xAt,atX,ticks,markers,envelope};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKAnimationTimeline;
