"""A saved Creator Studio scene must reload with everything that was saved."""
from pathlib import Path
import re
import unittest

SOURCE = (Path(__file__).resolve().parents[1] / "tools" / "gdk_creator.py").read_text(encoding="utf-8")


def block(name):
    start = SOURCE.index(f"  function {name}(")
    return SOURCE[start:SOURCE.index("\n  }\n", start)]


class CreatorSceneReload(unittest.TestCase):
    def test_every_exported_field_is_restored(self):
        exported = set(re.findall(r"^      (\w+):", block("buildCreatorProjectJson"), re.M))
        self.assertTrue({"totalFrames", "textures", "vfxEmitters", "audioCues", "customAudio"} <= exported)
        loader = block("applyCreatorProject")
        for key in exported - {"gdk_creator_version", "project_meta"}:  # page identity, not scene state
            self.assertRegex(loader, rf"d\.{key}\b|'{key}'", key)

    def test_both_import_paths_share_the_loader(self):
        self.assertEqual(SOURCE.count("            applyCreatorProject(d);"), 2)

    def test_scanned_textures_survive_reload_and_undo(self):
        self.assertIn("delete out.scanGlTex", block("reviveSceneObject"))
        self.assertIn("d.objects.map(reviveSceneObject)", block("applySnapshot"))


if __name__ == "__main__":
    unittest.main()
