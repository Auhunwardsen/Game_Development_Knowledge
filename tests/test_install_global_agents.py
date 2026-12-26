"""The global installer, tested only in temporary home folders."""
import contextlib, io, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import install_global_agents as I

SKILLS = sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md'))
FOLDERS = ['.agents/skills', '.claude/skills', '.gemini/skills', '.copilot/skills']
FILES = ['.claude/CLAUDE.md', '.codex/AGENTS.md', '.gemini/GEMINI.md']


def snapshot(home):
    o = {}
    for p in sorted(home.rglob('*')):
        o[p.relative_to(home).as_posix()] = ('link', os.readlink(p)) if p.is_symlink() else p.read_bytes() if p.is_file() else None
    return o


class InstallTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = pathlib.Path(t.name)
        try:
            os.symlink(self.home, self.home / 'probe', target_is_directory=True)
            I.remove(self.home / 'probe')
            self.links = True
        except (OSError, NotImplementedError):
            self.links = False

    def run_it(self, *a):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = I.main(['--home', str(self.home), *a])
        self.lines = out.getvalue().splitlines()
        return code

    def own_files(self):
        """A home that already holds the user's own instructions and skills."""
        texts = {FILES[0]: b'# Mine\r\nKeep this.\r\n', FILES[1]: 'no newline at the end \u00e9'.encode(), FILES[2]: b'\xef\xbb\xbfWith a BOM\n\n'}
        for f, b in texts.items():
            (self.home / f).parent.mkdir(parents=True, exist_ok=True)
            (self.home / f).write_bytes(b)
        mine = self.home / '.claude/skills/my-skill'
        mine.mkdir(parents=True)
        (mine / 'SKILL.md').write_text('mine')
        return texts

    def check(self, mode):
        for d in FOLDERS:
            for s in SKILLS:
                p = self.home / d / s
                self.assertTrue((p / 'SKILL.md').is_file(), p)
                self.assertEqual(p.is_symlink(), mode == 'symlink')
                self.assertEqual((p / 'SKILL.md').read_bytes(), (ROOT / 'skills' / s / 'SKILL.md').read_bytes())
        for f in FILES:
            t = (self.home / f).read_text(encoding='utf-8')
            self.assertEqual((t.count(I.START), t.count(I.END)), (1, 1), f)
            for w in ('/AGENTS.md', '/agents/ROUTING.md', '--brief', 'exams/map.json', ROOT.as_posix()):
                self.assertIn(w, t)

    def test_dry_run_changes_nothing(self):
        self.own_files()
        for more in ([], ['--mode', 'copy'], ['--uninstall']):
            before = snapshot(self.home)
            self.run_it('--dry-run', *more)
            self.assertEqual(snapshot(self.home), before)
        self.run_it('--dry-run')
        self.assertTrue(any(l.startswith('would link') for l in self.lines))
        self.assertTrue(any(l.startswith('would add the block') for l in self.lines))

    def test_install_twice_and_uninstall(self):
        for mode in ('copy', 'symlink'):
            if mode == 'symlink' and not self.links:
                continue
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                self.home = pathlib.Path(d)
                texts = self.own_files()
                before = snapshot(self.home)
                self.assertEqual(self.run_it('--mode', mode), 0)
                self.check(mode)
                once = snapshot(self.home)
                for f, b in texts.items():
                    self.assertTrue((self.home / f).read_bytes().startswith(b))
                self.assertEqual(self.run_it('--mode', mode), 0)
                self.assertEqual(self.lines, ['nothing to do'])
                self.assertEqual(snapshot(self.home), once)
                self.assertEqual(self.run_it('--uninstall'), 0)
                after = snapshot(self.home)
                for k, v in before.items():
                    self.assertEqual(after[k], v + b'\n' if k == FILES[1] else v, k)
                self.assertEqual({k for k, v in after.items() if v is not None}, {k for k, v in before.items() if v is not None})
                self.assertTrue((ROOT / 'skills' / SKILLS[0] / 'SKILL.md').is_file())

    def test_text_above_and_below_the_block_is_kept(self):
        f = self.home / FILES[0]
        f.parent.mkdir(parents=True)
        f.write_text(f'above\n\n{I.START}\nold text\n{I.END}\n\nbelow\n')
        self.run_it('--agents', 'claude', '--mode', 'copy')
        t = f.read_text()
        self.assertTrue(t.startswith('above\n\n' + I.START) and t.endswith(I.END + '\n\nbelow\n'))
        self.assertNotIn('old text', t)
        self.run_it('--agents', 'claude', '--uninstall')
        self.assertEqual(f.read_text(), 'above\n\nbelow\n')

    def test_repeated_blocks_become_one_and_broken_ones_are_left(self):
        f = self.home / FILES[0]
        f.parent.mkdir(parents=True)
        one = f'{I.START}\nx\n{I.END}\n'
        f.write_text(f'a\n\n{one}mid\n\n{one}z\n')
        self.run_it('--agents', 'claude', '--mode', 'copy')
        self.assertEqual(f.read_text(), f'a\n\n{I.block()}\nmid\nz\n')
        for bad in (f'a\n{I.START}\nuser text', f'{I.END}\nb\n{I.START}\n'):
            f.write_text(bad)
            self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 1)
            self.assertEqual(f.read_text(), bad)

    def test_users_own_skill_with_the_same_name(self):
        mine = self.home / '.claude/skills' / SKILLS[0]
        mine.mkdir(parents=True)
        (mine / 'SKILL.md').write_text('mine')
        self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 1)
        self.run_it('--uninstall')
        self.assertEqual((mine / 'SKILL.md').read_text(), 'mine')
        self.assertEqual([p.name for p in mine.parent.iterdir()], [SKILLS[0]])

    def test_edited_copy_is_not_deleted(self):
        self.run_it('--agents', 'agents', '--mode', 'copy')
        f = self.home / '.agents/skills' / SKILLS[0] / 'notes.md'
        f.write_text('my notes')
        self.assertEqual(self.run_it('--uninstall'), 1)
        self.assertEqual(f.read_text(), 'my notes')
        self.assertFalse((self.home / '.agents/skills' / SKILLS[1]).exists())

    def test_falls_back_to_copy_with_one_notice(self):
        with mock.patch.object(I.os, 'symlink', side_effect=OSError('privilege not held')):
            self.assertEqual(self.run_it(), 0)
        self.assertEqual(sum(l.startswith('notice:') for l in self.lines), 1)
        self.check('copy')

    def test_switching_mode_and_a_moved_clone(self):
        if not self.links:
            self.skipTest('links are blocked here')
        self.run_it('--mode', 'copy')
        self.run_it()
        self.check('symlink')
        p = self.home / '.agents/skills' / SKILLS[0]
        I.remove(p)
        os.symlink(self.home / 'old/Game_Development_Knowledge/skills' / SKILLS[0], p, target_is_directory=True)
        self.assertEqual(self.run_it(), 0)
        self.check('symlink')
        self.run_it('--mode', 'copy')
        self.check('copy')

    def test_skill_folder_linked_to_the_repository_is_never_deleted(self):
        if not self.links:
            self.skipTest('links are blocked here')
        (self.home / '.claude').mkdir()
        os.symlink(ROOT / 'skills', self.home / '.claude/skills', target_is_directory=True)
        before = snapshot(ROOT / 'skills' / SKILLS[0])
        for a in ([], ['--mode', 'copy'], ['--uninstall']):
            self.run_it('--agents', 'claude', *a)
        self.assertEqual(snapshot(ROOT / 'skills' / SKILLS[0]), before)

    def test_agent_choice_and_codex_folder(self):
        (self.home / '.codex/skills').mkdir(parents=True)
        self.run_it('--agents', 'codex', '--mode', 'copy')
        self.assertEqual({p.name for p in self.home.iterdir()}, {'.agents', '.codex'})
        self.assertTrue((self.home / '.codex/skills' / SKILLS[0] / 'SKILL.md').is_file())
        r = subprocess.run([sys.executable, str(ROOT / 'tools/install_global_agents.py'), '--home', str(self.home), '--agents', 'nobody'], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)


if __name__ == '__main__':
    unittest.main()
