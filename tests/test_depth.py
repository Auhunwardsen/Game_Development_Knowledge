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
 def test_valid_variations_are_not_refused(self):
  import re,tempfile,grade_depth as G,make_depth as M,grade_mesh3d as A,make_mesh3d as B
  with tempfile.TemporaryDirectory() as t:
   d=pathlib.Path(t);M.main(d,5);b=json.loads((d/'depth.json').read_text());ok=lambda k,p:self.assertEqual([c for c in G.GRADE[k](p,b[k]) if not c[3]],[])
   r=json.loads((d/'rule_tables.json').read_text())
   for x in r['rooms']:
    if x['lock'] is None:del x['lock']
   (d/'r.json').write_text(json.dumps(r));ok('rule_tables',d/'r.json')
   f=d/'shader_bind/material.frag';s=f.read_text();n=re.search(r'\[(\d+)\]',s)[1];f.write_text(s.replace(f'[{n}]','[BANDS]').replace('layout(std140',f'const int BANDS = {n};\nlayout(std140',1));ok('shader_bind',d/'shader_bind')
   B.main(d,5);g=json.loads((d/'mesh3d.json').read_text())['godot_scene'];g['body']='Collar';B.godot_scene(d/'c.glb',g,None);self.assertEqual([c for c in A.GRADE['godot_scene'](d/'c.glb',g) if not c[3]],[])
 def test_everyday_words_find_skills(self):
  import context
  x=context.Index();e=context.everyday(x) or x;w=context.weights();hit=lambda f:sum(any(any(g in i.split('/',1)[1] for g in G) for i in e.rank(q,w)[:3]) for q,G in j(f));self.assertGreaterEqual(hit('harness/messy_requests.json'),18);self.assertGreaterEqual(hit('harness/sealed_requests_5.json'),17)
if __name__=='__main__':unittest.main()
