import contextlib
import importlib.util
import io
import json
import pathlib
import sys
import tempfile
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
for folder in ('tools', 'harness'):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))

import package_skills as pkg
import skill_gate
import tool_registry


class SingleSourceOfTruthTests(unittest.TestCase):
    def test_integration_contract_holds_canonical_coordinate_and_asset_tables(self):
        contract = (ROOT / 'docs/INTEGRATION_CONTRACT.md').read_text(encoding='utf-8')
        for token in (
            '## Coordinates, units and normal maps',
            '## Universal asset and data invariants',
            '| glTF 2.0 |',
            '| Godot 4 |',
            '| Unity |',
            '| Unreal Engine 5 |',
            '| Blender |',
            '| OpenUSD |',
            '| BVH |',
            'MikkTSpace',
            'ORM/ARM',
            '-1.0 dBTP',
        ):
            self.assertIn(token, contract)

        downstream = (
            'docs/GAME_CREATION_TOOLCHAIN.md',
            'docs/domains/character-pipeline.md',
            'docs/STUDIO_CHARTER.md',
            'docs/TECHNICAL_STANDARD.md',
            'skills/game-creation-toolchain/SKILL.md',
            'skills/game-development-systems/SKILL.md',
            'skills/human-animation/SKILL.md',
            'skills/multimodal-modeling/SKILL.md',
        )
        for rel in downstream:
            text = (ROOT / rel).read_text(encoding='utf-8')
            self.assertIn('INTEGRATION_CONTRACT.md', text, rel)
            self.assertNotIn('| Format or tool | Handedness |', text, rel)
            self.assertNotIn('| Space | Hand, up, forward, unit |', text, rel)

    def test_duplicate_skill_reference_jsons_removed_and_virtually_packaged(self):
        removed = (
            'skills/game-development-systems/references/category-registry.json',
            'skills/game-creation-toolchain/references/tool-registry.json',
            'skills/game-creation-toolchain/references/training-plan.json',
            'skills/multimodal-modeling/references/training-plan.json',
        )
        for rel in removed:
            self.assertFalse((ROOT / rel).exists(), rel)

        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp)
            pkg.package(out)
            combined = pkg.package_combined(out)

            with zipfile.ZipFile(out / 'game-development-systems.skill') as zf:
                self.assertEqual(
                    zf.read('game-development-systems/references/category-registry.json'),
                    (ROOT / 'research/category-registry.json').read_bytes(),
                )
            with zipfile.ZipFile(out / 'multimodal-modeling.skill') as zf:
                self.assertEqual(
                    zf.read('multimodal-modeling/references/training-plan.json'),
                    (ROOT / 'research/multimodal-training-plan.json').read_bytes(),
                )
            with zipfile.ZipFile(out / 'game-creation-toolchain.skill') as zf:
                self.assertEqual(
                    zf.read('game-creation-toolchain/references/training-plan.json'),
                    (ROOT / 'research/toolchain-training-plan.json').read_bytes(),
                )
                merged_reg = json.loads(
                    zf.read('game-creation-toolchain/references/tool-registry.json').decode('utf-8')
                )
                self.assertEqual(merged_reg['canonical_toolbox'], 'harness/toolbox.json')
                self.assertEqual(len(merged_reg['tracks']), 12)
                self.assertEqual(merged_reg['verified_toolbox'], tool_registry.read())

            with zipfile.ZipFile(combined) as zf:
                names = set(zf.namelist())
                for expected in (
                    'game-development-suite/modules/game-development-systems/references/category-registry.json',
                    'game-development-suite/modules/game-creation-toolchain/references/tool-registry.json',
                    'game-development-suite/modules/game-creation-toolchain/references/training-plan.json',
                    'game-development-suite/modules/multimodal-modeling/references/training-plan.json',
                ):
                    self.assertIn(expected, names)

    def test_gate_scripts_resolve_canonical_research_files_on_disk(self):
        for name, rel, loader in (
            ('wave_gate', 'skills/game-development-systems/scripts/wave_gate.py', 'load_registry'),
            ('reference_gate', 'skills/multimodal-modeling/scripts/reference_gate.py', 'load_plan'),
        ):
            spec = importlib.util.spec_from_file_location(name, ROOT / rel)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            data = getattr(mod, loader)()
            self.assertIsInstance(data, dict)
            self.assertTrue(data)

    def test_unified_toolbox_covers_headless_engines_interchange_shaders_and_audio(self):
        rows = tool_registry.read()
        ids = {item['id'] for item in rows}
        for required in (
            'Godot',
            'UnrealEditorCmd',
            'Blender',
            'gltf-validator',
            'gltf-transform',
            'usdchecker',
            'assimp',
            'glslangValidator',
            'spirv-val',
            'dxc',
            'naga',
            'RenderDoc',
            'FFmpeg',
            'ffprobe',
            'SoX',
            'FluidSynth',
            'PureData',
            'Inkpot',
            'Mutable',
            'MetaHumanCharacter',
            'MPFB2',
        ):
            self.assertIn(required, ids)
        tracks = {
            x['id']
            for x in json.loads((ROOT / 'research/toolchain-registry.json').read_text(encoding='utf-8'))['tracks']
        }
        for item in rows:
            if 'track' in item:
                self.assertIn(item['track'], tracks, item['id'])

    def test_merged_standard_rows_eliminate_overlap_and_preserve_audit_compatibility(self):
        std = skill_gate.standard()
        for retired, target in skill_gate.MERGED.items():
            self.assertNotIn(retired, std)
            self.assertIn(target, std)

        # Ensure merged leaf skills now have exactly one standard row each
        by_skill = {}
        for key, item in std.items():
            if 'skill' in item:
                by_skill.setdefault(item['skill'], []).append(key)
        for unique_leaf in (
            'worlds-and-level-development/environments-architecture-terrain/every-part-reaches-the-ground',
            'rigging-and-animation/fictional-game-combat-animation/attack-and-ability-cohesion',
            'audio-and-music/sound-modeling/each-character-has-its-own-sound',
            'production-and-design/production-management/milestone-gates',
        ):
            self.assertEqual(len(by_skill[unique_leaf]), 1, (unique_leaf, by_skill[unique_leaf]))

        # Legacy AUDIT.json verdicts using retired IDs resolve cleanly to their merged targets
        _, known = skill_gate.skills()
        known.update(std)
        verdict = dict(
            verdict='pass',
            why='verified across moving camera frames',
            check='scrub clip and trace contact chain',
            checked_by='qa-grader',
        )
        legacy_audit = dict(
            made_by='builder',
            verdicts={retired: verdict for retired in skill_gate.MERGED},
        )
        judged = skill_gate.judge(legacy_audit, known, only=list(skill_gate.MERGED.keys()))
        self.assertEqual(set(judged.keys()), set(skill_gate.MERGED.values()))
        self.assertTrue(all(state == 'pass' for state, _ in judged.values()))

        with tempfile.TemporaryDirectory() as tmp:
            audit_file = pathlib.Path(tmp) / 'legacy_audit.json'
            audit_file.write_text(json.dumps(legacy_audit), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                code = skill_gate.main(['check', str(audit_file), '--only', 'standard/P06'])
            self.assertEqual(code, 0, buf.getvalue())


if __name__ == '__main__':
    unittest.main()
