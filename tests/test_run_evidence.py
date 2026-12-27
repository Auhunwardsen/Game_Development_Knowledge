"""Notes from real runs, the promotion gate and the two CC0 helpers. No network, no Blender."""
import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
from unittest import mock
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'harness/datasets'),str(root/'exams')]
import app_guard,toolbox,evidence as E,extract_blender as X,fetch_cc0 as F,gate
N=dict(date='2026-12-27',source='ue59_run',kind='real_failure',asset_or_domain='props/crate',symptom='Metal looks black',root_cause='Lumen stayed off without shader model 6',verified_fix=None,mode='shipping',seen=1)
class Notes(unittest.TestCase):
 def test_shipped_file_is_clean(s):
  s.assertEqual([w for x in E.notes() for w in E.wrong(x)],[]);s.assertTrue(E.rounds());s.assertTrue(all('source' not in x for x in E.rounds()))
 def test_bad_notes_are_refused(s):
  s.assertEqual(E.wrong(N),[])
  for k,v in (('source','web'),('kind','idea'),('mode','easy'),('symptom','two\nlines'),('symptom',''),('root_cause','x'*301),('symptom','see C:\\Users\\me\\a.txt'),('verified_fix','mail me@example.com'),('root_cause','from sealed_requests_9.json'),('seen',0),('seen',True),('date','today')):s.assertTrue(E.wrong({**N,k:v}),(k,v))
  s.assertTrue(E.wrong({k:v for k,v in N.items() if k!='mode'}));s.assertTrue(E.wrong({**N,'log':'x'}))
 def test_add_writes_one_line_once(s):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'e.jsonl';p.write_text('{"seed": 1, "code": "a"}\n');s.assertTrue(E.add(N,p));s.assertFalse(E.add({**N,'date':None},p));s.assertRaises(ValueError,E.add,{**N,'mode':'x'},p);s.assertEqual(len(p.read_text().splitlines()),2);s.assertEqual((len(E.rounds(p)),len(E.notes(p))),(1,1))
 def test_one_fluke_is_never_ready(s):
  n=lambda a,**k:{**N,'asset_or_domain':a,**k};G=E.clusters([n('props/a'),n('props/a'),n('props/a')]);s.assertEqual([(g['assets'],g['ready']) for g in G],[(1,False)],'the same asset three times is one asset')
  s.assertTrue(E.clusters([n('props/a'),n('props/b'),n('props/c',root_cause='Lumen stayed off, shader model 6 missing')])[0]['ready']);s.assertEqual(len(E.clusters([n('props/a'),n('props/b',root_cause='Green channel flipped on import')])),2)
  s.assertFalse(E.clusters([n('props/a',seen=50)])[0]['ready'],'only a measured set may count many assets');s.assertTrue(E.clusters([n('props/set',source='cc0_extract',kind='craft_pattern',seen=14)])[0]['ready'])
 def test_prune_finds_twins_and_dead_checks(s):
  l=dict(id='a',do='Keep one seam where nobody looks.',check='mesh/x');L=[l,dict(l,id='b'),dict(l,id='c',do='Something else entirely here',check='gone/check'),dict(l,id='d',do='Third unrelated piece of advice',check='exams/none.py')];s.assertEqual([i for i,_ in E.prune(L,{'mesh/x':{}})],['b','c','d']);L[1]['status']='retired';s.assertEqual([i for i,_ in E.prune(L,{'mesh/x':{}})],['c','d'])
class Gate(unittest.TestCase):
 def test_text_must_pay_for_itself(s):
  g=dict(fixed=8,broke=0,p=.004);s.assertTrue(gate.accept(g,g,0,cost=80)[0]);s.assertFalse(gate.accept(g,g,0,cost=81)[0]);h=dict(fixed=50,broke=0,p=1e-9);s.assertFalse(gate.accept(h,h,0,cost=121)[0]);s.assertFalse(gate.accept(g,dict(g,p=.2),0)[0]);s.assertFalse(gate.accept(g,g,1)[0]);s.assertFalse(gate.accept(g,dict(g,broke=1),0)[0])
 def test_workers_only_add_notes(s):
  s.assertEqual(gate.boundary('asset-toolchain',[gate.NOTES,'harness/playbook.json']),['harness/playbook.json']);old='{"code": "a"}\n';j=json.dumps
  s.assertEqual(gate.added_notes(old,old+j(N)+'\n','asset-toolchain'),[]);s.assertTrue(gate.added_notes(old,j(N)+'\n'));s.assertTrue(gate.added_notes(old,old+'junk\n'));s.assertTrue(gate.added_notes(old,old+j({**N,'kind':'x'})+'\n'));s.assertTrue(gate.added_notes(old,old+old,'asset-toolchain'));s.assertEqual(gate.added_notes(old,old+old,'retrain-curator'),[])
 def test_craft_never_becomes_a_limit(s):
  L=[dict(id='soft-edges',layer='B',came_from='x')];s.assertEqual(gate.layers(L,{'exams/grade_a.py':'nothing'}),[]);s.assertTrue(gate.layers(L,{'exams/grade_a.py':"x['soft-edges']"}));s.assertTrue(gate.layers([dict(id='q',layer='B')],{}));P=json.loads((root/'harness/playbook.json').read_text(encoding='utf-8'))['lessons'];s.assertGreaterEqual(sum(l.get('layer')=='B' for l in P),5);s.assertFalse([l['id'] for l in P if l.get('layer')=='B' and l['status']=='adopted' and not l.get('evidence')])
 def test_mining_code_leaves_sealed_files_alone(s):s.assertEqual(gate.sealed({f:(root/f).read_text(encoding='utf-8') for f in gate.MINERS}),[]);s.assertTrue(gate.sealed({'a.py':"open('harness/sealed_requests_2.json')"}))
class Reference(unittest.TestCase):
 A={**{f'box_0{i}':dict(type=2,authors={'Someone':'All'},categories=['props','containers'],polycount=900,download_count=i) for i in (1,2)},'fern':dict(type=2,categories=['plants','containers'],polycount=900,download_count=99),'huge':dict(type=2,categories=['tools'],polycount=9e6,download_count=9),'saw':dict(type=2,authors={'Someone':'All'},categories=['tools'],polycount=800,download_count=1),'hdri':dict(type=0,categories=['tools'],polycount=800,download_count=5)}
 def test_varied_choice(s):s.assertEqual(F.choose(s.A,9),['box_02','saw'])
 def test_refusals(s):
  with mock.patch.object(F.urllib.request,'urlopen',side_effect=AssertionError('opened')):
   for u in ('http://api.polyhaven.com/x','https://example.com/x','https://dl.polyhaven.org.example.com/x','file:///etc/passwd'):s.assertRaises(F.FetchError,F.get,u)
   for a in (['--asset','saw','--out',str(root/'docs')],['--count','16'],['--asset','saw'],['--out','x']):
    with s.assertRaises(SystemExit):F.main(a)
   s.assertRaises(F.FetchError,F.inside,root,'../x')
  s.assertNotIn('@',F.AGENT)
 def test_one_retry(s):
  n=[]
  def no(*a,**k):n.append(1);raise OSError('down')
  with mock.patch.object(F.urllib.request,'urlopen',no),mock.patch.object(F.time,'sleep',lambda t:0),s.assertRaises(F.FetchError):F.get('https://api.polyhaven.com/x')
  s.assertEqual(len(n),2)
 def web(s,body=b'abc',size=3):
  i=dict(blend={'1k':{'blend':dict(url='https://dl.polyhaven.org/a',size=size,md5=hashlib.md5(b'abc').hexdigest())}},gltf={});s.got=[]
  def get(u,limit=0):
   if 'api.' in u:return json.dumps(s.A if 'type=models' in u else i).encode()
   s.got.append(u);return body
  t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);s.tmp=pathlib.Path(t.name)
  for p in (mock.patch.object(F,'get',get),mock.patch.object(F.tempfile,'tempdir',t.name),mock.patch.object(F.time,'sleep',lambda n:0)):p.start();s.addCleanup(p.stop)
 def left(s):return list(s.tmp.rglob('*'))
 def test_a_study_leaves_nothing(s):
  s.web()
  with F.study(2) as d:s.assertEqual([p.read_bytes() for p in d.rglob('*.blend')],[b'abc']*2)
  s.assertEqual(s.left(),[])
  for e in (ValueError,KeyboardInterrupt,SystemExit):
   with s.assertRaises(e):
    with F.study(2) as d:s.assertTrue(list(d.rglob('*.blend')));raise e
   s.assertEqual(s.left(),[],e)
 def test_a_bad_download_leaves_nothing(s):
  s.web(b'xyz')
  with s.assertRaisesRegex(F.FetchError,'checksum'):
   with F.study(1):pass
  s.assertEqual(s.left(),[])
 def test_sizes_are_checked_first(s):
  for size in (F.MAX_FILE+1,F.MAX_ALL):
   s.web(size=size)
   with s.assertRaisesRegex(F.FetchError,'too large'):
    with F.study(2):pass
   s.assertEqual((s.got,s.left()),([],[]))
 def test_old_study_folders_are_swept(s):
  import os
  s.web();a,b,c=(s.tmp/n for n in (F.PREFIX+'old',F.PREFIX+'new','other'))
  for p in (a,b,c):p.mkdir()
  for p in (a,c):os.utime(p,(1,1))
  F.sweep();s.assertEqual(set(s.left()),{b,c})
 def test_one_asset(s):
  s.web();d=s.tmp/'scene';F.main(['--asset','saw','--out',str(d)]);s.assertEqual(len(list(d.rglob('*.blend'))),1);s.assertEqual(json.loads(next(d.rglob('*.source.json')).read_text())['license'],'CC0');s.assertRaises(SystemExit,F.main,['--asset','nothing','--out',str(d)])
 def test_blender_result_or_crash_deletes_the_props(s):
  for code in (0,1,'crash'):
   s.web();seen=[]
   def run(cmd,*a,**k):
    d=pathlib.Path(cmd[cmd.index('--dir')+1]);seen.append((len(list(d.rglob('*.blend'))),'--anonymous' in cmd))
    if code=='crash':raise app_guard.AppBlocked('opened meanwhile')
    return code,'assets 2'
   with mock.patch.object(toolbox,'find',lambda n:'blender'),mock.patch.object(app_guard,'check',lambda a:None),mock.patch.object(app_guard,'run',run):
    if code=='crash':
     with s.assertRaises(SystemExit):X.main(['--cc0','2','--out','y'])
    else:s.assertEqual(X.main(['--cc0','2','--out','y']),code)
   s.assertEqual((seen,s.left()),([(2,True)],[]))
 def test_no_binary_is_tracked(s):
  s.assertFalse(F.allowed(root/'docs'));s.assertTrue(F.allowed(root/'lab/local_ingest'));s.assertEqual(subprocess.run(['git','ls-files','lab/local_ingest'],cwd=root,capture_output=True,text=True).stdout,'')
 def test_summary_keeps_building_habits_only(s):
  o=lambda n,k:dict(name=n,objects=k,loose_parts=9,parts_large=1,parts_middle=3,parts_small=5,triangles=10,flat_faces=0,uv_layers=1,uv_outside_tile=0,texels_per_m_at_1k=5,texel_ratio_p90_p10=1,modifier_stacks=[['BEVEL','WEIGHTED_NORMAL']],bevel_modifiers=1,bevel_widths=1,custom_normals=1,scale_applied=True,gltf_maps=['a_arm_1k.jpg'],materials=[dict(principled=True,color='map',rough='map',metal='constant',normal='map',ao_in_color=False,packed=False,rough_spread=.2,rough_tag=True)])
  r=X.summary([o('a',1),o('b',3)]);s.assertEqual((r['stacks'],r['ranges']['objects'],r['packed_in_gltf'],r['three_part_sizes']),([[['BEVEL','WEIGHTED_NORMAL'],2]],[1,2.,3],1.,1.));b=json.loads((root/'harness/craft_baseline.json').read_text(encoding='utf-8'));s.assertEqual(set(b['summary']),set(r));s.assertFalse([k for k in b['summary'] if k in('colors','roughness','normal_strength','wear')])
 def test_no_blender_is_skipped_and_an_open_one_blocks(s):
  a=['--dir','x','--out','y']
  with mock.patch.object(toolbox,'find',lambda n:None),s.assertRaisesRegex(SystemExit,'SKIPPED'):X.main(a)
  with mock.patch.object(toolbox,'find',lambda n:'blender'),mock.patch.object(app_guard,'processes',lambda:[('UnrealEditor.exe',5)]),mock.patch.object(app_guard.subprocess,'Popen',side_effect=AssertionError('started')),s.assertRaisesRegex(SystemExit,'BLOCKED'):X.main(a)
if __name__=='__main__':unittest.main()
