"""Skeletal rigging: sheets keep the user's format, every entry point reaches them, and the inspector catches planted faults."""
import json,pathlib,re,struct,sys,tempfile,unittest
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1];SKILL=ROOT/'skills/skeletal-rigging';CONTRACTS=ROOT/'skills/gamedev-contracts'
sys.path[:0]=[str(ROOT/'harness'),str(ROOT/'tools')]
import context,inspect_rig

def rig(path,weights=None,names=('root','pelvis','arm_L','arm_R'),slide=False,right=-.3,scale=1.):
 """One triangle on a four-joint skeleton, written as .glb, with faults on request."""
 w=np.array(weights if weights is not None else [[0,1,0,0]]*3,np.float32);blob=[];views=[];acc=[]
 def put(a,kind,comp):
  a=np.asarray(a);blob.append(a.tobytes());views.append({'buffer':0,'byteOffset':sum(map(len,blob[:-1])),'byteLength':a.nbytes});acc.append({'bufferView':len(views)-1,'componentType':comp,'count':len(a),'type':kind});return len(acc)-1
 P=put(np.eye(3,dtype=np.float32),'VEC3',5126);I=put(np.arange(3,dtype=np.uint32),'SCALAR',5125);a={'POSITION':P}
 for n in range(w.shape[1]//4):a[f'JOINTS_{n}']=put(np.tile(np.arange(4,dtype=np.uint16),(3,1)),'VEC4',5123);a[f'WEIGHTS_{n}']=put(w[:,4*n:4*n+4].copy(),'VEC4',5126)
 T=put(np.array([0,1],np.float32),'SCALAR',5126);M=put(np.array([[.3,0,0],[.5 if slide else .3,0,0]],np.float32),'VEC3',5126)
 nodes=[{'name':names[0],'children':[1]},{'name':names[1],'translation':[0,1,0],'children':[2,3]},{'name':names[2],'translation':[.3,0,0],'scale':[scale]*3},{'name':names[3],'translation':[right,0,0]},{'name':'body','mesh':0,'skin':0}]
 j=json.dumps({'asset':{'version':'2.0'},'nodes':nodes,'skins':[{'joints':[0,1,2,3]}],'meshes':[{'primitives':[{'attributes':a,'indices':I}]}],'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':sum(map(len,blob))}],
  'animations':[{'name':'move','samplers':[{'input':T,'output':M}],'channels':[{'sampler':0,'target':{'node':2,'path':'translation'}}]}]}).encode()
 j+=b' '*(-len(j)%4);b=b''.join(blob);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(b),0x004E4942)+b)

class Sheets(unittest.TestCase):
 def sheets(self):return [SKILL/'SKILL.md',*sorted((SKILL/'references').glob('*.md'))]
 def test_user_format(self):
  for p in self.sheets():
   t=p.read_text(encoding='utf-8');self.assertRegex(t,r'^---\nname: [a-z-]+\ndescription: .+\n---\n',p.name);self.assertLessEqual(len(t.split()),300,p.name)
   at=[t.index(f'\n## {h}\n') for h in ('Inputs','Steps','Output','Constraints')];self.assertEqual(at,sorted(at),p.name);self.assertRegex(t[:at[0]],r'\bUse ',p.name);self.assertIn('\nNot for' if p.name=='SKILL.md' else 'Not for',t[:at[0]],p.name)
   self.assertLessEqual(len(re.findall(r'(?m)^\d+\. ',t[at[1]:at[2]])),7,p.name);self.assertLessEqual(len(re.findall(r'(?m)^- ',t[at[3]:])),3,p.name)
 def test_links_and_paths_exist(self):
  for p in self.sheets():
   t=p.read_text(encoding='utf-8')
   for l in re.findall(r'\]\((?!http)([^)]+)\)',t):self.assertTrue((p.parent/l).is_file(),(p.name,l))
   for l in re.findall(r'`(?:python3 )?((?:skills|docs|tools)/[\w./-]+\.(?:md|py))',t):self.assertTrue((ROOT/l).is_file(),(p.name,l))
  for p in self.sheets()[1:]:self.assertIn(f'references/{p.name}',self.sheets()[0].read_text(encoding='utf-8'))
 def test_every_entry_point_names_it(self):
  for p in ('AGENTS.md','agents/ROUTING.md','docs/INDEX.md','docs/RIG_TAXONOMY.md','docs/RIG_PIPELINE.md','agents/specialists/technical-artist.md',*(f'agents/roles/{r}.md' for r in ('human-animation','game-specialist','asset-toolchain','qa-grader')),
            *(f'skills/{s}/SKILL.md' for s in ('human-animation','game-development-systems','game-creation-toolchain','multimodal-modeling')),*(f'docs/domains/{d}.md' for d in ('creatures-character-rigs','character-pipeline','anti-clipping-pipeline','locomotion-traversal','cinematic-stunts','fictional-game-combat-animation'))):
   self.assertIn('skills/skeletal-rigging/SKILL.md',(ROOT/p).read_text(encoding='utf-8'),p)
  self.assertIn('modules/skeletal-rigging/GUIDE.md',(ROOT/'skills-combined/SKILL.md').read_text(encoding='utf-8'))
 def test_harness_opens_the_right_sheet(self):
  for sheet,asks in {'control':('rig a wolf with IK','foot locking on stairs','robot bones'),'motion-source':('boss ragdoll on death','motion capture of a walk','active ragdoll stagger'),
    'runtime-blending':('retarget a walk to my hero','upper body mask while running','motion matching locomotion','motion warping vault'),'skinning':('candy wrapper forearm','fix hero skin weights','dual quaternion skinning'),'cleanup':('clean up an imported rig','imported skeleton is broken')}.items():
   for q in asks:self.assertEqual(context.rig_sheets(q)[:1],[sheet],q)
  for q in ('sword swing sound','menu font weights','bone china cup','lift weights animation','server tick rate'):self.assertEqual(context.rig_sheets(q),[],q)
  self.assertIn('skills/skeletal-rigging/SKILL.md, then references/{skinning}.md',context.pack('fix hero skin weights'))

class Contracts(Sheets):
 """The handoff sheets keep the same format and links; parked ones stay short and off by default."""
 def sheets(self):return [CONTRACTS/'SKILL.md',*(p for p in sorted((CONTRACTS/'references').glob('*.md')) if not p.name.startswith('later'))]
 def test_every_entry_point_names_it(self):
  for p in ('AGENTS.md','agents/ROUTING.md','docs/INDEX.md','agents/specialists/technical-artist.md',*(f'agents/roles/{r}.md' for r in ('human-animation','game-specialist','asset-toolchain','qa-grader'))):self.assertIn('skills/gamedev-contracts/SKILL.md',(ROOT/p).read_text(encoding='utf-8'),p)
  self.assertIn('modules/gamedev-contracts/GUIDE.md',(ROOT/'skills-combined/SKILL.md').read_text(encoding='utf-8'))
 def test_harness_opens_the_right_sheet(self):
  for q,want in {'sword swing sound':'sound','HD-2D fighter':'hd2d','new outfit for the archer':'physics','boss explosion':'effects','bronze material':'materials','multiplayer lobby':'later','racing game':'later-genres'}.items():self.assertIn(want,re.split('[{,}]',context.contract_line(q)[0]),q)
  for q in ('sword swing sound','new outfit for the archer'):self.assertNotIn('later',context.contract_line(q)[0],q)
  self.assertEqual(context.contract_line('rename a folder'),[])
  for p in ('later.md','later-genres.md'):self.assertLess(len((CONTRACTS/'references'/p).read_text(encoding='utf-8').split()),700,p);self.assertIn(f'references/{p}',self.sheets()[0].read_text(encoding='utf-8'))

class Inspector(unittest.TestCase):
 def found(self,**k):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'r.glb';rig(p,**k);return {c:s for s,c,_ in inspect_rig.inspect(p)[1]}
 def test_clean_rig_passes(self):self.assertEqual(self.found(),{})
 def test_planted_faults(self):
  eight=[[.2,.2,.2,.1,.1,.1,.1,0]]*3
  for check,status,k in (('unweighted','FAIL',dict(weights=[[1,0,0,0],[1,0,0,0],[0]*4])),('weight_sum','FAIL',dict(weights=[[.5,0,0,0]]*3)),('influences','FAIL',dict(weights=eight)),('names','WARN',dict(names=('root','Bone.001','arm_L','arm_R'))),
    ('pairs','WARN',dict(names=('root','pelvis','arm_L','tail'))),('symmetry','WARN',dict(right=-.4)),('scale','WARN',dict(scale=2.)),('stretch','WARN',dict(slide=True)),('twist','WARN',dict(names=('root','pelvis','forearm_L','forearm_R')))):
   self.assertEqual(self.found(**k).get(check),status,check)
 def test_side_names(self):
  for n,want in {'arm_L':'L','L_arm':'L','thigh.r':'R','mixamorig:LeftArm':'L','RightHand':'R','pelvis':None,'tail':None,'collar':None}.items():self.assertEqual(inspect_rig.side(n)[0],want,n)

if __name__=='__main__':unittest.main()
