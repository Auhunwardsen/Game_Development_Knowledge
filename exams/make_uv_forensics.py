"""Small .glb files with packed UV charts and a resolved spec, plus broken twins, for grade_uv_forensics.py. NumPy only, no Blender. Usage: make_uv_forensics.py OUT SEED
uv_unique: boxes and tubes, every chart with its own place. uv_mirrored: copies that share charts on purpose (mirrored, one tile further, or with other triangles). uv_tiling: a master material, first UV set tiles, second one is packed. uv_hero: one material declared as sharper than the rest.
Each fault is sized from the limits of its own brief, so a twin is really broken under every brief."""
import json,pathlib,sys
import numpy as np
from make_lookdev import write
def grid(n,m):
 """Points of the unit square and triangles, n by m cells."""
 q=np.stack(np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,m+1)),-1).reshape(-1,2);k=np.arange((n+1)*(m+1)).reshape(m+1,n+1);a,b,c,d=(x.ravel() for x in(k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]));return q,np.r_[np.c_[a,b,c],np.c_[a,c,d]]
def box(o,size,n=3,**k):
 """Six charts: points, triangles, unit square, real width and height."""
 C=[]
 for a in range(3):
  for s in(0,1):b,c=[(1,2),(2,0),(0,1)][a];q,f=grid(n,n);v=np.zeros((len(q),3));v[:,a]=s;v[:,b]=q[:,0] if s else 1-q[:,0];v[:,c]=q[:,1];C.append(dict(v=np.array(o)+v*size,f=f,q=q,w=size[b],h=size[c],n=n,**k))
 return C
def tube(o,r,h,s=8,**k):q,f=grid(s,2);a=-2*np.pi*q[:,0];return [dict(v=np.array(o)+np.c_[r*np.cos(a),h*q[:,1],r*np.sin(a)],f=f,q=q,w=2*s*r*np.sin(np.pi/s),h=h,n=s,**k)]
def pack(C,gap):
 """Rows of charts with exactly this gap and half of it at the edge, as large as they fit. Sets at (corner), k (scale) and row of each chart."""
 o=sorted(range(len(C)),key=lambda i:-C[i]['h']*C[i]['c'])
 def fit(k):
  x=y=gap/2;top=0;P={};row=0
  for i in o:
   w,h=C[i]['w']*C[i]['c']*k,C[i]['h']*C[i]['c']*k
   if x+w>1-gap/2 and x>gap/2:x=gap/2;y+=top+gap;top=0;row+=1
   if x+w>1-gap/2 or y+h>1-gap/2:return None
   P[i]=(x,y,row);x+=w+gap;top=max(top,h)
  return P
 lo,hi=0.,1e3
 for _ in range(50):
  m=(lo+hi)/2
  if fit(m):lo=m
  else:hi=m
 for i,(x,y,r) in fit(lo).items():C[i].update(at=np.array([x,y]),k=lo*C[i]['c'],row=r)
def uv(c):return c['at']+c['q']*[c['w']*c['k'],c['h']*c['k']]
def neighbor(C,r):
 """A chart with another one to its left, which can be moved toward it."""
 return C[int(r.choice([i for i,c in enumerate(C) if any(d['row']==c['row'] and d['at'][0]<c['at'][0] for d in C)]))]
def squash(C,b):
 """One column of cells becomes far too narrow, on as many charts as three times the allowed share needs."""
 g=b['geometry'];area=lambda c:c['w']*c['h'];C=sorted((c for c in C if c['mat']==0),key=area,reverse=True);want=max(.003,3*g['uv_stretch_area_share_max'])*sum(map(area,C));got=0;thin=max(6,3*g['uv_stretch_face_max'])
 for j in(1,0):
  for c in C:
   if got>=want:return
   n=c['n'];w=c.setdefault('cols',np.ones(n));w[j]=1/thin;x=np.r_[0,np.cumsum(w)]/w.sum();c['q']=np.c_[x[np.round(c['q0'][:,0]*n).astype(int)],c['q'][:,1]];got+=area(c)/n
def save(path,b,C,F=None):
 """All charts of a material in one primitive, plus a far level with useless UVs and a hull, both to be left out."""
 P=[]
 for i in sorted({c['mat'] for c in C}):
  V=[];f=[];U=[];T=[];o=0
  for c in C:
   if c['mat']==i:V.append(c['v']);f.append(c['f']+o);U.append(uv(c)+c.get('tile',0));T.append(c.get('uv0',U[-1]));o+=len(c['v'])
  P.append(dict(material=i,f=np.concatenate(f),POSITION=np.concatenate(V),TEXCOORD_0=np.concatenate(T),**(dict(TEXCOORD_1=np.concatenate(U)) if 'uv0' in C[0] else {})))
 n=b['geometry']['texture_px'];pic=n<=512 and 'uv0' not in C[0];M=[dict(name=s['material_name'],pbrMetallicRoughness=dict(roughnessFactor=.7,**(dict(baseColorTexture=dict(index=0)) if pic else {}))) for s in b['slots'].values()]
 write(path,[('SK_Demo_LOD0',P),('SK_Demo_LOD1',[dict(p,TEXCOORD_0=p['TEXCOORD_0']*0) for p in P]),('UCX_SK_Demo',[dict(f=P[0]['f'],POSITION=P[0]['POSITION'])])],M,[('BC',np.full((n,n,3),120,np.uint8))] if pic else ())
def parts(b,r):
 C=[];lim=b['geometry']['uv_density_ratio_max']
 for i in range(b['boxes']):C+=box((i*.8,0,0),r.uniform(.15,.6,3),mat=i%len(b['slots']))
 for i in range(b['tubes']):C+=tube((i*.8,1,0),r.uniform(.03,.12),r.uniform(.2,.6),mat=0)
 for c in C:c.update(c=lim**r.uniform(-.25,.25),q0=c['q'])
 return C
def unique(path,b,r,F=None):
 C=parts(b,r);g=b['geometry'];n=g['texture_px'];px=max(g['uv_padding_px_min'],g['uv_padding_ratio']*n)
 if F=='one_chart_too_coarse':A=np.array([c['w']*c['h']*(c['mat']==0) for c in C]);A/=A.sum();c=C[int(r.choice(np.flatnonzero((A>.005)&(A<.25))))];c['c']=g['uv_density_ratio_max']**-.25/(1.3*g['uv_density_ratio_max'])
 if F=='undeclared_hero_chart':A=np.array([c['w']*c['h']*(c['mat']==0) for c in C]);A/=A.sum();c=C[int(r.choice(np.flatnonzero((A>.005)&(A<.25))))];c['c']=1.3*g['uv_density_ratio_max']**1.25
 if 'hero' in b:next(c for c in C if c['mat']==1)['c']=b['hero']*g['uv_density_ratio_max']**1.25
 pack(C,0 if F=='zero_padding' else (px+.02)/n)
 if F=='gap_two_texels_short':neighbor(C,r)['at'][0]-=2/n
 if F=='charts_overlap_by_three_texels':neighbor(C,r)['at'][0]-=(px+3)/n
 if F=='border_too_near':
  for c in C:c['at'][int(b['boxes'])%2]-=.75*px/2/n
 if F=='stretched_face':squash(C,b)
 if F=='face_without_uv_area': # one corner moves to the middle of the diagonal of its cell
  c=max(C,key=lambda c:min(c['w'],c['h']));w=c['n']+1;i=w+1;c['q']=c['q'].copy();c['q'][i+1]=(c['q'][i]+c['q'][i+w+1])/2
 save(path,b,C)
def mirrored(path,b,r,F=None):
 C=parts(b,r);n=b['geometry']['texture_px'];pack(C,(max(b['geometry']['uv_padding_px_min'],b['geometry']['uv_padding_ratio']*n)+.02)/n);D=[];K=[c for c in C if c['mat']==0];spoil=int(r.integers(b['copies']))
 for j in range(b['copies']):
  for i,c in enumerate(K):
   d=dict(c,v=c['v']*[-1 if j%2==0 else 1,1,1]+[0,0,2+2*j],f=c['f'][:,::-1] if j%2==0 else c['f'])
   if j==1:d['tile']=np.array([1,0]) # a copy moved by one whole tile
   if i<6 and j==0:q,f=grid(5,5);a,x,y=c['v'][0],c['v'][3]-c['v'][0],c['v'][12]-c['v'][0];d.update(v=(a+q[:,:1]*x+q[:,1:]*y)*[-1,1,1]+[0,0,2],f=f[:,::-1],q=q) # the same flat faces with other triangles
   if F and j==spoil and i<6:
    if F=='copy_shifted_two_texels':d['at']=c['at']+[2/n,0]
    else:d['v']=d['v']*1.15
   D.append(d)
 save(path,b,C+D)
def tiling(path,b,r,F=None):
 C=[];g=b['geometry'];n=g['texture_px'];px=max(g['uv_padding_px_min'],g['uv_padding_ratio']*n);t=b['tiles_per_meter']
 for i in range(b['boxes']):C+=box((3*i,0,0),r.uniform(.8,2.4,3),mat=i%len(b['slots']),c=1.)
 pack(C,0 if F=='second_set_without_padding' else (px+.02)/n)
 for i,c in enumerate(C):c['uv0']=c['q']*[c['w']*t,c['h']*t]*([2*g['uv_stretch_face_max'],1] if F=='tiles_stretched' and i<6 else 1)
 if F=='second_set_overlaps':neighbor(C,r)['at'][0]-=(px+3)/n
 save(path,b,C)
MAKE=dict(uv_unique=unique,uv_mirrored=mirrored,uv_tiling=tiling,uv_hero=unique)
# texture sizes; least padding in texels; stretch: 95% point, face, share; density
STYLE=dict(tactical=([1024,2048],2,1.5,2.5,.001,1.25),stylized=([1024,2048],2,1.5,2.5,.001,1.5),virtual=([2048,4096],2,1.5,2.5,.001,1.5),retro=([128,256],2,2,4,.01,2),toy=([512,1024],2,1.5,2.5,.001,1.25))
def briefs(seed):
 r=np.random.default_rng([seed,91]);B={}
 for k in MAKE:
  s=str(r.choice(list(STYLE)));n,px,p95,face,share,den=STYLE[s];two=k!='uv_mirrored';names=['wall','trim'] if k=='uv_tiling' else ['body','screen'] if k=='uv_hero' else ['body','grip'];names=names[:1+(k=='uv_hero' or two and r.random()<.5)]
  B[k]=dict(style=s,material_mode='master_material_blend' if k=='uv_tiling' else 'single_asset_orm',slots={x:dict(material_name=f'M_Demo_{x}') for x in names},boxes=int(r.integers(2,5)),tubes=int(r.integers(1,3)),copies=int(r.integers(1,4)),tiles_per_meter=round(float(r.uniform(.4,1.5)),2),
   geometry=dict(texture_px=int(r.choice(n)),uv_sets_required=['TEXCOORD_0','TEXCOORD_1'] if k=='uv_tiling' else ['TEXCOORD_0'],uv_padding_ratio=.0078125,uv_padding_px_min=px,uv_shared_charts='identical_parts',uv_stretch_p95_max=p95,uv_stretch_face_max=face,uv_stretch_area_share_max=share,uv_density_ratio_max=den,uv_density_override_slots=['screen'] if k=='uv_hero' else None),**(dict(hero=round(float(r.uniform(1.3,1.8)),2)) if k=='uv_hero' else {}))
 return B
def main(O,seed,only=None):
 import grade_uv_forensics as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'uv_forensics.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,93]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
