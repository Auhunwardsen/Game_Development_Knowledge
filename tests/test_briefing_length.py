"""A briefing stays under its limit, and only optional text is cut."""
from pathlib import Path
import sys
import unittest
from unittest import mock
R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'harness'), str(R / 'tools')]
import context

LONG = 'export skinned glb from blender to unreal with cloth, hair, IK and motion matching'


class BriefingLength(unittest.TestCase):
    def test_a_long_request_is_cut_to_the_limit_and_keeps_every_rule(self):
        with mock.patch.object(context, 'fit', lambda text: text):
            whole = context.pack(LONG)
        short = context.pack(LONG)
        self.assertGreater(len(whole), context.LIMIT)
        self.assertLessEqual(len(short), context.LIMIT)
        rules = lambda text: [line for line in text.splitlines() if 'Rule:' in line or 'Test:' in line or 'skills/' in line and not line.startswith('- ')]
        self.assertEqual(rules(whole), rules(short))
        self.assertIn('## Official references', short)
        self.assertIn('Do not grade your own work', short)

    def test_a_short_briefing_is_left_alone(self):
        self.assertEqual(context.fit('## Hints, not proven yet\n- keep me\n'), '## Hints, not proven yet\n- keep me\n')

    def test_rules_are_never_cut_to_make_it_fit(self):
        text = '## Concepts\n' + '- Rule: keep\n' * 1000
        self.assertTrue(context.fit(text).startswith(text))
        self.assertIn('over the limit', context.fit(text))


if __name__ == '__main__':
    unittest.main()
