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
if __name__=='__main__':unittest.main()
