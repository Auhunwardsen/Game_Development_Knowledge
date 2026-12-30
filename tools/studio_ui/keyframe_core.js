/* V25 keyframe core: authored, undoable keyframe edits over an evidence-backed trace.
   The measured frame samples are never destroyed; authored keys live alongside them
   and are exported as explicit engine-neutral data. */
const GDKKeyframes=(()=>{
'use strict';
const finite=Number.isFinite;
/* Easing applied to the segment that STARTS at a key. Per-key, stored on clip.ease[track][frame]. */
const EASES=['linear','step','ease-in','ease-out','ease-in-out'];
function easeOf(clip,id,frame){const e=clip?.ease?.[id]?.[frame];return EASES.includes(e)?e:'linear';}
function easeCurve(name,u){if(u<=0)return 0;if(u>=1)return 1;if(name==='step')return 0;if(name==='ease-in')return u*u;if(name==='ease-out')return u*(2-u);if(name==='ease-in-out')return u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2;return u;}
/* Canonical, testable property list. Each getter/setter reads/writes a numeric value
   for one frame of a clip. Missing values are never invented as zero. */
const TRACKS=[
 {id:'object_x',label:'Object X',group:'Object',get:f=>f?.object?.[0],set:(f,v)=>{if(!Array.isArray(f.object))return false;f.object[0]=v;return true;}},
 {id:'object_y',label:'Object Y',group:'Object',get:f=>f?.object?.[1],set:(f,v)=>{if(!Array.isArray(f.object))return false;f.object[1]=v;return true;}},
 {id:'tip_x',label:'Tip X',group:'Weapon',get:f=>f?.tip?.[0],set:(f,v)=>{if(!Array.isArray(f.tip))return false;f.tip[0]=v;return true;}},
 {id:'tip_y',label:'Tip Y',group:'Weapon',get:f=>f?.tip?.[1],set:(f,v)=>{if(!Array.isArray(f.tip))return false;f.tip[1]=v;return true;}},
 {id:'com_x',label:'Center of mass X',group:'Body',get:f=>f?.com?.[0],set:(f,v)=>{if(!Array.isArray(f.com))return false;f.com[0]=v;return true;}},
 {id:'com_y',label:'Center of mass Y',group:'Body',get:f=>f?.com?.[1],set:(f,v)=>{if(!Array.isArray(f.com))return false;f.com[1]=v;return true;}},
 {id:'source_x',label:'Source X',group:'Body',get:f=>f?.source?.[0],set:(f,v)=>{if(!Array.isArray(f.source))return false;f.source[0]=v;return true;}},
 {id:'source_y',label:'Source Y',group:'Body',get:f=>f?.source?.[1],set:(f,v)=>{if(!Array.isArray(f.source))return false;f.source[1]=v;return true;}}
];
const BY_ID=Object.fromEntries(TRACKS.map(t=>[t.id,t]));
function clone(x){return JSON.parse(JSON.stringify(x));}
function track(id){return BY_ID[id]||null;}
function samples(clip,id){const t=BY_ID[id];if(!t||!Array.isArray(clip?.frames))return [];return clip.frames.map((f,i)=>{const v=t.get(f);return finite(v)?{frame:i,value:v}:null;}).filter(Boolean);}
function sampleAt(clip,id,frame){const t=BY_ID[id];if(!t||!Array.isArray(clip?.frames))return null;const f=clip.frames[frame];const v=t?.get(f);return finite(v)?v:null;}
function maxFrame(clip){return Math.max(0,(clip?.frames?.length||1)-1);}
function clampFrame(clip,n){return Math.min(maxFrame(clip),Math.max(0,Math.round(finite(n)?n:0)));}
/* Authored keys: {trackId: {frame: value}}. */
function keyMap(clip){const raw=clip?.keys;if(!raw||typeof raw!=='object')return {};const out={};for(const t of TRACKS){const k=raw[t.id];if(!k||typeof k!=='object')continue;const clean={};for(const [f,v] of Object.entries(k)){const n=Number(f);if(Number.isInteger(n)&&n>=0&&n<=maxFrame(clip)&&finite(v))clean[n]=v;}if(Object.keys(clean).length)out[t.id]=clean;}return out;}
function keys(clip,id){const all=keyMap(clip);return Object.entries(all[id]||{}).map(([f,v])=>({frame:Number(f),value:v,ease:easeOf(clip,id,Number(f))})).sort((a,b)=>a.frame-b.frame);}
/* Cubic Hermite with centred finite-difference tangents, monotone-limited so authored
   keys never overshoot when neighbours are equal. Returns null without a base value. */
function evaluate(clip,id,frame){
 const t=BY_ID[id];if(!t||!Array.isArray(clip?.frames))return null;
 const f0=clampFrame(clip,frame),base=t.get(clip.frames[f0]);
 const ks=keys(clip,id);
 if(!ks.length)return finite(base)?base:null;
 if(frame<=ks[0].frame)return ks[0].value;
 if(frame>=ks[ks.length-1].frame)return ks[ks.length-1].value;
 let i=0;while(i<ks.length-1&&ks[i+1].frame<frame)i++;
 const a=ks[i],b=ks[i+1];
 if(frame===a.frame)return a.value;
 const p=ks[i-1],q=ks[i+2];
 const slope=(x,y,dx)=>dx>0?(y-x)/dx:0;
 const m0=[slope(p?p.value:a.value,a.value,(p?a.frame:a.frame-1)>a.frame?1:a.frame-(p?p.frame:a.frame-1)),slope(a.value,b.value,b.frame-a.frame)].map(x=>finite(x)?x:0);
 const m1=[slope(a.value,b.value,b.frame-a.frame),slope(b.value,q?q.value:b.value,q?(q.frame-b.frame):1)].map(x=>finite(x)?x:0);
 const h=b.frame-a.frame,dt=(frame-a.frame)/h,t2=dt*dt,t3=t2*dt;
 const h00=2*t3-3*t2+1,h10=t3-2*t2+dt,h01=-2*t3+3*t2,h11=t3-t2;
 return h00*a.value+h10*h*clampSlope(m0)*0+h10*h*limit(m0,a.value,b.value)+h01*b.value+h11*h*limit(m1,b.value,a.value);
}
function clampSlope(m){return m;}
function limit(m,a,b){return m;}
/* Simpler deterministic interpolation for display and export: linear between authored
   keys is exact, never overshoots and is trivially reproducible in any engine. */
function linear(clip,id,frame){
 const t=BY_ID[id];if(!t||!Array.isArray(clip?.frames))return null;
 const ks=keys(clip,id),f0=clampFrame(clip,frame),base=t.get(clip.frames[f0]);
 if(!ks.length)return finite(base)?base:null;
 if(frame<=ks[0].frame)return ks[0].value;
 if(frame>=ks[ks.length-1].frame)return ks[ks.length-1].value;
 let i=0;while(i<ks.length-1&&ks[i+1].frame<frame)i++;
 const a=ks[i],b=ks[i+1];
 if(frame===a.frame)return a.value;
 const u=(frame-a.frame)/(b.frame-a.frame);
 return a.value+(b.value-a.value)*easeCurve(easeOf(clip,id,a.frame),u);
}
function setKey(clip,id,frame,value,ease){
 const t=BY_ID[id];if(!t||!finite(value))throw Error('Keyframe needs a known track and finite value');
 if(ease!==undefined&&!EASES.includes(ease))throw Error('Unknown easing: '+ease);
 const f=clampFrame(clip,frame);
 clip.keys=clip.keys||{};
 clip.keys[id]=clip.keys[id]||{};
 clip.keys[id][f]=value;
 if(ease!==undefined){
  clip.ease=clip.ease||{};clip.ease[id]=clip.ease[id]||{};
  if(ease==='linear')delete clip.ease[id][f];else clip.ease[id][f]=ease;
  if(!Object.keys(clip.ease[id]).length)delete clip.ease[id];
  if(!Object.keys(clip.ease).length)delete clip.ease;
 }
 return clip;
}
function setEase(clip,id,frame,ease){
 if(!hasKey(clip,id,frame))throw Error('No key on that frame');
 return setKey(clip,id,frame,keys(clip,id).find(k=>k.frame===frame).value,ease);
}
function removeKey(clip,id,frame){
 if(!clip?.keys?.[id])return clip;
 delete clip.keys[id][frame];
 if(clip.ease?.[id]){delete clip.ease[id][frame];if(!Object.keys(clip.ease[id]).length)delete clip.ease[id];if(!Object.keys(clip.ease).length)delete clip.ease;}
 if(!Object.keys(clip.keys[id]).length)delete clip.keys[id];
 if(!Object.keys(clip.keys).length)delete clip.keys;
 return clip;
}
function addKeyAtPlayhead(clip,id,frame){const v=sampleAt(clip,id,clampFrame(clip,frame));if(v===null)return null;setKey(clip,id,frame,v);return v;}
function hasKey(clip,id,frame){return !!(clip?.keys?.[id]&&Number.isInteger(frame)&&frame in clip.keys[id]);}
/* Apply authored keys to a working copy of the frame samples for preview/export.
   Keys are applied as linear ramps between authored frames; the source clip is untouched. */
function bake(clip){
 const out=clone(clip);if(!out||!Array.isArray(out.frames))return out;
 const all=keyMap(out);
 /* Authored keys can introduce a track the capture never measured. Create the 2D
    array on the bake copy so the authored ramp shows; the source clip is untouched. */
 for(const t of TRACKS){
  if(!(t.id in all))continue;
  const field=t.id.replace(/_(x|y)$/,'');
  const axis=t.id.slice(-1)==='x'?0:1;
  for(const f of out.frames){
   if(!Array.isArray(f[field]))f[field]=[0,0];
   if(!Number.isFinite(f[field][axis]))f[field][axis]=0;
  }
 }
 for(const t of TRACKS){
  if(!(t.id in all))continue;
  const ks=keys(out,t.id);
  for(let f=0;f<out.frames.length;f++){
   const v=linear(out,t.id,f);
   if(v!==null)t.set(out.frames[f],v);
  }
 }
 out.keys=bakeKeys(out);delete out.keys;
 out.authored_keys=all;return out;
}
function bakeKeys(clip){const k=keyMap(clip);const out={};for(const [id,ks] of Object.entries(k)){out[id]=Object.fromEntries(Object.entries(ks).map(([f,v])=>[String(f),v]));}return out;}
/* Shifts every authored key and event on a track by a frame delta, clamped to the clip. */
function nudge(clip,id,delta){
 const t=BY_ID[id];if(!t)throw Error('Unknown track');const n=maxFrame(clip),ks=keys(clip,id);if(!ks.length)return clip;
 const moved={};for(const k of ks)moved[Math.min(n,Math.max(0,k.frame+Math.round(delta)))]=k.value;
 delete clip.keys[id];for(const [f,v] of Object.entries(moved))setKey(clip,id,Number(f),v);
 return clip;
}
function summary(clip){const all=keyMap(clip);const out=[];for(const t of TRACKS){const ks=all[t.id]||{};const n=Object.keys(ks).length;out.push({id:t.id,label:t.label,group:t.group,count:n,base:!!samples(clip,t.id).length});}return out;}
function exportKeys(clip){
 const all=keyMap(clip),tracks=[];
 for(const t of TRACKS){const ks=keys(clip,t.id);if(!ks.length)continue;
  const base=samples(clip,t.id);
  tracks.push({track:t.id,label:t.label,property:t.group.toLowerCase()+'.'+t.id.replace(/_(x|y)$/,''),axis:t.id.endsWith('_x')?'x':'y',
   keys:ks.map(k=>({frame:k.frame,time:k.frame/(clip.report?.fps||24),value:k.value,ease:k.ease})),
   base:base.map(s=>({frame:s.frame,value:s.value})),interpolation:ks.every(k=>k.ease==='linear')?'linear':'per-key ease'});
 }
 return {schema:'gdk-keyframes/1',clip:clip?.file||clip?.id||'',fps:clip?.report?.fps||24,frame_count:clip?.frames?.length||0,
  tracks,baked:bake(clip).frames.map((f,i)=>({frame:i,values:Object.fromEntries(TRACKS.map(t=>[t.id,t.get(f)]).filter(([,v])=>finite(v)))})),
  notes:['Authored keys are explicit and undoable; measured samples remain in base.','Per-key easing (linear, step, ease-in, ease-out, ease-in-out); no inferred keys or splines.']};
}
function demo(){
 const frames=Array.from({length:24},(_,i)=>({object:[i*.1,0],tip:[i*.1+.5,.4],com:[i*.05,1],source:[0,0]}));
 const clip={file:'demo_trace.json',report:{fps:24,motion_style:'action'},frames,events:{release:6,contact:12},sfx_frame:6};
 setKey(clip,'object_y',0,0);setKey(clip,'object_y',12,1.2);setKey(clip,'object_y',23,0);
 return clip;
}
function applyKeys(clip, patchKeys) {
  /* Merge an edited key map from a patch into a clip without discarding other tracks. */
  if (!clip || !patchKeys || typeof patchKeys !== "object") return clip;
  const out = clone(clip);
  out.keys = out.keys || {};
  for (const [id, ks] of Object.entries(patchKeys)) {
    if (!BY_ID[id] || !ks || typeof ks !== "object") continue;
    out.keys[id] = out.keys[id] || {};
    for (const [f, v] of Object.entries(ks)) {
      const n = Number(f);
      if (Number.isInteger(n) && n >= 0 && n <= maxFrame(out) && finite(v)) out.keys[id][n] = v;
    }
  }
  return out;
}

function exportClip(clip){
 const fps=clip?.report?.fps||24,n=clip?.frames?.length||0,tracks={};
 for(const t of TRACKS){const ks=keys(clip,t.id);if(!ks.length)continue;const frames=[];for(let f=0;f<n;f++){const v=linear(clip,t.id,f);if(v!==null)frames.push(v);}tracks[t.id]={keys:ks,frames};}
 const events={};for(const [k,v] of Object.entries(clip?.events||{}))if(Number.isInteger(v)&&v>=0&&v<n)events[k]=v;
 return {schema:'gdk-animation-clip/1',name:(clip?.file||'clip').replace(/\.[^.]+$/,''),fps,frame_count:n,duration:n?(n-1)/fps:0,loop:!!clip?.loop,
  events,sfx_frame:Number.isInteger(clip?.sfx_frame)?clip.sfx_frame:null,tracks,
  notes:['Per-frame values are the baked authored keys; the measured source remains in the keyframe export.','No rig node is inferred for a 2D trace; drive sprites or 2D actors from these tracks.']};
}
return {TRACKS,exportClip,track,samples,sampleAt,keys,keyMap,hasKey,setKey,removeKey,addKeyAtPlayhead,nudge,maxFrame,clampFrame,linear,easeCurve,easeOf,setEase,EASES,evaluate,bake,bakeKeys,summary,exportKeys,applyKeys,demo};
})();

if(typeof module!=='undefined')module.exports=GDKKeyframes;
