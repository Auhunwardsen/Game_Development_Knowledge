(()=>{
'use strict';
const $=id=>document.getElementById(id),S=GDKAudioMatch,SEAM=(typeof GDKAudioSeam!=='undefined'?GDKAudioSeam:null);
let data={schema:'gdk-audio-match/1',events:[],candidates:[]},report=null,player=null,seamCache={},seamTried={};
const event=()=>data.events.find(e=>e.id===$('amEvent').value),candidate=()=>data.candidates.find(c=>c.id===$('amCandidate').value),asset=c=>STUDIO.audio.find(a=>a.file===c?.file);
/* Decode an embedded WAV data URI to mono floats and measure the loop seam once. */
async function seamFor(c,a){
 if(!SEAM||!a?.data_uri||seamCache[c.id]!==undefined)return seamCache[c.id];
 seamCache[c.id]=null; /* in-flight / failed marker prevents a second concurrent decode */
 seamTried[c.id]=1;
 try{
  const buf=await (await fetch(a.data_uri)).arrayBuffer();
  const C=window.AudioContext||window.webkitAudioContext;const ac=new C();
  const audio=await ac.decodeAudioData(buf);
  const ch=audio.getChannelData(0);const mono=new Float32Array(ch.length);
  if(audio.numberOfChannels>1){const ch2=audio.getChannelData(1);for(let i=0;i<ch.length;i++)mono[i]=(ch[i]+ch2[i])/2;}else mono.set(ch);
  const seam=SEAM.analyze(mono,audio.sampleRate);
  ac.close&&ac.close();
  seamCache[c.id]=seam;return seam;
 }catch(e){seamCache[c.id]=null;return null;}
}
const status=t=>$('amStatus').textContent=t;
function options(el,rows){el.replaceChildren();for(const r of rows)el.add(new Option(r.name,r.id));}
function stop(){if(player){player.pause();player=null;}}
function describe(r){return r?[r.action,r.material,r.surface,r.mode].join(' · '):'No selection';}
function refresh(reset=true){if(reset){$('amHeard').checked=false;$('amHeard').disabled=true;stop();}const e=event(),c=candidate();$('amEventDetails').textContent=describe(e)+(e?' · '+e.duration_s.toFixed(3)+' s — '+(e.notes||''):'');$('amCandidateDetails').textContent=describe(c)+(c?.metrics?' · '+c.metrics.duration_s.toFixed(3)+' s':'')+(c?.notes?' — '+c.notes:'');$('amSource').hidden=true;if(c?.source?.startsWith('https://')){$('amSource').href=c.source;$('amSource').hidden=false;}const a=asset(c);$('amPlay').disabled=!a?.data_uri;$('amBaseline').disabled=!data.candidates.some(x=>x.baseline===true&&asset(x)?.data_uri);$('amFindings').replaceChildren();if(!e||!c){report=null;status('Import an event and sound descriptions');return;}if(e.mode==='loop'&&SEAM&&!seamTried[c.id]){status('Measuring loop seam…');seamFor(c,a).finally(()=>{seamTried[c.id]=1;refresh(false);});return;}if(c.seam===undefined&&seamCache[c.id])c.seam=seamCache[c.id];report=S.audit(e,c,a,$('amHeard').checked);status(report.status);$('amStatus').dataset.match=report.status;for(const [kind,items] of [['FAIL',report.failures],['REVIEW',report.review],['PASS',report.passed]])for(const line of items){const p=document.createElement('p');p.className='am-'+kind.toLowerCase();p.textContent=kind+' · '+line;$('amFindings').append(p);}}
function load(d){data=S.validate(d);options($('amEvent'),data.events);options($('amCandidate'),data.candidates);refresh();}
function download(value,name){const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function play(c,eligible){stop();const a=asset(c);if(!a?.data_uri){status('No local audio for candidate');return;}player=new Audio(a.data_uri);player.play().catch(e=>status('Playback failed: '+e.message));if(eligible)player.addEventListener('ended',()=>{$('amHeard').disabled=false;},{once:true});}
$('amEvent').onchange=()=>refresh();$('amCandidate').onchange=()=>refresh();$('amHeard').onchange=()=>refresh(false);
$('amPlay').onclick=()=>play(candidate(),true);$('amBaseline').onclick=()=>play(data.candidates.find(x=>x.baseline===true),false);$('amStop').onclick=stop;
$('amExport').onclick=()=>{if(report)download(report,'audio_match_report.json');};$('amExportSpec').onclick=()=>download(data,'audio_match.json');
$('amImport').onchange=async()=>{try{const f=$('amImport').files[0];if(f){if(f.size>1000000)throw Error('File exceeds 1 MB');load(JSON.parse(await f.text()));}}catch(e){status('Import rejected: '+e.message);}$('amImport').value='';};
document.addEventListener('gdk-room-change',e=>{if(e.detail!=='audio')stop();});
try{load(STUDIO.audio_match||data);}catch(e){status('Invalid bundled match: '+e.message);}
})();
