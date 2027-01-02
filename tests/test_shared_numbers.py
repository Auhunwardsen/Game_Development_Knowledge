"""Numbers shared by checks and guides agree, and a long guide can be read in parts."""
import json
from pathlib import Path
import sys
import unittest
R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / 'tools'))


def wrong(numbers, read):
    return [f"{n['id']} ({n['value']}): {file} no longer says {text!r}" for n in numbers for file, text in n['places'] if text not in read(file)]


class SharedNumbers(unittest.TestCase):
    def setUp(self):
        self.numbers = json.loads((R / 'docs/shared_numbers.json').read_text(encoding='utf-8'))['numbers']
        self.read = lambda f: (R / f).read_text(encoding='utf-8')

    def test_every_place_states_the_shared_number(self):
        self.assertEqual(wrong(self.numbers, self.read), [])

    def test_a_changed_limit_is_reported(self):
        loose = lambda f: self.read(f).replace('slide>.01', 'slide>.02')
        self.assertEqual([x.split(' (')[0] for x in wrong(self.numbers, loose)], ['foot slide'])


class GuideParts(unittest.TestCase):
    def test_only_the_matching_part_and_the_other_headings(self):
        from search_knowledge import inside
        guide = R / 'docs/AAA_DISCIPLINE_PIPELINES.md'
        found, rest = inside(guide, 'bow sound for the archer')
        self.assertTrue(any('Audio' in h for h, *_ in found))
        self.assertTrue(any('Narrative' in h for h in rest))
        self.assertLess(sum(len(x) for *_, x in found), guide.stat().st_size / 3)

    def test_line_numbers_point_at_the_text(self):
        from search_knowledge import parts
        text = (R / 'docs/RIG_TAXONOMY.md').read_text(encoding='utf-8')
        lines = text.splitlines()
        for _, line, block in parts(text):
            self.assertEqual(lines[line - 1], block.splitlines()[0])

    def test_unknown_words_find_nothing(self):
        from search_knowledge import inside
        self.assertEqual(inside(R / 'docs/SAVED_WORKFLOWS.md', 'zzqx')[0], [])


if __name__ == '__main__':
    unittest.main()
