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
if __name__=='__main__':unittest.main()
