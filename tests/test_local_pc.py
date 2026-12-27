"""local_pc/: the editor templates, and the tool checker on an imitated computer."""
import contextlib,importlib.util,io,json,os,pathlib,re,subprocess,sys,tempfile,unittest
try:import tomllib
except ImportError:tomllib=None # Python 3.10
root=pathlib.Path(__file__).resolve().parent.parent;L=root/'local_pc';M=L/'mcp_templates'
spec=importlib.util.spec_from_file_location('check_local_env',L/'check_local_env.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C)
SERVERS={'blender','unity-coplay','unity-coplay-http','unity-official','godot','unreal'}
PINS={'blender':'mcp-for-blender@2.7.0','unity-coplay':'mcpforunityserver==10.3.0','godot':'@coding-solo/godot-mcp@0.1.1'}
def strict(p):
 def pairs(x):
  assert len({k for k,_ in x})==len(x),'repeated key';return dict(x)
 return json.loads(p.read_text(),object_pairs_hook=pairs)
class Templates(unittest.TestCase):
 def claude(s):return {k:v for p in (M/'claude').glob('*.json') for k,v in strict(p)['mcpServers'].items()}
 def test_claude_files(s):
  S=s.claude();s.assertEqual(set(S),SERVERS)
  for k,v in S.items():s.assertEqual(('url' in v),v.get('type')=='http',k);s.assertNotEqual('url' in v,'command' in v,k)
 @unittest.skipUnless(tomllib,'SKIPPED (tomllib not available)')
 def test_codex_files_match_and_are_off(s):
  S={k:v for p in (M/'codex').glob('*.toml') for k,v in tomllib.loads(p.read_text())['mcp_servers'].items()};J=s.claude();s.assertEqual(set(S),SERVERS)
  for k,v in S.items():
   s.assertIs(v['enabled'],False,k)
   for f in ('args','url','env'):s.assertEqual(v.get(f),J[k].get(f),k+f)
   if 'command' in v:s.assertEqual(v['command'].replace('C:/Users/YOUR_NAME','${USERPROFILE}'),J[k]['command'])
 def test_pinned_local_and_without_secrets(s):
  T={p:p.read_text() for p in L.rglob('*') if p.suffix in ('.json','.toml','.md','.py')};s.assertEqual(len(T),15)
  for p,t in T.items():
   s.assertNotRegex(t,r'(?i)(api[_-]?key|secret|token|password)\s*["\']?\s*[=:]|sk-[A-Za-z0-9]{8}|gh[pousr]_\w{8}|Bearer ',p)
   s.assertNotRegex(t,r'(uvx|--from|npx(?: -y)?) (unity-mcp|mcp-for-unity|godot-mcp|gltf-validator)\b',p)
   for u in re.findall(r'http://([^/:\s"]+)',t):s.assertIn(u,('localhost','127.0.0.1'),p)
  for k,v in s.claude().items():
   a=v.get('args',[])
   if k in PINS:s.assertIn(PINS[k],a);s.assertIn(PINS[k],T[M/'codex/commands.md'])
   s.assertFalse({'unity-mcp','godot-mcp'}&set(a));s.assertTrue('mcp-for-unity' not in a or a[a.index('mcp-for-unity')-2]=='--from')
  for k in SERVERS:s.assertIn('codex mcp add '+k+' ',T[M/'codex/commands.md'])
  for w in ('install-addon','Interface: MCP for Blender','git worktree add ../gdk-loop -b my-loop','not on a real Windows PC','CC0','playbook.json'):s.assertIn(w,T[L/'README.md'])
@unittest.skipUnless(os.name=='posix','the stand-in programs are shell scripts')
class Checker(unittest.TestCase):
 VERSIONS={'git':'git version 2.50.1','node':'v22.1.0','uv':'uv 0.9.1','ffmpeg':'ffmpeg version 7.1.1','sox':'sox: SoX v14.4.2'}
 def setUp(s):
  t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);s.d=pathlib.Path(t.name).resolve();s.bin=s.d/'bin';s.bin.mkdir();s.marks=s.d/'marks'
 def program(s,p,out=None,code=0):
  """A stand-in that leaves a mark when it is started."""
  p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f'#!/bin/sh\necho "{p.name} $*" >> "{s.marks}"\necho "{out or ""}"\nexit {code}\n');p.chmod(0o755);return p
 def started(s):return s.marks.read_text().split('\n')[:-1] if s.marks.exists() else []
 def windows(s,**k):
  P=s.d/'Program Files';W=s.d/'Local/Microsoft/WinGet';env={'PATH':os.pathsep.join(map(str,(s.bin,s.d/'Local/Microsoft/WindowsApps',s.d/'Windows/System32'))),'ProgramFiles':str(P),'ProgramFiles(x86)':str(s.d/'x86'),'LOCALAPPDATA':str(s.d/'Local'),'USERPROFILE':str(s.d/'me'),**k}
  for n,v in s.VERSIONS.items():s.program(s.bin/f'{n}.exe',v) if n!='ffmpeg' else s.program(W/'Packages/Gyan.FFmpeg_x/ffmpeg-7/bin/ffmpeg.exe',v)
  for f in ('uvx.exe','npx.cmd'):s.program(s.bin/f)
  for f in ('Blender Foundation/Blender 5.0/blender.exe','Krita (x64)/bin/krita.exe','Audacity/Audacity.exe','Git/bin/bash.exe'):s.program(P/f)
  s.program(W/'Packages/GodotEngine.GodotEngine_x/Godot_v4_win64.exe');return C.Look(env,True,(3,13,1))
 def row(s,d,name):return next(r for r in d['tools'] if name in r['need'])
 def test_complete_windows_layout_starts_only_command_line_tools(s):
  k=s.windows();d=C.report('minimal',k);t=C.table(d);s.assertTrue(d['complete'],t);s.assertNotIn('Missing',t);s.assertIn('7.1.1',t);s.assertIn('Godot_v4_win64.exe',t);C.report('all',k)
  s.assertEqual({x.split()[0] for x in s.started()},{'git.exe','node.exe','uv.exe','ffmpeg.exe','sox.exe'});s.assertIn('git.exe lfs version',s.started())
 def test_missing_tools_and_commands(s):
  k=s.windows();(s.d/'Program Files/Audacity/Audacity.exe').unlink();(s.bin/'uv.exe').unlink();d=C.report('minimal',k);t=C.table(d);s.assertFalse(d['complete'])
  for w in ('Missing   Audacity','winget show --id Audacity.Audacity -e','winget install --id Audacity.Audacity -e','winget install --id astral-sh.uv -e'):s.assertIn(w,t)
  self_=t.split('- uv and uvx')[1];s.assertNotIn('not confirmed',self_);s.assertIn('not confirmed',t.split('- uv and uvx')[0]);s.assertLess(t.index('winget show --id Audacity'),t.index('winget install --id Audacity'))
 def test_store_alias_and_wsl_starter_do_not_count(s):
  k=s.windows();(s.d/'Program Files/Git/bin/bash.exe').unlink();s.program(s.d/'Windows/System32/bash.exe');s.program(s.d/'Local/Microsoft/WindowsApps/blender.exe');(s.d/'Program Files/Blender Foundation/Blender 5.0/blender.exe').unlink();d=C.report('minimal',k)
  s.assertFalse(s.row(d,'Git Bash')['installed']);s.assertFalse(s.row(d,'Blender')['installed']);p=s.d/'Local/Packages/Ubuntu/LocalState/ext4.vhdx';p.parent.mkdir(parents=True);p.write_text('');s.assertTrue(s.row(C.report('minimal',k),'Git Bash')['installed'])
 def test_versions(s):
  k=s.windows();s.program(s.bin/'node.exe','v18.20.0');s.program(s.bin/'sox.exe','',1);d=C.report('minimal',k);s.assertEqual([s.row(d,'Node')['installed'],s.row(d,'Node')['found'][0]['note']],[False,'too old']);s.assertFalse(s.row(d,'SoX')['installed'])
  s.assertFalse(s.row(C.report('minimal',C.Look(k.env,True,(3,9,1))),'Python')['installed']);s.program(s.bin/'node.exe','v22.1.0');(s.bin/'npx.cmd').unlink();s.assertFalse(s.row(C.report('minimal',k),'Node')['installed'])
 def test_override_and_one_of_two(s):
  k=s.windows();import shutil;shutil.rmtree(s.d/'Local/Microsoft/WinGet/Packages/GodotEngine.GodotEngine_x');s.assertFalse(s.row(C.report('minimal',k),'Godot')['installed'])
  k.env['GODOT_PATH']=str(s.program(s.d/'odd place/g.exe'));r=s.row(C.report('minimal',k),'Godot');s.assertTrue(r['installed']);s.assertEqual([x['id'] for x in r['found']],['godot'])
 def test_profiles(s):
  k=s.windows();n={p:[r['need'] for r in C.report(p,k)['tools'] if not r['required']] for p in C.EXTRA};s.assertEqual(set(n),{'minimal','all','3d-fps','3d-rpg','2d-pixel','narrative'});s.assertEqual(n['minimal'],[])
  for p,x in n.items():s.assertLessEqual(set(x),set(n['all']));s.assertTrue(C.report(p,k)['complete'],'optional tools never fail a profile')
  t=C.table(C.report('2d-pixel',k));s.assertIn('(optional) Aseprite or LibreSprite',t);s.assertNotIn('winget install --id Aseprite',t);s.assertNotIn('LibreSprite.LibreSprite',t)
 def test_linux(s):
  for n,v in s.VERSIONS.items():s.program(s.bin/n,v)
  for n in ('uvx','npx','bash','godot','blender','gimp','audacity'):s.program(s.bin/n)
  k=C.Look({'PATH':f'.{os.pathsep}{s.bin}','HOME':str(s.d)},False,(3,12,0));d=C.report('minimal',k);s.assertTrue(d['complete'],C.table(d));s.assertNotIn('winget',C.table(C.report('all',k)));s.assertFalse({x.split()[0] for x in s.started()}&{'godot','blender','gimp','audacity','bash'})
 def test_optimizing_tools_are_optional(s):
  k=s.windows();need=('gltfpack','ktx (KTX-Software) or toktx','renderdoccmd');d=C.report('all',k);s.assertTrue(d['complete']);t=C.table(d)
  for n in need:r=s.row(d,n);s.assertFalse(r['installed'] or r['required'],n);s.assertTrue(all(x['page'].startswith('https://') for x in r['install']))
  for w in ('github.com/zeux/meshoptimizer/releases','github.com/KhronosGroup/KTX-Software/releases'):s.assertIn(w,t)
  s.assertFalse(any(n in r['need'] for n in need for r in C.report('minimal',k)['tools']))
  s.program(s.bin/'gltfpack.exe');s.program(s.d/'Program Files/RenderDoc/renderdoccmd.exe');s.program(s.d/'Program Files/KTX-Software/bin/toktx.exe','toktx v4.4.2');d=C.report('3d-fps',k)
  for n in need:s.assertTrue(s.row(d,n)['installed'],n)
  s.assertEqual(s.row(d,'ktx')['found'][0]['version'],'4.4.2');s.assertEqual({x for x in s.started() if x.split()[0] in('gltfpack.exe','renderdoccmd.exe','toktx.exe')},{'toktx.exe --version'})
  s.program(s.bin/'ktx.exe','ktx version: v4.4.2');s.assertEqual([x['id'] for x in s.row(C.report('all',k),'ktx')['found']],['ktx','toktx'])
 def test_command_line(s):
  r=subprocess.run([sys.executable,str(L/'check_local_env.py'),'--json'],capture_output=True,text=True,env={'PATH':str(s.bin),'HOME':str(s.d)});d=json.loads(r.stdout);s.assertEqual((r.returncode,d['profile'],d['complete']),(1,'minimal',False));s.assertEqual(list(s.d.glob('*')),[s.bin])
  with contextlib.redirect_stderr(io.StringIO()),s.assertRaises(SystemExit):C.main(['--profile','other'])
if __name__=='__main__':unittest.main()
