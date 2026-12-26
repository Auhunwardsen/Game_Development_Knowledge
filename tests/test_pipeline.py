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
if __name__=='__main__':unittest.main()
