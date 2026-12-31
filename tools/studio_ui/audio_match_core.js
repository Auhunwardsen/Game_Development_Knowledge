/* Semantic sound-event matching. Exact metadata + measured checks are not perceptual certification. */
const GDKAudioMatch=(()=>{
'use strict';
const has=(v)=>typeof v==='string'&&v.trim().length>0&&v.length<500;
const finite=(v)=>typeof v==='number'&&Number.isFinite(v);
function validate(input){
 if(!input||input.schema!=='gdk-audio-match/1'||!Array.isArray(input.events)||!Array.isArray(input.candidates)||input.events.length>100||input.candidates.length>500)throw Error('Invalid sound matching document');
 for(const [kind,rows] of [['event',input.events],['candidate',input.candidates]]){
  const ids=new Set();for(const r of rows){if(!r||!has(r.id)||ids.has(r.id)||!has(r.name))throw Error('Invalid or duplicate '+kind);ids.add(r.id);for(const k of ['action','material','surface','mode'])if(!has(r[k]))throw Error('Missing '+k+' in '+r.id);}
 }
 for(const e of input.events){if(!finite(e.duration_s)||e.duration_s<=0||e.duration_s>180||!finite(e.sync_tolerance_ms)||e.sync_tolerance_ms<0||e.sync_tolerance_ms>1000||!['one-shot','sustained','loop'].includes(e.mode)||!finite(e.target_lufs)||e.target_lufs>0||e.target_lufs< -70)throw Error('Invalid event timing/mode/target');}
 return JSON.parse(JSON.stringify(input));
}
function audit(event,candidate,asset=null,heard=false){
 const fails=[],review=[],pass=[];
 for(const k of ['action','material','surface','mode']){if(event[k]==='unknown'||candidate[k]==='unknown')review.push('Unknown '+k);else if(event[k]!==candidate[k])fails.push(k+': expected '+event[k]+', got '+candidate[k]);else pass.push(k+' matches');}
 if(!['CC0-1.0','CC-BY-4.0','CC-BY-3.0','user-owned','original'].includes(candidate.license)||!has(candidate.source)||((candidate.license||'').startsWith('CC-BY')&&!has(candidate.author)))fails.push('Rights/provenance not established');
 if(!candidate.file||!asset)review.push('No verified local audio linked; reference only');
 else if(!/^[a-f0-9]{64}$/.test(candidate.sha256||'')||candidate.sha256!==asset.sha256)fails.push('Audio bytes do not match provenance hash');else pass.push('Audio SHA-256 matches');
 if(asset&&asset.embedded_full===false)review.push('Only a preview excerpt is embedded; audition is incomplete');
 const m=candidate.metrics;
 if(!m||!['duration_s','true_peak_dbtp','lufs','onset_ms','dc_offset','sample_rate','channels','tail_relative_db'].every(k=>finite(m[k])))review.push('Incomplete waveform measurements');
 else{
  if(m.duration_s<=0||m.onset_ms<0||m.dc_offset<0||m.sample_rate<=0||m.channels<=0)fails.push('Invalid waveform measurements');
  if(asset?.metrics){const a=asset.metrics;for(const [recorded,actual,tol] of [[m.duration_s*1000,a.duration_ms,1],[m.true_peak_dbtp,a.true_peak_dbtp,.1],[m.lufs,a.lufs,.1],[m.onset_ms,a.onset_ms,1],[m.sample_rate,a.sample_rate,0],[m.channels,a.channels,0]])if(!finite(actual)||Math.abs(recorded-actual)>tol)fails.push('Manifest measurements disagree with loaded audio');}
  if(event.mode==='sustained'||event.mode==='loop'){const err=Math.abs(m.duration_s-event.duration_s)*1000;if(err>event.sync_tolerance_ms)fails.push('Duration mismatch: '+err.toFixed(1)+' ms');else pass.push('Phase duration within tolerance');}
  if(m.onset_ms>event.sync_tolerance_ms)fails.push('Onset exceeds tolerance');else pass.push('Onset within tolerance');
  if(m.true_peak_dbtp> -1)fails.push('True peak exceeds -1 dBTP');else pass.push('Peak within budget');
  if(Math.abs(m.lufs-event.target_lufs)>2)review.push('Loudness outside ±2 LU target');else pass.push('Loudness within mix target');
  if(m.sample_rate!==48000||m.channels!==1)review.push('3D cue is not mono 48 kHz');
  if(m.dc_offset>=.005)fails.push('DC offset exceeds limit');
  if(event.mode!=='loop'&&m.tail_relative_db> -40)fails.push('Tail may click');
  if(event.mode==='loop'){
   /* A real loop seam test when the caller supplies it; otherwise the deferred note stays. */
   if(candidate.seam&&typeof candidate.seam==='object'&&candidate.seam.status){
    if(candidate.seam.status==='FAIL'){fails.push('Loop seam fails: '+(candidate.seam.failures||[]).join('; '));}
    else if(candidate.seam.status==='REVIEW'){review.push('Loop seam needs audition: '+(candidate.seam.review||[]).join('; '));}
    else pass.push('Loop seam measured ('+((candidate.seam.seam_relative||0)*100).toFixed(1)+'% of peak)');
   } else review.push('Loop seam and phase continuity require a separate loop test');
  }
 }
 if(candidate.preview_quality===true)review.push('Lossy public preview source; replace with original recording for final master if available');
 if(!heard)review.push('Human listening approval pending');
 else pass.push('User marked audition reviewed');
 return {schema:'gdk-audio-match-report/1',status:fails.length?'REJECT':review.length?'REVIEW':'MATCHED',failures:fails,review,passed:pass,user_listening_review:heard===true,training_approved:false,event:event.id,candidate:candidate.id};
}
return {validate,audit};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=GDKAudioMatch;
