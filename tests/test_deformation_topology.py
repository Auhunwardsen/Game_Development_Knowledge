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
if __name__=='__main__':unittest.main()
