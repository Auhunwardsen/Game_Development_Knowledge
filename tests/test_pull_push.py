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
            out=subprocess.check_output(['git','gdk','task','FBIK','--maker','Animator'],cwd=game,encoding='utf8')
            self.assertIn(rigging.GUIDE,out)
            self.assertIn('roles animation',out)
            state=studio.read(next(gdk.storage(game).glob('*/task.json')))
            self.assertFalse(state['gap'])
            self.assertTrue(state['visual'])
            for key in (rigging.SKILL,rigging.CONTACT,rigging.TWIST,'standard'):
                self.assertIn(key.removeprefix('game-dev/'),state['scope'])
