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
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('output');[print(p) for p in package(a.parse_args().output)]
