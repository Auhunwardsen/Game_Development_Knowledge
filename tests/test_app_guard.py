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
if __name__=='__main__':unittest.main()
