"""Face, hair and cloth grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
import copy,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_character_rig as G,make_character_rig as M
save=M.save
class Rig(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def file(s,k,seed=1,F=None,change=None):
  """One synthetic file; change(nodes by name, materials) may spoil it before it is written."""
  b=M.briefs(seed)[k];p=s.d/'x.glb'
  def w(path,nodes,mats=(),pics=()):
   mats=copy.deepcopy(list(mats))
   x=change({n['name']:n for n in nodes},mats) if change else None;nodes=x if isinstance(x,list) and x and isinstance(x[0],dict) and 'name' in x[0] else nodes
   save(path,nodes,mats,pics)
  with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,103]),F)
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(4):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_faces_broken_by_hand(s):
  seed=next(i for i in range(99) if M.briefs(i)['face_simple']['face_name']=='Head')
  def names(f):return lambda N,m:N['Head']['mesh_extras'].update(targetNames=f(N['Head']['mesh_extras']['targetNames']))
  def move(f):
   def g(N,m):T=N['Head']['P'][0]['targets'];T[:]=[f(i,x.copy()) for i,x in enumerate(T)]
   return g
  C=dict(no_names=(lambda N,m:N['Head']['mesh_extras'].pop('targetNames'),'morph_names'),a_text_instead_of_a_list=(names(','.join),'morph_names'),one_name_twice=(names(lambda n:[n[1],*n[1:]]),'morph_names'),all_small_letters=(names(lambda n:[x.lower() for x in n]),'morph_names'),not_a_number=(move(lambda i,x:x*np.nan if i==2 else x),'morph_moves'),nothing_moves=(move(lambda i,x:x*0),'morph_moves'),whole_head_shifted=(move(lambda i,x:x*0+[0,.002,0]),'morph_distinct'),one_shape_everywhere=(move(lambda i,x:x*0+[0,0,.002] if i==0 else x),'morph_sides'),corrective_without_angle=(names(lambda n:n[:17]+['corr_elbow']+n[18:]) if M.briefs(seed)['face_simple']['correctives'] else lambda N,m:(N['Head']['mesh_extras']['targetNames'].append('corr_elbow'),N['Head']['P'][0]['targets'].append(N['Head']['P'][0]['targets'][0])),'morph_names'),turned_to_the_back=(lambda N,m:N['Head'].update(rotation=[0,1,0,0]),'morph_sides'),shapes_lost=(lambda N,m:N['Head']['P'][0].pop('targets'),'morph_names'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('face_simple',seed,None,f)),k)
 def test_hair_broken_by_hand(s):
  seed=next(i for i in range(99) if not M.briefs(i)['hair_cards']['long_u']);H=lambda N:N['Hair_Cards']['P'][0]
  C=dict(strands_run_along_u=(lambda N,m:H(N).update(TEXCOORD_0=H(N)['TEXCOORD_0'][:,::-1],TANGENT=np.c_[np.cross(H(N)['NORMAL'],H(N)['TANGENT'][:,:3]),H(N)['TANGENT'][:,3]]),'hair_anisotropy'),strength_zero=(lambda N,m:m[1]['extensions']['KHR_materials_anisotropy'].update(anisotropyStrength=0),'hair_anisotropy'),no_tangents=(lambda N,m:H(N).pop('TANGENT'),'hair_anisotropy'),opaque_cards=(lambda N,m:m[1].update(alphaMode='OPAQUE') or m[1].pop('alphaCutoff',0),'hair_alpha'),no_picture=(lambda N,m:m[1]['pbrMetallicRoughness'].pop('baseColorTexture'),'hair_alpha'),all_cards_inside_the_head=(lambda N,m:H(N).update(POSITION=H(N)['POSITION']*.01+[.03,.12,0]),'hair_layers'),uvs_in_one_point=(lambda N,m:H(N).update(TEXCOORD_0=H(N)['TEXCOORD_0']*0),'hair_alpha'))
  for k,(f,c) in C.items():
   p,b=s.file('hair_cards',seed,None,f);b['characters']['hair']['alpha_modes']=['MASK','BLEND'];s.assertIn(c,s.bad(p,b),k)
 def test_cloth_broken_by_hand(s):
  c=lambda N:N['Cloth_Cape']['P'][0]
  def color(f):
   def g(N,m):a=c(N)['COLOR_0'];z=a/(255. if a.dtype==np.uint8 else 1.);c(N)['COLOR_0']=f(z)
   return g
  prox=lambda f:lambda N,m:f(next(n for k,n in N.items() if k.startswith('UCP_')))
  C=dict(one_means_pinned=(color(lambda z:1-z),'cloth_mask'),all_white=(color(lambda z:z*0+1),'cloth_mask'),all_pinned=(color(lambda z:z*0),'cloth_mask'),mask_in_green=(color(lambda z:z[:,[1,0,2,3]]),'cloth_mask'),white_first_mask_second=(lambda N,m:c(N).update(COLOR_1=c(N)['COLOR_0'],COLOR_0=c(N)['COLOR_0']*0+(255 if c(N)['COLOR_0'].dtype==np.uint8 else 1)),'cloth_mask'),
   bent_proxy=(prox(lambda n:n['P'][0].update(POSITION=n['P'][0]['POSITION']+np.c_[n['P'][0]['POSITION'][:,1]**2,n['P'][0]['POSITION'][:,:2]*0])),'cloth_proxies'),radius_in_centimeters=(prox(lambda n:n['extras'].update(radius_m=n['extras']['radius_m']*100)),'cloth_proxies'),length_wrong=(prox(lambda n:n['extras'].update(length_m=n['extras']['length_m']*1.5)),'cloth_proxies'),proxies_beside_the_body=(lambda N,m:[n.update(translation=[1,n['translation'][1],0]) for k,n in N.items() if k[:3] in('UCP','USP')] and None,'cloth_proxies'),no_proxies=(lambda N,m:[n for k,n in N.items() if k[:3] not in('UCP','USP')],'cloth_proxies'),no_cloth=(lambda N,m:N['Cloth_Cape'].update(name='Cape',mesh_name='Cape'),'cloth_mask'))
  for k,(f,w) in C.items():s.assertIn(w,s.bad(*s.file('cloak',2,None,f)),k)
 def test_good_variants_pass(s):
  """Names spread over two meshes, a second level without shapes, and long cards mapped along U."""
  seed=next(i for i in range(99) if M.briefs(i)['face_simple']['face_name']=='Head' and M.briefs(i)['face_simple']['correctives']==0)
  def split(N,m):
   h=N['Head'];n=h['mesh_extras'].pop('targetNames');q=h['P'][0];t=q['targets'];a,b=dict(q,targets=t[:9]),dict(q,targets=t[9:]);e=h['mesh_extras'];return [dict(h,P=[a],mesh_extras=dict(e,targetNames=n[:9])),dict(h,name='Teeth',P=[b],mesh_extras=dict(targetNames=n[9:])),dict(h,name='Head_LOD1',P=[dict(f=q['f'],POSITION=q['POSITION'])],mesh_extras={})]+[x for k,x in N.items() if k!='Head']
  s.assertEqual(s.bad(*s.file('face_simple',seed,None,split)),[])
  seed=next(i for i in range(99) if M.briefs(i)['hair_cards']['long_u']);s.assertEqual(s.bad(*s.file('hair_cards',seed)),[])
 def test_not_required_and_not_found_are_visible(s):
  p,b=s.file('cloak',3);r=s.rows(p,b);s.assertTrue(all('not required' in r[c][1] for c in G.CHECKS[:6]) and all('not checked' in r[c][1] for c in G.CHECKS[6:10]))
  b['characters']['hair']['required']=True;b['characters']['face']['shapes_required']=M.A17;b['characters']['eyes']['joints']=['eye_l'];r=s.rows(p,b);s.assertTrue(all(not r[c][3] for c in G.CHECKS[:10] if c!='viseme_map'));s.assertTrue(all('nothing found' in r[c][1] for c in ('morph_names','morph_distinct','hair_alpha','hair_triangles')))
 def test_a_missing_field_is_named(s):
  for k,part,F in (('face_simple','face',['shapes_required','shapes_optional','extra_prefixes','shape_move_min_mm','corrective_pattern','visemes']),('face_simple','eyes',['joints']),('hair_cards','hair',['required','mesh_prefix','alpha_modes','alpha_cutoff','layers_max','triangles_max','anisotropy_required','anisotropy_strength']),('cloak','cloth',['required','mesh_prefix','pin_channel','pin_meaning','pinned_share','proxy_prefixes','proxy_extras','proxies','proxy_radius_m'])):
   p,b=s.file(k)
   for f in F:c=copy.deepcopy(b);del c['characters'][part][f];s.assertTrue(any(f'lacks characters.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
  s.assertFalse(any(x[3] for x in G.grade(p,{})))
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('face_cloth');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_bytes(b'junk');s.assertEqual(s.bad(p,b),G.CHECKS)
 def test_golden_pack_and_real_specs(s):
  import resolve_spec as R
  q=R.plain(R.resolve(dict(asset='crate')))
  for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not ' in str(c[1]) for c in r),r)
  q=R.plain(R.resolve(dict(asset='soldier')));p,b=s.file('cloak',3);r=s.rows(p,q);s.assertFalse(any('lacks' in str(c[1]) for c in r.values()));s.assertIn('nothing found',r['morph_names'][1]);s.assertTrue(r['cloth_mask'][3])
  p,b=s.file('face_simple',5);c=b['characters'];r=G.grade(p,dict(q,characters=dict(q['characters'],face=dict(q['characters']['face'],standard='simple_17',shapes_required=M.A17,visemes=M.SAY))));s.assertEqual([x[0] for x in r if not x[3]],[])
if __name__=='__main__':unittest.main()
