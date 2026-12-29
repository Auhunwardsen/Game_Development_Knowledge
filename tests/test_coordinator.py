import tomllib
import unittest
from pathlib import Path

from harness import coordinator as c
from harness.project_setup import pointers
from tests import test_gdk

ROOT=Path(__file__).resolve().parents[1]


class Coordination(unittest.TestCase):
    def test_catalog(self):
        teams=c.profiles()
        self.assertEqual(len(teams),10)
        names=[k for team in teams.values() for k in team['profiles']]
        self.assertEqual(len(names),len(set(names)))
        self.assertGreaterEqual(len(names),60)
        self.assertTrue(set(c.DEFAULTS.values())<=set(names))
        for team in teams.values():
            self.assertTrue((ROOT/'skills'/team['skill']/'SKILL.md').is_file())
            role=team['role']+'.md'
            self.assertTrue(any((ROOT/p/role).exists() for p in ['roles','agents/roles']))

    def test_attack(self):
        plan=c.plan('Create a two-handed sword attack',['combat'])
        self.assertTrue(plan['integration_required'])
        self.assertIn('IK/FK Specialist',c.render(plan))
        self.assertIn('contact or miss',plan['events'])
        self.assertTrue(set(c.ATTACK)<=set(k for item in plan['assignments'] for k in item['checks']))
        self.assertNotIn('Knowledge Curator',c.render(plan))

    def test_small_task(self):
        plan=c.plan('jump controls',['gameplay'])
        self.assertFalse(plan['integration_required'])
        self.assertEqual([a['lead'] for a in plan['assignments']],['Gameplay Director','QA Director'])

    def test_local_agents(self):
        files=dict(pointers())
        for lead in ['production-coordinator','qa-director','character-director']:
            name='gdk-'+lead
            data=tomllib.loads(files[f'.codex/agents/{name}.toml'])
            if lead!='character-director':
                self.assertEqual(data['sandbox_mode'],'read-only')
            self.assertIn(name,files[f'.claude/agents/{name}.md'])
        self.assertFalse(any('curator' in name for name in files))


class Integration(unittest.TestCase):
    setUp=test_gdk.Game.setUp
    cli=test_gdk.Game.cli
    commit=test_gdk.Game.commit
    # Reuse the temporary game harness without duplicating its tests.
    def test_shared_review(self):
        import re
        from harness.project_setup import setup
        setup(self.root,self.args)
        self.commit()
        out=self.cli('task','jump controls and audio','--maker','Builder',
                     '--only','gameplay-and-controls/player-control/movement-controllers/tick-rate-independent-jump')
        key=re.search(r'Task (\w+) \|',out)[1]
        self.assertIn('Audio Director',self.cli('show',key))
        evidence=['--reviewer','Tester','--evidence','Played the recorded jump','--check','Run the jump fixture']
        self.cli('grade',key,'gameplay-and-controls/player-control/movement-controllers/tick-rate-independent-jump',
                 '--verdict','pass',*evidence)
        self.assertIn('--integration',self.cli('review',key,*evidence,ok=False))
        self.cli('review',key,*evidence,'--integration','Jump sounded once and cancelled jump stayed silent')
        self.assertIn('FINISHED',self.cli('finish',key))
