"""The canonical Creator Studio is one document with integrated workspace DOM."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
from tools.build_creator_studio import CATEGORIES


class DashboardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.iframes = 0
        self.roots = set()
        self.ids = set()
        self.duplicates = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "iframe":
            self.iframes += 1
        if a.get("id") in ("creator-app", "studio-app"):
            self.roots.add(a["id"])
        if a.get("id"):
            if a["id"] in self.ids:
                self.duplicates.append(a["id"])
            self.ids.add(a["id"])


class CreatorDashboard(unittest.TestCase):
    def test_one_document_and_shared_workspace_navigation(self):
        page = (ROOT / "Creator_Studio.html").read_text(encoding="utf-8")
        parsed = DashboardParser()
        parsed.feed(page)
        self.assertEqual(parsed.iframes, 0)
        self.assertEqual(parsed.roots, {"creator-app", "studio-app"})
        self.assertEqual(parsed.duplicates, [])
        self.assertEqual(page.count('class="category-tab"'), 5)
        self.assertIn("@scope (#creator-app)", page)
        self.assertIn("@scope (#studio-app)", page)
        self.assertIn("window.setCreatorWorkspace = setWorkspace", page)
        self.assertIn("window.showRoom(key,document.getElementById('studio_tab-'+key))", page)
        self.assertIn("document.getElementById(String(id).startsWith('studio_')?id:'studio_'+id)", page)
        self.assertIn("<h1>Model &amp; Part Inspector</h1>", page)
        self.assertIn("<h1>Clip Animator</h1>", page)
        self.assertIn("<h1>Audio Mixer</h1>", page)
        self.assertIn('class="studio-patch-details"', page)
        self.assertIn(".studio-patch-details:not([open])>.card{display:none!important}", page)
        self.assertIn("overflow-y:auto!important;overflow-x:hidden!important", page)
        self.assertIn("details:not([open])>:not(summary){display:none!important}", page)

        shell = (ROOT / "tools" / "build_creator_studio.py").read_text(encoding="utf-8")
        self.assertIn('aria-controls="workspace-panel" tabindex=', shell)
        self.assertIn('role="tabpanel" aria-labelledby="category-tab-0"', shell)
        self.assertIn('aria-controls="${{app}}-app" tabindex=', shell)
        self.assertIn("function bindTabKeys(list,selector)", shell)
        for key in ("ArrowLeft", "ArrowRight", "Home", "End"):
            self.assertIn(key, shell)
        self.assertIn("tabs[next].focus();tabs[next].click()", shell)
        self.assertIn("panel.setAttribute('aria-labelledby',tab.id)", shell)
        self.assertIn("window.openCreatorStudioWorkspace=(app,key)=>", shell)
        self.assertIn("window.openCreatorStudioWorkspace=(app,key)=>", page)

        regular = (ROOT / "studio" / "modules" / "regular_workspace.html").read_text(encoding="utf-8")
        routes = [(category, label, app, key) for category, items in CATEGORIES for label, app, key in items]
        self.assertEqual(len(routes), 17)
        self.assertIn("workspaces across 5 production layers", regular)
        for category, label, app, key in routes:
            route = f"['{category}','{app}','{key}','{label}'"
            self.assertIn(route, regular, route)
            self.assertIn(route, page, route)

        for feature in ("Image Asset Scanner", "data-ws=\"model\"", "data-ws=\"scan\"",
                        "studio_room-anim", "studio_room-model", "studio_room-audio",
                        "studio_room-sprite", "studio_room-lighting", "studio_room-exchange",
                        "studio_room-designer", "studio_room-motion", "studio_room-narrative",
                        "studio_room-level"):
            self.assertIn(feature, page, feature)


if __name__ == "__main__":
    unittest.main()
