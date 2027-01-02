"""Faults that checks once let through. Each test plants the fault and expects it to be caught (docs/REVIEW_QUEUE.md)."""
import contextlib, copy, importlib, io, json, pathlib, re, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'exams'), str(ROOT / 'harness')]


class EmptyPasses(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = pathlib.Path(t.name)

    def preflight(self, **paths):
        import agent_preflight
        return agent_preflight.run_preflight(name='x', out_dir=self.d / 'out', **paths)

    def test_a_missing_input_fails(self):
        (self.d / 'empty').mkdir()
        for option, path in (('audio_path', 'no.wav'), ('frames_dir', 'no'), ('frames_dir', 'empty'), ('glb_path', 'no.glb'), ('render_path', 'no.png'), ('clip_path', 'no.json')):
            with self.subTest(option=option, path=path):
                r = self.preflight(**{option: self.d / path})
                self.assertEqual(r['status'], 'FAIL')
                self.assertTrue(r['next_fixes'][0]['code'].startswith('missing_'))

    def test_pictures_alone_are_not_a_grade(self):
        from PIL import Image
        (self.d / 'f').mkdir()
        Image.new('RGBA', (32, 32), (200, 40, 40, 255)).save(self.d / 'f/0.png')
        r = self.preflight(frames_dir=self.d / 'f')
        self.assertEqual((r['status'], r['next_fixes'][0]['code']), ('FAIL', 'nothing_checked'))
        self.assertIn('contact_sheet', r['outputs'])

    def test_an_audit_where_nothing_applies_is_not_finished(self):
        import skill_gate as g
        no = dict(verdict='no', why='not part of this demo')
        tops = [p for p in g.skills()[1] if '/' not in p]
        audit = dict(project='demo', made_by='builder', verdicts={p: no for p in [*tops, *g.standard()]}, new_aspects='Looked at loading and the packaged build, nothing new')
        f = self.d / 'a.json'

        def check(*a):
            f.write_text(json.dumps(audit))
            with contextlib.redirect_stdout(io.StringIO()) as o:
                return g.main(['check', str(f), *a]), o.getvalue()
        self.assertEqual(check()[0], 1)
        self.assertIn('at least one skill', check()[1])
        self.assertEqual(check('--only', tops[0])[0], 1)
        leaf = next(p for p in g.skills()[1] if p.count('/') == 1 and not any(q.startswith(p + '/') for q in g.skills()[1]))
        audit['verdicts'][leaf] = dict(verdict='pass', why='seen in the clip', check='play the clip again', checked_by='qa-grader')
        self.assertEqual(check()[0], 0)

    def test_a_failed_taste_point_does_not_block_the_engine_gate(self):
        import skill_gate as g
        K = {'standard/P03': {}, 'standard/A01': {}}
        bad = dict(verdict='fail', why='no draft was shown', check='ask for the draft')
        out = g.judge(dict(made_by='b', verdicts={k: bad for k in K}), K, mode='engine_gate')
        self.assertEqual((out['standard/P03'][0], out['standard/A01'][0]), ('advisory', 'fail'))
        self.assertEqual(g.judge(dict(made_by='b', verdicts={k: bad for k in K}), K)['standard/P03'][0], 'fail')

    def test_a_row_number_used_twice_is_refused(self):
        import skill_gate as g
        real = pathlib.Path.read_text

        def doubled(p, *a, **k):
            s = real(p, *a, **k)
            return s + re.search(r'^\| A01 \|.*\n', s, re.M)[0] if p.name == 'TECHNICAL_STANDARD_ADDITIONS.md' else s
        with mock.patch.object(pathlib.Path, 'read_text', doubled), self.assertRaisesRegex(ValueError, 'A01 is used twice'):
            g.standard()


class ProtectedChecks(unittest.TestCase):
    def test_no_override_waives_a_protected_check(self):
        import modes
        for name in (*modes.KEEP, *modes.RUNTIME):
            row = lambda p, b: [(name, 'broken', 'valid', False)]
            for brief in (dict(creative_override=[dict(check=name, reason='asked for by the lead')]), dict(style_profile='stylized')):
                with self.subTest(name=name, brief=list(brief)):
                    self.assertEqual(modes.grade(row, __file__, brief, 'shipping')[0][0], 'FAIL')

    def test_protected_names_exist_in_a_grader(self):
        import modes
        code = ''.join(p.read_text(encoding='utf-8') for p in (ROOT / 'exams').glob('grade_*.py'))
        for name in (*modes.KEEP, *modes.RUNTIME):
            self.assertRegex(code, rf'\b{name}\b')
        self.assertFalse({n for n in re.findall(r"'(\w*round_trip)'", code)} - set(modes.KEEP))


class Grip(unittest.TestCase):
    def test_a_hand_off_the_weapon_is_found(self):
        import action_forensics as a
        for cm, ok in ((0, True), (1.5, True), (3, False), (5, False)):
            clip = a.scaffold_clip('melee_coupled')
            for f in clip['frames']:
                for k in ('object', 'tip'):
                    if f.get(k):
                        f[k] = [f[k][0] + cm / 100, *f[k][1:]]
            codes = {x['code'] for x in a.analyze_clip(clip)['tier1_failures']}
            self.assertEqual('melee_grip_desync' not in codes, ok, cm)

    def test_overlap_without_a_depth_is_not_clean(self):
        import action_forensics as a
        clip = a.scaffold_clip('melee_coupled')
        clip['frames'][3]['bvh_overlaps'] = [dict(pair='cloak+leg', count=9, depth_m=None)]
        r = a.analyze_clip(clip)
        self.assertIn('bvh_depth_not_measured', {x['code'] for x in r['tier2_advisories']})
        self.assertNotIn('bvh_mesh_clean', json.dumps(r))

    def test_depth_does_not_depend_on_mesh_density(self):
        try:
            import bpy
        except ImportError:
            self.skipTest('SKIPPED (bpy not available)')
        import action_forensics as a
        for cuts in (8, 24, 64):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            for x in (0, 1.97):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=cuts * 2, ring_count=cuts, radius=1, location=(x, 0, 5))
            found = a.blender_bvh_probe(list(bpy.data.objects))
            self.assertEqual(len(found), 1)
            self.assertAlmostEqual(found[0]['depth_m'], .03, delta=.012, msg=str((cuts, found)))


class DocumentedCommands(unittest.TestCase):
    def test_every_documented_kind_exists(self):
        try:
            import run
            kinds = {k for m, _ in run.AREAS.values() for k in importlib.import_module(m).GRADE}
        except ImportError as e:
            self.skipTest(f'SKIPPED ({e.name} not available)')
        for p in [*ROOT.glob('*.md'), *ROOT.glob('docs/**/*.md'), *ROOT.glob('skills/**/*.md'), *ROOT.glob('agents/**/*.md'), ROOT / 'exams/README.md']:
            for kind in re.findall(r'run\.py --file ([A-Za-z_0-9]+)', p.read_text(encoding='utf-8')):
                self.assertTrue(kind == 'KIND' or kind in kinds, f'{p.relative_to(ROOT)}: {kind}')


class Merged(unittest.TestCase):
    def test_a_late_commit_that_missed_the_merge_is_found(self):
        import merge_check as m
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(['git', '-C', d, '-c', 'user.name=t', '-c', 'user.email=t@localhost', '-c', 'commit.gpgsign=false', *a], check=True, capture_output=True, text=True).stdout.strip()

            def commit(text):
                (pathlib.Path(d) / 'f').write_text(text)
                git('add', '-A')
                git('commit', '-qm', text)
                return git('rev-parse', 'HEAD')
            git('init', '-q', '-b', 'main')
            commit('a')
            git('switch', '-qc', 'work')
            first = commit('b')
            git('switch', '-q', 'main')
            git('merge', '-q', '--no-ff', '--no-edit', 'work')
            git('switch', '-q', 'work')
            late = commit('c')
            self.assertEqual(m.check(d, first, 'main')[0], 'in')
            self.assertEqual(m.check(d, late, 'main'), ('missing', ['f']))
            git('switch', '-q', 'main')
            git('merge', '-q', '--squash', 'work')
            git('commit', '-qm', 'squash')
            self.assertEqual(m.check(d, late, 'main')[0], 'same content')
            self.assertEqual(m.check(d, 'f' * 40, 'main')[0], 'unknown')


class Standards(unittest.TestCase):
    def test_every_row_is_shown_in_full_or_by_title(self):
        import skill_gate
        import standards
        S = standards.rows()
        self.assertEqual(len(S), len(skill_gate.standard()))
        for ask, want in {'fix clipping skirt on the archer': {'A39', 'A43'}, 'boss sword attack animation': {'P07'}, 'bronze bell material': {'A26'}}.items():
            with contextlib.redirect_stdout(io.StringIO()) as o:
                standards.main([ask])
            out = o.getvalue()
            self.assertTrue(want <= set(standards.rank(ask, S)[:8]), ask)
            self.assertLess(len(out), 8000)
            for i, (title, text) in S.items():
                self.assertTrue(title and text, i)
                self.assertIn(title, out)


class Briefing(unittest.TestCase):
    def test_one_command_gives_rules_tools_and_audit_scope(self):
        import context
        for ask in ('boss sword attack animation', 'bronze bell material', 'save system'):
            data = {}
            text = context.pack(ask, retrieval=data)
            self.assertTrue(data['matches'])
            for k in data['matches']:  # the audit never starts from a lesson the agent was not shown
                self.assertIn(k, text)
            self.assertRegex(text, r'— .+ \[(installed|optional, )')


class PaintedSprites(unittest.TestCase):
    """Section 4 of the standard allows soft painted edges in HD-2D, but only after a look in motion."""
    def test_soft_edges_need_their_proof(self):
        from unittest import mock as m
        from exams.studio import grade_delivery as d
        with tempfile.TemporaryDirectory() as t:
            root = pathlib.Path(t)
            (root / 'proof.png').write_bytes(b'x')
            (root / 'part.txt').write_text('x')
            put = lambda name, v: (root / name).write_text(json.dumps(v))
            put('asset_catalog.json', {'part': dict(source='part.txt', rights='part.txt')})
            put(d.studio.LINK, {})
            base = dict(assets=['part'], scale=[1, 1, 1], rotation=[0, 0, 0], collision='convex', peak_vram_gb=1, ppu=32, reference_ppu=32,
                        atlas_padding_px=2, material_slots=1, orm_srgb=False, alpha='translucent', surface='painted_sprite', soft_edge_proof='proof.png')

            def why(style='hd2d', **change):
                put('delivery.json', {k: v for k, v in dict(base, **change).items() if v is not None})
                link = dict(engine='godot', style=style)
                with m.patch.object(d.studio, 'linked', return_value=link), m.patch.object(d.studio, 'performance_budget', return_value={}), \
                        m.patch.object(d.studio, 'needs_cpp', side_effect=StopIteration), m.patch('harness.training_guard.validate_delivery_asset'):
                    try:
                        d.grade(root)
                    except StopIteration:
                        return 'past the sprite checks'
                    except ValueError as e:
                        return str(e)
            self.assertEqual(why(), 'past the sprite checks')
            self.assertIn('soft_edge_proof', why(soft_edge_proof=None))
            self.assertIn('evidence', why(soft_edge_proof='gone.png'))
            self.assertEqual(why(surface='stone'), 'unjustified translucency')
            self.assertEqual(why(style='3d'), 'unjustified translucency')
