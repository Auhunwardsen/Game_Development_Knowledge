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
if __name__=='__main__':unittest.main()
