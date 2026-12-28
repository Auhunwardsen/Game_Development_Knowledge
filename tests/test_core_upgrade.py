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
