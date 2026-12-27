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
if __name__=='__main__':unittest.main()
