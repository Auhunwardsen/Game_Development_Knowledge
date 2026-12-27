"""Game feel grader: good files, every twin, files broken by hand in other ways, and specs with holes."""
import copy,json,math,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_game_feel as G,make_game_feel as M
class Feel(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,change=None,brief=None):
  """One made-up file; change(table) may spoil it afterwards."""
  b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,133]),F)
  if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
  return p,b
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
 def hand(s,k,C,seed=3):
  for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(12):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_a_missing_limit_is_named(s):
  for k,sec,F in (('feel_shooter','gameplay',['input_buffer_ms','coyote_ms','hit_stop_ms_max','hit_stop_share_max','recoil.kick_s_max','recoil.recover_s','haptic_amplitude','haptic_ms_max','haptic_duty_max']),):
   p,b=s.file(k)
   for f in F:
    c=copy.deepcopy(b);*a,z=(sec+'.'+f).split('.');q=c
    for x in a:q=q[x]
    del q[z];s.assertTrue(any(f'lacks {sec}.{f}' in str(r[1]) for r in G.grade(p,c) if not r[3]),f)
 def test_files_made_for_real_specs_pass(s):
  import resolve_spec as R
  for q in (dict(asset='tactical_truck',genre='tactical_fps'),dict(asset='hero',kind='character',genre='stylized_rpg'),dict(asset='hero',kind='character',genre='retro_ps1')):
   spec=R.resolve(q);v=G.plain(spec)
   for k in G.GRADE:
    b={**M.briefs(5)[k],**{x:v[x] for x in ('gameplay',)}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
    for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
 def test_broken_by_hand(s):
  up=lambda k,**v:lambda j:j[k][0].update(v)
  def curve(f):
   def g(j):q=j['recoil'][0];q['pitch_deg']=f(np.array(q['pitch_deg'])).tolist()
   return g
  def drift(p):a=int(p.argmax());return np.r_[p[:a+1],p.max()*(.5+np.arange(len(p)-a-1)*.001)] # each step is tiny, the sum is not
  s.hand('feel_shooter',dict(buffer_as_text=(lambda j:j.update(input_buffer_ms='100'),'input_buffer'),no_buffer=(lambda j:j.pop('input_buffer_ms'),'input_buffer'),ticks_zero=(lambda j:j.update(tick_hz=0),'coyote_time'),coyote_null=(lambda j:j.update(coyote_ms=None),'coyote_time'),
   not_a_number=(curve(lambda p:np.where(np.arange(len(p))==3,np.nan,p)),'recoil_curve'),flat=(curve(lambda p:p*0),'recoil_curve'),upside_down=(curve(lambda p:-p),'recoil_curve'),backwards=(curve(lambda p:p[::-1]),'recoil_curve'),slow_drift_up=(curve(drift),'recoil_curve'),jumps_back_at_once=(curve(lambda p:np.where(np.arange(len(p))<=p.argmax(),p,0)),'recoil_curve'),swings_below_rest=(curve(lambda p:np.where((np.arange(len(p))>len(p)*.7)&(np.arange(len(p))<len(p)*.8),-.2*p.max(),p)),'recoil_curve'),times_stand_still=(lambda j:j['recoil'][0].update(t_ms=[0]*len(j['recoil'][0]['t_ms'])),'recoil_curve'),yaw_shorter=(lambda j:j['recoil'][0]['yaw_deg'].pop(),'recoil_curve'),yaw_never_returns=(lambda j:j['recoil'][0].update(yaw_deg=[3+x for x in j['recoil'][0]['yaw_deg']]),'recoil_curve'),no_curves=(lambda j:j.update(recoil=[]),'recoil_curve'),same_name_twice=(lambda j:j['recoil'].extend(j['recoil'][:1]),'recoil_curve'),
   freeze_negative=(up('hit_stop',ms=-5),'hit_stop'),freeze_without_rate=(lambda j:j['hit_stop'][0].pop('per_s'),'hit_stop'),constant_fire=(up('hit_stop',per_s=60,ms=20),'hit_stop'),buzz_without_end=(up('haptics',per_s=100),'haptics'),one_key=(lambda j:j['haptics'][0].update(keys=[dict(t_ms=0,low=1,high=1)]),'haptics'),negative_strength=(lambda j:j['haptics'][0]['keys'][0].update(low=-.1),'haptics'),keys_out_of_order=(lambda j:j['haptics'][0]['keys'].reverse(),'haptics'),silent=(lambda j:[k.update(low=0,high=0) for k in j['haptics'][0]['keys']],'haptics'),key_inside=(up('recoil',pitch=[1]),'feel_keys')))
 def test_switched_off_is_said_and_everything_off_fails(s):
  p,b=s.file('feel_brawler',2,None,lambda j:j.update(recoil=None,haptics=None));r=s.rows(p,b);s.assertEqual(s.bad(p,b),[]);s.assertIn('switched off',r['recoil_curve'][1]);s.assertIn('recoil, haptics',r['feel_keys'][1])
  p,b=s.file('feel_brawler',2,None,lambda j:j.update(recoil=None,haptics=None,hit_stop=None));s.assertEqual(s.bad(p,b),['feel_keys'])
 def test_recovery_is_read_between_samples(s):
  """A triangle that is at rest .3 s after its peak comes inside 2% after .98 of that time, whatever the sample rate."""
  for hz in (50,60,144):
   k=3;t=np.arange(int(.5*hz))/hz;v=np.where(t<=k/hz,t*hz/k,np.maximum(0,1-(t-k/hz)/.3));a,z,bad=G.phases(t*1000,v,0);s.assertEqual(bad,[]);s.assertAlmostEqual(a,k/hz,9);s.assertAlmostEqual(z,.294,6)

 def test_damaged_files_fail_every_check(s):
  p,b=s.file('feel_shooter');p.write_text(p.read_text()[:200]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('[1]');s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('{"tick_hz":60,"tick_hz":30}');s.assertEqual(s.bad(p,b),G.CHECKS);s.assertEqual(s.bad(s.d/'none.json',b),G.CHECKS);p,b=s.file('feel_plain');(s.d/'f').mkdir();p.rename(s.d/'f/feel.json');s.assertEqual(s.bad(s.d/'f',b),[])
if __name__=='__main__':unittest.main()
