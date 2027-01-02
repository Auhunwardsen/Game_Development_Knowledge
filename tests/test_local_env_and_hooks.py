"""Local PC environment checker, app safety guard, global installer, milestone hooks and unattended auto-loop.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_local_pc():
    """local_pc/: the editor templates, and the tool checker on an imitated computer."""
    import contextlib,importlib.util,io,json,os,pathlib,re,subprocess,sys,tempfile,unittest
    from unittest import mock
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
    class Checker(unittest.TestCase):
     VERSIONS={'git':'git version 2.50.1','node':'v22.1.0','uv':'uv 0.9.1','ffmpeg':'ffmpeg version 7.1.1','sox':'sox: SoX v14.4.2'}
     def setUp(s):
      t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);s.d=pathlib.Path(t.name).resolve();s.bin=s.d/'bin';s.bin.mkdir();s.marks=s.d/'marks';s._stubs={}
      if os.name=='nt':
       real_run=C.subprocess.run
       def win_stub_run(cmd,*a,**kw):
        key=str(pathlib.Path(cmd[0]).resolve()) if isinstance(cmd,(list,tuple)) and cmd else ''
        if key in s._stubs and pathlib.Path(key).is_file():
         name,out,code=s._stubs[key]
         with s.marks.open('a',encoding='utf-8') as fp:fp.write(f"{name} {' '.join(map(str,cmd[1:]))}".rstrip()+'\n')
         return subprocess.CompletedProcess(cmd,code,stdout=(out+'\n'),stderr='')
        return real_run(cmd,*a,**kw)
       patcher=mock.patch.object(C.subprocess,'run',win_stub_run);patcher.start();s.addCleanup(patcher.stop)
     def program(s,p,out=None,code=0):
      """A stand-in that leaves a mark when it is started."""
      p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f'#!/bin/sh\necho "{p.name} $*" >> "{s.marks}"\necho "{out or ""}"\nexit {code}\n',encoding='utf-8');p.chmod(0o755);s._stubs[str(p.resolve())]=(p.name,out or '',code);return p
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
      base_env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','COMSPEC','TEMP','TMP') if k in os.environ}
      r=subprocess.run([sys.executable,str(L/'check_local_env.py'),'--json'],capture_output=True,text=True,env={**base_env,'PATH':str(s.bin),'HOME':str(s.d),'USERPROFILE':str(s.d)});d=json.loads(r.stdout);s.assertEqual((r.returncode,d['profile'],d['complete']),(1,'minimal',False));s.assertEqual(list(s.d.glob('*')),[s.bin])
      with contextlib.redirect_stderr(io.StringIO()),s.assertRaises(SystemExit):C.main(['--profile','other'])
    return {'Templates': Templates, 'Checker': Checker}

for _cls_name, _cls_obj in _section_local_pc().items():
    _export = {'Templates': 'Templates', 'Checker': 'Checker'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_app_guard():
    """Engines and Blender: no window, one at a time, one Blender per run, no relaunch loops. No real program is started: Blender is played by this Python with a stand-in for bpy."""
    import http.server,json,os,pathlib,sys,tempfile,threading,unittest
    from unittest import mock
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
    import app_guard as A,mcp_client as M,grade_unreal as U,run,toolbox
    class Flags(unittest.TestCase):
     def test_missing_flags_are_added(s):
      for app,cmd,want in (('blender',['blender','-P','a.py','--','--background'],['blender','--background','-P','a.py','--','--background']),('blender',['blender','-b','-P','a.py'],['blender','-b','-P','a.py']),('godot',['godot','--path','.'],['godot','--headless','--path','.']),
       ('unity',['Unity.exe','-quit','-NoGraphics'],['Unity.exe','-batchmode','-quit','-NoGraphics']),('unreal',['UnrealEditor-Cmd.exe','p.uproject','-NullRHI'],['UnrealEditor-Cmd.exe','p.uproject','-NullRHI','-unattended'])):s.assertEqual(A.headless(app,cmd),want)
      with s.assertRaises(A.AppBlocked):A.headless('unreal',['C:/UE/UnrealEditor.exe','p.uproject'])
     def test_names(s):
      for n,a in (('C:\\x\\blender.exe','blender'),('/usr/bin/blender-5.3','blender'),('Godot_v4.8-stable_win64.exe','godot'),('Unity','unity'),('UnrealEditor-Cmd','unreal'),('Unity Hub.exe',None),('ffmpeg',None),('/a/bpy/bin/python','blender'),('python3',None),('blenderkit-client.exe',None)):s.assertEqual(A.app_of(n),a,n)
     def test_process_list_is_real(s):s.assertIn(os.getpid(),[i for _,i in A.processes()])
    class Guarded(unittest.TestCase):
     def setUp(s):
      t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);s.d=pathlib.Path(t.name).resolve();s.addCleanup(A.SESSION.close);A.FAILED.clear();s.addCleanup(A.FAILED.clear);s.open=[('explorer.exe',1)]
      (s.d/'bpy.py').write_text('class R:\n def read_factory_settings(s,**k):pass\nclass O:wm=R()\nops=O()\n');p=mock.patch.object(A,'processes',lambda:s.open);p.start();s.addCleanup(p.stop);p=mock.patch.object(os,'environ',dict(os.environ,PYTHONPATH=str(s.d),BLENDER_PYTHON=sys.executable));p.start();s.addCleanup(p.stop);s.before=A.SESSION.starts
     def script(s,name,text):p=s.d/name;p.write_text(text);return p
     def test_one_blender_for_many_scripts(s):
      a=s.script('a.py','import sys,os\nprint("A",sys.argv[1:],os.getpid())');b=s.script('b.py','import sys\nprint("B");sys.exit(3)');c=s.script('c.py','print(1/0)')
      r=[toolbox.sh(sys.executable,x,'one',2) for x in (a,b,c,a)];s.assertEqual([x[0] for x in r],[0,3,1,0]);s.assertIn("['one', '2']",r[0][1]);s.assertIn('ZeroDivisionError',r[2][1]);s.assertEqual(r[0][1],r[3][1]);s.assertEqual(A.SESSION.starts-s.before,1);s.assertEqual(A.FAILED,{})
     def test_scripts_do_not_leak_into_each_other(s):
      for n,v in (('x','1'),('y','2')):(s.d/n).mkdir();(s.d/n/'own_part.py').write_text('V='+v);(s.d/n/'m.py').write_text('import own_part;print(own_part.V)')
      s.assertEqual([toolbox.sh(sys.executable,s.d/n/'m.py')[1].strip() for n in 'xy'],['1','2'])
     def test_blender_command_line_goes_to_the_session(s):
      s.assertEqual(A.blender_job(['blender','-b','--factory-startup','--python-exit-code','1','-P','a.py','--','x']),('a.py',['--','x']));s.assertIsNone(A.blender_job(['blender','-b','scene.blend','-P','a.py']));s.assertIsNone(A.blender_job(['blender','--version']))
     def test_open_program_blocks_every_start(s):
      for n in ('UnrealEditor.exe','blender.exe','Unity.exe','Godot_v4.8-stable_win64.exe'):
       s.open=[(n,77)]
       with mock.patch.object(A.subprocess,'Popen',side_effect=AssertionError('started')):
        for c in (['godot','--path','.'],[sys.executable,s.d/'a.py'],['UnrealEditor-Cmd','p']):
         with s.assertRaisesRegex(A.AppBlocked,'process 77'):toolbox.sh(*c)
     def test_an_unreadable_list_blocks_too(s):
      with mock.patch.object(A,'processes',side_effect=A.AppBlocked('cannot list')),s.assertRaises(A.AppBlocked):toolbox.sh('godot','--version')
     def test_one_retry_after_a_crash(s):
      c=s.script('die.py','import os;os._exit(9)')
      for _ in (1,2):s.assertNotEqual(toolbox.sh(sys.executable,c)[0],0)
      with s.assertRaisesRegex(A.AppBlocked,'ask the user'):toolbox.sh(sys.executable,c)
      s.assertEqual(A.SESSION.starts-s.before,2)
     def test_time_limit_counts(s):
      c=s.script('slow.py','import time;time.sleep(30)');s.assertEqual(toolbox.sh(sys.executable,c,timeout=1)[0],124);s.assertEqual(A.FAILED,{'blender':1});s.assertIsNone(A.SESSION.p)
     def test_a_failed_check_is_not_a_crash(s):s.assertFalse(A.broke(1,'2 tests failed'));s.assertTrue(A.broke(1,'DXGI_ERROR_DEVICE_REMOVED'));s.assertTrue(A.broke(0xC0000005));s.assertTrue(A.broke(-11))
     def test_tier_b_reports_a_block_and_goes_on(s):
      s.open=[('UnrealEditor.exe',5)]
      with mock.patch.object(toolbox,'find',lambda n:'godot' if n=='godot' else None):R=[r for t in run.tier_b().values() for r in t[0]]
      b=[r for r in R if 'BLOCKED' in r[2]];s.assertTrue(b);s.assertTrue(all(r[1]=='SKIPPED' for r in R));s.assertFalse([r for r in R if r[1]=='PASS'])
    class Unreal(unittest.TestCase):
     def test_both_suites_in_one_start(s):
      T=lambda n,x:dict(fullTestPath=n,state=x);good=dict(succeeded=1,succeededWithWarnings=0,failed=1,notRun=0,inProcess=0,tests=[T('GdkLab.Pass.Cube','Success'),T('GdkLab.MustFail.One','Fail')]);n=[]
      def go(rep):
       def fake(*c,**k):
        n.append(c);o=next(x for x in map(str,c) if x.startswith('-ReportExportPath='))[18:]
        if rep:(pathlib.Path(o)/'index.json').write_text(json.dumps(rep))
        return 0,''
       with tempfile.TemporaryDirectory() as d,mock.patch.object(toolbox,'sh',fake),mock.patch.object(toolbox,'find',lambda n:'ue'),mock.patch.object(U,'lab_project',lambda:pathlib.Path('p')):return U.automation(pathlib.Path(d))
      s.assertTrue(go(good)[0]);s.assertEqual(len(n),1);s.assertIn('GdkLab.Pass+GdkLab.MustFail',n[0][-1])
      for bad in (None,dict(good,tests=[]),dict(good,tests=good['tests'][:1]),dict(good,succeeded=2,failed=0,tests=[T('GdkLab.Pass.Cube','Success'),T('GdkLab.MustFail.One','Success')]),dict(good,succeeded=0,failed=2,tests=[T('GdkLab.Pass.Cube','Fail'),T('GdkLab.MustFail.One','Fail')]),dict(good,tests=[T('Other.Test','Success'),good['tests'][1]])):s.assertFalse(go(bad)[0],bad)
    class Mcp(unittest.TestCase):
     def serve(s,fail=0):
      seen=[]
      class H(http.server.BaseHTTPRequestHandler):
       def log_message(q,*a):pass
       def do_POST(q):
        m=json.loads(q.rfile.read(int(q.headers['Content-Length'])));seen.append((m['method'],q.headers.get('Mcp-Session-Id')))
        if fail and len(seen)>fail:q.send_response(500);q.end_headers();return
        r={'initialize':dict(protocolVersion='2025-06-18',serverInfo=dict(name='t',version='1')),'tools/list':dict(tools=[dict(name='a'),dict(name='b')]),'tools/call':dict(content=[])}.get(m['method']);b=b'' if r is None else b'data: '+json.dumps(dict(jsonrpc='2.0',id=m['id'],result=r)).encode()+b'\n\n';q.send_response(200);q.send_header('Mcp-Session-Id','S1');q.send_header('Content-Length',str(len(b)));q.end_headers();q.wfile.write(b)
      v=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=v.serve_forever,daemon=True).start();s.addCleanup(v.server_close);s.addCleanup(v.shutdown);return f'http://127.0.0.1:{v.server_port}/mcp',seen
     def test_one_session_for_all_calls(s):
      u,seen=s.serve();m=M.Mcp(u);s.assertEqual(m.tools(),['a','b']);m.call('a');m.call('b');s.assertEqual([x for x,_ in seen].count('initialize'),1);s.assertEqual({i for _,i in seen[1:]},{'S1'})
     def test_lost_connection_stops_at_once(s):
      u,seen=s.serve(fail=3);m=M.Mcp(u);m.tools()
      for _ in (1,2):
       with s.assertRaisesRegex(A.AppBlocked,'ask the user'):m.call('a')
      s.assertEqual(len(seen),4,'no second try')
     def test_refused(s):
      import socket
      with socket.socket() as k:k.bind(('127.0.0.1',0));p=k.getsockname()[1]
      with mock.patch.object(A.subprocess,'Popen',side_effect=AssertionError('started')),s.assertRaisesRegex(A.AppBlocked,'NOT_CONNECTED'):M.Mcp(f'http://127.0.0.1:{p}/mcp',timeout=5).tools()
    return {'Flags': Flags, 'Guarded': Guarded, 'Unreal': Unreal, 'Mcp': Mcp}

for _cls_name, _cls_obj in _section_app_guard().items():
    _export = {'Flags': 'Flags', 'Guarded': 'Guarded', 'Unreal': 'Unreal', 'Mcp': 'Mcp'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_install_global_agents():
    """The global installer, tested only in temporary home folders."""
    import contextlib, io, os, pathlib, subprocess, sys, tempfile, unittest
    from unittest import mock

    ROOT = pathlib.Path(__file__).resolve().parent.parent
    sys.path.insert(0, str(ROOT / 'tools'))
    import install_global_agents as I

    SKILLS = sorted(p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md'))
    FOLDERS = ['.agents/skills', '.claude/skills', '.gemini/skills', '.copilot/skills']
    FILES = ['.claude/CLAUDE.md', '.codex/AGENTS.md', '.gemini/GEMINI.md']


    def snapshot(home):
        o = {}
        for p in sorted(home.rglob('*')):
            o[p.relative_to(home).as_posix()] = ('link', os.readlink(p)) if p.is_symlink() else p.read_bytes() if p.is_file() else None
        return o


    class InstallTests(unittest.TestCase):
        def setUp(self):
            t = tempfile.TemporaryDirectory()
            self.addCleanup(t.cleanup)
            self.home = pathlib.Path(t.name)
            try:
                os.symlink(self.home, self.home / 'probe', target_is_directory=True)
                I.remove(self.home / 'probe')
                self.links = True
            except (OSError, NotImplementedError):
                self.links = False

        def run_it(self, *a):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = I.main(['--home', str(self.home), *a])
            self.lines = out.getvalue().splitlines()
            return code

        def own_files(self):
            """A home that already holds the user's own instructions and skills."""
            texts = {FILES[0]: b'# Mine\r\nKeep this.\r\n', FILES[1]: 'no newline at the end \u00e9'.encode(), FILES[2]: b'\xef\xbb\xbfWith a BOM\n\n'}
            for f, b in texts.items():
                (self.home / f).parent.mkdir(parents=True, exist_ok=True)
                (self.home / f).write_bytes(b)
            mine = self.home / '.claude/skills/my-skill'
            mine.mkdir(parents=True)
            (mine / 'SKILL.md').write_text('mine')
            return texts

        def check(self, mode):
            for d in FOLDERS:
                for s in SKILLS:
                    p = self.home / d / s
                    self.assertTrue((p / 'SKILL.md').is_file(), p)
                    self.assertEqual(p.is_symlink(), mode == 'symlink')
                    self.assertEqual((p / 'SKILL.md').read_bytes(), (ROOT / 'skills' / s / 'SKILL.md').read_bytes())
            for f in FILES:
                t = (self.home / f).read_text(encoding='utf-8')
                self.assertEqual((t.count(I.START), t.count(I.END)), (1, 1), f)
                for w in ('/AGENTS.md', '/agents/ROUTING.md', '--brief', 'exams/map.json', ROOT.as_posix()):
                    self.assertIn(w, t)

        def test_dry_run_changes_nothing(self):
            self.own_files()
            for more in ([], ['--mode', 'copy'], ['--uninstall']):
                before = snapshot(self.home)
                self.run_it('--dry-run', *more)
                self.assertEqual(snapshot(self.home), before)
            self.run_it('--dry-run')
            self.assertTrue(any(l.startswith('would link') for l in self.lines))
            self.assertTrue(any(l.startswith('would add the block') for l in self.lines))

        def test_install_twice_and_uninstall(self):
            for mode in ('copy', 'symlink'):
                if mode == 'symlink' and not self.links:
                    continue
                with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                    self.home = pathlib.Path(d)
                    texts = self.own_files()
                    before = snapshot(self.home)
                    self.assertEqual(self.run_it('--mode', mode), 0)
                    self.check(mode)
                    once = snapshot(self.home)
                    for f, b in texts.items():
                        self.assertTrue((self.home / f).read_bytes().startswith(b))
                    self.assertEqual(self.run_it('--mode', mode), 0)
                    self.assertEqual(self.lines, ['nothing to do'])
                    self.assertEqual(snapshot(self.home), once)
                    self.assertEqual(self.run_it('--uninstall'), 0)
                    after = snapshot(self.home)
                    for k, v in before.items():
                        self.assertEqual(after[k], v + b'\n' if k == FILES[1] else v, k)
                    self.assertEqual({k for k, v in after.items() if v is not None}, {k for k, v in before.items() if v is not None})
                    self.assertFalse(any(I.START.encode() in v for v in after.values() if isinstance(v, bytes)))
                    self.assertTrue((ROOT / 'skills' / SKILLS[0] / 'SKILL.md').is_file())

        def test_text_above_and_below_the_block_is_kept(self):
            f = self.home / FILES[0]
            f.parent.mkdir(parents=True)
            f.write_text(f'above\n\n{I.START}\nold text\n{I.END}\n\nbelow\n')
            self.run_it('--agents', 'claude', '--mode', 'copy')
            t = f.read_text()
            self.assertTrue(t.startswith('above\n\n' + I.START) and t.endswith(I.END + '\n\nbelow\n'))
            self.assertNotIn('old text', t)
            self.run_it('--agents', 'claude', '--uninstall')
            self.assertEqual(f.read_text(), 'above\n\nbelow\n')

        def test_repeated_blocks_become_one_and_broken_ones_are_left(self):
            f = self.home / FILES[0]
            f.parent.mkdir(parents=True)
            one = f'{I.START}\nx\n{I.END}\n'
            f.write_text(f'a\n\n{one}mid\n\n{one}z\n')
            self.run_it('--agents', 'claude', '--mode', 'copy')
            self.assertEqual(f.read_text(), f'a\n\n{I.block()}\nmid\nz\n')
            for bad in (f'a\n{I.START}\nuser text', f'{I.END}\nb\n{I.START}\n'):
                f.write_text(bad)
                self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 1)
                self.assertEqual(f.read_text(), bad)

        def test_users_own_skill_with_the_same_name(self):
            mine = self.home / '.claude/skills' / SKILLS[0]
            mine.mkdir(parents=True)
            (mine / 'SKILL.md').write_text('mine')
            self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 1)
            self.run_it('--uninstall')
            self.assertEqual((mine / 'SKILL.md').read_text(), 'mine')
            self.assertEqual([p.name for p in mine.parent.iterdir()], [SKILLS[0]])

        def test_edited_copy_is_not_deleted(self):
            self.run_it('--agents', 'agents', '--mode', 'copy')
            f = self.home / '.agents/skills' / SKILLS[0] / 'notes.md'
            f.write_text('my notes')
            self.assertEqual(self.run_it('--uninstall'), 1)
            self.assertEqual(f.read_text(), 'my notes')
            self.assertFalse((self.home / '.agents/skills' / SKILLS[1]).exists())

        def test_folder_or_link_added_to_a_copy_counts_as_an_edit(self):
            self.run_it('--agents', 'agents', '--mode', 'copy')
            extra = self.home / '.agents/skills' / SKILLS[0] / 'my folder'
            extra.mkdir()
            self.assertEqual(self.run_it('--uninstall'), 1)
            self.assertTrue(extra.is_dir())

        def test_existing_empty_and_linked_files_survive(self):
            for d in ('.gemini', '.claude'):
                (self.home / d).mkdir()
            (self.home / FILES[2]).write_bytes(b'')
            if self.links:
                (self.home / 'dot').write_bytes(b'')
                os.symlink(self.home / 'dot', self.home / FILES[0])
            before = snapshot(self.home)
            self.run_it('--mode', 'copy')
            self.run_it('--uninstall')
            after = snapshot(self.home)
            for k, v in before.items():
                self.assertEqual(after[k], v, k)

        def test_quoted_markers_and_utf16(self):
            f = self.home / FILES[0]
            f.parent.mkdir(parents=True)
            for text in (f'I use {I.START} my notes {I.END} here\n', f'keep {I.START}\n'):
                f.write_bytes(text.encode())
                self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 0)
                self.assertTrue(f.read_text().startswith(text))
                self.run_it('--agents', 'claude', '--uninstall')
                self.assertEqual(f.read_bytes(), text.encode())
            data = '\ufeffhello\r\n'.encode('utf-16-le')
            f.write_bytes(data)
            self.run_it('--agents', 'claude', '--mode', 'copy')
            self.assertEqual(f.read_bytes().decode('utf-16').count(I.START), 1)
            self.assertEqual(self.run_it('--agents', 'claude', '--mode', 'copy'), 0)
            self.assertEqual(self.lines, ['nothing to do'])
            self.run_it('--agents', 'claude', '--uninstall')
            self.assertEqual(f.read_bytes(), data)
            for odd in (b'a\0b', '\ufeffhi\n'.encode('utf-32-le')):
                f.write_bytes(odd)
                self.assertEqual(self.run_it('--agents', 'claude'), 1)
                self.assertEqual(f.read_bytes(), odd)

        def test_one_bad_folder_does_not_stop_the_rest(self):
            (self.home / '.claude').mkdir()
            (self.home / '.claude/skills').write_text('a file')
            self.assertEqual(self.run_it('--mode', 'copy'), 1)
            self.assertEqual((self.home / '.claude/skills').read_text(), 'a file')
            self.assertTrue((self.home / '.gemini/skills' / SKILLS[0] / 'SKILL.md').is_file())

        def test_shared_folder_is_kept_while_another_agent_needs_it(self):
            shared = self.home / '.agents/skills' / SKILLS[0]
            for first, second in (('codex', 'agents'), ('agents', 'codex')):
                self.run_it('--mode', 'copy')
                self.run_it('--uninstall', '--agents', first)
                self.assertTrue(shared.exists())
                self.run_it('--uninstall', '--agents', 'agents,codex')
                self.assertFalse(shared.exists())

        def test_falls_back_to_copy_with_one_notice(self):
            with mock.patch.object(I.os, 'symlink', side_effect=OSError('privilege not held')):
                self.assertEqual(self.run_it(), 0)
            self.assertEqual(sum(l.startswith('notice:') for l in self.lines), 1)
            self.check('copy')

        def test_switching_mode_and_a_moved_clone(self):
            if not self.links:
                self.skipTest('links are blocked here')
            self.run_it('--mode', 'copy')
            self.run_it()
            self.check('symlink')
            p = self.home / '.agents/skills' / SKILLS[0]
            I.remove(p)
            os.symlink(self.home / 'old/Game_Development_Knowledge/skills' / SKILLS[0], p, target_is_directory=True)
            self.assertEqual(self.run_it(), 0)
            self.check('symlink')
            self.run_it('--mode', 'copy')
            self.check('copy')

        def test_skill_folder_linked_to_the_repository_is_never_deleted(self):
            if not self.links:
                self.skipTest('links are blocked here')
            (self.home / '.claude').mkdir()
            os.symlink(ROOT / 'skills', self.home / '.claude/skills', target_is_directory=True)
            before = snapshot(ROOT / 'skills' / SKILLS[0])
            for a in ([], ['--mode', 'copy'], ['--uninstall']):
                self.run_it('--agents', 'claude', *a)
            self.assertEqual(snapshot(ROOT / 'skills' / SKILLS[0]), before)

        def test_agent_choice_and_codex_folder(self):
            (self.home / '.codex/skills').mkdir(parents=True)
            self.run_it('--agents', 'codex', '--mode', 'copy')
            self.assertEqual({p.name for p in self.home.iterdir()}, {'.agents', '.codex'})
            self.assertTrue((self.home / '.codex/skills' / SKILLS[0] / 'SKILL.md').is_file())
            r = subprocess.run([sys.executable, str(ROOT / 'tools/install_global_agents.py'), '--home', str(self.home), '--agents', 'nobody'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
    return {'InstallTests': InstallTests}

for _cls_name, _cls_obj in _section_install_global_agents().items():
    _export = {'InstallTests': 'InstallTests'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_milestone_tools():
    import json
    from pathlib import Path
    import subprocess
    import sys
    import tempfile
    import time
    import unittest
    from unittest.mock import patch

    ROOT = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(ROOT/'harness'),str(ROOT/'tools')]
    import context
    import doctor
    import install_hooks
    import milestone_hook as hook
    import register_tool
    import tool_registry as registry


    def _msys_sh_usable():
        import os, shutil
        if os.name != 'nt':
            return True
        sh = shutil.which('sh')
        if not sh:
            return False
        probe = subprocess.run([sh, '-c', ':'], capture_output=True, text=True, errors='replace')
        return probe.returncode == 0 and 'NtCreateDirectoryObject' not in (probe.stderr or '')

    _MSYS_SH_OK = _msys_sh_usable()


    class Milestones(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory(prefix='game test ')
            self.addCleanup(tmp.cleanup)
            self.root = Path(tmp.name)
            self.git('init', '--quiet', '--separate-git-dir', str(self.root/'history.git'), '.')
            self.git('config','user.name','Test')
            self.git('config','user.email','test@example.invalid')

        def git(self, *args):
            return subprocess.check_output(['git','-C', str(self.root), *args], text=True)

        def _simulate_post_commit_if_sandboxed(self, repo_dir):
            if _MSYS_SH_OK:
                return
            import re, shlex
            hook_path = Path(subprocess.check_output(
                ['git', '-C', str(repo_dir), 'rev-parse', '--path-format=absolute', '--git-path', 'hooks/post-commit'],
                text=True,
            ).strip())
            if not hook_path.is_file():
                return
            def run_hook_file(script_file):
                for raw in script_file.read_text(encoding='utf-8', errors='replace').splitlines():
                    line = raw.strip()
                    if not line or line.startswith('#'):
                        continue
                    m_echo = re.match(r'^echo\s+([^\s>]+)\s*>>\s*(\S+)$', line)
                    if m_echo:
                        target = repo_dir / m_echo[2]
                        with target.open('a', encoding='utf-8') as fp:
                            fp.write(m_echo[1] + '\n')
                        continue
                    if 'post-commit.before-game-knowledge' in line:
                        backup = script_file.with_name('post-commit.before-game-knowledge')
                        if backup.is_file():
                            run_hook_file(backup)
                        continue
                    if 'milestone_hook.py' in line:
                        clean = line[:-5].strip() if line.endswith('|| :') else line
                        argv = shlex.split(clean)
                        subprocess.run(argv, cwd=repo_dir, check=False)
            run_hook_file(hook_path)

        def commit(self, message):
            extra = () if _MSYS_SH_OK else ('-c', 'core.hooksPath=NUL')
            self.git(*extra, 'commit', '--quiet', '--allow-empty', '-m', message)
            self._simulate_post_commit_if_sandboxed(self.root)
            return hook.detect(self.root)

        def test_wip(self):
            self.assertIsNone(self.commit('wip'))
            start = time.monotonic()
            result = subprocess.run([sys.executable,hook.__file__,'--project-dir',self.root],
                                    capture_output=True, check=True)
            elapsed = time.monotonic()-start
            print('WIP seconds',round(elapsed,4))
            self.assertEqual((result.stdout,result.stderr), (b'',b''))
            self.assertLess(elapsed, 1.0 if sys.platform == 'win32' else .2)

        def test_checkbox_and_uncheck(self):
            file = self.root/'MILESTONES.md'
            file.write_text('- [ ] jump\n')
            self.git('add',file.name)
            self.assertIsNone(self.commit('plan'))
            file.write_text('- [x] jump\n')
            self.git('add',file.name)
            self.assertEqual(self.commit('done'), 'milestone')
            brain, doctor_cmd = hook.commands(self.root, 'milestone')
            self.assertNotIn('--force', brain)
            self.assertIn('--incremental', doctor_cmd)
            self.assertNotIn('--verify-skills', doctor_cmd)
            file.write_text('- [ ] jump\n')
            self.git('add',file.name)
            self.assertIsNone(self.commit('undo'))

        def test_full(self):
            for prefix in ('final:', 'release:'):
                mode = self.commit(prefix+' done')
                self.assertEqual(mode, 'final')
                brain, doctor_cmd = hook.commands(self.root, mode)
                self.assertIn('--force', brain)
                self.assertIn('--verify-skills', doctor_cmd)
            for prefix in ('slice:', 'milestone:'):
                self.assertEqual(self.commit(prefix+' done'), 'milestone')

        def test_final_checkbox_priority(self):
            for name in ('CHECKLIST.md','TODO.md'):
                (self.root/name).write_text('- [X] FINAL cut\n')
                self.git('add',name)
                self.assertEqual(self.commit('slice: finished'), 'final')

        def test_preserve_and_execute_hook(self):
            path = self.root/'history.git/hooks/post-commit'
            path.parent.mkdir(parents=True,exist_ok=True)
            original = b'#!/bin/sh\necho previous >> ran\n'
            path.write_bytes(original)
            for _ in range(2):
                self.assertEqual(install_hooks.install(self.root), path)
            self.assertTrue(path.read_bytes().startswith(original))
            self.assertEqual(path.read_bytes().count(install_hooks.MARK), 1)
            self.commit('ordinary')
            self.assertEqual((self.root/'ran').read_text().strip(), 'previous')

        def test_moved_backup_hook_runs(self):
            game = self.root/'nested'
            subprocess.run(['git','init','--quiet',game],check=True)
            dest = game/'.git/hooks/post-commit'
            dest.parent.mkdir(parents=True,exist_ok=True)
            old = b'#!/bin/sh\necho ran >> original.log\nexit 0\n'
            dest.write_bytes(old)
            install_hooks.install(game)
            backup = dest.with_name('post-commit.before-game-knowledge')
            self.assertEqual(backup.read_bytes(),old)
            self.assertIn(b'dirname',dest.read_bytes())
            lines = dest.read_bytes().splitlines(keepends=True)
            lines[1] = ("'"+backup.as_posix()+"' \"$@\"\n").encode()
            dest.write_bytes(b''.join(lines))
            moved = self.root/'moved with spaces'
            game.rename(moved)
            install_hooks.install(moved)
            extra = () if _MSYS_SH_OK else ('-c', 'core.hooksPath=NUL')
            subprocess.run(['git','-C',moved,*extra,'-c','user.name=test','-c','user.email=test@example.invalid',
                            'commit','-q','--allow-empty','-m','ordinary'],check=True)
            self._simulate_post_commit_if_sandboxed(moved)
            self.assertEqual((moved/'original.log').read_text().strip(),'ran')

        def test_background_wrapper_and_local_profile(self):
            hub = self.root/'sandbox/harness'
            hub.mkdir(parents=True)
            (hub/'profiles').mkdir()
            (hub/'profiles/demo.json').write_text('{}')
            script = hub/'milestone_hook.py'
            script.write_bytes(Path(hook.__file__).read_bytes())
            (hub/'brain_upgrade.py').write_text("print('REVIEW REQUIRED')\n")
            (hub/'doctor.py').write_text("import json, sys\nprint(json.dumps(dict(ok=True, argv=sys.argv)))\n")
            with patch.object(install_hooks,'HOOK',script):
                install_hooks.install(self.root,'demo')
            self.commit('final: done')
            folder = self.root/'history.git/gdk/milestones'
            for _ in range(100):
                paths = list(folder.glob('*-final.json'))
                if paths and paths[0].stat().st_size:
                    break
                time.sleep(.05)
            self.assertTrue(paths)
            report = json.loads(paths[0].read_text())
            self.assertTrue(report['queued'])
            self.assertFalse(report['blocked'])
            self.assertIn('--verify-skills',report['doctor']['argv'])
            self.assertIn('demo',report['doctor']['argv'])

        def test_disconnect_does_not_abort(self):
            result = subprocess.run([sys.executable,hook.__file__,'--project-dir',self.root/'absent'],
                                    capture_output=True, check=True)
            self.assertIn(b'BLOCKED', result.stderr)


    class Registry(unittest.TestCase):
        def setUp(self):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            f = Path(tmp.name)/'toolbox.json'
            f.write_text('[]')
            p = patch.object(registry,'FILE',f)
            p.start()
            self.addCleanup(p.stop)
            self.row = dict(id='DemoPlugin', kind='ue_plugin', engines=['unreal'],
                            when_to_use='spline polish', detect_path=str(f), status='verified')

        def test_discovery(self):
            register_tool.register(dict(self.row, skill_path='skills/game-creation-toolchain/SKILL.md'))
            pack = context.pack('spline polish',deep=True)
            self.assertIn('## Available Tools & Plugins',pack)
            self.assertIn('DemoPlugin',pack)
            self.assertIn((ROOT/'skills/game-creation-toolchain/SKILL.md').read_text(encoding='utf8'),pack)
            with self.assertRaises(ValueError):
                register_tool.register(self.row)
            self.assertEqual(len(registry.read()),1)

        def test_invalid_skill_and_missing_command(self):
            row = dict(self.row, skill_path='missing/SKILL.md',detect_cmd='missing-example-tool --version')
            del row['detect_path']
            registry.FILE.write_text(json.dumps([row]))
            report = doctor.Report()
            registry.audit(report)
            self.assertEqual({i['code'] for i in report.issues},{'BROKEN_TOOL_SKILL','MISSING'})
            self.assertFalse(report.result()['ok'])

        def test_empty_path_and_wrong_type_are_missing(self):
            row = dict(self.row,kind='asset_source',detect_path='$TEST_EMPTY_VAULT')
            with patch.dict(registry.os.environ,TEST_EMPTY_VAULT=''):
                self.assertFalse(registry.detected(row))
            self.assertFalse(registry.detected(dict(row,detect_path=str(registry.FILE))))
            self.assertTrue(registry.detected(dict(row,detect_path=str(registry.FILE.parent))))

        def test_failed_probe(self):
            with patch('shutil.which',return_value=sys.executable), patch('subprocess.run') as run:
                run.return_value.returncode = 1
                self.assertFalse(registry.detected({'detect_cmd':'demo --version'}))

        def test_invalid_and_unverified(self):
            for status in ('candidate','deprecated'):
                register_tool.register(dict(self.row,id=status,status=status))
            self.assertEqual(registry.section('spline polish',False)[1],'No matching verified tools.')
            with self.assertRaises(ValueError):
                register_tool.register(dict(self.row,kind='unexpected'))
            with self.assertRaises(ValueError):
                register_tool.register(dict(self.row,detect_cmd='bad; command'))
            self.assertEqual(len(registry.read()),2)
    return {'Milestones': Milestones, 'Registry': Registry}

for _cls_name, _cls_obj in _section_milestone_tools().items():
    _export = {'Milestones': 'Milestones', 'Registry': 'Registry'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_auto_loop():
    """The prompt picker: modes, weights, cooldown and the text of every prompt. The loop runner has its own tests in test_loop_runner.py."""
    import collections,contextlib,importlib,io,json,pathlib,re,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(root/'tools'),str(root/'exams'),str(root/'exams/twins')]
    import pick_random_prompt as P
    NONE=pathlib.Path('/no/such/history')
    class Picker(unittest.TestCase):
     @classmethod
     def setUpClass(k):
      k.data=P.load();real,memo=P.candidates,{} # hundreds of draws use the same tree, so each list of candidates is worked out once
      def once(branch='',exclude=(),mode='harden_draft',data=None):
       if data is not k.data:return real(branch,exclude,mode,data)
       key=branch,tuple(exclude),mode
       if key not in memo:memo[key]=real(branch,exclude,mode,data)
       return list(memo[key])
      P.candidates=once;k.addClassCleanup(setattr,P,'candidates',real)
     def log(s,rows):t=tempfile.NamedTemporaryFile('w',suffix='.jsonl',delete=False);s.addCleanup(pathlib.Path(t.name).unlink);t.write('\n'.join(x if isinstance(x,str) else json.dumps(x) for x in rows)+'\n');t.close();return pathlib.Path(t.name)
     def row(s,skill,outcome='pass'):return dict(skill=skill,mode='harden_draft',outcome=outcome)
     def draw(s,seed,**k):return P.draw(seed,**{'path':NONE,'data':s.data,**k})[1:3]
     def build(s,seed,**k):return P.build(seed,**{'path':NONE,'data':s.data,**k})
     def test_same_seed_same_prompt(s):
      h=s.log([s.row(P.candidates()[0][0],'timeout')]);A=[s.build(i,path=h) for i in range(12)];s.assertEqual(A,[P.build(i,path=h) for i in range(12)]);s.assertGreater(len({a[0] for a in A}),6)
     def test_every_mode_is_a_complete_prompt(s):
      Q={}
      for m in P.MODES:
       for seed in range(25):
        i,k,t=s.build(seed,mode=m);Q[m]=Q.get(m,'')+t;s.assertEqual(k,m);s.assertIn(i,s.data[1]);s.assertEqual(t.split('\n')[:3],['Skill: '+i,'Action: '+m,'']);s.assertNotRegex(t,r'\{\w+\}|  +\(|: \n');s.assertLess(len(t),6500)
        for w in ('exactly 1 read-only sub-agent','.claude/agents/skill-researcher.md','start no other','only one who edits files','Do not open or change harness/benchmarks.json','Tier A','--sync','Do not commit, push','about 12 minutes','never make a filler edit','exams/*.py','.gitignore','harness/verify.py','Skip the whole suite'):s.assertIn(w,t)
        for x in re.findall(r'(?<![\w./])(?:tools|harness|exams|training|docs|agents|tests)/[\w/.-]+\.(?:py|md|json)',t):s.assertTrue('NAME' in x or (root/x).exists(),x)
        for x in re.findall(r'tests\.(\w+)',t):s.assertTrue((root/f'tests/{x}.py').exists(),x)
      for m,W in dict(harden_draft=('units and axis','pass or fail limit','Top 3 Failure Modes'),dirty_repair=('_dirty.py','repair()','candidate','answer key'),style_triple_engine=('UCX_','-col','DirectX','left-handed','scale 1.0','R metal, G occlusion, B detail, A smoothness','no Mask Map slot','notify','variations','chain',*P.STYLES),adversarial_twin=("EXPECT = 'missed'",'just past the limit'),retrieval_drill=('--brief','drill.py --write','said_as','undo')).items():
       for w in W:s.assertIn(w,Q[m],m)
     def test_picks_only_work_that_is_left(s):
      C=P.candidates();s.assertTrue(C);t=s.data[0];kids={n['parent'] for n in t['nodes']}
      for m in P.MODES:x=P.candidates(mode=m,data=s.data);s.assertTrue(x);s.assertEqual(x,sorted(x));s.assertFalse({i for i,_ in x}&kids)
      for b,x in (('rigging','rigging-and-animation'),('Audio and music','audio-and-music')):s.assertTrue(all(i.split('/')[1]==x for i,_ in P.candidates(b)) and P.candidates(b))
      i=C[0][0];s.assertNotIn(i,[k for k,_ in P.candidates(exclude=[i])]);s.assertIsNone(P.shallow(dict(status='verified',concept='Under 5 cm.',test=''),True))
      for k in (dict(branch='no such branch'),dict(mode='style_triple_engine',branch='multiplayer'),dict(mode='dirty_repair',exclude=['game-dev/'+x for x in P.FAULTS.values()])):
       with s.assertRaisesRegex(SystemExit,'no skill left'):s.draw(1,**k)
      s.assertNotIn('style_triple_engine',{s.draw(i,branch='multiplayer')[0] for i in range(60)})
     def test_mode_weights(s):
      s.assertEqual(sum(P.MODES.values()),100);n=collections.Counter(s.draw(i)[0] for i in range(400))
      for m,w in P.MODES.items():s.assertAlmostEqual(n[m]/400,w/100,delta=.08,msg=m)
     def test_cooldown_and_its_limits(s):
      D=[i for i,_ in P.candidates(mode='dirty_repair',data=s.data)];h=s.log([s.row(i) for i in D[:10]]);got={s.draw(i,mode='dirty_repair',path=h)[1] for i in range(80)};s.assertEqual(got,set(D[10:]))
      few=s.log([s.row(D[0]),s.row(D[1]),s.row(D[2])]);left={s.draw(i,mode='dirty_repair',path=few,exclude=D[3:])[1] for i in range(20)};s.assertEqual(left,{D[0]}) # the window shrinks to 2; --exclude never gives way
      s.assertEqual({s.draw(i,mode='dirty_repair',path=few,exclude=D[1:])[1] for i in range(5)},{D[0]})
      free=s.log([s.row(D[0],o) for o in P.UNCOUNTED]);s.assertIn(D[0],{s.draw(i,mode='dirty_repair',path=free)[1] for i in range(80)})
     def test_weak_branches_come_up_more(s):
      a='game-dev/audio-and-music/x/y';share=lambda h:sum(P.domain(s.draw(i,mode='retrieval_drill',path=h)[1])=='audio-and-music' for i in range(300))
      weak,strong=share(s.log([s.row(a,'gate_fail')]*50)),share(s.log([s.row(a)]*50));s.assertGreater(weak,strong*1.8);s.assertGreater(share(s.log([s.row(a,'timeout')]*50+[s.row(a)]*50)),0)
     def test_bad_history_lines_are_ignored(s):
      h=s.log(['','{','[]','3','null','{"skill":5,"mode":"x","outcome":"pass"}','{"skill":"a/b","mode":"x","outcome":"new"}','{"skill":"odd","mode":"x","outcome":"timeout"}','{"skill":"a","mode":["x"],"outcome":"pass"}','[' *100000]);H,bad=P.history(h);s.assertEqual((len(H),bad),(1,8));s.build(1,path=h);s.assertEqual(P.history(NONE),([],0))
     def test_command_line(s):
      def run(*a):
       with contextlib.redirect_stdout(io.StringIO()) as o:P.main(['--seed','3','--history',str(NONE),*a])
       return o.getvalue()
      for old,new in P.ALIAS.items():s.assertEqual(run('--action',old,'--id'),run('--mode',new,'--id'));s.assertTrue(run('--action',old,'--id').strip().endswith(' '+new))
      x=run('--id').split()[0];s.assertNotEqual(run('--exclude',x,'--id').split()[0],x);s.assertNotEqual(run('--exclude',x,'--exclude','y','--id').split()[0],x);s.assertEqual(run().split('\n')[0],'Skill: '+x)
      with s.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):run('--mode','other')
     def test_tables_match_the_graders(s):
      import run,_dirty
      for a,K in P.OFFLINE.items():s.assertEqual(set(K),set(importlib.import_module('grade_'+a).GRADE),a)
      s.assertFalse({'models','animations','audio','video'}&set(P.OFFLINE));s.assertFalse(set(run.AREAS)-set(P.OFFLINE)-{'models','animations','audio','video'},'a new area is missing in OFFLINE')
      s.assertEqual(set(P.FAULTS),set(_dirty.POOL));s.assertEqual({'game-dev/'+x for x in P.FAULTS.values()},{i for i,_ in P.candidates(mode='dirty_repair',data=s.data)})
     def test_researcher_can_only_read(s):
      t=(root/'.claude/agents/skill-researcher.md').read_text();tools=next(l for l in t.split('\n') if l.startswith('tools:'));s.assertFalse(set(tools[6:].replace(' ','').split(','))-{'Read','Grep','Glob','WebSearch','WebFetch'});s.assertLessEqual(len(t),900);s.assertIn('agents/roles/',t)
    return {'Picker': Picker}

for _cls_name, _cls_obj in _section_auto_loop().items():
    _export = {'Picker': 'Picker'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_loop_dashboard():
    """The loop dashboard: right counts, no history, bad lines, and it changes nothing."""
    import contextlib,io,json,pathlib,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'tools'))
    import loop_dashboard as L
    def row(skill,mode,outcome,s):return json.dumps(dict(v=1,skill=skill,mode=mode,outcome=outcome,duration_s=s))
    class Dashboard(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.p=pathlib.Path(s.t.name)/'h.jsonl'
     def out(s,*a):
      with contextlib.redirect_stdout(io.StringIO()) as o:L.main(['--history',str(s.p),*a])
      return o.getvalue()
     def test_counts(s):
      s.p.write_text('\n'.join([row('g/a/1','harden_draft','pass',100),row('g/a/1','harden_draft','gate_fail',200),row('g/a/2','harden_draft','timeout',720),row('g/a/1','dirty_repair','noop',50),row('g/b/3','dirty_repair','violation',30),row('g/b/4','dirty_repair','agent_error',10),row('g/a/1','harden_draft','quota',5),row('g/a/1','harden_draft','interrupted',5),row('g/a/9','harden_draft','rate_limited',5),row('g/c/5','retrieval_drill','pass','slow'),'{broken','','[1]'])+'\n')
      before=s.p.read_bytes();r=json.loads(s.out('--json'));s.assertEqual([r[k] for k in ('runs','pass','fail','timeout','other','skipped_lines')],[10,2,4,1,3,2]);s.assertEqual(r['pass_rate'],.286);s.assertEqual(r['modes']['harden_draft'],dict(runs=3,passed=1,pass_rate=.333,average_s=340.0));s.assertEqual(r['modes']['dirty_repair']['average_s'],30.0);s.assertIsNone(r['modes']['retrieval_drill']['average_s']);s.assertEqual(r['modes']['adversarial_twin'],dict(runs=0,passed=0,pass_rate=None,average_s=None))
      s.assertEqual(r['failing_skills'],[dict(skill='g/a/1',failures=2),dict(skill='g/a/2',failures=1),dict(skill='g/b/3',failures=1),dict(skill='g/b/4',failures=1)]);t=s.out();s.assertIn('pass 2, fail 4, timeout 1, other 3. Pass rate 29%',t);s.assertIn('n/a',t);s.assertIn('Skipped 2 unusable lines',t);s.assertEqual(s.p.read_bytes(),before)
     def test_top_five_only(s):s.p.write_text('\n'.join(row(f'g/a/{i}','harden_draft','timeout',1) for i in range(8)));s.assertEqual(len(L.report(s.p)['failing_skills']),5)
     def test_no_history(s):
      r=json.loads(s.out('--json'));s.assertEqual((r['found'],r['runs'],r['pass_rate']),(False,0,None));s.assertIn('No history yet',s.out());s.assertFalse(s.p.exists())
     def test_skill_counts(s):
      c=json.loads((root/'training/suite/concepts.json').read_text());r=L.report(s.p);s.assertEqual(r['verified'],sum(v['status']=='verified' for v in c.values()));s.assertEqual(r['verified']+r['draft'],len(c));s.assertEqual(r['skills'],len(json.loads((root/'training/suite/tree.json').read_text())['nodes'])-1)
    return {'Dashboard': Dashboard}

for _cls_name, _cls_obj in _section_loop_dashboard().items():
    _export = {'Dashboard': 'Dashboard'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_loop_runner():
    """tools/run_auto_loop.sh in throwaway repositories, with a mock agent, stand-in agent programs and stand-in checks. No real agent is started."""
    import json,os,pathlib,shutil,signal,subprocess,tempfile,time,unittest
    root=pathlib.Path(__file__).resolve().parent.parent
    KEYS={'v','session','agent','mode','skill','domain','reason','started','run','seed','duration_s','agent_s','gate_s','retries','files_changed','deleted_lines','verified','playbook','commit','rescue_ref','outcome'}
    PICK='''import sys
a=sys.argv;n=a[a.index('--seed')+1];m=a[a.index('--mode')+1] if '--mode' in a else 'harden_draft'
assert a[a.index('--history')+1]=='logs/loop_history.jsonl'
print(f'Skill: game-dev/rigging/s{n}\\nAction: {m}\\n\\nexcluded {a.count("--exclude")}')
'''
    AUDIT="import pathlib,sys\nbad='mock line' in pathlib.Path('training/suite/README.md').read_text() or pathlib.Path('bad').exists()\nprint('AUDIT BROKEN' if bad else 'audit fine')\nsys.exit(bad)\n"
    FILES={'tools/pick_random_prompt.py':PICK,'tools/audit_repository.py':AUDIT,'harness/verify.py':'','harness/gate.py':'','harness/sync.py':'','harness/benchmarks.json':'{}\n','harness/playbook.json':json.dumps(dict(lessons=[dict(id='a'),dict(id='b')])),
     'training/suite/concepts.json':json.dumps({'s1':dict(status='verified'),'s2':dict(status='verified'),'s3':dict(status='draft')},indent=1),'training/suite/README.md':'suite\n','docs/big.md':'line\n'*3000,'exams/run.py':'','exams/twins/one.py':'',
     'tests/__init__.py':'','tests/test_x.py':'import unittest\nclass T(unittest.TestCase):\n def test_a(s):pass\n','.gitignore':'__pycache__/\n*.so\nlogs/\nmine/\n'}
    @unittest.skipUnless(shutil.which('bash') and shutil.which('git') and os.name=='posix','bash or git not available')
    class Runner(unittest.TestCase):
     def setUp(s):
      t=tempfile.TemporaryDirectory(ignore_cleanup_errors=True);s.addCleanup(t.cleanup);s.d=pathlib.Path(t.name).resolve();s.r=s.d/'repo';s.bin=s.d/'bin';s.bin.mkdir()
      for k,v in {**FILES,'tools/run_auto_loop.sh':(root/'tools/run_auto_loop.sh').read_text()}.items():p=s.r/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v)
      s.env={**{k:v for k,v in os.environ.items() if not k.startswith(('GIT_','LOOP_','MAX_')) and k not in ('ITER_TIMEOUT','GATE_TIMEOUT','AGENT_MODE','AGENT_ARGS','MODE','BRANCH','SEED')},'PATH':f"{s.bin}:{os.environ['PATH']}",'HOME':str(s.d),'LOOP_BACKOFF':'0 0 0','GIT_CONFIG_NOSYSTEM':'1'}
      s.git('init','-q','-b','mock-work');s.git('config','loop.mock','true');s.git('add','-A');s.git('commit','-qm','start');s.start=s.head()
     def git(s,*a):return subprocess.run(['git','-c','user.name=t','-c','user.email=t@localhost',*a],cwd=s.r,check=True,capture_output=True,text=True,env=s.env).stdout.strip()
     def head(s):return s.git('rev-parse','HEAD')
     def loop(s,*a,**env):
      r=subprocess.run(['bash','tools/run_auto_loop.sh','--seed','1',*a],cwd=s.r,capture_output=True,text=True,env={**s.env,**env},timeout=60);return r.returncode,r.stdout+r.stderr
     def mock(s,plan,*a,runs=None,**env):return s.loop('--mock-agent','--runs',str(runs or plan.count(',')+1),*a,LOOP_MOCK_PLAN=plan,**env)
     def tool(s,name,text):p=s.bin/name;p.write_text('#!/usr/bin/env bash\n'+text+'\n');p.chmod(0o755)
     def agent(s,text,name='codex'):s.tool(name,f'cat > "{s.d}/stdin"; printf "%s\\n" "$@" > "{s.d}/args"; n=$(cat "{s.d}/n" 2>/dev/null || echo 0); echo $((n+1)) > "{s.d}/n"\n'+text)
     def calls(s):return int((s.d/'n').read_text()) if (s.d/'n').exists() else 0
     def rows(s):
      p=s.r/'logs/loop_history.jsonl';R=[json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []
      for r in R:
       s.assertEqual(set(r),KEYS);s.assertEqual((r['v'],r['domain']),(1,'rigging'));s.assertRegex(r['started'],r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
       for k in ('run','seed','duration_s','agent_s','gate_s','retries','files_changed','deleted_lines','verified','playbook'):s.assertIs(type(r[k]),int,k);s.assertGreaterEqual(r[k],0)
       s.assertEqual(r['reason']=='',r['outcome']=='pass');s.assertEqual(r['commit'] is not None,r['outcome']=='pass')
      return R
     def outcomes(s):return [r['outcome'] for r in s.rows()]
     def clean(s,head=None):s.assertEqual(s.git('status','--porcelain','--untracked-files=all'),'');s.assertEqual(s.head(),head or s.start);s.assertFalse((s.r/'logs/loop.lock').exists())
     def failure(s):return (s.r/'logs/last_failure.log').read_text()

     def test_every_mock_outcome(s):
      c,o=s.mock('pass,gatefail,protected,commit,shrink,manyfiles,manydeletes,says429,noop',MAX_FAILS='9');s.assertEqual(c,0,o);R=s.rows()
      s.assertEqual([r['outcome'] for r in R],['pass','gate_fail']+['violation']*5+['pass','noop'],o)
      for i,w in ((2,'protected file'),(3,'own commit'),(4,'verified skills fell from 2 to 1'),(5,'limit is 25'),(6,'deleted 3000 lines')):s.assertIn(w,R[i]['reason'])
      s.assertEqual([r['files_changed'] for r in R],[1,2,1,1,1,26,1,1,0]);s.assertTrue(all((r['verified'],r['playbook'])==(2,2) for r in R))
      s.assertEqual([r['rescue_ref'] is not None for r in R],[False]+[True]*6+[False,False]);s.clean(R[7]['commit'])
      s.assertEqual(s.git('log','--format=%s').split('\n'),['[MOCK] Auto loop harden_draft: s8','[MOCK] Auto loop harden_draft: s1','start'])
      t=(s.r/'logs/loop_summary.md').read_text()
      for x in (o,t):s.assertIn('git diff $(cat logs/session_start_sha)..HEAD --stat',x);s.assertIn('pass 2. gate_fail 1. violation 5. noop 1.',x)
      s.assertEqual((s.r/'logs/session_start_sha').read_text().strip(),s.start);s.assertEqual((s.r/'logs/session_baseline').read_text(),'verified=2 playbook=2\n')
     def test_failure_log_and_recovery(s):
      c,o=s.mock('gatefail','--max-fails','1');s.assertEqual(c,1,o);s.clean();r=s.rows()[0]['rescue_ref'];f=s.failure()
      for w in ('outcome: gate_fail','AUDIT BROKEN','+mock line','+++ b/mock_new.txt',f'git restore --source={r} -- PATH'):s.assertIn(w,f)
      s.assertFalse((s.r/'mock_new.txt').exists());s.git('restore','--source='+r,'--','mock_new.txt');s.assertEqual((s.r/'mock_new.txt').read_text(),'new\n')
     def test_stops_after_failures_in_a_row_and_pass_resets(s):
      c,o=s.mock('gatefail,noop,pass,gatefail,protected,noop,pass');s.assertEqual(c,1,o);s.assertEqual(s.outcomes(),['gate_fail','noop','pass','gate_fail','violation','noop']);s.assertIn('3 failures in a row',o)
     def test_timeout_also_ends_the_children(s):
      s.agent(f'echo part > part.txt; sleep 77 & echo $! > "{s.d}/child"; wait')
      for broken in (False,True): # True: no usable timeout program, so the Python fallback works
       if broken:s.tool('timeout','exit 1');s.tool('gtimeout','exit 1')
       c,o=s.loop('--runs','1',ITER_TIMEOUT='1');s.assertEqual(c,0,o);s.assertEqual(s.outcomes()[-1],'timeout');s.clean();s.assertIn('+part',s.failure());s.assertFalse(s.running(int((s.d/'child').read_text())))
      (s.bin/'timeout').unlink();s.assertEqual(s.mock('timeout',ITER_TIMEOUT='1')[0],0);s.assertEqual(s.outcomes()[-1],'timeout')
     def running(s,pid):
      try:return pathlib.Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[0]!='Z' if os.path.isdir('/proc/self') else not os.kill(pid,0)
      except OSError:return False
     def test_rate_limit_retries_without_a_failure(s):
      c,o=s.mock('ratelimit,ratelimit,pass',runs=1);s.assertEqual(c,0,o);R=s.rows();s.assertEqual([(r['outcome'],r['retries']) for r in R],[('pass',2)])
      c,o=s.mock('ratelimit',runs=5);s.assertEqual(c,75,o);R=s.rows();s.assertEqual(len(R),2);s.assertEqual((R[1]['outcome'],R[1]['retries']),('rate_limited',3));s.assertIn('rate_limited 1.',o);s.clean(R[0]['commit'])
     def test_only_real_limit_messages_count(s):
      F=[('codex','echo "API Error: 429"; exit 1','agent_error'),('codex','echo "read about rate limits and error 429" >&2; exit 1','agent_error'),('codex','echo "exceeded retry limit, last status: 429 Too Many Requests" >&2; exit 1','rate_limited'),
       ('claude','echo "API Error: 529 overloaded"; exit 1','rate_limited'),('claude','echo "You\'ve hit your session limit"; exit 1','quota'),('gemini','echo RESOURCE_EXHAUSTED >&2; seq 30 >&2; exit 1','agent_error')]
      for name,text,want in F:s.agent(text,name);c,o=s.loop('--runs','1','--agent',name);s.assertEqual(s.outcomes()[-1],want,o);s.assertEqual(c,0 if want=='agent_error' else 75,o)
      s.agent('echo half > half.txt; echo ECONNRESET >&2; exit 1');s.loop('--runs','1');r=s.rows()[-1]['rescue_ref'];s.assertEqual(s.git('show',r+':half.txt'),'half');s.assertEqual(s.git('show',r+'-try1:half.txt'),'half');s.clean()
     def test_real_command_lines(s):
      s.git('switch','-qc','work')
      W={'codex':['exec','--sandbox','workspace-write','--model','x','-'],'claude':['-p','--permission-mode','acceptEdits','--strict-mcp-config'],'gemini':['--approval-mode','auto_edit','--model','x','-p']}
      for name,want in W.items():
       s.agent('echo $n > "note_$n.txt"',name);s.git('commit','-q','--allow-empty','-m',name);c,o=s.loop('--runs','1','--agent',name,'--mode','dirty_repair',AGENT_ARGS='--model x');s.assertEqual(c,0,o);A=(s.d/'args').read_text().split('\n')
       s.assertEqual(A[:len(want)],want);s.assertNotRegex(' '.join(A),'dangerous|bypass|yolo|full-access');s.assertTrue((s.d/'stdin').read_text().startswith('Skill: game-dev/rigging/s1\nAction: dirty_repair\n\n'))
       s.assertEqual((s.rows()[-1]['outcome'],s.rows()[-1]['agent'],s.git('log','-1','--format=%s')),('pass',name,'Auto loop dirty_repair: s1'))
       (s.d/'n').write_text(str(s.calls()+10))
      s.assertIn('Agent(skill-researcher)','' if name!='gemini' else (root/'tools/run_auto_loop.sh').read_text())
      for x in ('--dangerously-skip-permissions','--yolo','-y','--sandbox danger-full-access'):s.assertEqual(s.loop(AGENT_ARGS=x)[0],2)
     def test_protected_paths(s):
      B=['echo x > harness/benchmarks.json','echo x >> tests/test_x.py','echo pass > harness/gate.py','echo "*.z" > docs/.gitignore','echo > tools/json.py','mkdir json; echo > json/__init__.py','echo 1 >> exams/run.py','mkdir -p local_pc; echo > local_pc/a','echo > docs/AGENTS.md','rm tools/audit_repository.py','echo "{" > docs/x.json','echo x > exams/twins/two.py; echo 2 >> exams/twins/one.py']
      s.agent('case $n in\n'+'\n'.join(f'{i}) {b};;' for i,b in enumerate(B))+'\nesac');c,o=s.loop('--runs',str(len(B)),MAX_FAILS='99');s.assertEqual(c,0,o);R=s.rows();s.assertEqual(len(R),len(B))
      for b,r in zip(B[:-1],R):s.assertEqual(r['outcome'],'violation',b);s.assertRegex(r['reason'],'invalid JSON' if '{' in b else 'protected')
      s.assertEqual(R[-1]['outcome'],'pass');s.clean(R[-1]['commit'])
      s.agent('echo SEALED > harness/benchmarks.json');s.loop('--runs','1');s.assertNotIn('SEALED',s.failure());s.clean(R[-1]['commit'])
      s.agent('echo "*" > docs/.gitignore; echo x > docs/hidden');c,o=s.loop();s.assertEqual(c,1,o);s.assertIn('Nothing was undone',s.failure()) # an ignore file that hides itself and other work
     def test_changed_git_state_stops_without_undo(s):
      for b,w in (('echo x > mine.txt; git config core.fsmonitor /bin/false','Git settings'),('echo x > mine.txt; echo x > .git/hooks/pre-commit','hooks'),('echo x > mine.txt; echo > tools/json.so','ignored program')):
       s.agent(b);c,o=s.loop();s.assertEqual(c,1,o);s.assertIn(w,o);s.assertIn('Nothing was undone',o);s.assertTrue((s.r/'mine.txt').exists());(s.r/'mine.txt').unlink();s.git('config','--unset-all','core.fsmonitor') if 'fsm' in b else None;s.assertFalse((s.r/'logs/loop.lock').exists())
      (s.r/'tools/json.so').unlink();s.assertEqual(s.calls(),3)
      c,o=s.mock('branch,pass');s.assertEqual(c,1,o);s.assertEqual(s.git('branch','--show-current'),'mock-other');s.assertTrue((s.r/'mock_branch.txt').exists());s.assertEqual(s.outcomes()[-1],'violation')
     def test_changes_during_the_checks(s):
      s.git('config','loop.x','1');(s.r/'harness/verify.py').write_text("open('late.txt','w').write('x')\n");s.git('commit','-qam','v');s.start=s.head()
      c,o=s.mock('pass');s.assertEqual(s.rows()[0]['outcome'],'violation',o);s.assertIn('while the checks ran',o);s.clean()
      (s.r/'harness/verify.py').write_text('import time;time.sleep(30)\n');s.git('commit','-qam','v');s.start=s.head();c,o=s.mock('pass',GATE_TIMEOUT='1');s.assertEqual(s.outcomes()[-1],'gate_fail');s.assertIn('longer than 1 s',o);s.clean()
     def test_stop_file(s):
      s.agent('echo $n > note.txt; mkdir -p logs; touch logs/STOP_LOOP');c,o=s.loop('--runs','5');s.assertEqual((c,s.calls()),(0,1),o);s.assertIn('STOP_LOOP was found',o);s.assertIn('Review:',o);s.assertFalse((s.r/'logs/STOP_LOOP').exists())
      s.agent('touch logs/STOP_LOOP; echo ETIMEDOUT >&2; exit 1');t=time.time();c,o=s.loop('--runs','5',LOOP_BACKOFF='50 50 50');s.assertEqual((c,s.outcomes()[-1]),(0,'rate_limited'),o);s.assertLess(time.time()-t,20)
     def test_session_deadline(s):
      s.agent('echo $n > note.txt');s.tool('date',f'if [ "$*" = +%s ]; then echo $((1000+100*$(cat "{s.d}/n" 2>/dev/null || echo 0))); else exec /usr/bin/env PATH=/usr/bin:/bin date "$@"; fi')
      c,o=s.loop('--runs','9',MAX_SESSION_MINUTES='3');s.assertEqual((c,s.calls()),(0,2),o);s.assertIn('session time of 3 minutes is used up',o)
     def test_lock(s):
      (s.r/'logs').mkdir();L=s.r/'logs/loop.lock';u=os.uname();dead=subprocess.Popen(['true']);dead.wait();s.agent('echo x > n.txt')
      line=lambda pid,host=u.nodename,sys=u.sysname:f'pid={pid} host={host} uname={sys} start=2026-01-01T00:00:00Z\n'
      for t in ('',line(os.getpid()),line(dead.pid,'elsewhere'),line(dead.pid,sys='MINGW64_NT'),'junk\n'):L.write_text(t);c,o=s.loop('--runs','1');s.assertEqual(c,1,o);s.assertIn('another loop holds',o);s.assertEqual(L.read_text(),t)
      s.assertEqual(s.calls(),0);L.write_text(line(dead.pid));c,o=s.loop('--runs','1');s.assertEqual((c,s.calls()),(0,1),o);s.assertIn('took over',o);s.assertFalse(L.exists());s.assertFalse((s.r/'logs/loop.lock.reclaim').exists())
     def test_refusals(s):
      s.agent('echo x > n.txt');no=lambda w,*a,**e:s.assertRegex('%d %s'%s.loop(*a,**e),r'^1 refused: .*'+w)
      (s.r/'new.txt').write_text('mine');no('changes first');s.assertEqual((s.r/'new.txt').read_text(),'mine');(s.r/'new.txt').unlink()
      for b in ('main','master','learned/latest'):s.git('switch','-qc',b);no('work branch');no('work branch','--dry-run')
      s.git('switch','-q','--detach');no('detached');s.git('switch','-qc','work');no('mock-','--mock-agent');s.git('switch','-q','mock-work')
      s.git('config','loop.mock','false');no('loop.mock','--mock-agent');s.git('config','loop.mock','true');s.git('remote','add','o','/nowhere');no('remotes','--mock-agent')
      (s.r/'.git/MERGE_HEAD').write_text(s.start+'\n');no('in progress');(s.r/'.git/MERGE_HEAD').unlink();shutil.rmtree(s.r/'logs');(s.r/'logs').symlink_to(s.d);no('symbolic');(s.r/'logs').unlink()
      (s.r/'.gitignore').write_text('other\n');s.git('commit','-qam','i');no('not in .gitignore');s.assertEqual(s.calls(),0)
      for a in (['--agent','other'],['--runs','x'],['--runs','0'],['--runs'],['--mode','spec'],['--what']):s.assertEqual(s.loop(*a)[0],2,a)
      for v in ('0 0','a 0 0','* * *','0 0 -1'):s.assertEqual(s.loop(LOOP_BACKOFF=v)[0],2,v)
     def test_signal(s):
      for sig in (signal.SIGTERM,signal.SIGINT):
       s.agent(f'echo half > half.txt; sleep 88 & echo $! > "{s.d}/child"; touch "{s.d}/ready"; wait');(s.d/'ready').unlink(missing_ok=True)
       p=subprocess.Popen(['bash','tools/run_auto_loop.sh'],cwd=s.r,env=s.env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,preexec_fn=lambda:signal.signal(signal.SIGINT,signal.SIG_DFL)) # tests started in the background inherit an ignored Ctrl-C, which bash cannot take back
       for _ in range(200):
        if (s.d/'ready').exists():break
        time.sleep(.05)
       p.send_signal(sig);o=p.communicate(timeout=30)[0];s.assertEqual(p.returncode,130,o);r=s.rows()[-1];s.assertEqual(r['outcome'],'interrupted');s.clean();s.assertEqual(s.git('show',r['rescue_ref']+':half.txt'),'half');s.assertFalse(s.running(int((s.d/'child').read_text())))
     def test_ignored_files_survive(s):
      (s.r/'mine').mkdir();(s.r/'mine/save.txt').write_text('keep');s.mock('gatefail,commit,manyfiles');s.clean();s.assertEqual((s.r/'mine/save.txt').read_text(),'keep');s.assertFalse((s.r/'mock_many').exists())
     def test_dry_run_writes_nothing(s):
      (s.r/'mine.txt').write_text('keep');L=lambda:sorted((str(p),p.stat().st_mtime_ns) for p in s.r.rglob('*') if '.git' not in p.parts);before=L()
      c,o=s.loop('--dry-run','--runs','3');s.assertEqual((c,o.count('Skill: ')),(0,3),o);s.assertIn('excluded 1',o);s.assertEqual(L(),before)
    return {'Runner': Runner}

for _cls_name, _cls_obj in _section_loop_runner().items():
    _export = {'Runner': 'Runner'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
