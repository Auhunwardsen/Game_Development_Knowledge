(()=>{
'use strict';
const S=GDKSkeleton,$=id=>document.getElementById(id),cv=$('skCanvas'),ctx=cv.getContext('2d');
let raw=null,clip=null,originalReport=null,report=null,events=[],history=[],i=0,timer=null,bounds={};
const msg=x=>$('skStatus').textContent=x;
function stop(){if(timer!==null)clearInterval(timer);timer=null;$('skPlay').textContent='Play';}
function snapshot(){history.push({clip:JSON.parse(JSON.stringify(clip)),events:events.slice()});if(history.length>12)history.shift();}
function load(d){const next=d.schema==='gdk-motion-track/1'?S.fromMotion(d):S.validate(d);stop();raw=next;clip=S.validate(raw);events=[];history=[];i=0;originalReport=S.audit(raw);$('skRawFail').textContent=originalReport.failures;$('skFrame').max=clip.frames.length-1;$('skLoop').checked=clip.loop;expose();recheck();msg('Loaded. Source preserved; positional compliance only.');}
function expose(){const el=$('skWorkspace');if(el)el._gdkClip=clip;document.dispatchEvent(new CustomEvent('gdk-rig-sync'));}
function recheck(){if(!clip)return;report=S.audit(clip);bounds={};$('skFail').textContent=report.failures;$('skWarn').textContent=report.warnings;$('skFail').dataset.status=report.failures?'fail':'clear';$('skWarn').dataset.status=report.warnings?'warn':'clear';$('skEdits').textContent=events.length;$('skInfo').textContent=clip.space+' · '+clip.frames.length+' frames · '+report.status;expose();renderIssues();render();fields();}
function renderIssues(){const el=$('skIssues');el.replaceChildren();if(!report)return;
 if(!report.issues.length){const x=document.createElement('p');x.textContent='No positional failures or warnings in this profile.';el.append(x);}
 for(const issue of report.issues.slice(0,180)){const b=document.createElement('button');b.className='sk-issue '+issue.severity;b.textContent=(issue.severity==='fail'?'FAIL':'REVIEW')+' · '+issue.code.replaceAll('_',' ')+' · '+issue.joint+(issue.frame>=0?' · frame '+(issue.frame+1):'')+(Number.isFinite(issue.value)?' · '+issue.value.toFixed(3):'');b.onclick=()=>{if(issue.frame>=0){i=issue.frame;stop();render();}if(S.names.includes(issue.joint))$('skJoint').value=issue.joint;fields();};el.append(b);}
 if(report.issues.length>180){const p=document.createElement('p');p.textContent='Additional findings are in the exported report.';el.append(p);}
 for(const x of report.skipped){const p=document.createElement('p');p.className='muted';p.textContent='UNCHECKED · '+x;el.append(p);}
}
function fields(){if(!clip)return;$('skLoop').checked=clip.loop;const name=$('skJoint').value,f=clip.frames[i],j=f.joints[name];for(const [k,id] of ['skX','skY','skZ'].entries()){$(id).value=j?j.p[k].toFixed(5):(clip.space==='image-plane'&&k===2?'0':'');$(id).disabled=clip.space==='image-plane'&&k===2;}
 $('skLength').value=name==='pelvis'?'':(report.lengths[name]??'');$('skLength').disabled=name==='pelvis';$('skLeftContact').checked=f.contacts.leftAnkle===true;$('skRightContact').checked=f.contacts.rightAnkle===true;for(const id of ['skLeftContact','skRightContact','skContactApply','skGround','skGroundApply'])$(id).disabled=clip.space!=='world-meters';$('skGround').value=clip.groundY??'';}
function render(){
 ctx.fillStyle='#081322';ctx.fillRect(0,0,cv.width,cv.height);ctx.strokeStyle='#1d3249';ctx.lineWidth=1;
 for(let x=0;x<cv.width;x+=48){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,cv.height);ctx.stroke();}
 for(let y=0;y<cv.height;y+=48){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(cv.width,y);ctx.stroke();}
 if(!clip){ctx.fillStyle='#a4b7cb';ctx.font='20px system-ui';ctx.fillText('Load a skeletal clip to begin',25,40);return;}
 const view=$('skView').value,angle=view==='side'?Math.PI/2:view==='three'?Math.PI/4:0,project=p=>[p[0]*Math.cos(angle)+p[2]*Math.sin(angle),p[1]];
 const f=clip.frames[i],r=raw.frames[i];
 if(!bounds[view]){let minX=0,maxX=0,minY=0,maxY=0;for(const data of [raw,clip])for(const g of data.frames)for(const j of Object.values(g.joints)){const [x,y]=project(j.p);minX=Math.min(minX,x);maxX=Math.max(maxX,x);minY=Math.min(minY,y);maxY=Math.max(maxY,y);}bounds[view]={minX,maxX,minY,maxY};}
 const {minX,maxX,minY,maxY}=bounds[view],sc=Math.min(720/Math.max(.1,maxX-minX),460/Math.max(.1,maxY-minY));
 const xy=p=>{const [x,y]=project(p);return [cv.width/2+(x-(minX+maxX)/2)*sc,cv.height/2-(y-(minY+maxY)/2)*sc];};
 function draw(g,color,alpha){ctx.globalAlpha=alpha;ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=3;for(const n of S.bones){const a=g.joints[S.parent[n]],b=g.joints[n];if(!a||!b)continue;ctx.beginPath();ctx.moveTo(...xy(a.p));ctx.lineTo(...xy(b.p));ctx.stroke();}
  for(const n of S.names){const j=g.joints[n];if(!j)continue;const [x,y]=xy(j.p);ctx.beginPath();ctx.arc(x,y,n===$('skJoint').value?6:3.8,0,Math.PI*2);ctx.fill();}
  ctx.globalAlpha=1;
 }
 if($('skRawOverlay').checked)draw(r,'#70a8f6',.55);draw(f,'#72e4ce',1);
 $('skFrame').value=i;$('skFrameText').textContent=(i+1)+' / '+clip.frames.length+' · '+f.t.toFixed(2)+'s';
}
function run(fn){try{if(!clip)throw Error('Load skeletal data first.');fn();}catch(e){msg(e.message);}}
function save(data,n,type='application/json'){const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type})),a=document.createElement('a');a.href=url;a.download=n;a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}
for(const n of S.names){const o=document.createElement('option');o.value=n;o.textContent=n;$('skJoint').append(o);}
$('skDemo').onclick=()=>load(S.demo());
$('skFile').onchange=async()=>{const f=$('skFile').files[0];if(!f)return;try{if(f.size>25*1048576)throw Error('File too large');load(JSON.parse(await f.text()));}catch(e){msg('Import rejected: '+e.message);}$('skFile').value='';};
document.addEventListener('gdk-skeleton-input',e=>{try{load(e.detail);$('skWorkspace').scrollIntoView({behavior:'smooth'});}catch(err){msg(err.message);}});
document.addEventListener('gdk-rig-apply',e=>{try{if(!e.detail)return;clip=S.validate(e.detail);recheck();}catch(err){msg('Rig edit rejected: '+err.message);}});
document.addEventListener('gdk-rig-apply',e=>{try{if(!e.detail)return;clip=S.validate(e.detail);recheck();}catch(err){msg('Rig edit rejected: '+err.message);}});
document.addEventListener('gdk-room-change',e=>{if(e.detail!=='motion')stop();});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
$('skFrame').oninput=()=>{stop();i=Number($('skFrame').value);render();fields();};
$('skView').onchange=render;$('skRawOverlay').onchange=render;$('skJoint').onchange=()=>{fields();render();};
$('skPlay').onclick=()=>run(()=>{if(timer!==null){stop();return;}if(i===clip.frames.length-1)i=0;$('skPlay').textContent='Pause';timer=setInterval(()=>{if(i>=clip.frames.length-1){stop();return;}i++;render();fields();},1000/clip.fps);});
$('skRepair').onclick=()=>run(()=>{stop();snapshot();const result=S.repair(clip,{maxGap:Number($('skGap').value),outlier:$('skOutlier').checked,smooth:$('skSmooth').checked,align:$('skAlign').checked,lockContacts:$('skLock').checked});clip=result.clip;events.push(...result.events);recheck();msg(result.events.length+' changes; '+report.failures+' unresolved failures. No automatic approval.');});
$('skAudit').onclick=()=>run(()=>{recheck();msg('Compliance rechecked.');});
$('skReset').onclick=()=>run(()=>{stop();snapshot();clip=S.validate(raw);events=[];recheck();msg('Original restored.');});
$('skUndo').onclick=()=>run(()=>{if(!history.length)throw Error('No undo history');const previous=history.pop();clip=previous.clip;events=previous.events;recheck();msg('Previous revision restored.');});
$('skApply').onclick=()=>run(()=>{const p=['skX','skY','skZ'].map(id=>$(id).value===''?NaN:Number($(id).value));if(clip.space==='image-plane')p[2]=0;const n=$('skJoint').value,next=S.setJoint(clip,i,n,p);snapshot();clip=next;events.push({frame:i,joint:n,action:'manual joint edit'});recheck();msg('Joint updated; audit recalculated.');});
$('skSetLength').onclick=()=>run(()=>{const n=$('skJoint').value,L={...(clip.targetLengths||report.lengths)};if(n==='pelvis')throw Error('Pelvis has no parent length');L[n]=Number($('skLength').value);const valid=S.validateLengths(L);snapshot();clip.targetLengths=valid;recheck();msg('Target length set; run repair to fit it.');});
$('skRigFile').onchange=async()=>{const f=$('skRigFile').files[0];if(!f)return;try{if(!clip||f.size>100000)throw Error('Load a clip and a small target JSON');const data=JSON.parse(await f.text());if(data.schema!=='gdk-skeleton-target/1'||data.units!==clip.units)throw Error('Target schema or units do not match capture');const L=S.validateLengths(data.lengths);snapshot();clip.targetLengths=L;recheck();msg('Target proportions imported; repair to fit.');}catch(e){msg(e.message);}$('skRigFile').value='';};
$('skRigExport').onclick=()=>run(()=>save({schema:'gdk-skeleton-target/1',units:clip.units,lengths:S.validateLengths(report.lengths)},'skeleton_target.json'));
$('skContactApply').onclick=()=>run(()=>{const next=S.setContact(S.setContact(clip,i,'leftAnkle',$('skLeftContact').checked),i,'rightAnkle',$('skRightContact').checked);snapshot();clip=next;recheck();msg('Frame contact labels updated.');});
$('skLoop').onchange=()=>run(()=>{snapshot();clip.loop=$('skLoop').checked;recheck();});
$('skGroundApply').onclick=()=>run(()=>{if(clip.space!=='world-meters')throw Error('Requires calibrated world data');const n=$('skGround').value;const v=Number(n);if(n!==''&&!Number.isFinite(v))throw Error('Invalid ground reference');snapshot();if(n==='')delete clip.groundY;else clip.groundY=v;recheck();});
$('skDetectContacts').onclick=()=>run(()=>{const d=S.detectContacts(clip);snapshot();clip=d.clip;events.push({code:'contact_candidates',added:d.added,runs:d.runs});recheck();msg(d.added+' candidate contact labels in '+d.runs.length+' runs. Review before repair.');});
$('skRawExport').onclick=()=>run(()=>save(raw,'skeleton_original.json'));
$('skJson').onclick=()=>run(()=>save({...clip,training_approved:false},'skeleton_current.json'));
$('skReport').onclick=()=>run(()=>save({original:originalReport,current:report,corrections:events,training_approved:false},'skeleton_compliance.json'));
$('skGltf').onclick=()=>run(()=>{save(skeletonPositionGltf(clip),'aligned_skeleton_positions.gltf','model/gltf+json');msg('Positional hierarchy exported; no skin or rotation retarget.');});
render();
})();
