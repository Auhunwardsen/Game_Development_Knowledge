import unittest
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

    def test_no_engine_no_credit(self):
        self.assertEqual('BLOCKED', p.unreal({}))

    def test_clean_cases_do_not_evict_regressions(self):
        history = p.remember({'1': {'fault':'audio'}}, [
            dict(seed=i, failures={}) for i in range(2, 40)])
        self.assertEqual(['1'], list(history))
