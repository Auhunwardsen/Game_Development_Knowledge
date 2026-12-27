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
  for seed in range(8):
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
if __name__=='__main__':unittest.main()
