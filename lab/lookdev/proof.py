"""Re-texture test: resolve a request, bake new materials onto the golden grenade and truck, grade the files, draw both contact sheets. proof.py OUT [--px 1024] [--only grenade] [--quick]
exams/golden stays as it is; the results go to OUT. Without Blender this prints SKIPPED and exits 3. Exit 0 means that every check passed on both files."""
import json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent;R=HERE.parents[1];sys.path[:0]=[str(R/x) for x in('tools','exams','lab/fps_slice')]
import material_library as L,contact_sheet as C,grade_lookdev as G
GOLD=R/'exams/golden/fps_slice'
# style of a part in lab/fps_slice/assets.py: slot of the spec, and its own color where the slot color would be wrong
STYLE=dict(grenade=dict(olive=('body',None),yellow=('body',(186,152,48)),steel=('fuse',None),dark=('fuse',(156,154,152))),
 truck=dict(paint=('hull',None),paintdark=('trim',(74,75,56)),under=('trim',(52,52,51)),dark=('trim',(48,49,50)),steel=('trim',(96,95,92)),rim=('trim',(70,71,56)),tire=('tires',None),glass=('glass',None),lamp=('glass',(196,194,182)),red=('glass',(150,34,28))))
JOBS=dict(grenade=('SK_FragGrenade','frag_grenade'),truck=('SK_TacticalTruck','tactical_truck'))
def places(name,style):
 """Rectangles of the texture layout with the slot of each, for material_library.retexture."""
 import assets as A
 _,charts,at,ppm=A.layout(name);n=A.ASSETS[name]['tex'];out=[]
 for i,(c,_,st) in enumerate(charts):x,y,turn=at[i];w,h=(c[1],c[0]) if turn else c[:2];s,color=STYLE[style][st];e=1.5;out.append(dict(rect=[(x-e)/n,(y-e)/n,(x+w*ppm+e)/n,(y+h*ppm+e)/n],slot=s,color=color))
 return out
def request(asset,px):return {'asset':asset,'genre':'tactical_fps','overrides':{'geometry.texture_px':px}}
def kept(a,b):
 """What must not change: nodes, skins, clips and the numbers behind them, vertex data, hulls and every triangle."""
 import numpy as np
 from glb import Glb
 a,b=Glb(a),Glb(b);bad=[];same=lambda i,j:np.array_equal(a.acc(i),b.acc(j))
 if a.nodes!=b.nodes:bad.append('nodes')
 for x,y in zip(a.j.get('skins',[]),b.j.get('skins',[])):bad+=[] if x['joints']==y['joints'] and same(x['inverseBindMatrices'],y['inverseBindMatrices']) else ['skin']
 X,Y=a.j.get('animations',[]),b.j.get('animations',[]);bad+=[] if [(v['name'],v['channels']) for v in X]==[(v['name'],v['channels']) for v in Y] and all(same(p[k],q[k]) for v,w in zip(X,Y) for p,q in zip(v['samplers'],w['samplers']) for k in('input','output')) else ['clips']
 for m,n in zip(a.j['meshes'],b.j['meshes']):
  p,Q=m['primitives'][0],n['primitives'];tri=lambda g,P:np.sort(np.concatenate([g.acc(q['indices']).reshape(-1,3).astype(np.int64) for q in P])@[1<<40,1<<20,1]);bad+=[] if all(q['attributes'].keys()==p['attributes'].keys() and all(same(v,q['attributes'][k]) for k,v in p['attributes'].items()) for q in Q) and np.array_equal(tri(a,m['primitives']),tri(b,Q)) else [m['name']]
 return bad
def run(out,px=1024,only=None,quick=False):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);import resolve_spec as S;rep={}
 for k,(name,asset) in JOBS.items():
  if only and k!=only:continue
  d=out/k;d.mkdir(exist_ok=True);q=request(asset,px);tagged=S.resolve(q);(d/'request.json').write_text(json.dumps(q,indent=1)+'\n');(d/'resolved_spec.json').write_text(json.dumps(tagged,indent=1,sort_keys=True)+'\n');made=L.retexture(GOLD/f'{name}.glb',tagged,d,rects=places(name,k),quick=quick);g=G.report(d/f'{name}.glb',tagged);g['unchanged_apart_from_materials']=kept(GOLD/f'{name}.glb',d/f'{name}.glb') or 'yes';g['bake']=made['seconds'];(d/'report.json').write_text(json.dumps(g,indent=1)+'\n');s=C.sheet(d/f'{name}.glb',out/f'sheet_{k}.png',256 if quick else 512,16 if quick else 64);g['sheet']=s;(d/'report.json').write_text(json.dumps(g,indent=1)+'\n');rep[k]=g;print(k,made['seconds'],s['seconds'])
  for c,v in g['checks'].items():print(' PASS' if v['passed'] else ' FAIL',c,v['value'])
  print(' unchanged apart from materials:',g['unchanged_apart_from_materials'])
 return all(v['passed'] for g in rep.values() for v in g['checks'].values()) and all(g['unchanged_apart_from_materials']=='yes' for g in rep.values()) and bool(rep)
if __name__=='__main__':
 a=sys.argv[1:]
 if not a or a[0].startswith('-'):raise SystemExit(__doc__)
 try:L.blender()
 except FileNotFoundError as e:print(e);raise SystemExit(3)
 opt=lambda k,z:a[a.index(k)+1] if k in a else z
 raise SystemExit(not run(a[0],int(opt('--px',1024)),opt('--only',None),'--quick' in a))
