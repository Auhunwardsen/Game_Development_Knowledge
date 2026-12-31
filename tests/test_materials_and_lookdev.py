"""PBR lookdev grading, reference curating and packs, 2D/UI atlases and fonts, Unity hand-off and scene budgets.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_grade_lookdev():
    """Look-dev grader: good files, every twin, and files broken by hand in other ways."""
    import json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
    import grade_lookdev as G,make_lookdev as M
    write=M.write
    class Lookdev(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def file(s,k,seed=1,F=None,change=None):
      """One synthetic file; change(nodes, materials, pictures) may spoil it before it is written."""
      b=M.briefs(seed)[k];p=s.d/'x.glb'
      def w(path,nodes,mats,pics=()):
       pics=[(n,a.copy()) for n,a in pics]
       if change:change(nodes,mats,pics)
       write(path,nodes,mats,pics)
      with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,73]),F)
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(4):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.ORM)|set(G.MASTER))
     def test_maps_broken_by_hand(s):
      slot=lambda i:np.s_[i*48:(i+1)*48] # 192 px, four slots
      def stripes(N,m,P):P[1][1][:,::2,1]=140;P[1][1][:,1::2,1]=175
      C=dict(
       black_normal_map=(lambda N,m,P:P[2][1].fill(0),'normal_has_detail'),
       orm_used_as_normal_map=(lambda N,m,P:[x.update(normalTexture=dict(index=1)) for x in m],'normal_has_detail'),
       normal_scale_zero=(lambda N,m,P:[x['normalTexture'].update(scale=0) for x in m],'normal_has_detail'),
       chess_board_color=(lambda N,m,P:P[0][1].__setitem__(slot(0),np.where((np.indices((48,192)).sum(0)//4%2)[...,None],5,250)),'albedo_range'),
       one_pixel_stripes=(stripes,'roughness_not_noise'),
       black_vertex_color=(lambda N,m,P:[p.update(COLOR_0=np.full((len(p['POSITION']),3),.02)) for p in N[0][1]],'albedo_range'),
       maps_moved_by_an_offset=(lambda N,m,P:[x['pbrMetallicRoughness']['metallicRoughnessTexture'].update(extensions=dict(KHR_texture_transform=dict(offset=[0,.25]))) for x in m],'metal_on_or_off'),
       turned_texture=(lambda N,m,P:[x['pbrMetallicRoughness']['metallicRoughnessTexture'].update(extensions=dict(KHR_texture_transform=dict(rotation=.5))) for x in m],'roughness_level'),
       unlit=(lambda N,m,P:m[0].update(extensions=dict(KHR_materials_unlit={})),'slots_and_maps'),
       extra_material=(lambda N,m,P:(m.append(dict(name='M_Left_Over')),N[1][1][0].update(material=len(m)-1)),'slots_and_maps'),
       two_with_one_name=(lambda N,m,P:m[1].update(name=m[0]['name']),'slots_and_maps'),
       no_uv=(lambda N,m,P:N[0][1][0].pop('TEXCOORD_0'),'uv_sets'),
       only_the_far_level=(lambda N,m,P:N.pop(0),'slots_and_maps'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('lookdev_orm',2,None,f)),k)
     def test_master_files_broken_by_hand(s):
      def turned(N,m,P):
       for p in N[0][1]:u=p['TEXCOORD_0'];p['TEXCOORD_1']=np.c_[u[:,1]*-.3+2,u[:,0]*.3]
      C=dict(turned_copy=(turned,'uv_sets'),one_block_without=(lambda N,m,P:N[0][1][-1].pop('TEXCOORD_1'),'uv_sets'),collapsed=(lambda N,m,P:[p['TEXCOORD_1'].fill(.5) for p in N[0][1]],'uv_sets'),five_sets=(lambda N,m,P:[p.update({f'TEXCOORD_{i}':p['TEXCOORD_1'] for i in (2,3,4)}) for p in N[0][1]],'uv_sets'),one_mask=(lambda N,m,P:[p['COLOR_0'].__setitem__(np.s_[:,1:],1) for p in N[0][1]],'mask_channels'),volume=(lambda N,m,P:m[0].update(extensions=dict(KHR_materials_volume={})),'blend_modes'))
      for k,(f,c) in C.items():s.assertEqual(s.bad(*s.file('lookdev_master',3,None,f)),[c],k)
     def test_opaque_and_masked_walls_pass(s):
      for a in ('OPAQUE','MASK'):s.assertEqual(s.bad(*s.file('lookdev_master',1,None,lambda N,m,P:m[0].update(alphaMode=a))),[],a)
     def test_limits_come_from_the_spec(s):
      p,b=s.file('lookdev_orm');b['slots']['body']['roughness_std_min']=.2;s.assertEqual(s.bad(p,b),['roughness_varies']);b=M.briefs(1)['lookdev_orm'];b['slots']['body']['albedo_srgb']=[200,240];s.assertEqual(s.bad(p,b),['albedo_range']);b['slots']={};s.assertIn('slots_and_maps',s.bad(p,b));s.assertIn('metal_on_or_off',s.bad(p,b))
     def test_tagged_and_plain_specs_agree(s):
      p,b=s.file('lookdev_orm');tag=lambda x:{k:tag(v) if isinstance(v,dict) else {'value':v,'source':'inferred','from':'fallback:x'} for k,v in x.items()};s.assertEqual(G.grade(p,b),G.grade(p,tag(b)));s.assertEqual(G.plain(tag(b)),b)
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('lookdev_orm');p.write_bytes(p.read_bytes()[:3000]);r=G.grade(p,b);s.assertEqual([c[0] for c in r],G.ORM);s.assertFalse(any(c[3] for c in r))
     def test_golden_files_with_one_material_are_refused(s):
      b=M.briefs(1)['lookdev_orm'];s.assertIn('slots_and_maps',s.bad(root/'exams/golden/fps_slice/SK_FragGrenade.glb',b))
     def test_grader_shares_no_code_with_the_baker(s):s.assertNotRegex((root/'exams/grade_lookdev.py').read_text(),r'(import|from) (material_library|make_lookdev|contact_sheet|bpy)')
    return {'Lookdev': Lookdev}

for _cls_name, _cls_obj in _section_grade_lookdev().items():
    _export = {'Lookdev': 'Lookdev'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_reference_pack():
    """Reference pack grader: good packs, every twin, packs broken by hand in other ways, specs with holes, and that Git holds no reference media."""
    import io,json,pathlib,subprocess,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_reference_pack as G,make_reference_pack as M
    class Pack(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def pack(s,k,seed=1,F=None,change=None,brief=None):
      """One pack; change(manifest, folder) may spoil it."""
      b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}';M.MAKE[k](p,b,np.random.default_rng([seed,137]),F)
      if brief:brief(b)
      if change:f=p/'reference_manifest.json';J=json.loads(f.read_text());change(J,p);f.write_text(json.dumps(J))
      return p,b
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
     def test_good_packs_pass_and_each_twin_fails_its_check(s):
      for seed in range(3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.pack(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.pack(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS));s.assertEqual(set(G.GRADE),set(M.MAKE))
     def test_packs_broken_by_hand(s):
      def write(J,p,i,x):n=J['core_views'][i]['path'];(p/n).write_bytes(x);J['core_views'][i]={**J['core_views'][i],**{k:v for k,v in M.entry(n,x).items() if k in('px','sharpness','hash')}}
      pic=lambda p,J,i:Image.open(p/J['core_views'][i]['path']).convert('RGB');noise=lambda n:Image.fromarray(np.uint8(np.kron(np.random.default_rng(1).random((n//8,n//8,1)),np.ones((8,8,3)))*255))
      def brighter(J,p):write(J,p,1,M.raw(pic(p,J,0).point(lambda v:min(255,int(v*1.1+12))),'jpg',70))
      def gif(J,p):b=io.BytesIO();noise(520).save(b,'GIF');(p/J['core_views'][0]['path']).write_bytes(b.getvalue())
      def moving(J,p):b=io.BytesIO();noise(520).save(b,'WEBP',save_all=True,append_images=[noise(520).rotate(90)],lossless=True);(p/J['core_views'][0]['path']).write_bytes(b.getvalue())
      def link(J,p):
       q=s.d/f'outside{s.i}.png';q.write_bytes(M.raw(noise(520)))
       try:(p/'link.png').symlink_to(q)
       except OSError as e:
        if getattr(e,'winerror',None)==1314:s.skipTest('Windows symlink privilege unavailable')
        raise
       J['core_views'][0]['path']='link.png'
      up=lambda k,i,**v:lambda J,p:J[k][i].update(v);bp=lambda i,**v:lambda J,p:J['orthographic_blueprints']['views'][i].update(v)
      C=dict(brighter_copy=('refs_prop',brighter,'core_not_duplicates'),flat_gray=('refs_prop',lambda J,p:write(J,p,0,M.raw(Image.new('RGB',(600,600),(90,90,90)))),'core_quality'),gif_named_png=('refs_prop',gif,'no_raw_video'),animated=('refs_prop',moving,'no_raw_video'),link_to_outside=('refs_prop',link,'clean_paths'),cut_off_file=('refs_prop',lambda J,p:(p/J['core_views'][0]['path']).write_bytes(b'\x89PNG\r\n\x1a\n'),'core_quality'),
       hash_of_another_picture=('refs_prop',lambda J,p:J['core_views'][0].update(hash=J['core_views'][1]['hash']),'core_quality'),sharpness_not_a_number=('refs_prop',up('core_views',0,sharpness=float('nan')),'core_quality'),file_deleted=('refs_prop',lambda J,p:(p/J['core_views'][0]['path']).unlink(),'clean_paths'),no_core_views=('refs_prop',lambda J,p:J.update(core_views=[]),'core_view_count'),key_unknown=('refs_prop',lambda J,p:J.update(frames=[]),'manifest_schema'),listed_twice=('refs_hybrid',lambda J,p:J['detail_bank'].append({**J['detail_bank'][0],**J['core_views'][0]}),'clean_paths'),
       crop_outside=('refs_full',bp(0,crop=[0,0,9000,50]),'blueprints_used'),scale_in_centimeters=('refs_full',lambda J,p:[v.update(meters_per_px=v['meters_per_px']*100) for v in J['orthographic_blueprints']['views']],'blueprints_used'),height_only_wrong=('refs_full',lambda J,p:J['orthographic_blueprints']['dimensions_m'].update(height=J['orthographic_blueprints']['dimensions_m']['height']*1.1),'blueprints_used'),sizes_dropped=('refs_full',lambda J,p:J['orthographic_blueprints'].update(dimensions_m=None),'blueprints_used'),new_drawing_not_used=('refs_full',lambda J,p:(p/'truck_blueprint_back.png').write_bytes(M.raw(noise(80))),'blueprints_used'),
       variant_of_the_pack_differs=('refs_full',lambda J,p:J.update(variant='winter'),'one_variant'),planned_though_there=('refs_hybrid',lambda J,p:J['planned_views'].append(dict(angle='front',query='front')),'core_angles'),plan_without_angle=('refs_planned',lambda J,p:J['planned_views'][0].update(angle='unknown'),'core_angles'),picture_ignored_by_a_plan=('refs_planned',lambda J,p:(p/'mine.jpg').write_bytes(b'x'),'core_view_count'),link_with_a_token=('refs_planned',lambda J,p:J.update(ambiguity_lookups=[dict(part='lid',query='lid',answer='lookup',path=None,url='https://example.org/a?key=1',license='CC0')]),'lookups_within_budget'),
       bank_answer_shows_another_part=('refs_hybrid',lambda J,p:J['ambiguity_lookups'][0].update(part='rear axle'),'lookups_within_budget'),web_picture_without_note=('refs_hybrid',up('core_views',0,origin='lookup'),'lookups_within_budget'),second_as_text=('refs_video',lambda J,p:J['core_views'][0]['source'].update(time_s='3'),'no_raw_video'),windows_path=('refs_prop',up('core_views',0,path='C:\\pictures\\a.png'),'clean_paths'))
      for n,(k,f,c) in C.items():
       with s.subTest(fault=n):s.assertIn(c,s.bad(*s.pack(k,2,None,f)),n)
     def test_bad_paths_are_not_repeated(s):
      for F in('absolute_path','private_path_in_a_note'):
       for seed in range(4):t=str(G.grade(*s.pack('refs_hybrid',seed,F)));s.assertNotIn('someone',t);s.assertNotIn('/mnt',t)
     def test_what_must_still_pass(s):
      def web(J,p):n=J['core_views'][0]['path'];J['core_views'][0]['origin']='lookup';J['provenance_notes'].append(f'{n}: https://example.org/truck, license CC BY 4.0')
      s.assertEqual(s.bad(*s.pack('refs_hybrid',2,None,web)),[])
      s.assertEqual(s.bad(*s.pack('refs_prop',2,None,lambda J,p:J['provenance_notes'].append('see https://example.org/a and photos/front.png, 3/4 view'))),[])
      def renamed(J,p):q=p/'truck blueprint (1).png';v=J['orthographic_blueprints']['views'][0];q.write_bytes((p/v['path']).read_bytes());(p/v['path']).unlink();(p/'_curated').mkdir();(p/'_curated/truck_blueprint.png').write_bytes(q.read_bytes());v['path']='_curated/truck_blueprint.png'
      s.assertEqual(s.bad(*s.pack('refs_full',2,None,renamed)),[])
     def test_a_mirrored_copy_is_caught_but_the_other_side_passes(s):
      for seed in range(3):
       P=M.Pool(M.briefs(seed)['refs_prop']);L={a:G.look(M.raw(i)) for a,i in P.im.items()};s.assertIsNone(G.twins(L['left'],L['right'],6,.03));s.assertEqual(G.twins(L['left'],G.look(M.raw(P.im['left'].transpose(Image.Transpose.FLIP_LEFT_RIGHT),'jpg',60)),6,.03),'mirrored copy')
     def test_blur_lowers_sharpness_steadily(s):
      for seed in range(4):
       P=M.Pool(M.briefs(seed)['refs_prop'])
       for im in P.im.values():V=[G.look(M.raw(M.blur(im,k) if k else im))['sharp'] for k in(0,.0008,.0015,.003,.006)];s.assertTrue(all(a>b for a,b in zip(V,V[1:])),V);s.assertGreater(V[0],.02);s.assertLess(V[3],.02)
     def test_specs_with_holes_and_broken_manifests(s):
      p,b=s.pack('refs_prop',2)
      for spec in({},{**b,'reference':{}},{**b,'reference':{**b['reference'],'sharpness_min':None}},{**b,'reference':{**b['reference'],'image_px_min':'512'}}):s.assertIn('core_quality',s.bad(p,spec))
      for text in('','[]','{"core_views":[],"core_views":[]}','{"core_views":[1,2]}','{"core_views":{}}','{}'):(p/'reference_manifest.json').write_text(text);s.assertIn('core_view_count',s.bad(p,b));s.assertIn('manifest_schema',s.bad(p,b))
      s.assertEqual(len(s.bad(s.d/'nowhere',b)),len(G.CHECKS));s.assertNotIn(str(s.d),str(G.grade(s.d/'nowhere',b)))
     def test_git_holds_no_reference_media(s):
      s.assertIn(G.tracked_media(root),([],None));r=s.d/'repo';(r/'lab/local_ingest/refs/a').mkdir(parents=True);(r/'packs').mkdir();git=lambda *a:subprocess.run(['git','-C',str(r),*a],check=True,capture_output=True);git('init')
      for n in('lab/local_ingest/refs/a/x.png','packs/reference_manifest.json','packs/b.jpg','other.png'):(r/n).write_bytes(b'x')
      s.assertEqual(G.tracked_media(r),[]);git('add','-f','.');s.assertEqual(G.tracked_media(r),['lab/local_ingest/refs/a/x.png','packs/b.jpg'])
      if 'lab/local_ingest/' in (root/'.gitignore').read_text().split():git('rm','-r','--cached','-q','.');(r/'.gitignore').write_text((root/'.gitignore').read_text());git('add','.');s.assertNotIn('lab/local_ingest/refs/a/x.png',G.tracked_media(r))
    return {'Pack': Pack}

for _cls_name, _cls_obj in _section_reference_pack().items():
    _export = {'Pack': 'Pack'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_curate_references():
    """Reference curator: a whole mixed folder, an empty folder with a mock provider, a video through FFmpeg, tags, sizes, refusals, and agreement with the grader's own measuring. No network."""
    import contextlib,hashlib,io,json,pathlib,socket,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import curate_references as K,grade_reference_pack as G,make_reference_pack as M,resolve_spec as RS
    SIZE=dict(length=6.1,width=2.4,height=2.6)
    class Web:
     """Mock provider that records what it was asked."""
     def __init__(s,answer=None):s.asked=[];s.answer=answer
     def plan(s,asset,angles,variant=None):s.asked.append(tuple(angles));return K.Planner().plan(asset,angles,variant)
     def find(s,part,asset):s.asked.append(part);return s.answer
    class Curate(unittest.TestCase):
     @classmethod
     def setUpClass(c):c.P=M.Pool(M.briefs(3)['refs_full'])
     def setUp(s):
      s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)/'refs';s.d.mkdir()
      def no(*a,**k):raise AssertionError('network')
      p=mock.patch.object(socket,'socket',no);p.start();s.addCleanup(p.stop)
     def put(s,name,data=None,angle='front'):p=s.d/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data if data is not None else M.raw(s.P.im[angle],pathlib.Path(name).suffix[1:]));return p
     def tag(s,**t):(s.d/'tags.json').write_text(json.dumps(t))
     def run_(s,asset='tactical_truck',provider=None,args=(),brief=None):
      """(exit code, manifest or None, printed text)"""
      if brief is not None:f=s.d.parent/'brief.json';f.write_text(json.dumps(brief));args=(*args,'--brief',str(f))
      o=io.StringIO();m=s.d/'reference_manifest.json';m.unlink(missing_ok=True)
      with contextlib.redirect_stdout(o),contextlib.redirect_stderr(o):rc=K.main([asset,'--input-dir',str(s.d),*args],provider)
      return rc,json.loads(m.read_text()) if m.exists() else None,o.getvalue()
     def fails(s,asset='tactical truck',**q):return [(c[0],c[1]) for c in G.grade(s.d,RS.resolve({'asset':asset,**q})) if not c[3]]
     def drawings(s):
      D=M.Pool(M.briefs(3)['refs_full']);z=M.briefs(3)['refs_full']['draw']['size']
      for v,(x,*_) in D.plan.items():s.put(f"plans/truck_blueprint_{v}_{z['length']}x{z['width']}x{z['height']}m.png",x)
      return z
     def test_twenty_pictures_and_blueprints_become_a_pack(s):
      z=s.drawings()
      for a in M.TURN:s.put(f'truck_{a}.png',angle=a)
      for i,(n,x,part,a,_) in enumerate(s.P.bank[:12]):s.put(pathlib.Path(n).name,x)
      s.put('truck_front_again.jpg',M.raw(s.P.im['front'],'jpg',45));s.put('IMG (7).png',M.raw(M.blur(s.P.im['back'],.005)));s.put('notes.txt',b'hello');before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in s.d.rglob('*') if p.is_file()}
      part=s.P.bank[0][2];rc,J,t=s.run_(args=('--part',part,'--part','rear hinge'));s.assertEqual((rc,J['source_mode']),(0,'user_override'),t);s.assertEqual(['left' if v['angle']=='right' else v['angle'] for v in J['core_views']],['front','left','back','three_quarter']);why={b['path']:b['why'] for b in J['detail_bank']}
      s.assertEqual(len(why),15);s.assertEqual(why['truck_front_again.jpg'],'duplicate');s.assertEqual([w for p,w in why.items() if 'IMG_7' in p],['too_soft']);s.assertEqual([w for p,w in why.items() if p in('truck_right.png','truck_left.png')],['extra']);s.assertTrue(all(b['parts'] for b in J['detail_bank'] if '_detail_' in b['path']))
      B=J['orthographic_blueprints'];s.assertEqual((B['dimensions_m'],B['dimensions_from'],{v['view'] for v in B['views']}),(z,'file_name',{'front','side','top'}));s.assertTrue(all(v['meters_per_px'] and v['crop'][:2]==[40,30] for v in B['views']));s.assertEqual([l['answer'] for l in J['ambiguity_lookups']],['detail_bank','open'])
      s.assertEqual(s.fails(reference_brief=dict(dimensions_m=z)),[]);s.assertEqual({p:hashlib.sha256(p.read_bytes()).hexdigest() for p in before},before);one=(s.d/'reference_manifest.json').read_bytes();s.run_(args=('--part',part,'--part','rear hinge'));s.assertEqual((s.d/'reference_manifest.json').read_bytes(),one);s.assertNotIn(str(s.d),one.decode())
     def test_an_empty_folder_becomes_a_plan(s):
      w=Web(dict(url='https://example.org/hinge',license='CC BY 4.0'));rc,J,t=s.run_(provider=w,args=('--part','rear hinge'));s.assertEqual((rc,J['source_mode'],J['core_views']),(0,'autonomous_lookup',[]),t);s.assertEqual(w.asked,[('front','side','back','three_quarter'),'rear hinge']);s.assertEqual([p['angle'] for p in J['planned_views']],list(w.asked[0]));s.assertEqual(J['ambiguity_lookups'][0]['answer'],'lookup');s.assertEqual(s.fails(),[])
      for a in(dict(url='https://example.org/hinge'),dict(url='https://example.org/hinge',license=' ')):rc,J,t=s.run_(provider=Web(a),args=('--part','rear hinge'));s.assertEqual((rc,J['ambiguity_lookups'][0]['answer']),(0,'open'));s.assertEqual(s.fails(),[])
      rc,J,t=s.run_(provider=Web(dict(url='http://user@example.org/x',license='CC0')),args=('--part','lid'));s.assertEqual((rc,J),(2,None));s.assertNotIn('user@',t)
      rc,J,t=s.run_(args=[x for p in('a','b','c','d') for x in('--part',p)]);s.assertEqual((rc,J),(2,None))
     def test_the_missing_angle_is_planned_and_too_few_is_said(s):
      for a in('front','left','three_quarter'):s.put(f'{a}.jpg',angle=a)
      rc,J,t=s.run_();s.assertEqual((rc,J['source_mode'],[p['angle'] for p in J['planned_views']]),(0,'hybrid',['back']));s.assertEqual(s.fails(),[])
      (s.d/'left.jpg').unlink();rc,J,t=s.run_();s.assertEqual(rc,1);s.assertIn('MISSING 2 of at least 3',t);s.assertEqual([c for c,_ in s.fails()],['core_view_count'])
     def test_untagged_pictures_stay_unknown_until_tagged(s):
      for i,a in enumerate(M.TURN):s.put(f'IMG_{i}.png',angle=a)
      rc,J,t=s.run_();s.assertEqual({v['angle'] for v in J['core_views']},{'unknown'});s.assertEqual(len(J['planned_views']),4);s.assertEqual(s.fails(),[])
      s.tag(files={f'IMG_{i}.png':dict(angle=a) for i,a in enumerate(M.TURN)});rc,J,t=s.run_();s.assertEqual((rc,J['planned_views'],J['source_mode']),(0,[],'user_override'));s.assertEqual(s.fails(),[])
      for bad in(dict(files={'IMG_0.png':dict(angle='north')}),dict(angles={}),dict(files={'IMG_0.png':dict(parts='wheel')}),dict(dimensions_m=dict(length='6'))):s.tag(**bad);s.assertEqual(s.run_()[:2],(2,None),bad)
      s.tag(files={'gone.png':dict(angle='front')});s.assertEqual(s.run_()[0],1)
     def test_one_variant(s):
      for a in M.TURN:s.put(f'truck_variant_desert_{a}.png',angle=a)
      s.put('truck_variant_winter_back.png',M.raw(s.P.fr[0]));rc,J,t=s.run_();s.assertEqual((J['variant'],{v['variant'] for v in J['core_views']}),('desert',{'desert'}));s.assertEqual(s.fails(),[]);s.tag(variant='winter');rc,J,t=s.run_();s.assertEqual((rc,len(J['core_views']),J['variant']),(1,1,'winter'))
     def test_names(s):
      own={'truck'};k={*K.PARTS}
      for n,want in {'truck_front.jpg':('front',[]),'truck_rear.jpg':('back',[]),'truck-left-side.png':('left',[]),'side.png':('side',[]),'truck_front_left.jpg':('three_quarter',[]),'truck_3-4.jpg':('three_quarter',[]),'three quarter view.png':('three_quarter',[]),'truck_left_wheel_detail.jpg':('left',['wheel']),'front/IMG_2024.jpg':('front',[]),'IMG_1234.jpg':('unknown',[]),'backpack.jpg':('unknown',[]),'front_back.jpg':('unknown',[]),'truck_wheel.jpg':('unknown',['wheel'])}.items():
       t=K.read_name(n,own,k);s.assertEqual((t['angle'],t['parts']),want,n)
      s.assertEqual(K.read_name('truck_mk2_steel_side.png',own,k)['variant'],'mk2');s.assertEqual(K.read_name('truck_mk2_steel_side.png',own,k)['materials'],['steel'])
      for n,want in {'truck_6.1x2.4x2.6m.png':(6.1,2.4,2.6),'crate 120x80x60cm.png':(1.2,.8,.6),'a_6100x2400x2600mm.png':(6.1,2.4,2.6),'truck_1920x1080.png':None,'truck_6x2x3.png':None,'photo_10x10x10miles.png':None}.items():z=K.size_in(n);s.assertEqual(tuple(z.values()) if z else None,want,n)
     def test_sizes_that_disagree_are_refused(s):
      z=s.drawings();rc,J,t=s.run_(brief=dict(asset='tactical truck',reference_brief=dict(dimensions_m={**z,'length':z['length']*1.1})));s.assertEqual((rc,J),(2,None));s.assertIn('sizes disagree',t);s.tag(dimensions_m={k:v*100 for k,v in z.items()});s.assertEqual(s.run_()[0],2);s.tag(dimensions_m=z);s.assertEqual(s.run_()[1]['orthographic_blueprints']['dimensions_from'],'declared')
     def test_a_sheet_needs_boxes_and_a_scale_needs_two_sides(s):
      x,c,_=s.P.plan['side'];y,e,_=s.P.plan['front'];a,b=(Image.open(io.BytesIO(q)) for q in(x,y));m=Image.new('L',(a.width+b.width,max(a.height,b.height)),255);m.paste(a,(0,0));m.paste(b,(a.width,0));s.put('truck_blueprint.png',M.raw(m));rc,J,t=s.run_();s.assertEqual(rc,1);s.assertIn('which view',t);s.assertIn('blueprints_used',[c for c,_ in s.fails()])
      z=M.briefs(3)['refs_full']['draw']['size'];s.tag(dimensions_m=z,files={'truck_blueprint.png':dict(views=dict(side=[0,0,*a.size],front=[a.width,0,*b.size]))});rc,J,t=s.run_();V={v['view']:v for v in J['orthographic_blueprints']['views']};s.assertAlmostEqual(V['side']['meters_per_px'],z['length']/c[2],delta=.02*z['length']/c[2]);s.assertEqual(Image.open(io.BytesIO((s.d/'_curated/truck_blueprint_crop_front.png').read_bytes())).size,b.size);s.assertNotIn('blueprints_used',[c for c,_ in s.fails(reference_brief=dict(dimensions_m=z))])
      s.tag(dimensions_m={**z,'height':z['height']*1.5},files={'truck_blueprint.png':dict(views=dict(side=[0,0,*a.size]))});s.assertIsNone(s.run_()[1]['orthographic_blueprints']['views'][0]['meters_per_px'])
     def test_weapons_outside_only(s):
      for p in('trigger group','bolt carrier','internal mechanism','receiver blueprint','cutaway','firing-pin','how to build it','CNC file','parts drawing'):rc,J,t=s.run_('sci_fi_rifle',args=('--part',p));s.assertEqual((rc,J),(2,None),p);s.assertIn('refused',t)
      s.assertEqual(s.run_('rifle_blueprint')[0],2);s.assertEqual(s.run_('homemade_grenade')[0],2);rc,J,t=s.run_('sci_fi_rifle',args=('--part','grip','--part','muzzle'));s.assertEqual(rc,0,t);s.assertEqual(s.fails('sci fi rifle'),[])
      class Bad(Web):
       def plan(s,asset,angles,variant=None):return [dict(angle=a,query='rifle parts diagram') for a in angles]
      s.assertEqual(s.run_('sci_fi_rifle',Bad())[0],2);s.assertEqual(s.run_(args=('--part','interior joint'))[0],0)
      for a in M.TURN:s.put(f'rifle_{a}.png',angle=a)
      s.put('rifle_blueprint_side.png',s.P.plan['side'][0]);s.put('rifle_blueprint_internal_trigger_group.png',s.P.plan['top'][0]);s.put('rifle_cutaway.png',angle='left');rc,J,t=s.run_('sci_fi_rifle');s.assertEqual((rc,len(J['orthographic_blueprints']['views'])),(0,1),t);s.assertNotIn('cutaway',json.dumps(J['core_views']+J['detail_bank']));s.assertEqual(s.fails('sci fi rifle'),[])
      for w in('internal','inside','mechanism','cutaway','cross section','exploded','disassembly','parts drawing','build plan','blueprint','schematic','how to','machining','receiver','bolt carrier','trigger group','firing pin','sear','fuze','detonator','primer','tolerance','cnc','step file'):s.assertTrue(G.INSIDE.search(w) and K.INNER.search(w),w)
     def test_measures_like_the_grader(s):
      """Two separate programs, one definition: same numbers, same verdict on copies and on other views."""
      I=[*s.P.im.values(),*s.P.fr];Q=[*I,M.blur(I[0],.004),I[1].resize((400,400),Image.LANCZOS),I[2].point(lambda v:min(255,int(v*1.1+9))),I[3].transpose(Image.Transpose.FLIP_LEFT_RIGHT),I[4].crop((20,20,I[4].width-20,I[4].height-20)),s.P.beside];R=[M.raw(i,e) for i,e in zip(Q,'png jpg webp'.split()*9)];a=[G.look(x) for x in R];b=[]
      for x in R:g=K.gray(Image.open(io.BytesIO(x)));b.append((K.sharpness(g),K.difference_hash(g),K.Look(g)))
      for p,q in zip(a,b):s.assertAlmostEqual(p['sharp'],q[0],delta=.001*p['sharp']);s.assertEqual(f"{p['hash']:016x}",q[1])
      for i in range(len(Q)):
       for j in range(i):s.assertEqual(bool(G.twins(a[i],a[j],6,.03)),bool(b[i][2].copy_of(b[j][2],6,.03)),(i,j))
      n=len(I);s.assertEqual([i for i in range(1,5) if b[n+i][2].copy_of(b[i][2],6,.03)],[1,2,3,4])
     def movie(s,name='walkaround.mp4',blurred=(2,3,4,5),soft=False):
      import pixels
      o=M.thing(np.random.default_rng([3,131]),M.briefs(3)['refs_full']['draw']['size']);r=np.random.default_rng(1);F=[]
      for i in range(32):
       a=np.asarray(M.shot(o,r,i*2*np.pi/32+.3,.2,520,5),float);F.append(np.asarray(M.blur(Image.fromarray(np.uint8(a)),.006)) if soft else np.uint8(sum(np.roll(a,k,1) for k in range(9))/9) if i%8 in blurred else np.uint8(a))
      pixels.write(s.d/name,F,8,crf=20)
     @unittest.skipUnless(K.ffmpeg(),'SKIPPED (ffmpeg not available)')
     def test_sharp_frames_are_taken_from_a_video(s):
      s.movie();rc,J,t=s.run_();C=J['core_views'];s.assertEqual((rc,len(C),J['source_mode']),(0,4,'hybrid'),t);n=[int(c['path'][-10:-4]) for c in C];s.assertTrue(all(i%8 not in(2,3,4,5) for i in n),n);s.assertEqual({i//8 for i in n},{0,1,2,3});s.assertTrue(all(abs(c['source']['time_s']-i/8)<.01 and c['source']['path']=='walkaround.mp4' for c,i in zip(C,n)));s.assertEqual(s.fails(),[])
      s.tag(files={c['path']:dict(angle=a) for c,a in zip(C,('front','left','back','right'))});rc,J,t=s.run_();s.assertEqual([p['angle'] for p in J['planned_views']],['three_quarter']);s.assertEqual(s.fails(),[])
      s.movie(soft=True,blurred=range(8));(s.d/'tags.json').unlink();rc,J,t=s.run_();s.assertEqual((rc,J['core_views'],{b['why'] for b in J['detail_bank']}),(1,[],{'too_soft'}),t);s.put('broken.mp4',b'no video');s.assertEqual(s.run_()[0],1)
     def test_without_ffmpeg_a_video_is_skipped_and_said(s):
      s.put('walk.mp4',M.MP4)
      for a in M.TURN:s.put(f'{a}.png',angle=a)
      with mock.patch.object(K,'ffmpeg',lambda:None):rc,J,t=s.run_()
      s.assertEqual(rc,1);s.assertIn('SKIPPED (ffmpeg not available)',' '.join(J['provenance_notes']));s.assertEqual(len(J['core_views']),4);s.assertNotIn('.mp4',json.dumps(J['core_views']+J['detail_bank']));s.assertEqual(s.fails(),[])
     def test_bad_calls_write_nothing(s):
      s.assertEqual(s.run_('../x')[0],2);s.assertEqual(s.run_(args=('--frames','0'))[0],2);s.assertEqual(s.run_(args=('--spec',str(s.d/'none.json')))[0],2);s.assertEqual(list(s.d.iterdir()),[])
      s.put('fake.png',M.MP4)
      rc,J,t=s.run_();s.assertEqual((J['core_views'],J['detail_bank']),([],[]))
     def test_outside_symlink_is_ignored(s):
      q=s.d.parent/'secret.png';q.write_bytes(M.raw(s.P.im['front']))
      try:(s.d/'front.png').symlink_to(q)
      except OSError as e:
       if getattr(e,'winerror',None)==1314:s.skipTest('Windows symlink privilege unavailable')
       raise
      s.put('fake.png',M.MP4);rc,J,t=s.run_();s.assertEqual((J['core_views'],J['detail_bank']),([],[]));s.assertNotIn(str(s.d.parent),json.dumps(J))
    return {'Web': Web, 'Curate': Curate}

for _cls_name, _cls_obj in _section_curate_references().items():
    _export = {'Web': 'Web', 'Curate': 'Curate'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_2d_ui():
    """Sheet, palette, screen and font grader: good files, every twin, files broken by hand in other ways, good files of other shapes, specs with holes."""
    import copy,importlib,json,pathlib,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    G=importlib.import_module('grade_2d_ui');M=importlib.import_module('make_2d_ui')
    NAME=dict(sprite_atlas='atlas.json',tile_atlas='atlas.json',level_palette='palette.json',ui_pack='ui_tree.json')
    class Pictures(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def make(s,k,seed=1,F=None,change=None,paint=None):
      """One synthetic file; change(table) or paint(sheet, table) may spoil it afterwards."""
      b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,143]),F);q=p/NAME[k] if p.is_dir() else p;j=json.loads(q.read_text())
      if paint:i=np.asarray(Image.open(p/'sheet.png')).copy();i=paint(i,j) if paint(i,j) is not None else i;Image.fromarray(i).save(p/'sheet.png')
      if change:change(j)
      q.write_text(json.dumps(j));return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(8 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.make(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.make(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_the_measures_against_known_values(s):
      # published test pairs of the CIEDE2000 paper
      for p,q,d in(([50,2.6772,-79.7751],[50,0,-82.7485],2.0425),([50,2.5,0],[50,0,-2.5],4.3065),([50,2.5,0],[73,25,-18],27.1492),([2.0776,.0795,-1.135],[.9033,-.0636,-.5514],.9082)):s.assertAlmostEqual(float(G.ciede(np.array(p,float),np.array(q,float))),d,4)
      s.assertEqual([len(x) for x in G.SCHEME['blob_47']],[47,47]);s.assertEqual(G.steps(np.array([42.,52]),np.array([1,1])),[42])
      # the lookup at an edge is half the texel outside: a white neighbor on black gives half of 255, one in the corner a quarter
      P=np.zeros((8,8,4),np.float32);P[...,3]=255;s.assertEqual(G.bleed(P,2,2,3,3)[0],0);P[3,5,:3]=255;s.assertAlmostEqual(G.bleed(P,2,2,3,3)[0],127.5);P[3,5,:3]=0;P[5,5,:3]=255;s.assertAlmostEqual(G.bleed(P,2,2,3,3)[0],63.75)
     def test_sheets_broken_by_hand(s):
      X=lambda i,**v:lambda j:j['sprites'][i].update(v)
      C=dict(rect_with_a_fraction=(X(0,rect=[4.5,4,8,8]),'atlas_padding'),rect_as_text=(X(0,rect='4 4 8 8'),'atlas_inside'),no_width=(X(0,rect=[4,4,0,8]),'atlas_padding'),left_of_the_sheet=(X(1,rect=[-1,4,8,8]),'atlas_inside'),pivot_in_pixels=(X(1,pivot=[16,16]),'atlas_inside'),name_twice=(X(1,name='panel'),'atlas_inside'),no_sprites=(lambda j:j.update(sprites=[]),'atlas_padding'),declares_no_padding=(lambda j:j.update(padding_px=0),'atlas_padding'),other_scale=(lambda j:j.update(ppu=16),'atlas_inside'),blank_place=(lambda j:j['sprites'].append(dict(name='ghost',rect=[j['size'][0]-3,j['size'][1]-3,1,1],pivot=[0,0],border=None)),'atlas_inside'),border_forgotten=(lambda j:j['sprites'][0].pop('border'),'nine_slice'),border_of_zeros=(X(0,border=[0,0,0,0]),'nine_slice'),negative_border=(X(0,border=[-2,3,3,3]),'nine_slice'),autotile_forgotten=(lambda j:j.pop('autotile'),'autotile_complete'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('sprite_atlas',3,None,f)),k)
      def dirt(i,j):x,y,w,h=j['sprites'][0]['rect'];i[-1,-1]=[255,255,255,255]
      def line(i,j):x,y,w,h=j['sprites'][0]['rect'];i[y+h:y+h+1,x:x+w]=[255,0,0,255]
      def soft(i,j):x,y,w,h=j['sprites'][0]['rect'];i[y+2,x-1,3]=90
      def small(i,j):return i[:-1]
      for k,(f,c) in dict(dirt_far_away=(dirt,'atlas_padding'),line_under_a_sprite=(line,'atlas_padding'),half_clear_dot=(soft,'atlas_padding'),sheet_of_another_size=(small,'atlas_inside')).items():s.assertIn(c,s.bad(*s.make('sprite_atlas',3,None,None,f)),k)
      T=lambda f:lambda j:f(j['autotile'],j['autotile']['tiles'])
      for k,f in dict(other_scheme=T(lambda a,t:a.update(scheme='blob_16')),masks_with_zeros=T(lambda a,t:t.update({'007':t.pop('7')})),number_as_tile=T(lambda a,t:t.update({'7':7})),extra_mask=T(lambda a,t:t.update({'256':'tile_7'})),empty=T(lambda a,t:t.clear())).items():s.assertIn('autotile_complete',s.bad(*s.make('tile_atlas',3,None,f)),k)
      p,b=s.make('tile_atlas',3);(p/'sheet.png').unlink();s.assertTrue({'atlas_inside','atlas_padding'}<=set(s.bad(p,b)))
     def test_padding_of_a_spec_without_repeated_edges(s):
      # with extrude 0 clear padding is right, and a neighbor beside the edge is still found by the lookups
      def clear(i,j):
       k=np.zeros(i.shape[:2],bool)
       for x in j['sprites']:a,c,w,h=x['rect'];k[c:c+h,a:a+w]=True
       i[~k]=0;j['extrude_px']=0
      p,b=s.make('sprite_atlas',3,None,None,clear);b['art2d']['atlas_extrude_px']=0;s.assertEqual(s.bad(p,b),[]);b['art2d']['atlas_extrude_px']=1;s.assertEqual(s.bad(p,b),['atlas_padding'])
     def test_palettes_broken_by_hand(s):
      C=dict(color_as_name=(lambda j:j['colors'].append('red'),'palette_locked'),color_twice=(lambda j:j['colors'].append(j['colors'][0].upper()),'palette_locked'),no_levels=(lambda j:j.update(levels=[]),'value_keys'),picture_gone=(lambda j:j['levels'][0].update(file='old.png'),'value_keys'),half_the_palette=(lambda j:j.update(colors=j['colors'][:3]),'palette_locked'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('level_palette',4,None,f)),k)
      p,b=s.make('level_palette',4);b['art2d']['palette_max_colors']=5;s.assertEqual(s.bad(p,b),['palette_locked']);s.assertTrue(any('silhouette' in k for k in G.measure(p,b)[1]))
     def test_screens_broken_by_hand(s):
      N=lambda f:lambda j:f({n['id']:n for n in j['screens'][0]['nodes']},j['screens'][0],j['screens'])
      def alone(n,q,j):
       for x in n.values():
        if x['focusable']:x['neighbors']=None
      C=dict(start_is_a_label=(N(lambda n,q,j:q.update(start='hint')),'focus_graph'),no_start=(N(lambda n,q,j:q.pop('start')),'focus_graph'),neighbor_gone=(N(lambda n,q,j:n['button_0_0']['neighbors'].update(right='button_9_9')),'focus_graph'),no_links_at_all=(N(alone),'focus_graph'),button_without_focus=(N(lambda n,q,j:n['button_1_1'].update(focusable=False)),'focus_graph'),up_goes_down=(N(lambda n,q,j:n['button_1_1']['neighbors'].update(up='button_2_1')),'focus_graph'),skips_a_row=(N(lambda n,q,j:n['button_0_0']['neighbors'].update(down='button_2_0')),'focus_graph'),two_on_one_place=(N(lambda n,q,j:n['button_0_1'].update(rect=n['button_0_0']['rect'])),'focus_graph'),parent_loop=(N(lambda n,q,j:n['root'].update(parent='hint')),'safe_zone'),id_twice=(N(lambda n,q,j:q['nodes'].append(n['hint'])),'focus_graph'),health_off_the_screen=(N(lambda n,q,j:n['health']['rect'].__setitem__(0,-50)),'safe_zone'),nothing_critical=(lambda j:[n.update(critical=False) for q in j['screens'] for n in q['nodes']],'safe_zone'),aspect_misnamed=(N(lambda n,q,j:q.update(aspect='16x9')),'safe_zone'),size_of_another_aspect=(N(lambda n,q,j:q.update(size=[q['size'][0]*1.4,q['size'][1]])),'safe_zone'),one_screen_without_ultrawide=(lambda j:j['screens'].append(dict(j['screens'][0],name='map')),'safe_zone'),width_is_a_guess=(N(lambda n,q,j:n['hint']['text'].update(width_px=3)),'text_expansion'),text_without_box=(N(lambda n,q,j:n['hint']['text'].pop('box_px')),'text_expansion'),no_text=(lambda j:[n.update(text=None) for q in j['screens'] for n in q['nodes']],'text_size'),no_screens=(lambda j:j.update(screens=[]),'touch_target'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.make('ui_screens',3,None,f)),k)
     def test_other_good_screens(s):
      def hud(j):
       for q in j['screens']:q['nodes']=[n for n in q['nodes'] if n['kind']!='button'];q['start']=None
      p,b=s.make('ui_screens',3,None,hud);r=s.rows(p,b);s.assertTrue(all(c[3] for c in r.values()),r);s.assertIn('nothing takes focus',str(r['focus_graph'][1]))
      # one column that wraps around, stops at the sides, and a wide button under a grid
      def column(j):
       for q in j['screens']:
        B=[n for n in q['nodes'] if n['kind']=='button' and n['id'].endswith('_0')];q['nodes']=[n for n in q['nodes'] if n['kind']!='button']+B
        for i,n in enumerate(B):n['neighbors']=dict(up=B[i-1]['id'],down=B[(i+1)%len(B)]['id'],left=n['id'],right=None)
      s.assertEqual(s.bad(*s.make('ui_screens',3,None,column)),[])
      def wide(j):
       for q in j['screens']:
        B={n['id']:n for n in q['nodes']};G2=[n for n in q['nodes'] if n['kind']=='button'];last=max(n['rect'][1] for n in G2);row=[n for n in G2 if n['rect'][1]==last];w=copy.deepcopy(row[0]);w.update(id='back',text=None);w['rect'][1]+=w['rect'][3]+9;w['rect'][2]=row[-1]['rect'][0]+row[-1]['rect'][2]-row[0]['rect'][0];w['neighbors']=dict(up=row[0]['id'],down=G2[0]['id'],left=None,right=None);q['nodes'].append(w)
        for n in row:n['neighbors']['down']='back'
      s.assertEqual([c for c in s.bad(*s.make('ui_screens',3,None,wide)) if c!='safe_zone'],[])
     def test_fonts_broken_by_hand(s):
      X=lambda i,**v:lambda j:j['glyphs'][i].update(v)
      C=dict(letter_twice=lambda j:j['glyphs'].append(j['glyphs'][5]),no_advance=X(5,advance=0),box_inside_out=X(5,atlas=[30,30,10,10]),off_the_sheet=lambda j:j.update(atlas=[64,64]),no_picture=X(5,plane=None,atlas=None),letters_as_text=X(5,unicode='A'),range_eats_the_glyph=lambda j:j.update(px_range=40),no_glyphs=lambda j:j.update(glyphs=[]),huge_sheet=lambda j:j.update(atlas=[9000,9000]))
      for k,f in C.items():s.assertIn('sdf_font',s.bad(*s.make('ui_font',3,None,f)),k)
     def test_a_missing_field_is_named(s):
      for k,part,F in(('sprite_atlas','art2d',['atlas_padding_px','atlas_extrude_px','atlas_max_px','sprite_ppu']),('tile_atlas','art2d',['autotile_scheme']),('level_palette','art2d',['palette_max_colors','palette_lock_delta_e_max','value_steps_min']),('ui_screens','ui',['safe_margin_16_9','safe_margin_21_9_x','safe_margin_handheld','focus_required','text_expansion_min','text_px_min_1080p','touch_target_px_min']),('ui_font','ui',['sdf_px_range_min','sdf_glyph_px_min'])):
       p,b=s.make(k)
       for f in F:c=copy.deepcopy(b);del c[part][f];s.assertTrue(any(f'lacks {part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
     def test_not_required_is_said(s):
      p,b=s.make('tile_atlas',3);b['art2d']['autotile_scheme']=None;s.assertIn('not required',s.rows(p,b)['autotile_complete'][1]);p,b=s.make('ui_screens',3);b['ui'].update(safe_margin_21_9_x=None,focus_required=False);r=s.rows(p,b);s.assertTrue(all(c[3] for c in r.values()));s.assertIn('not required',str(r['safe_zone'][1]));s.assertIn('not required',r['focus_graph'][1])
     def test_engine_files_and_damage_never_pass(s):
      b=M.briefs(1)['ui_pack'];e=s.d/'engine';e.mkdir();(e/'T_Atlas.uasset').write_bytes(b'x');(e/'ui.ttf').write_bytes(b'x');s.assertEqual(s.bad(e,b),G.CHECKS);s.assertIn('not checkable (SKIPPED)',G.grade(e,b)[0][1]);q=s.d/'q.json'
      for t in('[]','{}','{"screens"','{"foo":1}'):q.write_text(t);s.assertEqual(s.bad(q,b),G.CHECKS,t)
      p,b=s.make('sprite_atlas');(p/'sheet.png').write_bytes(b'\x89PNG');s.assertTrue({'atlas_inside','atlas_padding'}<=set(s.bad(p,b)))
     def test_real_specs(s):
      import resolve_spec as R
      w=R.plain(R.resolve(dict(asset='hero',kind='character',genre='tactical_fps')))
      if 'art2d' not in w or 'sdf_px_range_min' not in w['ui']:s.skipTest('the 2D ontology is not here yet')
      for k in G.GRADE:
       seed=next(i for i in range(999) if (b:=M.briefs(i)[k])['ui']['safe_margin_21_9_x']>=.12 and b['ui']['safe_margin_handheld']==.05 and b['art2d']['autotile_scheme']=='blob_47' and b['art2d']['palette_lock_delta_e_max']==3);p,_=s.make(k,seed);r=s.rows(p,w);s.assertEqual([c for c in r.values() if not c[3]],[],k)
    return {'Pictures': Pictures}

for _cls_name, _cls_obj in _section_2d_ui().items():
    _export = {'Pictures': 'Pictures'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_unity_pack():
    """The Unity pack: mask map channels and applied scale, on good files, twins and packs broken by hand."""
    import io,itertools,json,pathlib,sys,tempfile,unittest
    import numpy as np
    from PIL import Image
    root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'exams'))
    import grade_unity as G,make_unity as M
    class UnityPack(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def pack(s,seed=1,F=None):b=M.briefs(seed)['unity_pack'];p=s.d/f'{seed}{F}';M.unity_pack(p,b,None,F);return p,b
     def failed(s,p,b):return [c[0] for c in G.unity_pack(p,b) if not c[3]]
     def test_good_packs_pass_and_each_twin_fails_only_its_check(s):
      s.assertEqual(len(G.FAULTS['unity_pack']),2);s.assertEqual(set(G.FAULTS['unity_pack'].values()),set(G.CHECKS))
      for seed in range(20 if _DEEP_FUZZ else 3):
       s.assertEqual(s.failed(*s.pack(seed)),[],seed)
       for F,c in G.FAULTS['unity_pack'].items():s.assertEqual(s.failed(*s.pack(seed,F)),[c],(seed,F))
      p,b=s.pack(1,'root_scale_left_at_0_01');g=G.Glb(next(p.glob('*.glb')));s.assertLess(abs(np.ptp(g.mesh(next(iter(g.name)),True)['v'],axis=0)-b['size_m']).max(),1e-4)
     def test_all_23_wrong_channel_orders_fail(s):
      p,b=s.pack();f=next(p.glob('*MaskMap.png'));a=np.asarray(Image.open(f)).copy();n=0
      for o in itertools.permutations(range(4)):
       Image.fromarray(a[...,list(o)]).save(f);bad=s.failed(p,b);s.assertEqual(bad,[] if o==(0,1,2,3) else ['mask_map_channels'],o);n+=bool(bad)
      s.assertEqual(n,23)
     def test_real_orm_from_the_golden_grenade(s):
      from make_fps_twins import Edit
      e=Edit('SK_FragGrenade');i=next(i for i in e.j['images'] if i['name'].endswith('_ORM'));v=e.j['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);orm=np.asarray(Image.open(io.BytesIO(bytes(e.b[o:o+v['byteLength']]))).convert('RGB'));p,b=s.pack();n=b['asset'];b=dict(b,orm_sha256=M.digest(orm))
      Image.fromarray(orm).save(p/f'T_{n}_ORM.png');m=M.mask_map(orm,b['detail']);Image.fromarray(m).save(p/f'T_{n}_MaskMap.png');s.assertEqual(s.failed(p,b),[]);m[...,3]=orm[...,1];Image.fromarray(m).save(p/f'T_{n}_MaskMap.png');s.assertEqual(s.failed(p,b),['mask_map_channels'])
     def test_masks_broken_by_hand(s):
      p,b=s.pack();n=b['asset'];f=p/f'T_{n}_MaskMap.png';a=np.asarray(Image.open(f)).copy();good=f.read_bytes();note=(p/'import.json').read_text()
      def spoil(k,x,c):y=a.copy();y[k]=np.clip(y[k].astype(int)+x,0,255) if c is None else c;return y
      px=np.zeros(a.shape[:2],bool);px.flat[:33]=True # 0.2% of the pixels
      few=np.zeros(a.shape[:2],bool);few.flat[:8]=True # 0.05%
      for name,y,bad in (('three_off',spoil((...,2),3,None),1),('two_off',spoil((...,2),2,None),0),('one_pixel_in_500',spoil((px,3),0,7),1),('one_pixel_in_2000',spoil((few,3),0,7),0),('occlusion_missing',spoil((...,1),0,255),1),('no_alpha',a[...,:3],1),('half_size',a[::2,::2],1)):
       Image.fromarray(y).save(f);s.assertEqual(s.failed(p,b),['mask_map_channels']*bad,name)
      f.write_bytes(good)
      for k,v in (('srgb',True),('srgb',0),('type','NormalMap'),('file','other.png')):
       j=json.loads(note);j['mask'][k]=v;(p/'import.json').write_text(json.dumps(j));s.assertEqual(s.failed(p,b),['mask_map_channels'],k)
      (p/'import.json').write_text(note);orm=np.asarray(Image.open(p/f'T_{n}_ORM.png')).copy();orm[0,0,1]^=1;Image.fromarray(orm).save(p/f'T_{n}_ORM.png');s.assertEqual(s.failed(p,b),['mask_map_channels'])
     def test_channels_that_look_alike_cannot_pass(s):
      p,b=s.pack();n=b['asset'];orm=np.asarray(Image.open(p/f'T_{n}_ORM.png')).copy()
      for k,v in ((1,128),(0,orm[...,2]),(0,255-orm[...,2]),(2,b['detail'])):
       x=orm.copy();x[...,k]=v;Image.fromarray(x).save(p/f'T_{n}_ORM.png');Image.fromarray(M.mask_map(x,b['detail'])).save(p/f'T_{n}_MaskMap.png');r=G.unity_pack(p,dict(b,orm_sha256=M.digest(x)))[0];s.assertFalse(r[3]);s.assertIn('cannot tell',r[1])
     def test_scales_broken_by_hand(s):
      q=[0,np.sin(.4),0,np.cos(.4)]
      def rot(k):M_=np.eye(4);M_[:3,:3]=G.Glb.mat(np.zeros(3),np.array(q),np.ones(3))[:3,:3]*k;return M_.T.ravel().tolist()
      both=lambda k:lambda N:(N[0].update(scale=[k]*3),N.append(dict(name='root',scale=[1/k]*3,children=[0])))
      flat=dict(good_matrix=(np.eye(4).ravel().tolist(),0),matrix_scale=(np.diag([1,1,1.001,1]).ravel().tolist(),1),matrix_mirror=(np.diag([-1,1,1,1]).ravel().tolist(),1),turned_and_scaled=(rot(1.02),1),shear=([1,0,0,0,.02,1,0,0,0,0,1,0,0,0,0,1],1),nan=([float('nan')]*16,1))
      C={**{k:(lambda N,m=m:N[0].update(matrix=m),bad) for k,(m,bad) in flat.items()},'parent_undoes_child':(both(.01),1),'negative':(lambda N:N[0].update(scale=[-1,1,1]),1),'just_past':(lambda N:N[0].update(scale=[1.00002,1,1]),1),'float_noise':(lambda N:N[0].update(scale=[1.000001,1,.999999]),0),'empty_node_scaled':(lambda N:N.append(dict(name='socket',scale=[2,2,2])),1),'rotation_not_unit':(lambda N:N[0].update(rotation=[0,0,0,1.1]),1),'moved_only':(lambda N:N[0].update(translation=[3,0,1]),0)}
      for k,(f,bad) in C.items():p,b=s.pack(1,k);M.edit_nodes(next(p.glob('*.glb')),f);s.assertEqual(s.failed(p,b),['applied_scale']*bad,k)
      p,b=s.pack();s.assertEqual(s.failed(p,dict(b,size_m=[x*1.02 for x in b['size_m']])),['applied_scale']);s.assertEqual(s.failed(p,dict(b,size_m=b['size_m'][::-1])),['applied_scale'])
     def test_an_empty_or_damaged_pack_fails_everything(s):
      e=s.d/'empty';e.mkdir();b=M.briefs(1)['unity_pack'];s.assertEqual(s.failed(e,b),G.CHECKS);p,b=s.pack();(p/'import.json').write_text('{');next(p.glob('*.glb')).write_bytes(b'junk');s.assertEqual(s.failed(p,b),G.CHECKS)
    return {'UnityPack': UnityPack}

for _cls_name, _cls_obj in _section_unity_pack().items():
    _export = {'UnityPack': 'UnityPack'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_scene_budget():
    """Scene grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
    import copy,json,pathlib,sys,tempfile,unittest
    from unittest import mock
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_scene_budget as G,make_scene_budget as M
    save=M.save
    class Scene(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,change=None,scene=None):
      """One synthetic file; change(primitives) or scene(table) may spoil it before it is written."""
      b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}'
      def w(path,nodes,mats=(),pics=()):
       if change:change([n['P'][0] for n in nodes])
       save(path,nodes,mats,pics)
      with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,123]),F)
      if scene:q=p/'scene.json' if p.is_dir() else p;j=json.loads(q.read_text());scene(j);q.write_text(json.dumps(j))
      return p,b
     def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(5):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_lightmaps_broken_by_hand(s):
      uv=lambda f:lambda P:P[0].update(TEXCOORD_1=f(P[0]['TEXCOORD_1'].copy()))
      def fold(u):q=u[:9];x=q[:,0].min()+.6*np.ptp(q[:,0]);u[:9,0]=np.where(q[:,0]>x,2*x-q[:,0],q[:,0]);return u
      C=dict(second_set_is_the_tiling_one=(lambda P:P[0].update(TEXCOORD_1=P[0]['TEXCOORD_0']),'lightmap_overlap'),half_outside=(uv(lambda u:u+[.5,0]),'lightmap_overlap'),folded_onto_itself=(uv(fold),'lightmap_overlap'),all_in_one_point=(uv(lambda u:u*0),'lightmap_density'),a_tenth_of_the_sheet=(uv(lambda u:u*.004),'lightmap_density'),one_face_without_area=(uv(lambda u:np.r_[u[:1]*np.ones((9,1)),u[9:]]),'lightmap_density'),not_a_number=(uv(lambda u:u*np.nan),'lightmap_padding'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('baked_asset',2,None,f)),k)
     def test_scenes_broken_by_hand(s):
      up=lambda k,**v:lambda j:j[k].update(v);item=lambda k,i,**v:lambda j:j[k][i].update(v)
      C=dict(luminance_units=(up('exposure',unit='cd/m2'),'exposure_clamp'),range_as_text=(up('exposure',min='8'),'exposure_clamp'),not_a_number=(up('exposure',max=float('nan')),'exposure_clamp'),whole_range_open=(up('exposure',min=-10,max=20),'exposure_clamp'),no_tone_curve=(lambda j:j.pop('tonemap'),'tone_mapping'),operator_null=(up('tonemap',operator=None),'tone_mapping'),cascades_as_text=(up('shadows',cascades='4'),'shadow_cascades'),far_shadows=(up('shadows',distance_m=5000),'shadow_cascades'),one_split_missing=(lambda j:j['shadows']['splits'].pop(),'shadow_cascades'),two_equal_splits=(lambda j:j['shadows'].update(splits=[.2]*len(j['shadows']['splits'])),'shadow_cascades'),
       no_probes=(lambda j:j.update(probes=[]),'probe_cover'),probe_of_size_zero=(item('probes',0,half_size=[0,1,1]),'probe_cover'),small_probe_picture=(item('probes',0,resolution=16),'probe_cover'),probes_far_away=(lambda j:[p.update(center=[500,0,0]) for p in j['probes']],'probe_cover'),box_turned_inside_out=(lambda j:j['play_boxes'][0].update(min=[9,9,99],max=[0,0,0]),'probe_cover'),
       child_unknown=(lambda j:j['hlod'][0]['children'].append('ghost'),'hlod_tree'),kind_unknown=(item('hlod',0,kind='magic'),'hlod_tree'),two_objects_one_name=(lambda j:j['objects'][1].update(name=j['objects'][0]['name']),'hlod_tree'),holds_itself=(lambda j:j['hlod'][0]['children'].append(j['hlod'][0]['name']),'hlod_tree'),one_level_missing=(lambda j:j['hlod'].pop(),'hlod_tree'),flag_missing=(lambda j:j['objects'][0].pop('occluder'),'occluders'),flag_is_a_number=(item('objects',0,occluder=1),'occluders'),block_unknown=(lambda j:j.update(tone_mapping={}),'scene_keys'),negative_bloom=(up('bloom',intensity=-1),'post_budget'),low_threshold=(up('bloom',threshold=.2,intensity=.1),'post_budget'),other_lut=(lambda j:j.update(lut=dict(size=17)),'post_budget'))
      for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('scene_look',3,None,None,f)),k)
      seed=next(i for i in range(99) if M.briefs(i)['scene_look']['indoor']);s.assertEqual(s.bad(*s.file('scene_look',seed,None,None,lambda j:[p.pop('box_projection') for p in j['probes']])),['probe_cover'])
     def test_switched_off_and_not_required(s):
      def off(j):j.update(bloom=None,occlusion=None,lut=None)
      s.assertEqual(s.bad(*s.file('scene_look',2,None,None,off)),[])
      p,b=s.file('scene_look',2,None,None,lambda j:[j.pop(k) for k in('probes','play_boxes','shadows','hlod','objects')]);s.assertEqual(s.bad(p,b),['probe_cover','shadow_cascades','hlod_tree','hlod_bounds','occluders']);r=s.rows(p,b);s.assertTrue(all('nothing found' in r[k][1] for k in('probe_cover','shadow_cascades','hlod_tree','hlod_bounds','occluders')))
      e=b['rendering'];e['probes']['required']=False;e['shadows']['cascades']=0;e['hlod'].update(levels=0,kinds=None);e['culling']['occluders_flagged']=False;r=s.rows(p,b);s.assertTrue(all(c[3] for c in r.values()));s.assertTrue(all('not required' in r[k][1] for k in('probe_cover','hlod_tree','hlod_bounds','occluders')))
      p,b=s.file('baked_asset');r=s.rows(p,b);s.assertTrue(all('not in this file' in r[k][1] for k in G.SCENE));b['rendering']['lightmap']['baked']=False;s.assertTrue(all('not required' in s.rows(p,b)[k][1] for k in G.MAP))
      p,b=s.file('scene_look');b['rendering']['lightmap']['baked']=True;s.assertTrue(all('not in this file' in s.rows(p,b)[k][1] for k in G.MAP));p,b=s.file('baked_scene');next(p.glob('*.glb')).unlink();s.assertEqual(s.bad(p,b),G.MAP)
     def test_a_missing_field_is_named(s):
      for k,part,F in (('baked_asset','lightmap',['baked','uv_set','size_px','texels_per_m_min']),('scene_look','exposure',['mode','ev100','span_max_ev']),('scene_look','bloom',['threshold_min','intensity_max']),('scene_look','occlusion',['radius_m','intensity_max']),('scene_look','lut',['size']),('scene_look','probes',['required','size_px','blend_m','box_projection_indoors']),('scene_look','shadows',['cascades','distance_m']),('scene_look','hlod',['levels','kinds']),('scene_look','culling',['occluders_flagged'])):
       p,b=s.file(k)
       for f in F:c=copy.deepcopy(b);del c['rendering'][part][f];s.assertTrue(any(f'lacks rendering.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
      p,b=s.file('baked_asset');del b['geometry']['uv_padding_ratio'];s.assertEqual(s.bad(p,b),['lightmap_padding'])
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('baked_asset');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS);q=s.d/'list.json';q.write_text('[1]');s.assertEqual(s.bad(q,b),G.CHECKS)
     def test_golden_pack_and_real_specs(s):
      import resolve_spec as R
      spec=lambda a,**k:R.plain(R.resolve(dict(asset=a,**k)));q=spec('crate')
      for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not ' in str(c[1]) for c in r),r)
      w=spec('wall',genre='tactical_fps');v=w['rendering'];seed=next(i for i in range(999) if (b:=M.briefs(i)['baked_scene'])['style']=='tactical' and b['rendering']['probes']['size_px']==v['probes']['size_px'] and b['rendering']['shadows']==dict(cascades=v['shadows']['cascades'],distance_m=100) and b['rendering']['lightmap']['size_px']==512);p,_=s.file('baked_scene',seed);r=s.rows(p,w);s.assertTrue(all(c[3] and 'not ' not in str(c[1]) for c in r.values()),r)
    return {'Scene': Scene}

for _cls_name, _cls_obj in _section_scene_budget().items():
    _export = {'Scene': 'Scene'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
