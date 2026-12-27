"""Contact sheet: camera rules and wrong units everywhere; one small render of each view when Blender is there."""
import math,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('tools','exams','lab/lookdev')]
import contact_sheet as C,proof,resolve_spec as S,toolbox
GOLD=proof.GOLD;how=lambda w,h,d,**k:C.shot_for((w,h,d),C.rules(**k))
def block(w,h,d,lift=0):return np.array([(x,y,z+lift) for x in(-w/2,w/2) for y in(-d/2,d/2) for z in(0,h)],float)
class Offline(unittest.TestCase):
 def test_view_follows_the_real_size(s):
  s.assertFalse(how(.1,.12,.1)['human']);s.assertFalse(how(.9,1.2,.9)['human']);s.assertTrue(how(.9,1.3,.9)['human']);s.assertTrue(how(1,.8,2.6)['human']);s.assertEqual([how(2,h,2)['lens'] for h in(3.9,12)],[50,35]);s.assertTrue(how(.1,.1,.1,view='human')['human']);s.assertFalse(how(9,9,9,view='tabletop')['human']);s.assertTrue(how(.5,2,.5)['close']);s.assertFalse(how(2,2.8,4.8)['close'])
 def test_wrong_units_are_named(s):
  for f,w in((100,'centimeters'),(1000,'millimeters'),(.01,'meters saved as centimeters')):
   with s.assertRaisesRegex(C.SizeError,w):how(2*f,2.4*f,4.85*f,size_m=[1.5,30])
  how(2,2.4,4.85,size_m=[1.5,30])
  with s.assertRaises(C.SizeError):how(2,2,2,view='drone')
 def test_limits_come_from_the_spec(s):
  p=S.resolve(proof.request('toy'));R=C.rules(p);s.assertEqual(R['size_m'],[.01,.6]);b=C.box(GOLD/'SK_TacticalTruck.glb');s.assertTrue(4.5<max(b)<5)
  with s.assertRaises(C.SizeError):C.shot_for(b,R)
  with tempfile.TemporaryDirectory() as d:q=proof.source('toy',d);s.assertAlmostEqual(max(C.box(q)),.15,3);s.assertFalse(C.shot_for(C.box(q),R)['human'])
  s.assertTrue(C.shot_for(b,C.rules(S.resolve(proof.request('truck'))))['human'])
 def test_a_person_stands_at_eye_height_and_sees_it_all(s):
  half=math.atan(18/50)
  for P in(block(2,2.4,4.85),block(1.3,1.3,1.3),block(3,12,3),block(2,2.4,4.85,lift=7),block(20,8,30)):
   c,m=C.stand(P,(.75,-1),1.6,half);s.assertAlmostEqual(c[2]-P[:,2].min(),1.6);s.assertAlmostEqual(np.linalg.det(m),1,6);np.testing.assert_allclose(m.T@m,np.eye(3),atol=1e-9);q=(P-c)@m;s.assertTrue((q[:,2]<0).all());n=abs(q[:,:2]/-q[:,2:]).max()/math.tan(half);s.assertLessEqual(n,.901);s.assertGreater(n,.5)
   up=np.array([m[0,2],m[1,2],0]);h=(-up/np.linalg.norm(up))@m;s.assertLess(abs(h[1]/h[2]),math.tan(half)) # the horizon is in the picture
@unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
class Renders(unittest.TestCase):
 def test_both_views(s):
  from PIL import Image
  with tempfile.TemporaryDirectory() as d:
   for n,kind in(('SK_TacticalTruck','human'),('SK_FragGrenade','tabletop')):
    f=pathlib.Path(d)/(n+'.png');r=C.sheet(GOLD/(n+'.glb'),f,64,4);s.assertEqual(r['camera']['kind'],kind);s.assertEqual(Image.open(f).size,(192,168))
    if kind=='human':s.assertAlmostEqual(r['camera']['height_m'],1.6,2)
if __name__=='__main__':unittest.main()
