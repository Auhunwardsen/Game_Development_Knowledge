"""Regression/broken-twin tests for V23 narrative, recovery and framing."""
import json, subprocess, tempfile, unittest, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class V23(unittest.TestCase):
    def node(self,script,*modules):
        subprocess.run(['node','-e',script,*[str(ROOT/'tools/studio_ui'/m) for m in modules]],check=True)
    def test_branching_and_playtest(self):
        self.node("""const A=require('node:assert/strict'),N=require(process.argv[1]);const x=N.sample('unit');let a=N.audit(x);A.equal(a.status,'PASS');A.equal(a.states,4);A.equal(a.endingStates,2);let p=N.begin(x);p=N.step(x,p,'ask');A.deepEqual(p.facts,['archive_key']);p=N.step(x,p,'save');A.equal(p.scene,'saved');A.throws(()=>N.step(x,p,'ask'));p=N.step(x,N.begin(x),'leave');A.equal(p.scene,'evacuate');A.deepEqual(N.validate(JSON.parse(JSON.stringify(x))),x);""",'narrative_core.js')
    def test_graph_broken_twins(self):
        self.node("""const A=require('node:assert/strict'),N=require(process.argv[1]);let x=N.sample('x');x.scenes[0].choices[0].grants=[];let a=N.audit(x);A.equal(a.status,'FAIL');A.equal(a.deadlocks.length,1);A.equal(a.missingCount,1);A(a.unreachable.includes('saved'));A(a.trappedCount>0);x=N.sample('x');x.scenes[1].choices=[N.choice('loop','Loop','vault')];a=N.audit(x);A.equal(a.status,'FAIL');A.equal(a.deadlocks.length,0);A(a.trappedCount>0);A.equal(N.audit(N.sample('x'),1).status,'UNCHECKED');x.scenes[0].choices[0].to='missing';A.throws(()=>N.validate(x),/target missing/);x=N.sample('x');x.scenes.push(x.scenes[0]);A.throws(()=>N.validate(x),/Duplicate/);x=N.sample('x');x.facts=[];A.throws(()=>N.validate(x),/Unknown fact/);""",'narrative_core.js')
    def test_recovery_conflicts_and_noop(self):
        self.node("""const A=require('node:assert/strict'),W=require(process.argv[1]);let x=W.empty('p');let a=W.savePlan(null,null,x);A(a.write);let raw=a.current;let b=W.savePlan(raw,raw,{...x,updated:100});A.equal(b.write,false);A.equal(b.current,raw);const patchA=W.validate({...x,patch:'{\"project\":\"p\",\"clips\":{}}'});const patchB={...patchA,patch:'{ \"clips\": {}, \"project\": \"p\" }'};const pr=JSON.stringify(patchA);A.equal(W.savePlan(pr,pr,patchB).write,false);const row={id:'a',name:'A',type:'model',deps:[],source:'url',license:'CC0-1.0'};x=W.merge(x,[row]);const c=W.savePlan(raw,raw,x);A.equal(c.previous,raw);A.throws(()=>W.savePlan(c.current,raw,x),/changed elsewhere/);A.throws(()=>W.validate({...x,project:'x'.repeat(161)}));const merged=W.merge(x,[{...row,source:'',license:'Unreviewed'}]);A.equal(merged.assets[0].source,'url');A.equal(merged.assets[0].license,'CC0-1.0');const revoked=W.edit(merged,'a',{license:'Unreviewed'});A.equal(W.merge(revoked,[row]).assets[0].license,'Unreviewed');const p=W.mergePatches('{"project":"p","clips":{"a":{"fps":24}}}','{"project":"p","audio":{"b":{"gain_db":-2}}}','p');A.equal(JSON.parse(p).clips.a.fps,24);A.equal(JSON.parse(p).audio.b.gain_db,-2);A.throws(()=>W.mergePatches(p,'{"project":"p","clips":{"a":{"fps":12}}}','p'),/Conflicting/);""",'workbench_core.js')
    def test_orientation_independent_fit(self):
        self.node("""const A=require('node:assert/strict'),V=require(process.argv[1]);const v=[];for(const x of [-.5,.5])for(const y of [-.5,.5])for(const z of [-.5,.5])v.push([x,y,z]);const b=V.bounds([{v}]);A.equal(b.span,Math.sqrt(3));for(const [w,h] of [[1000,1000],[375,900],[1800,400]])for(let yaw=-3;yaw<=3;yaw+=.5)for(let pitch=-Math.PI/2;pitch<=Math.PI/2;pitch+=.25){const p=V.projection(b,{...V.home(),yaw,pitch},w,h);for(const [x,y,z] of v){const u=x*Math.cos(yaw)+z*Math.sin(yaw),d=-x*Math.sin(yaw)+z*Math.cos(yaw),t=y*Math.cos(pitch)-d*Math.sin(pitch);A(p.ox+u*p.scale>=0&&p.ox+u*p.scale<=w);A(p.oy-t*p.scale>=0&&p.oy-t*p.scale<=h);}}""",'viewport_core.js')
    def test_cross_project_patch_rejected(self):
        sys.path.insert(0,str(ROOT/'tools'))
        from gdk_studio import apply_studio_patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'target';root.mkdir();clip=root/'trace.json';clip.write_text(json.dumps({'fps':12,'frames':[{},{}],'events':{}}));original=clip.read_bytes()
            patch=root/'patch.json';patch.write_text(json.dumps({'project':'foreign','clips':{'trace.json':{'fps':24}}}))
            self.assertFalse(apply_studio_patch(patch,root)['ok']);self.assertEqual(clip.read_bytes(),original)
            patch.write_text(json.dumps({'project':'target','clips':{'trace.json':{'fps':24}}}))
            self.assertTrue(apply_studio_patch(patch,root)['ok']);self.assertEqual(json.loads(clip.read_text())['fps'],24)
