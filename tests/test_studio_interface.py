"""V4 shell contracts preserve V3 controls, room handlers and offline runtime."""
from html.parser import HTMLParser
from pathlib import Path
import json, re, shutil, subprocess, sys, tempfile, unittest
ROOT=Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.ids={};self.duplicate=[];self.scripts=[];self.in_script=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='script': self.in_script=True
        if 'id' in a:
            if a['id'] in self.ids:self.duplicate.append(a['id'])
            self.ids[a['id']]={'tag':tag,'handlers':{k:v for k,v in a.items() if k.startswith('on')}}
    def handle_endtag(self,tag):
        if tag=='script': self.in_script=False
    def handle_data(self,d):
        if self.in_script:self.scripts.append(d)
class InterfaceContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.out=Path(cls.tmp.name)/'studio.html'
        subprocess.run([sys.executable,str(ROOT/'tools/gdk_studio.py'),'--project-dir',cls.tmp.name,'--studio','all','--out',str(cls.out)],check=True,capture_output=True)
        cls.html=cls.out.read_text();cls.p=Parser();cls.p.feed(cls.html)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_v3_controls_and_handlers_preserved(self):
        old=json.loads((ROOT/'tests/fixtures/studio_v3_contract.json').read_text())
        self.assertEqual(len(old),224)
        for id_,contract in old.items():self.assertEqual(self.p.ids.get(id_),contract,id_)
        self.assertFalse(self.p.duplicate)
    def test_shell_structure(self):
        self.assertEqual(self.p.ids['studioQuickDialog']['tag'],'dialog')
        for name in ['studioNavigation','studioNavToggle','studioDensity','studioCurrentRoom','studioQuickSearch','studioQuickResults','studioQuickOpen','studioQuickClose']:self.assertIn(name,self.p.ids)
        self.assertEqual({i for i in self.p.ids if i.startswith('room-')},{'room-'+x for x in ('anim','model','audio','sprite','lighting','level','exchange','designer','motion','narrative')})
        self.assertIn('aria-controls="studioNavigation"',self.html)
        self.assertIn('aria-labelledby="studioQuickTitle"',self.html)
    @unittest.skipUnless(shutil.which('node'),'node unavailable')
    def test_generated_script_syntax(self):
        js=Path(self.tmp.name)/'all.js';js.write_text('\n'.join(self.p.scripts))
        subprocess.run(['node','--check',str(js)],check=True,capture_output=True)
    def test_responsive_and_no_network_dependencies(self):
        css=(ROOT/'tools/studio_ui/interface.css').read_text()
        self.assertIn('@media(max-width:760px)',css)
        self.assertIn('prefers-reduced-motion',css)
        self.assertNotRegex(css,r'@import|url\(')
        self.assertNotRegex(self.html,r'<script[^>]+src=')
