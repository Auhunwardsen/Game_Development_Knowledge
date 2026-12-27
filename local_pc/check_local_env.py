#!/usr/bin/env python3
"""Which free game tools does this computer have? Read-only: it installs nothing and never opens a program window.
Usage: check_local_env.py [--profile minimal|3d-fps|3d-rpg|2d-pixel|narrative|all] [--json]
minimal: 1 engine, Blender, Krita or GIMP, Audacity, FFmpeg, SoX, uv, Python 3.10+, Node.js 20+, Git, Git LFS, Git Bash or WSL. The others add optional tools.
A tool in an unusual folder: set GODOT_PATH, UNITY_PATH, UNREAL_PATH, BLENDER_PATH, KRITA_PATH and so on to its program file.
Only git, node, uv, ffmpeg, sox, ktx and toktx are asked for their version; everything else is looked up by path. It also names engines and Blender windows that are open now, because checks refuse to start next to them (exams/app_guard.py). Exit: 0 complete, 1 something required is missing."""
import argparse,json,os,pathlib,re,subprocess,sys
PF,X86,LOCAL,WG='{ProgramFiles}/','{ProgramFiles(x86)}/','{LOCALAPPDATA}/','{LOCALAPPDATA}/Microsoft/WinGet/'
def T(name,exe,page,paths=(),winget='',ask=None,least=0,note=''):return dict(name=name,exe=exe.split(),page=page,paths=paths,winget=winget,ask=ask,least=least,note=note)
TOOLS={
 'godot':T('Godot','godot godot4','https://godotengine.org/download',(WG+'Packages/GodotEngine*/Godot*.exe',WG+'Packages/GodotEngine*/*/Godot*.exe',PF+'Godot*/Godot*.exe',X86+'Steam/steamapps/common/Godot Engine/godot*.exe'),'GodotEngine.GodotEngine'),
 'unity':T('Unity','unity-editor','https://unity.com/download',(PF+'Unity/Hub/Editor/*/Editor/Unity.exe',PF+'Unity*/Editor/Unity.exe','{HOME}/Unity/Hub/Editor/*/Editor/Unity'),'Unity.UnityHub',note='installs Unity Hub; add an editor there'),
 'unreal':T('Unreal','UnrealEditor','https://www.unrealengine.com/download',(PF+'Epic Games/UE_*/Engine/Binaries/Win64/UnrealEditor.exe',),'EpicGames.EpicGamesLauncher',note='installs the Epic launcher; add Unreal 5.9 there'),
 'blender':T('Blender','blender','https://www.blender.org/download/',(PF+'Blender Foundation/Blender*/blender.exe',X86+'Steam/steamapps/common/Blender/blender.exe'),'BlenderFoundation.Blender'),
 'krita':T('Krita','krita','https://krita.org/en/download/',(PF+'Krita*/bin/krita.exe',),'KDE.Krita'),
 'gimp':T('GIMP','gimp gimp-3 gimp-3.0','https://www.gimp.org/downloads/',(PF+'GIMP*/bin/gimp*.exe',LOCAL+'Programs/GIMP*/bin/gimp*.exe'),'GIMP.GIMP'),
 'audacity':T('Audacity','audacity','https://www.audacityteam.org/download/',(PF+'Audacity/Audacity.exe',),'Audacity.Audacity'),
 'ffmpeg':T('FFmpeg','ffmpeg','https://ffmpeg.org/download.html',(WG+'Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe',),'Gyan.FFmpeg',['-version']),
 'sox':T('SoX','sox','https://sourceforge.net/projects/sox/',(X86+'sox*/sox.exe',PF+'sox*/sox.exe',WG+'Packages/ChrisBagwell.SoX*/*/sox.exe'),'ChrisBagwell.SoX',['--version']),
 'uv':T('uv and uvx','uv','https://docs.astral.sh/uv/getting-started/installation/',(WG+'Packages/astral-sh.uv*/uv.exe','{HOME}/.local/bin/uv.exe'),'astral-sh.uv',['--version']),
 'python':T('Python 3.10+','python','https://www.python.org/downloads/',winget='Python.Python.3.13',least=(3,10)),
 'node':T('Node.js 20+ and npx','node','https://nodejs.org/en/download',(PF+'nodejs/node.exe',),'OpenJS.NodeJS.LTS',['--version'],20),
 'git':T('Git','git','https://git-scm.com/downloads',(PF+'Git/cmd/git.exe',LOCAL+'Programs/Git/cmd/git.exe'),'Git.Git',['--version']),
 'git-lfs':T('Git LFS','git-lfs','https://git-lfs.com/',winget='GitHub.GitLFS',ask=['lfs','version'],note='then run once: git lfs install'),
 'bash':T('Git Bash or WSL','bash','https://git-scm.com/downloads',(PF+'Git/bin/bash.exe',LOCAL+'Programs/Git/bin/bash.exe',LOCAL+'Packages/*/LocalState/ext4.vhdx',LOCAL+'wsl/*/ext4.vhdx'),'Git.Git',note='comes with Git for Windows'),
 'aseprite':T('Aseprite','aseprite','https://www.aseprite.org/',(PF+'Aseprite/Aseprite.exe',X86+'Steam/steamapps/common/Aseprite/Aseprite.exe'),note='paid; LibreSprite is free'),
 'libresprite':T('LibreSprite','libresprite','https://libresprite.github.io/',(PF+'LibreSprite*/libresprite.exe',)),
 'material-maker':T('Material Maker','material_maker material-maker','https://www.materialmaker.org/',(WG+'Packages/RodZill4.MaterialMaker*/*/material_maker.exe',WG+'Packages/RodZill4.MaterialMaker*/material_maker.exe'),'RodZill4.MaterialMaker'),
 'inkscape':T('Inkscape','inkscape','https://inkscape.org/release/',(PF+'Inkscape/bin/inkscape.exe',),'Inkscape.Inkscape'),
 'fmod':T('FMOD Studio','fmodstudio','https://www.fmod.com/download',(PF+'FMOD SoundSystem/FMOD Studio*/FMOD Studio.exe',),note='read its license terms first'),
 'wwise':T('Wwise','Wwise','https://www.audiokinetic.com/en/download/',(PF+'Audiokinetic/Wwise*/Authoring/x64/Release/bin/Wwise.exe',X86+'Audiokinetic/Wwise*/Authoring/x64/Release/bin/Wwise.exe'),note='read its license terms first'),
 'inky':T('Inky','inky','https://github.com/inkle/inky/releases',(LOCAL+'Programs/Inky*/Inky.exe',PF+'Inky*/Inky.exe')),
 'renderdoc':T('RenderDoc','qrenderdoc','https://renderdoc.org/',(PF+'RenderDoc/qrenderdoc.exe',),'BaldurKarlsson.RenderDoc'),
 'renderdoccmd':T('renderdoccmd (RenderDoc command line)','renderdoccmd','https://renderdoc.org/',(PF+'RenderDoc/renderdoccmd.exe',),'BaldurKarlsson.RenderDoc',note='comes with RenderDoc'),
 'gltfpack':T('gltfpack','gltfpack','https://github.com/zeux/meshoptimizer/releases',note='unpack it and add its folder to PATH'), # its documentation names no version option, so it is only looked up
 'ktx':T('ktx (KTX-Software)','ktx','https://github.com/KhronosGroup/KTX-Software/releases',(PF+'KTX-Software*/bin/ktx.exe',),ask=['--version']),
 'toktx':T('toktx (KTX-Software)','toktx','https://github.com/KhronosGroup/KTX-Software/releases',(PF+'KTX-Software*/bin/toktx.exe',),ask=['--version'],note='the older tool; later releases drop it for ktx'),
 'gltf-validator':T('glTF Validator','gltf_validator gltf-validator','https://github.com/KhronosGroup/glTF-Validator/releases',note='unpack it and add its folder to PATH')}
CONFIRMED={'astral-sh.uv'} # its maker documents this ID; the others were only seen in catalogs of other people
CORE=['godot|unity|unreal','blender','krita|gimp','audacity','ffmpeg','sox','uv','python','node','git','git-lfs','bash'] # a|b: one of them is enough
EXTRA={'minimal':[],'3d-fps':['material-maker','renderdoc','renderdoccmd','gltf-validator','gltfpack','ktx|toktx','fmod|wwise'],'3d-rpg':['material-maker','inkscape','gltf-validator','gltfpack','ktx|toktx','inky','fmod|wwise'],'2d-pixel':['aseprite|libresprite','inkscape'],'narrative':['inky','inkscape','fmod|wwise'],
 'all':['aseprite|libresprite','material-maker','inkscape','fmod|wwise','inky','renderdoc','renderdoccmd','gltf-validator','gltfpack','ktx|toktx']}
class Look:
 """Finds programs by path. env and windows can be replaced, so tests can imitate another computer."""
 def __init__(s,env=None,windows=None,version=None):s.env=dict(os.environ if env is None else env);s.env.setdefault('HOME',s.env.get('USERPROFILE',''));s.win=os.name=='nt' if windows is None else windows;s.version=tuple(version or sys.version_info[:3])
 def on_path(s,names):
  for d in s.env.get('PATH','').split(os.pathsep):
   d=d.strip('"');low=d.lower().replace('\\','/')
   if not os.path.isabs(d) or s.win and '/windowsapps' in low:continue # only store aliases there, not programs
   for n in names:
    if s.win and n=='bash' and '/system32' in low:continue # that one starts WSL
    for x in ('.exe','.cmd','.bat') if s.win else ('',):
     p=pathlib.Path(d,n+x)
     try:
      if p.is_file() and (s.win or os.access(p,os.X_OK)):return p
     except OSError:pass
 def find(s,i):
  t=TOOLS[i];o=s.env.get(re.sub(r'\W','_',i).upper()+'_PATH')
  if o and pathlib.Path(o).is_file():return pathlib.Path(o)
  p=s.on_path(t['exe'])
  if p:return p
  for g in t['paths']:
   k,rest=re.match(r'\{(.+?)\}/(.+)',g).groups();base=s.env.get(k) or (s.win and s.env.get(k.upper())) # Windows Python stores ProgramFiles as PROGRAMFILES
   if base and os.path.isabs(base):
    try:f=sorted(q for q in pathlib.Path(base).glob(rest) if q.is_file())
    except OSError:f=[]
    if f:return f[-1]
 def ask(s,p,args):
  """The version a command line program prints, or None. Never used for programs with a window."""
  if s.win and p.suffix.lower()!='.exe':return None
  try:r=subprocess.run([str(p),*args],stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  except (OSError,subprocess.SubprocessError):return None
  m=re.search(r'\d+(\.\d+)+',r.stdout+r.stderr) if r.returncode==0 else None;return m and m[0]
 def running(s):
  """Unreal, Blender, Godot and Unity windows that are open; None when that cannot be told. Starts and closes nothing."""
  sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'exams'))
  try:import app_guard;return sorted({n for _,n,_ in app_guard.running()})
  except (ImportError,RuntimeError):return None
  finally:sys.path.pop(0)
 def tool(s,i):
  t=TOOLS[i];r=dict(id=i,name=t['name'],installed=False,version=None,path=None,note='')
  if i=='python':r.update(version='.'.join(map(str,s.version)),path=sys.executable,installed=s.version[:2]>=t['least']);r['note']='' if r['installed'] else 'too old';return r
  p=s.find('git' if i=='git-lfs' else i)
  if not p:return r
  r['path']=str(p)
  if t['ask'] and i not in ('godot','unity','unreal','blender'): # these are never started, not even for their version
   v=r['version']=s.ask(p,t['ask'])
   if not v:r['note']='Git is there, LFS is not' if i=='git-lfs' else 'found, but it gave no version';return r
   if t['least'] and int(v.split('.')[0])<t['least']:r['note']='too old';return r
   mate={'uv':'uvx','node':'npx'}.get(i)
   if mate and not s.on_path([mate]) and not any((p.parent/(mate+x)).is_file() for x in ('','.exe','.cmd')):r['note']=mate+' is missing';return r
  r['installed']=True;return r
def install(i,windows):
 """What to type or open. winget show comes first, so the publisher can be checked."""
 t=TOOLS[i];o=[]
 if windows and t['winget']:
  w=t['winget'];o=[f'winget show --id {w} -e',f'winget install --id {w} -e']
 return dict(id=i,name=t['name'],commands=o,confirmed=t['winget'] in CONFIRMED,page=t['page'],note=t['note'])
def report(profile='minimal',look=None):
 k=look or Look();rows=[]
 for need,groups in ((True,CORE),(False,EXTRA[profile])):
  for g in groups:
   R=[k.tool(i) for i in g.split('|')];ok=[r for r in R if r['installed']];rows.append(dict(need=' or '.join(r['name'] for r in R),required=need,many=len(R)>1,installed=bool(ok),found=ok or [r for r in R if r['path']],install=[] if ok else [install(i,k.win) for i in g.split('|')]))
 return dict(profile=profile,complete=all(r['installed'] for r in rows if r['required']),tools=rows)
def table(d):
 L=[f"Profile {d['profile']}: "+('complete' if d['complete'] else 'something required is missing'),'']
 for r in d['tools']:
  f='; '.join(' '.join(x for x in (q['name'] if r['many'] else '',q['version'] or '',f"({q['note']})" if q['note'] else '',q['path'] or '') if x) for q in r['found'])
  L.append(f"{'Installed' if r['installed'] else 'Missing':<10}{'' if r['required'] else '(optional) '}{r['need']}{': '+f if f else ''}")
 miss=[r for r in d['tools'] if not r['installed']]
 if miss:
  L+=['','To install:']
  for r in miss:
   L.append(f"- {r['need']}"+(' (one is enough)' if len(r['install'])>1 else ''))
   for i in r['install']:
    L.append(f"    {i['name']}: {i['page']}"+(f" ({i['note']})" if i['note'] else ''));L+=['      '+c for c in i['commands']]
    if i['commands'] and not i['confirmed']:L.append('      ID not confirmed by its maker: install only if "winget show" names the right publisher')
 return '\n'.join(L)
def main(a=None):
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('--profile',choices=list(EXTRA),default='minimal');p.add_argument('--json',action='store_true');a=p.parse_args(a)
 d=report(a.profile);d['running']=o=Look().running();print(json.dumps(d,indent=1) if a.json else table(d)+'\n\nOpen now: '+('unknown' if o is None else ', '.join(o)+' (checks that need an engine or Blender will refuse to start)' if o else 'no engine and no Blender'));return 0 if d['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
