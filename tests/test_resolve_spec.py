import copy,io,json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
import resolve_spec as R
D=R.load();G=sorted(D['prof']);KNOWN=['frag_grenade','tactical_truck','rifle'];MAT=D['onto']['materials']
text=lambda s:json.dumps(s,sort_keys=True,indent=1)
def leaves(x,at=''):
 for k,v in x.items():
  if at or k not in('request','warnings','schema_version','grading_mode'):
   if R.is_leaf(v):yield at+k,v
   elif isinstance(v,dict):yield from leaves(v,at+k+'.')
   else:raise AssertionError(f'{at+k} has no tag')
def there(q,path):
 """The value a request:PATH points to; override keys hold dots themselves."""
 while path:
  if path in q:return True
  k=next((k for k in q if path.startswith(k+'.')),None)
  if k is None:return False
  q,path=q[k],path[len(k)+1:]
class ResolveSpec(unittest.TestCase):
 def ok(self,q,data=None):
  before=copy.deepcopy(q);s=R.resolve(q,data);self.assertEqual(q,before);self.sound(s);return s
 def flat(self,q):return R.plain(self.ok(q))
 def codes(self,q):
  with self.assertRaises(R.SpecError) as c:R.resolve(q)
  self.assertTrue(c.exception.errors and all(set(e)=={'code','path','message'} and all(isinstance(v,str) and v for k,v in e.items() if k!='path') for e in c.exception.errors));return [(e['code'],e['path']) for e in c.exception.errors]
 def message(self,q):
  with self.assertRaises(R.SpecError) as c:R.resolve(q)
  return str(c.exception)
 def warned(self,q):return [w['code'] for w in self.ok(q)['warnings']]
 def sound(self,s):
  """What must hold for every resolved spec."""
  L=dict(leaves(s));p=R.plain(s);self.assertTrue(L)
  for k,v in L.items():
   kind,_,at=v['from'].partition(':')
   if kind=='request':self.assertTrue(there(s['request'],at),(k,at))
   else:self.assertIn({'style':'profile'}.get(kind,kind)+':'+at,{*D['rule'],'ontology:materials#limits'} if not self.extra else {v['from'],*D['rule']},k);self.assertEqual(v['source'],'inferred',k)
  g=p['geometry'];self.assertLessEqual(len(g['uv_sets_required']),g['uv_sets_max']);self.assertIs(p['scene_lookdev']['graded'],False);self.assertTrue(g['mask_source'] or not g['mask_channels_required'])
  self.assertFalse(g['nanite'] and 'BLEND' in g['blend_modes_allowed']);self.assertTrue(p['slots']);self.assertEqual(len({x['material_name'] for x in p['slots'].values()}),len(p['slots']))
  for n,x in p['slots'].items():
   lo,hi=x['roughness_range'];self.assertTrue(0<=lo<hi<=1,(n,lo,hi));self.assertLessEqual(x['roughness_std_min'],(hi-lo)/4+1e-9,n);self.assertEqual(x['roughness_rule']=='varied',x['roughness_std_min']>0,n)
   self.assertIn(x['blend_mode'],g['blend_modes_allowed']);self.assertIn(x['metallic'],(0,1));self.assertIn(x['class'],MATCLASS)
   if L[f'slots.{n}.albedo_srgb']['source']=='inferred':self.assertEqual(x['albedo_srgb'] is None,x['metallic']==1,n)
  for n,c in p['animation']['clips'].items():
   f=c['frame_data'];self.assertGreaterEqual(c['last_key_frame'],1)
   if f:
    self.assertEqual(f['total'],f['startup']+f['active']+f['recovery']);self.assertEqual((f['contact_frame'],c['last_key_frame'],c['fps']),(f['startup'],f['total'],f['fps']));w=f['cancel_window'];m=f['root_motion_window']
    self.assertTrue(w is None or f['startup']<=w[0]<=w[1]<f['total'],(n,f));self.assertTrue(m is None or c['root_motion'] and 0<=m[0]<=m[1]<f['total'],(n,f))
 extra=False
 # ---- the user's three
 def test_short_shooter_request(self):
  s=self.ok(dict(asset='tactical_truck',genre='tactical_fps'));p=R.plain(s);self.assertEqual({k:v['preset'] for k,v in p['slots'].items()},dict(hull='painted_military',tires='rubber_tire',glass='reflective_glass',trim='painted_military'))
  self.assertEqual(p['slots']['glass']['roughness_rule'],'smooth_intentional');self.assertEqual(len({tuple(p['slots'][k]['roughness_range']) for k in('hull','tires','glass')}),3);self.assertEqual(s['warnings'],[])
  self.assertEqual((p['geometry']['triangles_max'],p['geometry']['texture_px'],p['animation']['fps'],p['animation']['curve_style']),(25000,2048,30,'realistic'));self.assertTrue(p['animation']['clips']['Truck_Wheel_Spin_Loop']['loop'])
  self.assertEqual(p['audio']['sounds']['SFX_Truck_Engine_Idle_Loop'],dict(kind='loop_3d',channels='mono',loudness_lufs=-18,loudness_tolerance_lu=.5,gapless=True));self.assertEqual((p['audio']['sample_rate_hz'],p['audio']['true_peak_max_dbtp']),(48000,-1))
  self.assertEqual((s['profile']['source'],s['kind']['source']),('explicit','inferred'))
 def test_style_replaces_the_look_only(self):
  a=self.flat(dict(asset='tactical_truck',genre='tactical_fps'));s=self.ok(dict(asset='tactical_truck',genre='tactical_fps',style='toy_plastic'));b=R.plain(s)
  for n,x in b['slots'].items():
   self.assertEqual([x[k] for k in('preset','roughness_range','roughness_std_min','roughness_rule','metallic','metal_share_max','normal_required','wear')],['toy_plastic',[.25,.5],0,'smooth_intentional',0,.005,False,0]);self.assertEqual(x['class'],a['slots'][n]['class'])
   self.assertEqual((s['slots'][n]['preset']['source'],s['slots'][n]['preset']['from']),('explicit','request:style'));self.assertEqual((s['slots'][n]['wear']['source'],s['slots'][n]['wear']['from']),('inferred','style:toy_plastic#molded'))
  for k in('geometry','animation','audio','ui','vfx','dialogue','gameplay','scene_lookdev'):self.assertEqual(a[k],b[k],k)
  self.assertEqual(b,R.plain(R.resolve(dict(asset='tactical_truck',genre='tactical_fps',overrides=dict(style='toy_plastic'))))|{'request':b['request']});self.assertEqual(self.flat(dict(asset='rifle',genre='toy_plastic'))['slots']['barrel']['metallic'],0)
 def test_large_environment_with_combat(self):
  p=self.flat(dict(asset='temple_wall',genre='aaa_nanite',actions=['heavy_attack']));g=p['geometry'];self.assertEqual((p['kind'],p['material_mode'],p['engine']),('environment','master_material_blend','unreal'))
  self.assertEqual((g['triangles_max'],g['uv_sets_required'],g['mask_channels_required'],g['mask_source'],g['blend_modes_allowed'],g['lod_chain_required'],g['uv_sets_max']),(2000000,['TEXCOORD_0','TEXCOORD_1'],True,'COLOR_0',['OPAQUE','MASK'],False,4));self.assertEqual({k:v['preset'] for k,v in p['slots'].items()},{'surface':None})
  self.assertEqual(p['animation']['clips']['heavy_attack']['frame_data'],dict(fps=60,startup=22,active=4,recovery=32,total=58,contact_frame=22,cancel_window=[44,57],root_motion_window=[0,25],sfx_sync=dict(whoosh='notify',impact='confirmed_hit')))
  self.assertGreater(g['triangles_max'],self.flat(dict(asset='temple_wall',genre='tactical_fps'))['geometry']['triangles_max']);self.assertEqual(self.flat(dict(asset='rifle',genre='aaa_nanite'))['geometry']['triangles_max'],500000)
 # ---- same in, same out
 def test_same_bytes(self):
  q=dict(asset='rifle',genre='aaa_nanite',slots=dict(grip=dict(wear=.4,seed=3),scope='glass'),actions=['light_attack','idle'],overrides={'geometry.texture_px':2048,'ui.anchor':'center'});turn=lambda x:{k:turn(x[k]) for k in reversed(list(x))} if isinstance(x,dict) else x
  self.assertEqual(text(R.resolve(q)),text(R.resolve(turn(q))));cmd=[sys.executable,str(root/'tools/resolve_spec.py'),'-'];a,b=(subprocess.run(cmd,input=json.dumps(x),capture_output=True,text=True,env={'PYTHONHASHSEED':h}) for x,h in((q,'1'),(turn(q),'2')));self.assertEqual((a.returncode,a.stdout),(0,b.stdout));self.assertEqual(a.stdout,text(R.resolve(q))+'\n')
 def test_result_shares_nothing_with_the_data(self):
  q=dict(asset='rifle',genre='tactical_fps');a=R.resolve(q);keep=text(a);a['geometry']['blend_modes_allowed']['value'].clear();a['request']['asset']='x';p=R.plain(R.resolve(q));p['slots']['grip']['roughness_range'][0]=9;self.assertEqual(text(R.resolve(q)),keep)
 # ---- the cascade
 def test_each_tier_beats_the_next(self):
  v=lambda k,**q:(lambda x:(x['value'],x['source'],x['from']))(self.ok(dict(asset='tactical_truck')|q)['slots']['hull'][k]);SL=dict(slots=dict(hull=dict(wear=.7)))
  self.assertEqual(v('wear',genre='stylized_rpg',style='toy_plastic',**SL),(.7,'explicit','request:slots.hull.wear'));self.assertEqual(v('wear',genre='stylized_rpg',overrides={'slots.hull.wear':.6}),(.6,'explicit','request:overrides.slots.hull.wear'))
  self.assertEqual(v('wear',genre='stylized_rpg',style='toy_plastic'),(0,'inferred','style:toy_plastic#molded'));self.assertEqual(v('wear',genre='stylized_rpg'),(.1,'inferred','profile:stylized_rpg#matte'));self.assertEqual(v('wear',genre='tactical_fps'),(.3,'inferred','ontology:materials#class.painted'))
  self.assertEqual(v('wear',genre='toy_plastic',style='tactical_realistic'),(.3,'inferred','ontology:materials#class.painted'));x=self.ok(dict(asset='zorb',genre='tactical_fps'))['slots']['body'];self.assertEqual((x['class']['from'],x['roughness_range']['value'],x['roughness_std_min']['value'],x['preset']['value']),('fallback:unknown_part',[.45,.75],.03,'stylized_matte'))
  self.assertEqual(self.ok(dict(asset='frag_grenade',genre='tactical_fps'))['slots']['body']['bevel_mm']['from'],'assets:frag_grenade');a=self.ok(dict(asset='tactical_truck',genre='tactical_fps',overrides={'geometry.triangles_max':9}))['geometry']['triangles_max'];self.assertEqual((a['value'],a['source']),(9,'explicit'))
 def test_coupled_look_values(self):
  h=lambda **k:self.flat(dict(asset='tactical_truck',genre='tactical_fps',slots=dict(hull=k)))['slots']['hull']
  self.assertEqual(h(roughness=.5)['roughness_range'],[.45,.55]);self.assertEqual(h(roughness=1)['roughness_range'],[.95,1]);self.assertEqual(h(roughness=.5)['roughness_std_min'],.025);self.assertIn('std_lowered',self.warned(dict(asset='tactical_truck',genre='tactical_fps',slots=dict(hull=dict(roughness=.5)))))
  x=h(metallic=1);self.assertEqual((x['albedo_srgb'],x['metal_share_max']),(None,1));x=h(roughness_std_min=0);self.assertEqual(x['roughness_rule'],'smooth_intentional');x=h(roughness_rule='smooth_intentional');self.assertEqual(x['roughness_std_min'],0)
  x=h(preset='rubber_tire');self.assertEqual((x['class'],x['roughness_range']),('tire',[.8,1]));x=h(preset='toy_plastic');self.assertEqual((x['class'],x['roughness_range'],x['metallic']),('painted',[.25,.5],0));x=h(**{'class':'glass'});self.assertEqual((x['preset'],x['roughness_rule']),('reflective_glass','smooth_intentional'))
  x=self.flat(dict(asset='tactical_truck',genre='tactical_fps',slots=dict(glass=dict(roughness_rule='varied'))))['slots']['glass'];self.assertEqual(x['roughness_std_min'],.02)
 def test_every_profile_with_every_asset(self):
  shape=lambda s:{k for k,_ in leaves(s)};first={}
  for a in KNOWN+['temple_wall','old_crate','knight','zorb','village_cart']:
   for g in G:
    for st in(None,*sorted(D['styles'])):
     s=self.ok(dict(asset=a,genre=g)|({'style':st} if st else {}));self.assertFalse('project' not in D['prof'][g] and [k for k,v in leaves(s) if v['from']=='fallback:no_genre'],'only a project profile may lean on the general budgets');self.assertEqual(shape(s),first.setdefault(a,shape(s)),(a,g,st))
   self.assertEqual(shape(self.ok(dict(asset=a))),first[a])
 def test_retro_profile(self):
  p=self.flat(dict(asset='temple_wall',genre='retro_ps1',actions=['walk']));self.assertEqual((p['material_mode'],p['geometry']['texture_px'],p['animation']['fps'],p['animation']['curve_style'],p['animation']['clips']['walk']['last_key_frame'],p['slots']['surface']['normal_required']),('single_asset_orm',128,15,'stepped',15,False))
 # ---- words
 def test_keywords(self):
  T=[('glass','glass'),('ScopeOptic','glass'),('front_windows','glass'),('SM_Tires','tire'),('rubber_seal','tire'),('receiver','metal'),('fuse','metal'),('Bumper_01','metal'),('barrel','metal'),('gun_barrel','metal'),('RifleBarrel','metal'),('wooden_barrel','wood'),('wooden_barrels','wood'),('grip','polymer'),('stock','polymer'),('mag','polymer'),('Magazine_LOD0','polymer'),('knives','metal'),('hull','painted'),('crate','painted'),('glass_bottle_crate','painted'),('window_frame','painted'),('glass_housing','painted'),('optic_mount','metal'),('temple','stone'),('Statues','stone'),('cliff','stone'),('T_Wall','stone'),('magnet','unknown'),('firewall','unknown'),('hullabaloo','unknown')]
  for n,c in T:self.assertEqual(self.flat(dict(asset='tactical_truck',genre='tactical_fps',parts=[n]))['slots'][n]['class'],c,n)
  for k,c in dict(vehicle='painted',prop='painted',character='unknown',weapon='unknown').items():self.assertEqual(self.flat(dict(asset='zorb',kind=k,parts=['body']))['slots']['body']['class'],c,k)
  self.assertIn('no_preset',self.warned(dict(asset='rifle',genre='tactical_fps',parts=['wooden_barrel'])));self.assertNotIn('no_preset',self.warned(dict(asset='rifle',genre='tactical_fps',style='toy_plastic',parts=['wooden_barrel'])));self.assertEqual(self.flat(dict(asset='glass_bottle_crate'))['slots']['body']['class'],'painted')
  for n in('SK_FragGrenade','frag grenade','FRAG_GRENADE','frag-grenades'):self.assertEqual(self.ok(dict(asset=n))['kind']['from'],'assets:frag_grenade')
  for n,m in dict(temple='master_material_blend',cliff='master_material_blend',wall_lamp='single_asset_orm',crate='single_asset_orm').items():self.assertEqual(self.flat(dict(asset=n))['material_mode'],m,n)
 def test_sounds_and_actions(self):
  p=self.flat(dict(asset='rifle',genre='tactical_fps',sounds=['UI_Click','MUS_Cave_Loop','AMB_Forest','trailer_mix','door_slam'],actions=['walk','light_attack','reload']));A={k:[v[x] for x in('kind','channels','loudness_lufs','gapless')] for k,v in p['audio']['sounds'].items()}
  self.assertEqual([A[k] for k in('UI_Click','MUS_Cave_Loop','AMB_Forest','trailer_mix','door_slam','SFX_Rifle_Shot_Dry')],[['ui','mono',None,False],['music_loop','stereo',-18,True],['ambience','stereo',-18,True],['full_mix','stereo',-16,False],['one_shot_3d','mono',None,False],['one_shot_3d','mono',None,False]])
  C=p['animation']['clips'];self.assertEqual({k:C[k]['last_key_frame'] for k in C},dict(Rifle_Fire_Cycle=6,Rifle_Reload_Tactical=60,walk=30,light_attack=26,reload=60));self.assertEqual(C['light_attack']['frame_data']['cancel_window'],[14,25]);self.assertEqual((C['walk']['loop'],C['walk']['frame_data']),(True,None))
  self.assertTrue(all(v['root_motion'] and v['loop'] for v in self.flat(dict(asset='zorb',actions=['walk_loop','RunLoop']))['animation']['clips'].values()))
  self.assertEqual({w for w in self.warned(dict(asset='rifle',genre='tactical_fps',sounds=['zorb'],actions=['blip']))},{'unknown_sound','unknown_action'})
 def test_moves_follow_their_frames(self):
  at='animation.clips.heavy_attack.';f=lambda o:self.flat(dict(asset='rifle',genre='tactical_fps',actions=['heavy_attack'],overrides={at+k:v for k,v in o.items()}))['animation']['clips']['heavy_attack']
  x=f({'frame_data.startup':30})['frame_data'];self.assertEqual((x['total'],x['contact_frame'],x['cancel_window'],x['root_motion_window']),(66,30,[52,65],[0,33]));self.assertIsNone(f({'frame_data.recovery':10})['frame_data']['cancel_window']);self.assertIsNone(f({'root_motion':False})['frame_data']['root_motion_window']);self.assertEqual(f({'frame_data.fps':30})['fps'],30)
  q=lambda o:self.codes(dict(asset='rifle',genre='tactical_fps',actions=['heavy_attack'],overrides={at+k:v for k,v in o.items()}))[0][0];self.assertEqual([q({'frame_data.cancel_window':[5,9]}),q({'frame_data.cancel_window':[44,58]}),q({'frame_data.total':60}),q({'last_key_frame':9}),q({'frame_data':None}),q({'root_motion':False,'frame_data.root_motion_window':[0,5]})],['range','range','fixed','conflict','fixed','range'])
 # ---- refusals
 def test_each_error(self):
  t=dict(asset='tactical_truck',genre='tactical_fps');n=dict(asset='tactical_truck',genre='aaa_nanite');o=lambda k,v,b=t:b|dict(overrides={k:v});h=lambda **k:t|dict(slots=dict(hull=k))
  for q,code,path in[({},'missing','asset'),(dict(asset=''),'type','asset'),(dict(asset=5),'type','asset'),(t|dict(gnere=1),'unknown_key','gnere'),(t|dict(genre='tactical_fsp'),'value','genre'),(t|dict(style='toy'),'value','style'),(t|dict(style=['x']),'value','style'),(t|dict(kind='wepon'),'value','kind'),(t|dict(engine='unreel'),'value','engine'),
   (t|dict(slots=dict(hull='pained')),'value','slots.hull'),(h(preset='tactical_metel'),'value','slots.hull.preset'),(h(roughness=1.2),'range','slots.hull.roughness'),(h(roughness=[.5,.5]),'range','slots.hull.roughness'),(h(roughness=[.8,.2]),'range','slots.hull.roughness'),(h(roughness='low'),'type','slots.hull.roughness'),(h(metallic=.5),'value','slots.hull.metallic'),(h(metallic=True),'value','slots.hull.metallic'),
   (h(shine=1),'unknown_key','slots.hull.shine'),(h(wear=.1)|dict(overrides={'slots.hull.wear':.2}),'conflict','overrides.slots.hull.wear'),(h(roughness=.4,roughness_range=[.1,.9]),'conflict','slots.hull.roughness_range'),(t|dict(overrides=dict(genre='retro_ps1')),'conflict','overrides.genre'),(h(preset='rubber_tire',**{'class':'glass'}),'conflict','slots.hull.preset'),(h(roughness_std_min=.2),'range','slots.hull.roughness_std_min'),(h(roughness_std_min=0,roughness_rule='varied'),'conflict','slots.hull.roughness_std_min'),
   (n|dict(slots=dict(glass=dict(blend_mode='BLEND'))),'blend','slots.glass.blend_mode'),(o('geometry.blend_modes_allowed',['OPAQUE','BLEND'],n),'blend','geometry.blend_modes_allowed'),(o('geometry.texture_px',1000),'range','overrides.geometry.texture_px'),(o('geometry.texture_px',1024.),'type','overrides.geometry.texture_px'),(o('geometry.texture_xp',1024),'unknown_path','overrides.geometry.texture_xp'),(o('geometry',{}),'unknown_path','overrides.geometry'),(o('slots.wing.wear',.2),'unknown_path','overrides.slots.wing.wear'),
   (o('scene_lookdev.graded',True),'fixed','overrides.scene_lookdev.graded'),(o('geometry.uv_sets_max',1,dict(asset='temple',genre='aaa_nanite')),'conflict','geometry.uv_sets_max'),(o('geometry.mask_channels_required',True),'conflict','geometry.mask_source'),(o('audio.formats',['mp3']),'value','overrides.audio.formats'),(o('vfx.flashes_per_second_max',9),'range','overrides.vfx.flashes_per_second_max'),(t|dict(parts=[]),'type','parts'),(t|dict(parts=['a.b']),'type','parts'),(t|dict(actions='walk'),'type','actions'),(t|dict(sounds=['a','a']),'conflict','sounds'),(t|dict(slots=[]),'type','slots'),(t|dict(overrides=3),'type','overrides'),(o('slots.hull.material_name','M_tactical_truck_trim'),'conflict','slots.trim.material_name')]:self.assertIn((code,path),self.codes(q),q)
  for q in(None,[],'x',{1:2},dict(asset='a',notes={3}),dict(asset='a',notes=float('nan')),dict(asset='a',parts=('x',))):self.assertEqual(self.codes(q),[('type','request')])
 def test_all_errors_at_once_with_help(self):
  q=dict(genre='tactical_fsp',stile='x',slots=dict(hull=dict(roughness=2,metallic=.5)),overrides={'geometry.texture_px':1000,'geometry.triangels_max':5});self.assertEqual(len(self.codes(q)),7);m=self.message(q)
  for w in('did you mean tactical_fps?','did you mean style?','did you mean geometry.triangles_max?','must be 0 or 1','power of two'):self.assertIn(w,m)
  self.assertIn('use a separate non-Nanite mesh',self.message(dict(asset='rifle',genre='aaa_nanite',slots=dict(grip=dict(blend_mode='BLEND')))))
 def test_warnings(self):
  t=dict(asset='tactical_truck',genre='tactical_fps')
  for q,c in[(t|dict(slots=dict(hull=dict(roughness=.05))),['very_smooth','std_lowered']),(dict(asset='zorb',genre='tactical_fps'),['unknown_asset','unknown_part']),(dict(asset='rifle'),['no_genre']),(dict(asset='rifle',genre='aaa_nanite',engine='godot'),['engine']),(t|dict(slots=dict(hull=dict(metallic=1,albedo_srgb=[90,200]))),['metal_albedo']),(t|dict(notes='anything'),[])]:self.assertEqual(self.warned(q),c,q)
 # ---- data files
 def test_data_is_complete(self):
  C=set(MATCLASS);self.assertEqual({f'ontology:materials#class.{c}' for c in C-{'unknown'}}|{'fallback:class.unknown'},{k for k in D['rule'] if 'class.' in k and 'audio' not in k})
  toy=D['rule']['profile:toy_plastic#molded'];self.assertEqual(set(toy['classes']),C)
  for r in D['rule'].values():self.assertTrue(r['source'].strip() and r['status'] in R.STATUS);[self.assertTrue((root/w.strip('();,:')).exists(),w) for w in r['source'].split() if w.startswith(('docs/','exams/'))]
 def folder(self,d,change):
  for x in('profiles','ontologies'):shutil.copytree(root/'harness'/x,pathlib.Path(d)/x)
  for n,f in change.items():p=pathlib.Path(d)/n;x=json.loads(p.read_text()) if p.exists() else {};f(x);p.write_text(json.dumps(x))
  return R.load(d)
 def test_bad_data_is_refused(self):
  rule=lambda **k:dict(id='x',set={},status='tested',source='s')|k
  for n,f,want in[('ontologies/materials.json',lambda x:x['rules'].append(rule(match=['hulls'],set={'class':'metal'})),"also in rule painted"),('ontologies/materials.json',lambda x:x['rules'][0].pop('source'),'needs set, a source'),('ontologies/ui.json',lambda x:x['defaults'].update(status='sure'),'a status'),('ontologies/materials.json',lambda x:x['rules'].append(rule(set={'roughness_range':[.5,.5]})),'high must be'),('ontologies/materials.json',lambda x:x['rules'].append(rule(set={'roughness_range':[.5,.6],'roughness_std_min':.1})),'out of reach'),
   ('profiles/tactical_fps.json',lambda x:x['rules'].append(rule(set={'roughness_range':[.4,.6]})),'under by_class'),('profiles/tactical_fps.json',lambda x:x['by_class'].append(rule(classes=['gold'],set={'wear':.1})),'known classes'),('profiles/retro_ps1.json',lambda x:x['rules'].append(rule(id='textures')),'used twice')]:
   with tempfile.TemporaryDirectory() as d,self.assertRaises(R.SpecError) as c:self.folder(d,{n:f})
   self.assertIn(want,str(c.exception))
 def test_a_new_ontology_file_plugs_in(self):
  b=lambda **k:dict(set=k,status='starting_point',source='test');geo=lambda x:x.clear() or x.update(id='geometry',schema_version='1.0',section='geometry',defaults=b(uv_padding_min=.0078,uv_overlap_allowed=False,lod_keep=[.4,.6]),by_profile=dict(retro_ps1=b(uv_padding_min=.03)),rules=[dict(id='tiling',modes=['master_material_blend'])|b(uv_overlap_allowed=True),dict(id='soft',kinds=['character'])|b(pole_valence_max=5)])
  with tempfile.TemporaryDirectory() as d:
   N=self.folder(d,{'ontologies/geometry.json':geo});self.extra=True;g=lambda **q:R.plain(self.ok(q,N))['geometry']
   self.assertEqual((g(asset='rifle',genre='tactical_fps')['uv_padding_min'],g(asset='rifle',genre='retro_ps1')['uv_padding_min'],g(asset='temple',genre='aaa_nanite')['uv_overlap_allowed'],g(asset='rifle')['uv_overlap_allowed'],g(asset='knight')['pole_valence_max']),(.0078,.03,True,False,5))
   self.assertEqual(g(asset='rifle',overrides={'geometry.uv_padding_min':.01})['uv_padding_min'],.01);self.assertNotIn('pole_valence_max',g(asset='rifle'))
   with self.assertRaises(R.SpecError):R.resolve(dict(asset='rifle',overrides={'geometry.uv_padding_min':'big'}),N)
 # ---- command line
 def test_command_line(self):
  run=lambda *a,i='':subprocess.run([sys.executable,str(root/'tools/resolve_spec.py'),*a],input=i,capture_output=True,text=True)
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);q=d/'q.json';o=d/'o.json';q.write_text('{"asset":"zorb"}');r=run(str(q),'-o',str(o));self.assertEqual((r.returncode,r.stdout),(0,''));self.assertIn('WARNING unknown_asset',r.stderr);self.assertEqual(o.read_text(),text(R.resolve(dict(asset='zorb')))+'\n');o.unlink()
   for t,w in(('{"asset":"rifle","genre":"x"}','ERROR value genre'),('{"asset":"a","asset":"b"}','written twice'),('{',"not readable JSON"),('{"asset":"a","notes":NaN}','finite'),('['*99999,'not readable JSON')):r=run('-','-o',str(o),i=t);self.assertEqual((r.returncode,r.stdout,o.exists()),(2,'',False));self.assertIn(w,r.stderr);self.assertNotIn('Traceback',r.stderr)
   self.assertEqual(run(str(d/'none.json')).returncode,2)
 # ---- fuzz
 def test_random_valid_requests_resolve(self):
  r=random.Random(7);pick=r.choice;W=['glass','tire','Hull','wooden','barrel','grip','mount','frame','zorb','temple','Body','SM','crate','LOD2','fuse','lamp','x9'];name=lambda:pick(['_','-','']).join(r.sample(W,r.randint(1,3))) or 'a';F=lambda n:round(r.random(),n)
  def slot():
   s={}
   if r.random()<.3:s['class']=pick(MATCLASS)
   elif r.random()<.3:s['preset']=pick(D['fields']['slots.*.preset']['values'])
   if r.random()<.3:s[pick(['roughness','roughness_range'])]=pick([0,1,F(3),sorted([F(3)*.4,.5+F(3)*.5])])
   for k,v in dict(wear=F(2),grime=F(2),seed=r.randint(0,99),metallic=pick([0,1]),tint_srgb=[r.randint(0,255) for _ in 'rgb'],normal_required=pick([True,False]),bevel_mm=[1,2.5],blend_mode=pick(['OPAQUE','MASK']),roughness_rule=pick(['varied','smooth_intentional']),f0_srgb_min=r.randint(0,255)).items():
    if r.random()<.15:s[k]=v
   return s
  for i in range(3000):
   q=dict(asset=pick([*KNOWN,'temple_wall','knight',name(),name()]));O={}
   for k,V in dict(genre=G,style=sorted(D['styles']),kind=D['fields']['kind']['values'],engine=['unreal','godot',None]).items():
    if r.random()<.6:q[k]=pick(V)
   if r.random()<.4:q['parts']=sorted({name() for _ in range(3)})
   if r.random()<.5:q['slots']={name():pick([slot(),pick(MATCLASS)]) for _ in range(2)}
   if r.random()<.4:q['actions']=sorted({pick(['walk','heavy_attack','Light_Attack','blip','reload']) for _ in range(2)})
   if r.random()<.4:q['sounds']=sorted({pick(['UI_Click','wind_loop','zap','music']) for _ in range(2)})
   for k,v in {'geometry.texture_px':2**r.randint(4,13),'geometry.triangles_max':r.randint(1,9999),'animation.fps':r.randint(1,240),'ui.safe_margin_fraction':F(3)/4,'material_mode':pick(['single_asset_orm','master_material_blend']),'geometry.uv_sets_max':r.randint(2,8)}.items():
    if r.random()<.15:O[k]=v
   for a in q.get('actions',[]):
    if 'attack' in a.lower():
     for k in('startup','active','recovery','fps'):
      if r.random()<.3:O[f'animation.clips.{a}.frame_data.{k}']=r.randint(1,60)
   if O:q['overrides']=O
   try:self.sound(R.resolve(q))
   except (R.SpecError,AssertionError) as e:raise AssertionError(f'request {i}: {json.dumps(q)}: {e}') from e
 def test_random_broken_requests_only_raise_spec_errors(self):
  r=random.Random(8);J=[None,True,-1,0,.5,2,1e308,10**400,float('inf'),'','x','é☃','\ud800','glass',[],[1,2],['a','a'],[[]],{},{'a':{}},{'value':1,'source':2,'from':3},{1:2},{'':0},(1,2)];paths=[*D['fields'],'','.','slots','slots.hull','slots..wear','animation.clips.walk','a.b.c.d.e'];bad=0
  for i in range(4000):
   q=dict(asset='tactical_truck',genre='tactical_fps',actions=['walk','heavy_attack'],sounds=['wind']);k=r.random();v=r.choice(J)
   if k<.4:q[r.choice([*R.KEYS,'zz',''])]=v
   elif k<.7:q['overrides']={r.choice(paths).replace('*',r.choice(['hull','heavy_attack','walk','nope','wind'])):v for _ in range(3)}
   else:q['slots']={r.choice(['hull','new','','a.b','value']):{r.choice([x[8:] for x in paths if x.startswith('slots.*')]+['zz']):v,**({'class':r.choice(J)} if r.random()<.3 else {})}}
   try:s=R.resolve(q)
   except R.SpecError as e:bad+=1;self.assertTrue(e.errors)
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   else:self.sound(s);json.dumps(s)
  self.assertGreater(bad,2500)
MATCLASS=D['fields']['slots.*.class']['values']
if __name__=='__main__':unittest.main()
