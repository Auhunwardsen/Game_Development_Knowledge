"""Mesh ingestion, high-to-low baking, material library, contact sheets, KTX2/meshopt optimization, VRAM and runtime budgets.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_ingest_mesh():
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
    return {'Base': Base, 'Refusals': Refusals, 'Real': Real}

for _cls_name, _cls_obj in _section_ingest_mesh().items():
    _export = {'Base': 'Base', 'Refusals': 'Refusals', 'Real': 'Real'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_bake_high_to_low():
    """Baker: the direction of a real bake on known slopes, exact saving, honest refusals, made-up relief, and the finished file in front of the grader. Real bakes need Blender's Python and are skipped without it."""
    import json,pathlib,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import bake_high_to_low as B,grade_bake_fidelity as G,make_bake_fidelity as M,material_library as ML,toolbox
    from glb import Glb
    from make_lookdev import write
    bpy=unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
    MORE=dict(cage_extrusion_ratio=.02,ray_distance_ratio=.06,bake_samples=8)
    def brief(k,seed=1):b=M.briefs(seed)[k];b['ingestion'].update(MORE);b['ao_distance_fraction']=.12;return b
    class Numbers(unittest.TestCase):
     def test_the_cage_is_closed_at_hard_edges(s):
      from make_lookdev import box
      v,f,_=box((0,0,0),(1,2,3));c=B.cage(v,f,.1);_,i=np.unique(v,axis=0,return_inverse=True)
      for k in range(8):q=c[i.ravel()==k];s.assertLess(np.ptp(q,axis=0).max(),1e-9)
      s.assertTrue(np.allclose(c.min(0),[-.1]*3,atol=1e-6) and np.allclose(c.max(0),[1.1,2.1,3.1],atol=1e-6))
     def test_laying_flat_normals_changes_nothing(s):
      r=np.random.default_rng(1);n=r.normal(size=(8,8,3))*[.2,.2,0]+[0,0,1];n/=np.linalg.norm(n,axis=2,keepdims=True);z=np.zeros_like(n);z[...,2]=1;s.assertTrue(np.allclose(B.lay(n,z),n));s.assertTrue(np.allclose(B.lay(z,n),n));s.assertTrue(np.allclose(np.linalg.norm(B.lay(n,n),axis=2),1))
     def test_a_dome_is_bright_and_a_bowl_dark_in_the_curvature(s):
      y,x=np.mgrid[-1:1:64j,-1:1:64j]
      for k in(1,-1):n=np.dstack([k*.3*x,-k*.3*y,np.ones_like(x)]);s.assertGreater(k*B.curvature(n,np.ones((64,64),bool))[8:-8,8:-8].min(),0)
     def test_a_missing_or_wild_number_is_named(s):
      for S in({},dict(ingestion={}),dict(ingestion=dict(ray_distance_ratio=0)),dict(ingestion=dict(ray_distance_ratio=True))):
       with s.assertRaisesRegex(B.BakeError,'ingestion.ray_distance_ratio'):B.number(S,'ingestion.ray_distance_ratio',1e-5,2)
    @bpy
    class Real(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def plate(s,name,slope=(0,0),size=1.,part=1.,node=None,mats=('M_Demo_body',)):
      """A square facing +Z that rises by slope (degrees along +X and +Y); the picture's top is +Y."""
      u,v=np.array([0,1,1,0.]),np.array([0,0,1,1.]);a,b=np.tan(np.radians(slope));o=(1-size)/2;x,y=(o+u*size)*part,o+v*size;n=np.array([-a,-b,1]);n/=np.linalg.norm(n);p=s.d/name
      write(p,[('SM_P',[dict(material=0,f=np.array([[0,1,2],[0,2,3]]),POSITION=np.c_[x,y,a*(x-.5)+b*(y-.5)],NORMAL=np.tile(n,(4,1)),TEXCOORD_0=np.c_[.1+.8*u,.9-.8*v])])],[dict(name=m) for m in mats])
      if node:M.edit(p,lambda j:j['nodes'][0].update(node))
      return p,n
     def spec(s,**k):b=brief('bake_relief');b['ingestion'].update(bake_px=64,margin_px=2,cage_extrusion_ratio=.15,ray_distance_ratio=.4,**k);return b
     def test_normals_of_known_slopes(s):
      low,_=s.plate('low.glb')
      for slope in((0,10),(15,0),(-8,-12)):
       high,n=s.plate('high.glb',slope,1.2);r=B.bake(low,high,s.spec(),s.d/'out',quick=True);a=np.asarray(Image.open(r['pictures']['N'])).astype(float);s.assertLessEqual(abs(a[8:56,8:56]-(n+1)*127.5).max(),1,(slope,a[32,32]));s.assertEqual(set(r['largest_saving_difference'].values()),{0})
      s.assertGreater(a[32,32,1],128) # this one falls toward +Y, so the normal leans up: green is bright
     def test_transforms_are_applied_first(s):
      low,_=s.plate('low.glb');high,n=s.plate('high.glb',(0,10),.6,node=dict(scale=[2,2,2],translation=[-.5,-.5,0]));r=B.bake(low,high,s.spec(),s.d/'out',quick=True);s.assertEqual(r['applied_transforms_high'],['SM_P']);a=np.asarray(Image.open(r['pictures']['N'])).astype(float);s.assertLessEqual(abs(a[32,32]-(n+1)*127.5).max(),1)
     def test_rays_that_miss_stop_the_bake(s):
      low,_=s.plate('low.glb');high,_=s.plate('high.glb',(0,3),1.2,.8)
      with s.assertRaisesRegex(B.BakeError,'missed by the rays'):B.bake(low,high,s.spec(),s.d/'out',quick=True)
     def test_refusals(s):
      low,_=s.plate('low.glb');high,_=s.plate('high.glb',(0,3),1.2);far,_=s.plate('far.glb',node=dict(translation=[3,0,0]));other,_=s.plate('other.glb',mats=('Paint',));flat,_=s.plate('flat.glb',node=dict(scale=[1,0,1]));cage=s.d/'cage.glb'
      write(cage,[('C',[dict(material=0,f=np.array([[0,1,2]]),POSITION=np.eye(3),NORMAL=np.eye(3))])],[dict(name='x')]);T=[(low,far,{},'do not lie on each other'),(other,high,{},'not in the spec'),(low,flat,{},'scale of zero'),(low,high,dict(cage_file=cage),'the same points'),(s.d/'x.obj',high,{},'only .glb')];(s.d/'x.obj').write_text('v 0 0 0')
      for a,b,k,text in T:
       with s.assertRaisesRegex(B.BakeError,text):B.bake(a,b,s.spec(),s.d/'out',quick=True,**k)
      with s.assertRaisesRegex(B.BakeError,'no ray would reach'):S=s.spec();S['ingestion']['ray_distance_ratio']=.1;B.bake(low,high,S,s.d/'out',quick=True)
      with s.assertRaisesRegex(B.BakeError,'overwritten'):B.bake(low,high,s.spec(),s.d)
     def test_a_wrong_tag_is_refused_and_a_changed_file_is_noticed(s):
      f=s.d/'t.py';f.write_text(f"""import sys,json
sys.path.insert(0,{str(root/'tools')!r})
import bpy,numpy as np,bake_high_to_low as B
a=np.random.default_rng(1).integers(0,256,(64,64,3)).astype('u1');out=[B.write(a,{str(s.d/'a.png')!r})]
im=bpy.data.images.new('x',64,64,is_data=True);im.colorspace_settings.name='Linear Rec.709'
for f in(lambda:B.store(im,a,{str(s.d/'b.png')!r}),lambda:(setattr(im.colorspace_settings,'name','Non-Color'),B.store(im,a.astype(float),{str(s.d/'c.png')!r}))):
 try:f();out.append('nothing')
 except B.BakeError as e:out.append(str(e))
print('\\nRESULT='+json.dumps(out))""");r=ML.in_blender(f);s.assertEqual(r[0],0);s.assertIn('not Non-Color',r[1]);s.assertIn('differs from the bake',r[2]);want=np.random.default_rng(1).integers(0,256,(64,64,3));s.assertTrue(np.array_equal(np.asarray(Image.open(s.d/'a.png')),want)) # read by another program
     def test_a_panel_baked_from_its_dense_mesh_passes_the_grader(s):
      b=brief('bake_panel',3);p=s.d/'SM_P.glb';M.baked(p,b,np.random.default_rng(1),'flat_normal_map');s.assertIn('normal_relief',[c[0] for c in G.grade(p,b) if not c[3]]);high=s.d/'SM_P_high.glb';r=B.bake(p,high,b,s.d/'out',quick=True);O,_=G.measure(r['file'],b,high);s.assertEqual([c for c in O if not c[3]],[]);s.assertEqual(r['rays'],'slot to slot');s.assertEqual(Glb(r['file']).j['asset']['extras']['bake']['normal_source'],'high_poly');s.assertEqual(sorted(r['detail_maps']),['body','hardware'])
     def test_made_up_relief_is_called_that(s):
      b=brief('bake_relief',2);p=s.d/'SM_R.glb';M.baked(p,b,np.random.default_rng(1),'flat_normal_map');r=B.bake(p,None,b,s.d/'out',quick=True);s.assertIn('NO detail was transferred',r['normal_source']);e=Glb(r['file']).j['asset']['extras'];s.assertEqual((e['bake']['normal_source'],e['bake']['transferred_detail']),('made_up_relief',False));O={c[0]:c for c in G.grade(r['file'],b)};s.assertEqual([c for c in O.values() if not c[3]],[]);s.assertIn('height picture',str(O['normal_green_up'][1]))
    return {'Numbers': Numbers, 'Real': Real}

for _cls_name, _cls_obj in _section_bake_high_to_low().items():
    _export = {'Numbers': 'Numbers', 'Real': 'BakeHighToLow_Real'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_material_library():
    """Material library: input checks, sizes in meters and packing everywhere; small bakes when Blender is there."""
    import copy,pathlib,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('tools','exams','lab/lookdev')]
    import material_library as L,grade_lookdev as G,make_lookdev as M,proof,resolve_spec as S,toolbox
    PRESET=dict(painted='painted_military',metal='tactical_metal',polymer='tactical_polymer',tire='rubber_tire',glass='reflective_glass',toy='toy_plastic')
    def spec(body='painted',fuse='metal',**k):return dict(material_mode='single_asset_orm',ao_distance_fraction=.12,geometry=M.briefs(1)['lookdev_orm']['geometry'],slots={n:dict(M.slot(c,'M_'+n),preset=PRESET[c],wear=.5,grime=.3,seed=1,tint_srgb=None,**k) for n,c in(('body',body),('fuse',fuse))})
    class Offline(unittest.TestCase):
     def test_presets(s):s.assertEqual(set(L.PRESETS),{'tactical_metal','tactical_polymer','painted_military','rubber_tire','reflective_glass','toy_plastic','stylized_matte'})
     def test_wrong_specs_are_named(s):
      for f in (lambda x:x.update(material_mode='master_material_blend'),lambda x:x['slots']['body'].update(preset='chrome'),lambda x:x['slots']['body'].update(preset=None),lambda x:x['slots']['body'].update(wear=1.5),lambda x:x['slots']['body'].update(material_name='M_fuse')):
       x=spec();f(x)
       with s.assertRaises(L.LookError):L.check(x)
     def test_unity_mask_map_and_png(s):
      o=np.random.default_rng(1).integers(0,256,(32,32,3)).astype('u1');m=L.mask_map(o)
      for i,w in enumerate((o[...,2],o[...,0],np.full((32,32),128),255-o[...,1])):s.assertTrue((m[...,i]==w).all())
      with tempfile.TemporaryDirectory() as d:
       for a in (o,m):L.png(pathlib.Path(d)/'a.png',a);s.assertTrue((np.asarray(Image.open(pathlib.Path(d)/'a.png'))==a).all())
     def test_every_golden_face_finds_its_slot(s):
      for k,(n,*_) in proof.JOBS.items():
       g=L.Glb(proof.GOLD/f'{n}.glb');T={v[0]:{} for v in proof.STYLE[k].values()};R=proof.places(n,k)
       for _,p in L.drawn(g):q,_=L.assign(g,p,dict(slots=T),R);s.assertEqual(len(set(q)),len(T))
       with s.assertRaises(L.LookError):L.assign(g,L.drawn(g)[0][1],dict(slots=T),R[:1])
     def test_class_defaults_equal_the_ontology(s):
      n=0
      for q in(dict(asset='tactical_truck',genre='tactical_fps'),dict(asset='tactical_truck',genre='tactical_fps',reality='toy'),dict(asset='rifle',genre='tactical_fps'),dict(asset='temple_wall',genre='tactical_fps'),dict(asset='old_crate',genre='tactical_fps'),dict(asset='knight',genre='stylized_rpg'),dict(asset='frag_grenade',genre='tactical_fps')):
       p=S.plain(S.resolve(q));a,_,x=L.fabrication(p);b,least,y=L.fabrication({k:v for k,v in p.items() if k!='reality_alignment'});s.assertIn('reality_alignment of',x);s.assertIn('class defaults for a real object',y);s.assertEqual(least,p['reality_alignment']['fabrication']['breakup_min_texels'])
       for k in a:
        if p['reality_alignment']['fabrication']['slots'][k]['archetype']!='cast_iron':n+=1;s.assertEqual({f:a[k][f] for f in L.FIELDS},b[k],(q,k)) # casting is known from the part name, never from the class
      s.assertGreaterEqual(n,15)
     def test_layers_are_meters_not_a_share_of_the_model(s):
      d=L.fabrication(S.plain(S.resolve(proof.request('truck'))))[0]['hull']
      for size,dens,want in((4.85,162,['smudge','patch']),(4.85,81,['smudge','patch']),(4.85,3000,['smudge','patch','scuff','chip']),(.1,4500,['scuff','chip'])):
       keep,drop=L.split(d,dens,size,4);s.assertEqual(list(keep),want);s.assertEqual(len(keep)+len(drop),5);s.assertTrue(all(keep[k]==d[f'breakup_{k}_m'] for k in keep) and all(x['why'] for x in drop))
      s.assertIsNone(L.edge_width(dict(bevel_mm=[5,15]),162,4));s.assertEqual(L.edge_width(dict(bevel_mm=[5,15]),500,4),.01);s.assertAlmostEqual(L.depth(d,'patch',.06),.00021);s.assertAlmostEqual(L.depth(dict(d,cast=True),'grain',.001),.000012)
     def test_broken_fabrication_is_named(s):
      p=S.plain(S.resolve(proof.request('truck')))
      for f in(lambda F:F['slots'].pop('hull'),lambda F:F['slots']['hull'].pop('breakup_patch_m'),lambda F:F['slots']['hull'].update(wear_top=3),lambda F:F['slots']['hull'].update(breakup_patch_m='6 cm'),lambda F:F.update(up_axis='+Z')):
       q=copy.deepcopy(p);f(q['reality_alignment']['fabrication'])
       with s.assertRaises(L.LookError):L.check(q)
      p['reality_alignment']['fabrication']['up_axis']=None;s.assertTrue(all(d['wear_bottom']==d['wear_top']==0 for d in L.fabrication(p)[0].values()))
     def test_wheels_with_and_without_names(s):
      a=np.arange(24)*np.pi/12;ring=np.array([(x,.4*np.sin(b),.4*np.cos(b)) for x in(-.13,.13) for b in a]);F=np.array([f for i in range(24) for j in((i+1)%24,) for f in((i,j,i+24),(j,j+24,i+24))]);C=np.array([(x,.4,z) for x in(-.8,.8) for z in(-1.4,1.4)]);V=np.concatenate([ring+c for c in C]);T=np.concatenate([F+48*i for i in range(4)])
      for names in(C,np.zeros((0,3))):
       W=L.wheels(V,T,np.ones(len(T),bool),names);s.assertEqual(len(W),4)
       for c,a_,r,w in W:s.assertLess(np.linalg.norm(C-c,axis=1).min(),.01);s.assertGreater(abs(a_[0]),.99);s.assertAlmostEqual(r,.4,2);s.assertAlmostEqual(w,.13,2)
    @unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
    class Bakes(unittest.TestCase):
     def bake(s,x,px=128):
      t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);d=pathlib.Path(t.name);L.retexture(proof.GOLD/'SK_FragGrenade.glb',x,d,px,proof.places('SK_FragGrenade','grenade'),True);return d
     def pic(s,d,k):return np.asarray(Image.open(d/f'T_FragGrenade_{k}.png')).astype(int)
     def rows(s,d,x):return {c:(v,k) for c,v,_,k in G.grade(d/'SK_FragGrenade.glb',x)}
     def test_painted_and_metal(s):
      x=spec(bevel_mm=[1,4]);d=s.bake(x,512);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);s.assertGreater(r['metal_on_or_off'][0]['body'][1],.001);s.assertEqual(proof.kept(proof.GOLD/'SK_FragGrenade.glb',d/'SK_FragGrenade.glb'),[])
      o=s.pic(d,'ORM');s.assertTrue((s.pic(d,'MaskMap')==np.dstack([o[...,2],o[...,0],o[...,0]*0+128,255-o[...,1]])).all());s.assertEqual(set(np.unique(o[...,2])),{0,255})
      g=L.Glb(d/'SK_FragGrenade.glb')
      for m in g.j['materials']:s.assertEqual(m['occlusionTexture']['index'],m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
      for i in g.j['images']:v=g.j['bufferViews'][i['bufferView']];s.assertEqual(g.bin[v['byteOffset']:v['byteOffset']+v['byteLength']],(d/(i['name']+'.png')).read_bytes())
      x=spec();d,e=s.bake(x),s.bake(x);[s.assertEqual((d/f'T_FragGrenade_{k}.png').read_bytes(),(e/f'T_FragGrenade_{k}.png').read_bytes(),k) for k in('BC','ORM','N')] # same seed, same picture
      y=spec();[t.update(seed=2) for t in y['slots'].values()];s.assertGreater(abs(s.pic(s.bake(y),'ORM')[...,1]-s.pic(d,'ORM')[...,1]).mean(),3)
     def test_worn_edges_leave_out_inward_corners(s):
      from scipy.spatial import cKDTree
      x=S.plain(S.resolve(proof.request('grenade')));x['slots']['body'].update(bevel_mm=[2,4],wear=1);d=s.bake(x,512);g=L.Glb(d/'SK_FragGrenade.glb');R=G.Look(d/'SK_FragGrenade.glb');i=next(i for i,m in enumerate(R.mats()) if m['name']==x['slots']['body']['material_name']);q=[r['rect'] for r in proof.places('SK_FragGrenade','grenade') if r['color']==(186,152,48)]
      T=np.concatenate([p['t'] for p in R.prims[i]]);U=np.concatenate([g.acc(p['a']['TEXCOORD_0'])[p['f']] for p in R.prims[i]]);c=U.mean(1);band=np.any([(c[:,0]>=a)&(c[:,0]<=e)&(c[:,1]>=b)&(c[:,1]<=f) for a,b,e,f in q],0);r=np.random.default_rng(1)
      def points(m,n):t,u=T[m],U[m];a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1);k=r.choice(len(t),n,p=a/a.sum());w=r.dirichlet((1,1,1),n)[...,None];return (t[k]*w).sum(1),(u[k]*w).sum(1)
      P,uv=points(~band,60000);near=cKDTree(points(band,60000)[0]).query(P)[0];metal=proof.orm(d,uv)[:,2]>.5;seam=near<.0008;s.assertGreater(seam.sum(),300);s.assertLess(metal[seam].mean(),max(.02,2*metal[~seam].mean())) # a line of bare metal along the band would fill this strip
     def test_dirt_follows_its_direction_and_turned_masks_do_not(s):
      x=spec('polymer','polymer',**{'class':'painted'});x['kind']='prop';H=.04;n='M_body'
      for t in x['slots'].values():t.update(wear=0,grime=.6)
      F=L.fabrication(x)[0];x['reality_alignment']=dict(fabrication=dict(up_axis='+Y',slots={k:dict(v,grime_height_m=H,wear_bottom=.6,wear_top=.6,wear_cavity=.6) for k,v in F.items()}))
      def bake(off=None,turn=None):
       q=copy.deepcopy(x);[t.update({off:0}) for t in q['reality_alignment']['fabrication']['slots'].values() if off];t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);L.retexture(proof.GOLD/'SK_FragGrenade.glb',q,t.name,128,proof.places('SK_FragGrenade','grenade'),True,turn);return pathlib.Path(t.name)
      on=bake();g=on/'SK_FragGrenade.glb'
      for k in proof.WANT:c,_,ok=proof.direction(k,on,bake('wear_'+k),g,n,H);s.assertTrue(ok,(k,c))
      down=bake(turn='upside_down')
      for k in('bottom','top'):c,_,ok=proof.direction(k,down,bake('wear_'+k,'upside_down'),g,n,H);s.assertFalse(ok,(k,c))
      c,_,ok=proof.direction('cavity',bake(turn='inside_out'),bake('wear_cavity','inside_out'),g,n,H);s.assertFalse(ok,c)
     def test_tire_and_hub_have_their_own_roughness(s):
      x=S.plain(S.resolve(proof.request('truck',256)))
      with tempfile.TemporaryDirectory() as d:
       m=L.retexture(proof.GOLD/'SK_TacticalTruck.glb',x,d,256,proof.places('SK_TacticalTruck','truck'),True);s.assertEqual(m['scale']['wheels'],4);s.assertEqual(m['scale']['zones'],dict(tires=['tread','sidewall','shoulder'],trim=['hub']));s.assertIn('worn edges',[q['layer'] for q in m['scale']['detail_handoff']])
       g=L.Glb(pathlib.Path(d)/'SK_TacticalTruck.glb');R=G.Look(pathlib.Path(d)/'SK_TacticalTruck.glb');C=np.array([g.world()[i][:3,3] for i,n in enumerate(g.nodes) if n.get('name','').startswith('wheel')]);q=R.slot(next(i for i,m in enumerate(R.mats()) if m['name'].endswith('tires')));P=q['P'];r=np.linalg.norm(P[:,None,1:]-C[None,:,1:],axis=2).min(1);w=abs(P[:,None,0]-C[None,:,0]).min(1);s.assertGreater(np.median(q['ro'][r>.98*r.max()]),np.median(q['ro'][(r>.3)&(r<.38)&(w>.12)])+.03)
     def test_wear_zero_exposes_no_metal(s):
      x=spec('painted','polymer');[t.update(wear=0,tint_srgb=[60,90,140]) for t in x['slots'].values()];d=s.bake(x);s.assertEqual(s.pic(d,'ORM')[...,2].max(),0);s.assertEqual([c for c,v in s.rows(d,x).items() if not v[1]],[]);c=np.median(s.pic(d,'BC').reshape(-1,3),0);s.assertGreater(c[2],c[0]+30)
     def test_smooth_presets_stay_smooth(s):
      x=spec('toy','glass');d=s.bake(x);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);R=G.measure(d/'SK_FragGrenade.glb',x)[1];s.assertLess(max(float(q['ro'].std()) for q in R.values()),.005)
    return {'Offline': Offline, 'Bakes': Bakes}

for _cls_name, _cls_obj in _section_material_library().items():
    _export = {'Offline': 'Offline', 'Bakes': 'Bakes'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_contact_sheet():
    """Contact sheet: camera rules and wrong units everywhere; one small render of each view when Blender is there."""
    import math,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('tools','exams','lab/lookdev')]
    import contact_sheet as C,proof,resolve_spec as S,toolbox
    GOLD=proof.GOLD;how=lambda w,h,d,**k:C.shot_for((w,h,d),C.rules(**k))
    def block(w,h,d,lift=0):return np.array([(x,y,z+lift) for x in(-w/2,w/2) for y in(-d/2,d/2) for z in(0,h)],float)
    class Offline(unittest.TestCase):
     def test_view_follows_the_real_size(s):
      s.assertFalse(how(.1,.12,.1)['human']);s.assertFalse(how(.9,1.2,.9)['human']);s.assertTrue(how(.9,1.3,.9)['human']);s.assertTrue(how(1,.8,2.6)['human']);s.assertEqual([how(2,h,2)['lens'] for h in(3.9,12)],[50,35]);s.assertTrue(how(.1,.1,.1,view='human')['human']);s.assertFalse(how(9,9,9,view='tabletop')['human']);s.assertTrue(how(.5,2,.5)['close']);s.assertFalse(how(2,2.8,4.8)['close'])
     def test_wrong_units_are_named(s):
      for f,w in((100,'centimeters'),(1000,'millimeters'),(.01,'meters saved as centimeters')):
       with s.assertRaisesRegex(C.SizeError,w):how(2*f,2.4*f,4.85*f,size_m=[1.5,30])
      how(2,2.4,4.85,size_m=[1.5,30])
      with s.assertRaises(C.SizeError):how(2,2,2,view='drone')
     def test_limits_come_from_the_spec(s):
      p=S.resolve(proof.request('toy'));R=C.rules(p);s.assertEqual(R['size_m'],[.01,.6]);b=C.box(GOLD/'SK_TacticalTruck.glb');s.assertTrue(4.5<max(b)<5)
      with s.assertRaises(C.SizeError):C.shot_for(b,R)
      with tempfile.TemporaryDirectory() as d:q=proof.source('toy',d);s.assertAlmostEqual(max(C.box(q)),.15,3);s.assertFalse(C.shot_for(C.box(q),R)['human'])
      s.assertTrue(C.shot_for(b,C.rules(S.resolve(proof.request('truck'))))['human'])
     def test_a_person_stands_at_eye_height_and_sees_it_all(s):
      half=math.atan(18/50)
      for P in(block(2,2.4,4.85),block(1.3,1.3,1.3),block(3,12,3),block(2,2.4,4.85,lift=7),block(20,8,30)):
       c,m=C.stand(P,(.75,-1),1.6,half);s.assertAlmostEqual(c[2]-P[:,2].min(),1.6);s.assertAlmostEqual(np.linalg.det(m),1,6);np.testing.assert_allclose(m.T@m,np.eye(3),atol=1e-9);q=(P-c)@m;s.assertTrue((q[:,2]<0).all());n=abs(q[:,:2]/-q[:,2:]).max()/math.tan(half);s.assertLessEqual(n,.901);s.assertGreater(n,.5)
       up=np.array([m[0,2],m[1,2],0]);h=(-up/np.linalg.norm(up))@m;s.assertLess(abs(h[1]/h[2]),math.tan(half)) # the horizon is in the picture
    @unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
    class Renders(unittest.TestCase):
     def test_both_views(s):
      from PIL import Image
      with tempfile.TemporaryDirectory() as d:
       for n,kind in(('SK_TacticalTruck','human'),('SK_FragGrenade','tabletop')):
        f=pathlib.Path(d)/(n+'.png');r=C.sheet(GOLD/(n+'.glb'),f,64,4);s.assertEqual(r['camera']['kind'],kind);s.assertEqual(Image.open(f).size,(192,168))
        if kind=='human':s.assertAlmostEqual(r['camera']['height_m'],1.6,2)
    return {'Offline': Offline, 'Renders': Renders}

for _cls_name, _cls_obj in _section_contact_sheet().items():
    _export = {'Offline': 'ContactSheet_Offline', 'Renders': 'Renders'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_optimize_asset():
    """The optimizer: a steady plan, fake programs, missing programs, refusals, and an input that is never written."""
    import contextlib,io,json,os,pathlib,sys,tempfile,unittest,warnings
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import make_vram_compression as M,optimize_asset as O,toolbox
    HEAD=f'#!{sys.executable}\nimport sys;sys.path.insert(0,{str(root/"exams")!r})\n'
    KTX=HEAD+'''import make_vram_compression as M,numpy as np
from PIL import Image
a=sys.argv;new=a[1]=='create';src,out=(a[-2],a[-1]) if new else (a[-1],a[-2]);w,h=Image.open(src).size
if '--resize' in a:w,h=map(int,a[a.index('--resize')+1].split('x'))
if '--width' in a:w,h=int(a[a.index('--width')+1]),int(a[a.index('--height')+1])
open(out,'wb').write(M.ktx2(w,h,'UASTC',a[a.index('--assign-tf' if new else '--assign_oetf')+1]=='srgb',np.random.default_rng(len(src))))
'''
    PACK=HEAD+'''import shutil
a=sys.argv;shutil.copy(a[a.index('-i')+1],a[a.index('-o')+1])
'''
    class Optimize(unittest.TestCase):
     def setUp(s):
      s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.have={};p=mock.patch.object(toolbox,'find',s.have.get);p.start();s.addCleanup(p.stop);s.log=[];s.src=s.d/'SM_Crate.glb';s.make()
     def make(s,px=64,**kw):s.b=dict(size=.3,cols=12,rows=8,**kw);M.write(s.src,s.b,[(f'T_{k}',M.png(px,(i,5,9,255)),M.SLOTS[k]) for i,k in enumerate(('BC','N','ORM'))],quant=False,pack=False)
     def fake(s,name,text):
      if os.name=='nt':
       py=s.d/(name+'.py');py.write_text(text,encoding='utf-8');cmd=s.d/(name+'.cmd');cmd.write_text(f'@"{sys.executable}" "{py}" %*\r\n',encoding='utf-8');s.have[name]=str(cmd)
      else:
       p=s.d/name;p.write_text(text,encoding='utf-8');p.chmod(0o755);s.have[name]=str(p)
     def run_it(s,out='out',**k):s.log=[];return O.run(s.src,k.pop('spec',None),s.d/out,say=lambda *a:s.log.append(' '.join(map(str,a))),**k)
     def text(s,*a):
      f=io.StringIO()
      with contextlib.redirect_stdout(f),contextlib.redirect_stderr(f),warnings.catch_warnings():warnings.simplefilter('ignore');c=O.main([str(x) for x in a])
      return c,f.getvalue()
     def test_the_plan_is_steady_and_writes_nothing(s):
      a=s.text(s.src);s.assertEqual(a,s.text(s.src));s.assertEqual(a[0],0);s.assertEqual([p.name for p in s.d.iterdir()],['SM_Crate.glb']);s.assertIn('(estimate)',a[1]);s.assertIn('starting points',a[1])
      for w in('--assign_oetf srgb','--assign_oetf linear','--genmipmap','--generate-mipmap','R8G8B8A8_SRGB','R8G8B8A8_UNORM','gltfpack -i'):s.assertIn(w,a[1])
     def test_pictures_shrink_to_the_limits(s):
      s.make(2048);p=O.plan(s.src);s.assertEqual({tuple(q['to']) for q in p['pictures']},{(1024,1024)});s.assertTrue(all('--resize' in c['toktx'] and '1024x1024' in c['toktx'] for c in p['encode'].values()));q=json.loads(json.dumps(O.DEFAULT));q['optimization'].update(asset_texture_mb_max=3.01);p=O.plan(s.src,q);T={x['role']:x['to'][0] for x in p['pictures']};s.assertEqual(T,dict(color=1024,normal=1024,data=512));s.assertLessEqual(p['sizes']['textures_after_mb_estimate'],3.01);s.make(1000);s.assertEqual(O.plan(s.src)['pictures'][0]['to'],[1024,1024])
     def test_fake_programs_make_the_pictures_right(s):
      for t in('toktx','ktx'):
       s.have.clear();s.fake(t,KTX);s.fake('gltfpack',PACK);h=O.sha(s.src);s.assertEqual(s.run_it('o_'+t),1);r='\n'.join(s.log) # the fake packer packs nothing, and the grader must say so
       for c in('texture_memory','texture_sizes','texture_formats'):s.assertIn('PASS '+c,r)
       for c in('vertex_layout','shipping_extensions'):s.assertIn('FAIL '+c,r)
       s.assertEqual(h,O.sha(s.src));g=O.V.Glb(s.d/('o_'+t)/'SM_Crate.optimized.glb').j;s.assertEqual([i['mimeType'] for i in g['images']],['image/ktx2']*3);s.assertIn(O.V.BASIS,g['extensionsRequired']);a,b=(O.V.Asset(x) for x in(s.src,s.d/('o_'+t)/'SM_Crate.optimized.glb'));s.assertEqual(a.size(),b.size())
     def test_a_missing_program_is_skipped_and_never_a_pass(s):
      s.assertEqual(s.run_it(),2);s.assertIn('SKIPPED (toktx or ktx not available)',s.log[0]);s.assertIn('SKIPPED (gltfpack not available)',s.log[1]);s.assertFalse((s.d/'out/SM_Crate.optimized.glb').exists());s.fake('toktx',KTX);s.assertEqual(s.run_it(),2);s.assertTrue(any('SKIPPED (gltfpack' in x for x in s.log))
     def test_a_program_that_fails_is_a_failure(s):
      s.fake('toktx',HEAD+'sys.exit("no room")');s.fake('gltfpack',PACK);s.assertEqual(s.run_it(),1);s.assertTrue(any('FAIL toktx' in x and 'no room' in x for x in s.log));s.have.clear();s.fake('toktx',KTX);s.fake('gltfpack',HEAD);s.assertEqual(s.run_it('b'),1);s.assertTrue(any('FAIL gltfpack' in x for x in s.log)) # ends well but writes nothing
     def test_the_input_is_never_written(s):
      s.fake('toktx',KTX);s.fake('gltfpack',PACK);o=s.d/'out';o.mkdir();h=O.sha(s.src);dst=o/'SM_Crate.optimized.glb'
      linked=False
      for creator in (lambda:dst.symlink_to(s.src),lambda:os.link(s.src,dst)):
       try:
        creator();linked=True;c,t=s.text(s.src,'--out',o,'--run');s.assertEqual(c,3);s.assertIn('is the input',t);s.assertEqual(h,O.sha(s.src));dst.unlink()
       except OSError as e:
        if getattr(e,'winerror',None) not in (5,1314):raise
      if not linked:
       dst.write_bytes(b'x');real_same=os.path.samefile
       with mock.patch.object(os.path,'samefile',lambda a,b:True if {pathlib.Path(a).resolve(),pathlib.Path(b).resolve()}=={dst.resolve(),s.src.resolve()} else real_same(a,b)):
        c,t=s.text(s.src,'--out',o,'--run');s.assertEqual(c,3);s.assertIn('is the input',t);s.assertEqual(h,O.sha(s.src))
     def test_refusals(s):
      s.assertEqual(s.text(s.src,'--run')[0],3);s.assertEqual(s.text(s.d/'none.glb')[0],3);(s.d/'x.glb').write_bytes(b'glTF');s.assertEqual(s.text(s.d/'x.glb')[0],3);M.write(s.d/'packed.glb',s.b,[]);c,t=s.text(s.d/'packed.glb');s.assertEqual(c,3);s.assertIn('already packed',t)
     def test_flags_follow_the_file_and_the_spec(s):
      f=lambda q=None:O.plan(s.src,q)['geometry'][0];s.assertIn('-kn',f());s.assertNotIn('-kv',f());M.write(s.src,s.b,[('T',M.png(64,(1,1,1,255)),'baseColorTexture')],quant=False,pack=False,apart=4);s.assertIn('-mi',f());s.assertNotIn('-kn',f());s.assertEqual([c[1] for c in O.plan(s.src,way='gltf-transform')['geometry']],['instance','meshopt'])
      q=json.loads(json.dumps(O.DEFAULT));q.update(rendering=dict(lightmap=dict(baked=True)),geometry=dict(triangles_max=100));g=f(q);s.assertIn('-kv',g);s.assertIn('-si',g);t=O.plan(root/'exams/golden/fps_slice/SK_TacticalTruck.glb',dict(O.DEFAULT,geometry=dict(triangles_max=100)));s.assertNotIn('-si',t['geometry'][0]);s.assertIn('-af',t['geometry'][0]);s.assertTrue(any('modeling program' in n for n in t['notes']))
    class Real(unittest.TestCase):
     @unittest.skipUnless(toolbox.find('gltf-transform'),'SKIPPED (gltf-transform not available)')
     def test_real_geometry_packing(s):
      with tempfile.TemporaryDirectory() as d:
       L=[];h=O.sha(p:=root/'exams/golden/fps_slice/SK_FragGrenade.glb')
       with mock.patch.object(toolbox,'find',lambda n,f=toolbox.find:None if n in('toktx','ktx') else f(n)):s.assertEqual(O.run(p,None,d,'gltf-transform',lambda *a:L.append(' '.join(map(str,a)))),2)
       s.assertTrue(any(x.startswith('PASS vertex_layout') for x in L),L);s.assertEqual(h,O.sha(p));s.assertLess((pathlib.Path(d)/'SK_FragGrenade.optimized.glb').stat().st_size,p.stat().st_size)
    return {'Optimize': Optimize, 'Real': Real}

for _cls_name, _cls_obj in _section_optimize_asset().items():
    _export = {'Optimize': 'Optimize', 'Real': 'OptimizeAsset_Real'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_vram_compression():
    """Texture memory grader: good files, every twin, files broken by hand in other ways, specs with holes, other tools' readers, and the golden pack."""
    import copy,json,pathlib,struct,sys,tempfile,unittest,zlib
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_vram_compression as G,make_vram_compression as M,toolbox
    from glb import Glb
    def edit(p,f):
     """Change the JSON of a .glb in place; the binary part stays."""
     b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);f(j);s=json.dumps(j).encode();s+=b' '*(-len(s)%4);r=b[20+n:];p.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(s)+len(r))+struct.pack('<II',len(s),0x4E4F534A)+s+r)
    class Vram(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,**kw):b=M.briefs(seed)[k];b.update(kw);s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,143]),F);return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_memory_agrees_with_the_older_function_and_with_sums_by_hand(s):
      import grade_performance as P
      for f in('BC1','BC3','BC5','BC7','RGBA8'):
       for w,h in((1,1),(4,4),(256,256),(1000,1000),(2048,1500),(4096,16)):
        for m in(True,False):s.assertEqual(P.bytes_on_gpu(w,h,f,m),G.gpu_bytes(w,h,f,None if m else 1),(f,w,h,m))
      s.assertEqual(G.gpu_bytes(4096,4096,'RGBA8',1),4**13);s.assertEqual(G.gpu_bytes(8,8,'ASTC_8x8'),16*4);s.assertEqual(G.gpu_bytes(16,16,'ASTC_6x6',1),9*16);s.assertEqual(G.gpu_bytes(4,4,'ETC2_RGB',1,faces=6,layers=2),96);s.assertEqual(G.gpu_bytes(4,4,'R16',depth=2),4*4*2*2+2*2*2+2)
     def test_ktx2_reader_reads_what_the_older_writer_makes(s):
      import make_shaders as A
      p=s.d/'a.ktx2';a=np.zeros((16,16,4),np.uint8)
      for vk in(37,43):
       for scheme in(0,3):A.ktx2(p,A.mips(a),vk,scheme);q=G.read_picture(p.read_bytes());s.assertEqual((q['fmt'],q['srgb'],q['levels'],q['bad']),('RGBA8',vk==43,5,[]))
     def test_damaged_pictures(s):
      good=M.ktx2(256,256,'BC7',True,np.random.default_rng(0));put=lambda o,f,*v:lambda b:struct.pack_into(f,b,o,*v)
      C=dict(other_format=put(12,'<I',131),other_width=put(20,'<I',512),level_past_the_end=put(80,'<Q',1<<40),linear_descriptor=lambda b:b.__setitem__(struct.unpack_from('<I',b,48)[0]+14,1),not_zstandard=put(44,'<I',2),not_zlib=put(44,'<I',3),lengths_that_lie=put(80+16,'<Q',99))
      s.assertEqual(G.read_ktx2(good)['bad'],[])
      for k,f in C.items():b=bytearray(good);f(b);s.assertTrue(G.read_ktx2(bytes(b))['bad'],k)
      for b in(good[:60],good[:79],b'\xabKTX'+good[4:12]+bytes(68)):
       with s.assertRaises((G.Unfit,struct.error)):G.read_ktx2(b)
      s.assertEqual(G.zstd_size(b'\x28\xb5\x2f\xfd\x60'+struct.pack('<H',744)),1000)
      p,b=s.file('vram_folder');b['optimization']['shipping']=False;f=next(p.glob('*ORM.ktx2'));f.write_bytes(f.read_bytes()[:-9]);s.assertIn('texture_formats',s.bad(p,b))
     def test_glb_files_broken_by_hand(s):
      X=lambda k,*n:lambda j:[j[k].remove(x) for x in n if x in j[k]]
      def no_ext(j):
       for t in j['textures']:t['source']=t.pop('extensions')[G.BASIS]['source']
      def mode(j):next(v for v in j['bufferViews'] if 'extensions' in v)['extensions'][G.PACK[0]]['mode']='INDICES'
      def two_roles(j):j['materials'][0]['normalTexture']['index']=0
      def shadow(j):j['materials'][0]['emissiveTexture']=j['materials'][0]['pbrMetallicRoughness'].pop('metallicRoughnessTexture')
      C=dict(nothing_listed=(lambda j:[j.pop('extensionsUsed'),j.pop('extensionsRequired')],'shipping_extensions'),used_list_too_short=(X('extensionsUsed',G.QUANT),'shipping_extensions'),ktx2_as_a_plain_picture=(no_ext,'shipping_extensions'),packed_view_of_another_mode=(mode,'shipping_extensions'),one_picture_as_color_and_normal=(two_roles,'texture_formats'),data_picture_used_as_color=(shadow,'texture_formats'),picture_nobody_uses=(lambda j:j['materials'][0].pop('normalTexture'),'texture_formats'),extra_uv_set=(lambda j:j['meshes'][0]['primitives'][0]['attributes'].update(TEXCOORD_3=j['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0']),'vertex_layout'),joints_without_a_skin=(lambda j:j['meshes'][0]['primitives'][0]['attributes'].update(JOINTS_0=0),'vertex_layout'))
      for k,(f,c) in C.items():p,b=s.file('vram_shipping',3);edit(p,f);s.assertIn(c,s.bad(p,b),k)
      p,b=s.file('vram_source',3);edit(p,lambda j:j['images'].append(dict(uri='../x1.glb')));s.assertIn('texture_memory',s.bad(p,b))
     def test_folders_broken_by_hand(s):
      def j(p,f):q=p/'textures.json';t=json.loads(q.read_text());f(t);q.write_text(json.dumps(t))
      C=dict(unknown_role=(lambda p:j(p,lambda t:t['T_Demo_BC.ktx2'].update(role='pretty')),'texture_formats'),file_without_a_line=(lambda p:j(p,lambda t:t.pop('T_Demo_BC.ktx2')),'texture_formats'),line_without_a_file=(lambda p:(p/'T_Demo_BC.ktx2').unlink(),'texture_memory'),png_instead=(lambda p:[(p/'T_Demo_BC.png').write_bytes(M.png(64,(9,9,9,255))),j(p,lambda t:t.update({'T_Demo_BC.png':dict(role='base_color',format='BC7',mips=True)}))],'texture_formats'),not_a_picture=(lambda p:(p/'T_Demo_BC.ktx2').write_bytes(b'hello'),'texture_memory'))
      for k,(f,c) in C.items():p,b=s.file('vram_folder',2);f(p);s.assertIn(c,s.bad(p,b),k)
      p,b=s.file('vram_folder',2);C['png_instead'][0](p);(p/'T_Demo_BC.ktx2').unlink();j(p,lambda t:t.pop('T_Demo_BC.ktx2'));b['optimization'].update(formats_allowed=['BC7','BC5','BC4','BC1','ASTC_4x4','ASTC_6x6'],ktx2_required_when_shipping=False);r=s.rows(p,b);s.assertTrue(r['texture_formats'][3]);s.assertIn('declared BC7',str(r['texture_formats'][1]));s.assertIn('as RGBA8',str(r['texture_memory'][1])) # a claim is shown, the count stays uncompressed
     def test_packed_white_is_seen_and_other_colors_pass(s):
      for f,n in((M.white,1),(M.shade,0),(lambda n:np.full((n,4),200,'u1'),0),(lambda n:np.r_[np.full((n-1,4),255,'u1'),[[0,0,0,255]]].astype('u1'),0)):
       for rows in(3,31):
        p,b=s.file('vram_shipping',3,rows=rows,copies=1);r=np.random.default_rng(1);M.write(p,b,[('T',M.ktx2(64,64,'UASTC',True,r),'baseColorTexture')],extra=dict(COLOR_0=f));s.assertEqual('vertex_layout' in s.bad(p,b),bool(n))
     def test_three_copies_are_fine_and_moving_ones_too(s):
      p,b=s.file('vram_shipping',3,copies=3);s.assertEqual(s.bad(p,b),[]);p,b=s.file('vram_shipping',3,'copies_not_instanced')
      edit(p,lambda j:j.update(animations=[dict(samplers=[dict(input=0,output=0)],channels=[dict(sampler=0,target=dict(node=0,path='translation'))])]));s.assertEqual(s.bad(p,b),[])
     def test_a_small_prop_is_measured_by_one_copy(s):
      p,b=s.file('vram_shipping',3,size=.1,copies=30);v,_=G.Asset(p).size();s.assertAlmostEqual(v,.1,3);p,b=s.file('vram_shipping',3,size=2.);s.assertAlmostEqual(G.Asset(p).size()[0],2,2)
     def test_a_missing_field_is_named(s):
      p,b=s.file('vram_shipping',3)
      for f in('asset_texture_mb_max','texture_px_max','small_prop_m','small_prop_px_max','formats_allowed','transfer_formats','transcode_format','normal_format','mips_required','ktx2_required_when_shipping','meshopt_required_when_shipping','instancing_min_copies','shipping'):c=copy.deepcopy(b);del c['optimization'][f];s.assertTrue(any(f'lacks optimization.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
     def test_unreadable_input_fails_every_check(s):
      p,b=s.file('vram_source');p.write_bytes(p.read_bytes()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS);s.assertEqual(s.bad(s.d/'none.glb',b),G.CHECKS)
     def test_golden_pack_in_both_modes(s):
      import resolve_spec as R
      for f,a,px in(('SK_FragGrenade','grenade',1024),('SK_TacticalTruck','tactical truck',2048)):
       q=R.plain(R.resolve(dict(asset=a)));p=root/f'exams/golden/fps_slice/{f}.glb';r={c[0]:c for c in G.measure(p,q,False)[0]};s.assertEqual(r['texture_memory'][1]['mb'],round(3*G.gpu_bytes(px,px,'RGBA8')/G.MB,2));s.assertIn('not required: source file',r['texture_formats'][1]);s.assertTrue(r['vertex_layout'][3]);s.assertIn('texture_formats',[c[0] for c in G.measure(p,q,True)[0] if not c[3]])
     @unittest.skipUnless(toolbox.find('gltf-transform'),'SKIPPED (gltf-transform not available)')
     def test_another_program_unpacks_the_same_mesh(s):
      p,b=s.file('vram_shipping',3,copies=1,colors=False);o=s.d/'plain.glb';edit(p,lambda j:[j.pop(k) for k in('images','textures')]+[j.update(materials=[dict(name='M')])]+[j[k].remove(G.BASIS) for k in('extensionsUsed','extensionsRequired')])
      code,log=toolbox.sh(toolbox.find('gltf-transform'),'dequantize',p,s.d/'d.glb');s.assertEqual(code,0,log[-300:]);z,_=G.Asset(s.d/'d.glb').size();s.assertAlmostEqual(z,b['size'],3)
    return {'Vram': Vram}

for _cls_name, _cls_obj in _section_vram_compression().items():
    _export = {'Vram': 'Vram'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_runtime_budgets():
    """Scene plan grader: good plans, every twin, plans broken by hand in other ways, and specs with holes."""
    import copy,json,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_runtime_budgets as G,make_runtime_budgets as M
    class Runtime(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.p=pathlib.Path(s.t.name)/'scene.json'
     def rows(s,j,b):s.p.write_text(json.dumps(j));return {c[0]:c for c in G.grade(s.p,b)}
     def bad(s,j,b):return [k for k,c in s.rows(j,b).items() if not c[3]]
     def make(s,k,seed=1,F=None):b=M.briefs(seed)[k];return M.scene(b,np.random.default_rng([seed,153]),F),b
     def test_good_plans_pass_and_each_twin_fails_its_check(s):
      for seed in range(40 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.make(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.make(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_shared_things_count_once(s):
      j,b=s.make('runtime_shared');o=b['optimization'];per_row=sum(a['texture_mb'] for a in j['assets']);per_copy=sum(a['texture_mb']*a['copies'] for a in j['assets']);s.assertGreater(per_row,o['texture_pool_mb']);s.assertGreater(per_copy,20*o['vram_pool_mb']);s.assertLess(s.rows(j,b)['scene_memory'][1]['declared_texture_mb'],o['texture_pool_mb'])
     def test_plans_broken_by_hand(s):
      up=lambda k,i,**v:lambda j:j[k][i].update(v)
      C=dict(memory_as_text=(up('assets',0,texture_mb='5'),'scene_memory'),memory_not_a_number=(up('assets',0,mesh_mb=float('nan')),'scene_memory'),negative_memory=(up('assets',0,texture_mb=-5000),'scene_memory'),no_copies=(up('assets',0,copies=0),'triangles_in_view'),half_a_copy=(up('assets',0,copies=1.5),'triangles_in_view'),instanced_as_text=(up('assets',0,instanced='yes'),'draw_calls'),no_assets=(lambda j:j.update(assets=[]),'draw_calls'),no_mesh_name=(up('assets',0,mesh=None),'repeated_meshes'),same_name_twice=(up('assets',1,name='row_0'),'keys'),no_tier=(lambda j:j.pop('tier'),'keys'),pass_missing=(lambda j:j['passes'].pop(),'frame_split'),pass_twice=(lambda j:j['passes'].append(dict(j['passes'][0],ms=0)),'frame_split'),negative_pass=(up('passes',0,ms=-3),'frame_split'),no_cpu=(lambda j:j.pop('cpu'),'frame_split'),render_thread_over=(lambda j:j['cpu'].update(render_ms=99),'frame_split'),no_effects_block=(lambda j:j.pop('transparent'),'overdraw'),streamed_missing=(lambda j:j['sounds'][0].pop('streamed'),'audio_memory'),huge_rate=(up('sounds',3,sample_rate=10**9),'audio_memory'),no_voices=(up('sounds',0,voices=0),'voices'),no_pso=(lambda j:j.pop('pso'),'pso_coverage'),nothing_used=(lambda j:j['pso'].update(used=[]),'pso_coverage'),extra_prewarm=(lambda j:j['pso']['prewarmed'].append('PSO_Old'),'pso_coverage'),prewarmed_twice=(lambda j:j['pso']['prewarmed'].append(j['pso']['used'][0]),'pso_coverage'))
      for k,(f,c) in C.items():j,b=s.make('runtime_scene',3);f(j);s.assertIn(c,s.bad(j,b),k)
     def test_edges(s):
      j,b=s.make('runtime_scene',3);a=j['assets'][0];a.update(copies=3,instanced=False);s.assertEqual(s.bad(j,b),[]) # three loose copies are fine
      j['sounds']=[];j['transparent']=[];s.assertEqual(s.bad(j,b),[]);j['hlod']=[dict(name='x')];s.assertEqual(s.bad(j,b),[])
      j['sounds']=[dict(name='x',seconds=b['optimization']['stream_over_s'],channels=1,sample_rate=48000,format='wav',streamed=False,voices=1)];s.assertEqual(s.bad(j,b),[])
      b['optimization']['pso_manifest_required']=False;del j['pso'];r=s.rows(j,b);s.assertTrue(r['pso_coverage'][3]);s.assertIn('not required',r['pso_coverage'][1])
     def test_values_say_that_they_are_declared(s):
      r=s.rows(*s.make('runtime_scene',3));s.assertTrue(all('declared' in str(r[k][1:3]) for k in('scene_memory','draw_calls','triangles_in_view','overdraw','frame_split','audio_memory','voices')))
     def test_a_missing_field_is_named(s):
      j,b=s.make('runtime_scene',3)
      for f in('tier','texture_pool_mb','vram_pool_mb','draw_calls_max','instancing_min_copies','triangles_in_view_max','gpu_passes_ms','gpu_ms','frame_ms','cpu_game_ms','cpu_render_ms','decompressed_audio_mb_max','stream_over_s','voices_max','pso_manifest_required','pso_coverage_min'):c=copy.deepcopy(b);del c['optimization'][f];s.assertTrue(any(f'lacks optimization.{f}' in str(x[1]) for x in s.rows(j,c).values() if not x[3]),f)
      c=copy.deepcopy(b);del c['vfx'];s.assertEqual(s.bad(j,c),['overdraw'])
     def test_unreadable_input_fails_every_check(s):
      b=M.briefs(1)['runtime_scene'];s.assertEqual(s.bad([1],b),G.CHECKS);s.p.write_text('{');s.assertEqual([c[0] for c in G.grade(s.p,b) if not c[3]],G.CHECKS);s.assertEqual([c[0] for c in G.grade(s.p.with_name('none'),b) if not c[3]],G.CHECKS)
     def test_with_a_real_spec_of_every_tier(s):
      import resolve_spec as R
      T=set(M.TIER)
      for seed in range(60):
       j,b=s.make('runtime_scene',seed);t=b['optimization']['tier']
       if t in T:T.remove(t);r=s.rows(j,R.plain(R.resolve(dict(asset='crate',hardware=t))));s.assertEqual([c for c in r.values() if 'not checkable' in str(c[1]) or 'unreadable' in str(c[1])],[]);s.assertTrue(r['keys'][3])
       if not T and not _DEEP_FUZZ:break
      s.assertEqual(T,set())
    return {'Runtime': Runtime}

for _cls_name, _cls_obj in _section_runtime_budgets().items():
    _export = {'Runtime': 'Runtime'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
