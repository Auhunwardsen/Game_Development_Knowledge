"""Look-dev grader: good files, every twin, and files broken by hand in other ways."""
import json,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
import grade_lookdev as G,make_lookdev as M
write=M.write
class Lookdev(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def file(s,k,seed=1,F=None,change=None):
  """One synthetic file; change(nodes, materials, pictures) may spoil it before it is written."""
  b=M.briefs(seed)[k];p=s.d/'x.glb'
  def w(path,nodes,mats,pics=()):
   pics=[(n,a.copy()) for n,a in pics]
   if change:change(nodes,mats,pics)
   write(path,nodes,mats,pics)
  with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,73]),F)
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(4):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.ORM)|set(G.MASTER))
 def test_maps_broken_by_hand(s):
  slot=lambda i:np.s_[i*48:(i+1)*48] # 192 px, four slots
  def stripes(N,m,P):P[1][1][:,::2,1]=140;P[1][1][:,1::2,1]=175
  C=dict(
   black_normal_map=(lambda N,m,P:P[2][1].fill(0),'normal_has_detail'),
   orm_used_as_normal_map=(lambda N,m,P:[x.update(normalTexture=dict(index=1)) for x in m],'normal_has_detail'),
   normal_scale_zero=(lambda N,m,P:[x['normalTexture'].update(scale=0) for x in m],'normal_has_detail'),
   chess_board_color=(lambda N,m,P:P[0][1].__setitem__(slot(0),np.where((np.indices((48,192)).sum(0)//4%2)[...,None],5,250)),'albedo_range'),
   one_pixel_stripes=(stripes,'roughness_not_noise'),
   black_vertex_color=(lambda N,m,P:[p.update(COLOR_0=np.full((len(p['POSITION']),3),.02)) for p in N[0][1]],'albedo_range'),
   maps_moved_by_an_offset=(lambda N,m,P:[x['pbrMetallicRoughness']['metallicRoughnessTexture'].update(extensions=dict(KHR_texture_transform=dict(offset=[0,.25]))) for x in m],'metal_on_or_off'),
   turned_texture=(lambda N,m,P:[x['pbrMetallicRoughness']['metallicRoughnessTexture'].update(extensions=dict(KHR_texture_transform=dict(rotation=.5))) for x in m],'roughness_level'),
   unlit=(lambda N,m,P:m[0].update(extensions=dict(KHR_materials_unlit={})),'slots_and_maps'),
   extra_material=(lambda N,m,P:(m.append(dict(name='M_Left_Over')),N[1][1][0].update(material=len(m)-1)),'slots_and_maps'),
   two_with_one_name=(lambda N,m,P:m[1].update(name=m[0]['name']),'slots_and_maps'),
   no_uv=(lambda N,m,P:N[0][1][0].pop('TEXCOORD_0'),'uv_sets'),
   only_the_far_level=(lambda N,m,P:N.pop(0),'slots_and_maps'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('lookdev_orm',2,None,f)),k)
 def test_master_files_broken_by_hand(s):
  def turned(N,m,P):
   for p in N[0][1]:u=p['TEXCOORD_0'];p['TEXCOORD_1']=np.c_[u[:,1]*-.3+2,u[:,0]*.3]
  C=dict(turned_copy=(turned,'uv_sets'),one_block_without=(lambda N,m,P:N[0][1][-1].pop('TEXCOORD_1'),'uv_sets'),collapsed=(lambda N,m,P:[p['TEXCOORD_1'].fill(.5) for p in N[0][1]],'uv_sets'),five_sets=(lambda N,m,P:[p.update({f'TEXCOORD_{i}':p['TEXCOORD_1'] for i in (2,3,4)}) for p in N[0][1]],'uv_sets'),one_mask=(lambda N,m,P:[p['COLOR_0'].__setitem__(np.s_[:,1:],1) for p in N[0][1]],'mask_channels'),volume=(lambda N,m,P:m[0].update(extensions=dict(KHR_materials_volume={})),'blend_modes'))
  for k,(f,c) in C.items():s.assertEqual(s.bad(*s.file('lookdev_master',3,None,f)),[c],k)
 def test_opaque_and_masked_walls_pass(s):
  for a in ('OPAQUE','MASK'):s.assertEqual(s.bad(*s.file('lookdev_master',1,None,lambda N,m,P:m[0].update(alphaMode=a))),[],a)
 def test_limits_come_from_the_spec(s):
  p,b=s.file('lookdev_orm');b['slots']['body']['roughness_std_min']=.2;s.assertEqual(s.bad(p,b),['roughness_varies']);b=M.briefs(1)['lookdev_orm'];b['slots']['body']['albedo_srgb']=[200,240];s.assertEqual(s.bad(p,b),['albedo_range']);b['slots']={};s.assertIn('slots_and_maps',s.bad(p,b));s.assertIn('metal_on_or_off',s.bad(p,b))
 def test_tagged_and_plain_specs_agree(s):
  p,b=s.file('lookdev_orm');tag=lambda x:{k:tag(v) if isinstance(v,dict) else {'value':v,'source':'inferred','from':'fallback:x'} for k,v in x.items()};s.assertEqual(G.grade(p,b),G.grade(p,tag(b)));s.assertEqual(G.plain(tag(b)),b)
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('lookdev_orm');p.write_bytes(p.read_bytes()[:3000]);r=G.grade(p,b);s.assertEqual([c[0] for c in r],G.ORM);s.assertFalse(any(c[3] for c in r))
 def test_golden_files_with_one_material_are_refused(s):
  b=M.briefs(1)['lookdev_orm'];s.assertIn('slots_and_maps',s.bad(root/'exams/golden/fps_slice/SK_FragGrenade.glb',b))
 def test_grader_shares_no_code_with_the_baker(s):s.assertNotRegex((root/'exams/grade_lookdev.py').read_text(),r'(import|from) (material_library|make_lookdev|contact_sheet|bpy)')
if __name__=='__main__':unittest.main()
