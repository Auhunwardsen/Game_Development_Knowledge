"""The Unity pack: mask map channels and applied scale, on good files, twins and packs broken by hand."""
import io,itertools,json,pathlib,sys,tempfile,unittest
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'exams'))
import grade_unity as G,make_unity as M
class UnityPack(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def pack(s,seed=1,F=None):b=M.briefs(seed)['unity_pack'];p=s.d/f'{seed}{F}';M.unity_pack(p,b,None,F);return p,b
 def failed(s,p,b):return [c[0] for c in G.unity_pack(p,b) if not c[3]]
 def test_good_packs_pass_and_each_twin_fails_only_its_check(s):
  s.assertEqual(len(G.FAULTS['unity_pack']),2);s.assertEqual(set(G.FAULTS['unity_pack'].values()),set(G.CHECKS))
  for seed in range(20):
   s.assertEqual(s.failed(*s.pack(seed)),[],seed)
   for F,c in G.FAULTS['unity_pack'].items():s.assertEqual(s.failed(*s.pack(seed,F)),[c],(seed,F))
  p,b=s.pack(1,'root_scale_left_at_0_01');g=G.Glb(next(p.glob('*.glb')));s.assertLess(abs(np.ptp(g.mesh(next(iter(g.name)),True)['v'],axis=0)-b['size_m']).max(),1e-4)
 def test_all_23_wrong_channel_orders_fail(s):
  p,b=s.pack();f=next(p.glob('*MaskMap.png'));a=np.asarray(Image.open(f)).copy();n=0
  for o in itertools.permutations(range(4)):
   Image.fromarray(a[...,list(o)]).save(f);bad=s.failed(p,b);s.assertEqual(bad,[] if o==(0,1,2,3) else ['mask_map_channels'],o);n+=bool(bad)
  s.assertEqual(n,23)
 def test_real_orm_from_the_golden_grenade(s):
  from make_fps_twins import Edit
  e=Edit('SK_FragGrenade');i=next(i for i in e.j['images'] if i['name'].endswith('_ORM'));v=e.j['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);orm=np.asarray(Image.open(io.BytesIO(bytes(e.b[o:o+v['byteLength']]))).convert('RGB'));p,b=s.pack();n=b['asset'];b=dict(b,orm_sha256=M.digest(orm))
  Image.fromarray(orm).save(p/f'T_{n}_ORM.png');m=M.mask_map(orm,b['detail']);Image.fromarray(m).save(p/f'T_{n}_MaskMap.png');s.assertEqual(s.failed(p,b),[]);m[...,3]=orm[...,1];Image.fromarray(m).save(p/f'T_{n}_MaskMap.png');s.assertEqual(s.failed(p,b),['mask_map_channels'])
 def test_masks_broken_by_hand(s):
  p,b=s.pack();n=b['asset'];f=p/f'T_{n}_MaskMap.png';a=np.asarray(Image.open(f)).copy();good=f.read_bytes();note=(p/'import.json').read_text()
  def spoil(k,x,c):y=a.copy();y[k]=np.clip(y[k].astype(int)+x,0,255) if c is None else c;return y
  px=np.zeros(a.shape[:2],bool);px.flat[:33]=True # 0.2% of the pixels
  few=np.zeros(a.shape[:2],bool);few.flat[:8]=True # 0.05%
  for name,y,bad in (('three_off',spoil((...,2),3,None),1),('two_off',spoil((...,2),2,None),0),('one_pixel_in_500',spoil((px,3),0,7),1),('one_pixel_in_2000',spoil((few,3),0,7),0),('occlusion_missing',spoil((...,1),0,255),1),('no_alpha',a[...,:3],1),('half_size',a[::2,::2],1)):
   Image.fromarray(y).save(f);s.assertEqual(s.failed(p,b),['mask_map_channels']*bad,name)
  f.write_bytes(good)
  for k,v in (('srgb',True),('srgb',0),('type','NormalMap'),('file','other.png')):
   j=json.loads(note);j['mask'][k]=v;(p/'import.json').write_text(json.dumps(j));s.assertEqual(s.failed(p,b),['mask_map_channels'],k)
  (p/'import.json').write_text(note);orm=np.asarray(Image.open(p/f'T_{n}_ORM.png')).copy();orm[0,0,1]^=1;Image.fromarray(orm).save(p/f'T_{n}_ORM.png');s.assertEqual(s.failed(p,b),['mask_map_channels'])
 def test_channels_that_look_alike_cannot_pass(s):
  p,b=s.pack();n=b['asset'];orm=np.asarray(Image.open(p/f'T_{n}_ORM.png')).copy()
  for k,v in ((1,128),(0,orm[...,2]),(0,255-orm[...,2]),(2,b['detail'])):
   x=orm.copy();x[...,k]=v;Image.fromarray(x).save(p/f'T_{n}_ORM.png');Image.fromarray(M.mask_map(x,b['detail'])).save(p/f'T_{n}_MaskMap.png');r=G.unity_pack(p,dict(b,orm_sha256=M.digest(x)))[0];s.assertFalse(r[3]);s.assertIn('cannot tell',r[1])
 def test_scales_broken_by_hand(s):
  q=[0,np.sin(.4),0,np.cos(.4)]
  def rot(k):M_=np.eye(4);M_[:3,:3]=G.Glb.mat(np.zeros(3),np.array(q),np.ones(3))[:3,:3]*k;return M_.T.ravel().tolist()
  both=lambda k:lambda N:(N[0].update(scale=[k]*3),N.append(dict(name='root',scale=[1/k]*3,children=[0])))
  flat=dict(good_matrix=(np.eye(4).ravel().tolist(),0),matrix_scale=(np.diag([1,1,1.001,1]).ravel().tolist(),1),matrix_mirror=(np.diag([-1,1,1,1]).ravel().tolist(),1),turned_and_scaled=(rot(1.02),1),shear=([1,0,0,0,.02,1,0,0,0,0,1,0,0,0,0,1],1),nan=([float('nan')]*16,1))
  C={**{k:(lambda N,m=m:N[0].update(matrix=m),bad) for k,(m,bad) in flat.items()},'parent_undoes_child':(both(.01),1),'negative':(lambda N:N[0].update(scale=[-1,1,1]),1),'just_past':(lambda N:N[0].update(scale=[1.00002,1,1]),1),'float_noise':(lambda N:N[0].update(scale=[1.000001,1,.999999]),0),'empty_node_scaled':(lambda N:N.append(dict(name='socket',scale=[2,2,2])),1),'rotation_not_unit':(lambda N:N[0].update(rotation=[0,0,0,1.1]),1),'moved_only':(lambda N:N[0].update(translation=[3,0,1]),0)}
  for k,(f,bad) in C.items():p,b=s.pack(1,k);M.edit_nodes(next(p.glob('*.glb')),f);s.assertEqual(s.failed(p,b),['applied_scale']*bad,k)
  p,b=s.pack();s.assertEqual(s.failed(p,dict(b,size_m=[x*1.02 for x in b['size_m']])),['applied_scale']);s.assertEqual(s.failed(p,dict(b,size_m=b['size_m'][::-1])),['applied_scale'])
 def test_an_empty_or_damaged_pack_fails_everything(s):
  e=s.d/'empty';e.mkdir();b=M.briefs(1)['unity_pack'];s.assertEqual(s.failed(e,b),G.CHECKS);p,b=s.pack();(p/'import.json').write_text('{');next(p.glob('*.glb')).write_bytes(b'junk');s.assertEqual(s.failed(p,b),G.CHECKS)
if __name__=='__main__':unittest.main()
