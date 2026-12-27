"""Three levels of strictness. shipping must not change; the looser ones may never hide a damaged file, a unit mix-up or an engine breaker."""
import contextlib,importlib,io,json,pathlib,re,subprocess,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_audiotech as T,grade_interchange as I,grade_mesh3d as G,grade_unreal as U,make_audiotech,make_interchange,make_mesh3d,make_unreal,modes as M,resolve_spec as S,run
class Modes(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.t=tempfile.TemporaryDirectory();c.d=pathlib.Path(c.t.name)
  for m in (make_interchange,make_unreal,make_audiotech,make_mesh3d):m.main(c.d,5)
  c.B={k:v for a in ('interchange','unreal','audiotech','mesh3d') for k,v in json.loads((c.d/f'{a}.json').read_text()).items()}
 @classmethod
 def tearDownClass(c):c.t.cleanup()
 def states(s,g,kind,twin,mode,**b):
  e=g.EXT[kind];return {r[1]:r[0] for r in M.grade(g.GRADE[kind],s.d/(kind+(f'--{twin}' if twin else '')+e),{**s.B[kind],**b},mode)}
 def test_every_named_check_exists(s):
  K={k.split('/')[1] for k in json.loads((root/'exams/map.json').read_text())};K|=set(re.findall(r"'([a-z_]+)'",''.join(p.read_text(encoding='utf-8') for p in (root/'exams').glob('grade_*.py'))));s.assertEqual([n for n in {**M.BREAKS,**M.KEEP} if n not in K],[])
 def test_shipping_is_the_plain_grader(s):
  for g,k in ((I,'prop'),(U,'ue_pack'),(T,'sfx'),(G,'shape_craft')):
   for f in (None,*g.FAULTS[k]):
    p=s.d/(k+(f'--{f}' if f else '')+g.EXT[k]);s.assertEqual([(n,v,l,x=='PASS') for x,n,v,l,_ in M.grade(g.GRADE[k],p,s.B[k])],[tuple(c[:4]) for c in g.GRADE[k](p,s.B[k])],(k,f))
 def test_good_files_pass_everywhere(s):
  for m in M.MODES:
   for g,k in ((I,'prop'),(U,'ue_pack'),(T,'sfx'),(T,'loop'),(G,'shape_craft')):s.assertEqual(set(s.states(g,k,None,m).values()),{'PASS'},(m,k))
 def test_what_each_mode_stops(s):
  for g,k,f,proto,slice_ in ((I,'prop','inside_out',0,1),(I,'prop','open_hole',0,1),(I,'prop','authored_in_centimeters',1,1),(U,'ue_pack','png_marked_srgb',0,1),(U,'ue_pack','texture_without_prefix',0,0),(U,'ue_pack','lods_same_triangles',0,0),(U,'ue_pack','numbers_in_centimeters',1,1),
    (T,'sfx','wrong_sample_rate',0,1),(T,'sfx','clipped_then_turned_down',0,1),(T,'sfx','too_quiet',0,0),(T,'loop','clipped',0,1),(G,'uv_sheet','one_island_three_times_smaller',0,0),(G,'skin_loop','bound_in_another_pose',0,1),*[(G,'shape_craft',f,0,0) for f in G.FAULTS['shape_craft']]):
   s.assertIn('FAIL',s.states(g,k,f,'shipping').values(),(k,f))
   for m,want in (('prototype',proto),('vertical_slice',slice_)):v=s.states(g,k,f,m);s.assertEqual('FAIL' in v.values(),bool(want),(m,k,f,v));s.assertTrue({'WARN','FAIL'}&set(v.values()),'a failed check is always shown')
 def test_damaged_files_fail_in_every_mode(s):
  raw=(s.d/'prop.glb').read_bytes()
  for n,b in (('cut.glb',raw[:300]),('half.glb',raw[:len(raw)//2]),('text.glb',b'junk'),('none.glb',None)):
   p=s.d/n;b is not None and p.write_bytes(b)
   for m in ('prototype','vertical_slice'):s.assertEqual([r[:2] for r in M.grade(I.prop,p,s.B['prop'],m)],[('FAIL','file_readable')],(n,m))
  (s.d/'hollow').mkdir(exist_ok=True);s.assertTrue(M.damaged(s.d/'hollow'));(s.d/'bad.png').write_bytes(b'\x89PNG');s.assertTrue(M.damaged(s.d/'bad.png'));(s.d/'e.wav').write_bytes(b'RIFF');s.assertTrue(M.damaged(s.d/'e.wav'))
 def test_a_crash_of_the_grader_fails(s):s.assertEqual([r[1] for r in M.grade(lambda p,b:1/0,s.d/'prop.glb',{},'prototype')],['grader_crash']);s.assertRaises(ZeroDivisionError,M.grade,lambda p,b:1/0,s.d/'prop.glb',{})
 def test_creative_override(s):
  o=lambda c,r='asked for by the art lead':[dict(check=c,reason=r)];q=lambda f,c:s.states(U,'ue_pack',f,'shipping',creative_override=o(c))
  s.assertEqual(q('texture_without_prefix','name_prefixes')['name_prefixes'],'OVERRIDE');s.assertEqual(q('png_marked_srgb','orm_packing')['orm_packing'],'FAIL','engine breakers are not a matter of taste');s.assertEqual(q('texture_without_prefix','lod_group')['name_prefixes'],'FAIL');s.assertEqual(q(None,'lod_group')['lod_group'],'PASS')
  for bad in (o('no_such_check'),o('lod_group',''),o('lod_group','yes'),[{'check':'lod_group'}],'lod_group',[1]):
   with s.assertRaises(SystemExit):s.states(U,'ue_pack',None,'shipping',creative_override=bad)
 def test_what_no_tag_can_waive(s):
  tag=lambda c:dict(creative_override=[dict(check=c,reason='asked for by the lead')]);run_=lambda C,c,b={}:{r[1]:r[0] for r in M.grade(lambda p,q:C,s.d/'prop.glb',{**b,**tag(c)})}
  for n in ('no_strobing','syntax','nothing_before_yes','round_trip'):s.assertEqual(run_([(n,1,'',False)],n)[n],'FAIL',n)
  s.assertEqual(run_([('meters_y_up',1,'',False)],'meters_y_up')['meters_y_up'],'OVERRIDE');s.assertEqual(run_([('meters_y_up',1,'',False)],'meters_y_up',dict(size_m=9999))['meters_y_up'],'FAIL','a unit mix-up is not taste')
  q=[('not_clipped',.99,'',False)];s.assertEqual(run_(q+[('true_peak',-6,'',True)],'not_clipped')['not_clipped'],'OVERRIDE','a quiet square wave');s.assertEqual(run_(q+[('true_peak',.2,'',False)],'not_clipped')['not_clipped'],'FAIL')
  s.assertTrue(M.breaks(('no_clipping',1.,'',False)));s.assertIsNone(M.breaks(('no_clipping',.995,'',False)));self_check={n for n in M.KEEP}&set(M.BREAKS);s.assertFalse(self_check)
 def test_styles_the_brief_may_ask_for(s):
  import grade_mesh3d as Q,grade_audiotech as A,make_mesh3d as K
  b=s.B['shape_craft'];f=lambda t,**k:{c[0]:c[3] for c in Q.shape_craft(s.d/f'shape_craft--{t}.glb',{**b,**k})}['edges_and_shading']
  s.assertFalse(f('razor_edges'));s.assertTrue(f('razor_edges',edges='hard'));s.assertFalse(f('faceted_curves'));s.assertTrue(f('faceted_curves',shading='flat'))
  import wave
  p=s.d/'r.wav';w=wave.open(str(p),'wb');w.setparams((1,2,22050,0,'NONE',''));w.writeframes((np.sin(np.arange(22050)*.1)*9000).astype('<i2').tobytes());w.close()
  g=lambda sr:{c[0]:c[3] for c in A.sfx(p,dict(sample_rate=sr,bits=16,target_lufs=-16))}['sample_format'];s.assertTrue(g(22050));s.assertFalse(g(48000))
 def test_command_line(s):
  p=s.d/'b.json';p.write_text(json.dumps(s.B['shape_craft']));f=str(s.d/'shape_craft--primitive_box.glb');c=['--file','shape_craft',f,str(p)]
  with contextlib.redirect_stdout(io.StringIO()) as o:r=[run.main(c),run.main([*c,'--mode','shipping']),run.main([*c,'--mode','vertical_slice']),run.main(['--mode','prototype',*c])]
  s.assertEqual([bool(x) for x in r],[True,True,False,False]);s.assertIn('not a shipping grade',o.getvalue());s.assertIn('WARN silhouette_and_forms',o.getvalue())
  for a in ([*c,'--mode','easy'],[*c,'--mode'],['--tier','a','--mode','prototype'],['--record','x','--mode','prototype']):
   with s.assertRaises(SystemExit):run.main(a)
class Spec(unittest.TestCase):
 Q=dict(asset='rifle',genre='tactical_fps')
 def test_mode_changes_no_number(s):
  a=S.resolve(s.Q);s.assertNotIn('grading_mode',a);s.assertNotIn('creative_override',a);s.assertEqual(a,S.resolve(s.Q,grading='shipping'));b=S.resolve(s.Q,grading='prototype');s.assertEqual(b.pop('grading_mode'),'prototype');s.assertEqual(a,b)
 def test_override_tags(s):
  t=[dict(check='roughness_level',reason='wet look asked for')];s.assertEqual(S.plain(S.resolve({**s.Q,'creative_override':t}))['creative_override'],t)
  for bad in ('x',[1],[dict(check='a')],[dict(check='a',reason='b')],None,{}):
   with s.assertRaises(S.SpecError):S.resolve({**s.Q,'creative_override':bad})
 def test_command_line(s):
  r=subprocess.run([sys.executable,str(root/'tools/resolve_spec.py'),'-','--mode','vertical_slice'],input=json.dumps(s.Q),capture_output=True,text=True);s.assertEqual(json.loads(r.stdout)['grading_mode'],'vertical_slice',r.stderr)
 def test_a_new_game_needs_only_a_profile(s):
  """A short profile with its own look and project block works; everything it does not name falls back to general values."""
  import shutil
  with tempfile.TemporaryDirectory() as d:
   for x in ('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/x,pathlib.Path(d)/x)
   r=lambda i,**k:dict(id=i,status='starting_point',source='user',**k);(pathlib.Path(d)/'profiles/my_game.json').write_text(json.dumps(dict(id='my_game',schema_version='1.0',description='test',styles=['my_look'],project=dict(perspective='2.5D',plugins=['any']),rules=[r('style',set={'style':'my_look'}),r('t',kinds=['prop'],set={'geometry.triangles_max':777})])))
   D=S.load(d);q=dict(asset='crate',genre='my_game');p=S.plain(S.resolve(q,D));s.assertEqual((p['profile'],p['style'],p['geometry']['triangles_max'],D['prof']['my_game']['project']['perspective']),('my_game','my_look',777,'2.5D'));s.assertEqual(p['geometry']['blend_modes_allowed'],S.plain(S.resolve(dict(asset='crate'),D))['geometry']['blend_modes_allowed'])
 def test_project_default_mode(s):
  q=dict(asset='crate',genre='hd2d_rpg');s.assertEqual(S.resolve(q)['grading_mode'],'prototype');s.assertNotIn('grading_mode',S.resolve(q,grading='shipping'));s.assertEqual(S.resolve(q,grading='vertical_slice')['grading_mode'],'vertical_slice')
  for f in (root/'harness/profiles').glob('*.json'):
   if f.stem!='hd2d_rpg':s.assertNotIn('grading_mode',S.resolve(dict(asset='crate',genre=f.stem)),f.stem)
class Shape(unittest.TestCase):
 def test_forms_cut_into_one_shell_count(s):
  """A recess in a closed shell is a form and a part of its own; a grown copy of the same box is not."""
  x=lambda a,y:[(-a,y,-a),(a,y,-a),(a,y,a),(-a,y,a)];v=np.array(x(.5,0)+x(.5,.5)+x(.3,.5)+x(.3,.4),float);f=[]
  def q(*k):f.extend([(k[0],k[1],k[2]),(k[0],k[2],k[3])])
  q(0,1,2,3);q(12,15,14,13)
  for i in range(4):j=(i+1)%4;q(i,4+i,4+j,j);q(4+i,8+i,8+j,4+j);q(8+i,12+i,12+j,8+j)
  f=np.array(f);n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);a=np.linalg.norm(n,axis=1);s.assertEqual(len(G.steps(v,f,n/a[:,None],a/2,1.5)),1);b=make_mesh3d.chamfer((1,1,1),.05);t=b['v'][b['f']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);a=np.linalg.norm(n,axis=1);s.assertEqual(G.steps(b['v'],b['f'],n/a[:,None],a/2,1.7),[])
 def test_simple_props_may_be_simple(s):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'a.glb';b=make_mesh3d.briefs(3)['shape_craft'];make_mesh3d.shape_craft(p,b,None,'primitive_box');s.assertTrue(all(c[3] for c in G.shape_craft(p,dict(b,detail='simple'))));s.assertFalse(all(c[3] for c in G.shape_craft(p,b)))
if __name__=='__main__':unittest.main()
