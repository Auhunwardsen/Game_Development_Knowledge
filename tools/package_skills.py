"""Package each skill folder as NAME.skill (zip). Omits host-specific agents/ metadata."""
import argparse,pathlib,re,zipfile
R=pathlib.Path(__file__).resolve().parent.parent
def package(out):
 out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True);made=[]
 for d in sorted((R/'skills').iterdir()):
  if not (d/'SKILL.md').is_file():continue
  text=(d/'SKILL.md').read_text()
  if not re.match(r'---\nname: '+re.escape(d.name)+r'\ndescription: .+\n---\n',text):raise ValueError('bad frontmatter: '+d.name)
  for link in re.findall(r'\]\(((?:references|scripts|assets)/[^)]+)\)',text):
   if not (d/link).is_file():raise ValueError('broken link in '+d.name+': '+link)
  dest=out/(d.name+'.skill')
  with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
   for f in sorted(d.rglob('*')):
    r=f.relative_to(d)
    if f.is_file() and r.parts[0]!='agents' and '__pycache__' not in r.parts:z.write(f,pathlib.Path(d.name)/r)
  made.append(dest)
 return made
def package_combined(out):
 """One installable skill holding every module. Module SKILL.md files become GUIDE.md so only one SKILL.md exists."""
 out=pathlib.Path(out).resolve();out.mkdir(parents=True,exist_ok=True);n='game-development-suite';dest=out/(n+'.skill')
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
  z.write(R/'skills-combined/SKILL.md',n+'/SKILL.md')
  for d in sorted((R/'skills').iterdir()):
   for f in sorted(d.rglob('*')):
    r=f.relative_to(d)
    if not f.is_file() or r.parts[0]=='agents' or '__pycache__' in r.parts:continue
    z.write(f,pathlib.Path(n)/'modules'/d.name/('GUIDE.md' if str(r)=='SKILL.md' else r))
  z.write(R/'docs/INTEGRATION_CONTRACT.md',n+'/docs/INTEGRATION_CONTRACT.md')
  z.write(R/'docs/SCIENTIFIC_EVIDENCE.md',n+'/docs/SCIENTIFIC_EVIDENCE.md')
  z.write(R/'docs/CONCEPTS.md',n+'/docs/CONCEPTS.md')
  z.write(R/'docs/FULL_SKILL_TREE.md',n+'/docs/FULL_SKILL_TREE.md')
  for f in sorted((R/'exams').iterdir()):
   if f.is_file():z.write(f,n+'/exams/'+f.name)
  z.write(R/'docs/LEARNING_SCOPE.md',n+'/docs/LEARNING_SCOPE.md')
  for f in ('godot/rover.gd','godot/net_door.gd','godot/remote_predictor.gd','godot/lab.gd','godot/gated_predictor.gd','godot/assets/movement_model.json','godot/assets/movement_gate.json','tool_checks.py','app_checks.py','blender/build_assets.py'):z.write(R/'lab'/f,n+'/examples/'+f.split('/')[-1])
  for f in sorted((R/'docs/domains').glob('*.md')):
   z.writestr(n+'/docs/domains/'+f.name,re.sub(r'\[([^\]]+)\]\(\.\./\.\./[^)]+\)',r'\1 (in the repository)',f.read_text()))
 return dest
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('output');o=a.parse_args().output;[print(p) for p in package(o)+[package_combined(o)]]
