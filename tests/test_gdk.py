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
        result=subprocess.run(['git','gdk',*args],cwd=self.root,capture_output=True,encoding='utf8')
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
