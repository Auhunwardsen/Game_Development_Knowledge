"""MetaHuman 5.6-5.9 ecosystem, no-AI-training guardrails, engine-lock delivery checks, and CC0 alternatives."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'harness'))

from attach_game import attach
from exams.studio.grade_delivery import grade
from harness import studio, tool_registry, training_guard


class MetaHumanPipelineTests(unittest.TestCase):
    def test_toolbox_registers_metahuman_mutable_and_cc0_human_tools(self):
        rows = {item['id']: item for item in tool_registry.read()}
        expected = {
            'MetaHumanCharacter',
            'MetaHumanCoreTech',
            'MetaHumanAnimator',
            'MetaHumanLiveLink',
            'RigLogic',
            'Mutable',
            'ChaosOutfitAsset',
            'DNACalib',
            'CharacterDNAAddon',
            'MPFB2',
            'CharMorph',
            'ARKitBlendshapeHelper',
        }
        self.assertTrue(expected <= set(rows), expected - set(rows))
        for name in ('MetaHumanCharacter', 'MetaHumanCoreTech', 'MetaHumanAnimator',
                     'MetaHumanLiveLink', 'RigLogic', 'Mutable', 'ChaosOutfitAsset'):
            self.assertEqual(rows[name]['kind'], 'ue_plugin')
            self.assertTrue(rows[name]['detect_path'].endswith('.uplugin'))
        self.assertEqual(set(rows['MPFB2']['engines']), {'blender', 'godot', 'unity', 'unreal'})

        ue_hit = '\n'.join(tool_registry.section('Unreal MetaHuman facial lip sync Mutable anti-clipping', False))
        for name in ('MetaHumanAnimator', 'MetaHumanLiveLink', 'Mutable'):
            self.assertIn(name, ue_hit)

        godot_hit = '\n'.join(tool_registry.section('Godot CC0 parametric human character ARKit blendshapes', False))
        self.assertIn('MPFB2', godot_hit)
        self.assertIn('ARKitBlendshapeHelper', godot_hit)

    def test_hub_blocks_tracked_dna_binaries(self):
        self.assertTrue(studio.prohibited('characters/hero_head.dna'))
        self.assertTrue(studio.prohibited('Content/MetaHumans/Ada/Face.DNA'))
        self.assertFalse(studio.prohibited('docs/METAHUMAN_AND_DIGITAL_HUMANS.md'))

    def test_training_guard_allows_cc0_and_mit_code_but_blocks_metahuman_training(self):
        # Golden: MPFB2 CC0, CharMorph Vitruvian CC0, OpenRigLogic MIT code, and restricted doc leads pass.
        self.assertFalse(training_guard.is_training_prohibited_record({
            'id': 'mpfb2-human-01',
            'license': 'CC0-1.0',
            'origin': 'MPFB2 MakeHuman',
            'type': 'asset',
        }))
        self.assertFalse(training_guard.is_training_prohibited_record({
            'id': 'openriglogic-lib',
            'license': 'MIT',
            'origin': 'OpenRigLogic C++ SDK',
            'type': 'code',
        }))
        self.assertEqual(training_guard.check_dataset_sources({
            'mpfb2': {'repo': 'fixture:mpfb2', 'license': 'CC0-1.0', 'type': 'code'},
            'openriglogic': {'repo': 'fixture:openriglogic', 'license': 'MIT', 'type': 'code'},
        }), [])

        # Broken twins: MetaHuman, .dna, ActorCore, City Sample, and MB-Lab AGPL sources are blocked from training.
        bad_sources = training_guard.check_dataset_sources({
            'mh_pack': {'repo': 'fixture:MetaHuman_Sample', 'license': 'UE-EULA'},
            'mblab_pack': {'repo': 'fixture:MB-Lab-Characters', 'license': 'AGPL-3.0'},
        })
        self.assertEqual(len(bad_sources), 2)

        bad_items = training_guard.check_dataset_items({
            'rigging-and-animation': [
                {'id': 'bad-1', 'source': 'metahuman_creator', 'path': 'Ada/FaceMesh.dna'},
                {'id': 'ok-1', 'source': 'mpfb2', 'path': 'human_base.glb'},
            ]
        })
        self.assertEqual(len(bad_items), 1)
        self.assertIn('bad-1', bad_items[0])

        with self.assertRaisesRegex(ValueError, 'prohibited on MetaHuman'):
            training_guard.check_study_files([Path('exports/MetaHuman_Hero.glb')])
        with self.assertRaisesRegex(ValueError, 'prohibited on MetaHuman'):
            training_guard.check_study_files([Path('rigs/head_rig.dna')])
        training_guard.check_study_files([Path('exports/mpfb2_villager.glb')])

    def test_repository_audit_catches_training_approved_metahuman_records_and_dna_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'harness/datasets').mkdir(parents=True)
            (root / 'harness/datasets/sources.json').write_text(
                json.dumps({'godot': {'license': 'MIT', 'version': '1', 'credit': 'Godot'}}),
                encoding='utf-8',
            )
            batch = root / 'batches/b1'
            batch.mkdir(parents=True)
            (batch / 'asset-records.json').write_text(json.dumps([{
                'id': 'mh-hero',
                'provenance': {'origin': 'MetaHuman Creator UE 5.8', 'rights_cleared': True},
                'training_approved': False,
            }]), encoding='utf-8')
            (batch / 'reference-records.json').write_text(json.dumps([{
                'id': 'mh-docs',
                'url': 'fixture:metahuman-docs',
                'title': 'MetaHuman Creator Docs',
                'type': 'documentation',
                'inspection': 'reviewed',
                'training_rights': 'restricted',
                'redistribution_rights': 'restricted',
            }]), encoding='utf-8')
            self.assertEqual(training_guard.audit(root), [])

            # Flipping training_approved / training_rights or dropping a .dna binary must fail audit.
            (batch / 'asset-records.json').write_text(json.dumps([{
                'id': 'mh-hero',
                'provenance': {'origin': 'MetaHuman Creator UE 5.8', 'rights_cleared': True},
                'training_approved': True,
            }]), encoding='utf-8')
            (batch / 'reference-records.json').write_text(json.dumps([{
                'id': 'mh-docs',
                'url': 'fixture:metahuman-docs',
                'title': 'MetaHuman Creator Docs',
                'type': 'documentation',
                'inspection': 'training_approved',
                'training_rights': 'approved',
                'redistribution_rights': 'restricted',
            }]), encoding='utf-8')
            (batch / 'Ada.dna').write_bytes(b'DNA')
            errs = training_guard.audit(root)
            self.assertEqual(len(errs), 3, errs)

    def test_delivery_allows_ue56_metahuman_cross_engine_but_locks_ue_only_and_blocks_agpl_and_ai_training(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch.multiple(studio, REGISTRY=base / 'projects.json', QUEUE=base / 'queue.md',
                                RULES=base / 'rules.json'), patch.dict(os.environ, AGENT_ROLE='retrain-curator'):
                studio.dump(studio.RULES, [])

                def make_game(folder_name, engine, version):
                    game = base / folder_name
                    subprocess.run(['git', 'init', '-q', game], check=True)
                    attach(game, dict(
                        engine=engine,
                        version=version,
                        genre='Action RPG',
                        perspective='third person',
                        style='3d',
                        roles=['animation'],
                        implementation='GDScript' if engine == 'godot' else 'Blueprints',
                    ))
                    for name in ('rights.txt', 'source.txt'):
                        (game / name).write_text('verified provenance', encoding='utf-8')
                    frames = []
                    for i, pic in enumerate(('character.png', 'godot_showcase.png', 'rover.png')):
                        shutil.copyfile(ROOT / 'lab/previews' / pic, game / pic)
                        frames.append(dict(capture=pic, seconds=i, camera_xyz=[i, 0, 0], light_xyz=[0, i, 0]))
                    samples = [dict(
                        seconds=f['seconds'],
                        camera_xyz=f['camera_xyz'],
                        light_xyz=f['light_xyz'],
                        capture_sha256=hashlib.sha256((game / f['capture']).read_bytes()).hexdigest(),
                        vram_gb=4 + i,
                    ) for i, f in enumerate(frames)]
                    studio.dump(game / 'engine.json', samples)
                    studio.dump(game / 'delivery.json', dict(
                        assets=['hero'],
                        scale=[1, 1, 1],
                        rotation=[0, 0, 0],
                        collision='convex',
                        peak_vram_gb=6,
                        material_slots=2,
                        orm_srgb=False,
                        alpha='masked',
                        frames=frames,
                        telemetry='engine.json',
                    ))
                    return game

                godot_game = make_game('godot_game', 'godot', '4.8')
                ue_game = make_game('ue_game', 'ue5', '5.9')

                # 1. UE 5.6+ MetaHuman under standard UE-EULA is permitted in Godot AND UE5 when training_approved is False.
                for g in (godot_game, ue_game):
                    studio.dump(g / 'asset_catalog.json', {
                        'hero': dict(human_made=True, license='UE-EULA', origin='MetaHuman Creator UE 5.9',
                                     training_approved=False, rights='rights.txt', source='source.txt')
                    })
                    self.assertIn('asset_hash', grade(g))

                # 2. Marking a MetaHuman / UE-EULA asset training_approved=True is rejected even in a valid game delivery.
                studio.dump(ue_game / 'asset_catalog.json', {
                    'hero': dict(human_made=True, license='UE-EULA', origin='MetaHuman Creator UE 5.9',
                                 training_approved=True, rights='rights.txt', source='source.txt')
                })
                with self.assertRaisesRegex(ValueError, 'prohibits AI dataset or model training'):
                    grade(ue_game)

                # 3. Legacy UE <= 5.5 MHC or City Sample crowds (UE-Only) pass in UE5, but fail in Godot.
                for g in (ue_game, godot_game):
                    studio.dump(g / 'asset_catalog.json', {
                        'hero': dict(human_made=True, license='UE-Only', origin='City Sample Crowd MetaHuman',
                                     training_approved=False, rights='rights.txt', source='source.txt')
                    })
                self.assertIn('asset_hash', grade(ue_game))
                with self.assertRaisesRegex(ValueError, 'requires engine ue5'):
                    grade(godot_game)

                # 4. MPFB2 CC0 passes in Godot, while MB-Lab AGPL base mesh is blocked.
                studio.dump(godot_game / 'asset_catalog.json', {
                    'hero': dict(human_made=True, license='CC0', origin='MPFB2 MakeHuman',
                                 rights='rights.txt', source='source.txt')
                })
                self.assertIn('asset_hash', grade(godot_game))

                studio.dump(godot_game / 'asset_catalog.json', {
                    'hero': dict(human_made=True, license='free', origin='CharMorph MB-Lab AGPL-3.0 mesh',
                                 rights='rights.txt', source='source.txt')
                })
                with self.assertRaisesRegex(ValueError, 'AGPL/MB-Lab'):
                    grade(godot_game)


if __name__ == '__main__':
    unittest.main()
