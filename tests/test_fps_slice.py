import json,pathlib,shutil,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
import grade_fps_slice as G,make_fps_twins as M
class FpsSlice(unittest.TestCase):
 def test_golden_pack_passes(self):
  f=G.files();self.assertEqual({p.stem for p in f},set(G.SPEC)|set(G.SOUND))
  for p in f:
   if p.suffix!='.ogg' or shutil.which('ffmpeg'):self.assertEqual([(c,v) for c,v,l,k in G.grade(p) if not k],[],p.name)
 def test_every_twin_fails_its_own_check(self):
  names=[k for k in M.TWINS if '.mp3' not in M.TWINS[k][0] or shutil.which('ffmpeg')]
  with tempfile.TemporaryDirectory() as d:
   for k,(p,c) in M.make(d,names).items():self.assertIn(c,[x[0] for x in G.grade(p) if not x[3]],k)
 def test_every_check_has_a_twin(self):self.assertEqual({v[2] for v in M.TWINS.values()},set().union(*G.CHECKS.values(),G.AUDIO))
 def test_saved_report_is_honest(self):
  r=json.loads((root/'lab/report_fps_slice.json').read_text());self.assertTrue(all(c['passed'] for f in r['files'].values() for c in f.values()));P=r['programs'];self.assertFalse([k for k,v in P.items() if v['result']=='FAIL']);self.assertTrue(P['unreal_import']['result'].startswith('SKIPPED') or P['unreal_import']['result']=='PASS')
if __name__=='__main__':unittest.main()
