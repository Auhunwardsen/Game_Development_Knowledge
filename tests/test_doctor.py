import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'harness'))
import doctor as d


class Doctor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.report = d.Report()

    def codes(self):
        return {i['code'] for i in self.report.issues}

    def test_deep(self):
        out = d.retrieve('combat sprite camera lighting','hd2d_rpg')
        self.assertIn('## Concepts',out)
        self.assertIn('Rule:',out)
        self.assertIn(' -> skills/',out)
        self.assertIn('/SKILL.md',out)
        self.assertIn('/references/',out)

    def test_context_output_is_utf8_on_a_non_utf8_locale(self):
        # Windows defaults stdout to the ANSI code page (cp1252); a UTF-8 reader must still decode it.
        import subprocess
        r = subprocess.run([sys.executable,str(ROOT/'harness/context.py'),'combat sprite camera lighting','--deep'],
                           capture_output=True,env={**__import__('os').environ,'PYTHONUTF8':'0'})
        self.assertEqual(r.returncode,0)
        r.stdout.decode('utf-8')
        self.assertIn('1K–2K'.encode('utf-8'),r.stdout)

    def test_missing_dossier(self):
        key = 'game-dev/new/unused'
        with patch.object(d.context,'Index') as index, patch.object(d.context,'everyday',return_value=None), \
                patch.object(d.context,'ReferenceIndex') as refs, patch.object(d.context,'dossiers',return_value=['missing/SKILL.md']), \
                patch.object(d.proof,'records',return_value=({}, {}, {'nodes':[dict(id=key,title='unused')]})):
            index.return_value.c = {key:{}}
            index.return_value.x.ids = []
            index.return_value.P = []
            index.return_value.rank.return_value = [str(i) for i in range(8)]+[key]
            refs.return_value.rows = []
            d.knowledge(self.report)
        self.assertTrue({'BROKEN_DOSSIER','UNREACHABLE_CONCEPT'} <= self.codes())

    def test_missing_proof(self):
        rule = dict(id='bad',area='plans',status='adopted',check='plan/missing',updated='2026-01-01')
        d.skills(self.report,[rule],{'plan/missing':{}},dict(latest={},rounds=[dict(date='2025-01-01')]),False)
        self.assertIn('STALE_VERIFICATION',self.codes())
        self.assertIn('UNVERIFIED_SKILL',self.codes())
        self.assertTrue(any('twin' in i['subject'] for i in self.report.issues))
        self.assertTrue(any('paired' in i['subject'] for i in self.report.issues))

    def test_roles(self):
        d.roles(self.report)
        self.assertNotIn('ROLE_MISMATCH',self.codes())
        with patch.object(d.gate,'WORKERS',tuple(w for w in d.gate.WORKERS if w!='technical-artist')):
            d.roles(self.report)
        self.assertIn('ROLE_MISMATCH',self.codes())

    def test_query(self):
        (self.root/'doctor_queries.json').write_text(json.dumps([dict(prompt='x',must_include=['needed'],must_not_include=['forbidden'])]))
        with patch.object(d,'retrieve',return_value='header\nforbidden'):
            d.project_checks(self.report,self.root,'hd2d_rpg')
        self.assertEqual(sum(i['code']=='QUERY_MISMATCH' for i in self.report.issues),2)

    def test_project(self):
        for name in ('Content','Config'):
            (self.root/name).mkdir()
        (self.root/'STYLE_GUIDE.md').write_text('draft')
        (self.root/'x.uproject').write_text(json.dumps(dict(EngineAssociation='4.0')))
        (self.root/'Config/Game.ini').write_text('AssetPath=missing.png')
        (self.root/'jobs.json').write_text('[{"status":"rejected"}]')
        (self.root/'x.png').write_bytes(b'new')
        (self.root/'visual_approval.json').write_text(json.dumps(dict(status='approved',artifact='x.png',
            asset_hash=hashlib.sha256(b'old').hexdigest())))
        d.project_checks(self.report,self.root,'hd2d_rpg')
        self.assertTrue({'STALE_APPROVAL','ENGINE_MISMATCH','PLUGIN_MISMATCH','BROKEN_CONFIG_PATH','INACTIVE_ENTRY'} <= self.codes())

    def test_proof_and_budget(self):
        rule = next(r for r in d.load(d.H/'playbook.json')['lessons'] if r['status']=='adopted')
        self.assertTrue(d.proof.paired(dict(rule,dossier='a'*50000)))
        self.assertFalse(d.proof.paired(dict(rule,do='a'*50000)))
        evidence = dict(rule['evidence'],regressions=['broken'])
        self.assertFalse(d.proof.paired(dict(rule,evidence=evidence)))
        evidence = dict(rule['evidence'],held_out=dict(rule['evidence']['held_out'],p=0))
        self.assertFalse(d.proof.paired(dict(rule,evidence=evidence)))

class LookupChoices(unittest.TestCase):
    def test_shared_titles_offer_every_id_and_roundtrip(self):
        nodes = {'game-dev/area/'+str(i): {'title':'Shared','parent':'game-dev/area'} for i in range(12)}
        ranker = type('Ranker', (), dict(ids=list(nodes), rank=lambda self,q,w:list(nodes)))()
        choices = d.context.choices('Shared',nodes,None)
        self.assertEqual(set(choices),set(nodes))
        last = list(nodes)[-1]
        self.assertNotIn(last,d.context.select(ranker,'Shared',{},nodes))
        self.assertEqual(d.context.select(ranker,last,{},nodes)[0],last)
        self.assertEqual(d.context.choices('Unknown',nodes,None),{})

    def test_reference_choice_uses_source_and_exact_id(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            items = root/'datasets/items'
            items.mkdir(parents=True)
            rows = [dict(id=str(i),kind='fact',q='Shared',path='file'+str(i)) for i in range(12)]
            (items/'sample.jsonl').write_text('\n'.join(map(json.dumps,rows)))
            with patch.object(d.context,'H',root):
                refs = d.context.ReferenceIndex()
            self.assertEqual(len(refs.rank('Shared',4)),4)
            menu = d.context.choices('Shared',{},refs)
            self.assertEqual(menu['ref:11'],'file11')
            self.assertEqual(refs.rank('ref:11',1)[0]['id'],'11')
