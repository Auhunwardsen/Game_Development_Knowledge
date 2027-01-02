"""Harness statistical gate, verification records, context pack, run evidence, critic rubrics and practice.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_harness():
    import json,os,pathlib,subprocess,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'exams')]
    import gate
    class Harness(unittest.TestCase):
     def test_gate_is_strict(self):
      w=lambda f,b,n=20:gate.better([0]*f+[1]*b+[1]*(n-f-b),[1]*f+[0]*b+[1]*(n-f-b))
      self.assertTrue(gate.accept(w(5,0),w(5,0),0)[0]);self.assertFalse(gate.accept(w(5,0),w(4,0),0)[0]) # 4 fixes can be luck
      self.assertFalse(gate.accept(w(9,0),w(9,1),0)[0]);self.assertFalse(gate.accept(w(9,1),w(9,0),0)[0]);self.assertFalse(gate.accept(w(9,0),w(9,0),1)[0])
      self.assertAlmostEqual(gate.reliability(8),.688,3);self.assertGreaterEqual(gate.reliability(59),.95);self.assertLess(gate.reliability(58),.95)
      self.assertLess(gate.two_groups(9,10,2,10),.01);self.assertGreater(gate.two_groups(6,10,5,10),.05)
     def test_records_hold(self):
      import verify
      self.assertEqual(verify.problems(),[])
     def test_context_pack(self):
      import context
      p=context.pack('footsteps sound the same, compare takes',8);self.assertIn('/non-repeating-footsteps',p);self.assertIn('Do not grade your own work',p);self.assertLess(len(p),7000)
      r=json.loads((root/'harness/retrieval.json').read_text());self.assertEqual(sum(r['tasks'].values()),len(json.loads((root/'harness/retrieval_tasks.json').read_text())))
      if r['learned_weights_adopted']:self.assertLess(r['learned_vs_equal']['p'],.05)
     def test_loop_refuses_bad_work_and_second_tries(self):
      with tempfile.TemporaryDirectory() as d:
       env=dict(os.environ,HARNESS_LOG=d+'/log.jsonl');run=lambda *a:subprocess.run([sys.executable,str(root/'harness/loop.py'),*a],env=env,capture_output=True,text=True)
       sys.path.insert(0,str(root/'exams'));import make_audio,numpy as np
       for good in (True,False):
        o=run('next','footsteps',sys.executable);self.assertEqual(o.returncode,0,o.stderr);self.assertNotIn('under 0.8',o.stdout);n=o.stdout.split()[2].rstrip(':');f=pathlib.Path(d)/f'{good}.wav';make_audio.save(f,make_audio.footsteps(np.random.default_rng(3),dict(takes=6),None if good else 'same_take_repeated'))
        r=run('submit',n,str(f),'test');self.assertEqual(r.returncode==0,good,r.stdout);self.assertNotEqual(run('submit',n,str(f),'test').returncode,0)
     def test_sync_pulls_first_and_never_promotes_failures(self):
      import shutil
      sh=shutil.which('sh')
      sh_ok=os.name!='nt' or (bool(sh) and subprocess.run([sh,'-c',':'],capture_output=True,text=True,errors='replace').returncode==0)
      if not sh_ok:
       import sync
       from unittest import mock
       calls=[]
       def fake_g(*a,ok=True):
        calls.append(a)
        if a==('remote',):return subprocess.CompletedProcess(a,0,'origin\n','')
        if a==('status','--porcelain'):return subprocess.CompletedProcess(a,0,'','')
        if a[:2]==('merge-base','--is-ancestor'):return subprocess.CompletedProcess(a,0,'','')
        if a==('branch','--show-current'):return subprocess.CompletedProcess(a,0,'run-a\n','')
        if a==('diff','--cached','--quiet'):return subprocess.CompletedProcess(a,1,'','')
        if a[:1]==('log',) or a[:1]==('rev-parse',):return subprocess.CompletedProcess(a,0,'abc1234\n','')
        return subprocess.CompletedProcess(a,0,'','')
       with mock.patch.object(sync,'g',fake_g),mock.patch.object(sync,'checks',return_value=[]):
        sync.main(['start','run-a']);self.assertIn(('fetch','origin'),calls);sync.main(['finish','ok'])
        self.assertIn(('push','origin','HEAD:refs/heads/learned/latest'),calls)
       calls.clear()
       with mock.patch.object(sync,'g',fake_g),mock.patch.object(sync,'checks',return_value=['tests']),self.assertRaises(SystemExit):
        sync.main(['finish','broken'])
       self.assertIn(('push','origin','HEAD:refs/heads/run-a'),calls)
       self.assertNotIn(('push','origin','HEAD:refs/heads/learned/latest'),calls)
       return
      with tempfile.TemporaryDirectory() as d:
       d=pathlib.Path(d);g=lambda w,*a:subprocess.run(['git','-C',str(w),'-c','user.name=t','-c','user.email=t@t',*a],check=True,capture_output=True,text=True).stdout.strip()
       subprocess.run(['git','init','-q','--bare',str(d/'r')],check=True)
       def clone(n):
        subprocess.run(['git','clone','-q',str(d/'r'),str(d/n)],check=True,capture_output=True);return d/n
       a=clone('a')
       for p in ('tests','tools','harness'):(a/p).mkdir()
       (a/'harness/sync.py').write_text((root/'harness/sync.py').read_text());(a/'tools/audit_repository.py').write_text('');(a/'harness/verify.py').write_text('');(a/'harness/gate.py').write_text('');ok='import unittest\nclass T(unittest.TestCase):\n def test(self):self.assertTrue(%s)\n';(a/'tests/test_x.py').write_text(ok%'True')
       (a/'.gitignore').write_text('__pycache__/\n');g(a,'add','-A');g(a,'commit','-qm','x');g(a,'push','-q','origin','HEAD:refs/heads/learned/latest','HEAD:refs/heads/main');b=clone('b');s=lambda w,*q:subprocess.run([sys.executable,str(w/'harness/sync.py'),*q],capture_output=True,text=True,env={**__import__('os').environ,'AGENT_ROLE':'retrain-curator'})
       (a/'reviewed.txt').write_text('merged');g(a,'add','reviewed.txt');g(a,'commit','-qm','review');g(a,'push','-q','origin','HEAD:refs/heads/main')
       for w,n in ((a,'run-a'),(b,'run-b')):
        if w==b:g(b,'checkout','-q','-B','learned/latest','origin/learned/latest')
        r=s(w,'start',n);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue((w/'reviewed.txt').is_file());(w/(n+'.txt')).write_text(n)
       self.assertEqual(s(a,'finish','a').returncode,0);r=s(b,'finish','b');self.assertEqual(r.returncode,0,r.stdout+r.stderr);files=g(d/'r','ls-tree','--name-only','learned/latest').split();self.assertIn('run-a.txt',files);self.assertIn('run-b.txt',files) # both runs kept
       top=g(d/'r','rev-parse','learned/latest');self.assertEqual(s(a,'start','run-c').returncode,0);(a/'tests/test_x.py').write_text(ok%'False');self.assertNotEqual(s(a,'finish','c').returncode,0);self.assertEqual(g(d/'r','rev-parse','learned/latest'),top);self.assertIn('run-c',g(d/'r','branch'))
    return {'Harness': Harness}

for _cls_name, _cls_obj in _section_harness().items():
    _export = {'Harness': 'Harness'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_core_upgrade():
    import json
    import subprocess
    import sys
    import tempfile
    import unittest
    from pathlib import Path
    from unittest.mock import patch
    from PIL import Image

    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(ROOT/'harness'))
    import brain_upgrade as brain
    import context
    import evidence
    import gate


    class CoreUpgrade(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.root = Path(tmp.name)

        def test_context(self):
            (self.root/'STYLE_GUIDE.md').write_text('# Draft\nCool light\n## Rejected\nOLD LOOK\n')
            (self.root/'approvals.json').write_text(json.dumps([
                dict(status=status,prompt=prompt) for status,prompt in
                [('approved','CURRENT'),('rejected','BAD'),('stale','OLD')]]))
            out = context.pack('sprite',profile='hd2d_rpg',project_dir=self.root)
            self.assertIn('## Active Profile',out)
            self.assertIn('PaperZD',out)
            self.assertIn('/ray-tracing-switches-in-5-9',out)
            self.assertNotIn('/ray-tracing-switches-in-5-9',context.pack('sprite'))
            self.assertIn('Cool light',out)
            self.assertIn('CURRENT',out)
            self.assertNotRegex(out,'BAD|OLD')
            for name in ('missing','../playbook'):
                with self.assertRaises(ValueError):
                    context.pack('sprite',profile=name)

        def test_boundary(self):
            self.assertEqual(gate.boundary('technical-artist',['Content/a','harness/context.py']),
                             ['harness/context.py'])

        def test_append(self):
            path = self.root/'evidence.jsonl'
            path.write_bytes(b'{"code":"previous"}\n')
            row = dict(source='ue59_run',kind='real_failure',asset_or_domain='audio/a',
                       symptom='cut',root_cause='timeout',mode='prototype',
                       domain='audio',project_profile='generic')
            self.assertTrue(evidence.add(row,path))
            self.assertTrue(path.read_bytes().startswith(b'{"code":"previous"}\n'))
            self.assertEqual(evidence.notes(path)[0]['domain'],'audio')
            with self.assertRaises(ValueError):
                evidence.add(dict(row,domain='unknown'),path)

        def test_visual_cli(self):
            shots = [self.root/f'{i}.png' for i in range(9)]
            for i,path in enumerate(shots):
                Image.new('RGB',(2,2),(i,0,0)).save(path)
            approval = self.root/'review.json'
            def check(ok=False):
                proc = subprocess.run([sys.executable,str(ROOT/'tools/gate.py'),'--approval',
                                       str(approval),*map(str,shots)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,0 if ok else 1,proc.stderr)
                result = json.loads(proc.stdout.splitlines()[0])
                self.assertEqual(result['visual_approved'],ok)
                return result
            result = check()
            self.assertTrue(result['artifacts_generated'])
            row = dict(human=True,reviewer='fixture',status='approved',asset_hash=result['asset_hash'])
            for change in [dict(state=' rejected '),dict(stage='STALE'),dict(approval='rejected'),dict(status='rejected'),dict(stale=True),dict(human=False),dict(asset_hash='old')]:
                approval.write_text(json.dumps(dict(row,**change)))
                check()
            approval.write_text(json.dumps(row))
            check(True)
            Image.new('RGB',(3,3)).save(shots[0])
            check()
            shots[0].unlink()
            self.assertFalse(check()['artifacts_generated'])

        def test_harvest(self):
            rows = [(dict(kind='real_failure',asset_or_domain=asset,root_cause='timeout',domain=d),False)
                    for d in evidence.DOMAINS for asset in ('a','b')]
            queue,_ = brain.harvest(rows,2)
            for d in evidence.DOMAINS:
                self.assertEqual(queue[d][0]['strikes'],2)
            one = rows[0][0]
            faults = [one,one,dict(one,status='stale',asset_or_domain='b'),
                      dict(one,status='rejected',asset_or_domain='c'),
                      dict(one,root_cause='story arc',seen=2),dict(one,root_cause='art style',seen=3)]
            queue,count = brain.harvest([(r,False) for r in faults],2)
            self.assertFalse(any(queue.values()))
            self.assertEqual(count,2)

        def test_worker_stages_and_curator_rechecks(self):
            (self.root/'retrieval_tasks.json').write_text('[]')
            (self.root/'retrieval.json').write_text(json.dumps(dict(tasks_sha256=brain.sha('[]'))))
            row = dict(kind='real_failure',domain='audio',asset_or_domain='mix',root_cause='clipping',seen=2)
            (self.root/'evidence.jsonl').write_text(json.dumps(row))
            with patch.object(brain,'H',self.root), patch.object(brain.subprocess,'run') as run:
                with patch.dict(brain.os.environ,AGENT_ROLE='technical-artist'):
                    brain.upgrade(None,2,True,queue_only=True)
                run.assert_not_called()
                path = self.root/'pending_candidates.json'
                self.assertFalse(path.exists())
                request = next((self.root/'local-private/milestones').glob('*-request.json'))
                self.assertNotIn('clipping',request.read_text())
                with patch.dict(brain.os.environ,AGENT_ROLE='retrain-curator'):
                    brain.upgrade(None,2,False)
                self.assertFalse(request.exists())
                self.assertTrue(path.exists())
                run.assert_called_once()

        def test_upgrade(self):
            import hashlib
            (self.root/'retrieval_tasks.json').write_text('[]')
            (self.root/'retrieval.json').write_text(json.dumps(dict(tasks_sha256=hashlib.sha256(b'[]').hexdigest())))
            log = self.root/'evidence.jsonl'
            log.write_text('')
            with patch.object(brain,'H',self.root), patch.object(brain.subprocess,'run') as run:
                brain.upgrade(None,2,False)
                run.assert_not_called()
                log.write_text('\n'.join(json.dumps(dict(kind='real_failure',domain=d,asset_or_domain=a,
                    root_cause='timeout')) for d in ('audio','performance','gameplay') for a in ('a','b')))
                brain.upgrade(None,2,False)
                run.assert_called_once()
                path = self.root/'pending_candidates.json'
                queue = next(iter(json.loads(path.read_text()).values()))
                self.assertEqual({d for d in queue if queue[d]}, {'audio','performance','gameplay'})
                brain.upgrade(None,2,False)
                run.assert_called_once()
                (self.root/'retrieval_tasks.json').write_text('[1]')
                brain.upgrade(None,2,False)
                self.assertIn('--learn',run.call_args_list[-2].args[0])
                self.assertTrue(run.call_args.args[0][-1].endswith('gate.py'))

        def test_project_logs(self):
            import hashlib
            (self.root/'retrieval_tasks.json').write_text('[]')
            (self.root/'retrieval.json').write_text(json.dumps(dict(tasks_sha256=hashlib.sha256(b'[]').hexdigest())))
            (self.root/'evidence.jsonl').write_text('')
            project = self.root/'local'
            project.mkdir()
            log = project/'retrain_candidates.jsonl'
            row = dict(kind='real_failure',domain='audio',root_cause='mixer timeout',seen=2,
                       asset_or_domain='scene',reusable=True)
            entries = [row,dict(row,root_cause='private costume design'),dict(row,root_cause='other',reusable=False)]
            log.write_text('\n'.join(map(json.dumps,entries)))
            with patch.object(brain,'H',self.root), patch.object(brain.subprocess,'run') as run:
                brain.upgrade(str(project),2,False)
                out = self.root/'pending_candidates.json'
                self.assertNotIn('private',out.read_text())
                self.assertEqual(len(next(iter(json.loads(out.read_text()).values()))['audio']),1)
                log.write_text(json.dumps(dict(row,status='stale')))
                brain.upgrade(str(project),2,False)
                self.assertEqual(json.loads(out.read_text()),{})
                brain.upgrade(str(project),2,True)
                self.assertEqual(run.call_count,3)
    return {'CoreUpgrade': CoreUpgrade}

for _cls_name, _cls_obj in _section_core_upgrade().items():
    _export = {'CoreUpgrade': 'CoreUpgrade'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_run_evidence():
    """Notes from real runs, the promotion gate and the two CC0 helpers. No network, no Blender."""
    import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
    from unittest import mock
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'harness/datasets'),str(root/'exams')]
    import app_guard,toolbox,evidence as E,extract_blender as X,fetch_cc0 as F,gate
    N=dict(date='2026-12-27',source='ue59_run',kind='real_failure',asset_or_domain='props/crate',symptom='Metal looks black',root_cause='Lumen stayed off without shader model 6',verified_fix=None,mode='shipping',seen=1)
    class Notes(unittest.TestCase):
     def test_shipped_file_is_clean(s):
      s.assertEqual([w for x in E.notes() for w in E.wrong(x)],[]);s.assertTrue(E.rounds());s.assertTrue(all('source' not in x for x in E.rounds()))
     def test_bad_notes_are_refused(s):
      s.assertEqual(E.wrong(N),[])
      for k,v in (('source','web'),('kind','idea'),('mode','easy'),('symptom','two\nlines'),('symptom',''),('root_cause','x'*301),('symptom','see C:\\Users\\me\\a.txt'),('verified_fix','mail me@example.com'),('root_cause','from sealed_requests_9.json'),('seen',0),('seen',True),('date','today')):s.assertTrue(E.wrong({**N,k:v}),(k,v))
      s.assertTrue(E.wrong({k:v for k,v in N.items() if k!='mode'}));s.assertTrue(E.wrong({**N,'log':'x'}))
     def test_add_writes_one_line_once(s):
      with tempfile.TemporaryDirectory() as d:
       p=pathlib.Path(d)/'e.jsonl';p.write_text('{"seed": 1, "code": "a"}\n');s.assertTrue(E.add(N,p));s.assertFalse(E.add({**N,'date':None},p));s.assertRaises(ValueError,E.add,{**N,'mode':'x'},p);s.assertEqual(len(p.read_text().splitlines()),2);s.assertEqual((len(E.rounds(p)),len(E.notes(p))),(1,1))
     def test_one_fluke_is_never_ready(s):
      n=lambda a,**k:{**N,'asset_or_domain':a,**k};G=E.clusters([n('props/a'),n('props/a'),n('props/a')]);s.assertEqual([(g['assets'],g['ready']) for g in G],[(1,False)],'the same asset three times is one asset')
      s.assertTrue(E.clusters([n('props/a'),n('props/b'),n('props/c',root_cause='Lumen stayed off, shader model 6 missing')])[0]['ready']);s.assertEqual(len(E.clusters([n('props/a'),n('props/b',root_cause='Green channel flipped on import')])),2)
      s.assertFalse(E.clusters([n('props/a',seen=50)])[0]['ready'],'only a measured set may count many assets');s.assertTrue(E.clusters([n('props/set',source='cc0_extract',kind='craft_pattern',seen=14)])[0]['ready'])
     def test_prune_finds_twins_and_dead_checks(s):
      l=dict(id='a',do='Keep one seam where nobody looks.',check='mesh/x');L=[l,dict(l,id='b'),dict(l,id='c',do='Something else entirely here',check='gone/check'),dict(l,id='d',do='Third unrelated piece of advice',check='exams/none.py')];s.assertEqual([i for i,_ in E.prune(L,{'mesh/x':{}})],['b','c','d']);L[1]['status']='retired';s.assertEqual([i for i,_ in E.prune(L,{'mesh/x':{}})],['c','d'])
    class Gate(unittest.TestCase):
     def test_text_must_pay_for_itself(s):
      g=dict(fixed=8,broke=0,p=.004);s.assertTrue(gate.accept(g,g,0,cost=80)[0]);s.assertFalse(gate.accept(g,g,0,cost=81)[0]);h=dict(fixed=50,broke=0,p=1e-9);s.assertFalse(gate.accept(h,h,0,cost=121)[0]);s.assertFalse(gate.accept(g,dict(g,p=.2),0)[0]);s.assertFalse(gate.accept(g,g,1)[0]);s.assertFalse(gate.accept(g,dict(g,broke=1),0)[0])
     def test_workers_only_add_notes(s):
      s.assertEqual(gate.boundary('asset-toolchain',[gate.NOTES,'harness/playbook.json']),['harness/playbook.json']);old='{"code": "a"}\n';j=json.dumps
      s.assertEqual(gate.added_notes(old,old+j(N)+'\n','asset-toolchain'),[]);s.assertTrue(gate.added_notes(old,j(N)+'\n'));s.assertTrue(gate.added_notes(old,old+'junk\n'));s.assertTrue(gate.added_notes(old,old+j({**N,'kind':'x'})+'\n'));s.assertTrue(gate.added_notes(old,old+old,'asset-toolchain'));s.assertEqual(gate.added_notes(old,old+old,'retrain-curator'),[])
     def test_craft_never_becomes_a_limit(s):
      L=[dict(id='soft-edges',layer='B',came_from='x')];s.assertEqual(gate.layers(L,{'exams/grade_a.py':'nothing'}),[]);s.assertTrue(gate.layers(L,{'exams/grade_a.py':"x['soft-edges']"}));s.assertTrue(gate.layers([dict(id='q',layer='B')],{}));P=json.loads((root/'harness/playbook.json').read_text(encoding='utf-8'))['lessons'];s.assertGreaterEqual(sum(l.get('layer')=='B' for l in P),5);s.assertFalse([l['id'] for l in P if l.get('layer')=='B' and l['status']=='adopted' and not l.get('evidence')])
     def test_mining_code_leaves_sealed_files_alone(s):s.assertEqual(gate.sealed({f:(root/f).read_text(encoding='utf-8') for f in gate.MINERS}),[]);s.assertTrue(gate.sealed({'a.py':"open('harness/sealed_requests_2.json')"}))
    class Reference(unittest.TestCase):
     A={**{f'box_0{i}':dict(type=2,authors={'Someone':'All'},categories=['props','containers'],polycount=900,download_count=i) for i in (1,2)},'fern':dict(type=2,categories=['plants','containers'],polycount=900,download_count=99),'huge':dict(type=2,categories=['tools'],polycount=9e6,download_count=9),'saw':dict(type=2,authors={'Someone':'All'},categories=['tools'],polycount=800,download_count=1),'hdri':dict(type=0,categories=['tools'],polycount=800,download_count=5)}
     def test_varied_choice(s):s.assertEqual(F.choose(s.A,9),['box_02','saw'])
     def test_refusals(s):
      with mock.patch.object(F.urllib.request,'urlopen',side_effect=AssertionError('opened')):
       for u in ('http://api.polyhaven.com/x','https://example.com/x','https://dl.polyhaven.org.example.com/x','file:///etc/passwd'):s.assertRaises(F.FetchError,F.get,u)
       for a in (['--asset','saw','--out',str(root/'docs')],['--count','16'],['--asset','saw'],['--out','x']):
        with s.assertRaises(SystemExit):F.main(a)
       s.assertRaises(F.FetchError,F.inside,root,'../x')
      s.assertNotIn('@',F.AGENT)
     def test_one_retry(s):
      n=[]
      def no(*a,**k):n.append(1);raise OSError('down')
      with mock.patch.object(F.urllib.request,'urlopen',no),mock.patch.object(F.time,'sleep',lambda t:0),s.assertRaises(F.FetchError):F.get('https://api.polyhaven.com/x')
      s.assertEqual(len(n),2)
     def web(s,body=b'abc',size=3):
      i=dict(blend={'1k':{'blend':dict(url='https://dl.polyhaven.org/a',size=size,md5=hashlib.md5(b'abc').hexdigest())}},gltf={});s.got=[]
      def get(u,limit=0):
       if 'api.' in u:return json.dumps(s.A if 'type=models' in u else i).encode()
       s.got.append(u);return body
      t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);s.tmp=pathlib.Path(t.name)
      for p in (mock.patch.object(F,'get',get),mock.patch.object(F.tempfile,'tempdir',t.name),mock.patch.object(F.time,'sleep',lambda n:0)):p.start();s.addCleanup(p.stop)
     def left(s):return list(s.tmp.rglob('*'))
     def test_a_study_leaves_nothing(s):
      s.web()
      with F.study(2) as d:s.assertEqual([p.read_bytes() for p in d.rglob('*.blend')],[b'abc']*2)
      s.assertEqual(s.left(),[])
      for e in (ValueError,KeyboardInterrupt,SystemExit):
       with s.assertRaises(e):
        with F.study(2) as d:s.assertTrue(list(d.rglob('*.blend')));raise e
       s.assertEqual(s.left(),[],e)
     def test_a_bad_download_leaves_nothing(s):
      s.web(b'xyz')
      with s.assertRaisesRegex(F.FetchError,'checksum'):
       with F.study(1):pass
      s.assertEqual(s.left(),[])
     def test_sizes_are_checked_first(s):
      for size in (F.MAX_FILE+1,F.MAX_ALL):
       s.web(size=size)
       with s.assertRaisesRegex(F.FetchError,'too large'):
        with F.study(2):pass
       s.assertEqual((s.got,s.left()),([],[]))
     def test_old_study_folders_are_swept(s):
      import os
      s.web();a,b,c=(s.tmp/n for n in (F.PREFIX+'old',F.PREFIX+'new','other'))
      for p in (a,b,c):p.mkdir()
      for p in (a,c):os.utime(p,(1,1))
      F.sweep();s.assertEqual(set(s.left()),{b,c})
     def test_one_asset(s):
      s.web();d=s.tmp/'scene';F.main(['--asset','saw','--out',str(d)]);s.assertEqual(len(list(d.rglob('*.blend'))),1);s.assertEqual(json.loads(next(d.rglob('*.source.json')).read_text())['license'],'CC0');s.assertRaises(SystemExit,F.main,['--asset','nothing','--out',str(d)])
     def test_blender_result_or_crash_deletes_the_props(s):
      for code in (0,1,'crash'):
       s.web();seen=[]
       def run(cmd,*a,**k):
        d=pathlib.Path(cmd[cmd.index('--dir')+1]);seen.append((len(list(d.rglob('*.blend'))),'--anonymous' in cmd))
        if code=='crash':raise app_guard.AppBlocked('opened meanwhile')
        return code,'assets 2'
       with mock.patch.object(toolbox,'find',lambda n:'blender'),mock.patch.object(app_guard,'check',lambda a:None),mock.patch.object(app_guard,'run',run):
        if code=='crash':
         with s.assertRaises(SystemExit):X.main(['--cc0','2','--out','y'])
        else:s.assertEqual(X.main(['--cc0','2','--out','y']),code)
       s.assertEqual((seen,s.left()),([(2,True)],[]))
     def test_no_binary_is_tracked(s):
      s.assertFalse(F.allowed(root/'docs'));s.assertTrue(F.allowed(root/'lab/local_ingest'));s.assertEqual(subprocess.run(['git','ls-files','lab/local_ingest'],cwd=root,capture_output=True,text=True).stdout,'')
     def test_summary_keeps_building_habits_only(s):
      o=lambda n,k:dict(name=n,objects=k,loose_parts=9,parts_large=1,parts_middle=3,parts_small=5,triangles=10,flat_faces=0,uv_layers=1,uv_outside_tile=0,texels_per_m_at_1k=5,texel_ratio_p90_p10=1,modifier_stacks=[['BEVEL','WEIGHTED_NORMAL']],bevel_modifiers=1,bevel_widths=1,custom_normals=1,scale_applied=True,gltf_maps=['a_arm_1k.jpg'],materials=[dict(principled=True,color='map',rough='map',metal='constant',normal='map',ao_in_color=False,packed=False,rough_spread=.2,rough_tag=True)])
      r=X.summary([o('a',1),o('b',3)]);s.assertEqual((r['stacks'],r['ranges']['objects'],r['packed_in_gltf'],r['three_part_sizes']),([[['BEVEL','WEIGHTED_NORMAL'],2]],[1,2.,3],1.,1.));b=json.loads((root/'harness/craft_baseline.json').read_text(encoding='utf-8'));s.assertEqual(set(b['summary']),set(r));s.assertFalse([k for k in b['summary'] if k in('colors','roughness','normal_strength','wear')])
     def test_no_blender_is_skipped_and_an_open_one_blocks(s):
      a=['--dir','x','--out','y']
      with mock.patch.object(toolbox,'find',lambda n:None),s.assertRaisesRegex(SystemExit,'SKIPPED'):X.main(a)
      with mock.patch.object(toolbox,'find',lambda n:'blender'),mock.patch.object(app_guard,'processes',lambda:[('UnrealEditor.exe',5)]),mock.patch.object(app_guard.subprocess,'Popen',side_effect=AssertionError('started')),s.assertRaisesRegex(SystemExit,'BLOCKED'):X.main(a)
    return {'Notes': Notes, 'Gate': Gate, 'Reference': Reference}

for _cls_name, _cls_obj in _section_run_evidence().items():
    _export = {'Notes': 'Notes', 'Gate': 'Gate', 'Reference': 'Reference'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_critic_rubrics():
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
    return {'Rubrics': Rubrics, 'Records': Records}

for _cls_name, _cls_obj in _section_critic_rubrics().items():
    _export = {'Rubrics': 'Rubrics', 'Records': 'Records'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_practice():
    import unittest
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from harness import practice as p


    class Practice(unittest.TestCase):
        def test_interaction_twins(self):
            self.assertEqual({}, p.interactions())
            self.assertFalse(p.aligned([], 60, 1, False))

        def test_distinct_failures_and_recovery(self):
            a = dict(seed=1, failures={'mix balance':'audio'})
            history = p.remember({}, [a, a])
            self.assertFalse(p.candidates(history)['audio'])
            history = p.remember(history, [dict(a, seed=2)])
            self.assertEqual(2, p.candidates(history)['audio'][0]['strikes'])
            history = p.remember(history, [dict(seed=1, failures={})])
            self.assertIn('1', history)
            self.assertFalse(p.candidates(history)['audio'])

        def test_fixed_interactions_are_one_incident(self):
            fault = {'interaction/late_pulse':'gameplay'}
            history = p.remember({}, [], fault)
            self.assertEqual(history['fixed'], fault)
            self.assertFalse(p.candidates(p.remember(history, [], fault))['gameplay'])
            self.assertFalse(p.remember(history, [], {})['fixed'])

        def test_domain_mapping(self):
            key = 'game-mechanics/state-machines'
            self.assertEqual(p.drill_domains([key])[key], 'gameplay')
            with self.assertRaises(ValueError):
                p.drill_domains(['no-such-drill'])

        def test_no_engine_no_credit(self):
            self.assertEqual('BLOCKED', p.unreal({}))

        def test_clean_cases_do_not_evict_regressions(self):
            history = p.remember({'1': {'fault':'audio'}}, [
                dict(seed=i, failures={}) for i in range(2, 40)])
            self.assertEqual(['1'], list(history))

        def test_version_and_failed_suite(self):
            with TemporaryDirectory() as folder:
                root = Path(folder)
                editor = root / 'Binaries/Linux/UnrealEditor-Cmd'
                version = root / 'Build/Build.version'
                project = root / 'Practice.uproject'
                for file in (editor, version, project):
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.touch()
                env = dict(UE_EDITOR=str(editor), UE_PROJECT=str(project), UE_SUITES='Demo')
                with patch('grade_unreal.run_suites', return_value={'Demo': (False, 'failed')}) as run:
                    version.write_text('{"MajorVersion":5,"MinorVersion":8}')
                    self.assertEqual('BLOCKED', p.unreal(env))
                    run.assert_not_called()
                    version.write_text('{"MajorVersion":5,"MinorVersion":9}')
                    self.assertEqual('FAIL', p.unreal(env))
                    run.assert_called_once()
    return {'Practice': Practice}

for _cls_name, _cls_obj in _section_practice().items():
    _export = {'Practice': 'Practice'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
