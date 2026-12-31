"""V25 studio: shared workspace shell, keyframe editing, rig editing, engine export, asset sources."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
UI = TOOLS / "studio_ui"


def node(code: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", "-e", code], cwd=ROOT, capture_output=True, text=True
    )


def node_available() -> bool:
    return shutil.which("node") is not None


@unittest.skipUnless(node_available(), "node not available")
class TestKeyframeCore(unittest.TestCase):
    def test_tracks_and_linear_interpolation(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c=K.demo();
A.equal(K.keys(c,'object_y').length,3);
A.equal(K.linear(c,'object_y',6),0.6);
A.equal(K.linear(c,'object_y',12),1.2);
A.equal(K.linear(c,'object_y',-5),0);
A.equal(K.linear(c,'object_y',99),0);
// deterministic, never overshoots
A(K.linear(c,'object_y',3)>=0 && K.linear(c,'object_y',3)<=1.2);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok", r.stdout)

    def test_bake_does_not_mutate_source_and_apply_keys_merges(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c=K.demo();
const before=JSON.stringify(c.frames);
const b=K.bake(c);
A.equal(JSON.stringify(c.frames),before);
A.notEqual(b.frames[6].object[1], c.frames[6].object[1]);
A.equal(b.authored_keys.object_y[0],0);
const m=K.applyKeys(c,{tip_x:{0:5,5:7}});
A.equal(K.keys(m,'tip_x').length,2);
A.equal(K.keys(c,'tip_x').length,0);
A.equal(K.maxFrame(m),23);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_invalid_key_rejected(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c=K.demo();
A.throws(()=>K.setKey(c,'object_y',0,NaN));
A.throws(()=>K.setKey(c,'unknown',0,1));
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_export_shape(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c=K.demo();const e=K.exportKeys(c);
A.equal(e.schema,'gdk-keyframes/1');
A.equal(e.fps,24);
A(e.tracks.some(t=>t.track==='object_y'&&t.keys.length===3));
A.equal(e.tracks[0].interpolation,'linear');
A(e.baked.length===24);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_authored_key_on_missing_track_reaches_bake(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c={file:'x.json',frames:[{object:[0,0]},{object:[1,0]},{object:[2,0]}],report:{fps:24}};
const before=JSON.stringify(c.frames);
K.setKey(c,'tip_x',0,5);K.setKey(c,'tip_x',2,9);
const b=K.bake(c);
A.equal(b.frames[1].tip[0],7);
A.equal(JSON.stringify(c.frames),before);
A.equal(c.frames[0].tip,undefined);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)


@unittest.skipUnless(node_available(), "node not available")
class TestRigEdit(unittest.TestCase):
    def test_joint_and_bone_edits_are_reversible(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
const e=R.applyJointEdit(c,0,'head',[0,1.7,0]);
A.equal(e.frames[0].joints.head.origin,'manual');
A.notEqual(e.frames[0],c.frames[0]);
A.throws(()=>R.applyJointEdit(c,99,'head',[0,0,0]));
A.throws(()=>R.applyJointEdit(c,0,'nope',[0,0,0]));
A.throws(()=>R.applyJointEdit(c,0,'head',[0,1]));
const rot=R.rotateBone(c,0,'leftKnee','x',0.5);
A.equal(rot.frames[0].joints.leftKnee.origin,'manual');
A.throws(()=>R.rotateBone(c,0,'pelvis','x',0.5));
const len=R.setBoneLength(c,'leftKnee',0.44);
A.equal(len.targetLengths.leftKnee,0.44);
A.throws(()=>R.setBoneLength(c,'pelvis',0.4));
const add=R.addJoint(c,'cape_01',[0,1,0],'chest');
A.equal(add.extensions.joints.cape_01.parent,'chest');
A.throws(()=>R.addJoint(c,'head',[0,1,0],null));
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_skeleton_gltf_and_engine_notes(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
const g=R.skeletonGltf(c,S);
A.equal(g.asset.version,'2.0');
A.equal(g.nodes.length,16);
A.equal(g.animations[0].channels.length,16);
A.equal(g.buffers[0].byteLength,Buffer.from(g.buffers[0].uri.split(',')[1],'base64').length);
const rep=R.rigReport(c,'unreal-5.9');
A(rep.engine_label.includes('5.9'));
A(rep.notes.length>=3);
A(rep.addons.some(x=>x.includes('FBX')));
A.equal(R.engineNote('godot-4').label.includes('Generic'),true);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_hidden_and_custom_joints_reach_export(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
A.equal(R.skeletonGltf(c,S).nodes.length,16);
const hidden=R.skeletonGltf(R.removeJoint(c,'leftWrist'),S);
A.equal(hidden.nodes.length,15);
A(!hidden.nodes.some(n=>n.name==='leftWrist'));
const mid=R.skeletonGltf(R.removeJoint(c,'leftKnee'),S);
A(!mid.nodes.some(n=>n.name==='leftAnkle'));
A.equal(mid.nodes.length,14);
const custom=R.skeletonGltf(R.addJoint(c,'cape_01',[0,1.9,0.1],'chest'),S);
A(custom.nodes.some(n=>n.name==='cape_01'));
A.equal(custom.nodes.length,17);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_per_key_easing(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c={file:'x.json',frames:Array.from({length:5},(_,i)=>({object:[0,0]})),report:{fps:24}};
K.setKey(c,'object_y',0,0);K.setKey(c,'object_y',4,4);
A.equal(K.linear(c,'object_y',2),2);
K.setEase(c,'object_y',0,'ease-in');A.equal(K.linear(c,'object_y',2),1);
K.setEase(c,'object_y',0,'ease-out');A.equal(K.linear(c,'object_y',2),3);
K.setEase(c,'object_y',0,'step');A.equal(K.linear(c,'object_y',3),0);A.equal(K.linear(c,'object_y',4),4);
A.equal(K.exportKeys(c).tracks[0].interpolation,'per-key ease');
A.equal(K.exportKeys(c).tracks[0].keys[0].ease,'step');
K.removeKey(c,'object_y',0);A.equal(c.ease,undefined);
A.throws(()=>K.setEase(c,'object_y',4,'bogus'));
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_animation_clip_export(self):
        r = node("""
const K=require('./tools/studio_ui/keyframe_core.js'),A=require('assert');
const c=K.demo();const e=K.exportClip(c);
A.equal(e.schema,'gdk-animation-clip/1');
A.equal(e.frame_count,24);
A(e.tracks.object_y.frames.length===24);
A.equal(e.events.contact,12);
A.equal(e.sfx_frame,6);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rig_rotation_and_skin_export(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
const g=R.skeletonGltf(c,S,{rotation:true});
const rot=g.animations[0].channels.filter(x=>x.target.path==='rotation').length;
A(rot>0);
const skin=R.skeletonGltf(c,S,{rotation:true,skin:true});
A.equal(skin.skins.length,1);
A.equal(skin.skins[0].joints.length,16);
A(skin.meshes&&skin.meshes[0].primitives[0].attributes.WEIGHTS_0!==undefined);
A(skin.nodes.some(n=>n.skin!==undefined));
A(skin.animations[0].samplers.every(s=>s.output<skin.accessors.length));
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rig_skin_from_mesh(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
const mesh=[{name:'hero_body',v:[[-0.3,0.9,0.2],[0.3,0.9,0.2],[0.3,1.6,0.0],[-0.3,1.5,0.1]],f:[[0,1,2],[1,2,3]]}];
const g=R.skeletonGltf(c,S,{rotation:true,skin:true,mesh,meshName:'hero_skin'});
A.equal(g.asset.extras.skin.source,'mesh');
A.equal(g.asset.extras.skin.vertices,4);
A.equal(g.asset.extras.skin.triangles,2);
const prim=g.meshes[0].primitives[0];
const wAcc=g.accessors[prim.attributes.WEIGHTS_0],jAcc=g.accessors[prim.attributes.JOINTS_0];
const bin=Buffer.from(g.buffers[0].uri.split(',')[1],'base64');
const wv=g.bufferViews[wAcc.bufferView],jv=g.bufferViews[jAcc.bufferView];
const wf=new Float32Array(bin.buffer,bin.byteOffset+wv.byteOffset,wAcc.count*4);
const jf=new Uint16Array(bin.buffer,bin.byteOffset+jv.byteOffset,jAcc.count*4);
for(let i=0;i<wAcc.count;i++){
 const s=wf[i*4]+wf[i*4+1]+wf[i*4+2]+wf[i*4+3];
 A(Math.abs(s-1)<1e-5);
 A(jf[i*4]<g.skins[0].joints.length);
 A(wf[i*4]>0);
}
// cube fallback still works without a mesh
const fb=R.skeletonGltf(c,S,{skin:true});
A.equal(fb.asset.extras.skin.source,'joint-cubes');
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_rig_skin_mesh_uses_uint32_indices_above_65535_vertices(self):
        r = node("""
const S=require('./tools/studio_ui/skeleton_core.js'),R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c=S.repair(S.demo()).clip;
const v=Array.from({length:65538},(_,i)=>[i%300,Math.floor(i/300)%300,(i%7)*0.01]);
const f=Array.from({length:21846},(_,i)=>[i*3,i*3+1,i*3+2]);
const g=R.skeletonGltf(c,S,{skin:true,mesh:[{name:'dense',v,f}],meshName:'dense_skin'});
const prim=g.meshes[0].primitives[0];
A.equal(g.accessors[prim.indices].componentType,5125);
A.equal(g.accessors[prim.indices].count,65538);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_audio_loop_seam_test(self):
        r = node("""
const S=require('./tools/studio_ui/audio_seam_core.js'),A=require('assert');
const n=4800,sr=48000;const sine=Array.from({length:n},(_,i)=>Math.sin(2*Math.PI*3*i/n)*0.8);
const clean=S.analyze(sine,sr);A.equal(clean.status,'PASS');A(clean.seam_relative<0.05);
const clicky=sine.slice();clicky[0]=0.9;clicky[n-1]=-0.9;
const bad=S.analyze(clicky,sr);A.equal(bad.status,'FAIL');
A.throws(()=>S.analyze([1,2,3],sr));A.throws(()=>S.analyze(sine,0));
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_audio_match_uses_seam(self):
        r = node("""
const M=require('./tools/studio_ui/audio_match_core.js'),A=require('assert');
const ev={id:'e',name:'Loop vent',action:'ambient',material:'metal',surface:'indoor',mode:'loop',duration_s:2,sync_tolerance_ms:100,target_lufs:-18};
const c={id:'c',name:'vent',action:'ambient',material:'metal',surface:'indoor',mode:'loop',license:'CC0-1.0',source:'https://x',file:'a.wav',sha256:'a'.repeat(64),metrics:{duration_s:2,true_peak_dbtp:-2,lufs:-18,onset_ms:0,dc_offset:0.001,sample_rate:48000,channels:1,tail_relative_db:-50}};
const assets={sha256:'a'.repeat(64),metrics:c.metrics};
const noSeam=M.audit(ev,JSON.parse(JSON.stringify(c)),assets,false);
A(noSeam.review.some(x=>x.includes('separate loop test')));
const pass=JSON.parse(JSON.stringify(c));pass.seam={status:'PASS',seam_relative:0.01};
const rp=M.audit(ev,pass,assets,false);A(rp.passed.some(x=>x.startsWith('Loop seam measured')));
const fail=JSON.parse(JSON.stringify(c));fail.seam={status:'FAIL',failures:['Seam jump is extreme vs peak']};
A.equal(M.audit(ev,fail,assets,false).status,'REJECT');
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_binary_export_wav_and_glb(self):
        r = node("""
const B=require('./tools/studio_ui/binary_export.js'),A=require('assert');
const s=[];for(let i=0;i<800;i++)s.push(Math.sin(i/10)*0.5);
const wav=B.encodeWav(s,8000,1);const p=B.parseWav(wav);
A.equal(p.rate,8000);A.equal(p.samples.length,800);
const t=B.tuneAudio(p.samples,8000,{gain_db:6});
let a=0,b=0;for(const x of p.samples)a=Math.max(a,Math.abs(x));for(const x of t)b=Math.max(b,Math.abs(x));
A(b>a);
const m={parts:[{name:'p',v:[[0,0,0],[1,1,0],[1,0,0]],f:[[0,1,2]]}]};
const g=B.exportTunedGlb(m,{p:{scale:2}});
A.equal(g.vertices,3);A.equal(g.triangles,1);
const dv=new DataView(g.bytes.buffer);A.equal(dv.getUint32(0,true),0x46546c67);A.equal(dv.getUint32(4,true),2);
A.equal(dv.getUint32(8,true),g.bytes.length);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_narrative_numeric_variables(self):
        r = node("""
const N=require('./tools/studio_ui/narrative_core.js'),A=require('assert');
const x=N.sample('u');
let p=N.begin(x);p=N.step(x,p,'ask');A.equal(p.vars.trust,1);p=N.step(x,p,'save');A.equal(p.scene,'saved');
const x2=JSON.parse(JSON.stringify(x));x2.scenes[1].choices[0].when=[{var:'lanterns',op:'>=',value:5}];
A.equal(N.audit(x2).status,'FAIL');
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_studio_wiring_check(self):
        r = subprocess.run(['node', 'tools/check_studio_wiring.js'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-300:])

    def test_image_plane_clip_cannot_be_exported_as_rig(self):
        r = node("""
const R=require('./tools/studio_ui/rig_export.js'),A=require('assert');
const c={space:'image-plane',frames:[{joints:{head:{p:[0,1,0]}}}]};
const S={validate:()=>({space:'image-plane'})};
A.throws(()=>R.skeletonGltf(c,S),/depth/);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)


@unittest.skipUnless(node_available(), "node not available")
class TestAssetSourcesAndLinks(unittest.TestCase):
    def test_source_records_validate(self):
        r = node("""
const A=require('./tools/studio_ui/asset_sources.js'),As=require('assert');
let l=A.demo();
As.equal(l.length,2);
As(A.toText(l).includes('Poly Haven'));
As.throws(()=>A.add(l,{file:'x',provider:'p',url:'ftp://bad'}));
As.throws(()=>A.add(l,{file:'',provider:'',url:''}));
As.equal(A.forFile(l,'crate.glb')[0].kind,'cc0');
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_deeplink_and_shell_helpers(self):
        r = node("""
const L=require('./tools/studio_ui/deeplink.js'),A=require('assert');
A(L.selftest());
A.equal(L.parse('not json'),null);
A.equal(L.parse(JSON.stringify({room:'nope'})),null);
A.equal(L.hash('#gdk=%7B%22room%22%3A%22audio%22%7D').room,'audio');
const S=require('./tools/studio_ui/workspace_shell.js');
A.equal(S.rooms.length,10);
A.equal(S.nextRoom('anim',1),'model');
A.equal(S.focusRoom('bogus'),null);
console.log('ok');
""")
        self.assertEqual(r.returncode, 0, r.stderr)


class TestGeneratedStudioV25(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.html_path = cls.tmp / "studio.html"
        r = subprocess.run(
            [
                "python",
                str(TOOLS / "gdk_studio.py"),
                "--project-dir",
                str(cls.tmp),
                "--studio",
                "all",
                "--out",
                str(cls.html_path),
            ],
            capture_output=True,
            text=True,
        )
        cls.build = r
        cls.html = (
            cls.html_path.read_text(encoding="utf-8") if cls.html_path.is_file() else ""
        )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_build_succeeds(self):
        self.assertEqual(self.build.returncode, 0, self.build.stderr[-400:])
        self.assertIn("STUDIO_READY", self.build.stdout)

    def test_new_editor_ids_present(self):
        for element_id in (
            "kfEditor",
            "kfCurve",
            "kfTracks",
            "kfEngine",
            "rigPanel",
            "rigJoint",
            "rigExportGltf",
            "rigEngine",
            "exSourcesPanel",
        ):
            self.assertIn(f'id="{element_id}"', self.html)

    def test_all_seven_asset_rooms_use_ws_shell(self):
        for room in (
            "room-anim",
            "room-model",
            "room-audio",
            "room-sprite",
            "room-lighting",
            "room-level",
            "room-motion",
        ):
            tag = re.search(rf'<section id="{room}"[^>]*>', self.html)
            self.assertIsNotNone(tag, room)
            self.assertIn("ws-room", tag.group(0), room)

    def test_workspace_shell_css_and_js_included(self):
        self.assertIn(".ws-panel-head", self.html)
        self.assertIn("GDKWorkspaceShell", self.html)
        self.assertIn("GDKKeyframes", self.html)
        self.assertIn("GDKRigEdit", self.html)

    @unittest.skipUnless(node_available(), "node not available")
    def test_generated_script_syntax(self):
        m = re.search(r"<script>(.*)</script>", self.html, re.S)
        self.assertIsNotNone(m)
        script = self.tmp / "generated.js"
        script.write_text(m.group(1), encoding="utf-8")
        r = subprocess.run(
            ["node", "--check", str(script)], capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 0, r.stderr[-600:])


class TestKeyframePatchRoundTrip(unittest.TestCase):
    def test_patch_applies_and_rejects_bad(self):
        import sys

        sys.path.insert(0, str(TOOLS))
        from gdk_studio import apply_studio_patch

        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "proj"
            root.mkdir()
            (root / "trace.json").write_text(
                json.dumps({"fps": 24, "frames": [{}, {}, {}], "events": {}})
            )
            patch = root / "patch.json"
            patch.write_text(
                json.dumps(
                    {
                        "project": "proj",
                        "clips": {
                            "trace.json": {"keys": {"object_y": {"0": 0.5, "2": 1.5}}}
                        },
                    }
                )
            )
            res = apply_studio_patch(patch, root)
            self.assertTrue(res.get("ok"), res.get("errors"))
            out = json.loads((root / "trace.json").read_text())
            self.assertEqual(out["keys"]["object_y"], {"0": 0.5, "2": 1.5})
            patch.write_text(
                json.dumps(
                    {
                        "project": "proj",
                        "clips": {"trace.json": {"keys": {"bogus": {"0": 1}}}},
                    }
                )
            )
            self.assertFalse(apply_studio_patch(patch, root).get("ok"))
            patch.write_text(
                json.dumps(
                    {
                        "project": "proj",
                        "clips": {"trace.json": {"keys": {"object_y": {"9": 1}}}},
                    }
                )
            )
            self.assertFalse(apply_studio_patch(patch, root).get("ok"))


if __name__ == "__main__":
    unittest.main()
