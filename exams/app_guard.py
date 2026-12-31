"""One rule set for every program that uses the graphics card: Unreal, Blender, Godot and Unity.
1. No window: the headless flags are added when a caller forgets them, and the windowed Unreal binary is refused.
2. One at a time: nothing starts while another one of these programs is open on this computer.
3. No relaunch loops: one retry after an error, then every further start of that program is refused.
4. One Blender: all scripts of a run go to a single background Blender (exams/blender_worker.py).
A refusal is AppBlocked. Report it and ask the user; never work around it and never close a program the user opened.
Usage: app_guard.py [--check]     lists the programs that are open now and starts nothing; --check: exit 1 if there is one"""
import atexit,csv,io,json,os,pathlib,re,secrets,socket,subprocess,sys,tempfile
H=pathlib.Path(__file__).resolve().parent
FLAGS={'blender':('--background',),'godot':('--headless',),'unity':('-batchmode','-nographics'),'unreal':('-nullrhi','-unattended')}
SAME={'--background':('-b','--background')} # other spellings of a flag
PROCESS={'unreal':re.compile(r'unrealeditor.*',re.I),'blender':re.compile(r'blender([-_. ]?\d.*)?',re.I),'unity':re.compile(r'unity',re.I),'godot':re.compile(r'godot.*',re.I)}
RETRIES=1
GPU=re.compile(r'DXGI_ERROR_DEVICE|device (was )?(lost|removed|hung)|VK_ERROR_DEVICE_LOST|out of (video|device|gpu) memory|VK_ERROR_OUT_OF_DEVICE_MEMORY|CUDA out of memory',re.I)
OWN=set() # process ids this run started itself
FAILED={} # app: errors so far
class AppBlocked(RuntimeError):
 """The program was not started. Stop and ask the user."""
def stem(name):n=re.split(r'[\\/]',str(name))[-1];return n[:-4] if n.lower().endswith('.exe') else n
def app_of(exe):
 """Which guarded program a command starts, or None. A Python that carries bpy counts as Blender."""
 n=stem(exe);bpy=os.environ.get('BLENDER_PYTHON')
 if bpy and str(exe)==bpy or re.search(r'[\\/]bpy[\\/]bin[\\/]python',str(exe)):return 'blender'
 return next((a for a,p in PROCESS.items() if p.fullmatch(n)),None)
def headless(app,cmd):
 """The command with its no-window flags. Text after -- belongs to the script, so a flag there does not count."""
 cmd=[str(c) for c in cmd]
 if 'python' in stem(cmd[0]).lower():return cmd # bpy as a module never opens a window
 if app=='unreal' and not stem(cmd[0]).lower().startswith('unrealeditor-cmd'):raise AppBlocked(f'{stem(cmd[0])} opens a window; automated checks use UnrealEditor-Cmd or the open editor over MCP')
 own=[c.lower() for c in (cmd[:cmd.index('--')] if '--' in cmd else cmd)];need=[f for f in FLAGS[app] if not set(SAME.get(f,(f,)))&set(own)]
 return cmd+need if app=='unreal' else [cmd[0],*need,*cmd[1:]]
def _win_processes():
 import ctypes
 from ctypes import wintypes
 class PE32(ctypes.Structure):
  _fields_=[('dwSize',wintypes.DWORD),('cntUsage',wintypes.DWORD),('th32ProcessID',wintypes.DWORD),('th32DefaultHeapID',ctypes.c_size_t),('th32ModuleID',wintypes.DWORD),('cntThreads',wintypes.DWORD),('th32ParentProcessID',wintypes.DWORD),('pcPriClassBase',ctypes.c_long),('dwFlags',wintypes.DWORD),('szExeFile',wintypes.WCHAR*260)]
 k=ctypes.windll.kernel32;k.CreateToolhelp32Snapshot.restype=wintypes.HANDLE;h=k.CreateToolhelp32Snapshot(2,0)
 if h in (None,-1,wintypes.HANDLE(-1).value):raise OSError('CreateToolhelp32Snapshot failed')
 try:
  e=PE32();e.dwSize=ctypes.sizeof(PE32);L=[]
  if k.Process32FirstW(wintypes.HANDLE(h),ctypes.byref(e)):
   while True:
    L.append((e.szExeFile,int(e.th32ProcessID)))
    if not k.Process32NextW(wintypes.HANDLE(h),ctypes.byref(e)):break
  return L
 finally:k.CloseHandle(wintypes.HANDLE(h))
def processes():
 """(name, process id) of everything running. An unreadable list is an AppBlocked, never an empty list."""
 try:
  if os.name=='nt':
   try:L=_win_processes()
   except OSError:
    r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,text=True,errors='replace',timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));L=[(x[0],int(x[1])) for x in csv.reader(io.StringIO(r.stdout)) if len(x)>1 and x[1].isdigit()]
  elif pathlib.Path('/proc/self/stat').exists():
   L=[]
   for p in pathlib.Path('/proc').glob('[0-9]*/stat'):
    try:t=p.read_text(errors='replace')
    except OSError:continue # it ended meanwhile
    if t[t.rindex(')')+2]!='Z':L.append((t[t.index('(')+1:t.rindex(')')],int(p.parent.name)))
  else:
   r=subprocess.run(['ps','-axo','pid=,comm='],capture_output=True,text=True,errors='replace',timeout=20);L=[(x.split(None,1)[1],int(x.split()[0])) for x in r.stdout.splitlines() if len(x.split())>1]
 except (OSError,subprocess.SubprocessError,ValueError) as e:raise AppBlocked(f'cannot list the running programs ({type(e).__name__}), so nothing is started')
 if not L:raise AppBlocked('the list of running programs is empty, so nothing is started')
 return L
def running():
 """[(app, process name, process id)] of guarded programs that this run did not start."""
 return [(a,stem(n),i) for n,i in processes() if i not in OWN for a,p in PROCESS.items() if p.fullmatch(stem(n))]
def check(app):
 """Raise AppBlocked unless this app may start now."""
 if FAILED.get(app,0)>RETRIES:raise AppBlocked(f'{app} failed {FAILED[app]} times, the limit is {RETRIES} retry; ask the user before starting it again')
 r=running()
 if r:raise AppBlocked(f"{app} not started: {', '.join(f'{n} (process {i})' for _,n,i in r)} is already open; use that one or ask the user to close it")
def failed(app):FAILED[app]=FAILED.get(app,0)+1
def broke(code,text=''):
 """Did the program itself break (time limit, crash, graphics card)? A check that only reports a failure did not."""
 return code==124 or code<0 or code>=0xC0000000 or bool(GPU.search(text or ''))
def run(cmd,app=None,timeout=300,**k):
 """Start a guarded program once, without a window; returns (exit code, text). Blender scripts go to the one open session."""
 app=app or app_of(cmd[0]);cmd=headless(app,cmd);job=blender_job(cmd) if app=='blender' and not set(k)-{'cwd'} else None
 if job:return SESSION.run(cmd[0],*job,timeout=timeout,cwd=k.get('cwd'))
 if app=='blender':SESSION.close() # never two at once
 check(app)
 try:
  p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),**k)
 except OSError:failed(app);raise
 OWN.add(p.pid)
 try:
  o,e=p.communicate(timeout=timeout);code,text=p.returncode,o+e
 except subprocess.TimeoutExpired:p.kill();p.communicate();code,text=124,f'stopped after {timeout} s'
 finally:OWN.discard(p.pid)
 if broke(code,text):failed(app)
 return code,text
def blender_job(cmd):
 """(script, arguments) when the command only runs one script in an empty Blender, else None."""
 a=list(cmd[1:])
 if 'python' in stem(cmd[0]).lower():return (a[0],a[1:]) if a and a[0].endswith('.py') else None
 own,rest=(a[:a.index('--')],a[a.index('--'):]) if '--' in a else (a,[]);script=None
 while own:
  x=own.pop(0)
  if x in ('-b','--background','--factory-startup'):continue
  if x=='--python-exit-code' and own:own.pop(0);continue
  if x in ('-P','--python') and own and script is None:script=own.pop(0);continue
  return None
 return (script,rest) if script else None
class Blender:
 """The single background Blender of this run. It starts with the first script and ends with the run."""
 def __init__(s):s.p=s.c=s.f=s.log=s.exe=None;s.starts=0
 def open(s,exe):
  if s.p and s.p.poll() is None and s.exe==exe:return
  s.close();check('blender');srv=socket.create_server(('127.0.0.1',0));srv.settimeout(90);key=secrets.token_hex(16);w=str(H/'blender_worker.py');s.log=tempfile.TemporaryFile();a=[exe,w] if 'python' in stem(exe).lower() else [exe,'--background','--factory-startup','--python',w]
  try:
   s.p=subprocess.Popen(a,stdin=subprocess.DEVNULL,stdout=s.log,stderr=subprocess.STDOUT,env=dict(os.environ,GDK_WORKER=f'{srv.getsockname()[1]}:{key}'),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));OWN.add(s.p.pid);s.exe=exe;s.starts+=1
   s.c,_=srv.accept();s.c.settimeout(20);s.f=s.c.makefile('rwb')
   if s.f.readline().decode().strip()!=key:raise OSError('wrong key')
  except OSError as e:failed('blender');t=s.tail();s.close();raise RuntimeError(f'Blender did not start its worker ({type(e).__name__}) {t}')
  finally:srv.close()
 def tail(s):
  try:s.log.seek(0);return s.log.read().decode('utf-8','replace')[-400:]
  except (OSError,ValueError,AttributeError):return ''
 def run(s,exe,script,args,timeout=300,cwd=None):
  cwd=str(cwd or os.getcwd());s.open(exe)
  try:s.c.settimeout(timeout);s.f.write(json.dumps(dict(script=str(pathlib.Path(cwd,script)),args=[str(x) for x in args],cwd=cwd)).encode()+b'\n');s.f.flush();l=s.f.readline()
  except TimeoutError:failed('blender');s.p.kill();s.close();return 124,f'stopped after {timeout} s'
  except OSError:l=b''
  if not l:
   t=s.tail()
   try:code=s.p.wait(10)
   except subprocess.TimeoutExpired:code=1
   failed('blender');s.close();return code or 1,'Blender ended during the script. '+t
  r=json.loads(l)
  if GPU.search(r['text']):failed('blender')
  return r['code'],r['text']
 def close(s):
  for x in (s.f,s.c):
   try:x and x.close()
   except OSError:pass
  if s.p:
   try:s.p.wait(5) # it ends by itself when the connection closes
   except subprocess.TimeoutExpired:s.p.kill();s.p.wait()
   OWN.discard(s.p.pid)
  if s.log:s.log.close()
  s.p=s.c=s.f=s.log=s.exe=None
SESSION=Blender();atexit.register(SESSION.close)
if __name__=='__main__':
 try:r=running()
 except AppBlocked as e:raise SystemExit(f'BLOCKED {e}')
 print('\n'.join(f'OPEN {a}: {n} (process {i})' for a,n,i in r) or 'none of Unreal, Blender, Godot, Unity is open');raise SystemExit(bool(r) and '--check' in sys.argv)
