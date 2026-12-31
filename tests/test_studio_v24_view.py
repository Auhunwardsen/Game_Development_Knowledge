"""Animation viewport candidate: deterministic projection, measured-data integrity and mesh budget."""
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1] / "tools" / "studio_ui"


class AnimationViewportTests(unittest.TestCase):
    def run_node(self, body):
        code = (
            "const assert=require('node:assert/strict');"
            "const A=require('./animation_view_core.js'),V=require('./viewport_core.js');\n"
            + body
        )
        result = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_measured_plane_depth_and_input_unchanged(self):
        self.run_node("""
const c={ground:0,report:{motion_style:'action'},frames:[{source:[1,2,7],parts:{arm:[[1,2,8],[2,3,9],.3]},feet:{l:{at:[1,0,4],planted:true}},target:[5,1,6],projectile:{pos:[3,4,2],radius:.5},aoe:{center:[2,1,8],visual_radius:1,active:true,hitbox_radius:.4}}]};
const before=JSON.stringify(c),p=A.pose(c,0);
assert.deepEqual(p.source,[1,2,0]);assert.deepEqual(p.parts[0].a,[1,2,0]);assert.deepEqual(p.parts[0].b,[2,3,0]);assert.deepEqual(p.feet[0].at,[1,0,0]);assert.deepEqual(p.projectile.at,[3,4,0]);assert.deepEqual(p.target.at,[5,1,0]);assert.deepEqual(p.aoe.at,[2,1,0]);
assert.equal(A.pose(c,0,{arm:false,projectile:false,aoe:false,feet:false}).parts.length,0);
assert.equal(A.pose(c,0,{projectile:false}).projectile,null);
const b=A.traceBounds(c);assert.equal(b.lo[2],0);assert.equal(b.hi[2],0);assert.ok(b.hi[0]>=5);
assert.equal(JSON.stringify(c),before);assert.equal(A.delta(c,0),null);
""")

    def test_orbit_fit_all_in_portrait_and_landscape(self):
        self.run_node("""
const c={ground:0,frames:[{source:[-2,1],parts:{a:[[-2,0],[-1,3],.3]}},{source:[5,2],parts:{a:[[4,0],[5,2],.5]}}]};
const b=A.traceBounds(c);
for(const [w,h] of [[1280,720],[360,800],[800,800]]){
 for(const preset of ['iso','front','back','right','left','top']){
  const P=A.projector(b,V.preset(V.home(),preset),w,h);
  for(const x of [b.lo[0],b.hi[0]])for(const y of [b.lo[1],b.hi[1]])for(const z of [b.lo[2],b.hi[2]]){
   const p=P.at([x,y,z]);assert.ok(p.every(Number.isFinite));assert.ok(p[0]>=0&&p[0]<=w&&p[1]>=0&&p[1]<=h,JSON.stringify({preset,w,h,p}));
  }
 }
}
const P=A.projector(b,V.home(),800,600),p=P.at(b.center),zoom=A.projector(b,V.zoom(V.home(),2),800,600),q=P.at(b.hi),r=zoom.at(b.hi);
assert.ok(Math.abs((r[0]-p[0])-2*(q[0]-p[0]))<1e-8);
const pan=A.projector(b,V.pan(V.home(),40,20,800,600),800,600).at(b.center);assert.ok(Math.abs(pan[0]-(p[0]+40))<1e-8&&Math.abs(pan[1]-(p[1]+20))<1e-8&&pan[2]===p[2]);
""")

    def test_explicit_prop_translation_preserves_mesh_depth(self):
        self.run_node("""
const c={ground:0,report:{motion_style:'prop_translation'},frames:[{object:[3,2,900]},{object:[7,3,-900]}]};
const model={parts:[{v:[[0,0,-1],[0,1,1],[1,0,1]],f:[[0,1,2]],color:'#abcdef'}]};
assert.deepEqual(A.delta(c,0),[0,0,0]);assert.deepEqual(A.delta(c,1),[4,1,0]);assert.deepEqual(A.delta(c,999),[4,1,0]);
const b=A.traceBounds(c,model);assert.ok(b.lo[2]<=-1&&b.hi[2]>=1);assert.ok(b.hi[0]>=7);
const P=A.projector(b,V.home(),800,600),tris=A.meshTriangles(model,A.delta(c,1),P,1);
assert.equal(tris.length,1);assert.deepEqual(tris[0].p[0],P.at([4,1,-1]));assert.deepEqual(tris[0].p[1],P.at([4,2,1]));
const bad={report:{motion_style:'other'},frames:c.frames};assert.equal(A.delta(bad,1),null);assert.equal(A.traceBounds(bad,model).hi[2],0);
""")

    def test_empty_malformed_and_budgeted_mesh(self):
        self.run_node("""
assert.equal(A.point([1,NaN]),null);assert.equal(A.pose({},0),null);assert.equal(A.clampedFrame({frames:[]},-1),0);assert.ok(A.traceBounds({}).span>0);
const c={report:{motion_style:'prop_translation'},frames:[{object:[0,0]},{object:[NaN,0]}]};assert.equal(A.delta(c,1),null);
const model={parts:[{v:[[0,0,0],[1,0,0],[0,1,0]],f:Array(1000).fill([0,1,2]).concat([[0,1,9]])}]};
const b={center:[0,0,0],span:2},P=A.projector(b,V.home(),800,600),tris=A.meshTriangles(model,[0,0,0],P,50);
assert.ok(tris.length>0&&tris.length<=50);
assert.equal(A.meshTriangles(model,null,P,50).length,0);
const m={file:'crate.glb',parts:[{v:[[0,0,0]],f:[[0,0,0]]}]},clip={file:'slide.json',report:{motion_style:'prop_translation'}};
assert.equal(A.pairedIndex(clip,[m],{clip:'slide.json',model:'crate.glb'}),0);assert.equal(A.pairedIndex(clip,[m],{clip:'other.json',model:'crate.glb'}),-1);assert.equal(A.pairedIndex(clip,[m,m],{clip:'slide.json',model:'crate.glb'}),-1);assert.equal(A.pairedIndex({...clip,report:{motion_style:'skeletal'}},[m],{clip:'slide.json',model:'crate.glb'}),-1);
assert.equal(A.meshTriangles({parts:[{v:[[0,0,0]],f:[[0,0,999]]}]},[0,0,0],P).length,0);
""")

    def test_mock_dom_pair_controls_and_coalesced_render(self):
        self.run_node("""
const fs=require('node:fs'),vm=require('node:vm');
const nodes=new Map(),events=new Map(),queue=[];
let strokes=0,fills=0;
const ctx=new Proxy({createLinearGradient(){return {addColorStop(){}}},stroke(){strokes++},fill(){fills++}},{get:(o,p)=>p in o?o[p]:(()=>{})});
function el(id){
 if(nodes.has(id))return nodes.get(id);
 const n={id,value:'',checked:true,hidden:false,disabled:false,textContent:'',style:{},width:800,height:600,clientWidth:800,clientHeight:600,
  handlers:new Map(),options:[],classList:{contains:()=>true},
  getBoundingClientRect:()=>({width:800,height:600}),getContext:()=>ctx,setAttribute(k,v){this[k]=v;},
  addEventListener(k,f){this.handlers.set(k,f)},replaceChildren(){this.options=[]},add(o){this.options.push(o)},focus(){},setPointerCapture(){}};
 nodes.set(id,n);return n;
}
const document={getElementById:el,addEventListener(k,f){events.set(k,f)}};
const clip={file:'slide.json',ground:0,report:{motion_style:'prop_translation',fps:24},frames:[{object:[0,1],parts:{crate:[[0,.2],[0,1],.2]}},{object:[2,1],parts:{crate:[[2,.2],[2,1],.2]}}]},
model={file:'crate.glb',parts:[{v:[[0,0,-1],[1,0,1],[0,1,0]],f:[[0,1,2]]}]};
const sandbox=vm.createContext({GDKViewport:V,GDKAnimationView:A,STUDIO:{models:[model],clips:[clip],animation_preview_pair:{clip:'slide.json',model:'crate.glb'}},
 curClipIdx:0,animFrame:0,layerVis:{crate:true},document,window:{devicePixelRatio:1,addEventListener(){}},Option:class{constructor(text,value){this.text=text;this.value=value;}},
 requestAnimationFrame:f=>queue.push(f)});
vm.runInContext(fs.readFileSync('./animation_view_ui.js','utf8')+';globalThis.api=GDKAnimationViewUI;',sandbox);
const api=sandbox.api;
assert.equal(api.getState().model,true);assert.equal(api.getState().mode,'orbit');assert.equal(el('animCanvas').hidden,true);assert.equal(el('animOrbitCanvas').hidden,false);
events.get('gdk-anim-frame')({detail:{clip,frame:1,layers:{crate:true},onion:true}});
assert.equal(api.getState().frame,1);assert.equal(queue.length,1);queue.shift()();
assert.ok(strokes>0&&fills>0);assert.match(el('animViewStatus').textContent,/depth and deformation not measured/);
el('animViewZoomIn').handlers.get('click')({});assert.ok(api.getState().camera.zoom>1);
el('animViewFit').handlers.get('click')({});assert.equal(api.getState().camera.zoom,1);
el('animViewPlanar').handlers.get('click')({});assert.equal(el('animCanvas').hidden,false);assert.equal(el('animViewZoomIn').disabled,true);assert.equal(el('animGrid').disabled,false);
el('animViewOrbit').handlers.get('click')({});assert.equal(el('animCanvas').hidden,true);
el('animViewModel').value='';el('animViewModel').handlers.get('change')({});assert.equal(api.getState().model,false);
""")
