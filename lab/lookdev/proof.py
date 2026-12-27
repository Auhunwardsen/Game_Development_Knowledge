"""Re-texture test: resolve a request, bake new materials onto the golden grenade and truck and onto a 15 cm toy copy of the truck, grade the files, draw the contact sheets. proof.py OUT [--px N] [--only grenade|truck|toy] [--quick] [--masks]
Texture size without --px: truck 2048 (at 1024 its relief in real meters is too flat for the normal check), grenade and toy 1024. --masks bakes the truck several times at 512 px and shows that dirt follows height, upward faces and cavities, and that turned masks fail.
exams/golden stays as it is; the results go to OUT. Without Blender this prints SKIPPED and exits 3. Exit 0 means that every check passed on every file."""
import copy,json,pathlib,struct,sys
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;R=HERE.parents[1];sys.path[:0]=[str(R/x) for x in('tools','exams','lab/fps_slice')]
import material_library as L,contact_sheet as C,grade_lookdev as G
GOLD=R/'exams/golden/fps_slice'
# style of a part in lab/fps_slice/assets.py: slot of the spec, and its own color where the slot color would be wrong
STYLE=dict(grenade=dict(olive=('body',None),yellow=('body',(186,152,48)),steel=('fuse',None),dark=('fuse',(156,154,152))),
 truck=dict(paint=('hull',None),paintdark=('trim',(74,75,56)),under=('trim',(52,52,51)),dark=('trim',(48,49,50)),steel=('trim',(96,95,92)),rim=('trim',(70,71,56)),tire=('tires',None),glass=('glass',None),lamp=('glass',(196,194,182)),red=('glass',(150,34,28))),
 toy=dict(paint=('hull',None),paintdark=('trim',(236,186,48)),under=('trim',(58,60,64)),dark=('trim',(58,60,64)),steel=('trim',(150,152,156)),rim=('trim',(236,186,48)),tire=('tires',(44,44,46)),glass=('glass',(92,148,186)),lamp=('glass',(232,226,196)),red=('glass',(226,120,40))))
JOBS=dict(grenade=('SK_FragGrenade','frag_grenade',1024,{}),truck=('SK_TacticalTruck','tactical_truck',2048,{}),toy=('SK_TacticalTruck','tactical_truck',1024,{'reality':'toy'}));TOY_LENGTH=.15 # file, asset, texture size, more keys of the request
def places(name,style):
 """Rectangles of the texture layout with the slot of each, for material_library.retexture."""
 import assets as A
 _,charts,at,ppm=A.layout(name);n=A.ASSETS[name]['tex'];out=[]
 for i,(c,_,st) in enumerate(charts):x,y,turn=at[i];w,h=(c[1],c[0]) if turn else c[:2];s,color=STYLE[style][st];e=1.5;out.append(dict(rect=[(x-e)/n,(y-e)/n,(x+w*ppm+e)/n,(y+h*ppm+e)/n],slot=s,color=color))
 return out
def request(k,px=None):n,asset,own,more=JOBS[k];return {'asset':asset,'genre':'tactical_fps','overrides':{'geometry.texture_px':int(px or own)},**more}
def resized(src,out,long):
 """A copy of a rigged .glb whose longest side is `long` meters: points, joints, bind poses and moves are scaled, everything else keeps its bytes."""
 from glb import Glb
 import contact_sheet as C
 k=long/float(max(C.box(src)));g=Glb(src);J=g.j;B=bytearray(g.bin);done=set()
 def scale(i,where=slice(None)):
  if i in done:return
  done.add(i);a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];n=dict(VEC3=3,MAT4=16)[a['type']];assert a['componentType']==5126 and not v.get('byteStride') and 'sparse' not in a;o=v.get('byteOffset',0)+a.get('byteOffset',0);x=np.frombuffer(bytes(B[o:o+a['count']*n*4]),'<f4').reshape(-1,n).copy();x[:,where]*=k;B[o:o+x.nbytes]=x.tobytes()
  if 'min' in a:a['min'],a['max']=x.min(0).tolist(),x.max(0).tolist()
 for m in J['meshes']:
  for p in m['primitives']:[scale(q['POSITION']) for q in (p['attributes'],*p.get('targets',[])) if 'POSITION' in q]
 for q in J.get('skins',[]):scale(q['inverseBindMatrices'],slice(12,15))
 for a in J.get('animations',[]):[scale(a['samplers'][c['sampler']]['output']) for c in a['channels'] if c['target']['path']=='translation']
 for n in J['nodes']:
  assert 'matrix' not in n
  if 'translation' in n:n['translation']=[float(x)*k for x in n['translation']]
 j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=bytes(B)+b'\0'*(-len(B)%4);pathlib.Path(out).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(b),0x004E4942)+b);return pathlib.Path(out)
def source(k,work):
 """The untextured input of a job: the golden file, or the small copy of it."""
 n=GOLD/f'{JOBS[k][0]}.glb'
 if k!='toy':return n
 d=pathlib.Path(work)/'toy_source';d.mkdir(parents=True,exist_ok=True);return resized(n,d/n.name,TOY_LENGTH)
def kept(a,b):
 """What must not change: nodes, skins, clips and the numbers behind them, vertex data, hulls and every triangle."""
 from glb import Glb
 a,b=Glb(a),Glb(b);bad=[];same=lambda i,j:np.array_equal(a.acc(i),b.acc(j))
 if a.nodes!=b.nodes:bad.append('nodes')
 for x,y in zip(a.j.get('skins',[]),b.j.get('skins',[])):bad+=[] if x['joints']==y['joints'] and same(x['inverseBindMatrices'],y['inverseBindMatrices']) else ['skin']
 X,Y=a.j.get('animations',[]),b.j.get('animations',[]);bad+=[] if [(v['name'],v['channels']) for v in X]==[(v['name'],v['channels']) for v in Y] and all(same(p[k],q[k]) for v,w in zip(X,Y) for p,q in zip(v['samplers'],w['samplers']) for k in('input','output')) else ['clips']
 for m,n in zip(a.j['meshes'],b.j['meshes']):
  p,Q=m['primitives'][0],n['primitives'];tri=lambda g,P:np.sort(np.concatenate([g.acc(q['indices']).reshape(-1,3).astype(np.int64) for q in P])@[1<<40,1<<20,1]);bad+=[] if all(q['attributes'].keys()==p['attributes'].keys() and all(same(v,q['attributes'][k]) for k,v in p['attributes'].items()) for q in Q) and np.array_equal(tri(a,m['primitives']),tri(b,Q)) else [m['name']]
 return bad
def surface(path,slot,n=40000):
 """The same n points on the drawn surface for every file of one model: height, how far the face looks up (-1 to 1), and texel place in 0 to 1."""
 import grade_lookdev as G
 L=G.Look(path);i=next(i for i,m in enumerate(L.mats()) if m['name']==slot);A=np.concatenate([p['area'] for p in L.prims[i]]);r=np.random.default_rng(5);k=r.choice(len(A),n,p=A/A.sum());a,b=r.random((2,n));z=a+b>1;a[z],b[z]=1-a[z],1-b[z];w=np.stack([1-a-b,a,b],1)[...,None];T=np.concatenate([p['t'] for p in L.prims[i]]);U=np.concatenate([L.g.acc(p['a']['TEXCOORD_0']).astype(float)[p['f']] for p in L.prims[i]]);M=np.concatenate([L.g.acc(p['a']['NORMAL']).astype(float)[p['f']] for p in L.prims[i]]);m=(M[k]*w).sum(1);low=min(p['t'][...,1].min() for P in L.prims.values() for p in P);return (T[k]*w).sum(1)[:,1]-low,m[:,1]/np.linalg.norm(m,axis=1),(U[k]*w).sum(1)
def orm(d,uv):
 from PIL import Image
 a=np.asarray(Image.open(next(pathlib.Path(d).glob('T_*_ORM.png')))).astype(float)/255;h,w=a.shape[:2];return a[np.floor(uv[:,1]%1*h).astype(int).clip(0,h-1),np.floor(uv[:,0]%1*w).astype(int).clip(0,w-1)]
WANT=dict(bottom=.6,top=.6,cavity=.5) # least correlation between what a mask adds and where it should be; own starting points, between the right and the turned masks below
def direction(kind,on,off,glb,slot,grime_height):
 """How well the roughness that one mask adds follows its direction. on, off: folders of two bakes that differ only in that mask. Returns (correlation, mean added, passed)."""
 y,up,uv=surface(glb,slot);a,b=orm(on,uv),orm(off,uv);add=a[:,1]-b[:,1];keep=(a[:,2]<.5)&(b[:,2]<.5);x=dict(bottom=(1-y/grime_height).clip(0,1) if grime_height else y*0,top=((up-.5)/.4).clip(0,1),cavity=((1-a[:,0]-.25)/.6).clip(0,1))[kind][keep];add=add[keep];c=float(np.corrcoef(x,add)[0,1]) if x.std()>1e-6 and add.std()>1e-6 else 0.;return round(c,3),round(float(add.mean()),4),c>=WANT[kind] and bool(add.mean()>.0005)
def masks(out,k='truck',slot='hull',px=512):
 """Paired bakes with the same seed: each mask on and off, then the turned masks, which must fail."""
 import resolve_spec as S
 out=pathlib.Path(out);spec=L.plain(S.resolve(request(k,px)));src=source(k,out);name=spec['slots'][slot]['material_name'];H=spec['reality_alignment']['fabrication']['slots'][slot]['grime_height_m'];R=places(JOBS[k][0],k);rep={}
 def bake(tag,off=(),turn=None):
  q=copy.deepcopy(spec);[t.update({f'wear_{m}':0 for m in off}) for t in q['reality_alignment']['fabrication']['slots'].values()];L.retexture(src,q,out/tag,px,R,True,turn);return out/tag
 on=bake('all_on');done=on/src.name # points come from a finished file: there the faces are sorted by slot
 for m in WANT:rep[m]=dict(zip(('follows','added','passed'),direction(m,on,bake('no_'+m,[m]),done,name,H)))
 for t,M in(('upside_down',('bottom','top')),('sideways',('bottom','top')),('inside_out',('cavity',))):
  d=bake(t,(),t)
  for m in M:rep[f'{m}_{t}']=dict(zip(('follows','added','passed'),direction(m,d,bake(f'{t}_no_{m}',[m],t),done,name,H)))
 good=all(rep[m]['passed'] for m in WANT) and not any(v['passed'] for m,v in rep.items() if m not in WANT);(out/'masks.json').write_text(json.dumps(dict(model=k,slot=slot,px=px,limits=WANT,results=rep,proven=good),indent=1)+'\n')
 for m,v in rep.items():print(' follows' if v['passed'] else ' does not follow',m,v)
 return good
def run(out,px=None,only=None,quick=False):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);import resolve_spec as S;rep={}
 for k,(name,*_) in JOBS.items():
  if only and k!=only:continue
  d=out/k;d.mkdir(exist_ok=True);q=request(k,px);tagged=S.resolve(q);src=source(k,out);(d/'request.json').write_text(json.dumps(q,indent=1)+'\n');(d/'resolved_spec.json').write_text(json.dumps(tagged,indent=1,sort_keys=True)+'\n');made=L.retexture(src,tagged,d,rects=places(name,k),quick=quick);g=G.report(d/f'{name}.glb',tagged);g['unchanged_apart_from_materials']=kept(src,d/f'{name}.glb') or 'yes';g['bake'],g['scale']=made['seconds'],made['scale'];(d/'report.json').write_text(json.dumps(g,indent=1)+'\n');s=C.sheet(d/f'{name}.glb',out/f'sheet_{k}.png',256 if quick else 512,16 if quick else 64,spec=tagged);g['sheet']=s;(d/'report.json').write_text(json.dumps(g,indent=1)+'\n');rep[k]=g;print(k,made['seconds'],s['camera'],s['seconds'])
  for c,v in g['checks'].items():print(' PASS' if v['passed'] else ' FAIL',c,v['value'])
  print(' unchanged apart from materials:',g['unchanged_apart_from_materials'],'| left to detail textures:',', '.join(f"{x['slot']} {x['layer']} {x['width_m']*1000:g} mm" for x in g['scale']['detail_handoff']) or 'nothing',flush=True)
 return all(v['passed'] for g in rep.values() for v in g['checks'].values()) and all(g['unchanged_apart_from_materials']=='yes' for g in rep.values()) and bool(rep)
if __name__=='__main__':
 a=sys.argv[1:]
 if not a or a[0].startswith('-'):raise SystemExit(__doc__)
 try:L.blender()
 except FileNotFoundError as e:print(e);raise SystemExit(3)
 opt=lambda k,z:a[a.index(k)+1] if k in a else z
 ok=masks(pathlib.Path(a[0])/'masks') if '--masks' in a else run(a[0],opt('--px',None),opt('--only',None),'--quick' in a);raise SystemExit(not ok)
