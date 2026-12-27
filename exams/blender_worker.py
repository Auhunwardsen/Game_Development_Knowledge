"""Runs inside the one background Blender of a test run. app_guard.py sends one script at a time over a local connection; when it closes, Blender ends."""
import contextlib,io,json,os,pathlib,runpy,socket,sys,traceback
def job(j):
 """Run a script as if Blender had just started with it; returns its exit code and everything it printed."""
 import bpy
 out=io.StringIO();code=0;argv,path,cwd=sys.argv,sys.path[:],os.getcwd();home=pathlib.Path(j['script']).resolve().parent
 try:
  with contextlib.redirect_stdout(out),contextlib.redirect_stderr(out):
   try:
    bpy.ops.wm.read_factory_settings(use_empty=False);os.chdir(j['cwd']);sys.argv=[j['script'],*j['args']];sys.path.insert(0,str(home));runpy.run_path(j['script'],run_name='__main__')
   except SystemExit as e:
    code=e.code if type(e.code) is int else int(e.code is not None)
    if type(e.code) is str:print(e.code)
   except BaseException:traceback.print_exc();code=1
 finally:
  sys.argv,sys.path[:]=argv,path;os.chdir(cwd)
  for n,m in list(sys.modules.items()): # the next script may bring its own file of the same name
   f=getattr(m,'__file__',None)
   if n!='__main__' and f and pathlib.Path(f).parent==home:del sys.modules[n]
 return dict(code=code,text=out.getvalue())
def main():
 port,key=os.environ.pop('GDK_WORKER').split(':')
 with socket.create_connection(('127.0.0.1',int(port)),timeout=20) as c:
  c.settimeout(None);f=c.makefile('rwb');f.write(key.encode()+b'\n');f.flush()
  for l in f:f.write(json.dumps(job(json.loads(l))).encode()+b'\n');f.flush()
if __name__=='__main__':
 try:main()
 except OSError:pass # the test run ended first
