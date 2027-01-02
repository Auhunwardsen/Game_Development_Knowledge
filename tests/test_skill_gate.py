"""Skill audit gate, merged technical/production standards, attack-chain cohesion and grading modes.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_skill_gate():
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
       A['new_aspects']='Looked at the packaged build and loading, nothing new found';f.write_text(json.dumps(A));self.assertEqual(run('check',f)[0],1);known=g.skills()[1];leaf=next(p for p in known if p.count('/')==1 and not any(q.startswith(p+'/') for q in known));A['verdicts'][leaf]=dict(verdict='pass',why='seen in the clip',check='play the clip again',checked_by='qa-grader');f.write_text(json.dumps(A));self.assertEqual(run('check',f)[0],0)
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
      r=(root/'agents/specialists/technical-artist.md').read_text(encoding='utf-8');self.assertLess(len(r.splitlines()),25)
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
    return {'SkillGate': SkillGate, 'Standard': Standard, 'AttackChain': AttackChain, 'Body': Body}

for _cls_name, _cls_obj in _section_skill_gate().items():
    _export = {'SkillGate': 'SkillGate', 'Standard': 'Standard', 'AttackChain': 'AttackChain', 'Body': 'Body'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_modes():
    """Three levels of strictness. shipping must not change; the looser ones may never hide a damaged file, a unit mix-up or an engine breaker."""
    import contextlib,importlib,io,json,pathlib,re,subprocess,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_audiotech as T,grade_interchange as I,grade_mesh3d as G,grade_unreal as U,make_audiotech,make_interchange,make_mesh3d,make_unreal,modes as M,resolve_spec as S,run
    class Modes(unittest.TestCase):
     @classmethod
     def setUpClass(c):
      c.t=tempfile.TemporaryDirectory();c.d=pathlib.Path(c.t.name)
      for m in (make_interchange,make_unreal,make_audiotech,make_mesh3d):m.main(c.d,5)
      c.B={k:v for a in ('interchange','unreal','audiotech','mesh3d') for k,v in json.loads((c.d/f'{a}.json').read_text()).items()}
     @classmethod
     def tearDownClass(c):c.t.cleanup()
     def states(s,g,kind,twin,mode,**b):
      e=g.EXT[kind];return {r[1]:r[0] for r in M.grade(g.GRADE[kind],s.d/(kind+(f'--{twin}' if twin else '')+e),{**s.B[kind],**b},mode)}
     def test_every_named_check_exists(s):
      K={k.split('/')[1] for k in json.loads((root/'exams/map.json').read_text())};K|=set(re.findall(r"'([a-z_]+)'",''.join(p.read_text(encoding='utf-8') for p in (root/'exams').glob('grade_*.py'))));s.assertEqual([n for n in {**M.BREAKS,**M.KEEP} if n not in K],[])
     def test_shipping_is_the_plain_grader(s):
      for g,k in ((I,'prop'),(U,'ue_pack'),(T,'sfx'),(G,'shape_craft')):
       for f in (None,*g.FAULTS[k]):
        p=s.d/(k+(f'--{f}' if f else '')+g.EXT[k]);s.assertEqual([(n,v,l,x=='PASS') for x,n,v,l,_ in M.grade(g.GRADE[k],p,s.B[k])],[tuple(c[:4]) for c in g.GRADE[k](p,s.B[k])],(k,f))
     def test_good_files_pass_everywhere(s):
      for m in M.MODES:
       for g,k in ((I,'prop'),(U,'ue_pack'),(T,'sfx'),(T,'loop'),(G,'shape_craft')):s.assertEqual(set(s.states(g,k,None,m).values()),{'PASS'},(m,k))
     def test_what_each_mode_stops(s):
      for g,k,f,proto,slice_ in ((I,'prop','inside_out',0,1),(I,'prop','open_hole',0,1),(I,'prop','authored_in_centimeters',1,1),(U,'ue_pack','png_marked_srgb',0,1),(U,'ue_pack','texture_without_prefix',0,0),(U,'ue_pack','lods_same_triangles',0,0),(U,'ue_pack','numbers_in_centimeters',1,1),
        (T,'sfx','wrong_sample_rate',0,1),(T,'sfx','clipped_then_turned_down',0,1),(T,'sfx','too_quiet',0,0),(T,'loop','clipped',0,1),(G,'uv_sheet','one_island_three_times_smaller',0,0),(G,'skin_loop','bound_in_another_pose',0,1),*[(G,'shape_craft',f,0,0) for f in G.FAULTS['shape_craft']]):
       s.assertIn('FAIL',s.states(g,k,f,'shipping').values(),(k,f))
       for m,want in (('prototype',proto),('vertical_slice',slice_)):v=s.states(g,k,f,m);s.assertEqual('FAIL' in v.values(),bool(want),(m,k,f,v));s.assertTrue({'WARN','FAIL'}&set(v.values()),'a failed check is always shown')
     def test_damaged_files_fail_in_every_mode(s):
      raw=(s.d/'prop.glb').read_bytes()
      for n,b in (('cut.glb',raw[:300]),('half.glb',raw[:len(raw)//2]),('text.glb',b'junk'),('none.glb',None)):
       p=s.d/n;b is not None and p.write_bytes(b)
       for m in ('prototype','vertical_slice'):s.assertEqual([r[:2] for r in M.grade(I.prop,p,s.B['prop'],m)],[('FAIL','file_readable')],(n,m))
      (s.d/'hollow').mkdir(exist_ok=True);s.assertTrue(M.damaged(s.d/'hollow'));(s.d/'bad.png').write_bytes(b'\x89PNG');s.assertTrue(M.damaged(s.d/'bad.png'));(s.d/'e.wav').write_bytes(b'RIFF');s.assertTrue(M.damaged(s.d/'e.wav'))
     def test_a_crash_of_the_grader_fails(s):s.assertEqual([r[1] for r in M.grade(lambda p,b:1/0,s.d/'prop.glb',{},'prototype')],['grader_crash']);s.assertRaises(ZeroDivisionError,M.grade,lambda p,b:1/0,s.d/'prop.glb',{})
     def test_creative_override(s):
      o=lambda c,r='asked for by the art lead':[dict(check=c,reason=r)];q=lambda f,c:s.states(U,'ue_pack',f,'shipping',creative_override=o(c))
      s.assertEqual(q('texture_without_prefix','name_prefixes')['name_prefixes'],'OVERRIDE');s.assertEqual(q('png_marked_srgb','orm_packing')['orm_packing'],'FAIL','engine breakers are not a matter of taste');s.assertEqual(q('texture_without_prefix','lod_group')['name_prefixes'],'FAIL');s.assertEqual(q(None,'lod_group')['lod_group'],'PASS')
      for bad in (o('no_such_check'),o('lod_group',''),o('lod_group','yes'),[{'check':'lod_group'}],'lod_group',[1]):
       with s.assertRaises(SystemExit):s.states(U,'ue_pack',None,'shipping',creative_override=bad)
     def test_what_no_tag_can_waive(s):
      tag=lambda c:dict(creative_override=[dict(check=c,reason='asked for by the lead')]);run_=lambda C,c,b={}:{r[1]:r[0] for r in M.grade(lambda p,q:C,s.d/'prop.glb',{**b,**tag(c)})}
      for n in ('no_strobing','syntax','nothing_before_yes','round_trip'):s.assertEqual(run_([(n,1,'',False)],n)[n],'FAIL',n)
      s.assertEqual(run_([('meters_y_up',1,'',False)],'meters_y_up')['meters_y_up'],'OVERRIDE');s.assertEqual(run_([('meters_y_up',1,'',False)],'meters_y_up',dict(size_m=9999))['meters_y_up'],'FAIL','a unit mix-up is not taste')
      q=[('not_clipped',.99,'',False)];s.assertEqual(run_(q+[('true_peak',-6,'',True)],'not_clipped')['not_clipped'],'OVERRIDE','a quiet square wave');s.assertEqual(run_(q+[('true_peak',.2,'',False)],'not_clipped')['not_clipped'],'FAIL')
      s.assertTrue(M.breaks(('no_clipping',1.,'',False)));s.assertIsNone(M.breaks(('no_clipping',.995,'',False)));self_check={n for n in M.KEEP}&set(M.BREAKS);s.assertFalse(self_check)
     def test_styles_the_brief_may_ask_for(s):
      import grade_mesh3d as Q,grade_audiotech as A,make_mesh3d as K
      b=s.B['shape_craft'];f=lambda t,**k:{c[0]:c[3] for c in Q.shape_craft(s.d/f'shape_craft--{t}.glb',{**b,**k})}['edges_and_shading']
      s.assertFalse(f('razor_edges'));s.assertTrue(f('razor_edges',edges='hard'));s.assertFalse(f('faceted_curves'));s.assertTrue(f('faceted_curves',shading='flat'))
      import wave
      p=s.d/'r.wav';w=wave.open(str(p),'wb');w.setparams((1,2,22050,0,'NONE',''));w.writeframes((np.sin(np.arange(22050)*.1)*9000).astype('<i2').tobytes());w.close()
      g=lambda sr:{c[0]:c[3] for c in A.sfx(p,dict(sample_rate=sr,bits=16,target_lufs=-16))}['sample_format'];s.assertTrue(g(22050));s.assertFalse(g(48000))
     def test_command_line(s):
      p=s.d/'b.json';p.write_text(json.dumps(s.B['shape_craft']));f=str(s.d/'shape_craft--primitive_box.glb');c=['--file','shape_craft',f,str(p)]
      with contextlib.redirect_stdout(io.StringIO()) as o:r=[run.main(c),run.main([*c,'--mode','shipping']),run.main([*c,'--mode','vertical_slice']),run.main(['--mode','prototype',*c])]
      s.assertEqual([bool(x) for x in r],[True,True,False,False]);s.assertIn('not a shipping grade',o.getvalue());s.assertIn('WARN silhouette_and_forms',o.getvalue())
      for a in ([*c,'--mode','easy'],[*c,'--mode'],['--tier','a','--mode','prototype'],['--record','x','--mode','prototype']):
       with s.assertRaises(SystemExit):run.main(a)
    class Spec(unittest.TestCase):
     Q=dict(asset='rifle',genre='tactical_fps')
     def test_mode_changes_no_number(s):
      a=S.resolve(s.Q);s.assertNotIn('grading_mode',a);s.assertNotIn('creative_override',a);s.assertEqual(a,S.resolve(s.Q,grading='shipping'));b=S.resolve(s.Q,grading='prototype');s.assertEqual(b.pop('grading_mode'),'prototype');s.assertEqual(a,b)
     def test_override_tags(s):
      t=[dict(check='roughness_level',reason='wet look asked for')];s.assertEqual(S.plain(S.resolve({**s.Q,'creative_override':t}))['creative_override'],t)
      for bad in ('x',[1],[dict(check='a')],[dict(check='a',reason='b')],None,{}):
       with s.assertRaises(S.SpecError):S.resolve({**s.Q,'creative_override':bad})
     def test_command_line(s):
      r=subprocess.run([sys.executable,str(root/'tools/resolve_spec.py'),'-','--mode','vertical_slice'],input=json.dumps(s.Q),capture_output=True,text=True);s.assertEqual(json.loads(r.stdout)['grading_mode'],'vertical_slice',r.stderr)
     def test_a_new_game_needs_only_a_profile(s):
      """A short profile with its own look and project block works; everything it does not name falls back to general values."""
      import shutil
      with tempfile.TemporaryDirectory() as d:
       for x in ('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/x,pathlib.Path(d)/x)
       r=lambda i,**k:dict(id=i,status='starting_point',source='user',**k);(pathlib.Path(d)/'profiles/my_game.json').write_text(json.dumps(dict(id='my_game',schema_version='1.0',description='test',styles=['my_look'],project=dict(perspective='2.5D',plugins=['any']),rules=[r('style',set={'style':'my_look'}),r('t',kinds=['prop'],set={'geometry.triangles_max':777})])))
       D=S.load(d);q=dict(asset='crate',genre='my_game');p=S.plain(S.resolve(q,D));s.assertEqual((p['profile'],p['style'],p['geometry']['triangles_max'],D['prof']['my_game']['project']['perspective']),('my_game','my_look',777,'2.5D'));s.assertEqual(p['geometry']['blend_modes_allowed'],S.plain(S.resolve(dict(asset='crate'),D))['geometry']['blend_modes_allowed'])
     def test_project_default_mode(s):
      q=dict(asset='crate',genre='hd2d_rpg');s.assertEqual(S.resolve(q)['grading_mode'],'prototype');s.assertNotIn('grading_mode',S.resolve(q,grading='shipping'));s.assertEqual(S.resolve(q,grading='vertical_slice')['grading_mode'],'vertical_slice')
      for f in (root/'harness/profiles').glob('*.json'):
       if f.stem!='hd2d_rpg':s.assertNotIn('grading_mode',S.resolve(dict(asset='crate',genre=f.stem)),f.stem)
    class Shape(unittest.TestCase):
     def test_forms_cut_into_one_shell_count(s):
      """A recess in a closed shell is a form and a part of its own; a grown copy of the same box is not."""
      x=lambda a,y:[(-a,y,-a),(a,y,-a),(a,y,a),(-a,y,a)];v=np.array(x(.5,0)+x(.5,.5)+x(.3,.5)+x(.3,.4),float);f=[]
      def q(*k):f.extend([(k[0],k[1],k[2]),(k[0],k[2],k[3])])
      q(0,1,2,3);q(12,15,14,13)
      for i in range(4):j=(i+1)%4;q(i,4+i,4+j,j);q(4+i,8+i,8+j,4+j);q(8+i,12+i,12+j,8+j)
      f=np.array(f);n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);a=np.linalg.norm(n,axis=1);s.assertEqual(len(G.steps(v,f,n/a[:,None],a/2,1.5)),1);b=make_mesh3d.chamfer((1,1,1),.05);t=b['v'][b['f']];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);a=np.linalg.norm(n,axis=1);s.assertEqual(G.steps(b['v'],b['f'],n/a[:,None],a/2,1.7),[])
     def test_simple_props_may_be_simple(s):
      with tempfile.TemporaryDirectory() as d:
       p=pathlib.Path(d)/'a.glb';b=make_mesh3d.briefs(3)['shape_craft'];make_mesh3d.shape_craft(p,b,None,'primitive_box');s.assertTrue(all(c[3] for c in G.shape_craft(p,dict(b,detail='simple'))));s.assertFalse(all(c[3] for c in G.shape_craft(p,b)))
    return {'Modes': Modes, 'Spec': Spec, 'Shape': Shape}

for _cls_name, _cls_obj in _section_modes().items():
    _export = {'Modes': 'Modes', 'Spec': 'Spec', 'Shape': 'Shape'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
