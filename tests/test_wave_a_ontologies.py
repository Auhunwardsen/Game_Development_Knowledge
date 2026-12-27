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
   for i in range(3500):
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
  s.assertGreater(same,2000);s.assertLess(moved,60)
 def test_random_requests_only_raise_spec_errors(s):
  r=random.Random(7);W=words_of();J=[None,True,False,-1,0,.5,2,4,1e308,float('nan'),'','x','toy','arkit_52','simple_17','foliage','kit_wall','terrain','COLOR_0','MASK',[],[1,2],[.1,.2,.5],['jawOpen'],['a','a'],{},{'capsule':'UCP_','sphere':'USP_'}];K=[*FI]+[ST,RQ,PC,BK,UV,S,'characters.cloth.required']*4;good=bad=0
  for i in range(3500):
   q=dict(asset='_'.join(r.sample(W,2)),overrides={k:other(FI[k],None) if k in FI and r.random()<.75 else r.choice(J) for k in r.choices(K,k=r.randint(1,2))})
   if r.random()<.7:q['genre']=r.choice(PROF)
   if r.random()<.5:q['kind']=r.choice([*KIND])
   if r.random()<.3:q['reality']='toy'
   try:p=R.plain(R.resolve(q))
   except R.SpecError as e:bad+=1;s.assertTrue(e.errors);continue
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   good+=1;f=p['characters']['face'];s.assertTrue(f['standard']!='arkit_52' or len(f['shapes_required'])==52);s.assertTrue(f['standard'] is None or f['shapes_required'])
   s.assertTrue(all(set(v or [])<=set(f['shapes_required'] or []) for v in f['visemes'].values()));s.assertTrue(not p['rendering']['lightmap']['baked'] or 'TEXCOORD_1' in p['geometry']['uv_sets_required'],q);s.assertLessEqual((p['geometry']['mask_channels_required'] and p['geometry']['mask_source']=='COLOR_0')+(p['environment']['piece']=='foliage')+p['characters']['cloth']['required'],1,q)
  s.assertGreater(good,700);s.assertGreater(bad,700)
if __name__=='__main__':unittest.main()
