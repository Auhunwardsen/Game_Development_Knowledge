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
  for seed in range(25):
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
  for seed in range(40):
   for k in('locomotion','camera_rig'):
    if M.briefs(seed)[k]['style']=='tactical':p,_=s.make(k,seed);r=s.rows(p,w);s.assertFalse(any('lacks' in str(c[1]) for c in r.values()));s.assertEqual([c for c in r.values() if not c[3]],[])
if __name__=='__main__':unittest.main()
