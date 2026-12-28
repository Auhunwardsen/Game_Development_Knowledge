import contextlib,copy,io,json,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import battle_area as t
AREA=dict(floor=[[-8,-3],[8,-3],[8,3],[-8,3]],
 fighters=[dict(name='hero',feet=[-3,0,0],width=1,height=1.8),dict(name='boss',feet=[3,0,0],width=2.4,height=3.6)],
 props=[dict(name='wall',min=[-8,3,0],max=[8,3.5,1]),dict(name='tower',min=[-1,8,0],max=[1,10,8],landmark=True)],
 attacks=[{'name':'slam','from':'boss','to':'hero','width':1.2}],
 cameras=[dict(name='wide',at=[0,-12,2.2],look=[0,0,1.8],fov=60,aspect=16/9,shows=['hero','boss'])])
class Layout(unittest.TestCase):
 """lab/scene_checks.py covers random areas with one fault each."""
 def kinds(self,change):A=copy.deepcopy(AREA);change(A);return {k for k,_ in t.layout(A)}
 def box(self,lo,hi):return lambda A:A['props'].append(dict(name='extra',min=lo,max=hi))
 def test_a_free_area_passes(self):self.assertEqual(t.layout(copy.deepcopy(AREA)),[])
 def test_a_low_curb_is_no_obstacle(self):self.assertEqual(self.kinds(self.box([-.2,-2,0],[.2,2,.03])),set())
 def test_an_object_beside_the_path_is_fine(self):self.assertEqual(self.kinds(self.box([-.2,1,0],[.2,1.4,1])),set())
 def test_a_narrow_post_in_the_path_is_found(self):self.assertEqual(self.kinds(self.box([-.05,.2,0],[.05,.3,1])),{'path'})
 def test_a_prop_inside_a_fighter_is_found(self):self.assertIn('floor',self.kinds(self.box([-3.2,-.2,0],[-2.8,.2,1])))
 def test_a_thin_post_before_the_camera_is_allowed(self):self.assertEqual(self.kinds(self.box([-2.45,-3,0],[-2.4,-2.9,5])),set())
 def test_a_hidden_landmark_does_not_count(self):self.assertEqual(self.kinds(self.box([-6,4,0],[6,4.5,20])),{'landmark'})
 def test_a_fighter_behind_the_camera_is_out_of_frame(self):self.assertIn('frame',self.kinds(lambda A:A['cameras'][0].update(at=[0,0,2.2],look=[5,0,1.8])))
 def test_props_that_clip_are_found(self):
  post=self.box([4,2.5,0],[4.4,3.1,2]);self.assertEqual(self.kinds(post),{'clip'})
  self.assertEqual(self.kinds(lambda A:(post(A),A.update(joined=[['extra','wall']]))),set())
  self.assertEqual(self.kinds(self.box([4,2.5,0],[4.4,3,2])),set()) # touching is not clipping
  self.assertEqual(self.kinds(lambda A:(post(A),A['props'][-1].update(name='wall'))),set())
 def test_corner_order_does_not_matter(self):self.assertEqual(self.kinds(lambda A:A['floor'].reverse()),set())
 def test_units_do_not_matter(self):
  def grow(x):return [grow(v) for v in x] if isinstance(x,list) else x*100
  A=copy.deepcopy(AREA);A['floor']=grow(A['floor'])
  for g in('fighters','props','attacks','cameras'):
   for x in A[g]:x.update({k:grow(x[k]) for k in('feet','width','height','min','max','at','look') if k in x})
  self.assertEqual(t.layout(A),[])
 def test_unusable_layouts_are_refused(self):
  for name,change in dict(nobody=lambda A:A['cameras'][0].update(shows=['ghost']),flat=lambda A:A['props'][0].update(max=[8,3,1]),same=lambda A:A['fighters'][1].update(name='hero'),no_attack=lambda A:A.update(attacks=[]),nan=lambda A:A['fighters'][0].update(feet=[float('nan'),0,0]),missing=lambda A:A['cameras'][0].pop('fov'),straight_down=lambda A:A['cameras'][0].update(at=[0,0,9],look=[0,0,0]),wide=lambda A:A['cameras'][0].update(fov=180),joined_to_nothing=lambda A:A.update(joined=[['wall','ghost']])).items():
   with self.subTest(name),self.assertRaises(ValueError):self.kinds(change)
 def test_command_line(self):
  def run(*a):
   with contextlib.redirect_stdout(io.StringIO()) as o:return t.main([str(x) for x in a]),o.getvalue()
  with tempfile.TemporaryDirectory() as d:
   f=pathlib.Path(d)/'layout.json';f.write_text(json.dumps(AREA));self.assertEqual(run('layout',f),(0,'PASS\n'))
   f.write_text(json.dumps(dict(AREA,props=[])));code,o=run('layout',f);self.assertEqual(code,1);self.assertIn('landmark',o)
   f.write_text('[]');self.assertEqual(run('layout',f)[0],2);self.assertEqual(run('layout',f.with_name('none.json'))[0],2);self.assertEqual(run()[0],2)
class Picture(unittest.TestCase):
 def setUp(self):self.mask=np.zeros((120,160),bool);self.mask[30:100,60:95]=True
 def scene(self,fighter,behind):return np.where(self.mask[...,None],np.array(fighter,float),np.array(behind,float))
 def kinds(self,rgb):return {k for k,_ in t.picture(rgb,self.mask)[0]}
 def test_lightness_ends(self):np.testing.assert_allclose(t.lightness(np.array([[0,0,0],[1,1,1.]])),[0,100],atol=.01)
 def test_blur_is_a_mean(self):
  x=np.random.default_rng(0).uniform(size=(9,11));r=2;p=np.pad(x,r);np.testing.assert_allclose(t.blur(x,r),[[p[i:i+5,j:j+5].sum() for j in range(11)] for i in range(9)],atol=1e-9)
 def test_light_on_dark_and_dark_on_light_both_pass(self):
  for a,b in(([.8]*3,[.1]*3),([.05]*3,[.8]*3)):self.assertNotIn('outline',self.kinds(self.scene(a,b)))
 def test_busy_background_is_found(self):
  rgb=self.scene([.7]*3,[.1]*3);rgb[::6][~self.mask[::6]]=1;self.assertIn('background',self.kinds(rgb))
 def test_a_wrong_mask_is_refused(self):
  for m in(np.zeros((120,160),bool),np.ones((120,160),bool),np.zeros((10,10),bool)):
   with self.assertRaises(ValueError):t.picture(self.scene([.7]*3,[.1]*3),m)
class Documents(unittest.TestCase):
 def test_brief_and_guide_are_linked(self):
  i=(root/'docs/INDEX.md').read_text(encoding='utf-8')
  for f in('ENVIRONMENT_BRIEF.md','WORLD_LEVEL_BATTLE_DESIGN.md'):self.assertIn(f,i);self.assertIn('tools/battle_area.py',(root/'docs'/f).read_text(encoding='utf-8'))
if __name__=='__main__':unittest.main()
