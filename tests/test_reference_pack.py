"""Reference pack grader: good packs, every twin, packs broken by hand in other ways, specs with holes, and that Git holds no reference media."""
import io,json,pathlib,subprocess,sys,tempfile,unittest
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_reference_pack as G,make_reference_pack as M
class Pack(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def pack(s,k,seed=1,F=None,change=None,brief=None):
  """One pack; change(manifest, folder) may spoil it."""
  b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}';M.MAKE[k](p,b,np.random.default_rng([seed,137]),F)
  if brief:brief(b)
  if change:f=p/'reference_manifest.json';J=json.loads(f.read_text());change(J,p);f.write_text(json.dumps(J))
  return p,b
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
 def test_good_packs_pass_and_each_twin_fails_its_check(s):
  for seed in range(3):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.pack(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.pack(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS));s.assertEqual(set(G.GRADE),set(M.MAKE))
 def test_packs_broken_by_hand(s):
  def write(J,p,i,x):n=J['core_views'][i]['path'];(p/n).write_bytes(x);J['core_views'][i]={**J['core_views'][i],**{k:v for k,v in M.entry(n,x).items() if k in('px','sharpness','hash')}}
  pic=lambda p,J,i:Image.open(p/J['core_views'][i]['path']).convert('RGB');noise=lambda n:Image.fromarray(np.uint8(np.kron(np.random.default_rng(1).random((n//8,n//8,1)),np.ones((8,8,3)))*255))
  def brighter(J,p):write(J,p,1,M.raw(pic(p,J,0).point(lambda v:min(255,int(v*1.1+12))),'jpg',70))
  def gif(J,p):b=io.BytesIO();noise(520).save(b,'GIF');(p/J['core_views'][0]['path']).write_bytes(b.getvalue())
  def moving(J,p):b=io.BytesIO();noise(520).save(b,'WEBP',save_all=True,append_images=[noise(520).rotate(90)],lossless=True);(p/J['core_views'][0]['path']).write_bytes(b.getvalue())
  def link(J,p):
   q=s.d/f'outside{s.i}.png';q.write_bytes(M.raw(noise(520)))
   try:(p/'link.png').symlink_to(q)
   except OSError as e:
    if getattr(e,'winerror',None)==1314:s.skipTest('Windows symlink privilege unavailable')
    raise
   J['core_views'][0]['path']='link.png'
  up=lambda k,i,**v:lambda J,p:J[k][i].update(v);bp=lambda i,**v:lambda J,p:J['orthographic_blueprints']['views'][i].update(v)
  C=dict(brighter_copy=('refs_prop',brighter,'core_not_duplicates'),flat_gray=('refs_prop',lambda J,p:write(J,p,0,M.raw(Image.new('RGB',(600,600),(90,90,90)))),'core_quality'),gif_named_png=('refs_prop',gif,'no_raw_video'),animated=('refs_prop',moving,'no_raw_video'),link_to_outside=('refs_prop',link,'clean_paths'),cut_off_file=('refs_prop',lambda J,p:(p/J['core_views'][0]['path']).write_bytes(b'\x89PNG\r\n\x1a\n'),'core_quality'),
   hash_of_another_picture=('refs_prop',lambda J,p:J['core_views'][0].update(hash=J['core_views'][1]['hash']),'core_quality'),sharpness_not_a_number=('refs_prop',up('core_views',0,sharpness=float('nan')),'core_quality'),file_deleted=('refs_prop',lambda J,p:(p/J['core_views'][0]['path']).unlink(),'clean_paths'),no_core_views=('refs_prop',lambda J,p:J.update(core_views=[]),'core_view_count'),key_unknown=('refs_prop',lambda J,p:J.update(frames=[]),'manifest_schema'),listed_twice=('refs_hybrid',lambda J,p:J['detail_bank'].append({**J['detail_bank'][0],**J['core_views'][0]}),'clean_paths'),
   crop_outside=('refs_full',bp(0,crop=[0,0,9000,50]),'blueprints_used'),scale_in_centimeters=('refs_full',lambda J,p:[v.update(meters_per_px=v['meters_per_px']*100) for v in J['orthographic_blueprints']['views']],'blueprints_used'),height_only_wrong=('refs_full',lambda J,p:J['orthographic_blueprints']['dimensions_m'].update(height=J['orthographic_blueprints']['dimensions_m']['height']*1.1),'blueprints_used'),sizes_dropped=('refs_full',lambda J,p:J['orthographic_blueprints'].update(dimensions_m=None),'blueprints_used'),new_drawing_not_used=('refs_full',lambda J,p:(p/'truck_blueprint_back.png').write_bytes(M.raw(noise(80))),'blueprints_used'),
   variant_of_the_pack_differs=('refs_full',lambda J,p:J.update(variant='winter'),'one_variant'),planned_though_there=('refs_hybrid',lambda J,p:J['planned_views'].append(dict(angle='front',query='front')),'core_angles'),plan_without_angle=('refs_planned',lambda J,p:J['planned_views'][0].update(angle='unknown'),'core_angles'),picture_ignored_by_a_plan=('refs_planned',lambda J,p:(p/'mine.jpg').write_bytes(b'x'),'core_view_count'),link_with_a_token=('refs_planned',lambda J,p:J.update(ambiguity_lookups=[dict(part='lid',query='lid',answer='lookup',path=None,url='https://example.org/a?key=1',license='CC0')]),'lookups_within_budget'),
   bank_answer_shows_another_part=('refs_hybrid',lambda J,p:J['ambiguity_lookups'][0].update(part='rear axle'),'lookups_within_budget'),web_picture_without_note=('refs_hybrid',up('core_views',0,origin='lookup'),'lookups_within_budget'),second_as_text=('refs_video',lambda J,p:J['core_views'][0]['source'].update(time_s='3'),'no_raw_video'),windows_path=('refs_prop',up('core_views',0,path='C:\\pictures\\a.png'),'clean_paths'))
  for n,(k,f,c) in C.items():
   with s.subTest(fault=n):s.assertIn(c,s.bad(*s.pack(k,2,None,f)),n)
 def test_bad_paths_are_not_repeated(s):
  for F in('absolute_path','private_path_in_a_note'):
   for seed in range(4):t=str(G.grade(*s.pack('refs_hybrid',seed,F)));s.assertNotIn('someone',t);s.assertNotIn('/mnt',t)
 def test_what_must_still_pass(s):
  def web(J,p):n=J['core_views'][0]['path'];J['core_views'][0]['origin']='lookup';J['provenance_notes'].append(f'{n}: https://example.org/truck, license CC BY 4.0')
  s.assertEqual(s.bad(*s.pack('refs_hybrid',2,None,web)),[])
  s.assertEqual(s.bad(*s.pack('refs_prop',2,None,lambda J,p:J['provenance_notes'].append('see https://example.org/a and photos/front.png, 3/4 view'))),[])
  def renamed(J,p):q=p/'truck blueprint (1).png';v=J['orthographic_blueprints']['views'][0];q.write_bytes((p/v['path']).read_bytes());(p/v['path']).unlink();(p/'_curated').mkdir();(p/'_curated/truck_blueprint.png').write_bytes(q.read_bytes());v['path']='_curated/truck_blueprint.png'
  s.assertEqual(s.bad(*s.pack('refs_full',2,None,renamed)),[])
 def test_a_mirrored_copy_is_caught_but_the_other_side_passes(s):
  for seed in range(3):
   P=M.Pool(M.briefs(seed)['refs_prop']);L={a:G.look(M.raw(i)) for a,i in P.im.items()};s.assertIsNone(G.twins(L['left'],L['right'],6,.03));s.assertEqual(G.twins(L['left'],G.look(M.raw(P.im['left'].transpose(Image.Transpose.FLIP_LEFT_RIGHT),'jpg',60)),6,.03),'mirrored copy')
 def test_blur_lowers_sharpness_steadily(s):
  for seed in range(4):
   P=M.Pool(M.briefs(seed)['refs_prop'])
   for im in P.im.values():V=[G.look(M.raw(M.blur(im,k) if k else im))['sharp'] for k in(0,.0008,.0015,.003,.006)];s.assertTrue(all(a>b for a,b in zip(V,V[1:])),V);s.assertGreater(V[0],.02);s.assertLess(V[3],.02)
 def test_specs_with_holes_and_broken_manifests(s):
  p,b=s.pack('refs_prop',2)
  for spec in({},{**b,'reference':{}},{**b,'reference':{**b['reference'],'sharpness_min':None}},{**b,'reference':{**b['reference'],'image_px_min':'512'}}):s.assertIn('core_quality',s.bad(p,spec))
  for text in('','[]','{"core_views":[],"core_views":[]}','{"core_views":[1,2]}','{"core_views":{}}','{}'):(p/'reference_manifest.json').write_text(text);s.assertIn('core_view_count',s.bad(p,b));s.assertIn('manifest_schema',s.bad(p,b))
  s.assertEqual(len(s.bad(s.d/'nowhere',b)),len(G.CHECKS));s.assertNotIn(str(s.d),str(G.grade(s.d/'nowhere',b)))
 def test_git_holds_no_reference_media(s):
  s.assertIn(G.tracked_media(root),([],None));r=s.d/'repo';(r/'lab/local_ingest/refs/a').mkdir(parents=True);(r/'packs').mkdir();git=lambda *a:subprocess.run(['git','-C',str(r),*a],check=True,capture_output=True);git('init')
  for n in('lab/local_ingest/refs/a/x.png','packs/reference_manifest.json','packs/b.jpg','other.png'):(r/n).write_bytes(b'x')
  s.assertEqual(G.tracked_media(r),[]);git('add','-f','.');s.assertEqual(G.tracked_media(r),['lab/local_ingest/refs/a/x.png','packs/b.jpg'])
  if 'lab/local_ingest/' in (root/'.gitignore').read_text().split():git('rm','-r','--cached','-q','.');(r/'.gitignore').write_text((root/'.gitignore').read_text());git('add','.');s.assertNotIn('lab/local_ingest/refs/a/x.png',G.tracked_media(r))
if __name__=='__main__':unittest.main()
