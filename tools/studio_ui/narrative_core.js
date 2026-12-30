/* Engine-neutral authoring contract. No DOM, storage, or network. */
const GDKNarrative=(()=>{
'use strict';
const schema='gdk-narrative/1', limits={scenes:120,choices:12,facts:24,bible:120,states:4096,bytes:524288};
const obj=x=>x&&typeof x==='object'&&!Array.isArray(x);
const id=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$/.test(x)&&!['constructor','prototype'].includes(x);
function text(x,max,required=false){if(typeof x!=='string'||x.length>max||(required&&!x.trim()))throw Error('Invalid or oversized text');return x;}
function list(x,max){if(!Array.isArray(x)||x.length>max)throw Error('Invalid list or limit exceeded');return x;}
function unique(xs){if(new Set(xs).size!==xs.length)throw Error('Duplicate IDs');return xs;}
function validate(x){
 if(!obj(x)||x.schema!==schema)throw Error('Unsupported narrative schema');
 const project=text(x.project,160,true),title=text(x.title,160,true),premise=text(x.premise,12000);
 const facts=unique(list(x.facts,limits.facts).map(f=>{if(!id(f))throw Error('Invalid fact ID');return f;})), F=new Set(facts);
 const flags=xs=>unique(list(xs,limits.facts).map(f=>{if(!F.has(f))throw Error('Unknown fact: '+f);return f;}));
 const bible=list(x.bible,limits.bible).map(b=>{if(!obj(b)||!id(b.id)||!['character','location','lore','theme'].includes(b.kind))throw Error('Invalid bible entry');return {id:b.id,kind:b.kind,title:text(b.title,160,true),body:text(b.body,12000)};});
 unique(bible.map(b=>b.id));
 const scenes=list(x.scenes,limits.scenes).map(s=>{if(!obj(s)||!id(s.id)||typeof s.ending!=='boolean')throw Error('Invalid scene');const choices=list(s.choices,limits.choices).map(c=>{if(!obj(c)||!id(c.id)||!id(c.to))throw Error('Invalid choice');return {id:c.id,label:text(c.label,240,true),to:c.to,requires:flags(c.requires),grants:flags(c.grants)};});unique(choices.map(c=>c.id));if(s.ending&&choices.length)throw Error('Ending cannot have outgoing choices');return {id:s.id,title:text(s.title,160,true),body:text(s.body,12000),ending:s.ending,mentions:flags(s.mentions),choices};});
 const ids=new Set(unique(scenes.map(s=>s.id)));if(!ids.has(x.start))throw Error('Start scene missing');
 for(const s of scenes)for(const c of s.choices)if(!ids.has(c.to))throw Error('Choice target missing: '+c.to);
 const out={schema,project,title,premise,facts,initial:flags(x.initial),bible,start:x.start,scenes};
 if(new TextEncoder().encode(JSON.stringify(out)).length>limits.bytes)throw Error('Narrative exceeds 512 KiB');return out;
}
const scene=(id,title,body='',ending=false,choices=[],mentions=[])=>({id,title,body,ending,choices,mentions});
const choice=(id,label,to,requires=[],grants=[])=>({id,label,to,requires,grants});
const fresh=project=>validate({schema,project,title:'Untitled campaign',premise:'',facts:[],initial:[],bible:[],start:'start',scenes:[scene('start','Opening scene')]});
const sample=project=>validate({schema,project,title:'The Lantern Archive',premise:'A courier must decide how to preserve a flooded town’s history.',facts:['archive_key'],initial:[],bible:[{id:'archivist',kind:'character',title:'The archivist',body:'Protects the town records but will share them with a trusted courier.'}],start:'arrival',scenes:[scene('arrival','Arrival','The canal is rising.',false,[choice('ask','Ask for the archive key','vault',[],['archive_key']),choice('leave','Evacuate the town','evacuate')]),scene('vault','The archive','The key opens the archive.',false,[choice('save','Copy the town records','saved',['archive_key'])],['archive_key']),scene('saved','Records preserved','Future generations can read the archive.',true),scene('evacuate','Safe passage','The courier guides the town to safety.',true)]});
function available(s,facts){const have=new Set(facts);return s.choices.filter(c=>c.requires.every(f=>have.has(f)));}
function audit(input,cap=limits.states){
 const d=validate(input);if(!Number.isInteger(cap)||cap<1||cap>limits.states)throw Error('Invalid exploration limit');
 const by=new Map(d.scenes.map(s=>[s.id,s])),states=[],idx=new Map(),reverse=[],ending=[],dead=[],missing=[],seen=new Set();let truncated=false;
 const key=(s,f)=>s+'|'+[...f].sort().join(',');
 function add(s,f){f=[...new Set(f)].sort();const k=key(s,f);if(idx.has(k))return idx.get(k);if(states.length>=cap){truncated=true;return -1;}const i=states.length;idx.set(k,i);states.push({scene:s,facts:f});reverse.push([]);return i;}
 add(d.start,d.initial);
 for(let i=0;i<states.length;i++){const st=states[i],s=by.get(st.scene);seen.add(s.id);for(const f of s.mentions)if(!st.facts.includes(f))missing.push({scene:s.id,fact:f});
 if(s.ending){ending.push(i);continue;}const choices=available(s,st.facts);if(!choices.length)dead.push(st);
 for(const c of choices){const j=add(c.to,[...st.facts,...c.grants]);if(j>=0)reverse[j].push(i);}
 }
 const canEnd=new Set(ending),queue=[...ending];for(let i=0;i<queue.length;i++)for(const p of reverse[queue[i]])if(!canEnd.has(p)){canEnd.add(p);queue.push(p);}
 const unreachable=d.scenes.filter(s=>!seen.has(s.id)).map(s=>s.id), trapped=states.filter((s,i)=>!canEnd.has(i));
 const status=truncated?'UNCHECKED':(unreachable.length||trapped.length||missing.length?'FAIL':'PASS');
 return {status,states:states.length,endingStates:ending.length,unreachable:truncated?[]:unreachable,deadlocks:dead.slice(0,25),trapped:truncated?[]:trapped.slice(0,25),trappedCount:truncated?null:trapped.length,missingFacts:missing.slice(0,25),missingCount:missing.length,truncated};
}
function begin(x){x=validate(x);return {scene:x.start,facts:x.initial.slice(),steps:0};}
function step(x,st,cid){x=validate(x);const s=x.scenes.find(s=>s.id===st.scene);if(!s||!Array.isArray(st.facts)||st.facts.some(f=>!x.facts.includes(f))||!Number.isSafeInteger(st.steps)||st.steps<0||st.steps>=1000)throw Error('Invalid or exhausted play session');const c=available(s,st.facts).find(c=>c.id===cid);if(!c)throw Error('Choice unavailable');return {scene:c.to,facts:[...new Set([...st.facts,...c.grants])],steps:st.steps+1};}
return {schema,limits,validate,scene,choice,fresh,sample,audit,begin,step,available};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKNarrative;
