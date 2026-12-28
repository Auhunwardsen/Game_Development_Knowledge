import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'harness'),str(ROOT/'tools')]
import context
import doctor
import install_hooks
import milestone_hook as hook
import register_tool
import tool_registry as registry


class Milestones(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='game test ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git('init', '--quiet', '--separate-git-dir', str(self.root/'history.git'), '.')
        self.git('config','user.name','Test')
        self.git('config','user.email','test@example.invalid')

    def git(self, *args):
        return subprocess.check_output(['git','-C', str(self.root), *args], text=True)

    def commit(self, message):
        self.git('commit','--quiet','--allow-empty','-m', message)
        return hook.detect(self.root)

    def test_wip(self):
        self.assertIsNone(self.commit('wip'))
        start = time.monotonic()
        result = subprocess.run([sys.executable,hook.__file__,'--project-dir',self.root],
                                capture_output=True, check=True)
        elapsed = time.monotonic()-start
        print('WIP seconds',round(elapsed,4))
        self.assertEqual((result.stdout,result.stderr), (b'',b''))
        self.assertLess(elapsed, .2)

    def test_checkbox_and_uncheck(self):
        file = self.root/'MILESTONES.md'
        file.write_text('- [ ] jump\n')
        self.git('add',file.name)
        self.assertIsNone(self.commit('plan'))
        file.write_text('- [x] jump\n')
        self.git('add',file.name)
        self.assertEqual(self.commit('done'), 'milestone')
        brain, doctor_cmd = hook.commands(self.root, 'milestone')
        self.assertNotIn('--force', brain)
        self.assertIn('--incremental', doctor_cmd)
        self.assertNotIn('--verify-skills', doctor_cmd)
        file.write_text('- [ ] jump\n')
        self.git('add',file.name)
        self.assertIsNone(self.commit('undo'))

    def test_full(self):
        for prefix in ('final:', 'release:'):
            mode = self.commit(prefix+' done')
            self.assertEqual(mode, 'final')
            brain, doctor_cmd = hook.commands(self.root, mode)
            self.assertIn('--force', brain)
            self.assertIn('--verify-skills', doctor_cmd)
        for prefix in ('slice:', 'milestone:'):
            self.assertEqual(self.commit(prefix+' done'), 'milestone')

    def test_final_checkbox_priority(self):
        for name in ('CHECKLIST.md','TODO.md'):
            (self.root/name).write_text('- [X] FINAL cut\n')
            self.git('add',name)
            self.assertEqual(self.commit('slice: finished'), 'final')

    def test_preserve_and_execute_hook(self):
        path = self.root/'history.git/hooks/post-commit'
        path.parent.mkdir(parents=True,exist_ok=True)
        original = b'#!/bin/sh\necho previous >> ran\n'
        path.write_bytes(original)
        for _ in range(2):
            self.assertEqual(install_hooks.install(self.root), path)
        self.assertTrue(path.read_bytes().startswith(original))
        self.assertEqual(path.read_bytes().count(install_hooks.MARK), 1)
        self.commit('ordinary')
        self.assertEqual((self.root/'ran').read_text().strip(), 'previous')

    def test_moved_backup_hook_runs(self):
        game = self.root/'nested'
        subprocess.run(['git','init','--quiet',game],check=True)
        dest = game/'.git/hooks/post-commit'
        dest.parent.mkdir(parents=True,exist_ok=True)
        old = b'#!/bin/sh\necho ran >> original.log\nexit 0\n'
        dest.write_bytes(old)
        install_hooks.install(game)
        backup = dest.with_name('post-commit.before-game-knowledge')
        self.assertEqual(backup.read_bytes(),old)
        self.assertIn(b'dirname',dest.read_bytes())
        lines = dest.read_bytes().splitlines(keepends=True)
        lines[1] = ("'"+backup.as_posix()+"' \"$@\"\n").encode()
        dest.write_bytes(b''.join(lines))
        moved = self.root/'moved with spaces'
        game.rename(moved)
        install_hooks.install(moved)
        subprocess.run(['git','-C',moved,'-c','user.name=test','-c','user.email=test@example.invalid',
                        'commit','-q','--allow-empty','-m','ordinary'],check=True)
        self.assertEqual((moved/'original.log').read_text().strip(),'ran')

    def test_background_wrapper_and_local_profile(self):
        hub = self.root/'sandbox/harness'
        hub.mkdir(parents=True)
        (hub/'profiles').mkdir()
        (hub/'profiles/demo.json').write_text('{}')
        script = hub/'milestone_hook.py'
        script.write_bytes(Path(hook.__file__).read_bytes())
        (hub/'brain_upgrade.py').write_text("print('REVIEW REQUIRED')\n")
        (hub/'doctor.py').write_text("import json, sys\nprint(json.dumps(dict(ok=True, argv=sys.argv)))\n")
        with patch.object(install_hooks,'HOOK',script):
            install_hooks.install(self.root,'demo')
        self.commit('final: done')
        folder = self.root/'history.git/gdk/milestones'
        for _ in range(100):
            paths = list(folder.glob('*-final.json'))
            if paths and paths[0].stat().st_size:
                break
            time.sleep(.05)
        self.assertTrue(paths)
        report = json.loads(paths[0].read_text())
        self.assertTrue(report['queued'])
        self.assertFalse(report['blocked'])
        self.assertIn('--verify-skills',report['doctor']['argv'])
        self.assertIn('demo',report['doctor']['argv'])

    def test_disconnect_does_not_abort(self):
        result = subprocess.run([sys.executable,hook.__file__,'--project-dir',self.root/'absent'],
                                capture_output=True, check=True)
        self.assertIn(b'BLOCKED', result.stderr)


class Registry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        f = Path(tmp.name)/'toolbox.json'
        f.write_text('[]')
        p = patch.object(registry,'FILE',f)
        p.start()
        self.addCleanup(p.stop)
        self.row = dict(id='DemoPlugin', kind='ue_plugin', engines=['unreal'],
                        when_to_use='spline polish', detect_path=str(f), status='verified')

    def test_discovery(self):
        register_tool.register(dict(self.row, skill_path='skills/game-creation-toolchain/SKILL.md'))
        pack = context.pack('spline polish',deep=True)
        self.assertIn('## Available Tools & Plugins',pack)
        self.assertIn('DemoPlugin',pack)
        self.assertIn((ROOT/'skills/game-creation-toolchain/SKILL.md').read_text(encoding='utf8'),pack)
        with self.assertRaises(ValueError):
            register_tool.register(self.row)
        self.assertEqual(len(registry.read()),1)

    def test_invalid_skill_and_missing_command(self):
        row = dict(self.row, skill_path='missing/SKILL.md',detect_cmd='missing-example-tool --version')
        del row['detect_path']
        registry.FILE.write_text(json.dumps([row]))
        report = doctor.Report()
        registry.audit(report)
        self.assertEqual({i['code'] for i in report.issues},{'BROKEN_TOOL_SKILL','MISSING'})
        self.assertFalse(report.result()['ok'])

    def test_empty_path_and_wrong_type_are_missing(self):
        row = dict(self.row,kind='asset_source',detect_path='$TEST_EMPTY_VAULT')
        with patch.dict(registry.os.environ,TEST_EMPTY_VAULT=''):
            self.assertFalse(registry.detected(row))
        self.assertFalse(registry.detected(dict(row,detect_path=str(registry.FILE))))
        self.assertTrue(registry.detected(dict(row,detect_path=str(registry.FILE.parent))))

    def test_failed_probe(self):
        with patch('shutil.which',return_value=sys.executable), patch('subprocess.run') as run:
            run.return_value.returncode = 1
            self.assertFalse(registry.detected({'detect_cmd':'demo --version'}))

    def test_invalid_and_unverified(self):
        for status in ('candidate','deprecated'):
            register_tool.register(dict(self.row,id=status,status=status))
        self.assertEqual(registry.section('spline polish',False)[1],'No matching verified tools.')
        with self.assertRaises(ValueError):
            register_tool.register(dict(self.row,kind='unexpected'))
        with self.assertRaises(ValueError):
            register_tool.register(dict(self.row,detect_cmd='bad; command'))
        self.assertEqual(len(registry.read()),2)
