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
