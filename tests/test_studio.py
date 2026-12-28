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
        self.assertFalse(grade(self.game)['visual_approved'])
