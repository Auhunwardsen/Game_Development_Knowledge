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
 def test_everyday_words_find_skills(self):
  import context
  x=context.Index();e=context.everyday(x) or x;w=context.weights();hit=lambda f:sum(any(any(g in i.split('/',1)[1] for g in G) for i in e.rank(q,w)[:3]) for q,G in j(f));self.assertGreaterEqual(hit('harness/messy_requests.json'),18);self.assertGreaterEqual(hit('harness/sealed_requests_5.json'),17)
if __name__=='__main__':unittest.main()
