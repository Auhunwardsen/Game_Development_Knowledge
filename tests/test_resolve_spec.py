"""Spec resolver and all domain ontologies (core, geometry, reality alignment, ingestion, waves A-F).

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_resolve_spec():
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
      for i in range(3000 if _DEEP_FUZZ else 120):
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
      for i in range(4000 if _DEEP_FUZZ else 160):
       q=dict(asset='tactical_truck',genre='tactical_fps',actions=['walk','heavy_attack'],sounds=['wind']);k=r.random();v=r.choice(J)
       if k<.4:q[r.choice([*R.KEYS,'zz',''])]=v
       elif k<.7:q['overrides']={r.choice(paths).replace('*',r.choice(['hull','heavy_attack','walk','nope','wind'])):v for _ in range(3)}
       else:q['slots']={r.choice(['hull','new','','a.b','value']):{r.choice([x[8:] for x in paths if x.startswith('slots.*')]+['zz']):v,**({'class':r.choice(J)} if r.random()<.3 else {})}}
       try:s=R.resolve(q)
       except R.SpecError as e:bad+=1;self.assertTrue(e.errors)
       except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
       else:self.sound(s);json.dumps(s)
      self.assertGreater(bad,(2500 if _DEEP_FUZZ else 71))
    MATCLASS=D['fields']['slots.*.class']['values']
    return {'ResolveSpec': ResolveSpec}

for _cls_name, _cls_obj in _section_resolve_spec().items():
    _export = {'ResolveSpec': 'ResolveSpec'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_geometry_ontology():
    """Mesh limits: every UV, LOD and bend value resolves by itself for each genre profile and each kind."""
    import json,pathlib,sys,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
    import resolve_spec as S
    O=json.loads((root/'harness/ontologies/geometry.json').read_text());F=set(O['fields']);PROF=('tactical_fps','stylized_rpg','retro_ps1','toy_plastic','aaa_nanite')
    KIND=dict(weapon='rifle',throwable='frag_grenade',vehicle='tactical_truck',prop='crate',environment='temple',character='soldier');FLOOR=dict(weapon=500,throwable=200,vehicle=800,character=800,prop=100,environment=100)
    geo=lambda kind='prop',genre=None,**o:S.plain(S.resolve(dict(asset=KIND[kind],overrides={'geometry.'+k:v for k,v in o.items()})|({'genre':genre} if genre else {})))['geometry']
    class Geometry(unittest.TestCase):
     def test_every_profile_and_kind(s):
      for p in (None,*PROF):
       for k in KIND:
        t=S.resolve(dict(asset=KIND[k])|({'genre':p} if p else {}));g=t['geometry'];v=S.plain(t)
        s.assertEqual(v['kind'],k);s.assertLessEqual({x.split('.')[1] for x in F},set(g))
        for x in F:s.assertEqual(g[x[9:]]['source'],'inferred');s.assertTrue(g[x[9:]]['from'].startswith('ontology:geometry#'),(x,g[x[9:]]));s.assertIsNone(S.wrong(g[x[9:]]['value'],O['fields'][x]),(p,k,x))
        g=v['geometry'];s.assertIs(g['deformation_required'],k=='character');s.assertEqual(g['lod_triangles_min'],50 if p=='retro_ps1' else FLOOR[k]*6//10 if p in('stylized_rpg','toy_plastic') else FLOOR[k]);s.assertLess(g['lod_triangles_min'],g['triangles_max'])
     def test_values_per_profile(s):
      T=dict(uv_density_ratio_max=(1.25,1.5,2,1.25,1.5),uv_stretch_p95_max=(1.5,1.5,2,1.5,1.5),uv_stretch_face_max=(2.5,2.5,4,2.5,2.5),uv_stretch_area_share_max=(.001,.001,.01,.001,.001),lod_levels_min=(3,3,1,3,1),bend_loops_min=(3,3,2,3,3),crease_pole_edges_max=(5,5,8,5,5),bend_quad_share_min=(.9,.9,0,.9,.9),bend_regular_share_min=(.75,.75,0,.75,.75),bend_stretch_max=(3,3,4,3,3),lod_chain_required=(True,True,False,True,False),nanite=(False,False,False,False,True))
      for f,V in T.items():s.assertEqual(tuple(geo('character',p)[f] for p in PROF),V,f)
      for p in PROF:g=geo('weapon',p);s.assertEqual((g['uv_padding_ratio'],g['lod_keep_ratio'],g['lod_outline_min'],g['uv_shared_charts'],g['uv_density_override_slots'],g['cage_sides_max']),(.0078125,[.35,.6],[.97,.95,.9],'identical_parts',None,4))
     def test_padding_follows_the_picture(s):s.assertEqual([.0078125*x for x in(512,1024,2048,4096)],[4,8,16,32])
     def test_virtual_geometry_needs_no_lod_chain(s):
      for k in KIND:g=geo(k,'aaa_nanite');s.assertEqual((g['nanite'],g['lod_chain_required'],g['lod_levels_min']),(True,False,1),k)
     def test_an_explicit_override_wins(s):
      new=dict(uv_padding_ratio=.01,uv_padding_px_min=4,uv_shared_charts='forbid',uv_stretch_p95_max=3,uv_stretch_face_max=9,uv_stretch_area_share_max=.2,uv_density_ratio_max=4,uv_density_override_slots=['body'],lod_levels_min=2,lod_keep_ratio=[.2,.8],lod_bounds_max_percent=9,lod_outline_min=[.9,.8,.7],lod_triangles_min=77,deformation_required=True,bend_weight_min=.1,bend_loops_min=5,crease_pole_edges_max=6,cage_sides_max=5,quad_cage_required=True,bend_quad_share_min=.5,bend_regular_share_min=.4,bend_triangle_area_min=.1,bend_girth_min=.5,bend_pivot_offset_max=2,bend_seam_weight_gap_max=.1,bend_test_deg=60,bend_stretch_max=5)
      s.assertEqual({'geometry.'+k for k in new},F)
      for p in (None,*PROF):
       g=geo('weapon',p,**new);s.assertEqual({k:g[k] for k in new},new,p)
      t=S.resolve(dict(asset='soldier',genre='retro_ps1',overrides={'geometry.deformation_required':False}))['geometry']['deformation_required'];s.assertEqual((t['value'],t['source'],t['from']),(False,'explicit','request:overrides.geometry.deformation_required'))
     def test_impossible_values_are_refused(s):
      for k,v in dict(uv_padding_ratio=.5,uv_shared_charts='maybe',lod_keep_ratio=[.6,.35],lod_outline_min=[.9,.8],bend_loops_min=2.5,deformation_required=1,bend_test_deg=170,uv_density_override_slots=[]).items():
       with s.assertRaises(S.SpecError,msg=k):geo('prop',None,**{k:v})
     def test_every_rule_has_a_status_and_a_source(s):
      R=[O['defaults'],*O['by_profile'].values(),*O['rules']];s.assertEqual(set(O['by_profile']),set(PROF));s.assertEqual({'geometry.'+k for k in O['defaults']['set']},F)
      for r in R:s.assertIn(r['status'],S.STATUS);s.assertGreater(len(r['source'].strip()),10);s.assertLessEqual({'geometry.'+k for k in r['set']},F)
      s.assertFalse([r for r in R if r['status']=='tested']) # none of these limits was proven on a finished game asset
    return {'Geometry': Geometry}

for _cls_name, _cls_obj in _section_geometry_ontology().items():
    _export = {'Geometry': 'Geometry'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_reality_alignment():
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
      for i in range(3500 if _DEEP_FUZZ else 140):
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
      s.assertGreater(good,(500 if _DEEP_FUZZ else 14));s.assertGreater(bad,(1000 if _DEEP_FUZZ else 28))
    return {'Reality': Reality}

for _cls_name, _cls_obj in _section_reality_alignment().items():
    _export = {'Reality': 'Reality'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_ingestion_ontology():
    """Mesh intake, baking and detail maps: every request gets the same fields, numbers owned elsewhere are followed and never repeated, old output stays as it was, and no mesh made by others is in the repository without its note."""
    import copy,json,math,pathlib,random,re,shutil,subprocess,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
    import resolve_spec as R
    O=json.loads((root/'harness/ontologies/ingestion.json').read_text());D=R.load();FI=O['fields'];S=R.schema('detail_maps');NEW=('ingestion','detail_maps');I='ingestion.';M='detail_maps.slots.';VAL=('micro_surface_class','tile_size_meters','detail_normal_strength','detail_roughness_delta','layer')
    T='tactical_fps';PROF=(None,T,'stylized_rpg','retro_ps1','toy_plastic','aaa_nanite');KIND=dict(weapon='rifle',throwable='frag_grenade',vehicle='tactical_truck',prop='crate',environment='temple_wall',character='soldier')
    PANEL=dict(asset='panel',kind='prop',slots=dict(body='painted',hardware='metal'))
    def full(asset='panel',genre=T,ov=None,**k):return R.resolve((PANEL if asset=='panel' else {})|dict(asset=asset,**k)|({'genre':genre} if genre else {})|({'overrides':ov} if ov else {}))
    def leaves(x,at=''):
     for k,v in x.items():
      if at or k not in('request','warnings','schema_version'):
       if R.is_leaf(v):yield at+k,v
       else:yield from leaves(v,at+k+'.')
    def values(*a,**k):return {k:v['value'] for k,v in leaves(full(*a,**k))}
    def one(slot,cls,asset='panel',**k):return R.plain(full(asset,slots={slot:cls},parts=[slot],kind=k.pop('kind','prop'),**k))['detail_maps']['slots'][slot]
    def holds(s,v,q=None):
     """What every resolved spec keeps, whatever was asked."""
     px=v['geometry.texture_px'];s.assertEqual((v[I+'bake_px'],v[I+'margin_px']),(px,max(math.ceil(v['geometry.uv_padding_ratio']*px-1e-6),math.ceil(v['geometry.uv_padding_px_min']))),q);s.assertGreater(v[I+'ray_distance_ratio'],v[I+'cage_extrusion_ratio'],q)
     p=v['environment.pivot'];p and s.assertEqual(v[I+'origin'],p.replace('base_center','ground_center'),q);slots=sorted({k.split('.')[1] for k in v if k.startswith('slots.')});s.assertLessEqual(set(v[I+'metallic_slots']),set(slots))
     for t in slots:
      d={k:v[f'{M}{t}.{k}'] for k in(*VAL,'reason')};on=d['micro_surface_class'] is not None;s.assertEqual([d[k] is not None for k in(*VAL,'reason')],[on]*5+[not on],(q,d))
      if on:s.assertEqual(R.check_document(dict(schema_version='1.0',slot=t,**{k:d[k] for k in VAL}),'detail_maps'),[],q)
    MADE={'exams/golden/fps_slice/SK_FragGrenade.glb':'lab/fps_slice/assets.py','exams/golden/fps_slice/SK_Rifle_Carbine.glb':'lab/fps_slice/assets.py','exams/golden/fps_slice/SK_TacticalTruck.glb':'lab/fps_slice/assets.py',**{f'lab/godot/assets/{n}.glb':'lab/blender/build_assets.py' for n in('character','rover','terrain')},**{'assets/batches/toolchain-0001/utility_case.'+x:'assets/batches/toolchain-0001/make_prop.py' for x in('blend','fbx','glb')}} # meshes made by a script of this repository
    SYNTHETIC_QA={'studio/examples/Aligned_Skeleton_Demo.gltf','archive/trials/v20_trial/native/rotation.gltf'}
    MESH=re.compile(r'.*\.(glb|gltf|fbx|obj|blend1?|usd[acz]?|stl|ply|abc|dae|3ds|3mf|max|m[ab]|ztl|vrm|uasset)',re.I)
    def unexplained(files,folder,made=MADE):
     """Meshes that are neither made here nor carry FILE.source.json with source, license (CC0), author and url."""
     bad=[]
     for f in files:
      if not MESH.fullmatch(f) or f in made:continue
      if f in SYNTHETIC_QA:
       try:
        extras=json.loads((folder/f).read_text(encoding='utf-8'))['asset']['extras']
        if extras.get('source','').startswith('Synthetic QA fixture') and extras.get('license')=='Original test fixture' and extras.get('training_approved') is False:continue
       except (OSError,ValueError,KeyError,TypeError):pass
      try:n=json.loads((folder/(f+'.source.json')).read_text(encoding='utf-8'));ok=isinstance(n,dict) and all(isinstance(n.get(k),str) and n[k].strip() for k in O['defaults']['set']['provenance_required']) and n['license'].upper().startswith('CC0') and n['url'].startswith('https://')
      except (OSError,ValueError):ok=False
      ok or bad.append(f)
     return bad
    class Ingestion(unittest.TestCase):
     def codes(s,ov=None,*a,**k):
      with s.assertRaises(R.SpecError) as c:full(*a,ov=ov,**k)
      s.said=str(c.exception);return [(e['code'],e['path'].removeprefix('overrides.')) for e in c.exception.errors]
     # ---- the data
     def test_every_profile_and_kind_has_one_set_of_fields(s):
      n=0;want={k for k in FI if '*' not in k}|{k.replace(M+'*',M+'SLOT') for k in FI if '*' in k}
      for g in PROF:
       for k,a in KIND.items():
        for more in({},dict(reality='toy'),dict(reality='stylized'),dict(hardware='mobile_astc',shipping=True)):
         x=dict(leaves(full(a,g,**more)));v={y:l['value'] for y,l in x.items()};holds(s,v,(g,a,more));n+=1;s.assertEqual({re.sub(r'(detail_maps\.slots\.)[^.]+',r'\1SLOT',y) for y in x if y.split('.')[0] in NEW},want)
         for y,l in x.items():
          if y.split('.')[0] in NEW:
           f=R.field(D,y)
           if 'fixed' not in f:s.assertIsNone(R.wrong(l['value'],f),(y,l))
           s.assertTrue(l['from'] in D['rule'] or l['from'].startswith(('assets:','request:')),(y,l))
      s.assertEqual(n,144)
     def test_every_field_and_rule_is_honest(s):
      s.assertTrue(all(f['check']=='headless' for f in FI.values()));no={'bake_px','margin_px','silhouette_iou_min','bounds_max_percent','metallic_slots'};s.assertEqual({I+k for k in O['defaults']['set']}|{I+k for k in no},{k for k in FI if k.startswith(I)})
      for k in no:s.assertIn(k,O['about'])
      for r in[O['defaults'],*O['rules']]:s.assertEqual(r['status'],'starting_point');s.assertGreater(len(r['source']),20)
      R_=[r for r in O['rules'] if r['id'].startswith('detail.')];s.assertEqual([r['id'][7:] for r in R_],FI[M+'*.micro_surface_class']['values'])
      for r in R_:
       s.assertEqual(set(r['set']),{'detail_normal_strength','detail_roughness_delta','layer'})
       for k,x in r['set'].items():s.assertIsNone(R.wrong(x,FI[M+'*.'+k]))
       s.assertLessEqual({a for a in r['archetypes'] if a},set(D['pick']['fabrication']['arch']));s.assertLessEqual(set(r.get('classes',[])),set(D['fields']['slots.*.class']['values']))
      P=S['properties'];s.assertEqual(set(S['required']),{'schema_version',*VAL})
      for k in VAL:
       f=FI[M+'*.'+k];s.assertEqual(P[k].get('enum'),f.get('values'));s.assertEqual((P[k].get('minimum'),P[k].get('maximum')),(f.get('min'),f.get('max')))
     # ---- numbers with another owner
     def test_numbers_are_followed_not_repeated(s):
      for px,m in((512,4),(1024,8),(2048,16)):v=values(ov={'geometry.texture_px':px});s.assertEqual((v[I+'bake_px'],v[I+'margin_px']),(px,m))
      x=full(ov={'geometry.uv_padding_ratio':.02,'geometry.lod_outline_min':[.9,.8,.7],'geometry.lod_bounds_max_percent':3})['ingestion'];s.assertEqual([x[k]['value'] for k in('margin_px','silhouette_iou_min','bounds_max_percent')],[41,.9,3]);s.assertEqual(x['margin_px']['from'],'request:overrides.geometry.uv_padding_ratio')
      s.assertEqual(values(ov={'geometry.texture_px':16})[I+'margin_px'],2);v=values(ov={I+'silhouette_iou_min':.99});s.assertEqual((v[I+'silhouette_iou_min'],v['geometry.lod_outline_min'][0]),(.99,.97))
      s.assertEqual([values(a)[I+'origin'] for a in KIND.values()],['center','center','ground_center','ground_center','bottom_corner','ground_center'])
     def test_metal_slots_come_from_the_slots(s):
      m=lambda *a,**k:values(*a,**k)[I+'metallic_slots'];s.assertEqual([m(a) for a in('panel','frag_grenade','tactical_truck','rifle')],[['hardware'],['fuse'],[],['barrel','receiver']]);s.assertEqual(m(reality='toy'),[]);s.assertEqual(m(slots=dict(body='painted',hardware=dict(metallic=1))),['hardware'])
      s.assertEqual(m(ov={I+'metallic_slots':[]}),[]);s.assertEqual(m(ov={I+'metallic_slots':['body','hardware']}),['body','hardware']);k=I+'metallic_slots'
      s.assertEqual(s.codes({k:['hardwear']}),[('value',k)]);s.assertIn('did you mean hardware',s.said);s.assertEqual(s.codes({k:['tires']},'tactical_truck'),[('conflict',k)]);s.assertIn('slots.tires.metallic to 1',s.said);s.assertEqual(s.codes({k:['a','a']}),[('type',k)])
     # ---- detail maps
     def test_class_comes_from_the_fabrication_or_there_is_none(s):
      for slot,cls,want in(('body','painted','automotive_paint_grain'),('cast_iron_body','painted','cast_iron_pitting'),('bolt','metal','machined_brushed_metal'),('grip','polymer','polymer_stipple'),('plank','wood','wood_grain'),('canvas','unknown','woven_fabric'),
       ('sheet_metal_part','metal',None),('stone','stone',None),('tires','tire',None),('glass','glass',None),('zorb','unknown',None)):
       d=one(slot,cls);s.assertEqual((d['micro_surface_class'],d['reason']),(want,None if want else 'no class fits'),slot)
      s.assertEqual(one('body','painted','grenade',kind='throwable')['micro_surface_class'],'cast_iron_pitting');s.assertEqual(one('body','painted','shield',kind='weapon')['reason'],'no class fits')
      s.assertEqual(one('body','painted',genre='stylized_rpg')['reason'],'smooth on purpose');s.assertEqual(one('body','painted',reality='toy')['reason'],'no class fits');s.assertIn('blended material',one('plank','wood',ov={'material_mode':'master_material_blend'})['reason'])
     def test_only_layers_too_fine_for_the_map(s):
      b=lambda px,m:R.plain(full('frag_grenade',ov={'geometry.texture_px':px},reference_brief=dict(dimensions_m=dict(height=m))))['detail_maps']['slots']['body'];s.assertEqual((b(1024,.1004)['micro_surface_class'],b(1024,.1004)['reason']),(None,'the baked texture can hold the grain layer'));s.assertEqual(b(512,.1004)['tile_size_meters'],.1)
      s.assertEqual([one(n,c)['tile_size_meters'] for n,c in(('body','painted'),('bolt','metal'),('grip','polymer'),('plank','wood'))],[.06,.02,.05,.2])
     def test_documents_for_extras(s):
      x=full();d=R.detail_documents(x);s.assertEqual(list(d),['body','hardware']);s.assertEqual(d,R.detail_documents(R.plain(x)));s.assertEqual(d['body'],dict(schema_version='1.0',micro_surface_class='automotive_paint_grain',tile_size_meters=.06,detail_normal_strength=.25,detail_roughness_delta=.03,layer='grain'));s.assertEqual(list(R.detail_documents(full('tactical_truck'))),['hull','trim']);s.assertEqual(R.detail_documents({}),{})
      for y in d.values():s.assertEqual(R.check_document(y,'detail_maps'),[])
     def test_schema_good_and_bad(s):
      g=R.detail_documents(full())['body'];c=lambda x:[e['code'] for e in R.check_document(x,'detail_maps')];s.assertEqual(c(g),[]);s.assertEqual(c(dict(g,slot='body')),[])
      for k in FI[M+'*.micro_surface_class']['values']:s.assertEqual(c(dict(g,micro_surface_class=k)),[])
      for k,v,w in(('micro_surface_class','chrome','value'),('micro_surface_class',None,'type'),('tile_size_meters',6,'range'),('tile_size_meters',0,'range'),('tile_size_meters','6 cm','type'),('tile_size_meters',True,'type'),('tile_size_meters',float('nan'),'type'),('detail_normal_strength',0,'range'),('detail_normal_strength',5,'range'),('detail_roughness_delta',-.1,'range'),('detail_roughness_delta',.9,'range'),('layer','dust','value'),('schema_version','2.0','value'),('schema_version',1.0,'type'),('slot','../x','value'),('tile_size_m',.06,'unknown_key'),('reason','x','unknown_key')):s.assertEqual(c(dict(g,**{k:v})),[w],(k,v))
      for k in S['required']:s.assertEqual(c({a:b for a,b in g.items() if a!=k}),['missing'],k)
      for x in([],None,'x',3):s.assertEqual(c(x),['type'])
     # ---- overrides
     def test_every_field_can_be_overridden(s):
      v=values('rifle')
      for k,f in FI.items():
       k=k.replace('*','receiver')
       if 'fixed' in f:s.assertEqual(s.codes({k:v[k]},'rifle'),[('fixed',k)]);continue
       t=f['type'];n=not v[k] if t=='bool' else next(x for x in f['values'] if x!=v[k]) if t=='enum' else v[k][:-1] if t=='list' else v[k]-1 if t=='int' else v[k]*.9;l=dict(leaves(full('rifle',ov={k:n})))[k];s.assertEqual((l['value'],l['source'],l['from']),(n,'explicit','request:overrides.'+k))
       if k!=M+'receiver.micro_surface_class':s.assertEqual([c[1] for c in s.codes({k:None},'rifle')],[k])
     def test_detail_overrides(s):
      B=M+'body.';v=values(ov={B+'micro_surface_class':None});s.assertEqual((v[B+'tile_size_meters'],v[B+'reason']),(None,'turned off by the request'));v=values(ov={B+'micro_surface_class':'woven_fabric'});s.assertEqual([v[B+k] for k in VAL],['woven_fabric',.06,.8,.08,'grain'])
      s.assertEqual(values(ov={B+'layer':'chip'})[B+'tile_size_meters'],.6);s.assertEqual(values(ov={I+'detail_tile_widths':50})[B+'tile_size_meters'],.03);s.assertEqual(values(ov={'slots.body.roughness_range':[.5,.54]})[B+'detail_roughness_delta'],.02)
      k=M+'glass.tile_size_meters';s.assertEqual(s.codes({k:.1},'tactical_truck'),[('conflict',k)]);s.assertIn('micro_surface_class',s.said);k=M+'glass.micro_surface_class';s.assertEqual(s.codes({k:'polymer_stipple'},'tactical_truck'),[('conflict',k)]);s.assertIn('no width for its grain layer',s.said);holds(s,values('tactical_truck',ov={k:'polymer_stipple',M+'glass.tile_size_meters':.1}))
      for k,x,c,w in((B+'tile_size_meters',6,'range','0.001 to 1'),(B+'micro_surface_class','polymer_stiple','value','polymer_stipple'),(B+'tile_size_m',.1,'unknown_path','tile_size_meters'),(M+'nose.layer','grain','unknown_path','no such field'),(B+'reason','x','fixed','cannot be set')):s.assertEqual(s.codes({k:x}),[(c,k)]);s.assertIn(w,s.said)
     def test_bake_and_intake_errors_help(s):
      r,c,o=I+'ray_distance_ratio',I+'cage_extrusion_ratio',I+'origin'
      s.assertEqual(s.codes({r:0}),[('range',r)]);s.assertIn('no limit',s.said);s.assertEqual(s.codes({r:.03,c:.03}),[('conflict',r)]);s.assertIn('such as 0.075',s.said);s.assertEqual(values(ov={c:.1})[r],.25);s.assertEqual(values(ov={r:.01})[c],.004)
      s.assertEqual(s.codes({o:'center'}),[('conflict',o)]);s.assertIn('environment.pivot',s.said);s.assertEqual(values(ov={o:'keep'},asset='rifle')[o],'keep');s.assertEqual(values(ov={o:'keep','environment.pivot':None})[o],'keep');s.assertEqual(values(ov={'environment.pivot':'bottom_corner'})[o],'bottom_corner')
      for k,x,w in((I+'formats',['glb','blend'],'run scripts'),(I+'formats',['gltf'],'pack it as glb'),(I+'formats',['step'],'use one of'),(I+'bake_px',512,'geometry.texture_px'),(I+'margin_px',2,'uv_padding_ratio'),(I+'third_party_in_repo',True,'Git ignores')):s.assertEqual([y[1] for y in s.codes({k:x})],[k]);s.assertIn(w,s.said)
     # ---- old output and random requests
     def test_old_requests_give_the_same_spec(s):
      """A copy of the data without this file must give the same spec, or the same errors, except for the two new blocks."""
      r=random.Random(23);W=sorted({x for o in D['onto'].values() for q in o.get('rules',[]) for m in q.get('match',[]) for x in m.split()}|{'zorb','oak'});n=0;t=0
      OV={'geometry.texture_px':[4096,16,1000],'geometry.uv_padding_ratio':[0,.1],'geometry.lod_outline_min':[[1,1,1]],'environment.pivot':['bottom_corner',None],'material_mode':['single_asset_orm','master_material_blend'],'reality_alignment.target':['toy'],'optimization.tier':['mobile_astc'],'reality_alignment.fabrication.breakup_min_texels':[1,64]}
      with tempfile.TemporaryDirectory() as d:
       for y in('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/y,pathlib.Path(d)/y)
       (pathlib.Path(d)/'ontologies/ingestion.json').unlink();old=R.load(d)
       for i in range(3000 if _DEEP_FUZZ else 120):
        q=dict(asset='_'.join(r.sample(W,r.choice([1,2,3]))))
        if r.random()<.75:q['genre']=r.choice(PROF[1:])
        if r.random()<.3:q['kind']=r.choice([*KIND])
        if r.random()<.3:q['reality']=r.choice(['real','toy','stylized'])
        if r.random()<.4:q['parts']=r.sample(W,2)
        if r.random()<.3:q['reference_brief']=dict(dimensions_m=dict(length=r.choice([.05,.4,3,20])))
        if r.random()<.5:k=r.choice([*OV]);q['overrides']={k:r.choice(OV[k])}
        try:a=R.resolve(q,old)
        except R.SpecError as e:
         with s.assertRaises(R.SpecError) as c:R.resolve(q)
         s.assertEqual(c.exception.errors,e.errors);continue
        b=R.resolve(q);s.assertEqual(a,{k:v for k,v in b.items() if k not in NEW},q);holds(s,{k:v['value'] for k,v in leaves(b)},q);n+=1
      s.assertGreater(n,(2000 if _DEEP_FUZZ else 57))
     def test_random_overrides_only_raise_spec_errors(s):
      r=random.Random(5);J=[None,True,-1,0,.5,1e308,10**30,'','x',[],[1,2],['a','a'],{}];K=[k.replace('*',t) for k,f in FI.items() if 'fixed' not in f for t in(('body','hardware') if '*' in k else ('',))]+['geometry.texture_px','environment.pivot'];good=bad=0
      def any_(f):
       if r.random()<.1:return r.choice(J)
       if f['type']=='bool':return r.random()<.5
       if f['type']=='enum':return r.choice(f['values'])
       if f['type']=='list':v=f.get('values',['body','hardware']);return r.sample(v,r.randint(0,len(v)))
       x=f['min']+(f['max']-f['min'])*r.random()**4;return 2**r.randint(4,13) if f.get('power_of_two') else int(x) if f['type']=='int' else round(x,5)
      for i in range(1200 if _DEEP_FUZZ else 100):
       q=dict(PANEL,overrides={k:any_(R.field(D,k)) for k in r.choices(K,k=r.randint(1,3))})
       if r.random()<.6:q['genre']=r.choice(PROF[1:])
       try:p=R.resolve(q)
       except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
       except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
       good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
      s.assertGreater(good,(300 if _DEEP_FUZZ else 10));s.assertGreater(bad,(200 if _DEEP_FUZZ else 10))
     # ---- the material library hands over the same documents
     def test_material_library_uses_the_same_documents(s):
      import material_library as L
      x=R.plain(full());d=R.detail_documents(x);fine='too fine: give it to a tiling detail texture';row=lambda t,l,w=fine:dict(slot=t,layer=l,width_m=.0006,texels=.1,why=w);rows=[row('body','grain'),row('body','chip'),row('hardware','grain','wider than half the model'),row('glass','grain')]
      a,b=L.handoff(rows,d);s.assertEqual(b,dict(body=d['body']));s.assertEqual([{k:v for k,v in y.items() if k!='detail_map'} for y in a],rows);s.assertEqual([('detail_map' in y) for y in a],[True,False,False,False]);s.assertEqual(L.handoff(rows,{}),(rows,{}))
      L.check(x);x['detail_maps']['slots']['body']['tile_size_meters']=6
      with s.assertRaisesRegex(L.LookError,'detail_maps.slots.body'):L.check(x)
      del x['detail_maps'];L.check(x)
     # ---- rights
     def test_notes_are_really_checked(s):
      with tempfile.TemporaryDirectory() as t:
       t=pathlib.Path(t);good=dict(source='a library',license='CC0-1.0',author='someone',url='https://example.org/x');f=['a/x.GLB','a/readme.md'];(t/'a').mkdir();s.assertEqual(unexplained(f,t),f[:1]);n=t/'a/x.GLB.source.json'
       for k,v in((None,0),('source',''),('author',None),('license','all rights reserved'),('url','x'),('url',KeyError)):
        y=dict(good)
        if v is KeyError:del y[k]
        elif k:y[k]=v
        n.write_text(json.dumps(y));s.assertEqual(unexplained(f,t),f[:bool(k)],(k,v))
       n.write_text('[]');s.assertEqual(unexplained(f,t),f[:1])
     @unittest.skipUnless(shutil.which('git') and (root/'.git').exists(),'SKIPPED (git or its folder not available)')
     def test_no_mesh_of_others_without_a_note(s):
      f=[x for x in subprocess.run(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=root,capture_output=True,text=True,check=True).stdout.split('\0') if x and (root/x).exists()]
      s.assertEqual(unexplained(f,root),[],'add FILE.source.json with source, license (CC0), author and url, or keep the file in lab/local_ingest; a mesh made by a script here belongs in MADE');s.assertEqual([x for x in f if x.startswith('lab/local_ingest/')],[])
      for x,script in MADE.items():
       s.assertIn(x,f)
       s.assertIn(pathlib.Path(x).stem,(root/script).read_text(encoding='utf-8'))
    return {'Ingestion': Ingestion}

for _cls_name, _cls_obj in _section_ingestion_ontology().items():
    _export = {'Ingestion': 'Ingestion'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_wave_a_ontologies():
    """Characters, environments and rendering: every request gets all fields, old blocks stay as they were, and each decision of this wave holds."""
    import json,pathlib,random,shutil,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
    import resolve_spec as R
    NEW=('characters','environments','rendering');BLOCK=('characters','environment','rendering');O={n:json.loads((root/f'harness/ontologies/{n}.json').read_text()) for n in NEW};D=R.load();FI={k:f for o in O.values() for k,f in o['fields'].items()}
    PROF=('tactical_fps','stylized_rpg','retro_ps1','toy_plastic','aaa_nanite');KIND=dict(weapon='rifle',throwable='frag_grenade',vehicle='tactical_truck',prop='crate',environment='temple_wall',character='soldier');S='material_mode';M='master_material_blend';ST='characters.face.standard';RQ='characters.face.shapes_required';BK='rendering.lightmap.baked';UV='geometry.uv_sets_required';PC='environment.piece';T='tactical_fps'
    def full(asset,genre=None,ov=None,**k):return R.resolve(dict(asset=asset,**k)|({'genre':genre} if genre else {})|({'overrides':ov} if ov else {}))
    flat=lambda *a,**k:R.plain(full(*a,**k))
    def leaves(x,at=''):
     for k,v in x.items():
      if at or k not in('request','warnings','schema_version'):
       if R.is_leaf(v):yield at+k,v
       else:yield from leaves(v,at+k+'.')
    def get(p,path):
     for k in path.split('.'):p=p[k]
     return p
    def other(f,v):
     """A valid value that differs from v when there is one."""
     t=f['type'];lo,hi=f.get('min'),f.get('max')
     if t=='bool':return not v
     if t=='enum':return next((x for x in f['values'] if x!=v),v)
     if t=='names':return dict(zip(f['keys'],reversed(f['values'][:len(f['keys'])])))
     if t=='list':return f['values'][:1] if 'values' in f else ['zz']
     return {'string':'Other','int':64 if f.get('power_of_two') else hi,'number':hi,'range':[lo,hi],'sizes':[.2,.3,.4]}[t]
    def words_of():
     w={x for o in D['onto'].values() for r in o.get('rules',[])+o.get('fallback',[]) for m in r.get('match',[]) for x in m.split()};return sorted(w|{'oak','zorb','stone'})
    class WaveA(unittest.TestCase):
     def codes(s,*a,**k):
      with s.assertRaises(R.SpecError) as c:full(*a,**k)
      s.said=str(c.exception);return [(e['code'],e['path']) for e in c.exception.errors]
     # ---- the data
     def test_every_profile_and_kind_and_one_shape(s):
      shape=None
      for g in(None,*PROF):
       for k,a in KIND.items():
        for real in('real','toy'):
         x=dict(leaves(full(a,g,reality=real)));mine={n for n in x if n.split('.')[0] in BLOCK};shape=shape or mine;s.assertEqual(mine,shape);s.assertEqual(mine,set(FI));s.assertEqual(x['kind']['value'],k)
         for n in mine:s.assertIsNone(R.wrong(x[n]['value'],FI[n]),(g,k,n,x[n]));s.assertEqual(x[n]['source'],'inferred');s.assertIn(x[n]['from'],D['rule'],n)
     def test_every_field_and_rule_is_honest(s):
      for o in O.values():
       for k,f in o['fields'].items():s.assertIn(f['check'],('headless','reviewer','handoff'),k)
       s.assertEqual({o['section']+'.'+k for k in o['defaults']['set']},set(o['fields']));s.assertEqual(set(o['by_profile']),set(PROF))
       for r in[o['defaults'],*o['by_profile'].values(),*o['rules']]:s.assertIn(r['status'],R.STATUS);s.assertGreater(len(r['source']),10);s.assertLessEqual({o['section']+'.'+k for k in r['set']},set(o['fields']))
      s.assertEqual({r['id']:r['status'] for o in O.values() for r in[*o['rules'],*o['by_profile'].values(),o['defaults']] if r['status']!='starting_point' for r in[dict(id=r.get('id','?'),status=r['status'])]},{'face.arkit':'documented','pivot.prop':'tested'})
     def test_numbers_owned_elsewhere_are_not_repeated(s):
      for k in FI:s.assertNotRegex(k,'padding|overdraw|vram|draw_call|prewarm|doorway|bend_|lod_')
     def test_face_names(s):
      a=flat('soldier',T)['characters']['face'];b=flat('soldier','stylized_rpg')['characters']['face'];n=a['shapes_required'];s.assertEqual((len(n),len(set(n)),n),(52,52,FI[RQ]['values']));s.assertEqual((a['standard'],b['standard'],len(b['shapes_required']),a['shapes_optional']),('arkit_52','simple_17',17,None))
      s.assertEqual({len([x for x in n if x.startswith(w)]) for w in('eye',)},{14});s.assertEqual([sum(x.startswith(w) for x in n) for w in('jaw','mouth','brow','cheek','nose','tongue')],[4,23,5,3,2,1]);s.assertEqual({x[:-4]+'Right' for x in n if x.endswith('Left')},{x for x in n if x.endswith('Right')})
      s.assertEqual(sorted(b['shapes_required']+b['shapes_optional']),sorted(n))
      for f in(a,b):
       s.assertEqual(len(f['visemes']),15);s.assertIsNone(f['visemes']['sil'])
       for k,v in f['visemes'].items():s.assertLessEqual(set(v or []),set(f['shapes_required']),k);s.assertTrue(v or k=='sil')
     # ---- faces, hair, cloth
     def test_who_gets_a_human_face(s):
      z=lambda *a,**k:(lambda c:(c['face']['standard'],c['cloth']['required']))(flat(*a,**k)['characters'])
      for a,w in dict(soldier=('arkit_52',False),caped_soldier=('arkit_52',True),robot=(None,False),caped_robot=(None,True),robot_cape=(None,True)).items():s.assertEqual(z(a,T),w,a)
      s.assertEqual(z('dragon',T,kind='character'),(None,False));s.assertEqual([z('soldier',g)[0] for g in(None,*PROF)],['simple_17','arkit_52','simple_17',None,None,'arkit_52'])
      for a,w in dict(hooded_cape=True,robe=True,robe_rack=False,cape_chest=False,crate=False).items():s.assertEqual(z(a,T),(None,w),a)
      for g in(None,*PROF):p=flat('soldier',g);s.assertLess(p['characters']['hair']['triangles_max'],p['geometry']['triangles_max']);s.assertLessEqual(set(p['characters']['hair']['alpha_modes']),set(p['geometry']['blend_modes_allowed']))
      s.assertEqual(flat('soldier',T,{'geometry.nanite':True,'geometry.blend_modes_allowed':['OPAQUE','MASK']})['characters']['hair']['alpha_modes'],['MASK'])
     def test_a_face_standard_and_its_names_agree(s):
      f=lambda *a:flat(*a)['characters']['face'];x=f('soldier','stylized_rpg',{ST:'arkit_52'});s.assertEqual(x,f('soldier',T));x=f('soldier',T,{ST:'simple_17'});s.assertEqual(x,f('soldier','stylized_rpg'));s.assertEqual(len(f('robot',T,{ST:'arkit_52'})['shapes_required']),52)
      p=flat('soldier',T,{ST:None})['characters'];s.assertEqual((p['face']['standard'],p['face']['shapes_required'],set(p['face']['visemes'].values()),p['eyes']['joints']),(None,None,{None},['eye_l','eye_r']))
      few=['jawOpen','eyeBlinkLeft'];s.assertEqual(s.codes('soldier',T,{RQ:few}),[('conflict','overrides.'+RQ)]);s.assertIn('all 52 names, not 2',s.said);s.assertIn('simple_17',s.said);s.assertIn(('conflict','overrides.'+RQ),s.codes('soldier',T,{ST:'arkit_52',RQ:few}));s.assertEqual(s.codes('soldier',T,{RQ:None}),[('conflict','overrides.'+RQ)]);s.assertIn('needs its list',s.said)
      x=f('soldier','stylized_rpg',{RQ:few});s.assertEqual((x['shapes_required'],x['visemes']['aa'],x['visemes']['PP']),(few,['jawOpen'],None))
      s.assertEqual(s.codes('soldier','stylized_rpg',{'characters.face.visemes.TH':['tongueOut']}),[('conflict','overrides.characters.face.visemes.TH')]);s.assertIn(('value','overrides.'+RQ),s.codes('soldier',T,{RQ:['jawopen']}))
     # ---- environments
     def test_pieces(s):
      z=lambda a,g=T,**k:(lambda e:(e['piece'],e['kit']['grid_m'],e['pivot']))(flat(a,g,**k)['environment']);E=dict(kind='environment')
      for a,w in dict(temple_wall=('kit_wall',2,'bottom_corner'),stone_floor=('kit_slab',4,'bottom_corner'),pillar=('kit_detail',.5,'bottom_corner'),terrain=('terrain',None,None),oak_tree=('foliage',None,'base_center'),breakable_crate=('destructible',None,'base_center'),crate_decal=('decal_sheet',None,None),crate=(None,None,'base_center'),temple=(None,None,None),cliff_wall=(None,None,None),tree_house=(None,None,None),tree_temple=(None,None,None),wall_lamp=(None,None,'base_center'),all_terrain_truck=(None,None,None),grass_knife=(None,None,None)).items():s.assertEqual(z(a),w,a)
      s.assertEqual(z('floor_tile',**E),('kit_slab',4,'bottom_corner'));s.assertEqual(z('roof',**E)[1],4);x=flat('breakable_crate',T)['environment']['destruction'];s.assertEqual((x['required'],x['interior_uv_required']),(True,True));s.assertIs(flat('crate',T)['environment']['destruction']['required'],False)
     def test_a_toy_environment_has_no_grid(s):
      z=lambda a,g,**k:(lambda e:(e['piece'],e['kit']['grid_m'],e['kit']['height_step_m'],e['pivot'],e['pivot_depth']))(flat(a,g,**k)['environment']);none=(None,)*5
      for x in(z('temple_wall',T,reality='toy'),z('temple_wall','toy_plastic'),z('toy_wall',T),z('stone_floor',None,reality='toy')):s.assertEqual(x,none)
      s.assertEqual(z('temple_wall','toy_plastic',reality='real')[:2],('kit_wall',2));s.assertEqual(z('toy_wall',T,reality='real')[:2],('kit_wall',2));s.assertEqual(z('temple_wall',T,reality='toy',ov={PC:'kit_wall'})[:2],('kit_wall',None));s.assertEqual(full('temple_wall',T,reality='toy')['environment']['kit']['grid_m']['from'],'ontology:environments#kit.toy')
     def test_a_named_piece_brings_its_numbers(s):
      a=flat('temple_wall',T,{PC:'kit_slab'})['environment'];s.assertEqual((a['kit']['grid_m'],a['kit']['height_step_m'],a['pivot_depth']),(4,None,'corner'));s.assertEqual(flat('zorb',T,{PC:'kit_wall'})['environment']['kit']['grid_m'],2)
      b=flat('breakable_crate',T,{PC:None})['environment'];s.assertEqual((b['piece'],b['pivot'],b['destruction']['required']),(None,'base_center',False));s.assertEqual(flat('temple_wall',T,{'environment.kit.grid_m':4})['environment']['kit']['grid_m'],4);s.assertEqual(s.codes('temple_wall',T,{'environment.kit.grid_m':3}),[('value','overrides.environment.kit.grid_m')])
      for v in FI[PC]['values']:s.assertEqual(flat('zorb',T,{PC:v})['environment']['piece'],v)
     # ---- vertex colors have one meaning
     def test_vertex_colors_have_one_meaning(s):
      p=full('oak_tree',T,kind='environment');s.assertEqual((p[S]['value'],p[S]['from'],p['geometry']['mask_channels_required']['value']),('single_asset_orm','ontology:environments#piece.foliage',False));s.assertEqual(flat('temple_wall',T,{PC:'foliage'})[S],'single_asset_orm');s.assertEqual(flat('oak_tree',T,kind='environment',reality='toy')[S],M)
      for a,k,w in(('oak_tree',{S:M},'wind'),('hooded_cape',{S:M},'cloth pins'),('oak_tree',{'geometry.mask_channels_required':True,'geometry.mask_source':'COLOR_0'},'wind'),('temple_wall',{'characters.cloth.required':True},'cloth pins')):s.assertEqual([c for c,_ in s.codes(a,T,k)],['conflict']);s.assertIn('geometry.mask_source (material masks) and ',s.said);s.assertIn(w,s.said)
      s.codes('oak_tree',T,{'characters.cloth.required':True});s.assertIn('wind_channels (wind) and characters.cloth.pin_channel',s.said);s.assertEqual(flat('oak_tree',T,{S:M,'geometry.mask_source':'texture'})[S],M);s.assertEqual(flat('oak_tree',T,{'geometry.mask_source':'texture'},kind='environment')[S],M)
     # ---- rendering
     def test_a_baked_lightmap_brings_its_uv_set(s):
      z=lambda *a,**k:(lambda p:(p['rendering']['lightmap']['baked'],p['geometry']['uv_sets_required'],p['geometry']['uv_sets_max']))(flat(*a,**k));two=['TEXCOORD_0','TEXCOORD_1']
      s.assertEqual(z('crate',T),(False,two[:1],2));s.assertEqual(z('crate',T,{BK:True}),(True,two,2));s.assertEqual(z('crate','retro_ps1',{BK:True}),(True,two,2));s.assertEqual(z('temple_wall',T),(True,two,2));s.assertEqual(z('temple_wall','aaa_nanite')[0],False)
      x=full('crate',T,{BK:True})['geometry']['uv_sets_required'];s.assertEqual((x['source'],x['from']),('inferred','request:overrides.'+BK));s.assertEqual(s.codes('crate',T,{BK:True,UV:two[:1]}),[('conflict','overrides.'+UV)]);s.assertEqual(z('temple_wall',T,{UV:two[:1]})[:2],(False,two[:1]));s.assertIn(('conflict','geometry.uv_sets_max'),s.codes('crate',T,{BK:True,'geometry.uv_sets_max':1}))
     def test_terrain_has_its_own_lightmap(s):
      for a,ov in(('terrain',None),('temple',{PC:'terrain'})):x=full(a,T,ov)['rendering']['lightmap']['baked'];s.assertEqual((x['value'],x['from']),(False,'ontology:rendering#baked.terrain'))
      s.assertIs(flat('terrain_wall',T)['rendering']['lightmap']['baked'],True);s.assertIs(flat('terrain',T,{BK:True})['rendering']['lightmap']['baked'],True)
     def test_scene_numbers_fit_together(s):
      for g in(None,*PROF):
       for a in KIND.values():r=flat(a,g)['rendering'];e=r['exposure'];s.assertLessEqual(e['ev100'][1]-e['ev100'][0],e['span_max_ev']);s.assertEqual(r['shadows']['splits'] is None,r['shadows']['cascades']==0);s.assertEqual(r['hlod']['kinds'] is None,r['hlod']['levels']==0)
      s.assertEqual(flat('soldier',T)['rendering']['exposure']['mode'],'fixed');c,k='rendering.shadows.cascades','rendering.shadows.splits';s.assertIsNone(flat('crate',T,{c:2})['rendering']['shadows']['splits']);s.assertEqual(s.codes('crate',T,{c:2,k:[.1,.2,.5]}),[('conflict','overrides.'+k)]);s.assertEqual(s.codes('crate',T,{k:[.5,.2,.1]}),[('conflict','overrides.'+k)]);s.assertIs(flat('temple_wall',T)['scene_lookdev']['graded'],False)
     # ---- overrides, old output, random requests
     def test_every_field_can_be_overridden(s):
      for k,f in FI.items():
       v=other(f,get(flat('crate',T),k));ov={k:v}|({S:'single_asset_orm'} if k==PC else {RQ:['eyeBlinkLeft']} if '.visemes.' in k else {ST:'simple_17'} if k==RQ else {});x=get(full('crate',T,ov),k);s.assertEqual((x['value'],x['source'],x['from']),(v,'explicit','request:overrides.'+k))
       if f.get('null') and k!=RQ:s.assertIsNone(get(flat('crate',T,{k:None}),k))
       else:k==RQ or s.assertEqual(s.codes('crate',T,{k:None}),[('type','overrides.'+k)])
     def test_old_blocks_stay_as_they_were(s):
      r=random.Random(5);W=words_of();J=[M,'single_asset_orm','COLOR_0','texture',True,False,None,1,['TEXCOORD_0'],['TEXCOORD_0','TEXCOORD_1']];OV=[S,UV,'geometry.mask_source','geometry.mask_channels_required','geometry.uv_sets_max','geometry.nanite'];same=moved=0
      with tempfile.TemporaryDirectory() as d:
       for y in('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/y,pathlib.Path(d)/y)
       for n in NEW:(pathlib.Path(d)/f'ontologies/{n}.json').unlink()
       old=R.load(d)
       for i in range(3500 if _DEEP_FUZZ else 140):
        q=dict(asset='_'.join(r.sample(W,r.choice([1,2,2,3]))))
        if r.random()<.75:q['genre']=r.choice(PROF)
        if r.random()<.4:q['kind']=r.choice([*KIND,'environment'])
        if r.random()<.3:q['reality']=r.choice(['real','toy','stylized'])
        if r.random()<.3:q['overrides']={r.choice(OV):r.choice(J)}
        try:a=R.resolve(q,old)
        except R.SpecError as e:
         with s.assertRaises(R.SpecError) as c:R.resolve(q)
         s.assertEqual(c.exception.errors,e.errors);continue
        try:b=R.resolve(q)
        except R.SpecError as e:s.assertIn('overrides',q);s.assertTrue(all('COLOR_0' in x['message'] for x in e.errors),q);moved+=1;continue
        leafy=b['environment']['piece']['value']=='foliage';[b.pop(k) for k in BLOCK];[x.pop(k,None) for x in(a,b) for k in('ingestion','detail_maps')] # ingestion.origin follows environment.pivot, which the old data lacks
        if a==b:same+=1
        else:moved+=1;s.assertTrue(leafy and b['kind']['value']=='environment' and (a[S]['value'],b[S]['value'])==(M,'single_asset_orm'),q)
      s.assertGreater(same,(2000 if _DEEP_FUZZ else 57));s.assertLess(moved,60)
     def test_random_requests_only_raise_spec_errors(s):
      r=random.Random(7);W=words_of();J=[None,True,False,-1,0,.5,2,4,1e308,float('nan'),'','x','toy','arkit_52','simple_17','foliage','kit_wall','terrain','COLOR_0','MASK',[],[1,2],[.1,.2,.5],['jawOpen'],['a','a'],{},{'capsule':'UCP_','sphere':'USP_'}];K=[*FI]+[ST,RQ,PC,BK,UV,S,'characters.cloth.required']*4;good=bad=0
      for i in range(3500 if _DEEP_FUZZ else 140):
       q=dict(asset='_'.join(r.sample(W,2)),overrides={k:other(FI[k],None) if k in FI and r.random()<.75 else r.choice(J) for k in r.choices(K,k=r.randint(1,2))})
       if r.random()<.7:q['genre']=r.choice(PROF)
       if r.random()<.5:q['kind']=r.choice([*KIND])
       if r.random()<.3:q['reality']='toy'
       try:p=R.plain(R.resolve(q))
       except R.SpecError as e:bad+=1;s.assertTrue(e.errors);continue
       except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
       good+=1;f=p['characters']['face'];s.assertTrue(f['standard']!='arkit_52' or len(f['shapes_required'])==52);s.assertTrue(f['standard'] is None or f['shapes_required'])
       s.assertTrue(all(set(v or [])<=set(f['shapes_required'] or []) for v in f['visemes'].values()));s.assertTrue(not p['rendering']['lightmap']['baked'] or 'TEXCOORD_1' in p['geometry']['uv_sets_required'],q);s.assertLessEqual((p['geometry']['mask_channels_required'] and p['geometry']['mask_source']=='COLOR_0')+(p['environment']['piece']=='foliage')+p['characters']['cloth']['required'],1,q)
      s.assertGreater(good,(700 if _DEEP_FUZZ else 20));s.assertGreater(bad,(700 if _DEEP_FUZZ else 20))
    return {'WaveA': WaveA}

for _cls_name, _cls_obj in _section_wave_a_ontologies().items():
    _export = {'WaveA': 'WaveA'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_wave_bc_ontologies():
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
       for i in range(2500 if _DEEP_FUZZ else 100):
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
      s.assertGreater(n,(1600 if _DEEP_FUZZ else 45))
     def test_random_requests_only_raise_spec_errors(s):
      r=random.Random(7);J=[None,True,False,-1,0,.5,2,1e308,float('nan'),10**30,'','x','(','[a',[],[1,2],[2,1],['idle'],['a','a'],{},'(a+)+'];K=[*FI]+['gameplay.doorway_nav_min_m','ui.safe_margin_fraction']*4;good=bad=0
      def any_(f):
       if r.random()<.2 or f['type'] in('string','bool','enum','list'):return r.choice(J+f.get('values',[]))
       lo,hi=f['min'],f['max'];g=lambda:round(lo+(hi-lo)*r.random()**6,4);return int(g()) if f['type']=='int' else g() if f['type']=='number' else sorted([g(),g()])
      for i in range(3000 if _DEEP_FUZZ else 120):
       q=dict(asset=r.choice([*KIND.values()]),overrides={k:any_(D['fields'][k]) for k in r.choices(K,k=r.randint(1,3))})
       if r.random()<.8:q['genre']=r.choice(PROF)
       try:p=R.resolve(q)
       except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
       except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
       good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
      s.assertGreater(good,(500 if _DEEP_FUZZ else 14));s.assertGreater(bad,(500 if _DEEP_FUZZ else 14))
    return {'WaveBC': WaveBC}

for _cls_name, _cls_obj in _section_wave_bc_ontologies().items():
    _export = {'WaveBC': 'WaveBC'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_wave_df_ontologies():
    """Hardware budgets and reference intake: every request gets the same fields, old output stays as it was, contradictions are explained, and the manifest schema is checked."""
    import json,pathlib,random,shutil,subprocess,sys,tempfile,unittest
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'tools'))
    import resolve_spec as R
    NEW={'optimization':'optimization','reference_intake':'reference'};O={n:json.loads((root/f'harness/ontologies/{n}.json').read_text()) for n in NEW};D=R.load();FI={k:f for o in O.values() for k,f in o['fields'].items()}
    T='tactical_fps';PROF=(None,T,'stylized_rpg','retro_ps1','toy_plastic','aaa_nanite');KIND=dict(weapon='rifle',throwable='frag_grenade',vehicle='tactical_truck',prop='crate',environment='temple_wall',character='soldier')
    MID,HIGH,HAND,MOB='mid_range_pc_8_10gb','high_end_pc_16gb','handheld_60fps','mobile_astc';TIERS=(HAND,MID,HIGH,MOB);P='optimization.';Q='reference.'
    def full(asset='crate',genre=T,ov=None,**k):return R.resolve(dict(asset=asset,**k)|({'genre':genre} if genre else {})|({'overrides':ov} if ov else {}))
    def leaves(x,at=''):
     for k,v in x.items():
      if at or k not in('request','warnings','schema_version'):
       if R.is_leaf(v):yield at+k,v
       else:yield from leaves(v,at+k+'.')
    def values(*a,**k):return {k:v['value'] for k,v in leaves(full(*a,**k))}
    def one_set(px):
     n=0
     while px:n+=((px+3)//4)**2*16;px//=2
     return 3*n/2**20
    def holds(s,v,q=None):
     """What every resolved spec keeps, whatever was asked."""
     E=s.assertLessEqual;ms=1000/v[P+'fps_target'];s.assertAlmostEqual(v[P+'frame_ms'],ms,3)
     for k in('cpu_game_ms','cpu_render_ms','gpu_ms'):E(v[P+k],ms+.002,q)
     E(sum(x for k,x in v.items() if k.startswith(P+'gpu_passes_ms.')),v[P+'gpu_ms']+1e-5,q)
     E(v[P+'vram_pool_mb'],v[P+'card_memory_mb'] or 1e9,q);E(v[P+'texture_pool_mb'],v[P+'vram_pool_mb'],q);E(v[P+'asset_texture_mb_max'],v[P+'texture_pool_mb'],q);E(v[P+'stream_over_s']*v['audio.sample_rate_hz']*4/2**20,v[P+'decompressed_audio_mb_max']+1e-6,q)
     mob=v[P+'tier']==MOB;s.assertTrue(all((f[:2]!='BC')==mob for f in v[P+'formats_allowed']),q);s.assertIn(v[P+'normal_format'],v[P+'formats_allowed'])
     if v[P+'transfer_formats']:s.assertIn(v[P+'transcode_format'],v[P+'formats_allowed'])
     E(v[Q+'core_views_min'],v[Q+'core_views_max'],q);E(len(v[Q+'core_angles_wanted']),v[Q+'core_views_max'],q)
    def other(f,v):
     t=f['type']
     if t=='bool':return not v
     if t=='enum':return next(x for x in f['values'] if x!=v)
     if t=='list':return (v or f['values'])[:-1]
     if f.get('power_of_two'):return v//2
     return (v or 2)-1 if t=='int' else (v or 1)*.99
    def manifest():
     h='0123456789abcdef';v=lambda p,a,**k:dict(path=p,angle=a,variant=None,origin='photo',source=None,px=[1600,1200],sharpness=.2,hash=h)|k
     return dict(schema_version='1.0',asset_id='truck',variant=None,source_mode='user_override',orthographic_blueprints=dict(dimensions_m=dict(length=5.2),dimensions_from='declared',views=[dict(view='side',path='plans/side view.png',crop=[0,0,800,400],meters_per_px=.0065)]),
      core_views=[v('front.jpg','front'),v('_curated/walk_7.png','side',origin='video_frame',source=dict(path='walk.mp4',time_s=7.25))],detail_bank=[v(f'w{i}.jpg','unknown',parts=['wheel'],materials=[],why='extra') for i in range(30)],
      planned_views=[dict(angle='back',query='truck back')],ambiguity_lookups=[dict(part='hinge',query='rear hinge',answer='open',path=None,url=None,license=None)],provenance_notes=['made by hand'])
    class WaveDF(unittest.TestCase):
     def codes(s,ov=None,*a,**k):
      with s.assertRaises(R.SpecError) as c:full(*a,ov=ov,**k)
      s.said=str(c.exception);return [(e['code'],e['path'].removeprefix('overrides.')) for e in c.exception.errors]
     # ---- the data
     def test_every_profile_kind_and_tier_has_one_set_of_fields(s):
      n=0
      for g in PROF:
       for k,a in KIND.items():
        for t in(None,*TIERS):
         for ship in(False,True):
          x=dict(leaves(full(a,g,hardware=t,shipping=ship)));s.assertEqual({y for y in x if y.split('.')[0] in NEW.values()},set(FI));v={y:l['value'] for y,l in x.items()};holds(s,v,(g,a,t));n+=1
          s.assertEqual((x['kind']['value'],v[P+'tier'],v[P+'shipping'],x[P+'tier']['source']),(k,t or MID,ship,'explicit' if t else 'inferred'));s.assertLessEqual(v['geometry.texture_px'],v[P+'texture_px_max']);s.assertLessEqual(one_set(v['geometry.texture_px']),v[P+'asset_texture_mb_max'])
          for y,f in FI.items():
           if 'fixed' not in f:s.assertIsNone(R.wrong(x[y]['value'],f),(y,x[y]))
           if x[y]['source']=='inferred':s.assertIn(x[y]['from'],D['rule'],y)
      s.assertEqual(n,360)
     def test_every_field_and_rule_is_honest(s):
      for o in O.values():
       s.assertEqual({o['section']+'.'+k for k in o['defaults']['set']},set(o['fields']))
       for f in o['fields'].values():s.assertEqual(f['check'],'headless')
       for r in[o['defaults'],*o['rules']]:s.assertEqual(r['status'],'starting_point');s.assertGreater(len(r['source']),10);s.assertLessEqual({o['section']+'.'+k for k in r['set']},set(o['fields']))
      s.assertEqual(sorted(tuple(r['tiers']+r['kinds']) for r in O['optimization']['rules'] if 'kinds' in r),sorted((t,k) for t in TIERS for k in KIND))
     def test_agreed_values(s):
      got={t:[values('truck_x',hardware=t,kind='vehicle')[P+k] for k in('fps_target','vram_pool_mb','texture_pool_mb','draw_calls_max','asset_texture_mb_max')] for t in TIERS}
      s.assertEqual(got,{HAND:[60,3000,1500,2000,24],MID:[60,6000,3500,4000,48],HIGH:[120,11000,7000,6000,96],MOB:[60,1200,600,500,12]})
      s.assertEqual([values(a)[P+'asset_texture_mb_max'] for a in KIND.values()],[24,12,48,6,24,64]);s.assertEqual([values(a)[Q+'core_views_min'] for a in KIND.values()],[3,3,3,2,2,3]);s.assertEqual(values()[Q+'core_angles_wanted'],['front','three_quarter'])
      s.assertFalse([k for k in FI if 'overdraw' in k or 'dimensions' in k or k.endswith('triangles_max')])
     # ---- the two request keys
     def test_request_keys(s):
      s.assertEqual(full(hardware=None)['optimization'],full()['optimization']);x=full(hardware=MOB,shipping=True)['optimization'];s.assertEqual((x['tier']['from'],x['shipping']['from'],x['draw_calls_max']['from']),('request:hardware','request:shipping','ontology:optimization#tier.mobile_astc'))
      s.assertEqual(values(hardware=HIGH)|{},values(ov={P+'tier':HIGH}));s.assertEqual(s.codes(hardware='mobile'),[('value','hardware')]);s.assertIn('mobile_astc',s.said);s.assertEqual(s.codes(shipping='yes'),[('type','shipping')]);s.assertEqual(s.codes(shipping=None),[('type','shipping')]);s.assertEqual(s.codes(hardware=[MID]),[('value','hardware')])
      s.assertEqual(s.codes({P+'tier':MOB},hardware=MID),[('conflict',P+'tier')]);s.assertEqual(values(ov={P+'tier':MID},hardware=MID)[P+'tier'],MID)
     def test_texture_size_follows_only_when_asked(s):
      s.assertEqual([values(**k)['geometry.texture_px'] for k in({},dict(hardware=MID),dict(shipping=True),dict(hardware=MOB))],[2048,1024,1024,512]);x=full(hardware=MOB);s.assertIn('texture_lowered',[w['code'] for w in x['warnings']]);s.assertEqual(x['geometry']['texture_px']['from'],'request:hardware')
      s.assertEqual(s.codes({'geometry.texture_px':4096},hardware=MID),[('conflict','geometry.texture_px')]);s.assertEqual(values(ov={'geometry.texture_px':4096})['geometry.texture_px'],4096);s.assertIn('texture_memory',[w['code'] for w in full(ov={'geometry.texture_px':2048},hardware=MID)['warnings']])
     # ---- numbers that must agree
     def test_contradictions_are_explained(s):
      for ov,at,word in(({P+'texture_pool_mb':6500},P+'texture_pool_mb','raise optimization.vram_pool_mb'),({P+'vram_pool_mb':9000},P+'vram_pool_mb','8192 MB'),({P+'asset_texture_mb_max':4000},P+'asset_texture_mb_max','whole texture pool'),({P+'gpu_ms':17},P+'gpu_ms','one frame at 60'),({P+'fps_target':120,P+'cpu_game_ms':9},P+'cpu_game_ms','8.333 ms'),
       ({P+'gpu_passes_ms.base':15},P+'gpu_passes_ms.base','leave no room'),({P+'gpu_ms':5,P+'gpu_passes_ms.base':3,P+'gpu_passes_ms.post':3},P+'gpu_passes_ms.base','add up to 6 ms'),({P+'formats_allowed':['BC5','BC7','ASTC_4x4']},P+'formats_allowed','cannot read ASTC_4x4'),({P+'normal_format':'ASTC_4x4'},P+'normal_format','use BC5'),({P+'transcode_format':'ASTC_4x4'},P+'transcode_format','use BC7'),
       ({P+'formats_allowed':['BC7']},P+'formats_allowed','normal maps become BC5'),({P+'formats_allowed':['BC5','BC1']},P+'formats_allowed','transfer_formats to null'),({P+'stream_over_s':600,P+'decompressed_audio_mb_max':64},P+'stream_over_s','stream sooner'),({'geometry.triangles_max':900000,P+'triangles_in_view_max':500000},'geometry.triangles_max','in view'),
       ({Q+'core_views_max':1,Q+'core_views_min':2},Q+'core_views_min','more than'),({Q+'core_views_max':2,Q+'core_angles_wanted':['front','back','top']},Q+'core_angles_wanted','3 angles do not fit')):
       s.assertIn(('conflict',at),s.codes(ov),ov);s.assertIn(word,s.said)
      s.assertEqual(s.codes({P+'formats_allowed':['BC7','BC5']},hardware=MOB,shipping=True),[('conflict',P+'formats_allowed')]);s.assertIn('mobile_astc cannot read BC7, BC5',s.said)
      for f,w in(('UASTC','transfer format'),('ETC1S','transfer format'),('RGBA8','not compressed'),('BC2','use one of')):s.assertEqual(s.codes({P+'formats_allowed':['BC7','BC5',f]}),[('value',P+'formats_allowed')]);s.assertIn(w,s.said)
      for k,v,c in((P+'frame_ms',10,'fixed'),(P+'card_memory_mb',10,'fixed'),(Q+'folder','refs','fixed'),(Q+'core_views_max',5,'range'),(Q+'ambiguity_lookups_max',4,'range'),(P+'texture_px_max',1000,'range'),(P+'gpu_passes_ms',{},'unknown_path'),(P+'gpu_passes_ms.fog',1,'unknown_path')):s.assertEqual(s.codes({k:v}),[(c,k)])
     def test_what_nobody_asked_for_follows(s):
      v=values(ov={P+'fps_target':30});s.assertEqual([v[P+k] for k in('frame_ms','cpu_game_ms','gpu_ms','gpu_passes_ms.base')],[33.333,20,28,9]);holds(s,v)
      v=values(ov={P+'gpu_ms':7});s.assertEqual(v[P+'gpu_passes_ms.base'],2.25);holds(s,v);v=values(ov={P+'gpu_passes_ms.base':8});s.assertEqual((v[P+'gpu_passes_ms.base'],v[P+'gpu_ms']),(8,14));holds(s,v)
      v=values(ov={P+'vram_pool_mb':1000});s.assertEqual(v[P+'texture_pool_mb'],500);holds(s,v);v=values(ov={P+'texture_pool_mb':8},asset='soldier');s.assertEqual(v[P+'asset_texture_mb_max'],8)
      holds(s,values(ov={P+'vram_pool_mb':16},asset='soldier'));holds(s,values(ov={P+'decompressed_audio_mb_max':1}));v=values('rifle',ov={Q+'core_views_max':2});s.assertEqual((v[Q+'core_views_min'],v[Q+'core_angles_wanted']),(2,['front','side']))
      s.assertEqual(values(ov={P+'transfer_formats':None,P+'formats_allowed':['BC5','BC1']})[P+'transfer_formats'],None)
     def test_every_field_can_be_overridden(s):
      v=values();more={P+'tier':{},P+'normal_format':dict(hardware=MOB),P+'transcode_format':dict(hardware=MOB)}
      for k,f in FI.items():
       if 'fixed' in f:s.assertEqual(s.codes({k:v[k]}),[('fixed',k)]);continue
       n=other(f,v[k]);x=dict(leaves(full(ov={k:n},**more.get(k,{}))))[k];s.assertEqual((x['value'],x['source'],x['from']),(n,'explicit','request:overrides.'+k))
       if f.get('null'):s.assertIsNone(values(ov={k:None})[k])
       else:s.assertEqual(s.codes({k:None}),[('type',k)])
     # ---- old output and random requests
     def test_old_requests_give_the_same_spec(s):
      """A copy of the data without this wave's two files must give the same spec, or the same errors."""
      r=random.Random(11);W=sorted({x for o in D['onto'].values() for q in o.get('rules',[]) for m in q.get('match',[]) for x in m.split()}|{'zorb','oak'});n=0
      OV={'geometry.texture_px':[4096,8192,512,1000],'geometry.triangles_max':[9000000,10],'audio.sample_rate_hz':[96000,1],'geometry.nanite':[True],'material_mode':['single_asset_orm'],'reality_alignment.target':['toy'],'netcode.tick_hz':[20,999],'gameplay.doorway_nav_min_m':[[.5,2],[1]]}
      with tempfile.TemporaryDirectory() as d:
       for y in('profiles','ontologies','schemas'):shutil.copytree(root/'harness'/y,pathlib.Path(d)/y)
       for f in NEW:(pathlib.Path(d)/f'ontologies/{f}.json').unlink()
       old=R.load(d)
       for i in range(3000 if _DEEP_FUZZ else 120):
        q=dict(asset='_'.join(r.sample(W,r.choice([1,2,3]))),actions=r.sample(['idle','slash','zap'],1),sounds=r.sample(['engine_loop','blip'],1))
        if r.random()<.75:q['genre']=r.choice(PROF[1:])
        if r.random()<.3:q['kind']=r.choice([*KIND])
        if r.random()<.3:q['reality']=r.choice(['real','toy','stylized'])
        if r.random()<.5:k=r.choice([*OV]);q['overrides']={k:r.choice(OV[k])}
        try:a=R.resolve(q,old)
        except R.SpecError as e:
         with s.assertRaises(R.SpecError) as c:R.resolve(q)
         s.assertEqual(c.exception.errors,e.errors);continue
        b=R.resolve(q);s.assertEqual(a,{k:v for k,v in b.items() if k not in NEW.values()},q);n+=1
      s.assertGreater(n,(2000 if _DEEP_FUZZ else 57))
     def test_random_requests_only_raise_spec_errors(s):
      r=random.Random(7);J=[None,True,-1,0,.5,1e308,float('nan'),10**30,'','x',[],[1,2],['a','a'],{}];K=[k for k,f in FI.items() if 'fixed' not in f]+['geometry.texture_px','geometry.triangles_max'];good=bad=0
      def any_(f):
       if r.random()<.1:return r.choice(J)
       if f['type']=='bool':return r.random()<.5
       if f['type']=='enum':return r.choice(f['values'])
       if f['type']=='list':return r.sample(f['values'],r.randint(1,len(f['values'])))
       lo,hi=f['min'],f['max'];x=lo+(hi-lo)*r.random()**4;return 2**r.randint(4,13) if f.get('power_of_two') else int(x) if f['type']=='int' else round(x,3)
      for i in range(2500 if _DEEP_FUZZ else 100):
       q=dict(asset=r.choice([*KIND.values()]),overrides={k:any_(D['fields'][k]) for k in r.choices(K,k=r.randint(1,3))})
       for k,x in(('genre',PROF[1:]),('hardware',[None,*TIERS]),('shipping',[True,False])):
        if r.random()<.6:q[k]=r.choice(x)
       try:p=R.resolve(q)
       except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
       except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
       good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
      s.assertGreater(good,(400 if _DEEP_FUZZ else 11));s.assertGreater(bad,(400 if _DEEP_FUZZ else 11))
     # ---- the manifest and its folder
     def test_manifest_schema(s):
      s.assertEqual(R.check_document(manifest()),[]);m=manifest();del m['planned_views'];m['orthographic_blueprints']=None;m['core_views']=[];s.assertEqual(R.check_document(m),[])
      def broken(at,v):
       m=manifest();*a,z=at;x=m
       for k in a:x=x[k]
       if v is KeyError:del x[z]
       else:x[z]=v
       return R.check_document(m)
      one=manifest()['core_views'][0]
      for at,v,code in((['core_views'],[one]*5,'range'),(['ambiguity_lookups'],manifest()['ambiguity_lookups']*4,'range'),(['core_views',0,'path'],'/home/secretname/a.jpg','value'),(['core_views',0,'path'],'a/../b.jpg','value'),(['core_views',0,'path'],'C:\\secretname\\a.jpg','value'),(['core_views',0,'angle'],'behind','value'),(['core_views',0,'angle'],None,'type'),(['core_views',0,'px'],[1.5,2],'type'),(['core_views',0,'px'],[1],'range'),(['core_views',0,'px'],[True,2],'type'),
       (['core_views',0,'hash'],'0123456789ABCDEF','value'),(['core_views',0,'sharpness'],float('nan'),'type'),(['core_views',0,'sharpness'],KeyError,'missing'),(['detail_bank',2,'why'],'secretname','value'),(['asset_id'],'../x','value'),(['source_mode'],'web','value'),(['schema_version'],'2.0','value'),(['ambiguity_lookups',0,'url'],'http://a.b/c','value'),(['orthographic_blueprints','dimensions_m'],{},'missing'),(['orthographic_blueprints','dimensions_m','length'],0,'range'),
       (['orthographic_blueprints','views',0,'crop'],[1,2,3],'range'),(['extra'],1,'unknown_key'),(['variant'],KeyError,'missing')):
       e=broken(at,v);s.assertEqual([x['code'] for x in e],[code],(at,v,e));s.assertNotIn('secretname',str(e))
      for x in(None,[],'x',3):s.assertEqual(R.check_document(x)[0]['code'],'type')
     def test_schema_keywords_that_would_be_skipped_are_refused(s):
      def bad(x):
       E=[];R.readable(x,'x',lambda a,m:E.append(m));return bool(E)
      s.assertFalse(bad(R.schema('reference_manifest')));s.assertFalse(bad(dict(type=['integer','null'],minimum=1)))
      for x in(dict(type='string',format='uri'),dict(type=['string','number']),dict(type=['null']),dict(type='null'),dict(enum=['a']),dict(type='object',properties={}),dict(type='array'),dict(type='string',pattern='(')):s.assertTrue(bad(x),x)
     @unittest.skipUnless(shutil.which('git') and (root/'.git').exists(),'SKIPPED (git or its folder not available)')
     def test_reference_folder_is_ignored_by_git(s):
      ask=lambda *p:subprocess.run(['git','check-ignore','--no-index',*p],cwd=root,capture_output=True,text=True).stdout.split()
      f=values()[Q+'folder'];P_=[f+'/truck/front.jpg',f+'/truck/_curated/a.png','lab/local_ingest/scan.glb'];s.assertEqual(ask(*P_),P_);s.assertEqual(ask('lab/previews/x.png','tools/resolve_spec.py'),[])
      s.assertEqual(subprocess.run(['git','ls-files','lab/local_ingest'],cwd=root,capture_output=True,text=True).stdout,'')
    return {'WaveDF': WaveDF}

for _cls_name, _cls_obj in _section_wave_df_ontologies().items():
    _export = {'WaveDF': 'WaveDF'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
