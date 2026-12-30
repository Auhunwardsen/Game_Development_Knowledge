"""Regression checks from independent motion grader."""
import sys,subprocess,shutil,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import motion_extract as m
class Regression(unittest.TestCase):
 def test_repeated_texture_ambiguous(self):
  rng=np.random.default_rng(2);tile=rng.integers(0,255,(4,4),dtype=np.uint8);a=np.tile(tile,(32,32));b=np.roll(a,3,axis=1)
  self.assertIsNone(m.match_point(a,b,64,64))
 @unittest.skipUnless(shutil.which('node'),'node not available')
 def test_duplicate_pose_provenance(self):
  js="""const S=require('./tools/studio_ui/skeleton_core.js'),A=require('assert');const p={id:0,x:.5,y:.5,confidence:1};const d={schema:'gdk-motion-track/1',method:'mediapipe-pose-estimate',fps:12,width:100,height:100,frames:[{t:0,points:[p,p]},{t:1/12,points:[p]}]};A.throws(()=>S.fromMotion(d),/duplicate/);const c=S.demo();c.frames[0].joints.head.origin='manual';c.frames[0].joints.head.confidence=0;A.throws(()=>S.validate(c),/confidence/);"""
  subprocess.run(['node','-e',js],cwd=ROOT,check=True,capture_output=True)
 @unittest.skipUnless(shutil.which('node'),'node not available')
 def test_marker_nonzero_scale(self):
  js="""const g=require('./tools/studio_ui/motion_gltf.js'),A=require('assert'),d=require('./tools/studio_ui/motion_sample.json');const out=g(d,d.frames);A(out.nodes.every(n=>n.scale.every(v=>v>0)));const b=Buffer.from(out.buffers[0].uri.split(',')[1],'base64');for(const ch of out.animations[0].channels.filter(c=>c.target.path==='scale')){const a=out.accessors[out.animations[0].samplers[ch.sampler].output],v=out.bufferViews[a.bufferView];for(let i=0;i<v.byteLength;i+=4)A(b.readFloatLE(v.byteOffset+i)>0);}"""
  subprocess.run(['node','-e',js],cwd=ROOT,check=True,capture_output=True)
