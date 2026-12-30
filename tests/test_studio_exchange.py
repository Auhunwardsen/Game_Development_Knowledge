"""Offline contract tests; actual browser coverage is in the optional UI smoke script."""
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'tools/studio_ui'


class StudioExchange(unittest.TestCase):
    def test_catalog(self):
        catalog = json.loads((UI/'catalog.json').read_text())
        self.assertGreaterEqual(len(catalog), 15)
        self.assertGreaterEqual(len({a['category'] for a in catalog}), 8)
        self.assertEqual(len(catalog), len({a['name'] for a in catalog}))
        for item in catalog:
            self.assertTrue(all(item[k] for k in ('name','provider','category','license','formats','url','rights','description')))
            for k in ('url','rights'):
                self.assertEqual(urlparse(item[k]).scheme,'https')
    def test_generated_page_and_script(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            out=root/'studio.html'
            subprocess.run([sys.executable,str(ROOT/'tools/gdk_studio.py'),'--project-dir',td,'--out',str(out),'--studio','exchange'],check=True,capture_output=True)
            html=out.read_text()
            for room in ('anim','model','audio','sprite','lighting','level','exchange','designer','motion'):
                self.assertIn(f'id="room-{room}"',html)
                self.assertIn(f'id="tab-{room}"',html)
            ids=re.findall(r'\bid="([^"]+)"',html)
            self.assertEqual(len(ids),len(set(ids)))
            script=(UI/'exchange.js').read_text()
            self.assertIn(script,html)
            for id_ in set(re.findall(r"\$\('([^']+)'\)",script)):
                self.assertIn(id_,ids)
            self.assertIn('training_approved:false',script)
            self.assertNotIn('innerHTML',script)
            self.assertIn('crypto.subtle.digest',script)
            self.assertIn('viewport',html)
    @unittest.skipIf(sys.platform == 'win32', '<script> is not a legal directory name on Windows')
    def test_script_escaped_project_name(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/'<script>';root.mkdir()
            out=Path(td)/'studio.html'
            subprocess.run([sys.executable,str(ROOT/'tools/gdk_studio.py'),'--project-dir',str(root),'--out',str(out),'--studio','exchange'],check=True,capture_output=True)
            text=out.read_text()
            self.assertIn(r'\u003cscript>',text)
