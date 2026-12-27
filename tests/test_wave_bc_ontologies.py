"""2D, interface, locomotion, camera, sound systems, game feel, AI, economy and network numbers: every request gets all of them, old blocks stay as they were, and numbers that contradict are refused."""
import json,pathlib,random,re,shutil,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import resolve_spec as R
NEW={'2d_art':'art2d','camera':'camera','ai_nav':'ai','economy_persistence':'economy','netcode':'netcode'};GROWN=('ui','animation','audio','gameplay');O={n:json.loads((root/f'harness/ontologies/{n}.json').read_text()) for n in(*NEW,*GROWN)};D=R.load()
FI={k:f for n,o in O.items() for k,f in o['fields'].items() if n in NEW or 'check' in f}
PROF=('tactical_fps','stylized_rpg','retro_ps1','toy_plastic','aaa_nanite');KIND=dict(weapon='rifle',throwable='frag_grenade',vehicle='tactical_truck',prop='crate',environment='temple_wall',character='soldier');T='tactical_fps';BLOCK=set(NEW.values())
CONTRACT={'art2d':'atlas_padding_px atlas_extrude_px atlas_max_px sprite_ppu autotile_scheme bones2d_max palette_max_colors palette_lock_delta_e_max value_steps_min silhouette_fill','ui':'safe_margin_16_9 safe_margin_21_9_x safe_margin_handheld focus_required text_expansion_min sdf_px_range_min sdf_glyph_px_min touch_target_px_min',
 'animation':'blendspace.axes blendspace.required blendspace.gap_max foot_ik.lock_speed_max_mps foot_ik.release_s spring.damping_ratio spring.step_factor_max ragdoll.damping_min aim_offset_deg turn_in_place_deg','camera':'arm_length_m arm_probe_radius_m arm_return_s fov_base_deg fov_kick_deg_max fov_kick_s_max dof_pull_s_min shake_deg_max near_clip_m rails_speed_mps_max',
 'audio':'vo.name_pattern vo.subtitle_offset_max_s vo.chars_per_s_max vo.loudness_lufs music.bar_error_max_ms music.bpm_equal music.stinger_max_s bus.master_required bus.depth_max duck.amount_db duck.attack_ms duck.release_ms','gameplay':'input_buffer_ms coyote_ms hit_stop_ms_max hit_stop_share_max recoil.kick_s_max recoil.recover_s haptic_ms_max haptic_duty_max',
 'ai':'agent_radius_m agent_height_m step_height_m slope_max_deg vision_half_angle_deg vision_range_m hearing_range_m reaction_s','economy':'ttk_s ttk_spread_max loot_weight_sum_tolerance rare_wait_p95_max income_growth_max_per_day sink_share sim_seeds sim_confidence save.version_required save.atomic_write save.checksum save.migrations_from',
 'netcode':'tick_hz snapshot_hz bytes_down_per_s_max bytes_up_per_s_max payload_max_bytes header_bytes priority_tiers_min reconcile_history_ticks_min lag_compensation_ms_max'}
def full(asset='crate',genre=T,ov=None,**k):return R.resolve(dict(asset=asset,**k)|({'genre':genre} if genre else {})|({'overrides':ov} if ov else {}))
def leaves(x,at=''):
 for k,v in x.items():
  if at or k not in('request','warnings','schema_version'):
   if R.is_leaf(v):yield at+k,v
   else:yield from leaves(v,at+k+'.')
def values(*a,**k):return {k:v['value'] for k,v in leaves(full(*a,**k))}
def other(f,v):
 """A valid value that differs from v."""
 t=f['type'];hi=f.get('max')
 if f.get('regex'):return 'LINE_[0-9]+'
 if t=='bool':return not v
 if t=='enum':return next((x for x in f['values'] if x!=v),v)
 if t=='list':return f['values'][:1]
 if t in('range','sizes'):return [v[0],v[1]*.99]
 return 2*v if f.get('power_of_two') else min(hi,(v or 7)+1) if t=='int' else min(hi,(v or 7)*1.01)
def holds(s,v,q=None):
 """What every resolved spec keeps, whatever was asked."""
 E=s.assertLessEqual
 s.assertEqual(v['ui.safe_margin_fraction'],v['ui.safe_margin_16_9'],q);E(2*v['ui.sdf_px_range_min'],v['ui.sdf_glyph_px_min'],q);E(2*v['art2d.atlas_extrude_px'],v['art2d.atlas_padding_px'],q)
 for n,k in(('21:9','ui.safe_margin_21_9_x'),('handheld','ui.safe_margin_handheld')):s.assertFalse(v[k] is None and n in v['ui.aspects_required'],q)
 E(R.probe_min(v['camera.near_clip_m'],v['camera.fov_base_deg'][1]+v['camera.fov_kick_deg_max'],v['camera.fov_axis']),v['camera.arm_probe_radius_m']+1e-9,q);s.assertLess(v['camera.arm_probe_radius_m'],v['camera.arm_length_m'][0],q)
 w,h=v['gameplay.doorway_nav_min_m'];E(2*v['ai.agent_radius_m']+v['ai.doorway_clearance_m'],w+1e-9,q);E(v['ai.agent_height_m'],h,q);s.assertLess(v['ai.step_height_m'],v['ai.agent_height_m'],q);s.assertGreater(v['ai.agent_radius_m'],0,q)
 t=v['netcode.tick_hz'];E(v['netcode.snapshot_hz'],t,q);s.assertGreaterEqual(v['netcode.reconcile_history_ticks_min']*1000,t*(v['netcode.lag_compensation_ms_max']+v['netcode.history_margin_ms']),q);E(v['netcode.payload_max_bytes']+v['netcode.header_bytes'],1500,q)
class WaveBC(unittest.TestCase):
 def codes(s,ov,*a,**k):
  with s.assertRaises(R.SpecError) as c:full(*a,ov=ov,**k)
  s.said=str(c.exception);return [(e['code'],e['path'].removeprefix('overrides.')) for e in c.exception.errors]
 # ---- the data
 def test_every_profile_and_kind_has_one_set_of_fields(s):
  for g in(None,*PROF):
   for k,a in KIND.items():
    for real in('real','toy'):
     x=dict(leaves(full(a,g,reality=real)));s.assertEqual({n for n in x if n in FI or n.split('.')[0] in BLOCK},set(FI));s.assertEqual(x['kind']['value'],k);holds(s,{n:l['value'] for n,l in x.items()},(g,a))
     for n in FI:s.assertIsNone(R.wrong(x[n]['value'],FI[n]),(g,k,n,x[n]));s.assertEqual(x[n]['source'],'inferred');s.assertIn(x[n]['from'],D['rule'],n)
 def test_the_contract_names_are_there(s):
  for sec,ks in CONTRACT.items():
   for k in ks.split():s.assertIn(f'{sec}.{k}',FI)
 def test_every_field_and_rule_is_honest(s):
  for n,o in O.items():
   sec=o['section'];base={sec+'.'+k for r in[o['defaults'],*(r for r in o['rules'] if r.get('always'))] for k in r['set']};mine={k for k in o['fields'] if k in FI};s.assertLessEqual(mine,base)
   for k in mine:s.assertIn(o['fields'][k]['check'],('headless','reviewer','handoff'),k)
   for r in[o['defaults'],*o['by_profile'].values(),*o['rules']]:s.assertIn(r['status'],R.STATUS);s.assertGreater(len(r['source']),10);s.assertTrue(n in GROWN or {sec+'.'+k for k in r['set']}<=mine)
   s.assertLessEqual(set(o['by_profile']),set(PROF))
  s.assertEqual([r['id'] for n in NEW for r in[*O[n]['rules'],O[n]['defaults']|{'id':n}] if r['status']!='starting_point'],['packet'])
  s.assertEqual({k for k,f in FI.items() if f['check']!='headless'},{'art2d.bones2d_max','art2d.silhouette_fill','ui.aspects_required','ui.icon_master','ui.diegetic_hud','animation.aim_offset_deg','animation.turn_in_place_deg','animation.motion_matching_s_min','animation.hit_reaction_blend_s','camera.rails_speed_mps_max','camera.cutscene_review','ai.squad_max','economy.save.atomic_write','audio.vo.cleanup_review','audio.reverb.zones_required','audio.reverb.occlusion_required'})
 def test_numbers_owned_elsewhere_are_not_repeated(s):
  for k in FI:s.assertNotRegex(k,'vram|draw_call|prewarm|doorway_min|doorway_nav|words_per_line|banned|uv_padding|lod_|overdraw|true_peak')
 def test_values_that_were_agreed(s):
  v=values();w=values(genre='stylized_rpg');r=values(genre='retro_ps1');z=values(genre=None)
  s.assertEqual([x['netcode.tick_hz'] for x in(v,w,r,z)],[60,30,30,30]);s.assertEqual([x['netcode.reconcile_history_ticks_min'] for x in(v,w)],[15,8]);s.assertEqual((v['economy.ttk_s'],w['economy.ttk_s']),([.2,1.5],[2,8]));s.assertEqual((z['art2d.palette_max_colors'],r['art2d.palette_max_colors']),(None,256))
  s.assertEqual([v['netcode.'+k] for k in('payload_max_bytes','header_bytes','bytes_down_per_s_max','bytes_up_per_s_max')],[1200,28,32000,8000]);s.assertEqual((z['camera.arm_length_m'],values('tactical_truck',None)['camera.arm_length_m'][1]),([1.5,4],10));p=re.compile(v['audio.vo.name_pattern'])
  for n,ok in dict(VO_Guard_0012_en=1,VO_Guard_0012_pt_BR=0,VO_Guard_12_en=0,vo_guard_0012_en=0).items():s.assertEqual(bool(p.fullmatch(n)),bool(ok),n)
  s.assertTrue(p.fullmatch('VO_Guard_0012_pt-BR'))
 # ---- numbers that must agree
 def test_contradictions_are_explained(s):
  A='netcode.';C='camera.';I='ai.';NAV='gameplay.doorway_nav_min_m'
  for ov,at,word in(({I+'agent_radius_m':.8},I+'agent_radius_m','at most 0.7'),({I+'agent_radius_m':.35,NAV:[.7,2.1]},I+'agent_radius_m','at most 0.3'),({I+'agent_height_m':2.5},I+'agent_height_m','raise '+NAV),({I+'step_height_m':2},I+'step_height_m','lower than the agent'),
   ({'ui.aspects_required':['handheld'],'ui.safe_margin_handheld':None},'ui.safe_margin_handheld','handheld screens'),({'ui.aspects_required':['21:9'],'ui.safe_margin_21_9_x':None},'ui.safe_margin_21_9_x','21:9 screens'),({'ui.safe_margin_fraction':.1,'ui.safe_margin_16_9':.05},'ui.safe_margin_16_9','same margin'),({'ui.sdf_px_range_min':20},'ui.sdf_px_range_min','at most 16'),
   ({'art2d.atlas_padding_px':2,'art2d.atlas_extrude_px':2},'art2d.atlas_extrude_px','at most 1'),({'art2d.atlas_padding_px':64,'art2d.atlas_max_px':64},'art2d.atlas_padding_px','border alone'),({C+'arm_probe_radius_m':.05},C+'arm_probe_radius_m','needs at least 0.084'),({C+'near_clip_m':.1,C+'arm_probe_radius_m':.15},C+'arm_probe_radius_m','near clip 0.1'),({C+'fov_base_deg':[60,170]},C+'fov_base_deg','under 179'),({C+'near_clip_m':2},C+'near_clip_m','does not fit in an arm'),
   ({A+'tick_hz':20,A+'snapshot_hz':30},A+'snapshot_hz','raise netcode.tick_hz'),({A+'snapshot_hz':61},A+'snapshot_hz','but netcode.tick_hz is 60'),({A+'reconcile_history_ticks_min':10},A+'reconcile_history_ticks_min','at least 15'),({A+'header_bytes':60,A+'payload_max_bytes':1472},A+'header_bytes','at most 1440'),({A+'bytes_up_per_s_max':1500},A+'bytes_up_per_s_max','headers alone')):
   s.assertIn(('range' if 'under 179' in word else 'conflict',at),s.codes(ov),ov);s.assertIn(word,s.said)
  s.assertEqual(s.codes({'audio.vo.name_pattern':'VO_[0-9'}),[('value','audio.vo.name_pattern')]);s.assertEqual(s.codes({'ui.aspects_required':['4:3']}),[('value','ui.aspects_required')]);s.assertEqual(s.codes({'netcode.tick_rate':30}),[('unknown_path','netcode.tick_rate')])
 def test_what_nobody_asked_for_follows(s):
  v=values(ov={'netcode.tick_hz':20});s.assertEqual((v['netcode.snapshot_hz'],v['netcode.reconcile_history_ticks_min']),(20,5));s.assertEqual(values(ov={'netcode.lag_compensation_ms_max':100})['netcode.reconcile_history_ticks_min'],9)
  x=full(ov={'netcode.tick_hz':20})['netcode']['snapshot_hz'];s.assertEqual((x['source'],x['from']),('inferred','request:overrides.netcode.tick_hz'))
  for a,b in(('ui.safe_margin_fraction','ui.safe_margin_16_9'),('ui.safe_margin_16_9','ui.safe_margin_fraction')):s.assertEqual(values(ov={a:.08})[b],.08)
  s.assertEqual(values(ov={'ui.safe_margin_handheld':None})['ui.aspects_required'],['16:9','21:9']);s.assertEqual(values(ov={'art2d.atlas_padding_px':0})['art2d.atlas_extrude_px'],0);s.assertEqual(values(ov={'art2d.atlas_extrude_px':4})['art2d.atlas_padding_px'],8);s.assertGreater(values(ov={'camera.near_clip_m':.2})['camera.arm_probe_radius_m'],.3)
  for w in(.1,.5,.7):v=values(ov={'gameplay.doorway_nav_min_m':[w,.3]});holds(s,v,w) # a small door never breaks a request that was fine before
 # ---- overrides, old output, random requests
 def test_every_field_can_be_overridden(s):
  v=values()
  for k,f in FI.items():
   n=other(f,v[k]);ov={k:n}|({'ui.safe_margin_handheld':None,'ui.safe_margin_21_9_x':None} if k=='ui.aspects_required' else {})
   x=dict(leaves(full(ov=ov)))[k];s.assertEqual((x['value'],x['source'],x['from']),(n,'explicit','request:overrides.'+k))
   if f.get('null'):s.assertIsNone(values(ov={k:None})[k])
   else:s.assertEqual(s.codes({k:None}),[('type',k)])
 def test_old_blocks_stay_as_they_were(s):
  """A copy of the data without this wave's fields must give the same spec, or the same errors."""
  r=random.Random(5);W=sorted({x for o in D['onto'].values() for q in o.get('rules',[]) for m in q.get('match',[]) for x in m.split()}|{'zorb','oak'});OV={'gameplay.doorway_nav_min_m':[[.1,.1],[.5,2],[3,3],[1]],'gameplay.player_height_m':[.3,4],'ui.safe_margin_fraction':[0,.25,.3],'audio.sample_rate_hz':[44100,1],'animation.fps':[12,0],'geometry.nanite':[True],'material_mode':['single_asset_orm'],'reality_alignment.target':['toy']};n=0
  with tempfile.TemporaryDirectory() as d:
   for y in('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/y,pathlib.Path(d)/y)
   for n_ in NEW:(pathlib.Path(d)/f'ontologies/{n_}.json').unlink()
   for g in GROWN:o=json.loads(json.dumps(O[g]));o|=dict(fields={k:f for k,f in o['fields'].items() if k not in FI},by_profile={},rules=[q for q in o['rules'] if not q.get('always')]);(pathlib.Path(d)/f'ontologies/{g}.json').write_text(json.dumps(o))
   old=R.load(d)
   for i in range(2500):
    q=dict(asset='_'.join(r.sample(W,r.choice([1,2,3]))),actions=r.sample(['idle','slash','zap'],1),sounds=r.sample(['engine_loop','blip'],1))
    if r.random()<.75:q['genre']=r.choice(PROF)
    if r.random()<.3:q['kind']=r.choice([*KIND])
    if r.random()<.3:q['reality']=r.choice(['real','toy','stylized'])
    if r.random()<.5:k=r.choice([*OV]);q['overrides']={k:r.choice(OV[k])}
    try:a=dict(leaves(R.resolve(q,old)))
    except R.SpecError as e:
     with s.assertRaises(R.SpecError) as c:R.resolve(q)
     s.assertEqual(c.exception.errors,e.errors);continue
    b=R.resolve(q);s.assertEqual(a,{k:v for k,v in leaves(b) if k not in FI},q);holds(s,{k:v['value'] for k,v in leaves(b)},q);n+=1
  s.assertGreater(n,1600)
 def test_random_requests_only_raise_spec_errors(s):
  r=random.Random(7);J=[None,True,False,-1,0,.5,2,1e308,float('nan'),10**30,'','x','(','[a',[],[1,2],[2,1],['idle'],['a','a'],{},'(a+)+'];K=[*FI]+['gameplay.doorway_nav_min_m','ui.safe_margin_fraction']*4;good=bad=0
  def any_(f):
   if r.random()<.2 or f['type'] in('string','bool','enum','list'):return r.choice(J+f.get('values',[]))
   lo,hi=f['min'],f['max'];g=lambda:round(lo+(hi-lo)*r.random()**6,4);return int(g()) if f['type']=='int' else g() if f['type']=='number' else sorted([g(),g()])
  for i in range(3000):
   q=dict(asset=r.choice([*KIND.values()]),overrides={k:any_(D['fields'][k]) for k in r.choices(K,k=r.randint(1,3))})
   if r.random()<.8:q['genre']=r.choice(PROF)
   try:p=R.resolve(q)
   except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
  s.assertGreater(good,500);s.assertGreater(bad,500)
if __name__=='__main__':unittest.main()
