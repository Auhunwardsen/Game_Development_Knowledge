"""Every broken twin in exams/twins, and the dirty pack for repair practice. The contract is in exams/twins/README.md."""
import importlib,importlib.util,json,pathlib,shutil,sys,tempfile,unittest
from unittest import mock
root=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(root/'exams'),str(root/'exams/twins')]
import run,grade_fps_slice as S,_dirty as D
SEEDS=(1,2,3);AREAS={**run.AREAS,'unity':('grade_unity','')};FFMPEG=('audio','video');BLENDER=('models','animations')
FILES=sorted(p for p in (root/'exams/twins').glob('*.py') if not p.name.startswith('_'))
def load(p):s=importlib.util.spec_from_file_location('twin_'+p.stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def area_of(kind):return next((a for a,(m,_) in AREAS.items() if kind in importlib.import_module(m).GRADE),None)
class Twins(unittest.TestCase):
 @classmethod
 def setUpClass(k):k.t=tempfile.TemporaryDirectory();k.addClassCleanup(k.t.cleanup);k.d=pathlib.Path(k.t.name);k.good={}
 def files(s,kind,area,seed):
  """Good file, brief and suffix. Only the good files of one kind are made, not the area's own twins."""
  g=importlib.import_module(AREAS[area][0]);m=importlib.import_module('make_'+area);d=s.d/f'{kind}{seed}'
  if (kind,seed) not in s.good:
   with mock.patch.dict(g.FAULTS,{k:{} for k in g.FAULTS}),mock.patch.dict(getattr(m,'MAKE',{})):
    if hasattr(m,'MAKE'):[m.MAKE.pop(k) for k in list(m.MAKE) if k!=kind]
    d.mkdir();m.main(d,seed)
   s.good[kind,seed]=json.loads((d/f'{area}.json').read_text())[kind]
  x=getattr(g,'EXT',{}).get(kind,AREAS[area][1]);return d/(kind+x),s.good[kind,seed],x,g.GRADE[kind]
 def one(s,m,good,brief,suffix,grade,stem,check):
  bad=lambda p:[c[0] for c in grade(p,brief) if not c[3]];out=s.d/f'{stem}--{m.__name__}{suffix}'
  R=grade(good,brief);s.assertIn(check,[c[0] for c in R],'no such check');s.assertEqual([c for c in R if not c[3]],[],'the good file fails');s.assertIs(bool(m.fault(good,brief)),False,'fault() is true on the good file')
  m.make(good,out,brief);s.assertIs(bool(m.fault(out,brief)),True,'fault() does not see the twin');F=bad(out);(s.assertIn if m.EXPECT=='caught' else s.assertNotIn)(check,F,'EXPECT is wrong')
  if hasattr(m,'repair'):fix=out.with_name(out.name.replace('--','--fixed_',1));m.repair(out,fix,brief);s.assertEqual(bad(fix),[],'repaired file');s.assertIs(bool(m.fault(fix,brief)),False,'fault() is still true after the repair')
 def test_every_twin_keeps_the_contract(s):
  s.assertTrue(FILES)
  for p in FILES:
   m=load(p);kind,*rest=m.CHECK.split('/');s.assertIn(m.EXPECT,('caught','missed'));s.assertGreater(len(m.WHY),20)
   if kind=='fps_slice':
    f=S.GOLD/rest[0]
    if f.suffix=='.ogg' and not shutil.which('ffmpeg'):continue
    with s.subTest(p.name):s.one(m,f,{},f.suffix,lambda q,b:S.grade(q),f.stem,rest[1])
    continue
   a=area_of(kind);s.assertIsNotNone(a,f'{p.name}: unknown kind {kind}');s.assertNotIn(a,BLENDER,f'{p.name}: {kind} needs Blender')
   if a in FFMPEG and not shutil.which('ffmpeg'):continue
   for seed in SEEDS:
    with s.subTest(p.name,seed=seed):good,b,x,g=s.files(kind,a,seed);s.one(m,good,b,x,g,f'{kind}{seed}',rest[0])
class Dirty(unittest.TestCase):
 def test_choice(s):
  seen=set()
  for i in range(300):
   F=D.choose(i);seen|={*F};s.assertIn(len(F),(2,3));s.assertEqual(F,D.choose(i));s.assertFalse([1 for a in F for b in F if a!=b and D.clash(a,b)])
  s.assertEqual(seen,{k for k in D.POOL if '.mp3' not in D.POOL[k][0] or shutil.which('ffmpeg')})
  for k in seen:s.assertEqual(D.choose(1,k)[0],k)
  with s.assertRaises(SystemExit):D.choose(1,'nothing')
 def test_key_is_true_and_outside(s):
  gold={p.name:p.read_bytes() for p in S.GOLD.iterdir()}
  with tempfile.TemporaryDirectory() as t:
   for seed,first in ((1,None),(2,'normal_green_inverted')):
    o=pathlib.Path(t).resolve()/f'p{seed}';F,key=D.dirty(o,seed,first);K=json.loads(key.read_text());s.assertEqual(key.parent,o.parent);s.assertEqual([x['fault'] for x in K],F);s.assertEqual({p.name for p in o.iterdir()}-set(gold),{x['file'] for x in K if x['file'].endswith('.mp3')})
    for x in K:
     if x['check']:s.assertIn(x['check'],[c[0] for c in S.grade(o/x['file']) if not c[3]],x)
     else:s.assertTrue(D.green_down(D.M.Edit(str((o/x['file']).with_suffix('')))))
    for p in o.iterdir():
     if p.name in gold and p.name not in {x['file'] for x in K}:s.assertEqual(p.read_bytes(),gold[p.name])
    with s.assertRaises(SystemExit):D.dirty(o,seed)
  s.assertEqual({p.name:p.read_bytes() for p in S.GOLD.iterdir()},gold)
if __name__=='__main__':unittest.main()
