"""Adversarial broken twins, dirty repair packs, FPS vertical-slice golden assets and six offline/online exam tracks.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_twins():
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
    return {'Twins': Twins, 'Dirty': Dirty}

for _cls_name, _cls_obj in _section_twins().items():
    _export = {'Twins': 'Twins', 'Dirty': 'Dirty'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_tracks():
    """The six test tracks: Tier A always runs offline; Tier B never pretends."""
    import contextlib,io,json,pathlib,random,sys,tempfile,unittest
    from unittest import mock
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'exams'))
    import run,toolbox
    NEW=('unreal','interchange','audiotech','audio_realism','shaders','systems','game_feel','ai_contracts','economy_save','netcode_contracts','story_ops','performance','pipeline','mesh3d','deformation_topology','depth','uv_forensics','lod_chain','bake_fidelity','vram_compression','runtime_budgets','character_rig','environment_kit','scene_budget','2d_ui','locomotion_camera','audio_systems','unity','lookdev','reference_pack')
    class Tracks(unittest.TestCase):
     def test_six_tracks_cover_every_area(self):
      self.assertEqual([t[0] for t in run.TRACKS],[1,2,3,4,5,6])
     def tier_a(self,track):
      """One track on a fresh brief; the others are left out so that each track is its own test and can run next to them."""
      with mock.patch.object(run,'TRACKS',(track,)):R=run.tier_a(random.randrange(10**6,10**9))
      M=json.loads((root/'exams/map.json').read_text());n,_,areas=track;self.assertEqual(set(R),{n});has_ff=bool(toolbox.find('ffmpeg'));rows,caught,planted=R[n]
      unexpected=[r for r in rows if r[1]!='PASS' and not (not has_ff and r[0] in ('audio','video') and r==(r[0],'SKIPPED','SKIPPED (ffmpeg not available)'))]
      self.assertEqual(unexpected,[]);self.assertGreaterEqual(len(rows),2);self.assertGreaterEqual(caught,1);self.assertEqual(caught,planted)
      G=[__import__(run.AREAS[a][0]) for a in areas if a in NEW]
      for k,_,_ in rows:
       if any(k.split('/')[0] in g.GRADE and k not in dict(getattr(g,'OFFLINE',[])) for g in G):self.assertTrue(k in M,k)
     def test_missing_programs_are_skipped_not_passed(self):
      with mock.patch.object(toolbox,'find',lambda n:None):R=run.tier_b()
      rows=[r for t in R.values() for r in t[0]];self.assertGreaterEqual(len(rows),12);self.assertTrue(all(len(t[0])>=1 for t in R.values()))
      for i,s,d in rows:self.assertEqual(s,'SKIPPED');self.assertRegex(d,r'^SKIPPED \(.+ not available\)$')
      self.assertIn('SKIPPED (UE_ROOT not available)',[r[2] for r in rows])
     def test_no_ffmpeg_skips_only_what_needs_it(self):
      with mock.patch.object(toolbox,'find',lambda n:None),mock.patch.object(run,'TRACKS',run.TRACKS[1:2]):rows,caught,planted=run.tier_a(11)[2] # only the audio track is looked at
      self.assertIn(('audio','SKIPPED','SKIPPED (ffmpeg not available)'),rows);self.assertGreaterEqual(sum(r[1]=='PASS' for r in rows),2);self.assertGreaterEqual(caught,1);self.assertFalse([r for r in rows if r[1]=='FAIL'])
     def test_a_crash_or_bad_file_is_a_fail(self):
      import grade_systems as G
      with mock.patch.object(G,'TIER_B',[dict(id='x/y',needs='ffmpeg',run=lambda w:1/0)]),mock.patch.object(toolbox,'find',lambda n:'here' if n=='ffmpeg' else None):self.assertIn(('x/y','FAIL',"ZeroDivisionError('division by zero')"),run.tier_b()[5][0])
      with tempfile.TemporaryDirectory() as d:
       for a in NEW:
        m=__import__(run.AREAS[a][0]);mk=__import__('make_'+a)
        if hasattr(mk,'briefs'):B=mk.briefs(3)
        else:
         with mock.patch.dict(m.FAULTS,{k:{} for k in m.FAULTS}):mk.main(pathlib.Path(d),3)
         B=json.loads((pathlib.Path(d)/f'{a}.json').read_text())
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
    for t in run.TRACKS:setattr(Tracks,f'test_tier_a_track_{t[0]}',lambda self,t=t:self.tier_a(t))
    return {'Tracks': Tracks}

for _cls_name, _cls_obj in _section_tracks().items():
    _export = {'Tracks': 'Tracks'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_fps_slice():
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
    return {'FpsSlice': FpsSlice}

for _cls_name, _cls_obj in _section_fps_slice().items():
    _export = {'FpsSlice': 'FpsSlice'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
