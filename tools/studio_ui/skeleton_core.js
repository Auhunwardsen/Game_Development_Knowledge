/* Canonical positional skeleton audit and reversible repair. No runtime dependencies. */
const GDKSkeleton=(()=>{
'use strict';
const names=['pelvis','spine','chest','head','leftHip','leftKnee','leftAnkle','leftShoulder','leftElbow','leftWrist','rightHip','rightKnee','rightAnkle','rightShoulder','rightElbow','rightWrist'];
const parent={spine:'pelvis',chest:'spine',head:'chest',leftHip:'pelvis',leftKnee:'leftHip',leftAnkle:'leftKnee',leftShoulder:'chest',leftElbow:'leftShoulder',leftWrist:'leftElbow',rightHip:'pelvis',rightKnee:'rightHip',rightAnkle:'rightKnee',rightShoulder:'chest',rightElbow:'rightShoulder',rightWrist:'rightElbow'};
const bones=names.slice(1), feet=['leftAnkle','rightAnkle'];
const clone=x=>JSON.parse(JSON.stringify(x));
const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),len=a=>Math.hypot(...a),dist=(a,b)=>len(sub(a,b)),lerp=(a,b,t)=>add(mul(a,1-t),mul(b,t));
const median=a=>{if(!a.length)return null;const b=a.slice().sort((x,y)=>x-y),i=Math.floor(b.length/2);return b.length%2?b[i]:(b[i-1]+b[i])/2;};
const point=p=>Array.isArray(p)&&p.length===3&&p.every(x=>Number.isFinite(x)&&Math.abs(x)<10000);
const valid=j=>j&&point(j.p)&&Number.isFinite(j.confidence)&&j.confidence>=0&&j.confidence<=1;
const good=j=>valid(j)&&(j.confidence>=.5||j.origin==='interpolated'||j.origin==='manual');
const positions=(f,n)=>good(f.joints[n])?f.joints[n].p:null;
function validate(input){
 if(!input||input.schema!=='gdk-skeleton-clip/1'||!['image-plane','estimated-3d','world-meters'].includes(input.space)||!Number.isFinite(input.fps)||input.fps<1||input.fps>120||!Array.isArray(input.frames)||input.frames.length<2||input.frames.length>3600)throw Error('Invalid skeletal clip schema, coordinate space, fps or frame count');
 const frames=[];let last=-1;
 for(const f of input.frames){
  if(!f||!Number.isFinite(f.t)||f.t<0||f.t<=last||!f.joints||typeof f.joints!=='object'||Array.isArray(f.joints))throw Error('Invalid or non-monotonic frame timestamp');last=f.t;
  const joints={};
  for(const n of names){const j=f.joints[n];if(j===null||j===undefined)continue;if(!valid(j)||j.origin==='manual'&&j.confidence!==1||j.origin==='interpolated'&&j.confidence!==0)throw Error('Invalid joint or correction confidence '+n);if(input.space==='image-plane'&&Math.abs(j.p[2])>1e-8)throw Error('Image-plane joints must not contain invented depth');
   joints[n]={p:j.p.slice(),confidence:j.confidence,origin:['observed','derived','interpolated','manual','aligned','smoothed'].includes(j.origin)?j.origin:'observed'};}
  const contacts={};if(f.contacts){for(const foot of feet){if(f.contacts[foot]!==undefined&&typeof f.contacts[foot]!=='boolean')throw Error('Invalid contact label');if(typeof f.contacts[foot]==='boolean')contacts[foot]=f.contacts[foot];}}
  frames.push({t:f.t,joints,contacts});
 }
 const out={schema:input.schema,space:input.space,units:input.space==='image-plane'?'image-height units':input.space==='estimated-3d'?'estimated meters':'meters',axes:'X right, Y up, Z forward (image-plane Z=0)',fps:input.fps,source:String(input.source||'Unspecified').slice(0,1000),license:String(input.license||'Unreviewed').slice(0,200),loop:input.loop===true,frames,training_approved:false};
 if(Number.isFinite(input.groundY)&&input.space==='world-meters')out.groundY=input.groundY;
 if(input.targetLengths)out.targetLengths=validateLengths(input.targetLengths);
 return out;
}
function validateLengths(data){
 const out={};for(const n of bones){const x=data[n];if(!Number.isFinite(x)||x<.00001||x>100)throw Error('Invalid target bone length '+n);out[n]=x;}return out;
}
function fromMotion(d,mode='auto'){
 if(!d||d.schema!=='gdk-motion-track/1'||d.method!=='mediapipe-pose-estimate'||!Array.isArray(d.frames)||!Number.isFinite(d.width)||!Number.isFinite(d.height)||d.height<=0||d.width<=0)throw Error('Requires actual MediaPipe pose landmarks, not arbitrary feature tracks');
 for(const f of d.frames){
  if(!f||!Array.isArray(f.points))throw Error('Invalid pose frame');
  const seen=new Set();for(const p of f.points){if(!p||!/^([0-9]|[12][0-9]|3[0-2])$/.test(String(p.id))||seen.has(String(p.id)))throw Error('Invalid or duplicate pose landmark ID');seen.add(String(p.id));}
 }
 const useWorld=mode==='world'||mode==='auto'&&d.frames.some(f=>f.points.some(p=>point(p.world_estimate)&&p.confidence>=.5));
 const aspect=d.width/d.height;
 const mapping={head:0,leftShoulder:11,leftElbow:13,leftWrist:15,rightShoulder:12,rightElbow:14,rightWrist:16,leftHip:23,leftKnee:25,leftAnkle:27,rightHip:24,rightKnee:26,rightAnkle:28};
 const frames=d.frames.map(f=>{
  const map=new Map(f.points.map(p=>[String(p.id),p])),joints={};
  for(const [name,id]of Object.entries(mapping)){const p=map.get(String(id));if(!p||!Number.isFinite(p.confidence)||p.confidence<.5)continue;
   let pos=useWorld?(point(p.world_estimate)?[p.world_estimate[0],-p.world_estimate[1],-p.world_estimate[2]]:null):(Number.isFinite(p.x)&&Number.isFinite(p.y)?[(p.x-.5)*aspect,.5-p.y,0]:null);
   if(pos)joints[name]={p:pos,confidence:p.confidence,origin:'observed'};
  }
  function midpoint(a,b,n){if(joints[a]&&joints[b])joints[n]={p:lerp(joints[a].p,joints[b].p,.5),confidence:Math.min(joints[a].confidence,joints[b].confidence),origin:'derived'};}
  midpoint('leftHip','rightHip','pelvis');midpoint('leftShoulder','rightShoulder','chest');midpoint('pelvis','chest','spine');
  return {t:f.t,joints,contacts:{}};
 });
 return validate({schema:'gdk-skeleton-clip/1',space:useWorld?'estimated-3d':'image-plane',fps:d.fps,source:d.source,license:d.license,frames});
}
function estimateLengths(clip){
 const result={};for(const n of bones){const vals=[];for(const f of clip.frames){const a=positions(f,parent[n]),b=positions(f,n);if(a&&b&&dist(a,b)>.00001)vals.push(dist(a,b));}result[n]=median(vals);}return result;
}
function referenceScale(lengths){return (lengths.spine||0)+(lengths.chest||0)+(lengths.head||0)||median(Object.values(lengths).filter(x=>x>0))||1;}
function audit(input,lengthOverride=null){
 const clip=validate(input), lengths=lengthOverride?validateLengths(lengthOverride):clip.targetLengths||estimateLengths(clip),s=referenceScale(lengths),issues=[],skipped=[],counts={};
 function issue(code,frame,joint,value,limit,severity='fail'){counts[code]=(counts[code]||0)+1;issues.push({code,frame,joint,value,limit,severity});}
 for(let i=0;i<clip.frames.length;i++){
  const f=clip.frames[i];
  if(i&&Math.abs((f.t-clip.frames[i-1].t)-1/clip.fps)>Math.max(.002,.1/clip.fps))issue('timestamp_gap',i,'frame',f.t-clip.frames[i-1].t,1/clip.fps);
  for(const n of names)if(!good(f.joints[n]))issue('missing_or_low_confidence',i,n,null,.5);
  for(const n of bones){const a=positions(f,parent[n]),b=positions(f,n),L=lengths[n];if(!a||!b||!L)continue;const err=Math.abs(dist(a,b)-L)/L;if(err>.05)issue('bone_length',i,n,err,.05);}
  if(i>0&&i+1<clip.frames.length){const l=clip.frames[i-1],r=clip.frames[i+1],dt=r.t-l.t;
   for(const n of names){const a=positions(l,n),b=positions(f,n),c=positions(r,n);if(!a||!b||!c||dt<=0)continue;
    const deviation=dist(b,lerp(a,c,(f.t-l.t)/dt))/s;
    if(deviation>.15)issue('isolated_jump',i,n,deviation,.15,'warn');
   }
  }
  for(const [a,b,c]of [['leftHip','leftKnee','leftAnkle'],['rightHip','rightKnee','rightAnkle'],['leftShoulder','leftElbow','leftWrist'],['rightShoulder','rightElbow','rightWrist']]){
   const A=positions(f,a),B=positions(f,b),C=positions(f,c);if(!A||!B||!C)continue;
   const u=sub(A,B),v=sub(C,B),d=len(u)*len(v);if(d<1e-8){issue('degenerate_joint',i,b,d,1e-8);continue;}
   const angle=Math.acos(Math.max(-1,Math.min(1,u.reduce((z,x,k)=>z+x*v[k],0)/d)))*180/Math.PI;
   if(angle<10)issue('extreme_joint_angle',i,b,angle,10,'warn');
  }
  if(clip.space==='world-meters'&&Number.isFinite(clip.groundY)){for(const foot of feet){const p=positions(f,foot);if(p&&p[1]<clip.groundY-.01)issue('ground_penetration',i,foot,clip.groundY-p[1],.01);}}
 }
 if(clip.space==='world-meters'){
  for(const foot of feet){let anchor=null,previous=null,any=false;
   for(let i=0;i<clip.frames.length;i++){const f=clip.frames[i],p=positions(f,foot);if(f.contacts[foot]!==true){anchor=null;previous=null;continue;}any=true;if(!p){issue('contact_missing',i,foot,null,.01);continue;}if(!anchor)anchor=p;const drift=dist(anchor,p);if(drift>.01)issue('foot_slide',i,foot,drift,.01);previous=p;}
   if(!any)skipped.push(foot+' contact drift: no explicit contact labels');
  }
  if(!Number.isFinite(clip.groundY))skipped.push('Ground penetration: no calibrated ground plane');
 }else skipped.push('World foot-slide and ground penetration: uncalibrated or root-relative capture');
 if(clip.loop){let max=0,seen=0;const first=clip.frames[0],last=clip.frames.at(-1),a=positions(first,'pelvis'),b=positions(last,'pelvis');
  if(a&&b)for(const n of names){const x=positions(first,n),y=positions(last,n);if(x&&y){seen++;max=Math.max(max,dist(sub(x,a),sub(y,b)));}}
  if(seen===names.length){const limit=clip.space==='world-meters'?.002:s*.01;if(max>limit)issue('loop_seam',clip.frames.length-1,'all',max,limit);}else skipped.push('Loop seam: incomplete endpoint pose');
 }else skipped.push('Loop seam: clip not marked as looping');
 if(clip.loop)skipped.push('Loop seam checks root-relative pose only; root displacement is not constrained');
 skipped.push('Signed joint bend / twist, skinning and engine retarget: need target rig and native import');
 for(const n of bones)if(!lengths[n])issue('unmeasured_bone',-1,n,null,null);
 const failures=issues.filter(x=>x.severity==='fail').length,warnings=issues.length-failures;
 return {schema:'gdk-skeleton-audit/1',space:clip.space,frames:clip.frames.length,failures,warnings,counts,issues,skipped,lengths,scale:s,status:failures?'FAIL':warnings?'REVIEW':'POSITIONAL_PASS',training_approved:false};
}
function repair(input,opts={}){
 const clip=validate(input),raw=clone(clip),L=opts.targetLengths?validateLengths(opts.targetLengths):clip.targetLengths||estimateLengths(clip),s=referenceScale(L),events=[];
 const maxGap=Math.max(0,Math.min(10,Number.isInteger(opts.maxGap)?opts.maxGap:3));
 const outlier=opts.outlier!==false,smooth=opts.smooth===true,align=opts.align!==false,lock=opts.lockContacts!==false;
 function note(frame,joint,action){events.push({frame,joint,action});}
 // Robust single-frame spike removal, no change to explicit manual edits or contact anchors.
 if(outlier)for(let i=1;i<raw.frames.length-1;i++){const f=raw.frames[i],a=raw.frames[i-1],c=raw.frames[i+1];
  for(const n of names){const j=f.joints[n],p=positions(a,n),q=positions(c,n);if(!good(j)||!p||!q||j.origin==='manual'||f.contacts[n]===true)continue;
   const pred=lerp(p,q,(f.t-a.t)/(c.t-a.t));
   if(dist(j.p,pred)>s*.22&&dist(p,q)<s*.18){delete clip.frames[i].joints[n];note(i,n,'isolated outlier removed');}
  }
 }
 // Interpolate only bounded short gaps with trustworthy endpoints and contiguous timestamps.
 for(const n of names){let i=0;while(i<clip.frames.length){if(good(clip.frames[i].joints[n])){i++;continue;}const start=i;while(i<clip.frames.length&&!good(clip.frames[i].joints[n]))i++;const end=i;
  if(start===0||end===clip.frames.length||end-start>maxGap)continue;
  const a=clip.frames[start-1],b=clip.frames[end],A=positions(a,n),B=positions(b,n);
  if(!A||!B||b.t-a.t>(end-start+1.3)/clip.fps)continue;
  for(let j=start;j<end;j++){const f=clip.frames[j];f.joints[n]={p:lerp(A,B,(f.t-a.t)/(b.t-a.t)),confidence:0,origin:'interpolated'};note(j,n,'short gap interpolated');}
 }}
 if(smooth){const snap=clone(clip.frames);for(let i=1;i<snap.length-1;i++){const a=snap[i-1],b=snap[i],c=snap[i+1];if(feet.some(n=>b.contacts[n]===true||a.contacts[n]===true||c.contacts[n]===true))continue;
  for(const n of names){const j=b.joints[n],A=positions(a,n),B=positions(b,n),C=positions(c,n);if(!A||!B||!C||j.origin==='manual'||n==='pelvis')continue;const p=lerp(B,lerp(A,C,(b.t-a.t)/(c.t-a.t)),.25);clip.frames[i].joints[n]={...j,p,origin:j.origin==='interpolated'?'interpolated':'smoothed'};note(i,n,'light smoothing');}
 }}
 // Fixed-length projection from pelvis outward, preserving observed directions relative to raw pose.
 // Contact constraints are not silently broken: skip an entire planted frame; audit it afterward.
 if(align)for(let i=0;i<clip.frames.length;i++){const f=clip.frames[i],before=clone(f);if(feet.some(n=>f.contacts[n]===true))continue;
  for(const n of bones){const p=parent[n],A=positions(before,p),B=positions(before,n),base=positions(f,p);if(!A||!B||!base||!L[n]||f.joints[n].origin==='manual')continue;const dir=sub(B,A),d=len(dir);if(d<1e-8)continue;
   const q=add(base,mul(dir,L[n]/d));if(dist(q,B)>1e-8){f.joints[n]={...f.joints[n],p:q,origin:f.joints[n].origin==='interpolated'?'interpolated':'aligned'};note(i,n,'fixed bone length');}
  }
 }
 // Explicit world-space foot contact: anchor at stance onset, solve knee without stretching.
 if(lock&&clip.space==='world-meters')for(const foot of feet){
  const side=foot.startsWith('left')?'left':'right',hip=side+'Hip',knee=side+'Knee',a=L[knee],b=L[foot];let anchor=null;
  for(let i=0;i<clip.frames.length;i++){const f=clip.frames[i];if(f.contacts[foot]!==true){anchor=null;continue;}
   const H=positions(f,hip),K=positions(f,knee),A=positions(f,foot);if(!A||!H||!K||!a||!b)continue;if(!anchor)anchor=A.slice();
   if(f.joints[knee].origin==='manual'||f.joints[foot].origin==='manual')continue;
   const v=sub(anchor,H),d=len(v);if(d<1e-8||d> a+b+1e-8||d<Math.abs(a-b)+1e-8)continue;
   const u=mul(v,1/d),t=(a*a+d*d-b*b)/(2*d),pole=sub(K,H),projection=pole.reduce((z,x,k)=>z+x*u[k],0),perp=sub(pole,mul(u,projection)),pl=len(perp);
   if(pl<1e-8)continue;
   const height=Math.sqrt(Math.max(0,a*a-t*t)),q=add(add(H,mul(u,t)),mul(perp,height/pl));
   if(dist(q,K)>1e-8||dist(A,anchor)>1e-8){f.joints[knee]={...f.joints[knee],p:q,origin:f.joints[knee].origin==='interpolated'?'interpolated':'aligned'};f.joints[foot]={...f.joints[foot],p:anchor.slice(),origin:f.joints[foot].origin==='interpolated'?'interpolated':'aligned'};note(i,foot,'nonstretch contact lock');}
  }
 }
 if(Object.values(L).every(x=>x>0))clip.targetLengths=L;
 return {clip,events,before:audit(raw,opts.targetLengths||null),after:audit(clip,opts.targetLengths||null)};
}
function setJoint(input,frame,name,p){const c=validate(input);if(!Number.isInteger(frame)||!c.frames[frame]||!names.includes(name)||!point(p))throw Error('Invalid manual joint');if(c.space==='image-plane'&&p[2]!==0)throw Error('Image-plane Z must remain zero');c.frames[frame].joints[name]={p:p.slice(),confidence:1,origin:'manual'};return c;}
function setContact(input,frame,name,on){const c=validate(input);if(c.space!=='world-meters'||!Number.isInteger(frame)||!c.frames[frame]||!feet.includes(name)||typeof on!=='boolean')throw Error('Contact labels require calibrated world data');c.frames[frame].contacts[name]=on;return c;}
function detectContacts(input,opts={}){
 const clip=validate(input);if(clip.space!=='world-meters'||!Number.isFinite(clip.groundY))throw Error('Requires calibrated world meters and a minimum ankle height');
 const height=opts.height??.035,speed=opts.speed??.16,minFrames=opts.minFrames??3;
 if(!Number.isFinite(height)||height<=0||height>.25||!Number.isFinite(speed)||speed<=0||speed>2||!Number.isInteger(minFrames)||minFrames<3||minFrames>30)throw Error('Invalid contact detection limits');
 const runs=[];let added=0;
 for(const foot of feet){
  const candidates=clip.frames.map((f,i)=>{const p=positions(f,foot);if(!p||f.contacts[foot]===false||p[1]<clip.groundY-height||p[1]>clip.groundY+height)return false;
   const neighbours=[i-1,i+1].filter(k=>k>=0&&k<clip.frames.length);return neighbours.length>0&&neighbours.every(k=>{const q=positions(clip.frames[k],foot);const dt=Math.abs(clip.frames[k].t-f.t);return q&&dt>0&&dt<=2.5/clip.fps&&dist(p,q)/dt<=speed;});});
  for(let i=0;i<candidates.length;){if(!candidates[i]){i++;continue;}let end=i+1;while(end<candidates.length&&candidates[end])end++;if(end-i>=minFrames){runs.push({foot,start:i,end:end-1});for(let k=i;k<end;k++)if(clip.frames[k].contacts[foot]===undefined){clip.frames[k].contacts[foot]=true;added++;}}i=end;}
 }
 return {clip,added,runs,thresholds:{height,speed,minFrames}};
}
function demo(){
 const rest={pelvis:[0,1,0],spine:[0,1.2,0],chest:[0,1.42,0],head:[0,1.68,0],leftHip:[-.13,1,0],leftKnee:[-.13,.57,.04],leftAnkle:[-.13,.12,0],leftShoulder:[-.23,1.42,0],leftElbow:[-.48,1.36,.05],leftWrist:[-.70,1.34,.05],rightHip:[.13,1,0],rightKnee:[.13,.57,.04],rightAnkle:[.13,.12,0],rightShoulder:[.23,1.42,0],rightElbow:[.48,1.36,.05],rightWrist:[.70,1.34,.05]};
 const frames=Array.from({length:45},(_,i)=>{const joints={};for(const n of names)joints[n]={p:add(rest[n],[i*.003,0,0]),confidence:1,origin:'observed'};return {t:i/30,joints,contacts:{}};});
 delete frames[8].joints.leftWrist;delete frames[9].joints.leftWrist;frames[18].joints.rightElbow.p[1]+=.85;frames[24].joints.leftKnee.p[1]-=.1;frames[33].joints.rightWrist.confidence=.2;
 const targetLengths={};for(const n of bones)targetLengths[n]=dist(rest[n],rest[parent[n]]);
 return validate({schema:'gdk-skeleton-clip/1',space:'world-meters',fps:30,source:'Synthetic QA fixture — not real capture',license:'Original test fixture',frames,targetLengths});
}
return {names,parent,bones,feet,validate,validateLengths,fromMotion,estimateLengths,audit,repair,setJoint,setContact,detectContacts,demo};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKSkeleton;
