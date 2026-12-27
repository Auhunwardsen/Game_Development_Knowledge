"""The six test tracks: Tier A always runs offline; Tier B never pretends."""
import contextlib,io,json,pathlib,random,sys,tempfile,unittest
from unittest import mock
root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'exams'))
import run,toolbox
NEW=('unreal','interchange','audiotech','audio_realism','shaders','systems','game_feel','ai_contracts','economy_save','netcode_contracts','story_ops','performance','pipeline','mesh3d','deformation_topology','depth','uv_forensics','lod_chain','bake_fidelity','vram_compression','runtime_budgets','character_rig','environment_kit','scene_budget','2d_ui','locomotion_camera','audio_systems','unity','lookdev','reference_pack')
class Tracks(unittest.TestCase):
 def test_tier_a_on_a_fresh_brief(self):
  R=run.tier_a(random.randrange(10**6,10**9));M=json.loads((root/'exams/map.json').read_text());self.assertEqual(len(R),6)
  for n,(rows,caught,planted) in R.items():
   self.assertEqual([r for r in rows if r[1]!='PASS'],[]);self.assertGreaterEqual(len(rows),2);self.assertGreaterEqual(caught,1);self.assertEqual(caught,planted)
  for n,_,areas in run.TRACKS:
   for k,_,_ in R[n][0]:
    G=[__import__(run.AREAS[a][0]) for a in areas if a in NEW]
    if any(k.split('/')[0] in g.GRADE and k not in dict(getattr(g,'OFFLINE',[])) for g in G):self.assertTrue(k in M,k)
 def test_missing_programs_are_skipped_not_passed(self):
  with mock.patch.object(toolbox,'find',lambda n:None):R=run.tier_b()
  rows=[r for t in R.values() for r in t[0]];self.assertGreaterEqual(len(rows),12);self.assertTrue(all(len(t[0])>=1 for t in R.values()))
  for i,s,d in rows:self.assertEqual(s,'SKIPPED');self.assertRegex(d,r'^SKIPPED \(.+ not available\)$')
  self.assertIn('SKIPPED (UE_ROOT not available)',[r[2] for r in rows])
 def test_no_ffmpeg_skips_only_what_needs_it(self):
  with mock.patch.object(toolbox,'find',lambda n:None):rows,caught,planted=run.tier_a(11)[2]
  self.assertIn(('audio','SKIPPED','SKIPPED (ffmpeg not available)'),rows);self.assertGreaterEqual(sum(r[1]=='PASS' for r in rows),2);self.assertGreaterEqual(caught,1);self.assertFalse([r for r in rows if r[1]=='FAIL'])
 def test_a_crash_or_bad_file_is_a_fail(self):
  import grade_systems as G
  with mock.patch.object(G,'TIER_B',[dict(id='x/y',needs='ffmpeg',run=lambda w:1/0)]),mock.patch.object(toolbox,'find',lambda n:'here' if n=='ffmpeg' else None):self.assertIn(('x/y','FAIL',"ZeroDivisionError('division by zero')"),run.tier_b()[5][0])
  with tempfile.TemporaryDirectory() as d:
   for a in NEW:
    m=__import__(run.AREAS[a][0]);__import__('make_'+a).main(pathlib.Path(d),3);B=json.loads((pathlib.Path(d)/f'{a}.json').read_text())
    for k,f in m.GRADE.items():
     x=pathlib.Path(d)/('damaged'+m.EXT[k]) if m.EXT[k] else pathlib.Path(d)/'empty'
     x.write_bytes(b'junk') if m.EXT[k] else x.mkdir(exist_ok=True);R=f(x,B[k]);self.assertTrue(R and not any(c[3] for c in R),(a,k))
 def test_unreal_result_comes_only_from_the_report(self):
  import grade_unreal as U
  self.assertEqual(U.self_test(),[]);seen=[]
  def fake(*c,**k): # exits with success and leaves no report
   o=next(x for x in map(str,c) if x.startswith('-ReportExportPath='))[18:];self.assertEqual(list(pathlib.Path(o).iterdir()),[]);seen.append(o);return 0,''
  with tempfile.TemporaryDirectory() as d,mock.patch.object(toolbox,'sh',fake):
   for _ in (1,2):self.assertFalse(U.run_suite('ue','p.uproject','S',pathlib.Path(d))[0])
  self.assertEqual(len(set(seen)),2)
 def test_command_line(self):
  with contextlib.redirect_stdout(io.StringIO()) as o,mock.patch.object(toolbox,'find',lambda n:None):self.assertFalse(run.main(['--tier','b']));self.assertEqual(run.main(['--tools']),0)
  self.assertIn('SKIPPED',o.getvalue())
  with self.assertRaises(SystemExit):run.main(['--tier','c'])
if __name__=='__main__':unittest.main()
