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


class MultiArchetypeActionForensicsAndPreflightTests(unittest.TestCase):
    def test_all_archetypes_and_motion_styles_scaffold_cleanly(self):
        import action_forensics

        for arch in action_forensics.ARCHETYPES:
            for mstyle in action_forensics.MOTION_STYLES:
                clip = action_forensics.scaffold_clip(arch, motion_style=mstyle, fps=24.0, height_m=1.65)
                rep = action_forensics.analyze_clip(clip)
                self.assertTrue(rep['ok'], (arch, mstyle, rep['tier1_failures']))
                self.assertEqual(rep['tier1_failures'], [])

    def test_style_freedom_air_stall_passes_stepped_hd2d_but_flags_grounded_heavy(self):
        import action_forensics

        clip = action_forensics.scaffold_clip('dash_transform', motion_style='stepped_hd2d_anime')
        clip['air_stall_windows'] = [[6, 12]]
        for k in range(6, 13):
            clip['frames'][k]['com'][2] = 1.28
        rep_anime = action_forensics.analyze_clip(clip, motion_style='stepped_hd2d_anime')
        self.assertTrue(rep_anime['ok'], rep_anime['tier1_failures'])

        rep_heavy = action_forensics.analyze_clip(clip, motion_style='grounded_heavy')
        codes = {it['code'] for it in rep_heavy['tier1_failures']}
        self.assertIn('airborne_gravity_violation', codes)

    def test_broken_twins_emit_fix_recipes_and_autofix_repairs_mechanical_faults(self):
        import action_forensics

        clip = action_forensics.scaffold_clip('melee_coupled', motion_style='grounded_heavy')
        # Inject mechanical faults: grip desync, premature damage cue, planted foot slip, dead freeze, cancel phantom hit, IK flip, BVH overlap
        clip['frames'][5]['object'] = [0.95, 0.40, 1.50]
        clip['cues']['damage']['frame'] = 3
        for k in range(4, 10):
            clip['frames'][k]['feet']['L']['at'][0] += 0.14
        frozen_tip = list(clip['frames'][12]['tip'])
        for k in range(12, 24):
            clip['frames'][k]['tip'] = list(frozen_tip)
        clip['cancel_trace'] = {
            'cancel_frame': 6,
            'frames': [{'active_hitbox': idx == 9} for idx in range(12)],
        }
        clip['frames'][7]['joints'] = {'elbow_R': [[0.0, 0.0, 1.2], [0.2, 0.15, 1.0], [0.4, 0.0, 1.0]]}
        clip['frames'][8]['joints'] = {'elbow_R': [[0.0, 0.0, 1.2], [0.2, -0.18, 1.0], [0.4, 0.0, 1.0]]}
        clip['frames'][9]['bvh_overlaps'] = [{'pair': 'weapon+cloak', 'count': 18, 'depth_m': 0.035}]

        broken_rep = action_forensics.analyze_clip(clip)
        self.assertFalse(broken_rep['ok'])
        broken_codes = {it['code'] for it in broken_rep['tier1_failures']}
        for expected in (
            'melee_grip_desync',
            'damage_before_contact',
            'planted_foot_slip',
            'post_hit_dead_freeze',
            'cancel_phantom_hit',
            'ik_pole_flip',
            'bvh_mesh_intersection',
        ):
            self.assertIn(expected, broken_codes)
        for it in broken_rep['tier1_failures']:
            self.assertTrue(it.get('fix_recipe'))

        # Remove non-mechanical rig/mesh records and verify --autofix repairs the rest cleanly
        for f in clip['frames']:
            f.pop('joints', None)
            f.pop('bvh_overlaps', None)
        repaired, applied = action_forensics.autofix_clip(clip)
        self.assertTrue(len(applied) >= 4, applied)
        fixed_rep = action_forensics.analyze_clip(repaired)
        self.assertTrue(fixed_rep['ok'], fixed_rep['tier1_failures'])

        with tempfile.TemporaryDirectory() as tmp:
            html_p = action_forensics.render_html_report(repaired, fixed_rep, pathlib.Path(tmp) / 'scrubber.html')
            self.assertTrue(html_p.is_file())
            self.assertIn('Kinematics Sparklines', html_p.read_text(encoding='utf-8'))

    def test_silhouette_gate_and_minimum_token_orchestration(self):
        from PIL import Image, ImageDraw
        import agent_preflight
        import silhouette_gate
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        import gdk

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            # Build articulated HD-2D cutout with #1B2540 dark-blue outline, #F07A24 ember sash, and upper-left key light
            im = Image.new('RGBA', (160, 180), (0, 0, 0, 0))
            dr = ImageDraw.Draw(im)
            # Articulated silhouette: hood, extended casting arm + bell, narrow waist, wide flared bell-curve hem
            dr.polygon([(78, 22), (96, 36), (88, 56), (68, 56), (64, 36)], fill=(68, 78, 104, 255), outline=(27, 37, 64, 255))
            dr.polygon([(66, 56), (92, 56), (114, 152), (44, 152)], fill=(42, 52, 78, 255), outline=(27, 37, 64, 255))
            dr.polygon([(44, 64), (68, 60), (66, 76), (30, 84)], fill=(176, 122, 53, 255), outline=(27, 37, 64, 255))
            # Upper-left warm key light patch & exclusive #F07A24 ember sash
            dr.polygon([(52, 58), (78, 58), (74, 102), (48, 102)], fill=(112, 124, 152, 255))
            dr.polygon([(64, 92), (94, 96), (90, 112), (60, 106)], fill=(240, 122, 36, 255))
            good_png = d / 'good_mage.png'
            im.save(good_png)

            rep_ok = silhouette_gate.analyze_visual(
                good_png,
                visual_style='pixel_hd2d',
                forbid_black_outline=True,
                outline_hex='#1B2540',
                accent_hex='#F07A24',
                forbid_accents=['#C2263A', '#5FE3B5'],
                key_light='upper_left',
                proof_out=d / 'good_proof.png',
            )
            self.assertTrue(rep_ok['ok'], rep_ok['tier1_failures'])
            self.assertTrue((d / 'good_proof.png').is_file())

            # Broken twin: pure #000000 outline + undifferentiated box + bled #C2263A accent + missing #F07A24
            bad = Image.new('RGBA', (160, 180), (0, 0, 0, 0))
            bdr = ImageDraw.Draw(bad)
            bdr.rectangle([45, 30, 115, 150], fill=(40, 46, 62, 255), outline=(0, 0, 0, 255), width=3)
            bdr.rectangle([60, 80, 95, 105], fill=(194, 38, 58, 255))
            bad_png = d / 'bad_mage.png'
            bad.save(bad_png)

            rep_bad = silhouette_gate.analyze_visual(
                bad_png,
                visual_style='pixel_hd2d',
                forbid_black_outline=True,
                outline_hex='#1B2540',
                accent_hex='#F07A24',
                forbid_accents=['#C2263A'],
                key_light='any',
            )
            self.assertFalse(rep_bad['ok'])
            bad_codes = {it['code'] for it in rep_bad['tier1_failures']}
            self.assertIn('forbidden_pure_black_outline', bad_codes)
            self.assertIn('accent_missing_or_microscopic', bad_codes)
            self.assertIn('forbidden_cast_accent_bleed', bad_codes)

            # Verify one-command preflight (including real .glb audit) & ultra-low-token brief (< 650 chars)
            with unittest.mock.patch.dict('os.environ', {'ONLY_KIND': 'prop'}), unittest.mock.patch.dict(
                grade_interchange.FAULTS, {'prop': {}}
            ):
                make_interchange.main(d, 11)
            import action_forensics
            clip_p = d / 'cast.json'
            clip_p.write_text(json.dumps(action_forensics.scaffold_clip('projectile_spawn')), encoding='utf-8')
            pf = agent_preflight.run_preflight(
                name='Trial_Mage',
                out_dir=d / 'pf_out',
                render_path=good_png,
                glb_path=d / 'prop.glb',
                clip_path=clip_p,
                forbid_black_outline=True,
                outline_hex='#1B2540',
                accent_hex='#F07A24',
            )
            self.assertTrue(pf['ok'], pf['next_fixes'])
            self.assertGreater(pf['visual']['glb']['triangles'], 0)
            self.assertTrue(pathlib.Path(pf['outputs']['forensics_html']).is_file())

            brief_txt = gdk.format_brief(gdk.build_brief('Create a ranged mage projectile attack', root=ROOT))
            self.assertLess(len(brief_txt), 650)
            self.assertIn('VERIFY: git gdk preflight', brief_txt)

    def test_asset_inspector_locate_audio_sync_autofix_model_hotspots_and_textures(self):
        from PIL import Image
        import action_forensics
        import asset_inspector

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            with unittest.mock.patch.dict('os.environ', {'ONLY_KIND': 'prop'}), unittest.mock.patch.dict(
                grade_interchange.FAULTS, {'prop': {}}
            ):
                make_interchange.main(d, 13)

            clip_p = d / 'melee_trace.json'
            clip_p.write_text(json.dumps(action_forensics.scaffold_clip('melee_coupled')), encoding='utf-8')

            # Synthesize a flawed WAV: 85ms sluggish leading silence + DC offset + hot clipping + 250ms dead tail
            sr = 48000
            lead = np.zeros((int(0.085 * sr), 1), dtype=np.float64)
            t = np.arange(int(0.18 * sr)) / float(sr)
            burst = (1.15 * np.exp(-16.0 * t) * np.sin(2.0 * np.pi * 420.0 * t))[:, None]
            tail = np.zeros((int(0.25 * sr), 1), dtype=np.float64)
            flawed_sig = np.clip(np.vstack([lead, burst, tail]) + 0.02, -1.0, 1.0)
            bad_wav = asset_inspector._write_pcm16_wav(d / 'S_TestHit.wav', sr, flawed_sig)

            rep_bad = asset_inspector.inspect_audio(bad_wav, sync_clip_path=clip_p, sync_event='contact')
            bad_codes = {it['code'] for it in rep_bad['tier1_failures'] + rep_bad['tier2_advisories']}
            self.assertIn('dc_offset_present', bad_codes)
            self.assertIn('sluggish_leading_silence', bad_codes)
            self.assertIn('audio_anim_sync_drift', bad_codes)

            fixed_wav = d / 'S_TestHit_fixed.wav'
            plot_png = d / 'S_TestHit_card.png'
            rep_fixed = asset_inspector.inspect_audio(
                bad_wav,
                sync_clip_path=clip_p,
                sync_event='contact',
                autofix_out=fixed_wav,
                plot_out=plot_png,
            )
            self.assertTrue(rep_fixed['ok'], rep_fixed['tier1_failures'])
            self.assertLessEqual(rep_fixed['metrics']['onset_ms'], 10.0)
            self.assertLess(rep_fixed['metrics']['dc_offset'], 0.005)
            self.assertIn('anim_event_sync_35ms', rep_fixed['passed_checks'])
            self.assertTrue(plot_png.is_file())

            # Deep 3D GLB sub-mesh hotspot inspector
            m_rep = asset_inspector.inspect_model_glb(d / 'prop.glb')
            self.assertTrue(m_rep['ok'], m_rep['tier1_failures'])
            self.assertTrue(len(m_rep['top_hotspots']) >= 1)
            self.assertIn('tri_share_pct', m_rep['top_hotspots'][0])

            # Texture normal-map inspector (valid flat tangent normal (128, 128, 255) POT)
            nrm = Image.new('RGB', (64, 64), (128, 128, 255))
            nrm_p = d / 'T_Flat_Normal.png'
            nrm.save(nrm_p)
            t_rep = asset_inspector.inspect_texture(nrm_p, role='normal')
            self.assertTrue(t_rep['ok'])
            self.assertIn('unit_tangent_normals', t_rep['passed_checks'])

            # Multi-modal fast project locator
            loc = asset_inspector.locate_assets(d, query='testhit')
            self.assertGreaterEqual(loc['match_count'], 2)

            # 6-Room Multi-Discipline GDK Studio HTML & zero-token apply_studio_patch
            import gdk_studio

            (d / 'STYLE_GUIDE.md').write_text('Palette: #1B2540 #F07A24 #B07A35\n', encoding='utf-8')
            arena_p = d / 'arena.json'
            arena_p.write_text(
                json.dumps({
                    'layout': [['LampPost', -4.0, 2.0, 0.0, 0.0, 1.0]],
                    'hero': [-3.0, 0.0, 0.0],
                    'boss': [4.0, 0.0, 0.0],
                    'camera': {'pos': [0.0, -18.0, 5.0], 'target': [0.0, 0.0, 2.0], 'fov': 45},
                }),
                encoding='utf-8',
            )
            studio_html = gdk_studio.build_studio_html(
                project_dir=d,
                out_html=d / 'studio.html',
                glbs=[d / 'prop.glb'],
                clips=[(clip_p, None, fixed_wav.stem)],
                wavs=[fixed_wav],
                sprites=[nrm_p],
                levels=[arena_p],
                initial_room='level',
            )
            html_txt = studio_html.read_text(encoding='utf-8')
            for room_title in (
                '1. Animation Studio',
                '2. 3D Model &amp; Parts',
                '3. Sound &amp; Mix',
                '4. Sprite &amp; Palette',
                '5. Lighting &amp; VFX',
                '6. Level &amp; Arena',
            ):
                self.assertIn(room_title, html_txt)

            patch_p = d / 'studio_patch.json'
            patch_p.write_text(
                json.dumps({
                    'clips': {'melee_trace.json': {'sfx_frame': 9, 'fps': 30}},
                    'audio': {'S_TestHit_fixed.wav': {'gain_db': -1.5, 'trim_start_ms': 2}},
                    'levels': {'arena.json': {'camera_fov': 52, 'items': {'spawn:boss': {'x': 5.5, 'y': -0.5}, 'layout:0': {'x': -2.5}}}},
                }),
                encoding='utf-8',
            )
            patch_res = gdk_studio.apply_studio_patch(patch_p, d)
            self.assertEqual(len(patch_res['applied']), 3)
            self.assertEqual(json.loads(clip_p.read_text(encoding='utf-8'))['cues']['sfx']['frame'], 9)
            updated_arena = json.loads(arena_p.read_text(encoding='utf-8'))
            self.assertEqual(updated_arena['camera']['fov'], 52.0)
            self.assertEqual(updated_arena['boss'][0], 5.5)
            self.assertEqual(updated_arena['layout'][0][1], -2.5)

    def test_studio_glb_part_patching_unnamed_nodes_and_empty_rooms(self):
        import struct
        import action_forensics
        import agent_preflight
        import asset_inspector
        import gdk_studio

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            # Build adversarial GLB: unnamed node_0 + duplicate 'Bell' nodes sharing a 2-primitive multi-material mesh
            verts = np.array([[0.0, 0.0, 0.0], [0.4, 0.0, 0.0], [0.0, 0.4, 0.0], [0.0, 0.0, 0.4]], dtype=np.float32)
            idx0 = np.array([0, 1, 2], dtype=np.uint16)
            idx1 = np.array([0, 2, 3], dtype=np.uint16)
            b_v = verts.tobytes()
            b_i0 = idx0.tobytes() + b'\x00\x00'
            b_i1 = idx1.tobytes() + b'\x00\x00'
            bin_blob = b_v + b_i0 + b_i1
            gltf = {
                'asset': {'version': '2.0'},
                'scenes': [{'nodes': [0, 1, 2]}],
                'nodes': [
                    {'mesh': 0},
                    {'name': 'Bell', 'mesh': 0, 'translation': [-1.0, 0.0, 0.0]},
                    {'name': 'Bell', 'mesh': 0, 'translation': [1.0, 0.0, 0.0]},
                ],
                'materials': [
                    {'name': 'Bronze', 'pbrMetallicRoughness': {'baseColorFactor': [0.7, 0.45, 0.2, 1.0]}},
                    {'name': 'Crimson', 'pbrMetallicRoughness': {'baseColorFactor': [0.85, 0.15, 0.22, 1.0]}},
                ],
                'meshes': [{
                    'name': 'DualPrim',
                    'primitives': [
                        {'attributes': {'POSITION': 0}, 'indices': 1, 'material': 0},
                        {'attributes': {'POSITION': 0}, 'indices': 2, 'material': 1},
                    ],
                }],
                'accessors': [
                    {'bufferView': 0, 'componentType': 5126, 'count': 4, 'type': 'VEC3', 'min': [0.0, 0.0, 0.0], 'max': [0.4, 0.4, 0.4]},
                    {'bufferView': 1, 'componentType': 5123, 'count': 3, 'type': 'SCALAR'},
                    {'bufferView': 2, 'componentType': 5123, 'count': 3, 'type': 'SCALAR'},
                ],
                'bufferViews': [
                    {'buffer': 0, 'byteOffset': 0, 'byteLength': len(b_v)},
                    {'buffer': 0, 'byteOffset': len(b_v), 'byteLength': 6},
                    {'buffer': 0, 'byteOffset': len(b_v) + len(b_i0), 'byteLength': 6},
                ],
                'buffers': [{'byteLength': len(bin_blob)}],
            }
            jb = json.dumps(gltf).encode('utf-8')
            while len(jb) % 4:
                jb += b' '
            while len(bin_blob) % 4:
                bin_blob += b'\x00'
            glb_p = d / 'multi_part.glb'
            glb_p.write_bytes(
                b'glTF'
                + struct.pack('<II', 2, 12 + 8 + len(jb) + 8 + len(bin_blob))
                + struct.pack('<II', len(jb), 0x4E4F534A)
                + jb
                + struct.pack('<II', len(bin_blob), 0x004E4942)
                + bin_blob
            )

            rep_before = asset_inspector.inspect_model_glb(glb_p)
            self.assertTrue(rep_before['ok'], rep_before['tier1_failures'])
            self.assertEqual(rep_before['metrics']['submesh_count'], 3)

            prev = gdk_studio._extract_glb_preview(glb_p)
            part_names = [p['name'] for p in prev['parts']]
            self.assertIn('node_0:Bronze', part_names)
            self.assertIn('Bell#2:Crimson', part_names)

            # Empty-room model-only studio builds cleanly
            empty_html = gdk_studio.build_studio_html(d, d / 'model_only.html', [glb_p], [], [], [], [], initial_room='model')
            self.assertTrue(empty_html.is_file())

            # Patch 3D GLB sub-part + AoE active_start/hitbox_scale + generic entities level + audio EQ/pitch
            aoe_p = d / 'aoe_trace.json'
            aoe_p.write_text(json.dumps(action_forensics.scaffold_clip('ability_aoe_beam')), encoding='utf-8')
            lvl_p = d / 'entities_stage.json'
            lvl_p.write_text(json.dumps({'entities': [{'name': 'Pillar', 'pos': [1.0, 2.0, 0.0], 'yaw': 0.0, 'scale': 1.0}]}), encoding='utf-8')
            sr = 48000
            t = np.arange(int(0.16 * sr)) / float(sr)
            wav_p = asset_inspector._write_pcm16_wav(d / 'S_Bell.wav', sr, (0.35 * np.sin(2.0 * np.pi * 660.0 * t))[:, None])

            patch_p = d / 'patch_all.json'
            patch_p.write_text(
                json.dumps({
                    'models': {'multi_part.glb': {'Bell#2:Crimson': {'scale': 1.5, 'dx': 0.5, 'dy': 0.1, 'dz': 0.25, 'note': 'raise crest'}}},
                    'clips': {'aoe_trace.json': {'release': 8, 'hitbox_scale': 1.2}},
                    'audio': {'S_Bell.wav': {'gain_db': 2.0, 'high_shelf_db': 4.5, 'pitch_st': 2.0}},
                    'levels': {'entities_stage.json': {'items': {'entities:0': {'x': 3.5, 'yaw': 45.0}}}},
                }),
                encoding='utf-8',
            )
            res = gdk_studio.apply_studio_patch(patch_p, d)
            self.assertEqual(len(res['applied']), 4, res)
            self.assertEqual(res['remaining_model_part_notes']['multi_part.glb']['Bell#2:Crimson'], 'raise crest')

            rep_after = asset_inspector.inspect_model_glb(glb_p)
            self.assertTrue(rep_after['ok'], rep_after['tier1_failures'])
            self.assertIn('all_node_scales_unit', rep_after['passed_checks'])
            self.assertGreater(rep_after['metrics']['dimensions_m_yup'][0], rep_before['metrics']['dimensions_m_yup'][0] + 0.4)
            self.assertEqual(json.loads(lvl_p.read_text(encoding='utf-8'))['entities'][0]['pos'][0], 3.5)

            # Verify agent_preflight --autofix passes autofixed clip into audio sync check
            pf = agent_preflight.run_preflight(
                name='Bell_Test',
                out_dir=d / 'pf',
                glb_path=glb_p,
                clip_path=aoe_p,
                audio_path=wav_p,
                sync_event='active_start',
                autofix=True,
            )
            self.assertTrue(pf['ok'], pf['next_fixes'])

    def test_gdk_creator_studio_and_headless_dcc_compiler(self):
        import gdk_creator

        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            (d / 'STYLE_GUIDE.md').write_text('Palette: #1B2540 #F07A24 #C2263A #5FE3B5 #9B8648\n', encoding='utf-8')

            # Verify 3-Axis Rig Taxonomy & Cross-DCC Advisor across all 7 body plans, 3 leg anatomies, 3 topology styles, and 4 engines
            for arch in gdk_creator.RIG_ARCHETYPES:
                for sw in ('ue5', 'blender', 'unity', 'godot'):
                    rec = gdk_creator.recommend_rig_setup(arch, software=sw)
                    self.assertEqual(rec['archetype'], arch)
                    self.assertTrue(rec['software_guidance'])
            for leg in ('plantigrade', 'digitigrade', 'unguligrade'):
                rec_leg = gdk_creator.recommend_rig_setup('humanoid_biped', leg_anatomy=leg, topology_style='subdiv_highpoly', software='unity')
                self.assertEqual(rec_leg['leg_anatomy'], leg)
                self.assertEqual(rec_leg['topology_style'], 'subdiv_highpoly')

            expected_min_bones = {
                'fighter': 28,
                'digitigrade_biped': 28,
                'unguligrade_biped': 31,
                'mage': 29,
                'wolf': 27,
                'drake': 30,
                'hexapod': 25,
                'serpentine': 17,
                'centaur': 36,
                'mech_walker': 22,
                'boss': 28,
                'squad': 81,
                'weapon': 2,
            }
            for preset, min_bones in expected_min_bones.items():
                scene = gdk_creator.scaffold_creator_project(preset)
                if preset != 'weapon':
                    self.assertEqual(scene['totalFrames'], 84, preset)
                    self.assertEqual(len(scene.get('phases', [])), 5, preset)
                out_sub = d / f'out_{preset}'
                comp = gdk_creator.compile_creator_project(scene, out_sub, stem=f'SM_{preset}', validate=True)
                self.assertTrue(comp['ok'], (preset, comp.get('validation')))
                self.assertGreaterEqual(comp['validation']['bone_count'], min_bones, preset)
                self.assertEqual(comp['validation']['self_penetrations'], [], preset)
                self.assertEqual(comp['validation']['multi_asset_collisions'], [], preset)

                # Verify exams/glb.py independently parses mesh, hierarchy, unit node scales, and multi-step animation track!
                parsed = glb.Glb(pathlib.Path(comp['outputs']['glb']))
                self.assertTrue(parsed.nodes)
                times, poses = parsed.clip('GDK_Action_Clip', fps=24)
                self.assertGreaterEqual(len(times), 80 if preset != 'weapon' else 20)
                self.assertEqual(len(poses), len(times))

            # Verify all 3 Mesh & Topology Build Styles (modular, mannequin, subdiv_highpoly) compile cleanly
            for tstyle in ('modular', 'mannequin', 'subdiv_highpoly'):
                sc_topo = gdk_creator.scaffold_creator_project('unguligrade_biped', topology_style=tstyle)
                comp_topo = gdk_creator.compile_creator_project(sc_topo, d / f'topo_{tstyle}', stem=f'SM_Minotaur_{tstyle}', validate=True)
                self.assertTrue(comp_topo['ok'], (tstyle, comp_topo.get('validation')))

            # Broken twin: force multiple actors onto (0, 0, 0) without spacing and verify conflict detector flags multi_asset_collisions
            bad_combo = gdk_creator.scaffold_creator_project('squad')
            for b in bad_combo['bones']:
                if b['parent'] is None:
                    b['rest'][0] = 0.0
            bad_rep = gdk_creator.audit_rig_and_mesh_conflicts(bad_combo)
            self.assertFalse(bad_rep['ok'])
            self.assertTrue(len(bad_rep['multi_asset_collisions']) >= 1)

            # Build standalone offline Creator Studio HTML embedding the compiled project GLBs
            html_out = gdk_creator.build_creator_html(d, d / 'GDK_Creator_Studio.html', include_project_glbs=True)
            txt = html_out.read_text(encoding='utf-8')
            for marker in (
                'GDK Studio',
                'Scene &amp; Templates',
                'Scan &amp; Capture',
                'VFX &amp; Particles',
                'Texture &amp; Sprites',
                'Audio SFX',
                'Validate &amp; Export',
                '3-Axis Rig Taxonomy &amp; Engine Setup',
                'Part &amp; Bone Multi-Cue Audio Sync',
                'Export Full Game Bundle',
                '5-Step Tactical Combo (84f',
                'Humanoid Biped · Digitigrade (28-Bone Werewolf)',
                'Humanoid Biped · Unguligrade (31-Bone Minotaur)',
                'Hybrid / Centauroid · Unguligrade Lancer (36-Bone)',
                'Serpentine / Tentacle · Bell-Cobra (17-Bone Spline)',
                'Mechanical / Hard-Surface · Turret Walker (22-Bone)',
                'SM_fighter',
            ):
                self.assertIn(marker, txt)

            # Verify Image -> 2D/3D/Texture/Palette Scanner across all 5 conversion modes + file:// Web Provenance Fetch!
            from PIL import Image, ImageDraw
            scan_img = Image.new('RGBA', (128, 128), (11, 16, 28, 255))
            sdr = ImageDraw.Draw(scan_img)
            sdr.polygon([(64, 10), (88, 38), (78, 92), (50, 92), (40, 38)], fill=(185, 188, 198, 255))
            sdr.rectangle([58, 92, 70, 118], fill=(90, 59, 42, 255))
            sdr.ellipse([54, 42, 74, 62], fill=(95, 227, 181, 255))
            scan_png = d / 'rune_blade_ref.png'
            scan_img.save(scan_png)

            fetched = gdk_creator.fetch_web_asset(scan_png.as_uri(), d / 'web_inbox')
            self.assertTrue(fetched['ok'])
            self.assertTrue(pathlib.Path(fetched['provenance_json']).is_file())
            self.assertEqual(len(fetched['sha256']), 64)

            for imode in ('cutout_2d', 'relief_3d', 'inflated_3d', 'voxel_3d', 'pbr_texture'):
                ires = gdk_creator.ingest_image_to_asset(
                    pathlib.Path(fetched['path']),
                    d / f'img_{imode}',
                    mode=imode,
                    target_bone='weapon_R',
                    validate=True,
                )
                self.assertTrue(ires['ok'], (imode, ires.get('validation')))
                self.assertGreater(ires['image_scan']['triangle_count'], 2, imode)
                self.assertTrue(len(ires['image_scan']['dominant_palette']) >= 2, imode)

            # Verify Video Motion Scanner -> 3D Rig Retargeter (25-frame silhouette jump-slash clip -> fighter & centaur rigs!)
            frames_dir = d / 'vid_frames'
            frames_dir.mkdir()
            for fi in range(25):
                u = fi / 24.0
                fim = Image.new('RGB', (160, 96), (9, 14, 26))
                fdr = ImageDraw.Draw(fim)
                cx = int(60 + 30 * np.sin(u * np.pi))
                cy = int(54 - 18 * np.sin(u * np.pi))
                fdr.ellipse([cx - 6, cy - 24, cx + 6, cy - 12], fill=(232, 238, 249))
                fdr.line([(cx, cy - 12), (cx, cy + 8)], fill=(232, 238, 249), width=7)
                wpn_y = int(cy - 22 + 38 * u)
                fdr.line([(cx, cy - 8), (cx + 26, wpn_y)], fill=(255, 199, 107), width=5)
                fdr.line([(cx - 4, cy + 8), (cx - 10, 80)], fill=(200, 214, 240), width=5)
                fdr.line([(cx + 4, cy + 8), (cx + 12, 80)], fill=(200, 214, 240), width=5)
                fim.save(frames_dir / f'frame_{fi:03d}.png')

            for trig in ('fighter', 'centaur'):
                vres = gdk_creator.ingest_video_to_animation(frames_dir, d / f'vid_{trig}', target_rig=trig, validate=True)
                self.assertTrue(vres['ok'], (trig, vres.get('validation')))
                self.assertEqual(vres['validation']['self_penetrations'], [])

            # Verify Audio Extractor & Bone/Frame Cue Hygiene (sluggish 22.05kHz WAV with DC offset & leading silence -> clean 48kHz <8ms onset cue!)
            import wave
            raw_wav = d / 'raw_web_sfx.wav'
            sr_raw = 22050
            t_a = np.arange(int(0.20 * sr_raw)) / float(sr_raw)
            sluggish = np.concatenate([
                np.zeros(int(0.09 * sr_raw)),
                0.85 * np.exp(-15.0 * t_a) * np.sin(2.0 * np.pi * 310.0 * t_a),
                np.zeros(int(0.18 * sr_raw)),
            ]) + 0.04
            pcm_raw = np.clip(np.round(sluggish * 32767.0), -32768, 32767).astype('<i2')
            with wave.open(str(raw_wav), 'wb') as wf_r:
                wf_r.setnchannels(1)
                wf_r.setsampwidth(2)
                wf_r.setframerate(sr_raw)
                wf_r.writeframes(pcm_raw.tobytes())

            ares = gdk_creator.ingest_audio_to_cue(raw_wav, d / 'aud_cue', bind_bone='weapon_R', trigger_frame=12, validate=True)
            self.assertTrue(ares['ok'], ares.get('validation'))
            self.assertEqual(ares['cue']['sample_rate'], 48000)
            self.assertEqual(ares['cue']['bind_bone'], 'weapon_R')
            self.assertLessEqual(ares['validation']['metrics']['onset_ms'], 8.0)


if __name__ == '__main__':
    unittest.main()
