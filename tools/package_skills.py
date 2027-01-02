"""Package each skill folder as NAME.skill (zip). Omits host-specific agents/ metadata.
Usage: package_skills.py OUTPUT_DIR | package_skills.py --sync     --sync rewrites docs/FULL_SKILL_TREE.md, all or nothing"""
import argparse,json,os,pathlib,re,sys,zipfile
R=pathlib.Path(__file__).resolve().parent.parent
def tree_page(t):
 """docs/FULL_SKILL_TREE.md, drawn from tree.json."""
 kids={}
 for n in t['nodes']:kids.setdefault(n['parent'],[]).append(n)
 L=[f"# Version {t['version']} skill tree",'',f"{len(t['nodes'])-1} skills in {len(kids[t['root']])} tree branches. Made from training/suite/tree.json by `tools/package_skills.py --sync`; do not edit by hand. A skill here is a goal with a test, not a claim of mastery. See training/suite/README.md for gates and docs/LEARNING_SCOPE.md for how deeply each branch is tested.",'']
 def walk(k,d):
  for n in kids.get(k,[]):L.append('  '*d+f"- {n['title']} (`{n['id']}`)");walk(n['id'],d+1)
 walk(t['root'],0);return '\n'.join(L)+'\n'
def sync():
 """Check the tree first, write every target to a temporary file, then swap them in, so a failure leaves nothing half done."""
 sys.path.insert(0,str(R/'training/suite'));import suite_gate
 t=json.loads((R/'training/suite/tree.json').read_text(encoding='utf-8'));suite_gate.validate_tree(t);W={};W[R/'docs/FULL_SKILL_TREE.md']=tree_page(t).encode('utf-8');T=[]
 try:
  for p,b in W.items():
   if p.exists() and p.read_bytes()==b:continue
   q=p.with_name(p.name+'.new');T.append((q,p));q.write_bytes(b)
  old={p:p.read_bytes() if p.exists() else None for _,p in T}
  try:
   for q,p in T:os.replace(q,p)
  except OSError: # put back whatever was already swapped
   for p,b in old.items():p.write_bytes(b) if b is not None else p.unlink(missing_ok=True)
   raise
 finally:
  for q,_ in T:q.unlink(missing_ok=True)
 return [str(p.relative_to(R)) for _,p in T]
EXPORTS=(
 ('training/suite/tree.json','skills/game-development-systems/references/full-skill-tree.json'),
 ('training/suite/README.md','skills/game-development-systems/references/full-training-suite.md'),
 ('training/suite/suite_gate.py','skills/game-development-systems/scripts/suite_gate.py'),
 ('research/category-registry.json','skills/game-development-systems/references/category-registry.json'),
)
def virtual_skill_exports():
 if str(R/'harness') not in sys.path:sys.path.insert(0,str(R/'harness'))
 import tool_registry
 return {
  ('game-creation-toolchain','references/training-plan.json'):(R/'research/toolchain-training-plan.json').read_bytes(),
  ('game-creation-toolchain','references/tool-registry.json'):tool_registry.export_toolchain_registry(R/'research/toolchain-registry.json'),
  ('multimodal-modeling','references/training-plan.json'):(R/'research/multimodal-training-plan.json').read_bytes(),
 }
def write_exports(z,prefix):
 for src,dst in EXPORTS:
  z.write(R/src,prefix+dst.removeprefix('skills/'))

def package(out):
 out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True);made=[]
 vexports=virtual_skill_exports()
 exported={dst.removeprefix('skills/') for _,dst in EXPORTS}|{f'{sk}/{rel}' for sk,rel in vexports}
 for d in sorted((R/'skills').iterdir()):
  if not (d/'SKILL.md').is_file():continue
  text=(d/'SKILL.md').read_text(encoding='utf-8')
  if not re.match(r'---\nname: '+re.escape(d.name)+r'\ndescription: .+\n---\n',text):raise ValueError('bad frontmatter: '+d.name)
  for link in re.findall(r'\]\(((?:references|scripts|assets)/[^)]+)\)',text):
   if not (d/link).is_file() and f'{d.name}/{link}' not in exported:raise ValueError('broken link in '+d.name+': '+link)
  dest=out/(d.name+'.skill')
  with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
   if d.name=="game-development-systems":write_exports(z,"")
   for (sk,rel),payload in sorted(vexports.items()):
    if sk==d.name:z.writestr(f'{d.name}/{rel}',payload)
   for f in sorted(d.rglob('*')):
    r=f.relative_to(d)
    if f.is_file() and r.parts[0]!='agents' and '__pycache__' not in r.parts:z.write(f,pathlib.Path(d.name)/r)
  made.append(dest)
 return made
def package_combined(out):
 """One installable skill holding every module. Module SKILL.md files become GUIDE.md so only one SKILL.md exists."""
 out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True);n='game-development-suite';dest=out/(n+'.skill')
 vexports=virtual_skill_exports()
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
  write_exports(z,n+'/modules/')
  for (sk,rel),payload in sorted(vexports.items()):
   z.writestr(f'{n}/modules/{sk}/{rel}',payload)
  z.write(R/'skills-combined/SKILL.md',n+'/SKILL.md')
  for d in sorted((R/'skills').iterdir()):
   for f in sorted(d.rglob('*')):
    r=f.relative_to(d)
    if not f.is_file() or r.parts[0]=='agents' or '__pycache__' in r.parts:continue
    z.write(f,pathlib.Path(n)/'modules'/d.name/('GUIDE.md' if str(r)=='SKILL.md' else r))
  for f in (R/'agents/ROUTING.md',*sorted((R/'agents/roles').glob('*.md'))):z.writestr(n+'/'+f.relative_to(R).as_posix(),re.sub(r'\[([^\]]+)\]\((?:\.\./)+AGENTS\.md\)',r'\1 (in the repository)',f.read_text(encoding='utf-8')))
  for file in ('agents/DEPARTMENTS.md','agents/specialists/technical-artist.md','docs/ATTACK_COHESION.md','docs/SAVED_WORKFLOWS.md','docs/METAHUMAN_AND_DIGITAL_HUMANS.md','docs/AAA_DISCIPLINE_PIPELINES.md'):
   z.write(R/file,n+'/'+file)
  z.write(R/'docs/INTEGRATION_CONTRACT.md',n+'/docs/INTEGRATION_CONTRACT.md')
  z.write(R/'docs/SCIENTIFIC_EVIDENCE.md',n+'/docs/SCIENTIFIC_EVIDENCE.md')
  z.write(R/'docs/CONCEPTS.md',n+'/docs/CONCEPTS.md')
  z.write(R/'docs/FULL_SKILL_TREE.md',n+'/docs/FULL_SKILL_TREE.md')
  for f in sorted((R/'exams').iterdir()):
   if f.is_file():z.write(f,n+'/exams/'+f.name)
  z.write(R/'docs/LEARNING_SCOPE.md',n+'/docs/LEARNING_SCOPE.md')
  for f in ('godot/rover.gd','godot/net_door.gd','godot/remote_predictor.gd','godot/lab.gd','godot/gated_predictor.gd','godot/assets/movement_model.json','godot/assets/movement_gate.json','tool_checks.py','app_checks.py','blender/build_assets.py'):z.write(R/'lab'/f,n+'/examples/'+f.split('/')[-1])
  for f in sorted((R/'docs/domains').glob('*.md')):
   z.writestr(n+'/docs/domains/'+f.name,re.sub(r'\[([^\]]+)\]\(\.\./\.\./[^)]+\)',r'\1 (in the repository)',f.read_text(encoding='utf-8')))
 return dest
if __name__=='__main__':
 if sys.argv[1:]==['--sync']:print('updated:',', '.join(sync()) or 'nothing, all in step');raise SystemExit
 a=argparse.ArgumentParser();a.add_argument('output');o=a.parse_args().output;[print(p) for p in package(o)+[package_combined(o)]]
