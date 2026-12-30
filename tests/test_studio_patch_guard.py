"""Deliberately broken patches must reject without mutating project data."""
import sys, tempfile, shutil, json, unittest, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import gdk_studio as g
class Guard(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.base=Path(self.t.name);self.root=self.base/'project';self.root.mkdir()
  self.model=self.root/'prop.glb';shutil.copy2(ROOT/'assets/batches/toolchain-0001/utility_case.glb',self.model)
  self.clip=self.root/'trace.json';self.clip.write_text(json.dumps({'fps':12,'frames':[{} for _ in range(8)],'events':{'active_start':2,'active_end':6}}))
  self.external=self.base/'external.json';self.external.write_bytes(self.clip.read_bytes())
  self.level=self.root/'stage.json';self.level.write_text(json.dumps({'camera':{'fov':45},'layout':[['prop',0,0,0,0,1]]}))
  self.audio=self.root/'audio.wav';shutil.copy2(ROOT/'assets/batches/toolchain-0001/test_transient.wav',self.audio)
  self.part=g._extract_glb_preview(self.model)['parts'][0]['name']
 def bad(self,p):
  paths=[self.model,self.clip,self.external,self.level,self.audio];before=[x.read_bytes() for x in paths];patch=self.root/'patch.json';patch.write_text(json.dumps(p))
  r=g.apply_studio_patch(patch,self.root);self.assertFalse(r['ok'],r);self.assertEqual([x.read_bytes() for x in paths],before)
 def test_invalid_fps(self):self.bad({'clips':{'trace.json':{'fps':0}}})
 def test_invalid_times(self):self.bad({'clips':{'trace.json':{'sfx_frame':8}}})
 def test_invalid_hitbox(self):self.bad({'clips':{'trace.json':{'hitbox_scale':-1}}})
 def test_inverted_events(self):self.bad({'clips':{'trace.json':{'active_start':7,'active_end':1}}})
 def test_outside_input(self):self.bad({'clips':{'../external.json':{'fps':20}}})
 def test_outside_output(self):self.bad({'clips':{'trace.json':{'out_path':'../external.json','fps':20}}})
 def test_missing(self):self.bad({'clips':{'missing.json':{'fps':20}}})
 def test_zero_scale(self):self.bad({'models':{'prop.glb':{self.part:{'scale':0}}}})
 def test_mixed_atomic(self):self.bad({'models':{'prop.glb':{self.part:{'scale':1.01}}},'clips':{'trace.json':{'active_start':7,'active_end':1}}})
 def test_bad_level_item(self):self.bad({'levels':{'stage.json':{'items':{'layout:9':{'x':1}}}}})
 def test_valid_four_rooms(self):
  p=self.root/'patch.json';p.write_text(json.dumps({'models':{'prop.glb':{self.part:{'dx':.01}}},'clips':{'trace.json':{'fps':24,'sfx_frame':4}},'audio':{'audio.wav':{'gain_db':-2}},'levels':{'stage.json':{'camera_fov':50}}}))
  r=g.apply_studio_patch(p,self.root);self.assertTrue(r['ok'],r);self.assertTrue(r['complete']);self.assertEqual(len(r['applied']),4)
 def test_deferred(self):
  p=self.root/'patch.json';p.write_text(json.dumps({'lighting':{'model':'recipe'}}));r=g.apply_studio_patch(p,self.root);self.assertTrue(r['ok']);self.assertFalse(r['complete'])
 def test_prop_profile_valid(self):
  p=self.root/'prop_trace.json';p.write_text(json.dumps({'schema':'gdk-prop-motion/1','fps':12,'frames':[{'position':[0,0,0]},{'position':[.02,0,0]}],'cues':{'sfx':{'frame':1}}}))
  self.assertFalse(g._extract_clip_bundle(p)['report']['tier1_failures'])
 def test_prop_ground_failure(self):
  p=self.root/'prop_trace.json';p.write_text(json.dumps({'schema':'gdk-prop-motion/1','fps':12,'frames':[{'position':[0,-.1,0]},{'position':[.02,0,0]}],'cues':{'sfx':{'frame':1}}}))
  self.assertTrue(g._extract_clip_bundle(p)['report']['tier1_failures'])
