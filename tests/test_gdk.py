"""Portable spoke game attachment, git gdk CLI workflow, department coordinator and project doctor.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_gdk():
    import argparse
    import json
    import re
    import subprocess
    import tempfile
    import tomllib
    import unittest
    from pathlib import Path
    from unittest.mock import patch

    import gdk
    from harness import studio as s
    from harness.project_setup import detect,setup,hardware


    class OneStudio(unittest.TestCase):
        def test_every_open_command_builds_the_current_studio(self):
            new='tools/build_creator_studio.py'
            for name,args in (('studio',[]),('studio',['--out','a.html']),('creator',['--out=a.html'])):
                script,given=gdk.tool_command(name,args)
                self.assertEqual(script,new)
                self.assertIn('--project-dir',given)
                self.assertEqual(sum(a.startswith('--out') for a in given),1)

        def test_headless_tools_still_reach_their_scripts(self):
            self.assertEqual(gdk.tool_command('studio',['--apply-patch','p.json'])[0],'tools/gdk_studio.py')
            self.assertEqual(gdk.tool_command('creator',['--scaffold','wolf','--out','w.json'])[0],'tools/gdk_creator.py')

        def test_old_studios_stay_out(self):
            names=set(s.git(s.ROOT,'ls-files').splitlines())
            self.assertEqual([n for n in names if re.match(r'_tmp_|tools/_|docs/STUDIO_V\d|v\d+_trial/|[^/]*\.bundle$|archive/',n)],[])


    class Game(unittest.TestCase):
        def setUp(self):
            temp=tempfile.TemporaryDirectory()
            self.addCleanup(temp.cleanup)
            self.root=Path(temp.name)/'An example game'
            subprocess.run(['git','init','-q',self.root],check=True)
            registry=patch.object(s,'REGISTRY',Path(temp.name)/'registry.json')
            registry.start()
            self.addCleanup(registry.stop)
            self.args=argparse.Namespace(engine=None,version=None,style=None,genre=None,roles=None,
                                         implementation=None,perspective=None,no_agents=False)
            (self.root/'project.godot').write_text('config/features=PackedStringArray("4.4", "GL Compatibility")')

        def cli(self,*args,ok=True):
            import os,sys
            result=subprocess.run(['git','gdk',*args],cwd=self.root,capture_output=True,encoding='utf8')
            if os.name=='nt' and 'NtCreateDirectoryObject' in (result.stderr or ''):
                self.assertIn('gdk.py',s.git(self.root,'config','--local','--get','alias.gdk'))
                result=subprocess.run([sys.executable,'-B',str(s.ROOT/'gdk.py'),*args],cwd=self.root,capture_output=True,encoding='utf8')
            self.assertEqual(result.returncode==0,ok,result.stderr+result.stdout[-200:])
            return result.stdout+result.stderr

        def commit(self):
            s.git(self.root,'add','.')
            s.git(self.root,'-c','user.name=Fixture','-c','user.email=fixture@localhost','commit','-qm','fixture')

        def test_detection(self):
            self.assertEqual(detect(self.root),('godot','4.4'))
            path=self.root/'Example.uproject'
            path.write_text('{"EngineAssociation":"5.5"}')
            with self.assertRaises(ValueError):
                detect(self.root)
            self.assertEqual(detect(self.root,'ue5'),('ue5','5.5'))
            path.write_text('{"EngineAssociation":"{local-guid}"}')
            with self.assertRaises(ValueError):
                detect(self.root,'ue5')
            self.assertEqual(detect(self.root,'ue5','5.4'),('ue5','5.4'))
            (self.root/'ProjectSettings').mkdir()
            (self.root/'ProjectSettings/ProjectVersion.txt').write_text('m_EditorVersion: 6000.0.2f1')
            self.assertEqual(detect(self.root,'unity'),('unity','6000.0.2f1'))
            (self.root/'gdk-engine.json').write_text('{"version":"2.1"}')
            self.assertEqual(detect(self.root,'custom'),('custom','2.1'))

        def test_setup(self):
            (self.root/'CLAUDE.md').write_text('User instructions')
            setup(self.root,self.args)
            self.commit()
            setup(self.root,self.args)
            self.assertFalse(s.git(self.root,'status','--porcelain'))
            self.assertEqual((self.root/'CLAUDE.md').read_text(),'User instructions')
            for folder in ('.agents','.claude','.gemini','.github'):
                for path in s.ROOT.glob('skills/*/SKILL.md'):
                    data=(self.root/folder/'skills'/('gdk-'+path.parent.name)/'SKILL.md').read_text()
                    self.assertIn(path.relative_to(s.ROOT).as_posix(),data)
                    self.assertNotIn(str(s.ROOT),data)
            qa=tomllib.loads((self.root/'.codex/agents/gdk-qa-grader.toml').read_text())
            self.assertEqual(qa['sandbox_mode'],'read-only')
            self.assertIn('technical-artist',self.cli('catalog'))
            self.args.style='2d'
            setup(self.root,self.args)
            self.assertEqual(s.linked(self.root)['style'],'2d')
            self.args.style='3d'
            with self.assertRaises(ValueError):
                setup(self.root,self.args)
            self.assertIn('60',self.cli('hardware','--fps','60'))
            self.cli('hardware','--workers','0',ok=False)
            self.assertEqual(s.read(self.root/'gdk-budget.json'),{'fps':60})

        def test_preserve_alias(self):
            s.git(self.root,'config','alias.gdk','status')
            with self.assertRaisesRegex(ValueError,'alias'):
                setup(self.root,self.args)
            self.assertFalse((self.root/s.LINK).exists())

        def test_routing(self):
            self.assertEqual(set(gdk.HINTS),set(s.read(s.H/'studio.json')['roles']))
            self.assertEqual(gdk.route('melee combat animation',[]),['combat','animation'])
            self.assertEqual(gdk.route('anything else',['systems']),['systems'])
            with patch('subprocess.check_output',side_effect=FileNotFoundError):
                self.assertIsNone(hardware()['gpu_vram_mib'])

        def test_every_problem_in_a_request_reaches_the_audit(self):
            setup(self.root,self.args)
            output=self.cli('task','fix clipping between the skirt and legs, and add footstep sounds','--maker','Builder')
            key=re.search(r'Task (\w+) \|',output)[1]
            state=json.loads((gdk.storage(self.root)/key/'task.json').read_text(encoding='utf8'))
            names=[k.split('/')[-1] for k in state['scope']]
            self.assertIn('clothing',names)
            self.assertIn('non-repeating-footsteps',names)

        def test_a_request_is_split_only_where_a_new_problem_starts(self):
            for text,count in (('make the door creak and add fog',2),('give her real hair, a fitted shirt and a better bow grip',3),
                               ('fix clipping between the skirt and the legs',1),('make the black and white tiles',1),
                               ('fix the jump and make it heavier',1),('fix sword trail',1)):
                self.assertEqual(len(gdk.parts(text)),count,text)

        def test_gap(self):
            setup(self.root,self.args)
            output=self.cli('task','Build a zxqqxywzz','--maker','Builder')
            key=re.search(r'Task (\w+) \|',output)[1]
            self.assertIn('Possible skill gap',output)
            self.cli('gap',key,'--rule','private /home/user',ok=False)
            for _ in range(2):
                self.cli('gap',key,'--rule','Check example units before simulation')
            self.assertEqual(len(list(s.candidates(self.root,s.linked(self.root)))),1)
            self.assertNotIn('zxqqxywzz',(self.root/s.INBOX).read_text())
            self.cli('finish',key,ok=False)

        def test_qa(self):
            setup(self.root,self.args)
            self.commit()
            output=self.cli('task','jump controls','--maker','Builder')
            key=re.search(r'Task (\w+) \|',output)[1]
            folder,state=gdk.load_task(self.root,key)
            review=['review',key,'--evidence','Replayed fixture three times','--check','Run the jumping fixture','--reviewer']
            self.cli(*review,'Tester',ok=False)
            grade=['grade',key,state['scope'][0],'--verdict','pass','--evidence','Jump height matched expectations',
                   '--check','Replay the scripted jump','--reviewer']
            self.cli(*grade,'Builder',ok=False)
            self.cli(*grade,'Tester')
            self.cli(*review,'builder',ok=False)
            self.cli('finish',key,ok=False)
            self.cli(*review,'Tester')
            self.assertIn('FINISHED',self.cli('finish',key))
            (self.root/'change').write_text('changed')
            self.cli('finish',key,ok=False)
            self.commit()
            self.assertIn('stale',self.cli('finish',key,ok=False))

        def test_delivery_limits(self):
            import hashlib
            import shutil
            from exams.studio.grade_delivery import grade
            self.args.style='3d'
            self.args.implementation='C++'
            setup(self.root,self.args)
            root=self.root
            limits=dict(vram_mib=16384,ram_mib=4096,fps=60,workers=4)
            s.dump(root/'gdk-budget.json',limits)
            s.dump(root/'asset_catalog.json',{'demo':dict(human_made=True,license='original',
                                                          rights='rights.txt',source='part.txt')})
            for name in ('rights.txt','part.txt'):
                (root/name).write_text('fixture')
            frames=[]
            samples=[]
            for i,name in enumerate(('character.png','godot_showcase.png','rover.png')):
                shutil.copyfile(s.ROOT/'lab/previews'/name,root/name)
                frame=dict(seconds=i,camera_xyz=[i,0,0],light_xyz=[0,i,0])
                frames.append(dict(frame,capture=name))
                samples.append(dict(frame,fps=60,ram_mib=2048,vram_gb=12,
                                    capture_sha256=hashlib.sha256((root/name).read_bytes()).hexdigest()))
            s.dump(root/'telemetry.json',samples)
            s.dump(root/'build.json',dict(exit_code=0,warnings=0,errors=0,version='4.4',target='fixture',thread_cap=4))
            s.dump(root/'delivery.json',dict(assets=['demo'],scale=[1]*3,rotation=[0]*3,collision='convex',
                  peak_vram_gb=12,material_slots=1,orm_srgb=False,alpha='opaque',frames=frames,
                  telemetry='telemetry.json',build_log='build.json'))
            self.assertFalse(grade(root)['visual_approved'])
            for k,v in [('vram_mib',8192),('fps',120),('ram_mib',1024),('workers',2)]:
                s.dump(root/'gdk-budget.json',{**limits,k:v})
                with self.assertRaisesRegex(ValueError,'limit|budget'):
                    grade(root)

        def test_turnkey_future_project_onboarding_and_sync(self):
            import contextlib
            import io
            import sys

            def run_gdk(*argv):
                buf = io.StringIO()
                with patch.object(sys, 'argv', ['gdk.py', *argv]), contextlib.redirect_stdout(buf):
                    gdk.main()
                return buf.getvalue()

            with tempfile.TemporaryDirectory() as tmp:
                ue_game = Path(tmp) / 'FutureUEGame'
                ue_game.mkdir()
                uproj = ue_game / 'FutureUEGame.uproject'
                uproj.write_text(json.dumps({'FileVersion': 3, 'EngineAssociation': '{TEST-GUID-59}'}))
                with patch('harness.project_setup._resolve_ue_guid', side_effect=lambda g: '5.9' if g == '{TEST-GUID-59}' else None):
                    self.assertEqual(detect(ue_game), ('ue5', '5.9'))
                    out = run_gdk(
                        'setup', '--project-dir', str(ue_game),
                        '--init-git', '--scaffold', '--style', '3d', '--genre', 'action_rpg',
                    )
                self.assertIn('Attached ue5 5.9', out)
                self.assertTrue((ue_game / 'STYLE_GUIDE.md').is_file())
                self.assertIn('UE 5.9', (ue_game / 'STYLE_GUIDE.md').read_text(encoding='utf8'))
                self.assertIn('/Intermediate/', (ue_game / '.gitignore').read_text(encoding='utf8'))
                self.assertTrue((ue_game / 'Content').is_dir())
                self.assertTrue((ue_game / 'Config').is_dir())

                # Custom root instructions stay untouched while managed gdk-* pointers refresh via git gdk sync
                (ue_game / 'CLAUDE.md').write_text('Custom team notes', encoding='utf8')
                managed = ue_game / '.gemini/skills/gdk-game-creation-toolchain/SKILL.md'
                managed.write_text('outdated pointer', encoding='utf8')
                with patch('harness.project_setup._resolve_ue_guid', side_effect=lambda g: '5.9' if g == '{TEST-GUID-59}' else None):
                    sync_out = run_gdk('sync', '--project-dir', str(ue_game))
                self.assertIn('refreshed 1 pointers', sync_out)
                self.assertEqual((ue_game / 'CLAUDE.md').read_text(encoding='utf8'), 'Custom team notes')
                self.assertIn('skills/game-creation-toolchain/SKILL.md', managed.read_text(encoding='utf8'))

                # git gdk doctor and git gdk recommend work directly against the new game
                uproj.write_text(json.dumps({'FileVersion': 3, 'EngineAssociation': '5.9'}))
                doc_proc = subprocess.run(
                    [sys.executable, '-B', str(s.ROOT / 'gdk.py'), 'doctor', '--project-dir', str(ue_game), '--json'],
                    capture_output=True, text=True, encoding='utf8', check=True,
                )
                self.assertTrue(json.loads(doc_proc.stdout)['ok'], doc_proc.stdout)

                rec_proc = subprocess.run(
                    [sys.executable, '-B', str(s.ROOT / 'gdk.py'), 'recommend', 'gameplay abilities terrain',
                     '--project-dir', str(ue_game), '--json'],
                    capture_output=True, text=True, encoding='utf8', check=True,
                )
                rec_data = json.loads(rec_proc.stdout)
                self.assertEqual(rec_data['engine'], 'unreal')
                self.assertFalse(rec_data['auto_install'])

                # sync-all --prune-missing removes stale temp dirs and syncs valid registered projects in isolated REGISTRY
                stale = str(Path(tmp) / 'DeletedTempGame')
                s.dump(s.REGISTRY, [stale, str(ue_game)])
                all_out = run_gdk('sync-all', '--prune-missing')
                self.assertIn('Synced 1 project(s)', all_out)
                self.assertEqual(s.read(s.REGISTRY), [str(ue_game.resolve())])
    return {'OneStudio': OneStudio, 'Game': Game}

for _export, _cls_obj in _section_gdk().items():
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_obj, _export

def _section_portable_game():
    from pathlib import Path
    import subprocess
    import sys
    import tempfile
    import unittest
    from unittest.mock import patch

    from harness import studio as s
    from attach_game import attach


    class PortableGame(unittest.TestCase):
        def setUp(self):
            folder = tempfile.TemporaryDirectory()
            self.addCleanup(folder.cleanup)
            self.game = Path(folder.name)/'Game with spaces'
            subprocess.run(['git','init','-q',self.game],check=True)
            registry = patch.object(s,'REGISTRY',Path(folder.name)/'projects.json')
            registry.start()
            self.addCleanup(registry.stop)

        def test_portable_game_context(self):
            attach(self.game,dict(engine='godot',version='4.4',style='2d',genre='platformer',
                                  perspective='side view',implementation='GDScript',roles=['gameplay']))
            link = (self.game/s.LINK).read_bytes()
            self.assertNotIn(str(s.ROOT).encode(),link)
            hub = Path(s.git(self.game,'config','--local','--get','gameknowledge.hub'))
            command = [sys.executable,'-B',hub/'harness/context.py']
            def run(*args):
                return subprocess.run(command+list(args),cwd=self.game,capture_output=True,encoding='utf8')
            result = run('--catalog')
            self.assertEqual(result.returncode,0,result.stderr)
            for pattern in ('skills/*/SKILL.md','skills-combined/SKILL.md','agents/roles/*.md','.claude/agents/*.md','agents/specialists/technical-artist.md'):
                for path in hub.glob(pattern):
                    self.assertIn(path.relative_to(hub).as_posix(),result.stdout.splitlines())
            for role in s.read(hub/'harness/studio.json')['roles']:
                self.assertIn(role+' — ',result.stdout)
            task = ('jump controls','--project-dir','.', '--roles')
            result = run(*task,'ui','qa')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('godot 4.4',result.stdout)
            self.assertIn('ui — ',result.stdout)
            self.assertIn('qa — ',result.stdout)
            self.assertNotIn('gameplay — ',result.stdout)
            self.assertNotIn('10 GB',result.stdout)
            self.assertNotEqual(run(*task,'unknown').returncode,0)
            self.assertEqual((self.game/s.LINK).read_bytes(),link)

        def test_check_local_hub_without_global_install(self):
            attach(self.game,dict(engine='custom',version='1',style='3d',genre='puzzle',
                                  perspective='first person',implementation='Lua',roles=['systems']))
            (self.game/'STYLE_GUIDE.md').write_text('Engine: custom 1')
            def check():
                return subprocess.run([sys.executable,'-B',s.H/'doctor.py','--project-dir','.', '--incremental'],
                                      cwd=self.game,check=True,capture_output=True,text=True).stdout
            self.assertNotIn('AGENT_POINTER',check())
            s.git(self.game,'config','--local','--unset','gameknowledge.hub')
            self.assertIn('AGENT_POINTER',check())
            attach(self.game,{})
            self.assertNotIn('AGENT_POINTER',check())
    return {'PortableGame': PortableGame}

for _cls_name, _cls_obj in _section_portable_game().items():
    _export = {'PortableGame': 'PortableGame'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_coordinator():
    import tomllib
    import unittest
    from pathlib import Path

    from harness import coordinator as c
    from harness.project_setup import pointers
    pass

    ROOT=Path(__file__).resolve().parents[1]


    class Coordination(unittest.TestCase):
        def test_catalog(self):
            teams=c.profiles()
            self.assertEqual(len(teams),10)
            names=[k for team in teams.values() for k in team['profiles']]
            self.assertEqual(len(names),len(set(names)))
            self.assertGreaterEqual(len(names),60)
            self.assertTrue(set(c.DEFAULTS.values())<=set(names))
            for team in teams.values():
                self.assertTrue((ROOT/'skills'/team['skill']/'SKILL.md').is_file())
                role=team['role']+'.md'
                self.assertTrue(any((ROOT/p/role).exists() for p in ['agents/specialists','agents/roles']))

        def test_attack(self):
            plan=c.plan('Create a two-handed sword attack',['combat'])
            self.assertTrue(plan['integration_required'])
            self.assertIn('IK/FK Specialist',c.render(plan))
            self.assertIn('contact or miss',plan['events'])
            self.assertTrue(set(c.ATTACK)<=set(k for item in plan['assignments'] for k in item['checks']))
            self.assertNotIn('Knowledge Curator',c.render(plan))

        def test_small_task(self):
            plan=c.plan('jump controls',['gameplay'])
            self.assertFalse(plan['integration_required'])
            self.assertEqual([a['lead'] for a in plan['assignments']],['Gameplay Director','QA Director'])

        def test_local_agents(self):
            files=dict(pointers())
            for lead in ['production-coordinator','qa-director','character-director']:
                name='gdk-'+lead
                data=tomllib.loads(files[f'.codex/agents/{name}.toml'])
                if lead!='character-director':
                    self.assertEqual(data['sandbox_mode'],'read-only')
                self.assertIn(name,files[f'.claude/agents/{name}.md'])
            self.assertFalse(any('curator' in name for name in files))


    class Integration(unittest.TestCase):
        setUp=Game.setUp
        cli=Game.cli
        commit=Game.commit
        # Reuse the temporary game harness without duplicating its tests.
        def test_shared_review(self):
            import re
            from harness.project_setup import setup
            setup(self.root,self.args)
            self.commit()
            out=self.cli('task','jump controls and audio','--maker','Builder',
                         '--only','gameplay-and-controls/player-control/movement-controllers/tick-rate-independent-jump')
            key=re.search(r'Task (\w+) \|',out)[1]
            self.assertIn('Audio Director',self.cli('show',key))
            evidence=['--reviewer','Tester','--evidence','Played the recorded jump','--check','Run the jump fixture']
            self.cli('grade',key,'gameplay-and-controls/player-control/movement-controllers/tick-rate-independent-jump',
                     '--verdict','pass',*evidence)
            self.assertIn('--integration',self.cli('review',key,*evidence,ok=False))
            self.cli('review',key,*evidence,'--integration','Jump sounded once and cancelled jump stayed silent')
            self.assertIn('FINISHED',self.cli('finish',key))
    return {'Coordination': Coordination, 'Integration': Integration}

for _cls_name, _cls_obj in _section_coordinator().items():
    _export = {'Coordination': 'Coordination', 'Integration': 'Integration'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_doctor():
    import hashlib
    import json
    from pathlib import Path
    import sys
    import tempfile
    import unittest
    from unittest.mock import patch

    ROOT = Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(ROOT/'harness'))
    import doctor as d


    class Doctor(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.root = Path(tmp.name)
            self.report = d.Report()

        def codes(self):
            return {i['code'] for i in self.report.issues}

        def test_deep(self):
            out = d.retrieve('combat sprite camera lighting','hd2d_rpg')
            self.assertIn('## Concepts',out)
            self.assertIn('Rule:',out)
            self.assertIn(' -> skills/',out)
            self.assertIn('/SKILL.md',out)
            self.assertIn('/references/',out)

        def test_context_output_is_utf8_on_a_non_utf8_locale(self):
            # Windows defaults stdout to the ANSI code page (cp1252); a UTF-8 reader must still decode it.
            import subprocess
            r = subprocess.run([sys.executable,str(ROOT/'harness/context.py'),'combat sprite camera lighting','--deep'],
                               capture_output=True,env={**__import__('os').environ,'PYTHONUTF8':'0'})
            self.assertEqual(r.returncode,0)
            r.stdout.decode('utf-8')
            self.assertIn('1K–2K'.encode('utf-8'),r.stdout)

        def test_missing_dossier(self):
            key = 'game-dev/new/unused'
            with patch.object(d.context,'Index') as index, patch.object(d.context,'everyday',return_value=None), \
                    patch.object(d.context,'ReferenceIndex') as refs, patch.object(d.context,'dossiers',return_value=['missing/SKILL.md']), \
                    patch.object(d.proof,'records',return_value=({}, {}, {'nodes':[dict(id=key,title='unused')]})):
                index.return_value.c = {key:{}}
                index.return_value.x.ids = []
                index.return_value.P = []
                index.return_value.rank.return_value = [str(i) for i in range(8)]+[key]
                refs.return_value.rows = []
                d.knowledge(self.report)
            self.assertTrue({'BROKEN_DOSSIER','UNREACHABLE_CONCEPT'} <= self.codes())

        def test_missing_proof(self):
            rule = dict(id='bad',area='plans',status='adopted',check='plan/missing',updated='2026-01-01')
            d.skills(self.report,[rule],{'plan/missing':{}},dict(latest={},rounds=[dict(date='2025-01-01')]),False)
            self.assertIn('STALE_VERIFICATION',self.codes())
            self.assertIn('UNVERIFIED_SKILL',self.codes())
            self.assertTrue(any('twin' in i['subject'] for i in self.report.issues))
            self.assertTrue(any('paired' in i['subject'] for i in self.report.issues))

        def test_roles(self):
            d.roles(self.report)
            self.assertNotIn('ROLE_MISMATCH',self.codes())
            with patch.object(d.gate,'WORKERS',tuple(w for w in d.gate.WORKERS if w!='technical-artist')):
                d.roles(self.report)
            self.assertIn('ROLE_MISMATCH',self.codes())

        def test_query(self):
            (self.root/'doctor_queries.json').write_text(json.dumps([dict(prompt='x',must_include=['needed'],must_not_include=['forbidden'])]))
            with patch.object(d,'retrieve',return_value='header\nforbidden'):
                d.project_checks(self.report,self.root,'hd2d_rpg')
            self.assertEqual(sum(i['code']=='QUERY_MISMATCH' for i in self.report.issues),2)

        def test_project(self):
            for name in ('Content','Config'):
                (self.root/name).mkdir()
            (self.root/'STYLE_GUIDE.md').write_text('draft')
            (self.root/'x.uproject').write_text(json.dumps(dict(EngineAssociation='4.0')))
            (self.root/'Config/Game.ini').write_text('AssetPath=missing.png')
            (self.root/'jobs.json').write_text('[{"status":"rejected"}]')
            (self.root/'x.png').write_bytes(b'new')
            (self.root/'visual_approval.json').write_text(json.dumps(dict(status='approved',artifact='x.png',
                asset_hash=hashlib.sha256(b'old').hexdigest())))
            d.project_checks(self.report,self.root,'hd2d_rpg')
            self.assertTrue({'STALE_APPROVAL','ENGINE_MISMATCH','PLUGIN_MISMATCH','BROKEN_CONFIG_PATH','INACTIVE_ENTRY'} <= self.codes())

        def test_proof_and_budget(self):
            rule = next(r for r in d.load(d.H/'playbook.json')['lessons'] if r['status']=='adopted')
            self.assertTrue(d.proof.paired(dict(rule,dossier='a'*50000)))
            self.assertFalse(d.proof.paired(dict(rule,do='a'*50000)))
            evidence = dict(rule['evidence'],regressions=['broken'])
            self.assertFalse(d.proof.paired(dict(rule,evidence=evidence)))
            evidence = dict(rule['evidence'],held_out=dict(rule['evidence']['held_out'],p=0))
            self.assertFalse(d.proof.paired(dict(rule,evidence=evidence)))

    class LookupChoices(unittest.TestCase):
        def test_shared_titles_offer_every_id_and_roundtrip(self):
            nodes = {'game-dev/area/'+str(i): {'title':'Shared','parent':'game-dev/area'} for i in range(12)}
            ranker = type('Ranker', (), dict(ids=list(nodes), rank=lambda self,q,w:list(nodes)))()
            choices = d.context.choices('Shared',nodes,None)
            self.assertEqual(set(choices),set(nodes))
            last = list(nodes)[-1]
            self.assertNotIn(last,d.context.select(ranker,'Shared',{},nodes))
            self.assertEqual(d.context.select(ranker,last,{},nodes)[0],last)
            self.assertEqual(d.context.choices('Unknown',nodes,None),{})

        def test_reference_choice_uses_source_and_exact_id(self):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                items = root/'datasets/items'
                items.mkdir(parents=True)
                rows = [dict(id=str(i),kind='fact',q='Shared',path='file'+str(i)) for i in range(12)]
                (items/'sample.jsonl').write_text('\n'.join(map(json.dumps,rows)))
                with patch.object(d.context,'H',root):
                    refs = d.context.ReferenceIndex()
                self.assertEqual(len(refs.rank('Shared',4)),4)
                menu = d.context.choices('Shared',{},refs)
                self.assertEqual(menu['ref:11'],'file11')
                self.assertEqual(refs.rank('ref:11',1)[0]['id'],'11')
    return {'Doctor': Doctor, 'LookupChoices': LookupChoices}

for _cls_name, _cls_obj in _section_doctor().items():
    _export = {'Doctor': 'Doctor', 'LookupChoices': 'LookupChoices'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
