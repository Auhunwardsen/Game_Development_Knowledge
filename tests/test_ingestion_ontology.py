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
MESH=re.compile(r'.*\.(glb|gltf|fbx|obj|blend1?|usd[acz]?|stl|ply|abc|dae|3ds|3mf|max|m[ab]|ztl|vrm|uasset)',re.I)
def unexplained(files,folder,made=MADE):
 """Meshes that are neither made here nor carry FILE.source.json with source, license (CC0), author and url."""
 bad=[]
 for f in files:
  if not MESH.fullmatch(f) or f in made:continue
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
   for i in range(3000):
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
  s.assertGreater(n,2000)
 def test_random_overrides_only_raise_spec_errors(s):
  r=random.Random(5);J=[None,True,-1,0,.5,1e308,10**30,'','x',[],[1,2],['a','a'],{}];K=[k.replace('*',t) for k,f in FI.items() if 'fixed' not in f for t in(('body','hardware') if '*' in k else ('',))]+['geometry.texture_px','environment.pivot'];good=bad=0
  def any_(f):
   if r.random()<.1:return r.choice(J)
   if f['type']=='bool':return r.random()<.5
   if f['type']=='enum':return r.choice(f['values'])
   if f['type']=='list':v=f.get('values',['body','hardware']);return r.sample(v,r.randint(0,len(v)))
   x=f['min']+(f['max']-f['min'])*r.random()**4;return 2**r.randint(4,13) if f.get('power_of_two') else int(x) if f['type']=='int' else round(x,5)
  for i in range(1200):
   q=dict(PANEL,overrides={k:any_(R.field(D,k)) for k in r.choices(K,k=r.randint(1,3))})
   if r.random()<.6:q['genre']=r.choice(PROF[1:])
   try:p=R.resolve(q)
   except R.SpecError as e:bad+=1;s.assertTrue(all(x['message'] and x['path'] for x in e.errors));continue
   except Exception as e:raise AssertionError(f'{type(e).__name__} {e}: {q!r}') from e
   good+=1;holds(s,{k:v['value'] for k,v in leaves(p)},q)
  s.assertGreater(good,300);s.assertGreater(bad,200)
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
if __name__=='__main__':unittest.main()
