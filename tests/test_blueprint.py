"""Exercise the documented attachment command in a disposable game."""
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from harness import studio


class Commands(unittest.TestCase):
    def test_examples(self):
        doc = (studio.ROOT/'COMMANDS.md').read_text(encoding='utf8')
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)/'game with spaces'
            subprocess.run(['git','init','-q',game],check=True)
            with patch.multiple(studio,REGISTRY=Path(tmp)/'registry.json',QUEUE=Path(tmp)/'queue.md'), \
                    patch.dict(os.environ,AGENT_ROLE='retrain-curator'):
                for script in ('attach_game.py','harvest_lessons.py'):
                    line = re.search(r'^python '+re.escape(script)+r'\b.*$',doc,re.M)[0]
                    argv = shlex.split(line)[1:]
                    argv = [str(game) if arg=='$Game' else arg for arg in argv]
                    with patch.object(sys,'argv',argv):
                        runpy.run_path(str(studio.ROOT/script),run_name='__main__')
                self.assertTrue(studio.inbox_private(game))
                self.assertTrue(studio.QUEUE.is_file())

    def test_sync_usage(self):
        proc = subprocess.run([sys.executable,studio.H/'sync.py'],capture_output=True,text=True)
        self.assertNotEqual(proc.returncode,0)
        self.assertIn('usage:',proc.stderr)
        self.assertNotIn('Traceback',proc.stderr)
