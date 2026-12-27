"""Reality alignment and reference briefs: real and toy resolve to different numbers in all 8 disciplines, and a bad brief is refused without repeating it."""
import copy,io,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
from unittest import mock
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import resolve_spec as R
D=R.load();O=json.loads((root/'harness/ontologies/reality_alignment.json').read_text());S8=('fabrication','audio','motion','vfx','lighting','ui','level','dialogue');G=(None,'tactical_fps','stylized_rpg','toy_plastic','retro_ps1','aaa_nanite')
T=dict(asset='tactical_truck',genre='tactical_fps');RA='reality_alignment.';FB=RA+'fabrication.'
REF=dict(kind='photo',path='refs/truck_side.jpg',rights_note='own photo');BRIEF=dict(dimensions_m=dict(length=4.85,width=2.1,height=2.4),references=[REF,dict(kind='audio',url='https://example.org/engine.wav',license='CC0')],functional_anchors=['door handles'],must_have=['panel gaps'],must_avoid=['rounded edges'])
full=lambda q=T,**k:R.resolve(q|k);flat=lambda q=T,**k:R.plain(full(q,**k));ov=lambda **k:dict(overrides={RA+a.replace('__','.'):b for a,b in k.items()})
def leaves(x,at=''):
 for k,v in x.items():
  if at or k not in('request','warnings','schema_version'):
   if R.is_leaf(v):yield at+k,v
   else:yield from leaves(v,at+k+'.')
def chosen(p):r=p['reality_alignment'];return {k:r[k]['archetype'] for k in S8 if 'archetype' in r[k]}
class Reality(unittest.TestCase):
 def codes(s,q):
  with s.assertRaises(R.SpecError) as c:R.resolve(q)
  s.said=str(c.exception);return [(e['code'],e['path']) for e in c.exception.errors]
 # ---- real, toy, stylized
 def test_real_and_toy_truck(s):
  a,b=flat(),flat(reality='toy');A,B=(x['reality_alignment'] for x in(a,b));s.assertEqual((A['target'],B['target']),('real','toy'))
  s.assertEqual(chosen(a),dict(fabrication='full_scale_stamped_metal',vfx='material_impact',lighting='natural_daylight',ui='tactical_military_hud',level='human_ergonomic_scale',dialogue='tactical_comms'))
  s.assertEqual(chosen(b),dict(fabrication='miniature_injection_molded',vfx='stylized_vfx',lighting='tabletop_toy_studio',ui='arcade_toy_ui',level='miniature_diorama',dialogue='grounded_conversational'))
  s.assertEqual([x['slots']['hull']['bevel_mm'] for x in(a,b)],[[5,15],[.3,1.5]]);s.assertEqual([x['fabrication']['size_m'] for x in(A,B)],[[1.5,30],[.01,.6]]);s.assertEqual([x['style'] for x in(a,b)],['tactical_realistic','toy_plastic']);s.assertEqual({v['preset'] for v in b['slots'].values()},{'toy_plastic'})
  h,t=A['fabrication']['slots']['hull'],B['fabrication']['slots']['hull'];s.assertEqual([[x['breakup_'+k+'_m'] for k in('smudge','patch','scuff','chip','grain')] for x in(h,t)],[[.25,.06,.02,.006,.0006],[.02,.008,.003,None,.0002]]);s.assertEqual([[x['wear_'+k] for k in('bottom','top','cavity')] for x in(h,t)],[[.6,.3,.5],[0,0,.1]])
  for w in('door handles','side mirrors','wipers','lug nuts'):s.assertIn(w,A['fabrication']['traits']);s.assertNotIn(w,B['fabrication']['traits'])
  s.assertEqual([x['motion']['clips']['Truck_Wheel_Spin_Loop']['archetype'] for x in(A,B)],['heavy_mechanical','light_toy_stylized']);s.assertEqual(b['scene_lookdev']['lighting'],'large softbox key, bright fill, macro framing');s.assertEqual(a['scene_lookdev'],flat()['scene_lookdev']);s.assertIs(b['scene_lookdev']['graded'],False)
  s.assertEqual((full(reality='toy')['style']['source'],full(reality='toy')['style']['from']),('explicit','request:reality'));s.assertEqual(R.plain(full(overrides={'reality':'toy'}))['reality_alignment'],B)
 def test_who_decides_the_target(s):
  t=lambda **q:(lambda x:(x['reality_alignment']['target']['value'],x['reality_alignment']['target']['from'].split('#')[-1]))(R.resolve(q));truck=dict(asset='tactical_truck')
  s.assertEqual(t(**truck),('real','defaults'));s.assertEqual(t(**truck,genre='toy_plastic'),('toy','target.toy_genre'));s.assertEqual(t(**truck,genre='stylized_rpg')[0],'stylized');s.assertEqual(t(asset='toy_truck',genre='stylized_rpg'),('toy','target.toy_word'));s.assertEqual(t(asset='toy_truck',reality='real'),('real','request:reality'));s.assertEqual(t(asset='old_toy_box')[0],'real');s.assertEqual(t(asset='toy_box',genre='toy_plastic')[0],'toy')
  p=flat(asset='toy_truck');c=chosen(p);s.assertEqual((p['style'],p['kind'],c['fabrication'],c['vfx']),('toy_plastic','vehicle','miniature_injection_molded','stylized_vfx'));s.assertEqual([c[k] for k in('lighting','ui','level','dialogue')],['natural_daylight','tactical_military_hud','human_ergonomic_scale','tactical_comms'])
  s.assertEqual(p['scene_lookdev'],flat()['scene_lookdev']);s.assertEqual(flat(genre='toy_plastic')['scene_lookdev']['lighting'],'large soft boxes, bright fill')
 def test_the_toy_look_alone_stays_real(s):
  x=full(style='toy_plastic');s.assertEqual([w['code'] for w in x['warnings']],['look_only']);s.assertEqual(x['reality_alignment']['target']['value'],'real');a,b=R.plain(x)['reality_alignment'],flat()['reality_alignment'];z=b['fabrication']['slots']
  for t in('tires','trim'):[z[t].update({k:None}) for k in z[t] if k.startswith('zone_')] # shiny plastic has no tire roughness zones
  s.assertEqual(a,b);s.assertEqual(flat(reality='toy',style='tactical_realistic')['slots']['hull']['preset'],'painted_military')
 # ---- fabrication
 def test_parts_choose_their_material(s):
  z=flat(asset='shell',kind='throwable',parts=['cast_iron_body','machined_fuse'])['reality_alignment']['fabrication'];s.assertEqual({k:v['archetype'] for k,v in z['slots'].items()},dict(cast_iron_body='cast_iron',machined_fuse='machined_aluminum'));s.assertEqual(z['archetype'],'cast_iron')
  s.assertEqual(chosen(flat(asset='temple_wall'))['fabrication'],'organic_natural');g=flat(asset='rifle')['reality_alignment']['fabrication']['slots'];s.assertEqual((g['grip']['archetype'],g['grip']['breakup_smudge_m'],g['receiver']['archetype']),(None,.03,'machined_aluminum'))
 def test_held_items_have_no_up_side(s):
  for a in('rifle','frag_grenade'):
   f=flat(asset=a)['reality_alignment']['fabrication'];s.assertEqual((f['up_axis'],f['ground_contact']),(None,False));s.assertTrue(all((x['wear_bottom'],x['wear_top'],x['grime_height_m'])==(0,0,None) and x['wear_cavity']>0 for x in f['slots'].values()))
  h=FB+'slots.receiver.';s.assertIn(('conflict','overrides.'+h+'wear_bottom'),s.codes(dict(asset='rifle',overrides={h+'wear_bottom':.4})));s.assertEqual(flat(asset='rifle',overrides={h+'wear_bottom':.4,FB+'up_axis':'+Y'})['reality_alignment']['fabrication']['slots']['receiver']['wear_bottom'],.4)
  f=flat()['reality_alignment']['fabrication'];s.assertEqual((f['up_axis'],f['ground_contact'],f['view'],f['long_side_human_m'],f['breakup_min_texels'],f['tabletop_height_max_m'],f['eye_height_m']),('+Y',True,'auto',2.5,4,1.2,1.6))
 def test_tire_zones(s):
  z=lambda **k:flat(**k)['reality_alignment']['fabrication']['slots'];x=z();s.assertEqual([x['tires']['zone_'+k] for k in('tread','sidewall','shoulder','hub')],[.95,.86,.9,None]);s.assertEqual((x['trim']['zone_hub'],x['hull']['zone_hub'],x['glass']['breakup_smudge_m'],x['tires']['breakup_smudge_m']),(.55,None,None,.15))
  s.assertIsNone(z(slots=dict(tires=dict(roughness=.6)))['tires']['zone_tread']);s.assertIsNone(z(reality='toy')['tires']['zone_tread']);s.assertIn(('range','overrides.'+FB+'slots.tires.zone_tread'),s.codes(T|dict(overrides={FB+'slots.tires.zone_tread':.2})))
 # ---- explicit choices
 def test_an_explicit_archetype_brings_its_numbers(s):
  p=flat(sounds=['gunshot'],**ov(audio__sounds__gunshot__archetype='toy_arcade_sfx',lighting__archetype='tactical_night',dialogue__archetype='stylized_theatrical',fabrication__archetype='cast_iron'));r=p['reality_alignment'];g=r['audio']['sounds']['gunshot']
  s.assertEqual((g['attack_ms_max'],g['decay_20db_ms'],r['dialogue']['words_per_line_max'],r['fabrication']['slots']['hull']['wall_mm'],r['fabrication']['slots']['trim']['archetype']),(30,None,30,[3,12],'full_scale_stamped_metal'));s.assertIn('practical lamps',p['scene_lookdev']['lighting'])
  p=flat(**ov(fabrication__archetype='miniature_injection_molded'));s.assertEqual((p['reality_alignment']['fabrication']['size_m'],p['slots']['hull']['bevel_mm'],p['reality_alignment']['target']),([.01,.6],[.3,1.5],'real'));s.assertEqual(flat(slots=dict(hull=dict(bevel_mm=[4,9])),reality='toy')['slots']['hull']['bevel_mm'],[4,9])
  s.assertIn(('conflict','overrides.'+FB+'slots.hull.archetype'),s.codes(T|ov(fabrication__archetype='cast_iron',fabrication__slots__hull__archetype='organic_natural')));s.assertIn(('value','overrides.'+FB+'archetype'),s.codes(T|ov(fabrication__archetype='cast_irn')));s.assertIn('did you mean cast_iron?',s.said)
  s.assertEqual(s.codes(T|dict(reality='toi')),[('value','reality')]);s.assertIn('unknown reality',s.said);x=full(sounds=['gunshot'],**ov(audio__sounds__gunshot__archetype=None))['reality_alignment']['audio']['sounds']['gunshot'];s.assertIsNone(x['attack_ms_max']['value']);s.assertEqual(x['archetype']['source'],'explicit')
 # ---- sound and motion
 def test_sounds(s):
  a=lambda n,**k:flat(sounds=[n],**k);k=lambda n,**q:(lambda p:(p['audio']['sounds'][n]['kind'],p['reality_alignment']['audio']['sounds'][n]['archetype']))(a(n,**q));o='one_shot_3d'
  for n,w in dict(gunshot='ballistic_weapon',SFX_Rifle_Shot_Dry='ballistic_weapon',reload='mechanical_foley_sequence',car_acceleration='engine_acceleration',engine_accel='engine_acceleration',engine_rev='engine_acceleration',bird_call='organic_ambient_bio',bird_song='organic_ambient_bio',SFX_Rifle_Mag_Click=None,SFX_Grenade_PinPull=None,SFX_Grenade_Explode=None,toy_shot='toy_arcade_sfx').items():s.assertEqual(k(n),(o,w),n);s.assertNotIn('unknown_sound',[x['code'] for x in full(sounds=[n])['warnings']])
  for n,w in dict(SFX_Truck_Engine_Idle_Loop=('loop_3d',None),engine_accel_loop=('loop_3d',None),AMB_Birds=('ambience','organic_ambient_bio'),ui_reload=('ui',None),theme_song=('music_loop',None)).items():s.assertEqual(k(n),w,n)
  s.assertEqual({k(n,reality='toy')[1] for n in('gunshot','bird_call','car_acceleration','SFX_Truck_Engine_Idle_Loop')},{'toy_arcade_sfx'})
  x=a('gunshot')['reality_alignment']['audio']['sounds']['gunshot'];s.assertEqual({k:v for k,v in x.items() if v is not None},dict(archetype='ballistic_weapon',perspective='close_dry',attack_ms_max=10,decay_20db_ms=[15,800],crack_share_min=.08,punch_share_min=.12,dulling_db_min=2.5))
 def test_motion(s):
  m=lambda q,*a:{k:v['archetype'] for k,v in flat(q,actions=list(a))['reality_alignment']['motion']['clips'].items()};s.assertEqual(m(dict(asset='rifle'),'inspect'),dict(Rifle_Fire_Cycle='snappy_tactical',Rifle_Reload_Tactical='snappy_tactical',inspect='snappy_tactical'));s.assertEqual(m(dict(asset='soldier'),'walk','reload'),dict(walk=None,reload='snappy_tactical'));s.assertEqual(m(T,'turret_turn')['turret_turn'],'heavy_mechanical')
 def test_disciplines_per_genre(s):
  n=lambda **q:chosen(flat(**q));s.assertEqual(n(asset='rifle')['vfx'],'ballistic_muzzle_smoke');x=n(genre='stylized_rpg');s.assertEqual((x['ui'],x['dialogue'],x['vfx'],x['lighting']),('diegetic_craft','grounded_conversational','stylized_vfx',None));s.assertEqual(n(genre='stylized_rpg',reality='stylized')['dialogue'],'stylized_theatrical');s.assertEqual(n(genre='aaa_nanite')['lighting'],'natural_daylight')
  l=flat()['reality_alignment']['level'];s.assertEqual((l['doorway_height_m'],l['counter_height_m'],l['waist_cover_m']),(2.2,.9,1.1))
  for g in G:
   for k in('real','toy','stylized'):p=flat(genre=g,reality=k) if g else R.plain(R.resolve(dict(asset='temple',reality=k)));h=p['reality_alignment']['level']['doorway_height_m'];s.assertTrue(h is None if k=='toy' else h>=p['gameplay']['doorway_min_m'][1])
  s.assertIn(('conflict',RA+'level.doorway_height_m'),s.codes(T|ov(level__doorway_height_m=1.9)));s.assertEqual(flat(overrides={'gameplay.doorway_min_m':[1,4]})['reality_alignment']['level']['doorway_height_m'],4)
 # ---- reference brief
 def test_brief_reaches_the_spec(s):
  x=full(reference_brief=BRIEF);p=R.plain(x)['reference_brief'];s.assertEqual(p,BRIEF);s.assertEqual(x['warnings'],[]);s.assertEqual(x['reference_brief']['dimensions_m']['length'],{'value':4.85,'source':'explicit','from':'request:reference_brief.dimensions_m.length'})
  e=dict(dimensions_m=dict(length=None,width=None,height=None),references=[],functional_anchors=[],must_have=[],must_avoid=[]);s.assertEqual(flat()['reference_brief'],e);s.assertEqual(flat(reference_brief={})['reference_brief'],e)
  a,b=flat(),flat(reference_brief=BRIEF);[x.pop(k) for x in(a,b) for k in('request','reference_brief')];s.assertEqual(a,b) # a brief never moves a limit
 def test_scale_must_fit(s):
  q=lambda n,**k:T|dict(reference_brief=dict(dimensions_m=dict(length=n)))|k;at=[('scale','reference_brief.dimensions_m')];s.assertEqual(s.codes(q(.15)),at);s.assertIn('"reality": "toy"',s.said);s.assertEqual(s.codes(q(485)),at);s.assertIn('meters',s.said);s.assertEqual(s.codes(q(4.85,reality='toy')),at);R.resolve(q(.15,reality='toy'));R.resolve(q(485,overrides={FB+'size_m':[1.5,500]}))
 def test_contradictions(s):
  s.assertEqual(s.codes(T|dict(reference_brief=dict(must_have=['Panel  gaps'],must_avoid=['wipers','panel gaps']))),[('conflict','reference_brief.must_have[0]')])
  x=full(reference_brief=dict(must_avoid=['wipers']));s.assertEqual([w['code'] for w in x['warnings']],['brief_wins']);t=x['reality_alignment']['fabrication']['traits'];s.assertEqual((t['value'],t['from']),(['door handles','side mirrors','lug nuts','interior behind the glass'],'request:reference_brief.must_avoid'))
 def test_brief_refusals_keep_secrets(s):
  b=lambda **k:T|dict(reference_brief=k);ref=lambda **k:b(references=[{a:v for a,v in (REF|k).items() if v is not None}]);R0='reference_brief.references[0]';dim='reference_brief.dimensions_m'
  for q,code,path in[(T|dict(reference_brief=None),'type','reference_brief'),(T|dict(reference_brief=[]),'type','reference_brief'),(b(zzsecret=1),'unknown_key','reference_brief'),(b(dimensions_m={}),'missing',dim),(b(dimensions_m=dict(length=0)),'range',dim+'.length'),(b(dimensions_m=dict(length=True)),'type',dim+'.length'),(b(dimensions_m=dict(length=None)),'type',dim+'.length'),(b(dimensions_m=dict(length=10**400)),'range',dim+'.length'),(b(dimensions_m=dict(depth=2)),'unknown_key',dim),
   (b(references=[REF]*17),'range','reference_brief.references'),(b(references=['x']),'type',R0),(ref(kind='zzsecret'),'value',R0+'.kind'),(ref(kind=None),'missing',R0+'.kind'),(ref(url='https://a.org/x'),'conflict',R0),(ref(path=None),'missing',R0),(ref(rights_note=None),'missing',R0),(ref(note='x'*161),'range',R0+'.note'),(ref(zzsecret=1),'unknown_key',R0),
   (b(must_have=['x']*25),'range','reference_brief.must_have'),(b(must_have=['  ']),'value','reference_brief.must_have[0]'),(b(must_avoid=['a\nb']),'value','reference_brief.must_avoid[0]'),(b(functional_anchors=[3]),'type','reference_brief.functional_anchors[0]'),(b(functional_anchors=['é'*160]*24,must_have=['é'*160]*24,must_avoid=['☃'*160]*24,references=[REF|dict(note='☃'*160,license='☃'*160,rights_note='☃'*160)]*16),'range','reference_brief')]:s.assertIn((code,path),s.codes(q),str(q)[:200]);s.assertNotIn('zzsecret',s.said)
  for x in('/home/zzsecret/a.jpg','../zzsecret.jpg','a/../zzsecret','a/..','./zzsecret','C:\\zzsecret','C:/zzsecret','~/zzsecret','file:zzsecret','a\\zzsecret','zzsecret\n','.zzsecret','','x'*301):c=s.codes(ref(path=x));s.assertEqual(c[0][1],R0+'.path',x);s.assertNotIn('zzsecret',s.said);s.assertNotIn('/home',s.said)
  for x in('http://zzsecret.org/a','https://me:zzsecret@a.org/x','https://a.org/x?key=zzsecret','https://a.org/#zzsecret','https://localhost/zzsecret','https://10.0.0.1/zzsecret','https://a.org:80/zzsecret','ftp://a.org','https://a.org/zz secret','https://a.org/x\n','javascript:zzsecret'):s.assertEqual(s.codes(ref(path=None,url=x))[0][1],R0+'.url',x);s.assertNotIn('zzsecret',s.said)
  for x in('refs/a b/truck-1.v2.jpg','a','_x/y..z.png'):R.resolve(ref(path=x))
  for k in('dimensions_m.length','references','must_have'):s.assertEqual(s.codes(T|dict(overrides={'reference_brief.'+k:[1]}))[0][0],'fixed')
  s.assertGreaterEqual(len(s.codes(T|dict(reality='x',reference_brief=dict(dimensions_m=dict(length=-1),must_have=[''],references=[{}])))),5)
 def test_resolving_opens_nothing(s):
  R.load();no=mock.Mock(side_effect=AssertionError('touched the disk or the network'))
  with mock.patch('builtins.open',no),mock.patch('io.open',no),mock.patch('os.stat',no),mock.patch('socket.socket',no):full(reference_brief=BRIEF)
 def test_command_checks_local_references(s):
  run=lambda p:subprocess.run([sys.executable,str(root/'tools/resolve_spec.py'),str(p)],capture_output=True,text=True)
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);q=d/'q.json';q.write_text(json.dumps(T|dict(reference_brief=BRIEF)));r=run(q);s.assertEqual(r.returncode,0);s.assertIn('WARNING reference_missing reference_brief.references[0].path',r.stderr);s.assertNotIn('references[1]',r.stderr);a=r.stdout
   (d/'refs').mkdir();f=d/'refs/truck_side.jpg';f.write_bytes(b'x');r=run(q);s.assertEqual((r.stderr,r.stdout),('',a))
   with f.open('wb') as h:h.truncate(50_000_001)
   s.assertIn('reference_large',run(q).stderr)
 # ---- the data
 def test_one_shape_and_every_source_exists(s):
  for a in('tactical_truck','rifle','temple_wall','zorb'):
   shape=None
   for g in G:
    for st in(None,'toy_plastic'):
     for k in(None,'real','toy','stylized'):
      x=dict(leaves(R.resolve(dict(asset=a,sounds=['gunshot','x9'])|{n:v for n,v in(('genre',g),('style',st),('reality',k)) if v})));shape=shape or set(x);s.assertEqual(set(x),shape)
      for n,v in x.items():
       if n.startswith(('reality','reference')):
        s.assertTrue(v['from'] in D['rule'] or v['from'].startswith('request:'),(n,v));f=R.field(D,n)
        if n.startswith('reality'):s.assertIsNone(R.wrong(v['value'],f),(n,v))
 def test_every_field_and_archetype(s):
  for k,f in O['fields'].items():s.assertIn(f['check'],('headless','reviewer','handoff'),k)
  s.assertEqual({a.split('.')[0] for a in O['archetypes']},set(S8));used={p['id'].split('.')[1]+'.'+p['archetype'] for p in O['picks']};s.assertEqual(set(O['archetypes'])-used,{'lighting.tactical_night'}) # night is only for a request that asks
  for a,x in O['archetypes'].items():
   d,n=a.split('.');k=dict(fabrication='fabrication.slots.hull',audio='audio.sounds.gunshot',motion='motion.clips.Truck_Wheel_Spin_Loop').get(d,d);r=flat(sounds=['gunshot'],overrides={f'{RA}{k}.archetype':n})['reality_alignment']
   for p in k.split('.'):r=r[p]
   s.assertEqual({y:r[y] for y in x['set']},x['set'],a)
   if d=='fabrication':s.assertEqual(sum(y.startswith(('breakup_','wear_')) for y in x['set']),8,a)
  for x in[O['defaults'],*O['rules'],*O['archetypes'].values(),*O['under'],*O['picks']]:s.assertEqual(x['status'],'starting_point');s.assertGreater(len(x['source']),10)
  s.assertLess(O['archetypes']['fabrication.miniature_injection_molded']['set']['breakup_smudge_m'],.6/2)
 def test_bad_data_is_refused(s):
  F='ontologies/reality_alignment.json';B='schemas/reference_brief.schema.json'
  for n,f,want in[(F,lambda x:x['archetypes']['audio.ballistic_weapon']['set'].update(loud=1),'not a declared field'),(F,lambda x:x['archetypes']['audio.ballistic_weapon']['set'].update(attack_ms_max='x'),'needs a number'),(F,lambda x:x['archetypes']['ui.arcade_toy_ui'].pop('source'),'needs set, a source'),(F,lambda x:x['picks'][0].update(archetype='gold'),'known archetype'),(F,lambda x:x['picks'][2].update(match=['cast']),'is also in'),(F,lambda x:x['under'].append(x['under'][0]),'used twice'),
   (B,lambda x:x.update(format='x'),'not supported: format'),(B,lambda x:x['properties']['dimensions_m'].pop('additionalProperties'),'additionalProperties false'),(B,lambda x:x['properties']['must_have']['items'].update(pattern='('),'cannot be read'),(B,lambda x:x['properties']['must_have'].pop('items'),'needs a type')]:
   with tempfile.TemporaryDirectory() as d:
    for y in('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/y,pathlib.Path(d)/y)
    p=pathlib.Path(d)/n;x=json.loads(p.read_text());f(x);p.write_text(json.dumps(x))
    with s.assertRaises(R.SpecError) as c:R.load(d)
    s.assertIn(want,str(c.exception))
 def test_same_bytes_in_any_order(s):
  turn=lambda x:{k:turn(x[k]) for k in reversed(list(x))} if isinstance(x,dict) else x;q=T|dict(reality='toy',sounds=['gunshot'],reference_brief=BRIEF|dict(dimensions_m=dict(length=.2,height=.1)));k=copy.deepcopy(q);w=lambda x:json.dumps(R.resolve(x),sort_keys=True);s.assertEqual(w(q),w(turn(q)));s.assertEqual(q,k)
 # ---- random requests
 def test_random_requests_only_raise_spec_errors(s):
  r=random.Random(11);J=[None,True,-1,0,.15,3,5,1e308,10**400,float('nan'),'','x','\ud800','toy','cast_iron','+Y',[],[1,2],['a'],['a','a'],[None],[[]],{},{'a':1},{1:2},'/etc/x','https://a.org/x'];paths=[k for k in D['fields'] if k.startswith(('reality','reference'))];SC=D['brief']['properties'];good=bad=0
  def brief():
   b=copy.deepcopy(BRIEF)
   for _ in range(r.randint(0,2)):
    z=r.random();v=r.choice(J)
    if z<.3:b[r.choice([*SC,'zz'])]=v
    elif z<.6 and isinstance(b.get('dimensions_m'),dict):b['dimensions_m'][r.choice(['length','width','height','zz'])]=r.choice([v,r.uniform(.01,40)])
    elif z<.8 and isinstance(b.get('references'),list) and b['references'] and isinstance(b['references'][0],dict):b['references'][0][r.choice(['kind','path','url','license','rights_note','note','zz'])]=v
    else:
     k=r.choice(['must_have','must_avoid','functional_anchors'])
     if isinstance(b.get(k),list):b[k]=b[k]+[r.choice([v,'wipers','mold parting line','soft'])]
   return b
  for i in range(3500):
   q=dict(asset=r.choice(['tactical_truck','rifle','frag_grenade','toy_truck','temple','zorb','toy_box']),sounds=['gunshot','bird'],actions=['walk'])
   if r.random()<.7:q['genre']=r.choice(G[1:])
   if r.random()<.5:q['reality']=r.choice(['real','toy','stylized','stylized',r.choice(J)])
   if r.random()<.2:q['style']='toy_plastic'
   if r.random()<.6:q['reference_brief']=brief() if r.random()<.9 else r.choice(J)
   if r.random()<.4:q['overrides']={r.choice(paths).replace('*',r.choice(['hull','gunshot','walk','receiver','body','nope'])):r.choice(J+['toy_arcade_sfx','stylized_theatrical']) for _ in range(r.randint(1,2))}
   try:x=R.resolve(q)
   except R.SpecError as e:bad+=1;s.assertTrue(e.errors);s.assertNotIn('/etc/x',''.join(y['message'] for y in e.errors if y['path'].startswith('reference_brief')));continue
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   good+=1;json.dumps(x);p=R.plain(x)['reality_alignment']
   for n,z in p['fabrication']['slots'].items():s.assertTrue(p['fabrication']['up_axis'] or z['wear_bottom']==z['wear_top']==0,q)
  s.assertGreater(good,500);s.assertGreater(bad,1000)
if __name__=='__main__':unittest.main()
