"""Audio realism: fresh briefs with twins, hand-made sounds, states that are never a silent pass, broken input, and the golden sounds."""
import json,pathlib,subprocess,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('exams','tools')]
import grade_audio_realism as G,make_audio_realism as M,resolve_spec as S
GOLD=root/'exams/golden/fps_slice';SR=48000
KIND=dict(shot='ballistic_weapon',reload='mechanical_foley_sequence',engine='engine_acceleration',bird='organic_ambient_bio',toy='toy_arcade_sfx')
t=lambda s:np.arange(int(s*SR))/SR
num=lambda k,s=3:M.numbers('audio_'+k,np.random.default_rng(s))
class Case(unittest.TestCase):
 def setUp(s):q=tempfile.TemporaryDirectory();s.addCleanup(q.cleanup);s.d=pathlib.Path(q.name);s.r=np.random.default_rng(7)
 def judge(s,x,kind,sr=SR,bits=16,**k):f=s.d/'x.wav';M.write(f,x/max(abs(x).max(),1e-9)*.9,sr,bits);O,state=G.measure(f,M.spec('x',KIND.get(kind,kind),**k));return state,[o[0] for o in O if not o[3]]
class Twins(Case):
 def test_fresh_briefs(s):
  for seed in (1,4242):
   M.main(s.d/str(seed),seed);B=json.loads((s.d/str(seed)/'audio_realism.json').read_text());s.assertEqual(set(B),set(G.GRADE))
   for k in G.GRADE:
    s.assertEqual([r for r in G.grade(s.d/str(seed)/f'{k}.wav',B[k]) if not r[3]],[],(seed,k))
    for F,w in G.FAULTS[k].items():s.assertFalse({r[0]:r[3] for r in G.grade(s.d/str(seed)/f'{k}--{F}.wav',B[k])}[w],(seed,k,F))
 def test_maker_uses_the_limits_of_the_resolver(s):
  p=S.plain(S.resolve(dict(asset='tactical_truck',genre='tactical_fps',sounds=['gunshot','reload','car_acceleration','bird_call'])))['reality_alignment']['audio']['sounds']
  for n,a in(('gunshot','ballistic_weapon'),('reload','mechanical_foley_sequence'),('car_acceleration','engine_acceleration'),('bird_call','organic_ambient_bio')):s.assertEqual(p[n],M.spec('x',a)['reality_alignment']['audio']['sounds']['x'],n)
class HandMade(Case):
 def test_shots(s):
  x=M.shot(num('shot'),s.r,SR);s.assertEqual(s.judge(np.r_[np.zeros(4000),x[:200]*.05,np.zeros(3000),x],'shot'),('PASS',[]));s.assertEqual(s.judge(np.stack([x,-x],1),'shot'),('PASS',[]));s.assertEqual(s.judge(x,'shot',bits=24),('PASS',[]))
  s.assertIn('bright_crack',s.judge(M.band(s.r.standard_normal(SR//2),SR,50,300)*np.exp(-t(.5)/.06),'shot')[1]) # a door slam
 def test_engines(s):
  b=num('engine',5);x=M.engine(b,s.r,SR);s.assertIn('pitch_rises',s.judge(x[::-1],'engine')[1]);s.assertEqual(s.judge(M.engine(dict(b,gears=3,gear_step=.25,seconds=4.5),s.r,SR),'engine',gear_count=3),('PASS',[]))
  s.assertIn('pitch_rises',s.judge(np.sin(2*np.pi*np.cumsum(600+300*np.sin(2*np.pi*.7*t(3)))/SR),'engine')[1]) # a siren
 def test_metronome_is_no_reload(s):
  x=np.zeros(3*SR);c=M.click(num('reload')['clicks'][0],s.r,SR)
  for i in range(5):a=int((.1+i*.5)*SR);x[a:a+len(c)]=c
  s.assertIn('stages_not_copied',s.judge(x,'reload')[1])
 def test_buzz_and_noise_are_no_bird(s):
  s.assertIn('tonal_calls',s.judge(s.r.standard_normal(2*SR)*(np.sin(2*np.pi*2*t(2))>0),'bird')[1]);s.assertIn('pitch_moves',s.judge(sum(np.sin(2*np.pi*140*k*t(1.5))*np.exp(-((140*k-700)/300)**2) for k in range(1,20))*(np.sin(4*np.pi*t(1.5))>0)+1e-3*s.r.standard_normal(int(1.5*SR)),'bird')[1])
class States(Case):
 def test_not_graded_is_never_a_pass(s):
  x=M.shot(num('shot'),s.r,SR)
  for k in(dict(kind=None),*(dict(kind='shot',perspective=p) for p in('distant','roomy','suppressed'))):s.assertEqual(s.judge(x,**k),('NOT GRADED',['realism']))
 def test_toy_passes_only_when_declared(s):
  x=M.toy(num('toy'),s.r,SR);s.assertEqual(s.judge(x,'toy'),('PASS',[]));s.assertEqual(s.judge(x,'shot')[0],'FAIL');s.assertEqual(s.judge(np.sin(2*np.pi*90*t(1))*np.minimum(t(1),.5),'toy',gapless=True),('PASS',[]))
 def test_bad_files_and_specs(s):
  f=s.d/'x.wav';M.write(f,M.shot(num('shot'),s.r,SR),SR,16);good=M.spec('x','ballistic_weapon')
  for b in(b'',b'junk',f.read_bytes()[:300]):
   (s.d/'b.wav').write_bytes(b)
   for a in KIND.values():O,st=G.measure(s.d/'b.wav',M.spec('b',a));s.assertEqual(st,'FAIL');s.assertEqual([o[0] for o in O],G.CHECKS[a]);s.assertFalse(any(o[3] for o in O))
  for a in KIND.values():
   for y in(np.zeros(SR),np.ones(SR)*.5,s.r.standard_normal(200)):M.write(s.d/'b.wav',y,SR,16);s.assertEqual(G.measure(s.d/'b.wav',M.spec('b',a))[1],'FAIL',a)
  for w in({},None,[],dict(reality_alignment=None),M.spec('x','fanfare'),M.spec('x','ballistic_weapon',attack_ms_max=None),M.spec('x','ballistic_weapon',decay_20db_ms=[9]),M.spec('x','ballistic_weapon',crack_share_min=float('nan'))):s.assertEqual(G.measure(f,w)[1],'FAIL',w)
  s.assertEqual(G.measure(f,good,'other')[1],'FAIL');s.assertEqual(G.measure(f,good,'x')[1],'PASS')
 def test_command_line(s):
  M.write(s.d/'x.wav',M.shot(num('shot'),s.r,SR),SR,16)
  for a,n,w in(('ballistic_weapon',0,'PASS'),('engine_acceleration',1,'FAIL'),(None,3,'NOT GRADED')):
   (s.d/'s.json').write_text(json.dumps(M.spec('x',a)));q=subprocess.run([sys.executable,str(root/'exams/grade_audio_realism.py'),str(s.d/'x.wav'),str(s.d/'s.json'),'x','--save',str(s.d/'o.json')],capture_output=True,text=True);s.assertEqual(q.returncode,n,q.stderr);s.assertIn(w,q.stdout);s.assertEqual(json.loads((s.d/'o.json').read_text())['state'],w)
class Golden(unittest.TestCase):
 def test_golden_sounds(s):
  got={}
  for a in('rifle','frag_grenade','tactical_truck'):
   p=S.resolve(dict(asset=a,genre='tactical_fps'))
   for n in S.plain(p)['reality_alignment']['audio']['sounds']:got[n]=G.measure(GOLD/(n+'.wav'),p,n)[1]
  s.assertEqual(got,dict(SFX_Rifle_Shot_Dry='PASS',SFX_Rifle_Mag_Click='NOT GRADED',SFX_Grenade_Explode='NOT GRADED',SFX_Grenade_PinPull='NOT GRADED',SFX_Truck_Engine_Idle_Loop='NOT GRADED'))
 def test_explosion_is_no_bird_and_idle_is_no_acceleration(s):
  for n,a,c in(('SFX_Grenade_Explode','organic_ambient_bio','tonal_calls'),('SFX_Truck_Engine_Idle_Loop','engine_acceleration','pitch_rises')):s.assertFalse({o[0]:o[3] for o in G.grade(GOLD/(n+'.wav'),M.spec('x',a))}[c],n)
if __name__=='__main__':unittest.main()
