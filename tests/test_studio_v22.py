import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
sys.path.insert(0,str(ROOT/'exams'))

class V22(unittest.TestCase):
    def node(self,script,*modules):
        subprocess.run(['node','-e',script,*[str(ROOT/'tools/studio_ui'/m) for m in modules]],check=True)
    def test_camera_and_dpi(self):
        self.node("""const A=require('node:assert/strict'),V=require(process.argv[1]);let c=V.home();A.equal(V.preset(c,'top').pitch,Math.PI/2);A.equal(V.zoom(c,10000).zoom,10);A.equal(V.sanitize({...c,zoom:10000}).zoom,12);A.equal(V.sanitize({...c,pitch:NaN}).pitch,0);A.equal(V.pan(c,100,100,1000,500).x,.1);A.equal(V.pan(c,100,100,1000,500).y,.2);A.equal(V.resolution(0,400,2,'high'),null);for(const q of ['low','standard','high'])for(const [w,h,d] of [[390,844,3],[2560,1440,2],[1200,600,1]]){const s=V.resolution(w,h,d,q);A(s.width*s.height<={low:400000,standard:900000,high:1600000}[q]);A(s.width<=4096&&s.height<=4096);}let pending=[],calls=0;const f=V.coalescer(cb=>pending.push(cb),()=>calls++);for(let i=0;i<200;i++)f();A.equal(pending.length,1);pending.pop()();A.equal(calls,1);f();pending.pop()();A.equal(calls,2);""",'viewport_core.js')
    def test_shared_scene_geometry(self):
        self.node("""const A=require('node:assert/strict'),V=require(process.argv[1]),C=require(process.argv[2]);const m={file:'a',parts:[{name:'part',v:[[0,0,0],[2,0,0],[1,1,0]],f:[[0,1,2]],pbr:{rough:.4},color:'#ffffff'},{name:'hidden',v:[[30,30,30]],f:[]}]};const s=V.scene(m,{part:{scale:2,dx:1,dy:3,dz:2}},{'a:hidden':true},'part'); A.equal(s.parts.length,1);A.equal(s.parts[0].selected,true);A.deepEqual(s.parts[0].v[0],[0,5/3,3]);A.deepEqual(m.parts[0].v[0],[0,0,0]);const b=C.budget(s,'low');A.deepEqual(b.positions.slice(0,3),s.parts[0].v[0]);A.equal(b.groups[0].pbr.rough,.4);A(b.groups[0].selected);A(V.bounds(s.parts).center.every((x,i)=>Math.abs(x-[2,8/3,3][i])<1e-12));const t=performance.now();for(let i=0;i<2000;i++)V.orbit(V.home(),i,i);console.log('2000 camera updates', (performance.now()-t).toFixed(2),'ms');""",'viewport_core.js','production_core.js')
    def test_contact_candidates(self):
        self.node("""const A=require('node:assert/strict'),S=require(process.argv[1]);const c=S.demo();A.throws(()=>S.detectContacts(c),/calibrated/);c.groundY=.12;for(let i=0;i<c.frames.length;i++){let f=c.frames[i];f.joints.leftAnkle.p=[-.13,.12,0];f.joints.rightAnkle.p=[.13,.35,0];}c.frames[5].contacts.leftAnkle=false;const r=S.detectContacts(c);A.equal(r.added,44);A.equal(r.runs.length,2);A.equal(r.clip.frames[5].contacts.leftAnkle,false);A.equal(c.frames[0].contacts.leftAnkle,undefined);A(!r.clip.frames.some(x=>x.contacts.rightAnkle===true));const repaired=S.repair(r.clip,{lockContacts:true,align:false,outlier:false,maxGap:0});A.equal(repaired.clip.frames[5].contacts.leftAnkle,false);const a=S.validate({...c,space:'estimated-3d'});A.throws(()=>S.detectContacts(a),/calibrated/);""",'skeleton_core.js')
    def test_bind_basis(self):
        from studio_retarget import convert_rotation,qmul,qinv,qrotate,bind_rest
        q=np.array([0,0,math.sqrt(.5),math.sqrt(.5)])
        y=np.array([0,math.sqrt(.5),0,math.sqrt(.5)])
        ident=np.array([0,0,0,1.])
        target=convert_rotation(q,ident,ident,y,y)
        self.assertTrue(np.allclose(qrotate(qmul(target,qinv(y)),[0,1,0]),[-1,0,0],atol=1e-7))
        j={'nodes':[{'rotation':y.tolist()},{'translation':[0,2,0]}]}
        local,world=bind_rest(j,{1:0},[0,1])
        self.assertTrue(np.allclose(world[1][0],[0,2,0]))
    def test_material_map_extraction(self):
        import base64,io
        from PIL import Image
        from gdk_studio import _preview_base_color
        from types import SimpleNamespace
        b=io.BytesIO();Image.new('RGBA',(8,8),(0,125,240,255)).save(b,format='PNG');raw=b.getvalue()
        j={'materials':[{'pbrMetallicRoughness':{'metallicRoughnessTexture':{'index':0}},'occlusionTexture':{'index':1},'normalTexture':{'index':2}}],'textures':[{'source':i} for i in range(4)],'images':[{'bufferView':i,'mimeType':'image/png'} for i in range(4)],'bufferViews':[{'byteOffset':i*len(raw),'byteLength':len(raw)} for i in range(4)]}
        maps=_preview_base_color(SimpleNamespace(j=j,bin=raw*4));self.assertEqual(set(maps),{'0','1','2'})
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(maps['0'].split(',')[1]))).getpixel((0,0)),(0,125,240,255))
    def test_motion_exposure_robustness(self):
        import motion_extract as m
        rng=np.random.default_rng(42)
        a=rng.integers(30,150,(100,120),dtype=np.uint8)
        b=np.roll(a,(3,5),axis=(0,1))+70
        self.assertEqual(m.match_point_robust(a,b,50,50)[:2],(55,53))
        self.assertEqual(m.match_point_robust(b,a,55,53)[:2],(50,50))
        self.assertIsNone(m.match_point_robust(a,np.zeros_like(a),50,50))
        stripes=np.tile(np.array([30,80,140,80],np.uint8),3000).reshape(100,120)
        self.assertIsNone(m.match_point_robust(stripes,stripes,50,50))
        self.assertIsNone(m.motion_center(a,m.exposure_normalized(a,a+70)))
    def test_native_shader(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('shader_smoke',ROOT/'tools/studio_ui/shader_smoke.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result=module.check()
        if result['status']=='SKIPPED': self.skipTest(result['reason'])
        self.assertEqual(result['status'],'PASS')
        self.assertGreaterEqual(len(result['variants']),1)
    def test_rotated_weighted_target(self):
        with tempfile.TemporaryDirectory() as d:
            build_rotated_fixture(Path(d))

def build_rotated_fixture(d):
    import base64
    from studio_retarget import bind,PREFIX
    from studio_delivery import glb_pack,digest
    import glb
    d.mkdir(parents=True,exist_ok=True)
    def fixture(nodes):return {'asset':{'version':'2.0'},'nodes':nodes,'scenes':[{'nodes':[0]}],'scene':0,'buffers':[{}],'bufferViews':[],'accessors':[]},bytearray()
    def add(j,b,values,typ,component=5126,limits=False):
        a=np.array(values,dtype={5126:'<f4',5123:'<u2'}[component]);b.extend(b'\0'*(-len(b)%4));off=len(b);raw=a.tobytes();b.extend(raw)
        j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
        x={'bufferView':len(j['bufferViews'])-1,'componentType':component,'count':len(a),'type':typ}
        if limits:x.update(min=np.atleast_1d(a.min(axis=0)).tolist(),max=np.atleast_1d(a.max(axis=0)).tolist())
        j['accessors'].append(x);return len(j['accessors'])-1
    def finish(j,b):j['buffers'][0].update(byteLength=len(b),uri=PREFIX+base64.b64encode(b).decode())
    s,b=fixture([{'name':'pelvis','children':[1]},{'name':'arm','translation':[0,1,0]}])
    t=add(s,b,[0,1],'SCALAR',limits=True);q=add(s,b,[[0,0,0,1],[0,0,2**-.5,2**-.5]],'VEC4')
    s['animations']=[{'name':'bend','samplers':[{'input':t,'output':q}],'channels':[{'sampler':0,'target':{'node':1,'path':'rotation'}}]}];finish(s,b)
    # Target child local frame is rotated 90 degrees around its long axis.
    y=[0,2**-.5,0,2**-.5]
    j,b=fixture([{'name':'hips','children':[1]},{'name':'upper','translation':[0,2,0],'rotation':y},{'name':'mesh','mesh':0,'skin':0}]);j['scenes'][0]['nodes'].append(2)
    p=add(j,b,[[0,3,0],[.2,3,0],[0,3,.2]],'VEC3',limits=True);ind=add(j,b,[0,1,2],'SCALAR',5123)
    jo=add(j,b,[[1,0,0,0]]*3,'VEC4',5123);w=add(j,b,[[1,0,0,0]]*3,'VEC4')
    mat=glb.Glb.mat([0,2,0],y,[1,1,1]);ib=add(j,b,[np.eye(4).T.flatten(),np.linalg.inv(mat).T.flatten()],'MAT4')
    j['skins']=[{'joints':[0,1],'inverseBindMatrices':ib}];j['meshes']=[{'primitives':[{'attributes':{'POSITION':p,'JOINTS_0':jo,'WEIGHTS_0':w},'indices':ind}]}];finish(j,b)
    src=d/'source.gltf';tar=d/'target.glb';out=d/'retarget.glb';src.write_text(json.dumps(s));tar.write_bytes(glb_pack(j));before=digest(tar)
    try:bind(src,tar,{'pelvis':'hips','arm':'upper'},d/'strict.glb')
    except ValueError:pass
    else:raise AssertionError('strict path accepted noncanonical rest axes')
    ev=bind(src,tar,{'pelvis':'hips','arm':'upper'},out,allow_rest_axes=True)
    assert ev['rest_axis_conversion'] and digest(tar)==before
    g=glb.Glb(out);_,poses=g.clip('GDK_bend',fps=1)
    assert np.allclose(g.skin('mesh',poses[0])[0],[0,3,0],atol=1e-5)
    actual=g.skin('mesh',poses[-1])[0];assert np.allclose(actual,[-1,2,0],atol=1e-5),actual
    return out
