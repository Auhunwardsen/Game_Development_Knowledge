import pathlib,sys,unittest,importlib.util
root=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'tools'))
from audit_repository import audit
from search_knowledge import search
class RepositoryTests(unittest.TestCase):
 def test_audit(self):self.assertEqual(audit()['errors'],[])
 def test_search(self):
  """Default search shows short passages from the guides only; archives need a flag."""
  import search_knowledge as K
  for q,want in (('multiplayer networking authority','docs/domains/multiplayer-networking.md'),('physics timestep','docs/domains/physics-destruction.md'),('navmesh agent radius','docs/domains/npc-ai-navigation.md')):
   r=search(q);self.assertIn(want,[x['path'] for x in r][:3],q);self.assertLessEqual(len(r),6)
   for x in r:self.assertFalse(x['path'].startswith(K.SKIP),x['path']);self.assertLess(len(x['excerpt']),260)
  self.assertFalse(any(n.startswith(('training/','harness/datasets/','harness/experiments/','assets/')) for n in K.files()));self.assertTrue(any(n.startswith('training/') for n in K.files(True)));self.assertEqual(search('zzqqxx'),[])
 def test_mirror_sync_is_atomic(self):
  """--sync repairs the tree page, and changes nothing if the tree is broken."""
  import json,shutil,tempfile,package_skills as P,audit_repository as A
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d)
   for f in {m[0] for m in P.EXPORTS}|{'docs/FULL_SKILL_TREE.md'}:(d/f).parent.mkdir(parents=True,exist_ok=True);shutil.copy(root/f,d/f)
   old,P.R=P.R,d
   try:
    self.assertEqual(P.sync(),[]);m=d/'docs/FULL_SKILL_TREE.md';(d/'docs/FULL_SKILL_TREE.md').write_text('stale');self.assertEqual(len(P.sync()),1);self.assertEqual(m.read_bytes(),(root/'docs/FULL_SKILL_TREE.md').read_bytes())
    t=json.loads((d/P.EXPORTS[0][0]).read_text());t['nodes'].append(dict(t['nodes'][-1]));(d/P.EXPORTS[0][0]).write_text(json.dumps(t));m.write_text('stale')
    with self.assertRaises(ValueError):P.sync()
    self.assertEqual(m.read_text(),'stale');self.assertFalse(list(d.rglob('*.new')))
    shutil.copy(root/P.EXPORTS[0][0],d/P.EXPORTS[0][0]);(d/'docs/FULL_SKILL_TREE.md').write_text('stale');import unittest.mock as k;real=P.os.replace;n=[0]
    def fail(a,b):
     n[0]+=1
     if n[0]==1:raise OSError('disk')
     real(a,b)
    with k.patch.object(P.os,'replace',fail),self.assertRaises(OSError):P.sync()
    self.assertEqual(m.read_text(),'stale');self.assertEqual((d/'docs/FULL_SKILL_TREE.md').read_text(),'stale');self.assertFalse(list(d.rglob('*.new')))
   finally:P.R=old
 def test_gate(self):
  p=root/'skills/game-development-systems/scripts/wave_gate.py'
  spec=importlib.util.spec_from_file_location('wave_gate',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  import json
  r=json.loads((root/'research/category-registry.json').read_text())
  a=m.gate(r,{'wave':1,'assets':[],'references':[]})
  self.assertFalse(a['ledger_gate_pass']);self.assertEqual(sum(a['remaining'].values()),130000)
 def test_multimodal_reference_gate(self):
  p=root/'skills/multimodal-modeling/scripts/reference_gate.py'
  spec=importlib.util.spec_from_file_location('reference_gate',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  import json
  plan=json.loads((root/'research/multimodal-training-plan.json').read_text())
  self.assertEqual(sum(m.gate(plan,{'wave':1,'references':[]})['remaining'].values()),15000)
  a=m.gate(plan,{'wave':3,'references':[]})
  self.assertEqual(sum(a['remaining'].values()),2500);self.assertFalse(a['training_authorized'])
  self.assertEqual(plan['requested_additional_fine_tuning_optimizer_updates_per_specialty'],100000)
  self.assertEqual(plan['requested_additional_post_tuning_optimizer_updates_per_specialty'],10000)
 def test_toolchain_batch(self):
  import hashlib,json,struct,wave
  batch=root/'assets/batches/toolchain-0001'
  for line in (batch/'SHA256SUMS.txt').read_text().splitlines():
   digest,name=line.split(maxsplit=1)
   self.assertEqual(hashlib.sha256((batch/name).read_bytes()).hexdigest(),digest)
  glb=(batch/'utility_case.glb').read_bytes()
  self.assertEqual(struct.unpack('<4sII',glb[:12]),(b'glTF',2,len(glb)))
  with wave.open(str(batch/'test_transient_44100.wav')) as w:
   self.assertEqual(w.getframerate(),44100)
   self.assertAlmostEqual(w.getnframes()/w.getframerate(),.1,places=3)
  self.assertIn('MESH_COUNT=3',(batch/'godot.log').read_text())
  reg=json.loads((root/'research/toolchain-registry.json').read_text())
  plan=json.loads((root/'research/toolchain-training-plan.json').read_text())
  self.assertEqual(len(reg['tracks']),12)
  self.assertEqual(plan['requested_total_fine_tuning_optimizer_steps'],2100000)
  self.assertEqual(plan['requested_total_post_tuning_optimizer_steps'],60000)
 def test_skill_packages(self):
  import tempfile,zipfile
  from package_skills import package
  with tempfile.TemporaryDirectory() as d:
   made=package(d);self.assertGreaterEqual(len(made),4)
   for p in made:
    with zipfile.ZipFile(p) as z:
     self.assertIn(p.stem+'/SKILL.md',z.namelist())
     self.assertFalse([n for n in z.namelist() if '/agents/' in n])
 def test_canonical_exports(self):
  import tempfile,zipfile,package_skills as P
  with tempfile.TemporaryDirectory() as d:
   P.package(d)
   with zipfile.ZipFile(pathlib.Path(d)/'game-development-systems.skill') as archive:
    for src,dst in P.EXPORTS:
     self.assertFalse((root/dst).exists())
     self.assertEqual(archive.read(dst.removeprefix('skills/')),(root/src).read_bytes())
 def test_combined_package(self):
  import re,tempfile,zipfile,posixpath
  from package_skills import package_combined
  with tempfile.TemporaryDirectory() as d,zipfile.ZipFile(package_combined(d)) as z:
   names=set(z.namelist());self.assertEqual([n for n in names if n.endswith('SKILL.md')],['game-development-suite/SKILL.md'])
   self.assertEqual(len([n for n in names if n.endswith('GUIDE.md')]),len([x for x in (root/'skills').iterdir() if x.is_dir()]))
   for n in names:
    if n.endswith('GUIDE.md') or '/docs/' in n:
     for l in re.findall(r'\]\(([^)#:]+)\)',z.read(n).decode()):self.assertIn(posixpath.normpath(posixpath.join(posixpath.dirname(n),l)),names,n)
   for l in re.findall(r'`((?:modules|docs)/[^`]+\.md)`',z.read('game-development-suite/SKILL.md').decode()):self.assertIn('game-development-suite/'+l,names)
 def test_concepts(self):
  import concepts
  t,c,l=concepts.load();self.assertEqual(concepts.validate(t,c,l),[]);self.assertEqual((root/'docs/CONCEPTS.md').read_text(),concepts.render(t,c))
  for b,title in concepts.branches(t):self.assertTrue(any(k.startswith(b) for k in c),title)
 def test_live_paths_in_combined_skill(self):
  t=(root/'skills-combined/SKILL.md').read_text();self.assertIn('learned/latest',t)
  for f in ('docs/FULL_SKILL_TREE.md','docs/CONCEPTS.md','docs/SCIENTIFIC_EVIDENCE.md','docs/INTEGRATION_CONTRACT.md','lab/godot/rover.gd','lab/godot/assets/movement_model.json','lab/blender/build_assets.py'):self.assertTrue((root/f).is_file(),f)
  for n in ('game-development-systems','human-animation','multimodal-modeling','game-creation-toolchain'):self.assertTrue((root/'skills'/n/'SKILL.md').is_file())
 def test_concepts_reach_agents(self):
  import concepts
  t,c,l=concepts.load()
  for b,title in concepts.branches(t):self.assertIn('- [',concepts.brief(t,c,title.replace(' and ',' ')),title)
  a=(root/'AGENTS.md').read_text();self.assertIn('Concepts apply to every agent and sub-agent',a);self.assertIn('--brief',a)
  self.assertIn('--brief',(root/'.claude/agents/game-specialist.md').read_text())
  R=sorted((root/'agents/roles').glob('*.md'))
  self.assertEqual({p.stem for p in R},{'game-specialist','asset-toolchain','human-animation','qa-grader','retrain-curator','unreal-cpp-multiplayer'})
  for p in R:self.assertIn('--brief',p.read_text(),p.name)
 def test_neutral_identity(self):
  """Commits use the caller's name: environment, then Git settings, then a neutral default."""
  import os,unittest.mock as k
  sys.path.insert(0,str(root/'harness'));import sync
  with k.patch.object(os,'environ',dict(os.environ,AGENT_GIT_NAME='Ada',AGENT_GIT_EMAIL='ada@example.org')):self.assertEqual(sync.identity(),['-c','user.name=Ada','-c','user.email=ada@example.org'])
  E={x:v for x,v in os.environ.items() if not x.startswith('AGENT_GIT')}
  with k.patch.object(os,'environ',E),k.patch.object(sync,'g',lambda *a,ok=True:k.Mock(stdout='')):self.assertEqual(sync.identity(),['-c','user.name=GameDev-Agent','-c','user.email=agent@localhost'])
  with k.patch.object(os,'environ',dict(os.environ,AGENT_ROLE='game-specialist')),self.assertRaises(SystemExit):sync.main(['finish','x'])
 def test_write_limits(self):
  sys.path.insert(0,str(root/'harness'));import gate
  F=['exams/x.py','training/suite/tree.json','harness/playbook.json','docs/domains/vehicles.md','a/ledger.json']
  self.assertEqual(gate.boundary('asset-toolchain',F),['a/ledger.json','harness/playbook.json','training/suite/tree.json']);self.assertEqual(len(gate.boundary('qa-grader',F)),5);self.assertEqual(gate.boundary('retrain-curator',F),[]);self.assertTrue(gate.boundary('nobody',[]))
 def test_record_schemas(self):
  import json,audit_repository as A
  S=json.loads((root/'schemas/reference-record.schema.json').read_text());g=dict(id='a',url='https://x',title='t',type='paper',inspection='opened',training_rights='unverified',redistribution_rights='unverified')
  self.assertEqual(A.conform(g,S),[]);self.assertTrue(A.conform({**g,'type':'rumor'},S));self.assertTrue(A.conform({k:v for k,v in g.items() if k!='url'},S));self.assertTrue(A.conform({**g,'sha256':'zz'},S))
  S=json.loads((root/'schemas/asset-record.schema.json').read_text());self.assertTrue(A.conform({'id':''},S))
  f=root/'schemas/asset-records.json'
  try:
   for bad in ('{}','{"a":1}','[{"id":"x"}]'):f.write_text(bad);self.assertTrue(A.schemas(),bad)
  finally:f.unlink()
 def test_brief_walks_the_tree(self):
  """Parent and leaf with status, test and linked IDs; no sibling dump; everyday requests also find skills."""
  import concepts
  t,c,l=concepts.load();b=concepts.brief(t,c,'foot slide measurement')
  for w in ('3D Game Development\n','  Rigging and animation','parent rule:','- [verified] ','foot-slide-measurement)','Rule: ','Test: ','biped/feet_do_not_slide'):self.assertIn(w,b)
  self.assertEqual(b.count('- ['),1);b=concepts.brief(t,c,'vehicles');self.assertLessEqual(b.count('- ['),6);self.assertLess(len(b),4500);self.assertTrue(all('/vehicles' in x for x in b.splitlines() if '- [' in x))
  P={n['id']:n['parent'] for n in t['nodes']};ti={n['id']:n['title'] for n in t['nodes']}
  for q in ['vehicles',*ti.values()]: # the parent rule of every printed skill is there, once
   ids=concepts.find(t,c,q)[0];o=concepts.outline(t,c,ids)
   for p in {P[i] for i in ids}-set(ids):
    if p in c:self.assertEqual(sum(x.strip().startswith(ti[p]+' [') and 'parent rule: '+c[p]['concept'] in x for x in o)>=1,True,(q,p))
  self.assertIn('- [',concepts.brief(t,c,'the character slides when walking'));self.assertIn('No skill matches',concepts.brief(t,c,'zzqqxx'))
 def test_concept_drills(self):
  """Every drill must pass on fresh cases, show the wrong way failing, and point at a real skill."""
  import json,subprocess,sys
  r=subprocess.run([sys.executable,str(root/'tools/drill.py'),'--trials','25','--round','999983'],capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stdout);self.assertNotIn('NO SKILL',r.stdout)
  h=json.loads((root/'training/suite/drills.json').read_text());self.assertGreaterEqual(len(h['rounds']),10);self.assertTrue(all(v['pass'] for v in h['latest'].values()))
 def test_exams(self):
  """Every exam check maps to real skills, all planted faults were caught on the latest round, and proof needs a broken twin."""
  import json
  c=json.loads((root/'training/suite/concepts.json').read_text());m=json.loads((root/'exams/map.json').read_text());h=json.loads((root/'training/suite/exams.json').read_text());K=h['latest'];r=h['rounds'][-1]
  self.assertGreaterEqual(len(r['briefs']),8);self.assertEqual(r['faults'],r['caught'])
  for k,v in m.items():
   if k not in K:self.assertTrue(v.get('awaiting_round') and not v['proves'],k+' is in no recorded round') # a new check proves nothing until exams/run.py --record has run it
   else:self.assertTrue(not v['proves'] or K[k]['faults'],k+' has no broken twin')
   for s in v['proves']+v['partly_tests']:self.assertEqual(sum(i.endswith('/'+s) for i in c),1,s)
  for i,v in c.items():
   if v['status']=='verified' and v.get('check','').startswith('exams/ '):
    for k in v['exams']:self.assertEqual(K[k]['passed'],K[k]['briefs'],(i,k))
  import scope
  self.assertEqual((root/'docs/LEARNING_SCOPE.md').read_text(),scope.render())
 def test_every_new_skill_is_learned(self):
  """Any skill added after tree version 3 must have a concept and a testable scope."""
  import concepts,json
  t,c,l=concepts.load();old={n['id'] for n in json.loads((root/'training/suite/history/tree-v3.json').read_text())['nodes']}
  for n in t['nodes']:
   if n['id'] not in old:self.assertIn(n['id'],c);self.assertTrue(n.get('scope'),n['id'])
 def test_every_skill_has_a_concept(self):
  import concepts
  t,c,l=concepts.load();self.assertEqual([n['id'] for n in t['nodes'] if n['parent'] and (n['id'] not in c or not c[n['id']].get('test'))],[])
 def test_unfamiliar_work_is_recorded_before_it_changes(self):
  """An agent facing work no skill covers records a candidate first, without research, and never regresses verified work."""
  a=(root/'AGENTS.md').read_text(encoding='utf-8');r=(root/'agents/ROUTING.md').read_text(encoding='utf-8');b=(root/'docs/MASTER_BLUEPRINT.md').read_text(encoding='utf-8')
  for t in (a,r):self.assertIn('observed only',t);self.assertIn('NEW under <parent path>',t)
  self.assertIn('No recorded skill means record one first',a);self.assertIn('Never regress verified work',a);self.assertIn('never loosens or downgrades',b)
  for p in sorted((root/'agents/roles').glob('*.md')):
   t=p.read_text(encoding='utf-8');self.assertIn('NEW under <parent path>',t,p.name);self.assertIn('observed only',t,p.name)
  c=(root/'COMMANDS.md').read_text(encoding='utf-8');self.assertIn('no research is required',c);self.assertIn('GDK_INBOX.md',c)
  u=' '.join(__import__('json').loads((root/'harness/studio.json').read_text(encoding='utf-8'))['universal'])
  self.assertIn('record a new-skill candidate first',u);self.assertIn('observed only',u)
 def test_asset_source_catalog_covers_every_aspect(self):
  """docs/ASSET_SOURCES.md must give free-license sources for each game-dev asset type and be wired to agents."""
  import re
  t=(root/'docs/ASSET_SOURCES.md').read_text(encoding='utf-8')
  for lane in ('3D models','Textures','HDRIs','Animations','2D','UI','fonts','Audio','shaders'):self.assertIn(lane,t)
  for w in ('CC0','OFL','Mixed','Record it','One asset at a time','No generated art'):self.assertIn(w,t)
  links=re.findall(r'\]\((https?://[^)\s]+)\)',t);self.assertGreaterEqual(len(links),40)
  for url in links:self.assertRegex(url,r'^https?://[A-Za-z0-9._~:/?#@!$&\'()*+,;=%-]+$')
  for doc in ('docs/INDEX.md','AGENTS.md','local_pc/README.md'):
   self.assertIn('ASSET_SOURCES.md',(root/doc).read_text(encoding='utf-8'),doc)
 def test_new_domain_docs_are_wired_and_formatted(self):
  """Domain pages follow the house format, cite their category, and are reachable from the index."""
  import re
  idx=(root/'docs/INDEX.md').read_text(encoding='utf-8')
  for name,need in (('anti-clipping-pipeline.md',['Compatibility check','Additive setup','Pitfalls','Clothing','socket','IK','Collision','cloth','camera']),
                    ('suspense-pacing-engine.md',['Therefore','ticking clock','Subtext','Mystery','Suspense','Dread','TENSION_STATUS','FLAT_BEAT_FLAG','micro-conflict'])):
   t=(root/'docs/domains'/name).read_text(encoding='utf-8');low=t.casefold()
   for w in need:self.assertIn(w.casefold(),low,(name,w))
   for w in ('Look up first','Common failures','Checks','Workflow and links','Limits'):self.assertIn(w,t,name)
   self.assertIn(name,idx,'INDEX row missing for '+name)
   for link in re.findall(r'\]\(([^):#]+?\.md)\)',t):
    self.assertTrue((root/'docs/domains'/link).exists() or (root/'docs'/link).exists(),name+' -> '+link)
  self.assertTrue((root/'docs/ASSET_SOURCES.md').is_file())
if __name__=='__main__':unittest.main()
