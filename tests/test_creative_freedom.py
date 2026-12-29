"""Phase 1 Creativity & Non-Restrictive Validation Contract:
- Tier 1 (engine_gate) strictly blocks engine, data, safety, save, authority and determinism failures.
- Tier 2 (craft_advisory and style_profile) never blocks creative art styles, custom physics feel, silhouette choices, audio envelopes or genre pacing.
- exams/glb.py deterministically closes file descriptors on Windows so temporary .glb files unlink cleanly.
"""
import gc
import json
import pathlib
import sys
import tempfile
import unittest
import unittest.mock

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
for folder in ('exams', 'tools', 'harness'):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))

import glb
import grade_audiotech
import grade_interchange
import grade_mesh3d
import grade_unreal
import make_audiotech
import make_interchange
import make_mesh3d
import make_unreal
import modes
import resolve_spec
import skill_gate


class GlbHandleHygieneTests(unittest.TestCase):
    def test_glb_reader_closes_file_handle_immediately_on_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            with unittest.mock.patch.dict('os.environ', {'ONLY_KIND': 'prop'}), unittest.mock.patch.dict(
                grade_interchange.FAULTS, {'prop': {}}
            ):
                make_interchange.main(d, 7)
            target = d / 'prop.glb'
            gc.disable()
            try:
                parsed = glb.Glb(target)
                self.assertTrue(parsed.nodes)
                # On Windows, unlinking an open file raises PermissionError (WinError 32).
                target.unlink()
                self.assertFalse(target.exists())
            finally:
                gc.enable()


class NonRestrictiveCreativityTierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.d = pathlib.Path(cls.tmp.name)
        needed = (
            (make_interchange, 'prop'),
            (make_unreal, 'ue_pack'),
            (make_audiotech, 'sfx'),
            (make_mesh3d, 'shape_craft'),
            (make_mesh3d, 'skin_loop'),
        )
        cls.briefs = {}
        for maker, kind in needed:
            area = maker.__name__.removeprefix('make_')
            with unittest.mock.patch.dict('os.environ', {'ONLY_KIND': kind}):
                maker.main(cls.d, 9)
            data = json.loads((cls.d / f'{area}.json').read_text(encoding='utf-8'))
            if kind in data:
                cls.briefs[kind] = data[kind]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def grade_twin(self, grader_mod, kind, twin, mode='shipping', **extra_brief):
        ext = grader_mod.EXT[kind]
        path = self.d / (kind + (f'--{twin}' if twin else '') + ext)
        brief = {**self.briefs[kind], **extra_brief}
        return {row[1]: row for row in modes.grade(grader_mod.GRADE[kind], path, brief, mode)}

    def test_tier1_engine_gate_never_blocks_creative_craft_choices(self):
        # All shape_craft aesthetic faults (primitive silhouette, sharp/stylized bevels, flat shading)
        # must be non-blocking WARNs in Tier 1 engine_gate.
        for fault in grade_mesh3d.FAULTS['shape_craft']:
            rows = self.grade_twin(grade_mesh3d, 'shape_craft', fault, mode='engine_gate')
            states = {r[0] for r in rows.values()}
            self.assertNotIn('FAIL', states, fault)
            self.assertIn('WARN', states, fault)

        # Naming conventions, LOD ratio taste, and quiet audio dynamics are Tier 2 advisories in engine_gate.
        for mod, kind, fault in (
            (grade_unreal, 'ue_pack', 'texture_without_prefix'),
            (grade_unreal, 'ue_pack', 'lods_same_triangles'),
            (grade_audiotech, 'sfx', 'too_quiet'),
        ):
            rows = self.grade_twin(mod, kind, fault, mode='engine_gate')
            self.assertNotIn('FAIL', {r[0] for r in rows.values()}, (kind, fault))
            self.assertIn('WARN', {r[0] for r in rows.values()}, (kind, fault))

    def test_tier1_engine_gate_strictly_blocks_true_engine_safety_and_determinism_breakers(self):
        # Flipped normals, open non-manifold solids, 100x unit mix-ups, sRGB on linear ORM,
        # wrong audio sample rate / digital clipping, and broken rig bind poses MUST fail Tier 1.
        for mod, kind, fault in (
            (grade_interchange, 'prop', 'inside_out'),
            (grade_interchange, 'prop', 'open_hole'),
            (grade_interchange, 'prop', 'authored_in_centimeters'),
            (grade_unreal, 'ue_pack', 'png_marked_srgb'),
            (grade_unreal, 'ue_pack', 'numbers_in_centimeters'),
            (grade_audiotech, 'sfx', 'wrong_sample_rate'),
            (grade_audiotech, 'sfx', 'clipped_then_turned_down'),
            (grade_mesh3d, 'skin_loop', 'bound_in_another_pose'),
        ):
            rows = self.grade_twin(mod, kind, fault, mode='engine_gate')
            self.assertIn('FAIL', {r[0] for r in rows.values()}, (kind, fault))

        # Safety, compilation, save-corruption, server-authority, and frame-rate determinism checks
        # also block in Tier 1 engine_gate.
        sample = self.d / 'prop.glb'
        for hard_check in (
            'no_strobing',
            'syntax',
            'round_trip',
            'server_owns_state',
            'fixed_step_independent',
            'hash_matches',
            'scale_applied',
        ):
            res = modes.grade(lambda p, b, c=hard_check: [(c, 'broken', 'valid', False)], sample, {}, 'engine_gate')
            self.assertEqual(res[0][0], 'FAIL', hard_check)

    def test_style_profiles_auto_waive_tier2_craft_in_shipping_without_waiving_tier1_breakers(self):
        for profile in ('stylized', 'npr_cel', 'retro_lowpoly', 'pixel_hd2d', 'arcade_custom'):
            # Stylized / NPR / Retro / Arcade assets automatically override Tier 2 craft heuristics even in shipping.
            rows = self.grade_twin(
                grade_mesh3d, 'shape_craft', 'primitive_box', mode='shipping', style_profile=profile
            )
            self.assertNotIn('FAIL', {r[0] for r in rows.values()}, profile)
            self.assertIn('OVERRIDE', {r[0] for r in rows.values()}, profile)

            # True Tier 1 engine breakers (e.g., sRGB on linear ORM or 100x unit mix-up) STILL fail hard!
            orm_rows = self.grade_twin(
                grade_unreal, 'ue_pack', 'png_marked_srgb', mode='shipping', style_profile=profile
            )
            self.assertEqual(orm_rows['orm_packing'][0], 'FAIL', profile)

            scale_rows = self.grade_twin(
                grade_interchange, 'prop', 'authored_in_centimeters', mode='shipping', style_profile=profile
            )
            self.assertIn('FAIL', {r[0] for r in scale_rows.values()}, profile)

        # Custom arcade / moon gravity or stylized audio envelope is never blocked under arcade_custom profile.
        sample = self.d / 'prop.glb'
        arcade_jump = modes.grade(
            lambda p, b: [('jump_follows_gravity', '3.2 m/s^2 moon gravity', '8.3 to 11.3 m/s^2', False)],
            sample,
            {'style_profile': 'arcade_custom'},
            'shipping',
        )
        self.assertEqual(arcade_jump[0][0], 'OVERRIDE')

        # Determinism (fixed_step_independent) STILL blocks even under arcade_custom!
        fps_dependent_jump = modes.grade(
            lambda p, b: [('fixed_step_independent', 'drift 18% at 120fps', '<= 1 frame', False)],
            sample,
            {'style_profile': 'arcade_custom'},
            'shipping',
        )
        self.assertEqual(fps_dependent_jump[0][0], 'FAIL')

    def test_resolve_spec_preserves_style_profile_and_engine_gate_mode(self):
        spec = resolve_spec.resolve(
            {'asset': 'crate', 'genre': 'stylized_rpg', 'style_profile': 'npr_cel'},
            grading='engine_gate',
        )
        self.assertEqual(spec['style_profile'], 'npr_cel')
        self.assertEqual(spec['grading_mode'], 'engine_gate')
        plain = resolve_spec.plain(spec)
        self.assertEqual(plain['style_profile'], 'npr_cel')
        self.assertEqual(plain['grading_mode'], 'engine_gate')

        with self.assertRaises(resolve_spec.SpecError):
            resolve_spec.resolve({'asset': 'crate', 'style_profile': 'unknown_style'})

    def test_skill_gate_engine_gate_treats_tier2_craft_standards_as_advisory(self):
        std = skill_gate.standard()
        _, known = skill_gate.skills()
        known.update(std)
        verdict = dict(
            verdict='pass',
            why='verified across automated checks',
            check='repeat automated check suite',
            checked_by='qa-grader',
        )
        # Populate ONLY Tier 1 technical standards, leaving Tier 2 creative/taste standards unjudged.
        tier1_only = {k: verdict for k in std if k not in skill_gate.TIER_2_CRAFT_STANDARDS}
        audit = dict(made_by='builder', verdicts=tier1_only)

        # In engine_gate mode, Tier 1 standards pass and Tier 2 standards become non-blocking 'advisory'.
        judged_engine = skill_gate.judge(audit, known, only=['standard'], mode='engine_gate')
        blocking = [k for k, (st, _) in judged_engine.items() if st in ('invalid', 'fail', 'open', 'missing')]
        self.assertEqual(blocking, [])
        advisories = {k for k, (st, _) in judged_engine.items() if st == 'advisory'}
        self.assertEqual(advisories, skill_gate.TIER_2_CRAFT_STANDARDS)

        # In shipping mode, those unjudged Tier 2 standards still require human review verdicts ('missing').
        judged_ship = skill_gate.judge(audit, known, only=['standard'], mode='shipping')
        missing_ship = {k for k, (st, _) in judged_ship.items() if st == 'missing'}
        self.assertEqual(missing_ship, skill_gate.TIER_2_CRAFT_STANDARDS)


if __name__ == '__main__':
    unittest.main()
