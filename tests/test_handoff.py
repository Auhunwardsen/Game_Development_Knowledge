"""The handoff check passes a good file and catches each way a handoff goes bad."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import handoff as h


class Handoff(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        h.new(self.dir)
        self.good = (self.dir/h.NAME).read_text(encoding='utf-8')

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.dir), '-c', 'user.name=t', '-c', 'user.email=t@localhost', *args],
                       check=True, capture_output=True)

    def test_repository_handoff_and_rule(self):
        self.assertEqual(h.check(ROOT), [])
        self.assertIn('HANDOFF.md', (ROOT/'AGENTS.md').read_text(encoding='utf-8')[:1400])

    def test_every_tool_is_sent_to_the_one_rule_file(self):
        rules = (ROOT/'AGENTS.md').read_text(encoding='utf-8')
        for name in ('CLAUDE.md', 'GEMINI.md', '.github/copilot-instructions.md', '.aider.conf.yml'):
            text = (ROOT/name).read_text(encoding='utf-8')
            self.assertIn('AGENTS.md', text)
            self.assertLess(len(text), 200, name+' must stay a pointer')
            self.assertIn(name, rules)
        self.assertIn('skills/creator-studio/SKILL.md', rules[:2200])

    def test_new_file_passes_and_is_never_overwritten(self):
        self.assertEqual(h.check(self.dir), [])
        with self.assertRaises(FileExistsError):
            h.new(self.dir)

    def test_broken_twins(self):
        for bad in (self.good.replace('Updated:', 'When:'), self.good.replace('## Next\n- None.', '## Next\n'),
                    self.good.replace('## Blocked', '## Other'), self.good+'x'*h.LIMIT):
            self.assertTrue(h.problems(bad, False))
        (self.dir/h.NAME).unlink()
        self.assertTrue(h.check(self.dir))

    def test_private_details_fail_only_in_the_public_file(self):
        for secret in ('G:\\Games\\x', 'C:/Users/x', '/home/x', 'a.b@example.com'):
            self.assertTrue(h.problems(self.good+secret, True), secret)
            self.assertEqual(h.problems(self.good+secret, False), [])
        self.assertEqual(h.problems(self.good+'https://github.com/a/b', True), [])

    def test_branch_without_an_update_is_stale(self):
        self.git('init', '-q', '-b', 'main')
        self.git('add', '.')
        self.git('commit', '-qm', 'start')
        self.git('checkout', '-qb', 'work')
        self.assertEqual(h.check(self.dir, 'main'), [])
        (self.dir/'a.txt').write_text('a')
        self.git('add', '.')
        self.git('commit', '-qm', 'work')
        self.assertTrue(h.check(self.dir, 'main'))
        (self.dir/h.NAME).write_text(self.good+'- a.txt added\n', encoding='utf-8')
        self.git('commit', '-qam', 'handoff')
        self.assertEqual(h.check(self.dir, 'main'), [])


if __name__ == '__main__':
    unittest.main()
