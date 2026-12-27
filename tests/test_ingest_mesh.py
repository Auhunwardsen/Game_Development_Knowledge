"""Mesh refinery: refusals before anything is opened, then real files with untidy transforms, turned faces, other units, .obj and .fbx. Real runs need Blender's Python and are skipped without it."""
import json,pathlib,struct,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_uv_forensics as U,ingest_mesh as I,make_bake_fidelity as M,material_library as ML,toolbox
from glb import Glb
from make_lookdev import box,write
bpy=unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
WANT=['source','license','author','url'];NOTE=dict(source='Library',license='CC0-1.0',author='A. Person',url='https://example.org/1')
def spec(**k):
 b=M.briefs(1)['bake_panel'];b['geometry'].update(texture_px=256,triangles_max=400);b['ingestion'].update(dict(scale_to_spec=True,origin='ground_center',smooth_shading=True,weighted_normals=True,hard_edge_deg=30,formats=['glb','fbx','obj'],third_party_in_repo=False,bake_px=256,margin_px=2),**k);b['reference_brief']=dict(dimensions_m=dict(length=.6,width=.3,height=.4));return b
class Base(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def crate(s,name='crate.glb',edit=None,mats=('body','hardware')):
  """A box of 60 x 40 x 30 with a lid part on top, in centimeters."""
  a,b=box((0,0,0),(60,30,30),4),box((10,30,5),(50,40,25),2);p=s.d/name;N=lambda v,f:np.zeros_like(v)+[0,1,0]
  write(p,[('Body',[dict(material=0,f=a[1],POSITION=a[0],NORMAL=N(*a[:2]))]),('Lid',[dict(material=1,f=b[1][:,::-1],POSITION=b[0],NORMAL=N(*b[:2]))])],[dict(name=m) for m in mats])
  if edit:M.edit(p,edit)
  return p
class Refusals(Base):
 def test_formats(s):
  for n in('a.blend','a.gltf','a.stl','a'):
   (s.d/n).write_bytes(b'x')
   with s.assertRaises(I.IngestError):I.look(s.d/n,['glb','fbx','obj'])
  with s.assertRaisesRegex(I.IngestError,'scripts'):I.look(s.d/'a.blend',['glb'])
 def test_contents(s):
  T=dict(outside=(lambda j:j.update(images=[dict(uri='../../secret.png')]),'outside itself'),web=(lambda j:j['buffers'][0].update(uri='https://example.org/a.bin'),'outside itself'),rig=(lambda j:j.update(skins=[dict(joints=[0])]),'rigged'),moves=(lambda j:j.update(animations=[dict(channels=[],samplers=[])]),'animated'),huge=(lambda j:[a.update(count=9_000_000) for a in j['accessors']],'points'))
  for k,(f,text) in T.items():
   with s.assertRaisesRegex(I.IngestError,text,msg=k):I.look(s.crate(k+'.glb',f),['glb'])
  (s.d/'bad.glb').write_bytes(b'glTF'+b'\0'*40);(s.d/'text.fbx').write_text('; FBX 7.4.0 project file');(s.d/'none.obj').write_text('# empty')
  for n in('bad.glb','text.fbx','none.obj','missing.glb'):
   with s.assertRaises(I.IngestError):I.look(s.d/n,['glb','fbx','obj'])
 def test_who_made_it(s):
  p=s.crate()
  with s.assertRaisesRegex(I.IngestError,'who made it'):I.note(p,None,False,WANT)
  f=s.d/'n.json';f.write_text(json.dumps(dict(NOTE,license='unknown')))
  with s.assertRaisesRegex(I.IngestError,'lacks license'):I.note(p,f,False,WANT)
  (s.d/'crate.glb.source.json').write_text(json.dumps(NOTE));s.assertEqual(I.note(p,None,False,WANT),dict(NOTE,origin='third_party'))
  with s.assertRaisesRegex(I.IngestError,'stay out of the repository'):I.ingest(p,spec(),root/'exams/golden/new')
  s.assertFalse((root/'exams/golden/new').exists())
  with s.assertRaisesRegex(I.IngestError,'overwritten'):I.ingest(p,spec(),s.d,made_here=True,name='crate')
@bpy
class Real(Base):
 def run_(s,p,S=None,**k):r=I.ingest(p,S or spec(),s.d/'out',made_here=True,**k);return r,Glb(r['files'][-1])
 def parts(s,g):return [(g.j['materials'][p['material']]['name'],g.acc(p['attributes']['POSITION']).astype(float),g.acc(p['attributes']['NORMAL']).astype(float),g.acc(p['indices']).reshape(-1,3).astype(int)) for m in g.j['meshes'] for p in m['primitives']]
 def test_untidy_transforms_units_and_faces(s):
  p=s.crate(edit=lambda j:(j['nodes'][0].update(scale=[-.01,.01,.01],translation=[.6,0,0]),j['nodes'][1].update(scale=[.01]*3)));r,g=s.run_(p);P=s.parts(g);V=np.concatenate([x[1] for x in P]);s.assertTrue(np.allclose(V.min(0),[-.3,0,-.15],atol=1e-5) and np.allclose(V.max(0),[.3,.4,.15],atol=1e-5),(V.min(0),V.max(0)))
  s.assertEqual({x[0] for x in P},{'M_Demo_body','M_Demo_hardware'});s.assertEqual((r['cleaned']['open_shells'],r['materials_not_in_the_spec'],r['transforms_applied']),(0,[],2));s.assertAlmostEqual(r['factor'],1,5)
  for _,v,n,f in P:
   t=v[f];q=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);s.assertGreater((t[:,0]*q).sum(),0);s.assertTrue(np.allclose(np.linalg.norm(n,axis=1),1,atol=1e-3));s.assertGreater((q/np.linalg.norm(q,axis=1,keepdims=True)*n[f[:,0]]).sum(1).min(),.99) # closed, outward, hard edges of a box
 def test_size_from_the_spec_and_origins(s):
  p=s.crate();r,g=s.run_(p);s.assertAlmostEqual(r['factor'],.01,6);r,g=s.run_(p,spec(origin='center'),size_m=1.2);V=np.concatenate([x[1] for x in s.parts(g)]);s.assertTrue(np.allclose(V.max(0),[.6,.4,.3],atol=1e-5))
  r,g=s.run_(p,spec(origin='bottom_corner'));V=np.concatenate([x[1] for x in s.parts(g)]);s.assertTrue(np.allclose(V.min(0),0,atol=1e-6));S=spec();S['reference_brief']['dimensions_m']=dict(length=None,width=None,height=None);r,_=s.run_(p,S);s.assertIn('none was guessed',r['size']);s.assertEqual(r['factor'],1);S['reference_brief']['dimensions_m']=dict(length=.6,width=.3,height=2.);r,_=s.run_(p,S);s.assertIn('lie on its side',str(r['shape_differs_from_the_spec']))
 def test_unknown_materials_are_listed_and_can_be_named(s):
  p=s.crate(mats=('Lack','Schraube'));r,_=s.run_(p);s.assertEqual(sorted(r['materials_not_in_the_spec']),['Lack','Schraube']);r,g=s.run_(p,slots=dict(Lack='body',Schraube='hardware'));s.assertEqual({x[0] for x in s.parts(g)},{'M_Demo_body','M_Demo_hardware'});s.assertEqual(r['materials_not_in_the_spec'],[])
 def test_a_light_mesh_with_padded_uvs(s):
  u,t=np.meshgrid(np.arange(49)/48,np.linspace(.03,.97,25));v=np.stack([np.sin(np.pi*t)*np.sin(2*np.pi*u),-np.cos(np.pi*t),np.sin(np.pi*t)*np.cos(2*np.pi*u)],-1).reshape(-1,3);f=M.sheet(48,24);p=s.d/'ball.glb';write(p,[('B',[dict(material=0,f=f,POSITION=v,NORMAL=v)])],[dict(name='body')]);S=spec();r,g=s.run_(p,S,low='auto');s.assertEqual(len(r['files']),2);s.assertLessEqual(r['light_mesh']['triangles'],400);O={c[0]:c for c in U.measure(r['files'][1],S)[0]};s.assertTrue(O['island_padding'][3],O['island_padding']);s.assertTrue(O['no_partial_overlap'][3],O['no_partial_overlap'])
 def test_obj_without_its_material_file_and_fbx(s):
  v,f,_=box((0,0,0),(60,40,30));p=s.d/'c.obj';p.write_text('mtllib /etc/passwd\n'+''.join('v %g %g %g\n'%tuple(x) for x in v)+'usemtl body\n'+''.join('f %d %d %d\n'%tuple(x+1) for x in f[:6])+'usemtl hardware\n'+''.join('f %d %d %d\n'%tuple(x+1) for x in f[6:]));r,g=s.run_(p);s.assertEqual({x[0] for x in s.parts(g)},{'M_Demo_body','M_Demo_hardware'});V=np.concatenate([x[1] for x in s.parts(g)]);s.assertTrue(np.allclose(np.ptp(V,axis=0),[.6,.4,.3],atol=1e-5))
  t=s.d/'t.py';t.write_text("import sys,json,bpy\nbpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=sys.argv[-2]);bpy.ops.export_scene.fbx(filepath=sys.argv[-1]);print('\\nRESULT=1')\n");ML.in_blender(t,s.crate('x.glb'),s.d/'x.fbx');r,g=s.run_(s.d/'x.fbx');V=np.concatenate([x[1] for x in s.parts(g)]);s.assertTrue(np.allclose(np.ptp(V,axis=0),[.6,.4,.3],atol=1e-4),np.ptp(V,axis=0));s.assertEqual({x[0] for x in s.parts(g)},{'M_Demo_body','M_Demo_hardware'})
if __name__=='__main__':unittest.main()
