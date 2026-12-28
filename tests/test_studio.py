import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from harness import studio as s
from attach_game import attach
from exams.studio.grade_delivery import grade

SETTINGS = dict(engine='ue5',version='5.9',genre='RPG',perspective='side view',
                style='hd2d',roles=['technical-art'],implementation='Paper2D',profile='hd2d_rpg')


class BoundaryProof(unittest.TestCase):
    verified_rule = ('style:hd2d','Keep game assets local')

    def test_golden(self):
        self.assertFalse(s.prohibited('docs/standard.md'))

    def test_broken_twin(self):
        for name in ('GDK_INBOX.md','projects.json','game/Level.umap','Content/a.uasset',
                     'temp/model.glb','game/Saved/report','Intermediate/log','DerivedDataCache/z'):
            self.assertTrue(s.prohibited(name))


class Studio(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.game = self.base/'game A'
        subprocess.run(['git','init','-q',self.game],check=True)
        state = patch.multiple(s,REGISTRY=self.base/'projects.json',QUEUE=self.base/'queue.md',
                               RULES=self.base/'rules.json')
        state.start()
        self.addCleanup(state.stop)
        s.dump(s.RULES,[])
        role = patch.dict(os.environ,AGENT_ROLE='retrain-curator')
        role.start()
        self.addCleanup(role.stop)
        self.inbox = self.game/s.INBOX

    def test_attach_twice_and_protect_files(self):
        for name in ('AGENTS.md','STYLE_GUIDE.md','TRIAL_LOG.md','Example.uproject'):
            (self.game/name).write_text('keep')
        attach(self.game,SETTINGS)
        self.inbox.write_text('- [universal] example -> preserve evidence\n')
        attach(self.game,{})
        self.assertEqual(len(s.read(s.REGISTRY)),1)
        self.assertIn('preserve',self.inbox.read_text())
        for name in ('AGENTS.md','STYLE_GUIDE.md','TRIAL_LOG.md','Example.uproject'):
            self.assertEqual((self.game/name).read_text(),'keep')
        with self.assertRaises(ValueError):
            attach(self.game,dict(SETTINGS,version='5.8'))
        with self.assertRaises(ValueError):
            s.project(s.ROOT)

    def test_inbox_privacy(self):
        ignore = self.game/'.gitignore'
        ignore.write_bytes(b'existing')
        attach(self.game,SETTINGS)
        attach(self.game,{})
        self.assertEqual(ignore.read_bytes(),b'existing\n/GDK_INBOX.md\n')
        s.git(self.game,'add','.')
        self.assertTrue(s.inbox_private(self.game))
        s.git(self.game,'add','-f',s.INBOX)
        with self.assertRaisesRegex(ValueError,'tracked inbox'):
            attach(self.game,{})
        with self.assertRaisesRegex(ValueError,'blocked'):
            s.harvest()
        self.assertTrue(self.inbox.exists())

    def test_move(self):
        attach(self.game,SETTINGS)
        before = self.game
        after = self.base/'game B'
        hook = Path(s.git(before,'rev-parse','--path-format=absolute','--git-path','hooks/post-commit'))
        hook.write_bytes(hook.read_bytes()+b'# custom suffix\n')
        before.rename(after)
        attach(after,{},before)
        self.assertEqual(s.read(s.REGISTRY),[str(after.resolve())])
        contents = (after/'.git/hooks/post-commit').read_text()
        self.assertTrue(contents.endswith('# custom suffix\n'))
        self.assertIn('game B',contents)
        self.assertNotIn('game A',contents)
        self.assertEqual(s.harvest(),{})

    def test_harvest_dedup_and_private_failures(self):
        attach(self.game,SETTINGS)
        line = '- [engine:ue5] Wrong import -> Check the units\n'
        self.inbox.write_text(line*2)
        self.assertEqual(len(s.harvest()),1)
        previous = s.QUEUE.read_bytes()
        for invalid in ('- [engine:unity] A -> B','- [profile:unknown] A -> B',
                        '- [universal] rejected -> rule','- [universal] A -> C:/private','malformed'):
            self.inbox.write_text(invalid)
            with self.assertRaises(ValueError):
                s.harvest()
            self.assertEqual(previous,s.QUEUE.read_bytes())
        with patch.dict(os.environ,AGENT_ROLE='game-specialist'),self.assertRaises(ValueError):
            s.harvest()

    def test_promotion_and_scope(self):
        link = attach(self.game,SETTINGS)
        self.inbox.write_text('- [style:hd2d] Accidental asset upload -> Keep assets local\n')
        pending = s.harvest()
        key = next(iter(pending))
        suite = 'tests.test_studio.BoundaryProof'
        with patch.object(s,'verify_pair',side_effect=ValueError('failed')),self.assertRaises(ValueError):
            s.promote(pending,key,'Example',suite)
        self.assertEqual(s.read(s.RULES),[])
        with self.assertRaises(ValueError):
            s.promote(pending,key,'Unrelated test',suite)
        s.promote(pending,key,'Keep game assets local',suite)
        self.assertEqual(s.harvest(),{})
        self.assertIn('[style:hd2d] Keep game assets local',s.applicable(link,'asset'))
        self.assertNotIn('[style:hd2d] Keep game assets local',s.applicable(dict(link,style='3d'),'asset'))
        row = s.read(s.RULES)[0]
        self.assertFalse(s.valid_proof(dict(row,rule='changed')))

    def test_engine_filter(self):
        for engine in ('ue5','godot','unity','custom'):
            for style in ('2d','hd2d','3d','voxel'):
                link = s.validate(dict(SETTINGS,schema=1,engine=engine,style=style,profile=None))
                self.assertNotIn('UPROPERTY',' '.join(s.applicable(link,'menu')))
                self.assertEqual('UPROPERTY' in ' '.join(s.applicable(link,'multiplayer')),engine=='ue5')
        with self.assertRaises(ValueError):
            s.validate(dict(SETTINGS,schema=1,roles=['physics','ai','netcode']))

    def test_final_review_and_cache_isolation(self):
        import sys
        sys.path.insert(0,str(s.H))
        import doctor
        attach(self.game,SETTINGS)
        self.inbox.write_text('- [universal] symptom -> Rule one\n'*2)
        for name in ('Saved','Intermediate','.godot','Library'):
            (self.game/name).mkdir()
            (self.game/name/'jobs.json').write_text('invalid')
        external = self.base/'private.txt'
        external.write_text('private')
        self.assertIsNone(doctor.artifact_digest(self.game,'../private.txt'))
        report = doctor.Report()
        doctor.project_checks(report,self.game,None,final=True)
        self.assertEqual(report.counts['local_lessons'],1)
        self.assertIn(('NO_DELIVERY_EVIDENCE','BLOCKED'),[(i['code'],i['level']) for i in report.issues])
        self.assertTrue(s.needs_cpp(dict(SETTINGS,roles=['netcode'])))
        for change in (dict(style='2d'),dict(version='5.8')):
            with self.assertRaises(ValueError):
                s.validate(dict(SETTINGS,schema=1,**change))

    def test_delivery(self):
        attach(self.game,SETTINGS)
        s.dump(self.game/'asset_catalog.json',{'part':dict(human_made=True,license='CC0',
               rights='rights.txt',source='part.txt')})
        for name in ('rights.txt','part.txt'):
            (self.game/name).write_text('test data')
        frames = []
        for i,name in enumerate(('character.png','godot_showcase.png','rover.png')):
            shutil.copyfile(s.ROOT/'lab/previews'/name,self.game/name)
            frames.append(dict(capture=name,seconds=i,camera_xyz=[i,0,0],light_xyz=[0,i,0]))
        data = dict(assets=['part'],scale=[1,1,1],rotation=[0,0,0],collision='convex',peak_vram_gb=8,
                    ppu=32,reference_ppu=32,atlas_padding_px=2,material_slots=1,orm_srgb=False,
                    alpha='masked',frames=frames)
        data['telemetry'] = 'engine.json'
        samples = [dict(seconds=f['seconds'],camera_xyz=f['camera_xyz'],light_xyz=f['light_xyz'],
                        capture_sha256=hashlib.sha256((self.game/f['capture']).read_bytes()).hexdigest(),
                        vram_gb=6+i) for i,f in enumerate(frames)]
        telemetry = self.game/data['telemetry']
        s.dump(telemetry,samples)
        path = self.game/'delivery.json'
        s.dump(path,data)
        result = grade(self.game)
        self.assertFalse(result['visual_approved'])
        s.dump(self.game/'delivery_approval.json',dict(human=True,status='approved',
               reviewer='synthetic fixture',asset_hash=result['asset_hash']))
        self.assertTrue(grade(self.game)['visual_approved'])
        for change in (dict(frames=frames[:1]),dict(frames=[dict(f,capture='rover.png') for f in frames]),
                       dict(frames=[dict(f,light_xyz=[0,0,0]) for f in frames]),dict(peak_vram_gb=11),
                       dict(scale=[1,-1,1]),dict(ppu=33),dict(orm_srgb=True),dict(alpha='blend')):
            s.dump(path,dict(data,**change))
            with self.assertRaises(ValueError):
                grade(self.game)
        s.dump(path,dict(data,peak_vram_gb=7))
        with self.assertRaisesRegex(ValueError,'VRAM mismatch'):
            grade(self.game)
        s.dump(path,data)
        for change in (dict(seconds=0.5),dict(camera_xyz=[2,3,4]),dict(light_xyz=[1,1,1]),
                       dict(capture_sha256='0'*64),dict(vram_gb=True)):
            s.dump(telemetry,[dict(samples[0],**change),*samples[1:]])
            with self.assertRaises(ValueError):
                grade(self.game)
        s.dump(telemetry,[dict(samples[0],vram_gb=5),*samples[1:]])
        self.assertFalse(grade(self.game)['visual_approved'])

class HookLocation(unittest.TestCase):
    verified_rule = ('universal','Resolve the post-commit hook through Git and reject shared hook paths outside the repository metadata.')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game = self.root/'game'
        self.history = self.root/'history.git'
        subprocess.run(['git','init','-q','--separate-git-dir',self.history,self.game],check=True)

    def test_golden(self):
        from tools.install_hooks import install
        self.assertTrue((self.game/'.git').is_file())
        path = install(self.game)
        self.assertEqual(path.resolve(),(self.history/'hooks/post-commit').resolve())
        self.assertTrue(path.is_file())

    def test_broken_twin(self):
        from tools.install_hooks import install
        shared = self.root/'shared'
        shared.mkdir()
        existing = shared/'post-commit'
        existing.write_text('keep')
        s.git(self.game,'config','--local','core.hooksPath',shared.as_posix())
        with self.assertRaises(ValueError):
            install(self.game)
        self.assertEqual(existing.read_text(),'keep')
