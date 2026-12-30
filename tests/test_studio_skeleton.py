"""Deterministic positional compliance tests; no capture SDK required."""
import json, shutil, subprocess, unittest, re, tempfile, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PRE="""const S=require('./tools/studio_ui/skeleton_core.js'),G=require('./tools/studio_ui/skeleton_gltf.js'),A=require('assert');\n"""
@unittest.skipUnless(shutil.which('node'),'Node unavailable')
class SkeletonCompliance(unittest.TestCase):
    def js(self,code):
        p=subprocess.run(['node','-e',PRE+code],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
    def test_demo_repair_and_immutable_source(self):
        self.js("""const c=S.demo(),raw=JSON.stringify(c),r=S.repair(c); A.equal(r.before.failures,7);A.equal(r.before.warnings,3);A.equal(r.after.failures,0);A.equal(r.after.warnings,0);A.equal(r.events.length,7);A.equal(JSON.stringify(c),raw);A.equal(r.clip.frames[8].joints.leftWrist.origin,'interpolated');A.equal(r.clip.frames[8].joints.leftWrist.confidence,0);A.equal(r.clip.training_approved,false);""")
    def test_long_gap_and_missing_endpoints(self):
        self.js("""const c=S.repair(S.demo()).clip;for(let i=10;i<15;i++)delete c.frames[i].joints.leftWrist;delete c.frames[0].joints.head; const r=S.repair(c); A.equal(r.after.counts.missing_or_low_confidence,6);A.throws(()=>G(r.clip,S));""")
    def test_image_plane_and_feature_track(self):
        self.js("""A.throws(()=>S.fromMotion({schema:'gdk-motion-track/1',method:'feature-tracks'}));const c=S.repair(S.demo()).clip;c.space='image-plane';for(const f of c.frames)for(const j of Object.values(f.joints))j.p[2]=0;const d=S.validate(c);A.throws(()=>S.setJoint(d,0,'head',[0,1,1]));A.throws(()=>S.setContact(d,0,'leftAnkle',true));A.throws(()=>G(d,S));""")
    def test_foot_contact_drift_and_lock(self):
        self.js("""let c=S.repair(S.demo()).clip;for(let i=0;i<8;i++)c=S.setContact(c,i,'leftAnkle',true);A(S.audit(c).counts.foot_slide>0);const r=S.repair(c);A.equal(r.after.counts.foot_slide,undefined);A.equal(r.after.failures,0);A(r.events.some(e=>e.action==='nonstretch contact lock'));""")
    def test_unreachable_contact_does_not_pass(self):
        self.js("""let c=S.repair(S.demo()).clip;for(let i=0;i<8;i++)c=S.setContact(c,i,'leftAnkle',true);c=S.setJoint(c,5,'leftHip',[5,1,0]);const r=S.repair(c);A(r.after.failures>0);A.throws(()=>G(r.clip,S));""")
    def test_time_loop_ground(self):
        self.js("""const c=S.repair(S.demo()).clip;c.loop=true;c.groundY=.2;c.frames[10].t+=.01;c.frames.at(-1).joints.head.p[0]+=.1;const r=S.audit(c);A(r.counts.timestamp_gap>0);A(r.counts.ground_penetration>0);A(r.counts.loop_seam>0);""")
    def test_manual_and_invalid_lengths(self):
        self.js("""const c=S.repair(S.demo()).clip;A.throws(()=>S.validateLengths({}));const p=[-.7,1.34,.05],d=S.setJoint(c,0,'leftWrist',p); A.equal(d.frames[0].joints.leftWrist.origin,'manual');A.deepEqual(S.repair(d).clip.frames[0].joints.leftWrist.p,p);A.throws(()=>S.setJoint(c,0,'wrong',p));""")
    def test_gltf_hierarchy_and_buffer(self):
        self.js("""A.throws(()=>G(S.demo(),S));const g=G(S.repair(S.demo()).clip,S);A.equal(g.nodes.length,16);A.equal(g.animations[0].channels.length,16);A.equal(g.scenes[0].nodes[0],0);A.equal(g.nodes.flatMap(n=>n.children||[]).length,15);A.equal(Buffer.from(g.buffers[0].uri.split(',')[1],'base64').length,g.buffers[0].byteLength);A(g.bufferViews.every(v=>v.byteOffset%4===0&&v.byteOffset+v.byteLength<=g.buffers[0].byteLength));A(g.animations[0].channels.every(c=>c.target.path==='translation'));""")
    def test_pose_conversion(self):
        self.js("""const points=Array.from({length:33},(_,id)=>({id,x:.1+id*.02,y:.1+id*.01,confidence:1}));const d={schema:'gdk-motion-track/1',method:'mediapipe-pose-estimate',width:640,height:480,fps:30,frames:[{t:0,points},{t:1/30,points}]};const c=S.fromMotion(d);A.equal(c.space,'image-plane');A.equal(Object.keys(c.frames[0].joints).length,16);A(c.frames[0].joints.pelvis.p[2]===0);""")
    def test_generated_contract(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'studio.html'
            subprocess.run([sys.executable,str(ROOT/'tools/gdk_studio.py'),'--studio','motion','--project-dir',td,'--out',str(out)],check=True,capture_output=True)
            html=out.read_text(); ids=re.findall(r'\bid="([^"]+)"',html)
            self.assertEqual(len(ids),len(set(ids)))
            js=(ROOT/'tools/studio_ui/skeleton_ui.js').read_text()
            for id_ in set(re.findall(r"\$\('([^']+)'\)",js)): self.assertIn(id_,ids)
            self.assertIn('gdk-skeleton-clip/1',html)
