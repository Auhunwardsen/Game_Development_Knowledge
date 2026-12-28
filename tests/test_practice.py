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
