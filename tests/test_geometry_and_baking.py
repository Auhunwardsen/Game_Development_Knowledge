"""3D mesh UV forensics, LOD chains, depth/clipping, normal/AO bake fidelity, modular environment kits and pipeline validation.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_uv_forensics():
    """UV grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
    import json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
    import grade_uv_forensics as G,make_uv_forensics as M
    write=M.write;FIELDS=['texture_px','uv_padding_ratio','uv_padding_px_min','uv_shared_charts','uv_stretch_p95_max','uv_stretch_face_max','uv_stretch_area_share_max','uv_density_ratio_max','uv_density_override_slots']
    class UV(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def file(s,k,seed=1,F=None,change=None):
      """One synthetic file; change(primitives, materials) may spoil it before it is written."""
      b=M.briefs(seed)[k];p=s.d/'x.glb'
      def w(path,nodes,mats,pics=()):
       if change:change(nodes[0][1],mats)
       write(path,nodes,mats,pics)
      with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,93]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_layouts_broken_by_hand(s):
      def uv(f,i=0,name='TEXCOORD_0'):return lambda P,m:P[i].update({name:f(P[i][name].copy())})
      def one(f):
       def g(u):u[:16]=f(u[:16]);return u # the first chart has 16 points
       return uv(g)
      def fold(u):x=u[:,0].min()+.6*np.ptp(u[:,0]);u[:,0]=np.where(u[:,0]>x,2*x-u[:,0],u[:,0]);return u
      def turn(u):c=u.mean(0);return (u-c)@np.array([[.8,-.6],[.6,.8]])*1.6+c
      def soup(P,m): # every triangle shrinks toward its own middle
       p=P[0];f=p['f'];u=p['TEXCOORD_0'][f];u=u+(u.mean(1,keepdims=True)-u)*.1;P[0]=dict(material=0,f=np.arange(f.size).reshape(-1,3),POSITION=p['POSITION'][f].reshape(-1,3),TEXCOORD_0=u.reshape(-1,2))
      C=dict(folded_onto_itself=(one(fold),'no_partial_overlap'),turned_into_the_next=(one(turn),'no_partial_overlap'),too_large_for_the_sheet=(uv(lambda u:u*1.4),'island_padding'),all_in_one_point=(uv(lambda u:u*0),'stretch'),sheared=(uv(lambda u:u@np.array([[1,0],[2,1]])),'stretch'),every_triangle_alone=(soup,'island_padding'),moved_half_a_sheet=(uv(lambda u:u+[.5,0]),'island_padding'),tiled_a_thousand_times=(uv(lambda u:u*1000),'no_partial_overlap'),no_uv=(lambda P,m:P[0].pop('TEXCOORD_0'),'even_texel_density'),not_a_number=(uv(lambda u:u*np.nan),'stretch'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('uv_unique',2,None,f)),k)
      C=dict(second_set_missing=(lambda P,m:P[0].pop('TEXCOORD_1'),'island_padding'),second_set_outside=(uv(lambda u:u+1,0,'TEXCOORD_1'),'no_partial_overlap'),second_set_is_the_first=(lambda P,m:P[0].update(TEXCOORD_1=P[0]['TEXCOORD_0']),'no_partial_overlap'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('uv_tiling',2,None,f)),k)
     def test_texture_transform_and_shared_pictures(s):
      """A retro brief carries a real picture; a half-size transform halves every gap. The same picture stored twice is still one sheet."""
      k='uv_unique';seed=next(i for i in range(99) if M.briefs(i)[k]['style']=='retro' and len(M.briefs(i)[k]['slots'])==2);tex=lambda m:m['pbrMetallicRoughness']['baseColorTexture']
      half=lambda P,m:[tex(x).update(extensions=dict(KHR_texture_transform=dict(scale=[.5,.5]))) for x in m]
      s.assertEqual(s.bad(*s.file(k,seed)),[]);s.assertIn('island_padding',s.bad(*s.file(k,seed,None,half)))
      p,b=s.d/'y.glb',M.briefs(seed)[k];pic=np.full((64,64,3),9,np.uint8);v,f=np.random.default_rng(1).random((3,3)),np.array([[0,1,2]]);u=np.array([[.1,.1],[.9,.1],[.1,.9]]);P=[dict(material=i,f=f,POSITION=v+i,TEXCOORD_0=u[:,::-1]*(1-.1*i)) for i in(0,1)]
      for other,want in((pic,True),(pic+1,False)):write(p,[('A',P)],[dict(name=f'm{i}',pbrMetallicRoughness=dict(baseColorTexture=dict(index=i))) for i in(0,1)],[('a',pic),('b',other)]);s.assertEqual('no_partial_overlap' in s.bad(p,b),want)
     def test_copies_and_the_strict_option(s):
      p,b=s.file('uv_mirrored',3);b['geometry']['uv_shared_charts']='forbid';s.assertEqual(s.bad(p,b),['no_partial_overlap']);v={c[0]:c[1] for c in G.grade(p,b)}['no_partial_overlap'];s.assertGreater(next(iter(v.values()))['shared'],0)
     def test_not_required_is_visible_and_tiling_passes(s):
      p,b=s.file('uv_tiling',4);r=G.grade(p,b);s.assertTrue(all('not required' in str(c[1]) for c in r[:2]));b['geometry']['uv_sets_required']=['TEXCOORD_0'];r=G.grade(p,b);s.assertTrue(all(c[3] and c[1].startswith('not required') for c in r[:2]))
      b['material_mode']='single_asset_orm';s.assertIn('no_partial_overlap',s.bad(p,b))
      p,b=s.file('uv_hero',4);s.assertIn('not judged',str(G.grade(p,b)[3][1]));b['geometry']['uv_density_override_slots']=None;s.assertEqual(s.bad(p,b),['even_texel_density']);b['geometry']['uv_density_override_slots']=['screen','wing'];s.assertEqual(s.bad(p,b),['even_texel_density'])
     def test_a_missing_field_is_named(s):
      p,b=s.file('uv_unique')
      for f in FIELDS:
       c=json.loads(json.dumps(b));del c['geometry'][f];r=[x for x in G.grade(p,c) if not x[3]];s.assertTrue(r and all(f'lacks geometry.{f}' in x[1] for x in r),f)
      for c in ({},dict(b,material_mode='other'),dict(b,geometry=None)):s.assertFalse(all(x[3] for x in G.grade(p,c)))
      s.assertIn('lacks material_mode',G.grade(p,{k:v for k,v in b.items() if k!='material_mode'})[0][1])
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('uv_unique');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);write(p,[('UCX_A',[dict(f=np.array([[0,1,2]]),POSITION=np.eye(3))])],[]);s.assertEqual(s.bad(p,b),G.CHECKS)
     def test_golden_pack(s):
      g=dict(M.briefs(1)['uv_unique']['geometry'],texture_px=2048,uv_stretch_p95_max=1.5,uv_stretch_face_max=2.5,uv_stretch_area_share_max=.001,uv_density_ratio_max=1.25)
      for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):s.assertEqual(s.bad(root/f'exams/golden/fps_slice/{f}.glb',dict(material_mode='single_asset_orm',geometry=g)),[],f)
    return {'UV': UV}

for _cls_name, _cls_obj in _section_uv_forensics().items():
    _export = {'UV': 'UV'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_lod_chain():
    """LOD grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
    import json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
    import grade_lod_chain as G,make_lod_chain as M
    write=M.write;FIELDS=['nanite','lod_chain_required','lod_levels_min','lod_keep_ratio','lod_bounds_max_percent','lod_outline_min','lod_triangles_min']
    class Lod(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def file(s,k,seed=1,F=None,change=None):
      """One synthetic file marked by names; change(nodes) may spoil it before it is written."""
      b=M.briefs(seed)[k];p=s.d/'x.glb'
      if change:b['style']='names'
      def w(path,nodes,mats,pics=()):
       if change:change(nodes)
       write(path,nodes,mats,pics)
      with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,97]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_chains_broken_by_hand(s):
      each=lambda i,f:lambda N:[p.update(POSITION=f(p['POSITION'])) for p in N[i][1]]
      def as_box(N): # a block with the right number of triangles and the right bounds
       v=np.concatenate([p['POSITION'] for p in N[0][1]]);n=round((M.tris(N[1][1])/12)**.5);b=M.box(v.min(0),v.max(0),n);k=len(N[0][1]);N[1]=(N[1][0],[dict(material=i,f=b[1][i::k],POSITION=b[0]) for i in range(k)])
      def padded(N): # the first level is the second one plus triangles without area
       P=[dict(p) for p in N[1][1]];P[0]['f']=np.r_[P[0]['f'],np.zeros((M.tris(P),3),int)];N[0]=(N[0][0],P)
      C=dict(turned=(each(1,lambda v:v[:,[2,1,0]]*[-1,1,1]),'bounds_kept'),mirrored=(each(1,lambda v:v*[-1,1,1]+[v[:,0].max()+v[:,0].min(),0,0]),'outline_kept'),a_plain_block=(as_box,'outline_kept'),wrong_unit=(each(1,lambda v:v*100),'bounds_kept'),faked_reduction=(padded,'triangles_fall'),
       level_0_missing=(lambda N:N.pop(0),'levels_complete'),empty_level=(lambda N:N.__setitem__(1,(N[1][0],[dict(material=0,f=np.zeros((1,3),int),POSITION=N[1][1][0]['POSITION'])])),'levels_complete'),second_part_without_levels=(lambda N:N.append(('SK_Door_LOD0',N[0][1])),'levels_complete'),material_renamed=(lambda N:N[1][1][0].pop('material'),'same_slots'),only_hulls_below=(lambda N:N.__setitem__(slice(1,None),[('UCX_'+n,P) for n,P in N[1:]]),'levels_complete'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('lod_chain',2,None,f)),k)
     def test_thin_poles_count(s):
      """A pole thinner than a pixel still draws an outline, and leaving it out is seen."""
      v,f=M.tube(0,1e-5,0,1,8,4);w,h=M.tube(0,1e-5,0,1,4,2);X=G.outlines(v,f,np.array([0,.5,0]),1.05);s.assertTrue(all(x.sum()>50 for x in X[[0,2,3]]));s.assertGreater(min(G.score(X,G.outlines(w,h,np.array([0,.5,0]),1.05))),.99);s.assertLess(max(G.score(X,X*0)),.01)
     def test_not_required_is_visible(s):
      for seed in range(6 if _DEEP_FUZZ else 3):s.assertTrue(all(c[3] and c[1].startswith('not required: virtual geometry') for c in G.grade(*s.file('lod_nanite',seed))))
      p,b=s.file('lod_chain',5);b['geometry']['nanite']=True;s.assertIn('levels in the file',G.grade(p,b)[0][1]);b['geometry'].update(nanite=False,lod_chain_required=False);s.assertEqual(s.bad(p,b),[])
      p,b=s.file('lod_chain',5,'chain_stops_early');b['geometry']['lod_chain_required']=False;s.assertEqual(s.bad(p,b),[]);p,b=s.file('lod_chain',5,'level_1_shrunk');b['geometry']['lod_chain_required']=False;s.assertIn('bounds_kept',s.bad(p,b))
      p,b=s.file('lod_nanite',next(i for i in range(9) if not M.briefs(i)['lod_nanite']['extra']));b['geometry'].update(nanite=False);r=G.grade(p,b);s.assertTrue(all(c[3] and c[1].startswith('not required') for c in r));b['geometry'].update(lod_chain_required=True,lod_levels_min=3);s.assertEqual(s.bad(p,b),['levels_complete'])
     def test_a_missing_field_is_named(s):
      p,b=s.file('lod_chain')
      for f in FIELDS:
       c=json.loads(json.dumps(b));del c['geometry'][f];r=[x for x in G.grade(p,c) if not x[3]];s.assertTrue(r and all(f'lacks geometry.{f}' in x[1] for x in r),f)
      for c in ({},dict(geometry=None),dict(geometry=dict(b['geometry'],lod_outline_min=[]))):s.assertFalse(all(x[3] for x in G.grade(p,c)))
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('lod_nanite');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS)
     def test_golden_pack_as_it_is(s):
      """The golden files are older than these rules. The rifle's last step and the truck's last bounds are known misses, kept visible here."""
      g=dict(M.briefs(1)['lod_chain']['geometry'])
      for f,floor,want in (('SK_FragGrenade',200,[]),('SK_Rifle_Carbine',500,['triangles_fall']),('SK_TacticalTruck',800,['bounds_kept'])):s.assertEqual(s.bad(root/f'exams/golden/fps_slice/{f}.glb',dict(geometry=dict(g,lod_triangles_min=floor))),want,f)
    return {'Lod': Lod}

for _cls_name, _cls_obj in _section_lod_chain().items():
    _export = {'Lod': 'Lod'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_depth():
    """Stress checks, the depth exam and lookup in everyday words."""
    import json,pathlib,sys,unittest
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(root/x) for x in ('exams','harness','lab','tools')]
    j=lambda p:json.loads((root/p).read_text())
    class Depth(unittest.TestCase):
     def test_stress_report_is_whole(self):
      import stress
      r=j('lab/report_stress.json');self.assertEqual(set(r['checks']),set(stress.C));self.assertEqual((r['failures'],r['skipped']),([],[]));self.assertTrue(all(x['recommended'] and not x['wrong_way'] for x in r['checks'].values()))
      used={v['check'].split()[1] for v in j('training/suite/concepts.json').values() if v.get('check','').startswith('lab/stress.py ')};self.assertFalse(used-set(stress.C));self.assertGreaterEqual(len(used),15)
     def test_std140_by_hand(self):
      from grade_depth import std140
      self.assertEqual(std140([['vec3','a',0],['float','b',0],['vec2','c',0],['float','d',3],['vec4','e',0]]),(dict(a=0,b=12,c=16,d=32,e=80),96));self.assertEqual(std140([['float','a',0],['vec3','b',0]]),(dict(a=0,b=16),32))
     def test_every_new_check_has_an_obvious_and_a_subtle_twin(self):
      import grade_depth as G
      for k,F in G.FAULTS.items():
       for c in set(F.values()):self.assertGreaterEqual(sum(v==c for v in F.values()),2,(k,c))
     def test_valid_variations_are_not_refused(self):
      import re,tempfile,grade_depth as G,make_depth as M,grade_mesh3d as A,make_mesh3d as B
      with tempfile.TemporaryDirectory() as t:
       d=pathlib.Path(t);M.main(d,5);b=json.loads((d/'depth.json').read_text());ok=lambda k,p:self.assertEqual([c for c in G.GRADE[k](p,b[k]) if not c[3]],[])
       r=json.loads((d/'rule_tables.json').read_text())
       for x in r['rooms']:
        if x['lock'] is None:del x['lock']
       (d/'r.json').write_text(json.dumps(r));ok('rule_tables',d/'r.json')
       f=d/'shader_bind/material.frag';s=f.read_text();n=re.search(r'\[(\d+)\]',s)[1];f.write_text(s.replace(f'[{n}]','[BANDS]').replace('layout(std140',f'const int BANDS = {n};\nlayout(std140',1));ok('shader_bind',d/'shader_bind')
       B.main(d,5);g=json.loads((d/'mesh3d.json').read_text())['godot_scene'];g['body']='Collar';B.godot_scene(d/'c.glb',g,None);self.assertEqual([c for c in A.GRADE['godot_scene'](d/'c.glb',g) if not c[3]],[])
     def test_everyday_words_find_skills(self):
      import context
      x=context.Index();e=context.everyday(x) or x;w=context.weights();hit=lambda f:sum(any(any(g in i.split('/',1)[1] for g in G) for i in e.rank(q,w)[:3]) for q,G in j(f));self.assertGreaterEqual(hit('harness/messy_requests.json'),18);self.assertGreaterEqual(hit('harness/sealed_requests_5.json'),17)
    return {'Depth': Depth}

for _cls_name, _cls_obj in _section_depth().items():
    _export = {'Depth': 'Depth'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_bake_fidelity():
    """Bake grader: good files, every twin, files broken by hand in other ways, specs with holes, and the owners whose rules it borrows."""
    import copy,json,pathlib,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_bake_fidelity as G,grade_lookdev as LOOK,make_bake_fidelity as M
    class Bake(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,**kw):b=M.briefs(seed)[k];b.update(kw);s.i+=1;p=s.d/f'x{s.i}.glb';M.MAKE[k](p,b,np.random.default_rng([seed,153]),F);return p,b
     def rows(s,p,b,*a):return {c[0]:c for c in G.measure(p,b,*a)[0]}
     def bad(s,p,b):return [k for k,c in s.rows(p,b).items() if not c[3]]
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_the_naive_metal_rule_would_let_one_pixel_pass(s):
      p,b=s.file('bake_panel',2,'one_bright_metal_pixel');L=LOOK.Look(p);im=L.picture(dict(index=1))[0];s.assertGreater(im[...,2].max(),250);s.assertEqual(s.bad(p,b),['metal_present'])
     def test_a_short_normal_passes_the_older_rule_only(s):
      p,b=s.file('bake_panel',2,'normals_too_short',short=.88);r=s.rows(p,b);s.assertTrue(r['normal_relief'][3]);s.assertFalse(r['unit_normals'][3])
     def test_what_cannot_be_checked_is_said(s):
      p,b=s.file('bake_detail',2);r=s.rows(p,b);s.assertIn('not checkable',r['normal_green_up'][1]);s.assertIn('not given',r['silhouette'][1])
      p,b=s.file('bake_smooth',2);r=s.rows(p,b);s.assertIn('not asked',r['normal_relief'][1]);s.assertIn('no metal slot',r['metal_present'][1]);s.assertIn('not declared',r['provenance'][1])
     def test_files_broken_by_hand(s):
      ex=lambda j:next(m for m in j['materials'] if 'extras' in m);D='detail_maps'
      def rough(j):[m['pbrMetallicRoughness'].update(metallicFactor=.4) for m in j['materials']]
      C=dict(class_nobody_knows=('bake_detail',lambda j:ex(j)['extras'][D].update(micro_surface_class='scratches'),'detail_maps_schema'),note_left_out=('bake_detail',lambda j:ex(j).pop('extras'),'detail_maps_schema'),note_without_version=('bake_detail',lambda j:ex(j)['extras'][D].pop('schema_version'),'detail_maps_schema'),note_as_text=('bake_detail',lambda j:ex(j)['extras'].update(detail_maps='rough'),'detail_maps_schema'),
       note_nobody_asked_for=('bake_relief',lambda j:j['materials'][0].update(extras=dict(detail_maps=dict(schema_version='1.0',micro_surface_class='wood_grain',tile_size_meters=.05,detail_normal_strength=.5,detail_roughness_delta=.05,layer='grain'))),'detail_maps_schema'),url_is_not_a_link=('bake_detail',lambda j:j['asset']['extras']['provenance'].update(url='a friend'),'provenance'),author_unknown=('bake_detail',lambda j:j['asset']['extras']['provenance'].update(author='Unknown'),'provenance'),
       metal_factor_takes_it_away=('bake_panel',rough,'metal_present'),no_normal_map=('bake_panel',lambda j:[m.pop('normalTexture') for m in j['materials']],'unit_normals'),no_occlusion_map=('bake_panel',lambda j:[m.pop('occlusionTexture') for m in j['materials']],'ao_not_flat'),normal_map_from_another_picture=('bake_panel',lambda j:[m['normalTexture'].update(index=0) for m in j['materials']],'normal_green_up'),strength_zero=('bake_panel',lambda j:[m['normalTexture'].update(scale=0) for m in j['materials']],'normal_relief'),
       lying_on_its_side=('bake_panel',lambda j:j['nodes'][0].update(rotation=[0,0,.7071068,.7071068]),'silhouette'),wrong_material_name=('bake_panel',lambda j:j['materials'][1].update(name='Material.001'),'metal_present'))
      for k,(kind,f,c) in C.items():p,b=s.file(kind,3);M.edit(p,f);s.assertIn(c,s.bad(p,b),k)
     def test_both_sides_in_centimeters_still_fail(s):
      p,b=s.file('bake_detail',3);k=next(k for k,v in b['detail_maps']['slots'].items() if v['layer']);v=b['detail_maps']['slots'][k];v['tile_size_meters']=round(v['tile_size_meters']*100,3);M.edit(p,lambda j:next(m for m in j['materials'] if m['name']==b['slots'][k]['material_name'])['extras']['detail_maps'].update(tile_size_meters=v['tile_size_meters']));s.assertIn('detail_maps_schema',s.bad(p,b))
     def test_red_flipped_and_swapped_channels_fail_too(s):
      for f in(lambda n:n*[-1,1,1],lambda n:n[...,[1,0,2]]):
       b=M.briefs(4)['bake_panel'];keep=M.save
       def save(path,b,P,bc,orm,nor,F=None):keep(path,b,P,bc,orm,M.q8((f(nor/127.5-1)+1)*127.5),F)
       M.save=save
       try:p,b=s.file('bake_panel',4)
       finally:M.save=keep
       s.assertIn('normal_green_up',s.bad(p,b))
     def test_black_ground_under_a_bolt_is_not_a_miss(s):
      p,b=s.file('bake_panel',5);v=s.rows(p,b)['ray_miss'][1];s.assertGreater(v['black where the mesh covers itself'],.005);s.assertLessEqual(v['black'],.002)
     def test_the_note_beside_the_file_counts(s):
      p,b=s.file('bake_panel',5);f=p.with_name(p.name+'.source.json');good=dict(source='Library',license='CC0-1.0',author='A. Person',url='https://example.org/1');f.write_text(json.dumps(good));s.assertEqual(s.bad(p,b),[]);del good['license'];f.write_text(json.dumps(good));s.assertEqual(s.bad(p,b),['provenance'])
     def test_the_dense_mesh_can_be_named(s):
      p,b=s.file('bake_panel',5);q=s.d/'other.glb';p.with_name(p.stem+'_high.glb').rename(q);s.assertIn('not given',s.rows(p,b)['silhouette'][1]);r=s.rows(p,b,q);s.assertTrue(r['silhouette'][3]);s.assertIn('dense mesh',str(r['normal_green_up'][1]))
     def test_a_missing_field_is_named(s):
      p,b=s.file('bake_panel',3)
      for f in('metallic_slots','ray_miss_share_max','spike_share_max','silhouette_iou_min','bounds_max_percent','provenance_required'):c=copy.deepcopy(b);del c['ingestion'][f];s.assertTrue(any(f'lacks ingestion.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
      c=copy.deepcopy(b);c['ingestion']['metallic_slots']=['chrome'];s.assertIn('metal_present',s.bad(p,c))
     def test_unreadable_input_fails_every_check(s):
      p,b=s.file('bake_relief');p.write_bytes(p.read_bytes()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);s.assertEqual(s.bad(s.d/'none.glb',b),G.CHECKS)
    return {'Bake': Bake}

for _cls_name, _cls_obj in _section_bake_fidelity().items():
    _export = {'Bake': 'Bake'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_environment_kit():
    """World piece grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
    import copy,io,json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_environment_kit as G,make_environment_kit as M
    save=M.save
    class Kit(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,change=None):
      """One synthetic piece; change(nodes, materials) may spoil it before it is written, or return other nodes."""
      b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}'
      def w(path,nodes,mats=(),pics=()):
       mats=copy.deepcopy(list(mats));x=change(nodes,mats) if change else None;save(path,x if isinstance(x,list) and x and isinstance(x[0],dict) and 'name' in x[0] else nodes,mats,pics)
      with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,113]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def pick(s,k,f):return next(i for i in range(999) if f(M.briefs(i)[k]))
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_kits_broken_by_hand(s):
      seed=s.pick('kit_2m',lambda b:b['pieces']==1 and not b['caps']);at=lambda f:lambda N,m:N[0]['P'][0].update(POSITION=f(N[0]['P'][0]['POSITION'].copy()))
      def one_side(N,m):p=N[0]['P'][0];n=(p['POSITION'][p['f']][:,:,2]).mean(1);p['f']=p['f'][n>=n.max()-1e-6]
      def slit(N,m):p=N[0]['P'][0];v=p['POSITION'];k=len(v)//2;v=v.copy();v[2*len(v)//6:3*len(v)//6,1]+=.002;p['POSITION']=v
      C=dict(in_centimeters=(at(lambda v:v*100+.4),'length_on_grid'),half_a_centimeter_long=(at(lambda v:v*[1.0025,1,1]),'length_on_grid'),line_beside_the_wall=(at(lambda v:v+[0,0,2]),'pivot_bottom_corner'),floats_over_the_floor=(at(lambda v:v+[0,.01,0]),'pivot_bottom_corner'),node_moved=(lambda N,m:N[0].update(translation=[.3,0,0]),'pivot_bottom_corner'),only_the_front_face=(one_side,'no_light_leak'),slit_along_the_wall=(slit,'no_light_leak'),not_a_number=(at(lambda v:v*np.nan),'no_light_leak'),
       strips_overlap=(lambda N,m:m[0]['extras'].update(trim_strips=[[0,.5],[.4,1]]),'trim_strips'),strips_are_text=(lambda N,m:m[0]['extras'].update(trim_strips='0,1'),'trim_strips'),uvs_in_one_point=(lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']*0),'trim_strips'),v_runs_up=(lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']*[1,.5]+[0,.33]),'trim_strips'),no_uvs=(lambda N,m:N[0]['P'][0].pop('TEXCOORD_0'),'trim_strips'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('kit_2m',seed,None,f)),k)
     def test_good_kit_variants_pass(s):
      """A wall in two nodes at one origin, points shared instead of split, whole-tile UVs, and no trim strips."""
      seed=s.pick('kit_2m',lambda b:b['pieces']==1 and b['caps'])
      def two(N,m):p=N[0]['P'][0];k=len(p['f'])//2;return [dict(N[0],P=[dict(p,f=p['f'][:k])]),dict(N[0],name='SM_Wall_Back',P=[dict(p,f=p['f'][k:])])]
      s.assertEqual(s.bad(*s.file('kit_2m',seed,None,two)),[]);s.assertEqual(s.bad(*s.file('kit_2m',seed,None,lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']+[3,-2]))),[])
      r=s.rows(*s.file('kit_2m',seed,None,lambda N,m:m[0].pop('extras')));s.assertIn('not required',r['trim_strips'][1]);s.assertTrue(all(c[3] for c in r.values()))
     def test_foliage_broken_by_hand(s):
      seed=s.pick('foliage_card',lambda b:b['two_nodes']);leaf=lambda f:lambda N,m:f(N[1]['P'][0]);both=lambda f:lambda N,m:[f(n['P'][0]) for n in N] and None
      C=dict(white_first_wind_second=(both(lambda p:p.update(COLOR_1=p['COLOR_0'],COLOR_0=p['COLOR_0']*0+255)),'wind_trunk'),all_black=(both(lambda p:p.update(COLOR_0=p['COLOR_0']*0)),'wind_trunk'),stiff_leaves=(leaf(lambda p:p.update(COLOR_0=p['COLOR_0']*np.array([1,0,1,1],np.uint8))),'wind_leaf'),same_flutter_everywhere=(leaf(lambda p:p.update(COLOR_0=np.maximum(p['COLOR_0'],np.array([0,200,0,0],np.uint8)))),'wind_leaf'),phase_from_place=(leaf(lambda p:p.update(COLOR_0=np.c_[p['COLOR_0'][:,:2],np.uint8(np.arange(len(p['f'])*2)*61%256),p['COLOR_0'][:,3]])),'wind_phase'),normals_inward=(leaf(lambda p:p.update(NORMAL=-p['NORMAL'])),'crown_normals'),normals_all_up=(leaf(lambda p:p.update(NORMAL=p['NORMAL']*0+[0,1,0])),'crown_normals'),no_normals=(leaf(lambda p:p.pop('NORMAL')),'crown_normals'),blended=(lambda N,m:m[1].update(alphaMode='BLEND'),'foliage_alpha'),leaves_opaque=(lambda N,m:m[1].update(alphaMode='OPAQUE'),'card_layers'),whole_picture_clear=(lambda N,m:m[1]['pbrMetallicRoughness'].update(baseColorFactor=[1,1,1,0]),'foliage_alpha'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('foliage_card',seed,None,f)),k)
     def test_terrain_broken_by_hand(s):
      seed=s.pick('terrain_map',lambda b:b['raw'] and b['layers']<4 and b['environment']['terrain']['size_px']==129);n=129
      def go(f,b=None):
       p,q=s.file('terrain_map',seed);j=json.loads((p/'terrain.json').read_text());h=np.frombuffer((p/'height.raw').read_bytes(),'<u2').reshape(n,n).copy();f(p,j,h);(p/'terrain.json').write_text(json.dumps(j));return p,q
      raw=lambda f:lambda p,j,h:(p/'height.raw').write_bytes(f(h).tobytes());pic=lambda a:lambda p,j,h:(Image.fromarray(a(h)).save(p/'height.png'),j['height'].update(file='height.png'))
      def weights(f):return lambda p,j,h:Image.fromarray(f(np.asarray(Image.open(p/'weights_0.png')).copy())).save(p/'weights_0.png')
      def fourth(a):a[...,3]=9;return a
      C=dict(bytes_swapped=(raw(lambda h:h.astype('>u2')),'height_spikes'),flat=(raw(lambda h:h*0+900),'height_range'),floats=(raw(lambda h:h.astype('<f4')),'height_format'),colored=(pic(lambda h:np.dstack([(h>>8).astype(np.uint8)]*3)),'height_format'),four_bit_steps=(raw(lambda h:h//4096*4096),'height_steps'),file_outside=(lambda p,j,h:j['height'].update(file='../x.raw'),'height_format'),no_range=(lambda p,j,h:j['height'].pop('range_m'),'height_range'),no_weights=(lambda p,j,h:j.pop('splat'),'splat_sum'),weight_without_a_name=(weights(fourth),'splat_sum'),weights_twice=(lambda p,j,h:j['splat'].update(files=['weights_0.png']*2),'splat_sum'),unknown_cliff=(lambda p,j,h:j.update(cliff_layer='lava'),'cliff_follows_slope'),a_row_of_holes=(raw(lambda h:np.where((np.mgrid[:n,:n][0]==40)&(np.mgrid[:n,:n][1]%9==4),0,h).astype('<u2')),'height_spikes'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*go(f)),k)
      s.assertEqual(s.bad(*go(lambda p,j,h:None)),[]);r=s.rows(*go(lambda p,j,h:j.pop('cliff_layer')));s.assertIn('not required',r['cliff_follows_slope'][1]);s.assertTrue(all(c[3] for c in r.values()))
     def test_chunks_broken_by_hand(s):
      def shrink(N,m):
       for n in N[1:]:
        v=np.concatenate([p['POSITION'] for p in n['P']]).mean(0)
        for p in n['P']:p['POSITION']=v+(p['POSITION']-v)*.97
      def swap(N,m):
       for n in N[1:]:
        for p in n['P']:p['material']=1-p['material']
      C=dict(gaps_between_the_chunks=(shrink,'volumes_add_up'),inside_out=(lambda N,m:[p.update(f=p['f'][:,::-1]) for p in N[2]['P']] and None,'chunks_closed'),all_in_one_heap=(lambda N,m:[n.update(translation=[.2,0,0]) for n in N[1:4]] and None,'chunks_do_not_overlap'),no_intact_mesh=(lambda N,m:N[1:],'volumes_add_up'),slots_exchanged=(swap,'inner_faces'),no_interior_material=(lambda N,m:m[1].update(name='M_Other'),'inner_faces'),no_uvs=(lambda N,m:[p.pop('TEXCOORD_0') for n in N for p in n['P']] and None,'inner_faces'),names_say_nothing=(lambda N,m:[n.update(name=f'Cube_{i}') for i,n in enumerate(N)] and None,'chunk_count'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('fracture_prop',2,None,f)),k)
     def test_decals_broken_by_hand(s):
      e=dict(name='a',center=[0,0,0],normal=[0,0,1],up=[0,1,0],size_m=[1,1],lift_m=.005);b=M.briefs(1)['decal_spots'];b['environment']['decals'].update(layers_max=2);p=s.d/'d.json'
      def go(*D):p.write_text(json.dumps(dict(decals=[dict(e,**d) for d in D])));return s.bad(p,b)
      s.assertEqual(go({},{},dict(center=[1,0,0]),dict(center=[0,0,-1]),dict(normal=[0,0,-1])),[]);s.assertEqual(go({},dict(center=[.4,.4,0]),dict(center=[-.4,.4,0]),dict(center=[0,.9,0])),['decal_layers'])
      s.assertEqual(go(*[dict(up=[np.sin(a),np.cos(a),0],size_m=[2,.1]) for a in(0,1,2)]),['decal_layers']);s.assertEqual(go(dict(lift_m=.5)),['decal_lift']);s.assertEqual(go(dict(lift_m=None)),['decal_lift']);s.assertEqual(go(dict(projected=True,lift_m=0)),[])
      for d in(dict(size_m=[0,1]),dict(center=[0,0]),dict(center=[0,0,float('nan')]),dict(normal=[0,1,0]),dict(size_m='large')):s.assertIn('decal_layers',go(d),d)
      p.write_text('{"decals": []}');s.assertEqual(s.bad(p,b),G.DECAL);p.write_text('[]');s.assertEqual(s.bad(p,b),G.CHECKS)
     def test_wrong_kind_of_file_and_not_required(s):
      p,b=s.file('kit_2m');d,t=s.file('terrain_map');s.assertEqual(s.bad(p,t),G.LAND);s.assertEqual(s.bad(d,b),G.KIT)
      b['environment'].update(piece=None,pivot=None);r=s.rows(p,b);s.assertTrue(all(c[3] and 'not required' in c[1] for c in r.values()));t['environment']['piece']=None;r=s.rows(d,t);s.assertTrue(all(c[3] for c in r.values()));s.assertNotIn('not required',str(r['height_steps'][1]))
      p,b=s.file('fracture_prop');b['environment']['piece']=None;r=s.rows(p,b);s.assertNotIn('not required',str(r['chunk_count'][1]));p,b=s.file('foliage_card');b['environment']['foliage']['normal_angle_max_deg']=None;s.assertIn('not required',s.rows(p,b)['crown_normals'][1])
     def test_a_missing_field_is_named(s):
      for k,part,F in (('kit_2m','kit',['grid_m','height_step_m','snap_tolerance_m']),('kit_2m','trim',['strips_from','strips','tile_axis']),('foliage_card','foliage',['card_layers_max','alpha_modes','wind_channels','root_sway_max','normal_angle_max_deg','normal_share_min']),('terrain_map','terrain',['bits','size_px','height_range_m','layers_max','weight_sum_error_max','cliff_blend_deg']),('decal_spots','decals',['in_view_max','layers_max','lift_m']),('fracture_prop','destruction',['chunks','interior_material','interior_uv_required'])):
       p,b=s.file(k)
       for f in F:c=copy.deepcopy(b);del c['environment'][part][f];s.assertTrue(any(f'lacks environment.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
      s.assertFalse(any(x[3] for x in G.grade(p,{})))
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('kit_2m');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS)
     def test_golden_pack_and_real_specs(s):
      import resolve_spec as R
      spec=lambda a,**k:R.plain(R.resolve(dict(asset=a,**k)));q=spec('crate')
      for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not required' in str(c[1]) for c in r),r)
      seed=s.pick('kit_2m',lambda b:b['environment']['kit']['grid_m']==2 and b['geometry']['texture_px']<=2048 and b['style']=='tactical');p,_=s.file('kit_2m',seed);s.assertEqual(s.bad(p,spec('wall',genre='tactical_fps')),[])
      seed=s.pick('foliage_card',lambda b:b['style']=='tactical');p,_=s.file('foliage_card',seed);s.assertEqual(s.bad(p,spec('tree',genre='tactical_fps')),[]);p,_=s.file('kit_floor',2);s.assertEqual(s.bad(p,spec('floor',genre='tactical_fps')),[])
      seed=s.pick('fracture_prop',lambda b:b['style']=='tactical');p,_=s.file('fracture_prop',seed);r=s.rows(p,spec('breakable crate',genre='tactical_fps'));s.assertTrue(all(c[3] for c in r.values()),r);s.assertNotIn('not required',str(r['inner_faces'][1]))
    return {'Kit': Kit}

for _cls_name, _cls_obj in _section_environment_kit().items():
    _export = {'Kit': 'Kit'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_pipeline():
    """The hand-off grader must not refuse valid packages. The broken ones are twins in the exam itself."""
    import json,pathlib,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'exams'))
    import grade_pipeline as G,make_pipeline as M
    class Valid(unittest.TestCase):
     def project(self,change):
      with tempfile.TemporaryDirectory() as t:
       d=pathlib.Path(t);M.main(d,5);p=d/'game_project';change(p);return {c[0]:c for c in G.GRADE['game_project'](p,json.loads((d/'pipeline.json').read_text())['game_project'])}
     def test_valid_project_variations(self):
      def rooted(p):
       q=p/'.gitattributes';q.write_text(q.read_text().replace('*.png filter','props/*.png filter'))
      def files(p):
       for n in ('MyGame.csproj','LICENSE.txt','README.md'):(p/n).write_text('x\n')
       (p/'props/crate-01.tres').write_text('[gd_resource]\n')
      for f in (lambda p:None,rooted,files):self.assertEqual([c for c in self.project(f).values() if not c[3]],[])
     def test_star_stops_at_a_folder(self):
      self.assertTrue(G.fits('props/a.png','props/*.png'));self.assertFalse(G.fits('props/x/a.png','props/*.png'));self.assertTrue(G.fits('props/x/a.png','props/**/*.png'));self.assertTrue(G.fits('props/x/a.png','*.png'))
     def test_at_sign_in_text_is_not_a_file(self):
      self.assertEqual(G.text_scene(b'#usda 1.0\n( doc = "mail me @ home" )\n# @no@\ndef "a" { asset x = @t/b.png@ }\n'),{'t/b.png'});self.assertIsNone(G.text_scene(b'hello'))
    return {'Valid': Valid}

for _cls_name, _cls_obj in _section_pipeline().items():
    _export = {'Valid': 'Valid'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
