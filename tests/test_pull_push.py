"""Procedural IK/FK pull-push rigging, character rig hygiene, deformation topology, locomotion/camera and MetaHuman 5.6-5.9.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_pull_push():
    import math
    from dataclasses import replace
    from pathlib import Path
    import sys
    import unittest
    from unittest.mock import patch
    import argparse
    import tempfile
    import subprocess

    import gdk
    from harness import rigging, studio
    from harness.project_setup import setup

    sys.path.insert(0,str(studio.ROOT/'skills/human-animation/scripts'))
    import pull_push_ik as ik
    sys.path.pop(0)


    class Chains(unittest.TestCase):
        leg = ik.Limb((0,0,.8),(.3,0,.4),ik.ZERO,ik.ZERO,(1,0,0),1.,False)

        def test_reach(self):
            arm=replace(self.leg,arm=True,target=(0,0,-.4))
            self.assertEqual(self.leg.demand(ik.ZERO),ik.ZERO)
            self.assertAlmostEqual(arm.demand(ik.ZERO)[2],-.2)
            self.assertAlmostEqual(replace(arm,target=(0,0,-.1)).demand(ik.ZERO)[2],-.025)
            goals=ik.body_goals({'a':arm,'b':replace(arm,target=(0,0,2))})
            self.assertEqual(goals['pelvis'],ik.ZERO)
            self.assertAlmostEqual(goals['clavicles']['a'][2],-.08)
            self.assertGreater(ik.solve(arm,arm.base)[3],.2)

        def test_crouch_and_lock(self):
            latch=ik.Plant()
            latch.sample(self.leg.tip,begin=True)
            for dz in (0,-.05,-.4,-.7,.4):
                push=ik.limit_core(ik.ZERO,(0,0,dz),[self.leg])
                base=ik.add(self.leg.base,push)
                self.assertEqual(latch.sample(base,begin=True),self.leg.tip)
                joint,tip,pole,err=ik.solve(self.leg,base)
                self.assertLess(err,1e-7)
                self.assertGreater(joint[0],0)
            self.assertIsNone(latch.sample(base,reset=True))
            with self.assertRaises(ValueError):
                ik.limit_core((0,0,1),(0,0,2),[self.leg])

        def test_bend_plane(self):
            previous=(1,0,0)
            for degree in range(181):
                angle=math.radians(degree)
                hint=(math.cos(angle),math.sin(angle),0)
                pole=ik.bend_direction((0,0,1),hint,previous)
                self.assertGreater(ik.dot(pole,previous),.99)
                previous=pole
            self.assertGreater(ik.dot(ik.bend_direction((0,0,1),(0,0,1),previous),previous),.99)
            self.assertGreater(ik.dot(ik.bend_direction((0,0,1),(1,0,0),previous),previous),.99)

        def test_blend_and_repeat(self):
            for i in range(101):
                limb=replace(self.leg,alpha=ik.smooth(i/100),target=(.2,.1,0))
                result=ik.solve(limb,limb.base)
                joint,tip,_,_=result
                self.assertEqual(result,ik.solve(limb,limb.base))
                self.assertAlmostEqual(ik.length(ik.sub(joint,limb.base)),.5)
                self.assertAlmostEqual(ik.length(ik.sub(tip,joint)),.5)
                if i==0:
                    self.assertEqual((joint,tip),(limb.middle,limb.tip))
            self.assertLess(result[3],1e-7)

        def test_spring(self):
            for hz in (30,60,120):
                pos=vel=ik.ZERO
                for _ in range(hz//2):
                    pos,vel=ik.spring(pos,vel,(1,0,0),1/hz)
                self.assertAlmostEqual(pos[0],1-10*math.exp(-9))

        def test_local_intake(self):
            with tempfile.TemporaryDirectory() as tmp:
                link=dict(engine='godot',version='4.4')
                self.assertIn('Before rig edits ask for', '\n'.join(rigging.instructions(link,tmp)))
                path=Path(tmp)/'gdk-rig.json'
                studio.dump(path,dict(skeleton='custom',use_cases='reach',existing_setup='FK only'))
                info=rigging.intake(tmp,link)
                self.assertEqual(info['tool'],'godot 4.4')
                self.assertEqual(set(info),set(rigging.FIELDS))
                self.assertNotIn('tool',rigging.intake(tmp,dict(engine='custom',version='3')))
                studio.dump(path,dict(tool='unsafe\nmultiline'))
                with self.assertRaises(ValueError):
                    rigging.intake(tmp,link)

        def test_route_and_scope(self):
            for query in ('FBIK','IK/FK','pull chain','pole vector','foot locking','two-bone solver'):
                self.assertEqual(gdk.route(query,['gameplay'])[0],'animation')
            self.assertFalse(rigging.applies('push notifications and pull requests'))
            with tempfile.TemporaryDirectory() as tmp, patch.object(studio,'REGISTRY',Path(tmp)/'registry.json'):
                game=Path(tmp)/'Game Rig'
                subprocess.run(['git','init','-q',game],check=True)
                setup(game,argparse.Namespace(engine='godot',version='4.4',roles=None,style='3d',
                      genre=None,perspective=None,implementation=None,no_agents=True))
                proc=subprocess.run(['git','gdk','task','FBIK','--maker','Animator'],cwd=game,capture_output=True,text=True,encoding='utf8',errors='replace')
                if proc.returncode!=0 and os.name=='nt' and ('NtCreateDirectoryObject' in proc.stderr or proc.returncode in (66,128)):
                    alias=subprocess.check_output(['git','config','--get','alias.gdk'],cwd=game,encoding='utf8')
                    self.assertIn('gdk.py',alias)
                    out=subprocess.check_output([sys.executable,'-B',str(studio.ROOT/'gdk.py'),'task','FBIK','--maker','Animator'],cwd=game,encoding='utf8')
                else:
                    self.assertEqual(proc.returncode,0,proc.stderr)
                    out=proc.stdout
                self.assertIn(rigging.GUIDE,out)
                self.assertIn('roles animation',out)
                state=studio.read(next(gdk.storage(game).glob('*/task.json')))
                self.assertFalse(state['gap'])
                self.assertTrue(state['visual'])
                for key in (rigging.SKILL,rigging.CONTACT,rigging.TWIST,'standard'):
                    self.assertIn(key.removeprefix('game-dev/'),state['scope'])
    return {'Chains': Chains}

for _cls_name, _cls_obj in _section_pull_push().items():
    _export = {'Chains': 'Chains'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_metahuman_pipeline():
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
    return {'MetaHumanPipelineTests': MetaHumanPipelineTests}

for _cls_name, _cls_obj in _section_metahuman_pipeline().items():
    _export = {'MetaHumanPipelineTests': 'MetaHumanPipelineTests'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_character_rig():
    """Face, hair and cloth grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
    import copy,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_character_rig as G,make_character_rig as M
    save=M.save
    class Rig(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def file(s,k,seed=1,F=None,change=None):
      """One synthetic file; change(nodes by name, materials) may spoil it before it is written."""
      b=M.briefs(seed)[k];p=s.d/'x.glb'
      def w(path,nodes,mats=(),pics=()):
       mats=copy.deepcopy(list(mats))
       x=change({n['name']:n for n in nodes},mats) if change else None;nodes=x if isinstance(x,list) and x and isinstance(x[0],dict) and 'name' in x[0] else nodes
       save(path,nodes,mats,pics)
      with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,103]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_faces_broken_by_hand(s):
      seed=next(i for i in range(99) if M.briefs(i)['face_simple']['face_name']=='Head')
      def names(f):return lambda N,m:N['Head']['mesh_extras'].update(targetNames=f(N['Head']['mesh_extras']['targetNames']))
      def move(f):
       def g(N,m):T=N['Head']['P'][0]['targets'];T[:]=[f(i,x.copy()) for i,x in enumerate(T)]
       return g
      C=dict(no_names=(lambda N,m:N['Head']['mesh_extras'].pop('targetNames'),'morph_names'),a_text_instead_of_a_list=(names(','.join),'morph_names'),one_name_twice=(names(lambda n:[n[1],*n[1:]]),'morph_names'),all_small_letters=(names(lambda n:[x.lower() for x in n]),'morph_names'),not_a_number=(move(lambda i,x:x*np.nan if i==2 else x),'morph_moves'),nothing_moves=(move(lambda i,x:x*0),'morph_moves'),whole_head_shifted=(move(lambda i,x:x*0+[0,.002,0]),'morph_distinct'),one_shape_everywhere=(move(lambda i,x:x*0+[0,0,.002] if i==0 else x),'morph_sides'),corrective_without_angle=(names(lambda n:n[:17]+['corr_elbow']+n[18:]) if M.briefs(seed)['face_simple']['correctives'] else lambda N,m:(N['Head']['mesh_extras']['targetNames'].append('corr_elbow'),N['Head']['P'][0]['targets'].append(N['Head']['P'][0]['targets'][0])),'morph_names'),turned_to_the_back=(lambda N,m:N['Head'].update(rotation=[0,1,0,0]),'morph_sides'),shapes_lost=(lambda N,m:N['Head']['P'][0].pop('targets'),'morph_names'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('face_simple',seed,None,f)),k)
     def test_hair_broken_by_hand(s):
      seed=next(i for i in range(99) if not M.briefs(i)['hair_cards']['long_u']);H=lambda N:N['Hair_Cards']['P'][0]
      C=dict(strands_run_along_u=(lambda N,m:H(N).update(TEXCOORD_0=H(N)['TEXCOORD_0'][:,::-1],TANGENT=np.c_[np.cross(H(N)['NORMAL'],H(N)['TANGENT'][:,:3]),H(N)['TANGENT'][:,3]]),'hair_anisotropy'),strength_zero=(lambda N,m:m[1]['extensions']['KHR_materials_anisotropy'].update(anisotropyStrength=0),'hair_anisotropy'),no_tangents=(lambda N,m:H(N).pop('TANGENT'),'hair_anisotropy'),opaque_cards=(lambda N,m:m[1].update(alphaMode='OPAQUE') or m[1].pop('alphaCutoff',0),'hair_alpha'),no_picture=(lambda N,m:m[1]['pbrMetallicRoughness'].pop('baseColorTexture'),'hair_alpha'),all_cards_inside_the_head=(lambda N,m:H(N).update(POSITION=H(N)['POSITION']*.01+[.03,.12,0]),'hair_layers'),uvs_in_one_point=(lambda N,m:H(N).update(TEXCOORD_0=H(N)['TEXCOORD_0']*0),'hair_alpha'))
      for k,(f,c) in C.items():
       p,b=s.file('hair_cards',seed,None,f);b['characters']['hair']['alpha_modes']=['MASK','BLEND'];s.assertIn(c,s.bad(p,b),k)
     def test_cloth_broken_by_hand(s):
      c=lambda N:N['Cloth_Cape']['P'][0]
      def color(f):
       def g(N,m):a=c(N)['COLOR_0'];z=a/(255. if a.dtype==np.uint8 else 1.);c(N)['COLOR_0']=f(z)
       return g
      prox=lambda f:lambda N,m:f(next(n for k,n in N.items() if k.startswith('UCP_')))
      C=dict(one_means_pinned=(color(lambda z:1-z),'cloth_mask'),all_white=(color(lambda z:z*0+1),'cloth_mask'),all_pinned=(color(lambda z:z*0),'cloth_mask'),mask_in_green=(color(lambda z:z[:,[1,0,2,3]]),'cloth_mask'),white_first_mask_second=(lambda N,m:c(N).update(COLOR_1=c(N)['COLOR_0'],COLOR_0=c(N)['COLOR_0']*0+(255 if c(N)['COLOR_0'].dtype==np.uint8 else 1)),'cloth_mask'),
       bent_proxy=(prox(lambda n:n['P'][0].update(POSITION=n['P'][0]['POSITION']+np.c_[n['P'][0]['POSITION'][:,1]**2,n['P'][0]['POSITION'][:,:2]*0])),'cloth_proxies'),radius_in_centimeters=(prox(lambda n:n['extras'].update(radius_m=n['extras']['radius_m']*100)),'cloth_proxies'),length_wrong=(prox(lambda n:n['extras'].update(length_m=n['extras']['length_m']*1.5)),'cloth_proxies'),proxies_beside_the_body=(lambda N,m:[n.update(translation=[1,n['translation'][1],0]) for k,n in N.items() if k[:3] in('UCP','USP')] and None,'cloth_proxies'),no_proxies=(lambda N,m:[n for k,n in N.items() if k[:3] not in('UCP','USP')],'cloth_proxies'),no_cloth=(lambda N,m:N['Cloth_Cape'].update(name='Cape',mesh_name='Cape'),'cloth_mask'))
      for k,(f,w) in C.items():s.assertIn(w,s.bad(*s.file('cloak',2,None,f)),k)
     def test_good_variants_pass(s):
      """Names spread over two meshes, a second level without shapes, and long cards mapped along U."""
      seed=next(i for i in range(99) if M.briefs(i)['face_simple']['face_name']=='Head' and M.briefs(i)['face_simple']['correctives']==0)
      def split(N,m):
       h=N['Head'];n=h['mesh_extras'].pop('targetNames');q=h['P'][0];t=q['targets'];a,b=dict(q,targets=t[:9]),dict(q,targets=t[9:]);e=h['mesh_extras'];return [dict(h,P=[a],mesh_extras=dict(e,targetNames=n[:9])),dict(h,name='Teeth',P=[b],mesh_extras=dict(targetNames=n[9:])),dict(h,name='Head_LOD1',P=[dict(f=q['f'],POSITION=q['POSITION'])],mesh_extras={})]+[x for k,x in N.items() if k!='Head']
      s.assertEqual(s.bad(*s.file('face_simple',seed,None,split)),[])
      seed=next(i for i in range(99) if M.briefs(i)['hair_cards']['long_u']);s.assertEqual(s.bad(*s.file('hair_cards',seed)),[])
     def test_not_required_and_not_found_are_visible(s):
      p,b=s.file('cloak',3);r=s.rows(p,b);s.assertTrue(all('not required' in r[c][1] for c in G.CHECKS[:6]) and all('not checked' in r[c][1] for c in G.CHECKS[6:10]))
      b['characters']['hair']['required']=True;b['characters']['face']['shapes_required']=M.A17;b['characters']['eyes']['joints']=['eye_l'];r=s.rows(p,b);s.assertTrue(all(not r[c][3] for c in G.CHECKS[:10] if c!='viseme_map'));s.assertTrue(all('nothing found' in r[c][1] for c in ('morph_names','morph_distinct','hair_alpha','hair_triangles')))
     def test_a_missing_field_is_named(s):
      for k,part,F in (('face_simple','face',['shapes_required','shapes_optional','extra_prefixes','shape_move_min_mm','corrective_pattern','visemes']),('face_simple','eyes',['joints']),('hair_cards','hair',['required','mesh_prefix','alpha_modes','alpha_cutoff','layers_max','triangles_max','anisotropy_required','anisotropy_strength']),('cloak','cloth',['required','mesh_prefix','pin_channel','pin_meaning','pinned_share','proxy_prefixes','proxy_extras','proxies','proxy_radius_m'])):
       p,b=s.file(k)
       for f in F:c=copy.deepcopy(b);del c['characters'][part][f];s.assertTrue(any(f'lacks characters.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
      s.assertFalse(any(x[3] for x in G.grade(p,{})))
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('face_cloth');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_bytes(b'junk');s.assertEqual(s.bad(p,b),G.CHECKS)
     def test_golden_pack_and_real_specs(s):
      import resolve_spec as R
      q=R.plain(R.resolve(dict(asset='crate')))
      for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not ' in str(c[1]) for c in r),r)
      q=R.plain(R.resolve(dict(asset='soldier')));p,b=s.file('cloak',3);r=s.rows(p,q);s.assertFalse(any('lacks' in str(c[1]) for c in r.values()));s.assertIn('nothing found',r['morph_names'][1]);s.assertTrue(r['cloth_mask'][3])
      p,b=s.file('face_simple',5);c=b['characters'];r=G.grade(p,dict(q,characters=dict(q['characters'],face=dict(q['characters']['face'],standard='simple_17',shapes_required=M.A17,visemes=M.SAY))));s.assertEqual([x[0] for x in r if not x[3]],[])
    return {'Rig': Rig}

for _cls_name, _cls_obj in _section_character_rig().items():
    _export = {'Rig': 'Rig'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_deformation_topology():
    """Bend topology grader: good limbs, every twin, and files broken by hand in other ways."""
    import contextlib,io,json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('exams','tools')]
    import grade_deformation_topology as G,make_deformation_topology as M,make_depth,make_mesh3d,resolve_spec as S
    pack=M.pack;GOLD=root/'exams/golden/fps_slice'
    spec=lambda asset='soldier',genre='tactical_fps',**o:S.plain(S.resolve(dict(asset=asset,genre=genre,overrides={'geometry.'+k:v for k,v in o.items()})))
    class Topology(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def file(s,k='bend_limb',seed=1,F=None,change=None,**new):
      """One synthetic file; change(nodes, meshes, skins) may spoil it before it is written."""
      b=M.briefs(seed)[k]|new;p=s.d/'x.glb';p.with_suffix('.obj').unlink(missing_ok=True)
      def w(path,nodes,meshes,skins=()):
       skins=[(list(j),np.array(m)) for j,m in skins]
       if change:change(nodes,meshes,skins)
       pack(path,nodes,meshes,skins=skins)
      with mock.patch.object(M,'pack',w):M.MAKE[k](p,b,np.random.default_rng([seed,89]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(5):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_all_ways_to_cut_the_quads_pass(s):
      for seed in range(3):
       for d in M.DIAG:
        p,b=s.file(seed=seed,diagonals=d);r=G.report(p,b);s.assertTrue(all(v['passed'] for v in r['checks'].values()),(seed,d));s.assertEqual((r['reported']['lower']['pole'],r['reported']['lower']['quads']),(4,1.))
     def test_other_ways_to_break_a_limb(s):
      one=lambda m:m[0][0]
      def rows(m):return one(m)['weights'][:,1]
      def never(n,m,k):w=one(m)['weights'];w[:,1]*=.8;w[:,0]=1-w[:,1]
      def flat(n,m,k):w=one(m)['weights'];w[:,1]=.3;w[:,0]=.7
      def crack(n,m,k): # the skin is torn open around the limb
       p=one(m);up=rows(m)[p['f']].mean(1)>.5;w,t=np.unique(p['f']*2+up[:,None],return_inverse=True);p.update({x:p[x][w//2] for x in('v','n','uv','joints','weights')},f=t.reshape(-1,3));p['v']=p['v']+np.where(w%2,.002,0)[:,None]*(k[0][1][0][:3,3]-k[0][1][1][:3,3])
      def doubled(n,m,k):p=one(m);p['f']=np.r_[p['f'],p['f'][:,::-1]]
      def needle(n,m,k):p=one(m);i=int(abs(rows(m)-.5).argmin());t=p['f'][(p['f']==i).any(1)][0];p['f']=np.r_[p['f'],[[t[0],t[1],t[0]]]]
      def far(n,m,k):one(m)['joints'][5]=[0,7,0,0];one(m)['weights'][5]=[.5,.5,0,0]
      def spike(n,m,k):v=one(m)['v'];i=abs(rows(m)-.5).argmin();v[np.isclose(v,v[i]).all(1)]*=1.8
      C=dict(weights_stop_at_80_percent=(never,'bend_loops'),no_crease_anywhere=(flat,'bend_loops'),torn_open=(crack,'bend_loops'),every_face_twice=(doubled,'quads_on_the_bend'),needle_triangle=(needle,'no_dead_triangles'),bone_that_is_not_there=(far,'mesh_and_weights'),
       no_weights=(lambda n,m,k:[one(m).pop(x) for x in('joints','weights')],'mesh_and_weights'),nan_weight=(lambda n,m,k:one(m)['weights'].__setitem__(3,np.nan),'mesh_and_weights'),only_the_far_level=(lambda n,m,k:n[0].update(name='SK_Limb_LOD1'),'mesh_and_weights'),only_a_hull=(lambda n,m,k:n[0].update(name='UCX_Limb'),'mesh_and_weights'),mesh_lost_its_skin=(lambda n,m,k:n[0].pop('skin'),'mesh_and_weights'),bind_moved=(lambda n,m,k:k[0][1].__setitem__(np.s_[:,:3,3],k[0][1][:,:3,3]+.3),'pivot_on_the_crease'))
      for k,(f,c) in C.items():
       for seed in (1,2):s.assertIn(c,s.bad(*s.file(seed=seed,change=f)),(k,seed))
     def test_one_bending_ring_is_three_rings(s):p,b=s.file(spacing=2.9,width=2.,rings=7);s.assertEqual(s.bad(p,b),[]);b['geometry']['bend_loops_min']=4;s.assertEqual(s.bad(p,b),['bend_loops'])
     def test_units_bone_order_and_split_meshes_do_not_matter(s):
      def big(n,m,k):m[0][0]['v']=m[0][0]['v']*100;k[0][1][:,:3,3]*=100
      def flat(n,m,k):n[1].pop('children') # two bones without a common parent
      def two(n,m,k): # cut into two nodes across the bend, sharing one skin
       p=m[0][0];up=p['weights'][p['f'],1].mean(1)>.5;m[0]=[dict(p,f=p['f'][up])];m.append([dict(p,f=p['f'][~up])]);n.append(dict(name='Other',mesh=1,skin=0))
      def swapped(n,m,k):k[0]=(k[0][0][::-1],k[0][1][::-1]);m[0][0]['joints']=np.where(m[0][0]['weights']>0,1-m[0][0]['joints'],0)
      for f in (big,flat,two,swapped):
       for seed in (1,2):s.assertEqual(s.bad(*s.file(seed=seed,change=f)),[],(f.__name__,seed))
      s.assertIn('pivot_on_the_crease',s.bad(*s.file(F='pivot_off_the_crease',change=flat)))
     def test_rigid_is_said_out_loud(s):
      for n,a in (('SK_FragGrenade','frag_grenade'),('SK_Rifle_Carbine','rifle'),('SK_TacticalTruck','tactical_truck')):
       R=G.grade(GOLD/(n+'.glb'),spec(a));s.assertTrue(all(c[3] for c in R),n);s.assertEqual({c[1] for c in R[1:]},{'not required: rigid'});s.assertIn('rigid',R[0][1]);s.assertIn('2 lower levels',R[0][1])
      R=G.grade(GOLD/'SK_Rifle_Carbine.glb',spec('soldier'));s.assertFalse(any(c[3] for c in R));s.assertIn('deformation is required',R[1][1]);s.assertEqual(s.bad(GOLD/'SK_Rifle_Carbine.glb',spec('soldier',deformation_required=False)),[])
      s.assertEqual(s.bad(GOLD/'SK_Rifle_Carbine.glb',spec('rifle',quad_cage_required=True)),['cage_matches'])
     def test_a_blended_prop_is_still_judged(s):
      for F,want in ((None,[]),('six_pole_on_crease',['crease_poles'])):p,_=s.file(F=F);s.assertEqual(s.bad(p,spec('crate')),want)
     def test_older_exam_limbs_pass(s):
      p=s.d/'a.glb';make_mesh3d.skin_loop(p,make_mesh3d.briefs(7)['skin_loop'],np.random.default_rng(1));s.assertEqual(s.bad(p,spec()),[]);make_depth.rig_clip(p,make_depth.briefs(7)['rig_clip'],np.random.default_rng(1));s.assertEqual(s.bad(p,spec()),[])
     def test_not_checkable_without_a_cage(s):
      p,b=s.file();R={c[0]:c for c in G.grade(p,b)};s.assertIn('not checkable',R['cage_sides'][1]);s.assertIn('not checkable',R['cage_matches'][1]);b['geometry']['quad_cage_required']=True;s.assertEqual(s.bad(p,b),['cage_matches','cage_sides'])
      p,b=s.file(F='every_triangle_split_in_three');R={c[0]:c for c in G.grade(p,spec('crate'))};[s.assertTrue(R[c][3] and 'not checkable' in R[c][1],c) for c in('quads_on_the_bend','crease_poles')];s.assertEqual(s.bad(p,spec()),['quads_on_the_bend','crease_poles'])
     def test_cages(s):
      p,b=s.file('bend_cage',3);o=p.with_suffix('.obj');t=o.read_text();s.assertEqual(s.bad(p,b),[]);s.assertIn('4 sides',dict((c[0],c[1]) for c in G.grade(p,b))['cage_sides'])
      turned=''.join('v {1} {0} {2}\n'.format(*l.split()[1:]) if l[0]=='v' else l+'\n' for l in t.splitlines());first=next(l for l in t.splitlines() if l[0]=='f')
      for n,x in dict(turned=turned,one_face_less=t.replace(first+'\n','',1),one_face_twice=t+first+'\n',text='hello',no_faces=t.split('f ')[0],index_too_big=t+'f 1 2 99999\n').items():o.write_text(x);s.assertIn('cage_matches',s.bad(p,b),n)
      o.write_text(t.replace('f ','g x\ns 1\nf ',1).replace(first,' '.join(['f']+[x+'/1/1' for x in first.split()[1:]])));s.assertEqual(s.bad(p,b),[])
     def test_limits_come_from_the_spec(s):
      p,b=s.file()
      for k,v,c in (('bend_loops_min',12,'bend_loops'),('crease_pole_edges_max',3,'crease_poles'),('bend_girth_min',1.5,'crease_girth'),('bend_stretch_max',1.01,'bend_stretch')):x=json.loads(json.dumps(b));x['geometry'][k]=v;s.assertEqual(s.bad(p,x),[c],k)
     def test_missing_fields_are_named(s):
      p,b=s.file()
      for k in (*G.NUM,*G.BOOL):x=json.loads(json.dumps(b));del x['geometry'][k];R=G.grade(p,x);s.assertFalse(any(c[3] for c in R));s.assertTrue(all('geometry.'+k in c[1] for c in R),k)
      b['geometry']['bend_loops_min']='3';s.assertIn('geometry.bend_loops_min',G.grade(p,b)[0][1])
      for x in ({},[],dict(geometry=None)):s.assertFalse(any(c[3] for c in G.grade(p,x)))
     def test_damaged_files_fail_every_check(s):
      p,b=s.file();p.write_bytes(p.read_bytes()[:3000]);R=G.grade(p,b);s.assertEqual([c[0] for c in R],G.CHECKS);s.assertFalse(any(c[3] for c in R));s.assertFalse(any(c[3] for c in G.grade(s.d/'none.glb',b)))
     def test_command_line_and_tagged_specs(s):
      p,b=s.file();t=S.resolve(b['request']);s.assertEqual(G.grade(p,t),G.grade(p,b));q=s.d/'resolved_spec.json';q.write_text(json.dumps(t))
      with contextlib.redirect_stdout(io.StringIO()) as o:s.assertEqual(G.main([str(p),str(q),'--save',str(s.d/'r.json')]),False);s.file(F='six_pole_on_crease');s.assertEqual(G.main([str(p),str(q)]),True)
      s.assertIn('FAIL crease_poles',o.getvalue());s.assertEqual(set(json.loads((s.d/'r.json').read_text())['checks']),set(G.CHECKS))
    return {'Topology': Topology}

for _cls_name, _cls_obj in _section_deformation_topology().items():
    _export = {'Topology': 'Topology'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_locomotion_camera():
    """Motion and camera grader: good files, every twin, files broken by hand in other ways, good files of other shapes, specs with holes."""
    import copy,json,math,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_locomotion_camera as G,make_locomotion_camera as M
    class Motion(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def make(s,k,seed=1,F=None,change=None):
      b=M.briefs(seed)[k];p=s.d/('x'+G.EXT[k]);M.MAKE[k](p,b,np.random.default_rng([seed,133]),F)
      if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(25 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.make(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.make(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_motion_broken_by_hand(s):
      B=lambda f:lambda j:f(j['blendspace']['samples'],j['blendspace']);K=lambda **v:lambda j:j['springs'][0].update(v)
      C=dict(axes_turned=(B(lambda X,b:b.update(axes=['direction','speed'])),'blendspace_quadrants'),back_missing=(B(lambda X,b:b.update(samples=[x for x in X if x['clip']!='walk_b'],triangles=None)),'blendspace_quadrants'),idle_moves=(B(lambda X,b:X[0].update(speed_mps=.6)),'blendspace_quadrants'),speed_as_text=(B(lambda X,b:X[1].update(speed_mps='1.4')),'blendspace_quadrants'),one_clip_in_two_rows=(B(lambda X,b:X.append(dict(X[2]))),'blendspace_quadrants'),two_samples=(B(lambda X,b:b.update(samples=X[:2])),'blendspace_no_holes'),index_too_high=(B(lambda X,b:b.update(triangles=[[0,1,99]])),'blendspace_no_holes'),triangles_twice=(B(lambda X,b:b.update(triangles=(b['triangles'] or [[0,1,2]])*2)),'blendspace_no_holes'),nothing_moves=(B(lambda X,b:[x.update(speed_mps=0) for x in X]),'blendspace_no_holes'),
       one_foot_only=(lambda j:j['foot_ik'].update(locks=j['foot_ik']['locks'][::2]),'foot_locks'),no_locks=(lambda j:j['foot_ik'].update(locks=[]),'foot_locks'),lock_backwards=(lambda j:j['foot_ik']['locks'][0].update(end_s=-1),'foot_locks'),slides_backwards=(lambda j:j['foot_ik']['locks'][0].update(speed_mps=-.5),'foot_locks'),slow_release=(lambda j:j['foot_ik']['locks'][0].update(release_s=.9),'foot_locks'),
       no_friction=(K(damping=0,integrator='semi_implicit'),'spring_stable'),no_friction_exact=(K(damping=0,integrator='exact'),'spring_stable'),pushes_away=(K(stiffness=-5),'spring_stable'),unknown_integrator=(K(integrator='verlet'),'spring_stable'),no_mass=(K(mass=0),'spring_damping'),not_a_number=(K(damping=float('nan')),'spring_stable'),step_of_a_second=(lambda j:j.update(dt=1),'spring_stable'),step_of_a_nanosecond=(lambda j:j.update(dt=1e-9),'spring_stable'),no_step=(lambda j:j.pop('dt'),'spring_stable'),too_heavy=(K(damping=1e4,stiffness=1,mass=1,integrator='exact'),'spring_damping'),block_gone=(lambda j:j.pop('springs'),'spring_stable'),empty_list=(lambda j:j.update(springs=[]),'spring_damping'),
       bones_in_a_loop=(lambda j:j['ragdoll'][1].update(parent='head'),'ragdoll_limits'),bone_unknown=(lambda j:j['ragdoll'][3].update(parent='tail'),'ragdoll_limits'),same_bone_twice=(lambda j:j['ragdoll'].append(j['ragdoll'][2]),'ragdoll_limits'),damped_to_a_stop=(lambda j:j['ragdoll'][2].update(linear_damping=500),'ragdoll_limits'),free_joint=(lambda j:j['ragdoll'][2].update(swing_deg=180),'ragdoll_limits'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('locomotion',3,None,f)),k)
     def test_cameras_broken_by_hand(s):
      up=lambda k,**v:lambda j:j[k].update(v);item=lambda k,**v:lambda j:j[k][0].update(v)
      C=dict(layers_as_text=(up('arm',collision_layers='world'),'arm_collision'),empty_layer=(up('arm',collision_layers=['']),'arm_collision'),probe_zero=(up('arm',probe_radius_m=0),'arm_collision'),near_clip_far=(up('arm',near_clip_m=.5),'arm_range'),base_too_wide=(up('fov',base_deg=130),'fov_kick'),other_axis=(lambda j:j['fov'].update(axis='vertical' if M.briefs(2)['camera_rig']['camera']['fov_axis']=='horizontal' else 'horizontal'),'fov_kick'),kick_at_once=(lambda j:j['fov']['kicks'][0].update(in_s=0),'fov_kick'),kick_without_event=(lambda j:j['fov']['kicks'][0].update(event=''),'fov_kick'),zoom_too_deep=(lambda j:j['fov']['kicks'][0].update(add_deg=-40),'fov_kick'),no_aperture=(item('dof',aperture=0),'dof_pull'),pull_missing=(lambda j:j.update(dof=[]),'dof_pull'),roll_hidden=(item('shake',roll_deg=30),'shake_limit'),shake_without_axes=(lambda j:j.update(shake=[dict(event='x')]),'shake_limit'),
       rail_of_two_points=(lambda j:j['rails'][0].update(points=[[0,0,0],[1,0,0]],times=[0,1]),'rails_smooth'),one_time_missing=(lambda j:j['rails'][0]['times'].pop(),'rails_smooth'),stands_still=(lambda j:j['rails'][0].update(points=[[0,0,0]]*len(j['rails'][0]['points'])),'rails_smooth'),corner=(lambda j:j['rails'][0].update(points=[[x,0,0] for x in range(5)]+[[4,0,x] for x in range(1,6)],times=list(range(10))),'rails_smooth'),teleport=(lambda j:j['rails'][0]['points'].__setitem__(slice(5,None),[[p[0]+50,*p[1:]] for p in j['rails'][0]['points'][5:]]),'rails_smooth'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('camera_rig',2,None,f)),k)
     def test_other_good_files(s):
      def grid(j):
       # rows of speed by columns of direction, as engines with a rectangular blend space store it
       D=[-180,-90,0,90,180];V=[0,1.4,3];n=len(D);j['blendspace'].update(samples=[dict(clip={0:'idle'}.get(v) or f'move_{v}_{abs(d)}',speed_mps=v,direction_deg=d) for v in V for d in D],triangles=[t for r in range(2) for c in range(4) for a in [r*n+c] for t in([a,a+1,a+n],[a+1,a+n+1,a+n])])
      s.assertEqual(s.bad(*s.make('locomotion',4,None,grid)),[])
      s.assertEqual(s.bad(*s.make('locomotion',4,None,lambda j:j.update(springs=None,ragdoll=None))),[])
      p,b=s.make('camera_rig',4,None,lambda j:(j.update(arm=None,dof=None),j['fov'].update(kicks=[])));r=s.rows(p,b);s.assertTrue(all(c[3] for c in r.values()),r);s.assertIn('arm is null',r['arm_collision'][1])
      s.assertEqual(s.bad(*s.make('camera_rig',4,None,lambda j:[j.pop(k) for k in('arm','fov','dof','shake','rails')])),G.CHECKS)
     def test_eigenvalues_agree_with_a_simulation(s):
      r=np.random.default_rng(5)
      for _ in range(60):
       k,c,m,dt=r.uniform(1,4000),r.uniform(0,90),r.uniform(.2,3),1/60
       for how in('explicit','semi_implicit','exact'):
        A=G.step(k,c,m,dt,how);g=max(abs(np.linalg.eigvals(A)));x,v=1.,0.
        if abs(g-1)<.01 or how=='exact':continue
        for _ in range(3000):
         a=(-k*x-c*v)/m
         if how=='explicit':x,v=x+dt*v,v+dt*a
         else:v+=dt*a;x+=dt*v
         if abs(x)>1e9:break
        s.assertEqual(abs(x)>1,g>1,(k,c,m,how))
     def test_the_probe_covers_the_near_plane(s):
      p,b=s.make('camera_rig',2);j=json.loads(p.read_text());n=j['arm']['near_clip_m'];w=j['fov']['base_deg']+max(k['add_deg'] for k in j['fov']['kicks']);s.assertAlmostEqual(s.rows(p,b)['arm_collision'][1]['near_corner_m'],round(M.corner(n,w,b['camera']['fov_axis']),4));j['fov']['aspect']=[64,9];j['arm']['probe_radius_m']=max(b['camera']['arm_probe_radius_m'],M.corner(n,w,b['camera']['fov_axis'])*1.001);p.write_text(json.dumps(j));s.assertEqual('arm_collision' in s.bad(p,b),M.corner(n,w,b['camera']['fov_axis'],64/9)>j['arm']['probe_radius_m'])
     def test_a_missing_field_is_named(s):
      for k,part,F in(('locomotion','animation',['blendspace.axes','blendspace.required','blendspace.gap_max','foot_ik.lock_speed_max_mps','foot_ik.release_s','spring.damping_ratio','spring.step_factor_max','ragdoll.damping_min']),('camera_rig','camera',['arm_length_m','arm_probe_radius_m','arm_return_s','near_clip_m','fov_axis','fov_base_deg','fov_kick_deg_max','fov_kick_s_max','dof_pull_s_min','shake_deg_max'])):
       p,b=s.make(k)
       for f in F:
        c=copy.deepcopy(b);d=c[part];*q,l=f.split('.')
        for x in q:d=d[x]
        del d[l];s.assertTrue(any(f'lacks {part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
     def test_engine_files_and_damage_never_pass(s):
      b=M.briefs(1)['locomotion'];e=s.d/'engine';e.mkdir();(e/'BS_Move.uasset').write_bytes(b'x');s.assertEqual(s.bad(e,b),G.CHECKS);s.assertIn('not checkable (SKIPPED)',G.grade(e,b)[0][1]);s.assertIn('not checkable',G.grade(e/'BS_Move.uasset',b)[0][1]);q=s.d/'q.json'
      for t in('[1]','{}','{"dt":','{"foo": 1}'):q.write_text(t);s.assertTrue(set(s.bad(q,b)) and s.bad(q,b)[0]=='known_keys',t)
     def test_real_specs(s):
      import resolve_spec as R
      if not hasattr(R,'resolve'):s.skipTest('no resolver')
      w=R.plain(R.resolve(dict(asset='hero',kind='character',genre='tactical_fps')))
      if 'camera' not in w:s.skipTest('the camera ontology is not here yet')
      for seed in range(40 if _DEEP_FUZZ else 3):
       for k in('locomotion','camera_rig'):
        if M.briefs(seed)[k]['style']=='tactical':p,_=s.make(k,seed);r=s.rows(p,w);s.assertFalse(any('lacks' in str(c[1]) for c in r.values()));s.assertEqual([c for c in r.values() if not c[3]],[])
    return {'Motion': Motion}

for _cls_name, _cls_obj in _section_locomotion_camera().items():
    _export = {'Motion': 'Motion'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
