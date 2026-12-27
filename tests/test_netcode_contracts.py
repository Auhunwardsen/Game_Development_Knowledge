"""Network plan grader: good files, every twin, files broken by hand in other ways, bytes counted by hand, and a small network that shows how long inputs must be kept."""
import copy,json,math,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_netcode_contracts as G,make_netcode_contracts as M
class Net(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,change=None,brief=None):
  """One made-up file; change(table) may spoil it afterwards."""
  b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,163]),F)
  if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
  return p,b
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
 def hand(s,k,C,seed=3):
  for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(8):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_a_missing_limit_is_named(s):
  for k,sec,F in (('net_shooter','netcode',['tick_hz','snapshot_hz','bytes_down_per_s_max','bytes_up_per_s_max','payload_max_bytes','header_bytes','priority_tiers_min','lag_compensation_ms_max','history_margin_ms','reconcile_history_ticks_min']),):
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
    b={**M.briefs(5)[k],**{x:v[x] for x in ('netcode',)}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
    for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
 def test_broken_by_hand(s):
  up=lambda **v:lambda j:j.update(v);e=lambda **v:lambda j:j['entities'][0].update(v);f=lambda **v:lambda j:j['entities'][0]['fields'][0].update(v)
  s.hand('net_shooter',dict(no_entities=(up(entities=[]),'bandwidth'),half_a_bit=(f(bits=.5),'bandwidth'),negative_count=(e(count=-3),'bandwidth'),count_as_text=(e(count='3'),'bandwidth'),rate_zero=(f(rate_hz=0),'bandwidth'),no_input=(lambda j:j.pop('input'),'bandwidth'),a_thousand_players=(e(count=1000),'bandwidth'),split_at_jumbo=(up(payload_bytes=9000),'packet_size'),split_as_text=(up(payload_bytes='1200'),'packet_size'),huge_input=(lambda j:j['input'].update(bits=20000),'packet_size'),no_tiers=(up(tiers=[]),'tiers_ordered'),two_tiers=(lambda j:(j['tiers'].pop(),j['entities'][-1].update(tier='far')),'tiers_ordered'),tier_faster_than_snapshots=(lambda j:j['tiers'][0].update(rate_hz=500),'tiers_ordered'),never_relevant=(e(relevancy_m=0),'tiers_ordered'),priority_missing=(lambda j:j['tiers'][0].pop('priority'),'tiers_ordered'),
   ack_as_text=(lambda j:j['snapshot'].update(ack='true'),'prediction_schema'),sequence_as_number=(lambda j:j['input'].update(seq=1),'prediction_schema'),owner_unknown=(f(owner='host'),'prediction_schema'),predicted_not_said=(lambda j:j['entities'][0]['fields'][0].pop('predicted'),'prediction_schema'),no_history=(up(history_ticks=0),'history_covers_rtt'),delay_zero=(up(rtt_ms_design=0),'history_covers_rtt'),history_not_a_number=(up(history_ticks=float('nan')),'history_covers_rtt'),rewind_negative=(up(lag_compensation_ms=-1),'lag_compensation'),rewind_null=(up(lag_compensation_ms=None),'lag_compensation'),key_inside=(lambda j:j['snapshot'].update(akc=True),'net_keys'),snapshots_faster=(up(snapshot_hz=60),'tick_rates')))
 def test_bytes_counted_by_hand(s):
  """Two things of 100 bits at 10 Hz and one of 9600 bits at 1 Hz, 10 snapshots a second, split at 1000 bytes: nine of 25 bytes, one of 1225 bytes in two packets."""
  fl=lambda n,b,r:dict(name=n,bits=b,owner='server',predicted=True,rate_hz=r);j=dict(tick_hz=20,snapshot_hz=10,players=2,payload_bytes=1000,entities=[dict(name='a',count=2,tier='t',relevancy_m=None,fields=[fl('x',100,10)]),dict(name='b',count=1,tier='t',relevancy_m=5,fields=[fl('y',9600,1)])],tiers=[dict(name='t',priority=1,rate_hz=10)],input=dict(bits=33,redundancy=2,seq=True,tick=True),snapshot=dict(ack=True,tick=True),history_ticks=20,rtt_ms_design=100,lag_compensation_ms=0)
  b=M.briefs(1)['net_shooter'];p=s.d/'n.json';p.write_text(json.dumps(j));v=s.rows(p,b)['bandwidth'][1];s.assertEqual((v['down'],v['up'],v['largest_snapshot'],v['packets_in_it']),(9*(25+28)+1225+56,20*(9+28),1225,2));s.assertEqual(len(v['not_counted']),3)
  for lim,ok in((v['down'],True),(v['down']-1,False)):b['netcode']['bytes_down_per_s_max']=lim;s.assertEqual(s.rows(p,b)['bandwidth'][3],ok)
  j['entities'][1]['fields'][0].update(rate_hz=.5);p.write_text(json.dumps(j));s.assertEqual(s.rows(p,b)['bandwidth'][1]['down'],v['down']) # the busiest second counts, not the average
 def test_how_long_inputs_must_be_kept(s):
  """Inputs every tick, snapshots at their own rate, a fixed delay: the oldest input still unanswered. The margin of 50 ms is too short at 15 snapshots a second; one snapshot gap and one tick is enough at every offset."""
  def oldest(hz,snap,rtt,shift):
   T=np.arange(0,4,1/hz);S=np.arange(0,4,1/snap)+shift;seen=S[np.minimum(np.searchsorted(S,T+rtt/2),len(S)-1)]+rtt/2;return float((seen-T)[T<2].max())
  for hz,snap in((60,30),(30,15),(60,20)):
   w=max(oldest(hz,snap,.12,x) for x in np.linspace(0,1/snap,41)[:-1]);s.assertLessEqual(w,.12+1/snap+1/hz+1e-9)
   if snap<20:s.assertGreater(w,.12+.05)
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('net_shooter');p.write_text(p.read_text()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('{}');s.assertEqual(s.bad(p,b),G.CHECKS)
if __name__=='__main__':unittest.main()
