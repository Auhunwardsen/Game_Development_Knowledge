"""Reviewer questions for eight disciplines and the check of review records."""
import hashlib,json,pathlib,re,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'tools')]
import resolve_spec as S,review_record as V
B=V.rubrics()
def exists(x,path):
 """Does a dotted path with * lead anywhere in a resolved spec?"""
 if not path:return True
 k,*r=path
 if not isinstance(x,dict):return False
 return any(exists(v,r) for v in x.values()) if k=='*' else k in x and exists(x[k],r)
class Rubrics(unittest.TestCase):
 def test_shape(s):
  s.assertEqual(list(B['disciplines']),['geometry','audio','animation','vfx','lighting','ui','level','dialogue']);s.assertEqual(B['reviews_run'],0);I=V.items(B);s.assertEqual(len(I),sum(map(len,B['disciplines'].values())))
  for d,Q in B['disciplines'].items():
   s.assertGreaterEqual(len(Q),5)
   for q in Q:
    s.assertEqual(set(q),{'id','question','evidence','scale','ties_to','fail_when'});s.assertRegex(q['id'],f'^{d}\\.[a-z_]+$');s.assertTrue(q['question'].endswith('?'));s.assertEqual(q['scale'],['pass','fail','cannot_tell']);s.assertTrue(q['evidence'] and set(q['evidence'])<=set(B['evidence_kinds']));s.assertTrue(q['ties_to'] and q['fail_when'])
 def test_every_link_leads_into_the_resolved_spec(s):
  p=S.plain(S.resolve(dict(asset='rifle',genre='tactical_fps',sounds=['gunshot'],reference_brief=dict(dimensions_m=dict(length=.9)))))
  for q in V.items(B).values():
   for t in q['ties_to']:s.assertTrue(exists(p,t.split('.')),(q['id'],t))
 def test_pictures_do_not_answer_what_they_cannot_show(s):
  for q in V.items(B).values():
   if q['id'].split('.')[0] in('animation','vfx','lighting'):s.assertNotIn('contact_sheet',q['evidence'],q['id'])
  s.assertEqual(V.items(B)['audio.believable_event']['evidence'],['listening'])
 def test_questions_about_baked_meshes(s):
  I=V.items(B);s.assertEqual((B['schema_version'],B['reviews_run']),('1.2',0))
  for k,t in(('silhouette_curvature','ingestion.silhouette_iou_min'),('normal_relief','detail_maps.slots.*.micro_surface_class'),('metal_contrast','ingestion.metallic_slots')):s.assertIn(t,I['geometry.'+k]['ties_to'])
 def test_shape_craft_questions(s):
  I=V.items(B)
  for k in('form_hierarchy','edge_craft','functional_assembly'):s.assertIn('contact_sheet',I['geometry.'+k]['evidence'])
 def test_no_review_is_shipped(s):
  for p in root.rglob('*.json'):
   if p.name!='benchmarks.json' and p.stat().st_size<200000:s.assertNotIn('"evidence_sha256"',p.read_text(encoding='utf-8'),p)
class Records(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)/'review';s.d.mkdir();(s.d/'sheet.png').write_bytes(b'picture');s.r=dict(rubric_version=B['schema_version'],item='geometry.silhouette',reviewer_kind='human',reviewer_name='tester',evidence_kind='contact_sheet',evidence_path='sheet.png',evidence_sha256=hashlib.sha256(b'picture').hexdigest(),answer='pass',observation='The outline shows a cab, a bed and four wheels.',date='2026-01-02')
 def test_good_record(s):s.assertEqual(V.problems([s.r],s.d),[]);s.assertEqual(V.states([s.r]),{'geometry.silhouette':'PASS'})
 def test_refusals(s):
  (s.d.parent/'out.png').write_bytes(b'picture');bad=dict(unknown_item=dict(item='geometry.beauty'),missing=dict(evidence_path='none.png'),changed=dict(evidence_sha256='0'*64),outside=dict(evidence_path='../out.png'),silent=dict(observation=''),fail_silent=dict(answer='fail',observation='bad'),score=dict(overall_score='9'),score_in_text=dict(observation='A good truck shape, I give it 9/10.'),answer=dict(answer='maybe'),old=dict(rubric_version='0.1'),wrong_evidence=dict(item='animation.weight'),deaf=dict(item='audio.believable_event',evidence_kind='listening',reviewer_kind='vision_model'),date=dict(date='yesterday'),number=dict(answer=1),nobody=dict(reviewer_name=' '),kind=dict(reviewer_kind='oracle'),folder=dict(evidence_path='.'),zero=dict(evidence_path='a\0b'))
  for k,v in bad.items():s.assertTrue(V.problems([{**s.r,**v}],s.d),k)
  for x in ([],{},[1],[{}],None,[s.r,s.r]):s.assertTrue(V.problems(x,s.d))
 def test_open_and_failed_never_pass(s):
  a={**s.r,'answer':'cannot_tell','observation':''};s.assertEqual(V.problems([a],s.d),[]);s.assertEqual(V.states([a]),{'geometry.silhouette':'OPEN'});s.assertEqual(V.states([s.r,{**s.r,'reviewer_name':'b','answer':'fail'}])['geometry.silhouette'],'FAIL');s.assertEqual(V.states([s.r],measured=dict(checks=dict(normal=dict(passed=False))))['measured.normal'],'FAIL')
 def test_command(s):
  import contextlib,io
  f=s.d/'r.json'
  for x,n in ((s.r,0),({**s.r,'answer':'cannot_tell'},1),({**s.r,'item':'x'},2)):
   f.write_text(json.dumps([x]))
   with contextlib.redirect_stdout(io.StringIO()):s.assertEqual(V.main([str(f)]),n)
if __name__=='__main__':unittest.main()
