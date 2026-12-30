"""Physical-context audio matching and false-pass regressions."""
import json, shutil, subprocess, tempfile, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(shutil.which('node'),'Node unavailable')
class Match(unittest.TestCase):
 def js(self,body):
  src="""const M=require('./tools/studio_ui/audio_match_core.js'),A=require('assert');const e={id:'slide',name:'Slide',action:'slide',material:'wood',surface:'concrete',mode:'sustained',duration_s:2,sync_tolerance_ms:35,target_lufs:-20};const c={...e, id:'take',name:'take',license:'CC0-1.0',source:'https://example.com',file:'cue.wav',sha256:'a'.repeat(64),metrics:{duration_s:2,true_peak_dbtp:-2,lufs:-20,onset_ms:3,dc_offset:.0001,sample_rate:48000,channels:1,tail_relative_db:-45}};const a={sha256:c.sha256,embedded_full:true,metrics:{duration_ms:2000,true_peak_dbtp:-2,lufs:-20,onset_ms:3,sample_rate:48000,channels:1}};"""
  subprocess.run(['node','-e',src+body],cwd=ROOT,check=True,capture_output=True)
 def test_context_and_review(self):self.js("A.equal(M.audit(e,c,a).status,'REVIEW');A.equal(M.audit(e,c,a,true).status,'MATCHED');")
 def test_wrong_surface(self):self.js("A.equal(M.audit(e,{...c,surface:'wood'},a,true).status,'REJECT');")
 def test_wrong_action_and_duration(self):self.js("A.equal(M.audit(e,{...c,action:'impact',mode:'one-shot',metrics:{...c.metrics,duration_s:.1}},a,true).status,'REJECT');")
 def test_wrong_hash(self):self.js("A.equal(M.audit(e,c,{...a,sha256:'b'.repeat(64)},true).status,'REJECT');")
 def test_manifest_mismatch(self):self.js("A.equal(M.audit(e,{...c,metrics:{...c.metrics,lufs:-18}},a,true).status,'REJECT');")
 def test_preview_only(self):self.js("A.equal(M.audit(e,{...c,preview_quality:true},a,true).status,'REVIEW');A.equal(M.audit(e,c,{...a,embedded_full:false},true).status,'REVIEW');")
 def test_unlicensed(self):self.js("A.equal(M.audit(e,{...c,license:'unknown'},a,true).status,'REJECT');")
 def test_no_actual_audio(self):self.js("A.equal(M.audit(e,c,null,true).status,'REVIEW');")
 def test_duplicate_event(self):self.js("A.throws(()=>M.validate({schema:'gdk-audio-match/1',events:[e,e],candidates:[c]}));")
 def test_bad_truepeak(self):self.js("A.equal(M.audit(e,{...c,metrics:{...c.metrics,true_peak_dbtp:0}},null,true).status,'REJECT');")
