"""Repository audit, skill packaging, concepts, drills, SSOT contract, datasets and command blueprint.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_repository():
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
      self.assertFalse(any(n.startswith(('training/','harness/datasets/','harness/experiments/','lab/batches/')) for n in K.files()));self.assertTrue(any(n.startswith('training/') for n in K.files(True)));self.assertEqual([n for n in K.files() if n.startswith('agents/')],['agents/specialists/ROLE_TEMPLATE.md','agents/specialists/technical-artist.md']);self.assertEqual(search('zzqqxx'),[])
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
      batch=root/'lab/batches/toolchain-0001'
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
      with k.patch.object(os,'environ',{x:v for x,v in os.environ.items() if x!='AGENT_ROLE'}),k.patch.object(sync,'g',side_effect=AssertionError('git ran without a role')),self.assertRaisesRegex(SystemExit,'set AGENT_ROLE'):sync.main(['finish','x'])
     def test_write_limits(self):
      sys.path.insert(0,str(root/'harness'));import gate
      F=['exams/x.py','training/suite/tree.json','harness/playbook.json','docs/domains/vehicles.md','a/ledger.json']
      self.assertEqual(gate.boundary('asset-toolchain',F),['a/ledger.json','harness/playbook.json','training/suite/tree.json']);self.assertEqual(len(gate.boundary('qa-grader',F)),5);self.assertEqual(gate.boundary('retrain-curator',F),[]);self.assertTrue(gate.boundary('nobody',[]))
     def test_record_schemas(self):
      import json,audit_repository as A
      S=json.loads((root/'harness/schemas/reference-record.schema.json').read_text());g=dict(id='a',url='https://x',title='t',type='paper',inspection='opened',training_rights='unverified',redistribution_rights='unverified')
      self.assertEqual(A.conform(g,S),[]);self.assertTrue(A.conform({**g,'type':'rumor'},S));self.assertTrue(A.conform({k:v for k,v in g.items() if k!='url'},S));self.assertTrue(A.conform({**g,'sha256':'zz'},S))
      S=json.loads((root/'harness/schemas/asset-record.schema.json').read_text());self.assertTrue(A.conform({'id':''},S))
      f=root/'harness/schemas/asset-records.json'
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
      a=(root/'AGENTS.md').read_text(encoding='utf-8');r=(root/'agents/ROUTING.md').read_text(encoding='utf-8');b=(root/'docs/STUDIO_CHARTER.md').read_text(encoding='utf-8')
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
    return {'RepositoryTests': RepositoryTests}

for _cls_name, _cls_obj in _section_repository().items():
    _export = {'RepositoryTests': 'RepositoryTests'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_ssot_deduplication():
    import contextlib
    import importlib.util
    import io
    import json
    import pathlib
    import sys
    import tempfile
    import unittest
    import zipfile

    ROOT = pathlib.Path(__file__).resolve().parents[1]
    for folder in ('tools', 'harness'):
        if str(ROOT / folder) not in sys.path:
            sys.path.insert(0, str(ROOT / folder))

    import package_skills as pkg
    import skill_gate
    import tool_registry


    class SingleSourceOfTruthTests(unittest.TestCase):
        def test_integration_contract_holds_canonical_coordinate_and_asset_tables(self):
            contract = (ROOT / 'docs/INTEGRATION_CONTRACT.md').read_text(encoding='utf-8')
            for token in (
                '## Coordinates, units and normal maps',
                '## Universal asset and data invariants',
                '| glTF 2.0 |',
                '| Godot 4 |',
                '| Unity |',
                '| Unreal Engine 5 |',
                '| Blender |',
                '| OpenUSD |',
                '| BVH |',
                'MikkTSpace',
                'ORM/ARM',
                '-1.0 dBTP',
            ):
                self.assertIn(token, contract)

            downstream = (
                'docs/GAME_CREATION_TOOLCHAIN.md',
                'docs/domains/character-pipeline.md',
                'docs/STUDIO_CHARTER.md',
                'docs/TECHNICAL_STANDARD.md',
                'skills/game-creation-toolchain/SKILL.md',
                'skills/game-development-systems/SKILL.md',
                'skills/human-animation/SKILL.md',
                'skills/multimodal-modeling/SKILL.md',
            )
            for rel in downstream:
                text = (ROOT / rel).read_text(encoding='utf-8')
                self.assertIn('INTEGRATION_CONTRACT.md', text, rel)
                self.assertNotIn('| Format or tool | Handedness |', text, rel)
                self.assertNotIn('| Space | Hand, up, forward, unit |', text, rel)

        def test_duplicate_skill_reference_jsons_removed_and_virtually_packaged(self):
            removed = (
                'skills/game-development-systems/references/category-registry.json',
                'skills/game-creation-toolchain/references/tool-registry.json',
                'skills/game-creation-toolchain/references/training-plan.json',
                'skills/multimodal-modeling/references/training-plan.json',
            )
            for rel in removed:
                self.assertFalse((ROOT / rel).exists(), rel)

            with tempfile.TemporaryDirectory() as tmp:
                out = pathlib.Path(tmp)
                pkg.package(out)
                combined = pkg.package_combined(out)

                with zipfile.ZipFile(out / 'game-development-systems.skill') as zf:
                    self.assertEqual(
                        zf.read('game-development-systems/references/category-registry.json'),
                        (ROOT / 'research/category-registry.json').read_bytes(),
                    )
                with zipfile.ZipFile(out / 'multimodal-modeling.skill') as zf:
                    self.assertEqual(
                        zf.read('multimodal-modeling/references/training-plan.json'),
                        (ROOT / 'research/multimodal-training-plan.json').read_bytes(),
                    )
                with zipfile.ZipFile(out / 'game-creation-toolchain.skill') as zf:
                    self.assertEqual(
                        zf.read('game-creation-toolchain/references/training-plan.json'),
                        (ROOT / 'research/toolchain-training-plan.json').read_bytes(),
                    )
                    merged_reg = json.loads(
                        zf.read('game-creation-toolchain/references/tool-registry.json').decode('utf-8')
                    )
                    self.assertEqual(merged_reg['canonical_toolbox'], 'harness/toolbox.json')
                    self.assertEqual(len(merged_reg['tracks']), 12)
                    self.assertEqual(merged_reg['verified_toolbox'], tool_registry.read())

                with zipfile.ZipFile(combined) as zf:
                    names = set(zf.namelist())
                    for expected in (
                        'game-development-suite/modules/game-development-systems/references/category-registry.json',
                        'game-development-suite/modules/game-creation-toolchain/references/tool-registry.json',
                        'game-development-suite/modules/game-creation-toolchain/references/training-plan.json',
                        'game-development-suite/modules/multimodal-modeling/references/training-plan.json',
                    ):
                        self.assertIn(expected, names)

        def test_gate_scripts_resolve_canonical_research_files_on_disk(self):
            for name, rel, loader in (
                ('wave_gate', 'skills/game-development-systems/scripts/wave_gate.py', 'load_registry'),
                ('reference_gate', 'skills/multimodal-modeling/scripts/reference_gate.py', 'load_plan'),
            ):
                spec = importlib.util.spec_from_file_location(name, ROOT / rel)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                data = getattr(mod, loader)()
                self.assertIsInstance(data, dict)
                self.assertTrue(data)

        def test_unified_toolbox_covers_headless_engines_interchange_shaders_and_audio(self):
            rows = tool_registry.read()
            ids = {item['id'] for item in rows}
            for required in (
                'Godot',
                'UnrealEditorCmd',
                'Blender',
                'gltf-validator',
                'gltf-transform',
                'usdchecker',
                'assimp',
                'glslangValidator',
                'spirv-val',
                'dxc',
                'naga',
                'RenderDoc',
                'FFmpeg',
                'ffprobe',
                'SoX',
                'FluidSynth',
                'PureData',
                'Inkpot',
                'Mutable',
                'MetaHumanCharacter',
                'MPFB2',
            ):
                self.assertIn(required, ids)
            tracks = {
                x['id']
                for x in json.loads((ROOT / 'research/toolchain-registry.json').read_text(encoding='utf-8'))['tracks']
            }
            for item in rows:
                if 'track' in item:
                    self.assertIn(item['track'], tracks, item['id'])

        def test_merged_standard_rows_eliminate_overlap_and_preserve_audit_compatibility(self):
            std = skill_gate.standard()
            for retired, target in skill_gate.MERGED.items():
                self.assertNotIn(retired, std)
                self.assertIn(target, std)

            # Ensure merged leaf skills now have exactly one standard row each
            by_skill = {}
            for key, item in std.items():
                if 'skill' in item:
                    by_skill.setdefault(item['skill'], []).append(key)
            for unique_leaf in (
                'worlds-and-level-development/environments-architecture-terrain/every-part-reaches-the-ground',
                'rigging-and-animation/fictional-game-combat-animation/attack-and-ability-cohesion',
                'audio-and-music/sound-modeling/each-character-has-its-own-sound',
                'production-and-design/production-management/milestone-gates',
            ):
                self.assertEqual(len(by_skill[unique_leaf]), 1, (unique_leaf, by_skill[unique_leaf]))

            # Legacy AUDIT.json verdicts using retired IDs resolve cleanly to their merged targets
            _, known = skill_gate.skills()
            known.update(std)
            verdict = dict(
                verdict='pass',
                why='verified across moving camera frames',
                check='scrub clip and trace contact chain',
                checked_by='qa-grader',
            )
            legacy_audit = dict(
                made_by='builder',
                verdicts={retired: verdict for retired in skill_gate.MERGED},
            )
            judged = skill_gate.judge(legacy_audit, known, only=list(skill_gate.MERGED.keys()))
            self.assertEqual(set(judged.keys()), set(skill_gate.MERGED.values()))
            self.assertTrue(all(state == 'pass' for state, _ in judged.values()))

            with tempfile.TemporaryDirectory() as tmp:
                audit_file = pathlib.Path(tmp) / 'legacy_audit.json'
                audit_file.write_text(json.dumps(legacy_audit), encoding='utf-8')
                with contextlib.redirect_stdout(io.StringIO()) as buf:
                    code = skill_gate.main(['check', str(audit_file), '--only', 'standard/P06'])
                self.assertEqual(code, 0, buf.getvalue())

        def test_phase4_aaa_pipelines_and_task_scoped_tool_recommendations(self):
            import subprocess
            import sys
            rows = tool_registry.read()
            self.assertGreaterEqual(len(rows), 85)
            ids = {item['id'] for item in rows}
            for expected in (
                'GameplayAbilities', 'StateTree', 'SmartObjects', 'Mover', 'CommonUI', 'EnhancedInput',
                'PCG', 'GeometryScripting', 'AudioModulation', 'MassGameplay', 'Gauntlet', 'UnrealInsights',
                'GASP', 'LyraStarterGame', 'ElectricDreamsEnv', 'CropoutSample', 'QuixelMegascans',
                'Terrain3D', 'LimboAI', 'PhantomCamera', 'GdUnit4', 'GUT', 'FuncGodot', 'Dialogic2',
                'GodotDialogueManager', 'ProtonScatter', 'CyclopsLevelBuilder', 'GodotSteam',
                'Ucupaint', 'TexTools', 'TrenchBroom', 'LDtk', 'Tiled', 'YarnSpinner', 'Inklecate',
                'ArticyDraftXFree', 'xNormal', 'Blockbench', 'SteamAudio', 'SurgeXT',
                'CompressonatorCLI', 'gltfpack', 'PIX', 'PerforceP4', 'Diversion',
                'FMODStudio', 'WwiseCLI', 'CascadeurFree', 'GaeaCommunity',
            ):
                self.assertIn(expected, ids)

            by_id = {item['id']: item for item in rows}
            for item in rows:
                self.assertTrue(item.get('install_hint', '').strip(), item['id'])
                self.assertTrue(item.get('license', '').strip(), item['id'])

            self.assertEqual(by_id['QuixelMegascans']['license'], 'Fab-Standard')
            self.assertIn('AI training', by_id['QuixelMegascans']['when_to_use'])
            self.assertIn('NonCommercial', by_id['CascadeurFree']['license'])
            self.assertIn('NonCommercial', by_id['GaeaCommunity']['license'])

            pipeline_doc = (ROOT / 'docs/AAA_DISCIPLINE_PIPELINES.md').read_text(encoding='utf-8')
            for expected in ('QuixelMegascans', 'Terrain3D', 'LimboAI', 'GameplayAbilities', 'StateTree', 'TrenchBroom', 'Ucupaint', 'SteamAudio', 'UnrealInsights', 'gltfpack'):
                self.assertIn(expected, pipeline_doc)

            rec_godot = tool_registry.recommend('open world terrain foliage npc behavior tree', engine='godot', limit=6)
            rec_ids = {r['id'] for r in rec_godot}
            self.assertTrue({'Terrain3D', 'LimboAI'} <= rec_ids, rec_ids)
            self.assertTrue(all('install_hint' in r and isinstance(r['installed'], bool) for r in rec_godot))

            proc = subprocess.run(
                [sys.executable, '-B', str(ROOT / 'harness/doctor.py'), '--recommend', 'godot terrain behavior tree', '--json'],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding='utf-8',
                check=True,
            )
            payload = json.loads(proc.stdout)
            self.assertTrue(payload['ok'])
            self.assertFalse(payload['auto_install'])
            self.assertEqual(payload['engine'], 'godot')
            combined_ids = {r['id'] for r in payload['ready'] + payload['recommended_optional']}
            self.assertIn('Terrain3D', combined_ids)
    return {'SingleSourceOfTruthTests': SingleSourceOfTruthTests}

for _cls_name, _cls_obj in _section_ssot_deduplication().items():
    _export = {'SingleSourceOfTruthTests': 'SingleSourceOfTruthTests'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_blueprint():
    """Exercise the documented attachment command in a disposable game."""
    import os
    from pathlib import Path
    import re
    import runpy
    import shlex
    import subprocess
    import sys
    import tempfile
    import unittest
    from unittest.mock import patch

    from harness import studio


    class Commands(unittest.TestCase):
        def test_examples(self):
            doc = ''.join((studio.ROOT/'docs'/n).read_text(encoding='utf8') for n in ('OLD_GAME_LINK.md','MAINTENANCE.md'))
            with tempfile.TemporaryDirectory() as tmp:
                game = Path(tmp)/'game with spaces'
                subprocess.run(['git','init','-q',game],check=True)
                with patch.multiple(studio,REGISTRY=Path(tmp)/'registry.json',QUEUE=Path(tmp)/'queue.md'), \
                        patch.dict(os.environ,AGENT_ROLE='retrain-curator'):
                    for script in ('attach_game.py','harvest_lessons.py'):
                        line = re.search(r'^python '+re.escape(script)+r'\b.*$',doc,re.M)[0]
                        argv = shlex.split(line)[1:]
                        argv = [str(game) if arg=='$Game' else arg for arg in argv]
                        with patch.object(sys,'argv',argv):
                            runpy.run_path(str(studio.ROOT/script),run_name='__main__')
                    self.assertTrue(studio.inbox_private(game))
                    self.assertTrue(studio.QUEUE.is_file())

        def test_sync_usage(self):
            proc = subprocess.run([sys.executable,studio.H/'sync.py'],capture_output=True,text=True)
            self.assertNotEqual(proc.returncode,0)
            self.assertIn('usage:',proc.stderr)
            self.assertNotIn('Traceback',proc.stderr)
    return {'Commands': Commands}

for _cls_name, _cls_obj in _section_blueprint().items():
    _export = {'Commands': 'Commands'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_datasets():
    import hashlib,json,pathlib,shutil,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'harness/datasets')]
    import build,extract
    class Datasets(unittest.TestCase):
     def test_rules_hold(self):self.assertEqual(build.check(),[])
     def test_finder_was_trained_on_this_data(self):
      r=json.loads((root/'harness/reference_finder.json').read_text());ids=sorted(x['id'] for v in build.load().values() for x in v if x['kind']!='fact')
      self.assertEqual(r['data'],hashlib.sha256(''.join(ids).encode()).hexdigest()[:16],'retrain: python3 harness/learn_reference.py --write');self.assertLess(r['wrong_answers_control']['top8'],.02)
      if r['adopted']:self.assertLess(r['p'],.01);self.assertEqual(r['branches_worse'],[]);self.assertGreater(r['learned']['top8'],r['plain_search']['top8'])
     def test_no_class_or_page_on_two_sides(self):
      D={}
      for v in build.load().values():
       for x in v:
        if x['kind']=='lookup' and '.' in x['answer']:D.setdefault((x['source'],x['answer'].rsplit('.',1)[0]),set()).add(build.split(x))
      self.assertTrue(all(len(s)==1 for s in D.values()))
     def test_benchmark_stays_sealed(self):
      b=json.loads((root/'harness/benchmarks.json').read_text());src=json.loads((root/'harness/datasets/sources.json').read_text());self.assertFalse({x['repo'] for x in b}&{v['repo'] for v in src.values()})
     def test_growth_is_enforced(self):
      old=(build.I,build.G,extract.pool)
      with tempfile.TemporaryDirectory() as d:
       d=pathlib.Path(d);shutil.copytree(build.I,d/'items');shutil.copy(build.G,d/'growth.json');n=sum(len(v) for v in build.load().values())
       try:
        build.I,build.G=d/'items',d/'growth.json';fake=lambda k:[dict(branch=b,kind='section',q=f'A made up test sentence number {i} for {b}',answer=f'{b} {i}',text='',source='godot',path='test',id=f'test-{b}-{i}') for b in extract.B.values() for i in range(k)]
        extract.pool=lambda S:fake(40);build.grow('x',2.);self.assertGreaterEqual(json.loads(build.G.read_text())[-1]['percent'],2.);self.assertEqual(build.check(),[])
        extract.pool=lambda S:[] # nothing new left
        with self.assertRaises(SystemExit):build.grow('x',2.)
        g=json.loads(build.G.read_text());g[-1]['percent']=1.9;build.G.write_text(json.dumps(g));self.assertTrue(any('grew only' in e for e in build.check()))
       finally:build.I,build.G,extract.pool=old
     def test_extractor_hides_the_answer(self):
      x=extract.make('godot','phys','Area3D.gravity','Area3D.gravity sets how strongly bodies are pulled while they are inside the region.','p');self.assertNotIn('gravity',x['q'].split('sets')[0]);self.assertIsNone(extract.make('godot','phys','A.b','Too short.','p'))
    return {'Datasets': Datasets}

for _cls_name, _cls_obj in _section_datasets().items():
    _export = {'Datasets': 'Datasets'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
