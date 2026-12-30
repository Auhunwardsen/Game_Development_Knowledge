import io
import json
import subprocess
import sys
import struct
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import gdk_studio as studio

class V21(unittest.TestCase):
    def test_media_pack(self):
        js=str(ROOT/'tools/studio_ui/media_pack.js')
        code=r"""
const assert=require('node:assert/strict'), P=require(process.argv[1]);
(async()=>{
const r={file:new File([new Uint8Array([1,2,3,4])],'test.wav',{type:'audio/wav',lastModified:123}),registryId:'abc',source:'local',license:'user-owned'};
const p=await P.pack([r],{example:1});const oo=await P.unpack(p);
assert.equal(oo.records[0].file.name,'test.wav');assert.equal(oo.records[0].file.lastModified,123);
assert.deepEqual(new Uint8Array(await oo.records[0].file.arrayBuffer()),new Uint8Array([1,2,3,4]));
assert.equal(oo.records[0].license,'user-owned');assert.equal(oo.workspace.example,1);
await assert.rejects(()=>P.unpack(new Blob([p.slice(0,p.size-1),new Uint8Array([0])])),/SHA-256/);
await assert.rejects(()=>P.unpack(p.slice(0,p.size-1)),/Incomplete/);
await assert.rejects(()=>P.unpack(new Blob([p,new Uint8Array([0])])),/trailing/);
await assert.rejects(()=>P.pack([r,r]),/duplicate/);
await assert.rejects(()=>P.pack([{...r,file:new File(['x'],'../x.wav')}]),/Invalid/);
await assert.rejects(()=>P.pack([{...r,file:new File([],'empty.wav')}]),/Invalid/);
await assert.rejects(()=>P.pack([r],{s:'x'.repeat(525000)}),/512 KiB/);
await assert.rejects(()=>P.unpack(new Blob(['bad'])),/size/);
assert.equal((await P.unpack(await P.pack([]))).records.length,0);
const large={...r,file:new File([new Uint8Array(8*1024*1024)],'large.wav')};const t=performance.now();const lp=await P.pack([large]);await P.unpack(lp);console.log('8 MiB pack+verify: '+(performance.now()-t).toFixed(1)+' ms');
})().catch(e=>{console.error(e);process.exit(1)});
"""
        result=subprocess.run(['node','-e',code,js],check=True,text=True,capture_output=True)
        print(result.stdout.strip())
    def test_texture_extraction(self):
        class G: pass
        g=G()
        b=io.BytesIO();Image.new('RGB',(1024,256),(100,60,20)).save(b,format='PNG')
        g.bin=b.getvalue()
        g.j={'textures':[{'source':0},{'source':1},{'source':2}], 'images':[{'bufferView':0,'mimeType':'image/png'},{'uri':'https://example.invalid/no.png'},{'bufferView':1,'mimeType':'image/png'}], 'bufferViews':[{'byteLength':len(g.bin)},{'byteOffset':len(g.bin),'byteLength':100}]}
        t=studio._preview_base_color(g)
        self.assertEqual(set(t),{'0'})
        import base64
        im=Image.open(io.BytesIO(base64.b64decode(t['0'].split(',')[1])))
        self.assertEqual(im.size,(512,128))
        self.assertEqual(studio._preview_base_color(g,0),{})
    def test_uv_geometry(self):
        js=str(ROOT/'tools/studio_ui/production_core.js')
        code="""const A=require('node:assert/strict'),C=require(process.argv[1]);let b=C.budget({parts:[{v:[[0,0,0],[1,0,0],[0,1,0]],f:[[0,1,2]],uv:[[0,0],[1,0],[0,1]],texture:'0'}]},'low');A.deepEqual(b.uvs,[0,0,1,0,0,1]);A.deepEqual(b.groups,[{first:0,count:3,texture:'0'}]);A.equal(b.positions.length,9);"""
        subprocess.run(['node','-e',code,js],check=True)

    def test_skin_retarget_deforms_weighted_mesh(self):
        import base64
        import numpy as np
        from studio_delivery import glb_pack, glb_unpack, digest
        from studio_retarget import bind, PREFIX
        import glb
        def fixture(nodes):
            return {'asset':{'version':'2.0'},'nodes':nodes,'scenes':[{'nodes':[0]}],'scene':0,'buffers':[{}],'bufferViews':[],'accessors':[]},bytearray()
        def add(j,b,values,typ,component=5126):
            dtype={5126:'<f4',5123:'<u2'}[component]
            a=np.array(values,dtype=dtype);b.extend(b'\0'*(-len(b)%4));off=len(b);raw=a.tobytes();b.extend(raw)
            j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
            j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':component,'count':len(a),'type':typ})
            return len(j['accessors'])-1
        def finish(j,b):
            j['buffers'][0].update(byteLength=len(b),uri=PREFIX+base64.b64encode(b).decode())
        s,b=fixture([{'name':'pelvis','children':[1]},{'name':'arm','translation':[0,1,0]}])
        t=add(s,b,[0,1],'SCALAR');q=add(s,b,[[0,0,0,1],[0,0,2**-.5,2**-.5]],'VEC4')
        s['animations']=[{'name':'bend','samplers':[{'input':t,'output':q}],'channels':[{'sampler':0,'target':{'node':1,'path':'rotation'}}]}];finish(s,b)
        j,b=fixture([{'name':'hips','children':[1]},{'name':'upper','translation':[0,2,0]},{'name':'mesh','mesh':0,'skin':0}]);j['scenes'][0]['nodes'].append(2)
        p=add(j,b,[[0,3,0],[.2,3,0],[0,3,.2]],'VEC3');ind=add(j,b,[0,1,2],'SCALAR',5123)
        jo=add(j,b,[[1,0,0,0]]*3,'VEC4',5123);w=add(j,b,[[1,0,0,0]]*3,'VEC4')
        inv=np.eye(4);inv[1,3]=-2
        ib=add(j,b,[np.eye(4).T.flatten(),inv.T.flatten()],'MAT4')
        j['skins']=[{'joints':[0,1],'inverseBindMatrices':ib}];j['meshes']=[{'primitives':[{'attributes':{'POSITION':p,'JOINTS_0':jo,'WEIGHTS_0':w},'indices':ind}]}];finish(j,b)
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);src=d/'source.gltf';tar=d/'target.glb';out=d/'output.glb';src.write_text(json.dumps(s));tar.write_bytes(glb_pack(j));before=digest(tar)
            ev=bind(src,tar,{'pelvis':'hips','arm':'upper'},out)
            self.assertEqual(ev['channels'],1);self.assertEqual(digest(tar),before)
            g=glb.Glb(out);_,poses=g.clip('GDK_bend',fps=1)
            self.assertTrue(np.allclose(g.skin('mesh',poses[0])[0],[0,3,0],atol=1e-5))
            self.assertTrue(np.allclose(g.skin('mesh',poses[-1])[0],[-1,2,0],atol=1e-5))
            with self.assertRaises(ValueError):bind(src,tar,{'arm':'upper'},d/'bad.glb')
            with self.assertRaises(ValueError):bind(src,tar,{'pelvis':'hips','arm':'upper'},out)
