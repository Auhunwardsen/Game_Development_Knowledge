from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from harness import studio as s
from attach_game import attach


class PortableGame(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.game = Path(folder.name)/'Game with spaces'
        subprocess.run(['git','init','-q',self.game],check=True)
        registry = patch.object(s,'REGISTRY',Path(folder.name)/'projects.json')
        registry.start()
        self.addCleanup(registry.stop)

    def test_portable_game_context(self):
        attach(self.game,dict(engine='godot',version='4.4',style='2d',genre='platformer',
                              perspective='side view',implementation='GDScript',roles=['gameplay']))
        link = (self.game/s.LINK).read_bytes()
        self.assertNotIn(str(s.ROOT).encode(),link)
        hub = Path(s.git(self.game,'config','--local','--get','gameknowledge.hub'))
        command = [sys.executable,'-B',hub/'harness/context.py']
        def run(*args):
            return subprocess.run(command+list(args),cwd=self.game,capture_output=True,encoding='utf8')
        result = run('--catalog')
        self.assertEqual(result.returncode,0,result.stderr)
        for pattern in ('skills/*/SKILL.md','skills-combined/SKILL.md','agents/roles/*.md','.claude/agents/*.md','roles/technical-artist.md'):
            for path in hub.glob(pattern):
                self.assertIn(path.relative_to(hub).as_posix(),result.stdout.splitlines())
        for role in s.read(hub/'harness/studio.json')['roles']:
            self.assertIn(role+' — ',result.stdout)
        task = ('jump controls','--project-dir','.', '--roles')
        result = run(*task,'ui','qa')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('godot 4.4',result.stdout)
        self.assertIn('ui — ',result.stdout)
        self.assertIn('qa — ',result.stdout)
        self.assertNotIn('gameplay — ',result.stdout)
        self.assertNotIn('10 GB',result.stdout)
        self.assertNotEqual(run(*task,'unknown').returncode,0)
        self.assertEqual((self.game/s.LINK).read_bytes(),link)

    def test_check_local_hub_without_global_install(self):
        attach(self.game,dict(engine='custom',version='1',style='3d',genre='puzzle',
                              perspective='first person',implementation='Lua',roles=['systems']))
        (self.game/'STYLE_GUIDE.md').write_text('Engine: custom 1')
        def check():
            return subprocess.run([sys.executable,'-B',s.H/'doctor.py','--project-dir','.', '--incremental'],
                                  cwd=self.game,check=True,capture_output=True,text=True).stdout
        self.assertNotIn('AGENT_POINTER',check())
        s.git(self.game,'config','--local','--unset','gameknowledge.hub')
        self.assertIn('AGENT_POINTER',check())
        attach(self.game,{})
        self.assertNotIn('AGENT_POINTER',check())
