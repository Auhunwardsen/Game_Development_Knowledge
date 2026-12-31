(()=>{'use strict';
const N=GDKNarrative,$=id=>document.getElementById(id),key='gdk-narrative/1:'+STUDIO.workspace_id;
let unapplied=null;
let current=N.fresh(STUDIO.project),past=[],future=[],sceneId=current.start,bibleId=null,choiceId=null,play=null,baseline=null,storageOK=true,dirty=false;
const say=s=>$('narStatus').textContent=s,copy=x=>JSON.parse(JSON.stringify(x)),csv=x=>x.split(',').map(v=>v.trim()).filter(Boolean),newId=prefix=>prefix+'-'+(globalThis.crypto?.randomUUID?.()||Date.now().toString(36)+'-'+Math.random().toString(36).slice(2));
function guard(group=null){if(unapplied&&unapplied!==group)throw Error('Apply '+unapplied+' edits first, or use Discard unapplied edits.');}
const act=(f,group=null)=>{try{guard(group);f();}catch(e){say(e.message);}};
try{baseline=localStorage.getItem(key);if(baseline!==null)say('Local story exists · recover it before saving a new draft.');}catch{storageOK=false;say('Local storage unavailable · use export.');}
function buttonList(target,items,selection,label,select){target.replaceChildren();for(const item of items){const b=document.createElement('button');b.type='button';b.textContent=label(item);b.setAttribute('aria-pressed',String(item.id===selection));b.dataset.narItem=item.id;b.onclick=()=>act(()=>{select(item.id);render();[...target.children].find(v=>v.dataset.narItem===item.id)?.focus({preventScroll:true});});target.append(b);}}
function options(target,items,selected){target.replaceChildren(...items.map(s=>new Option(s.title,s.id)));target.value=selected;}
function resetPlay(){play=null;$('narPlayState').textContent='';$('narPlayChoices').replaceChildren();}
function render(){
 $('narTitle').value=current.title;$('narPremise').value=current.premise;$('narFacts').value=current.facts.join(', ');$('narInitial').value=current.initial.join(', ');
 $('narUndo').disabled=!past.length;$('narRedo').disabled=!future.length;
 if(!current.scenes.some(s=>s.id===sceneId))sceneId=current.start;
 const s=current.scenes.find(s=>s.id===sceneId);
 options($('narStart'),current.scenes,current.start);
 buttonList($('narScenes'),current.scenes,sceneId,s=>(s.id===current.start?'Start · ':'')+s.title+(s.ending?' · Ending':'')+(s.choices.length?' → '+s.choices.map(c=>current.scenes.find(v=>v.id===c.to).title).join(' / '):''),id=>{sceneId=id;choiceId=null;});
 $('narSceneTitle').value=s.title;$('narSceneBody').value=s.body;$('narMentions').value=s.mentions.join(', ');$('narEnding').checked=s.ending;$('narChoiceAdd').disabled=s.ending;
 $('narSceneRemove').disabled=current.scenes.length===1||s.id===current.start;
 buttonList($('narChoices'),s.choices,choiceId,c=>c.label+' → '+current.scenes.find(v=>v.id===c.to).title,id=>choiceId=id);
 const c=s.choices.find(c=>c.id===choiceId);$('narChoiceEdit').hidden=!c;
 if(c){$('narChoiceLabel').value=c.label;options($('narChoiceTo'),current.scenes,c.to);$('narChoiceRequires').value=c.requires.join(', ');$('narChoiceGrants').value=c.grants.join(', ');}
 buttonList($('narBibleList'),current.bible,bibleId,b=>b.kind+' · '+b.title,id=>bibleId=id);
 const b=current.bible.find(b=>b.id===bibleId);$('narBibleEdit').hidden=!b;
 if(b){$('narBibleKind').value=b.kind;$('narBibleTitle').value=b.title;$('narBibleBody').value=b.body;}
}
function commit(next){next=N.validate(next);if(next.project!==STUDIO.project)throw Error('Story belongs to a different project');past.push(current);if(past.length>16)past.shift();future=[];current=next;unapplied=null;dirty=true;resetPlay();$('narAuditResults').textContent='Draft changed · run checks';render();say('Unsaved draft · save locally or export.');}
function mutate(f){const next=copy(current);f(next);commit(next);}
const selected=x=>x.scenes.find(s=>s.id===sceneId);
$('narCampaignSave').onclick=()=>act(()=>mutate(x=>{x.title=$('narTitle').value;x.premise=$('narPremise').value;x.facts=csv($('narFacts').value);x.initial=csv($('narInitial').value);}),'campaign');
$('narStart').onchange=()=>{try{guard();mutate(x=>{x.start=$('narStart').value;});}catch(e){$('narStart').value=current.start;say(e.message);}};
$('narSceneAdd').onclick=()=>act(()=>{const id=newId('scene');mutate(x=>x.scenes.push(N.scene(id,'New scene')));sceneId=id;choiceId=null;render();$('narSceneTitle').focus();});
$('narSceneSave').onclick=()=>act(()=>mutate(x=>Object.assign(selected(x),{title:$('narSceneTitle').value,body:$('narSceneBody').value,mentions:csv($('narMentions').value),ending:$('narEnding').checked})),'scene');
$('narSceneRemove').onclick=()=>act(()=>mutate(x=>{if(x.start===sceneId||x.scenes.some(s=>s.choices.some(c=>c.to===sceneId)))throw Error('Change start and remove incoming links before deleting.');x.scenes=x.scenes.filter(s=>s.id!==sceneId);}));
$('narChoiceAdd').onclick=()=>act(()=>{const id=newId('choice');mutate(x=>selected(x).choices.push(N.choice(id,'New choice',sceneId)));choiceId=id;render();$('narChoiceLabel').focus();});
$('narChoiceSave').onclick=()=>act(()=>mutate(x=>Object.assign(selected(x).choices.find(c=>c.id===choiceId),{label:$('narChoiceLabel').value,to:$('narChoiceTo').value,requires:csv($('narChoiceRequires').value),grants:csv($('narChoiceGrants').value)})),'choice');
$('narChoiceRemove').onclick=()=>act(()=>mutate(x=>{selected(x).choices=selected(x).choices.filter(c=>c.id!==choiceId);}));
$('narBibleAdd').onclick=()=>act(()=>{const id=newId('entry');mutate(x=>x.bible.push({id,kind:'character',title:'New entry',body:''}));bibleId=id;render();$('narBibleTitle').focus();});
$('narBibleSave').onclick=()=>act(()=>mutate(x=>Object.assign(x.bible.find(b=>b.id===bibleId),{kind:$('narBibleKind').value,title:$('narBibleTitle').value,body:$('narBibleBody').value})),'bible entry');
$('narBibleRemove').onclick=()=>act(()=>mutate(x=>{x.bible=x.bible.filter(b=>b.id!==bibleId);}));
function changed(){dirty=true;resetPlay();$('narAuditResults').textContent='Draft changed · run checks';render();say('Unsaved draft · save locally or export.');}
$('narUndo').onclick=()=>act(()=>{if(past.length){future.push(current);current=past.pop();changed();}});
$('narRedo').onclick=()=>act(()=>{if(future.length){past.push(current);current=future.pop();changed();}});
$('narSample').onclick=()=>act(()=>commit(N.sample(STUDIO.project)));
$('narAudit').onclick=()=>act(()=>{const a=N.audit(current);$('narAuditResults').textContent=[a.status+' · '+a.states+' reachable states · '+a.endingStates+' ending states',a.truncated?'State cap reached; reachability is incomplete.':'Unreachable scenes: '+(a.unreachable.join(', ')||'none')+'\nStates unable to end: '+a.trappedCount,'Deadlocks (sample): '+(a.deadlocks.map(s=>s.scene+' ['+s.facts.join(', ')+']').join('; ')||'none'),'Facts mentioned before known: '+a.missingCount+(a.missingCount?' · '+a.missingFacts.map(f=>f.scene+': '+f.fact).join('; '):'')].join('\n');});
function playRender(){const s=current.scenes.find(s=>s.id===play.scene);const varText=Object.keys(play.vars||{}).length?' · vars: '+Object.entries(play.vars).map(([k,v])=>k+'='+v).join(', '):'';$('narPlayState').textContent=s.title+'\n'+s.body+'\n'+(s.ending?'ENDING':'Known facts: '+(play.facts.join(', ')||'none'))+varText;const available=N.available(s,play.facts,play.vars||{});buttonList($('narPlayChoices'),available,null,c=>c.label,id=>act(()=>{play=N.step(current,play,id);playRender();}));if(!s.ending&&!available.length)$('narPlayState').textContent+='\nDEADLOCK: no available choice';}
$('narPlay').onclick=()=>act(()=>{play=N.begin(current);playRender();});
$('narExport').onclick=()=>act(()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(current)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='gdk_narrative.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),30000);say('Story exported · portable JSON, does not include unapplied field edits.');});
$('narImport').onchange=async e=>{try{const file=e.target.files[0];if(!file)return;guard();const before=current;if(file.size>N.limits.bytes)throw Error('Story exceeds 512 KiB');const raw=await file.text();guard();if(current!==before)throw Error('Draft changed while reading the file; reimport when ready.');commit(JSON.parse(raw));}catch(err){say(err.message);}finally{e.target.value='';}};
let authorized=baseline===null;
$('narLoad').onclick=()=>act(()=>{if(!storageOK)throw Error('Local storage unavailable');const raw=localStorage.getItem(key);if(!raw)throw Error('No local story found');commit(JSON.parse(raw));baseline=raw;authorized=true;dirty=false;say('Recovered local story · Undo restores the preceding draft.');});
$('narSave').onclick=()=>act(()=>{if(!storageOK)throw Error('Local storage unavailable; export instead');const raw=localStorage.getItem(key);if(!authorized||raw!==baseline)throw Error('Saved story already exists or changed elsewhere; export your draft, then recover it before saving.');const next=JSON.stringify(current);if(raw!==next)localStorage.setItem(key,next);baseline=next;dirty=false;say('Saved locally · export a portable backup.');});
window.addEventListener('storage',e=>{if(e.key===key&&e.newValue!==baseline)say('Local story changed elsewhere · export your draft before recovery.');});
window.addEventListener('beforeunload',e=>{if(dirty||unapplied){e.preventDefault();e.returnValue='';}});
const groups={campaign:['narTitle','narPremise','narFacts','narInitial'],scene:['narSceneTitle','narSceneBody','narMentions','narEnding'],choice:['narChoiceLabel','narChoiceTo','narChoiceRequires','narChoiceGrants'],'bible entry':['narBibleKind','narBibleTitle','narBibleBody']};
for(const [group,ids] of Object.entries(groups))for(const id of ids){const field=$(id);field.addEventListener('focus',()=>{if(unapplied&&unapplied!==group){say('Apply '+unapplied+' edits first, or discard them.');field.blur();}});field.addEventListener('input',()=>{unapplied=group;say('Unapplied '+group+' edits · use Apply before navigating or saving.');});}
$('narDiscardFields').onclick=()=>{unapplied=null;render();say('Unapplied fields discarded.');};
render();
})();
