import contextlib,copy,io,json,math,pathlib,re,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import attack_chain as t,skill_gate as g
K={p:{} for p in ('art','art/light','art/light/rim','sound','sound/hits')}
def ok(**x):return dict(dict(verdict='pass',why='seen in the clip',check='play the clip again',checked_by='qa-grader'),**x)
def full():return {p:ok() for p in K}
class SkillGate(unittest.TestCase):
 def test_loose_part_clears_the_floor_on_short_towers(self):
  import numpy
  from lab import scene_checks
  traced,overlap,counts=scene_checks.support(numpy.random.default_rng([601383,0]))
  self.assertTrue(traced)
  self.assertFalse(overlap)
  self.assertEqual(counts['found_by_overlap_check'],0)
  self.assertEqual(counts['found_by_tracing'],counts['cases'])
 def state(self,V,p,**k):return g.judge(dict(made_by='builder',verdicts=V),K,**k)[p][0]
 def test_finished_audit_passes(self):self.assertEqual({s for s,_ in g.judge(dict(made_by='builder',verdicts=full()),K).values()},{'pass'})
 def test_each_broken_audit_is_refused(self):
  def without(k):v=ok();del v[k];return v
  for name,v in dict(no_evidence=without('why'),no_check=without('check'),no_reviewer=without('checked_by'),own_work=ok(checked_by=' Builder '),no_reason=dict(verdict='no',why='n/a'),unknown_word=ok(verdict='fine'),extra_key=ok(score=9),not_a_table='pass').items():
   with self.subTest(name):V=full();V['sound/hits']=v;self.assertEqual(self.state(V,'sound/hits'),'invalid')
  V=full();del V['art/light'];self.assertEqual(self.state(V,'art/light'),'missing')
  V=full();V['art/typo']=ok();self.assertEqual(self.state(V,'art/typo'),'invalid')
 def test_only_no_covers_the_skills_below(self):
  no=dict(verdict='no',why='the game has none');self.assertEqual(self.state({'art':no},'art/light/rim'),'no')
  self.assertEqual(self.state({'art':ok()},'art/light/rim'),'missing')
  self.assertEqual(self.state({'art':no,'art/light':ok()},'art/light/rim'),'missing')
 def test_later_waits_only_before_shipping(self):
  V=full();V['sound']=dict(verdict='later',why='waits for final music')
  self.assertEqual(self.state(V,'sound',mode='prototype'),'later');self.assertEqual(self.state(V,'sound'),'invalid')
 def test_only_looks_at_the_named_branch(self):self.assertEqual(set(g.judge(dict(made_by='b',verdicts={}),K,['sound'])),{'sound','sound/hits'})
 def test_command_line_on_the_real_tree(self):
  def run(*a):
   with contextlib.redirect_stdout(io.StringIO()) as o:return g.main([str(x) for x in a]),o.getvalue()
  with tempfile.TemporaryDirectory() as d:
   f=pathlib.Path(d)/'audit.json';self.assertEqual(run('new',f,'--project','demo','--made-by','builder')[0],0);code,o=run('check',f);self.assertEqual(code,1);self.assertIn('NOT FINISHED',o)
   A=json.loads(f.read_text());A['verdicts']={p:dict(verdict='no',why='not part of this demo') for p in g.skills()[1] if '/' not in p};f.write_text(json.dumps(A));code,o=run('check',f,'-n','99');self.assertEqual(code,1);self.assertIn('standard/A01',o);self.assertIn('new_aspects',o)
   A['verdicts'].update({p:dict(verdict='no',why='not part of this demo') for p in g.standard()});f.write_text(json.dumps(A));self.assertEqual(run('check',f,'--only','standard')[0],0);self.assertEqual(run('check',f)[0],1)
   A['new_aspects']='Looked at the packaged build and loading, nothing new found';f.write_text(json.dumps(A));self.assertEqual(run('check',f)[0],0)
   self.assertEqual(run('check',f,'--only','no-such-branch')[0],2);f.write_text('{}');self.assertEqual(run('check',f)[0],2)
 def test_rule_is_in_the_entry_file(self):self.assertIn('tools/skill_gate.py',(root/'AGENTS.md').read_text(encoding='utf-8'))
 def test_new_skills_were_measured(self):
  r=json.loads((root/'lab/report_scene.json').read_text());self.assertEqual(r['failures'],[]);c=json.loads((root/'training/suite/concepts.json').read_text(encoding='utf-8'));named={v['check'].split()[1] for v in c.values() if v.get('check','').startswith('lab/scene_checks.py')};self.assertEqual(named,set(r['checks']))
 def test_new_aspects_need_substance(self):
  x=dict(aspect='Loading order',why='first map shows gray',check='start the build cold');self.assertTrue(g.grown(dict(new_aspects=[x])))
  for v in (None,'','none',[],[dict(x,check='')],[dict(aspect='only a name')],['text']):
   with self.subTest(str(v)):self.assertFalse(g.grown(dict(new_aspects=v)))
class Standard(unittest.TestCase):
 def test_every_point_is_read(self):
  S=g.standard();rows=''.join((root/'docs'/f).read_text(encoding='utf-8') for f in('TECHNICAL_STANDARD_ADDITIONS.md','PRODUCTION_STANDARD.md'));self.assertIn('| P01 |',rows);ids=re.findall(r'^\| ([AP]\d+) \|',rows,re.M);self.assertEqual(len(ids),len(set(ids)))
  self.assertEqual(set(S),{f'standard/{i}' for i in(1,2,3,4,5)}|{f'standard/deep-{i}' for i in range(1,7)}|{'standard/'+i for i in ids});known=g.skills()[1]
  for i in ids:
   with self.subTest(i):x=S['standard/'+i];self.assertIn(x['skill'],known);self.assertGreater(len(x['concept'].split()),5);self.assertGreater(len(x['verification_check'].split()),5)
 def test_role_points_to_every_file(self):
  r=(root/'roles/technical-artist.md').read_text(encoding='utf-8');self.assertLess(len(r.splitlines()),25)
  for f in('TECHNICAL_STANDARD.md','TECHNICAL_STANDARD_ADDITIONS.md','PRODUCTION_STANDARD.md'):self.assertIn(f,r);self.assertTrue((root/'docs'/f).is_file())
class AttackChain(unittest.TestCase):
 """A weapon thrown at frame 4 that lands at frame 8. scene_checks.py covers random moves."""
 def clip(self):
  hand=[[.1*min(i,4),0,1.] for i in range(8)]+[[.3,0,1.],[.2,0,1.],[.1,0,1.],[0.,0,1.]];return dict(fps=60,height=1.8,after='gone',target_radius=.2,events=dict(start=0,release=4,contact=8,end=11),frames=[dict(source=h,object=h if i<=4 else [.4+.5*(i-4),0,1.] if i<=8 else None,target=[2.5,0,1.]) for i,h in enumerate(hand)],cues={k:dict(event='contact',frame=8) for k in t.CUES})
 def test_unbroken(self):self.assertEqual(t.check(self.clip()),{})
 def test_units_do_not_matter(self):
  c=self.clip();c['height']*=100;c['target_radius']*=100
  for f in c['frames']:f.update({k:[v*100 for v in p] for k,p in f.items() if p})
  self.assertEqual(t.check(c),{})
 def test_thrown_against_the_hand(self):
  c=self.clip()
  for f in c['frames'][:4]:f['source']=[.8-f['source'][0],0,1.];f['object']=f['source']
  self.assertIn('release',t.check(c))
 def test_damage_before_contact(self):c=self.clip();c['cues']['damage']['frame']=7;self.assertEqual(set(t.check(c)),{'cues'})
 def test_silence_needs_a_reason(self):
  c=self.clip();c['cues']['camera']='none: fixed camera';self.assertEqual(t.check(c),{});c['cues']['camera']='none:';self.assertIn('cues',t.check(c))
 def test_unusable_clips_are_refused(self):
  for name,change in dict(order=lambda c:c['events'].update(release=9),typo=lambda c:c['events'].update(relase=4),nan=lambda c:c['frames'][2].update(source=[float('nan'),0,1]),mixed=lambda c:c['frames'][2].update(object=[0,1]),no_target=lambda c:c['frames'][8].pop('target'),no_height=lambda c:c.pop('height')).items():
   with self.subTest(name):
    c=copy.deepcopy(self.clip());change(c)
    with self.assertRaises(ValueError):t.check(c)
 def test_two_handed_weapon(self):
  c=self.clip()
  for f in c['frames'][:4]:f['second']=f['second_grip']=[f['source'][0],.2,1.]
  self.assertEqual(t.check(c),{});c['frames'][2]['second']=[.2,.5,1.];self.assertEqual(set(t.check(c)),{'grip'})
 def test_held_weapon_hits_on_a_drawn_frame(self):
  c=self.clip();del c['events']['release'];c['after']='returns';c['target_radius']=0
  for i,f in enumerate(c['frames']):f['source']=f['object']=[0,0,1.];f['tip']=[1,.4*(i-7.5),1.];f['target']=[1,0,1.]
  c['height']=1;self.assertEqual(set(t.check(c)),{'contact'})
class Body(unittest.TestCase):
 """scene_checks.py breaks each body check on random swings. These are the edges."""
 def clip(self):sys.path.insert(0,str(root/'lab'));import numpy,scene_checks;return scene_checks.leap(numpy.random.default_rng(3))
 def test_missing_data_is_not_a_pass(self):
  c=self.clip();del c['body'];self.assertEqual(set(t.body(c)[1]),set(t.BODY));c=self.clip()
  for f in c['frames']:del f['com']
  self.assertEqual(set(t.body(c)[1]),{'balance','gravity'})
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'c.json'
   for x,code,word in((c,1,'NOT FINISHED'),(self.clip(),0,'which is not approval')):
    p.write_text(json.dumps(x))
    with contextlib.redirect_stdout(io.StringIO()) as o:self.assertEqual(t.main([str(p)]),code)
    self.assertIn(word,o.getvalue())
    if not code:self.assertIn('Parts compared: head, left_leg, right_leg, torso',o.getvalue())
 def test_pixels_with_y_down(self):
  c=self.clip();c['height']*=100;c['target_radius']*=100;c['body'].update(up_sign=-1,ground=500);c['body']['weapon']['radius']*=100;f=lambda p:[p[0]*100,p[1]*100,500-p[2]*100]
  for x in c['frames']:
   for k in('source','object','tip','target','com','root'):x[k]=f(x[k])
   x['parts']={k:[f(a),f(b),r*100] for k,(a,b,r) in x['parts'].items()}
   for v in x['feet'].values():v['at']=f(v['at'])
  self.assertEqual((t.check(c),t.body(c)),({},({},{})))
 def test_overlap_needs_a_reason(self):
  c=self.clip()
  for f in c['frames']:f['parts']['cloak']=[f['object'],f['tip'],.05]
  self.assertIn('solid',t.body(c)[0]);c['body']['overlaps']={k:'the sleeve is part of the weapon arm' for k in('cloak','cloak+target')};self.assertEqual(t.body(c),({},{}))
 def test_cloth_must_be_named_and_kept_apart(self):
  c=self.clip();del c['body']['loose'];self.assertIn('solid',t.body(c)[1]);c['body']['loose']=['scarf'];self.assertIn('solid',t.body(c)[1])
  for i,f in enumerate(c['frames']):y=.6 if i<60 else 0;f['parts']['scarf_1']=[[-.05,y,1.4],[-.05,y,1.1],.02]
  self.assertIn('scarf_1',t.body(c)[0]['solid'][0])
 def test_the_rejected_swing(self):
  """Numbers measured on a real swing that passed every link and was turned down."""
  c=self.clip();hit=c['events']['contact'];F=c['frames']
  for i,z in enumerate((1.,1.01,1.12)):F[hit+i]['com'][2]=z
  self.assertIn('thrown',t.body(c)[0]['gravity'][0])
  c=self.clip();F=c['frames'];still=F[hit]
  for f in F[hit:]:f.update({k:list(still[k]) for k in('source','object','tip')})
  self.assertIn('freezes',' '.join(t.body(c)[0]['weight']))
  c=self.clip();F=c['frames'];a=2.*36/60 # the tip goes from rest to 56 m/s within a frame
  for i in range(hit-3,hit+1):F[i]['tip']=[F[i]['object'][0]+1.2*math.cos((i-hit)*a/2),F[i]['object'][1]+1.2*math.sin((i-hit)*a/2),1.2]
  self.assertIn('weight',t.body(c)[0])
  c=self.clip();F=c['frames'];p=F[hit]['target']
  for f in F[hit+1:]:f['target']=[p[0]+.002,p[1],p[2]]
  self.assertIn('reaction',t.body(c)[0])
 def test_too_fast_for_the_weight(self):c=self.clip();c['body']['weapon']['mass_kg']=60;self.assertIn('weight',t.body(c)[0])
if __name__=='__main__':unittest.main()
