"""The test runner itself: it must not lose a test, hide a failure or split a shared setup."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import run_test_group as R


def samples():
    """Made in a function, so that the normal run does not collect them."""
    class Plain(unittest.TestCase):
        def runTest(self):
            pass

    class Shared(Plain):
        @classmethod
        def setUpClass(cls):
            pass

    class Broken(unittest.TestCase):
        def runTest(self):
            self.fail('broken on purpose')

    class NeverStarts(unittest.TestCase):
        def run(self, result=None):
            return result

    return Plain, Shared, Broken, NeverStarts


def one(case):
    with mock.patch.object(R, '_TESTS', {case.id(): case}):
        return R._run_unit([case.id()])


class Runner(unittest.TestCase):
    def setUp(self):
        self.plain, self.shared, self.broken, self.never = samples()

    def test_every_test_is_in_exactly_one_group(self):
        found = {'m.A.a': self.plain(), 'm.A.b': self.plain(), 'm.B.a': self.shared(), 'm.B.b': self.shared(), R.APPS[0] + '.C.a': self.plain(), R.APPS[1] + '.a': self.plain()}
        groups = R.units(found, list(found))
        self.assertEqual(sorted(i for g in groups for i in g), sorted(found))
        self.assertIn(['m.B.a', 'm.B.b'], groups)  # one setup, one worker
        self.assertIn([R.APPS[0] + '.C.a', R.APPS[1] + '.a'], groups)  # one program session at a time
        self.assertEqual(len(groups), 4)

    def test_failures_and_lost_tests_are_reported(self):
        self.assertEqual(one(self.plain())[1], [])
        self.assertIn('broken on purpose', one(self.broken())[1][0][1])
        self.assertIn('never started', one(self.never())[1][0][1])

    def test_a_change_picks_the_tests_that_use_it(self):
        found = dict.fromkeys(('test_a.A.x', 'test_a.A.y', 'test_b.B.x', 'test_new.N.x'))
        table = dict(tests=['test_a.A', 'test_b.B'], files={'tools/a.py': [0], 'docs/one.md': [1], 'README.md': [0, 1]})
        pick = lambda *changed: R.select(found, changed, table)
        new = {'test_new.N.x'}  # not in the map yet, so it always runs
        self.assertEqual(pick('tools/a.py'), ({'test_a.A.x', 'test_a.A.y'} | new, []))
        self.assertEqual(pick('docs/two.md'), ({'test_b.B.x'} | new, []))  # a new file counts like its folder
        self.assertEqual(pick('tests/test_b.py'), ({'test_b.B.x'} | new, []))
        self.assertEqual(pick('elsewhere/x.bin'), (new, ['elsewhere/x.bin']))

    def test_the_recorded_map_names_real_tests(self):
        table = json.loads(R.MAP.read_text(encoding='utf-8'))
        self.assertGreater(len(table['tests']), 100)
        self.assertTrue(all(0 <= k < len(table['tests']) for v in table['files'].values() for k in v))
        users = {table['tests'][k] for k in table['files']['exams/grade_depth.py']}
        self.assertLessEqual({'test_geometry_and_baking.Depth', 'test_twins.Tracks.test_tier_a_track_3'}, users)

    def test_unknown_group_is_refused(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            R.main(['tier9'])


if __name__ == '__main__':
    unittest.main()
