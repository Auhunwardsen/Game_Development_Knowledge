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
   for i in range(3000):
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
  s.assertGreater(n,2000)
 def test_random_requests_only_raise_spec_errors(s):
  r=random.Random(7);J=[None,True,-1,0,.5,1e308,float('nan'),10**30,'','x',[],[1,2],['a','a'],{}];K=[k for k,f in FI.items() if 'fixed' not in f]+['geometry.texture_px','geometry.triangles_max'];good=bad=0
  def any_(f):
   if r.random()<.1:return r.choice(J)
   if f['type']=='bool':return r.random()<.5
   if f['type']=='enum':return r.choice(f['values'])
   if f['type']=='list':return r.sample(f['values'],r.randint(1,len(f['values'])))
   lo,hi=f['min'],f['max'];x=lo+(hi-lo)*r.random()**4;return 2**r.randint(4,13) if f.get('power_of_two') else int(x) if f['type']=='int' else round(x,3)
  for i in range(2500):
   q=dict(asset=r.choice([*KIND.values()]),overrides={k:any_(D['fields'][k]) for k in r.choices(K,k=r.randint(1,3))})
   for k,x in(('genre',PROF[1:]),('hardware',[None,*TIERS]),('shipping',[True,False])):
    if r.random()<.6:q[k]=r.choice(x)
   try:p=R.resolve(q)
   except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
  s.assertGreater(good,400);s.assertGreater(bad,400)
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
if __name__=='__main__':unittest.main()
