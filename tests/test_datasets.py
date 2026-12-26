import hashlib,json,pathlib,shutil,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'harness/datasets')]
import build,extract
class Datasets(unittest.TestCase):
 def test_rules_hold(self):self.assertEqual(build.check(),[])
 def test_finder_was_trained_on_this_data(self):
  r=json.loads((root/'harness/reference_finder.json').read_text());ids=sorted(x['id'] for v in build.load().values() for x in v if x['kind']!='fact')
  self.assertEqual(r['data'],hashlib.sha256(''.join(ids).encode()).hexdigest()[:16],'retrain: python3 harness/learn_reference.py --write');self.assertLess(r['wrong_answers_control']['top8'],.02)
  if r['adopted']:self.assertLess(r['p'],.01);self.assertEqual(r['branches_worse'],[]);self.assertGreater(r['learned']['top8'],r['plain_search']['top8'])
 def test_no_class_or_page_on_two_sides(self):
  D={}
  for v in build.load().values():
   for x in v:
    if x['kind']=='lookup' and '.' in x['answer']:D.setdefault((x['source'],x['answer'].rsplit('.',1)[0]),set()).add(build.split(x))
  self.assertTrue(all(len(s)==1 for s in D.values()))
 def test_benchmark_stays_sealed(self):
  b=json.loads((root/'harness/benchmarks.json').read_text());src=json.loads((root/'harness/datasets/sources.json').read_text());self.assertFalse({x['repo'] for x in b}&{v['repo'] for v in src.values()})
 def test_growth_is_enforced(self):
  old=(build.I,build.G,extract.pool)
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);shutil.copytree(build.I,d/'items');shutil.copy(build.G,d/'growth.json');n=sum(len(v) for v in build.load().values())
   try:
    build.I,build.G=d/'items',d/'growth.json';fake=lambda k:[dict(branch=b,kind='section',q=f'A made up test sentence number {i} for {b}',answer=f'{b} {i}',text='',source='godot',path='test',id=f'test-{b}-{i}') for b in extract.B.values() for i in range(k)]
    extract.pool=lambda S:fake(40);build.grow('x',2.);self.assertGreaterEqual(json.loads(build.G.read_text())[-1]['percent'],2.);self.assertEqual(build.check(),[])
    extract.pool=lambda S:[] # nothing new left
    with self.assertRaises(SystemExit):build.grow('x',2.)
    g=json.loads(build.G.read_text());g[-1]['percent']=1.9;build.G.write_text(json.dumps(g));self.assertTrue(any('grew only' in e for e in build.check()))
   finally:build.I,build.G,extract.pool=old
 def test_extractor_hides_the_answer(self):
  x=extract.make('godot','phys','Area3D.gravity','Area3D.gravity sets how strongly bodies are pulled while they are inside the region.','p');self.assertNotIn('gravity',x['q'].split('sets')[0]);self.assertIsNone(extract.make('godot','phys','A.b','Too short.','p'))
if __name__=='__main__':unittest.main()
