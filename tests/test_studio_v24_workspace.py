"""V24 integration: retain V23 handlers/data and verify the new workspace routes."""
from pathlib import Path
from html.parser import HTMLParser
import re,json,unittest,tempfile,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
class Extract(HTMLParser):
    def __init__(self,html):
        super().__init__();self.ids={};self.duplicates=[];self.feed(html)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);ident=a.get('id')
        if ident:
            if ident in self.ids:self.duplicates.append(ident)
            self.ids[ident]=(tag,{k:v for k,v in attrs if k.startswith('on')})
def payload(s):
    return json.loads(re.search(r'const STUDIO\s*=\s*(\{[^\n]+\});',s)[1])
class WorkspaceV24(unittest.TestCase):
    def test_release_preserves_v23_controls_and_data(self):
        old=(ROOT/'Game_Knowledge_Studio_V23.html').read_text();new=(ROOT/'Game_Knowledge_Studio_V24.html').read_text()
        a,b=Extract(old),Extract(new)
        self.assertEqual(b.duplicates,[])
        for k,v in a.ids.items():self.assertEqual(b.ids.get(k),v,k)
        data=payload(new);original=payload(old);self.assertEqual(data.pop('animation_preview_pair'),{'clip':'slide_trace.json','model':'crate_animated.glb'})
        self.assertEqual(data['initial_room'],'anim');data['initial_room']=original['initial_room'];self.assertEqual(data,original)
        self.assertIn('body class="studio-wide"',new)
        for k in ('animOrbitCanvas','animTimeline','animTimelineTracks','animViewPreset','animFocus','studioOverviewDialog','studioLayout'):
            self.assertIn(k,b.ids)
    def test_generated_script_and_dock_contract(self):
        src=(ROOT/'Game_Knowledge_Studio_V24.html').read_text()
        css=(ROOT/'tools/studio_ui/studio_v24.css').read_text()
        self.assertIn('"outliner viewport inspector"',css)
        self.assertIn('grid-template-areas:"heading" "viewport" "timeline" "outliner" "inspector"',css)
        self.assertIn('overflow-x:auto',css)
        self.assertIn('if(cv.hidden){publishAnimFrame(c);return;}',src)
        self.assertIn("if(active()&&typeof drawAnim==='function')drawAnim()",src)
        with tempfile.TemporaryDirectory() as d:
            js=Path(d)/'generated.js';js.write_text(re.search(r'<script>(.*)</script>',src,re.S)[1]);subprocess.run(['node','--check',str(js)],check=True,capture_output=True)
