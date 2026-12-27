"""Grade the materials of one finished .glb against its resolved_spec.json. grade_lookdev.py FILE.glb SPEC.json [--save FILE]; exit 1 when a check fails.
Reads only those two files, with NumPy, SciPy and Pillow; shares no code with the tool that bakes the textures.
Each slot of the spec is one material. 20,000 points, spread by real area over the most detailed level (nodes named UCX_, _LOD1 and lower are skipped), are read from the maps as an engine reads them: material factors, vertex color, texture offset, scale and wrap count.
single_asset_orm: slots_and_maps, blend_modes, uv_sets, albedo_range, metal_reflectance, metal_on_or_off, roughness_level, roughness_varies, roughness_not_noise, normal_has_detail. master_material_blend: slots_and_maps, blend_modes, uv_sets, mask_channels.
Reported, never judged: how roughness and metal follow edges (corners of the mesh) and dark cavities.
 Cannot prove: that it looks good, that wear sits in believable places, that the normal map shows something meaningful (one-pixel noise passes) or has the right green direction, that a master material in the engine really uses the second UV set and the masks, that UV islands do not overlap, emissive color, or how any engine draws it. A mask in COLOR_0 is multiplied into the base color by glTF viewers and by Godot, so the engine needs its own material."""
import io,json,pathlib,re,sys
import numpy as np
from PIL import Image
from glb import Glb
ORM=['slots_and_maps','blend_modes','uv_sets','albedo_range','metal_reflectance','metal_on_or_off','roughness_level','roughness_varies','roughness_not_noise','normal_has_detail'];MASTER=['slots_and_maps','blend_modes','uv_sets','mask_channels']
N=20000;SOLID='KHR_materials_transmission','KHR_materials_volume','KHR_materials_diffuse_transmission';OTHER='KHR_materials_unlit','KHR_materials_pbrSpecularGlossiness' # see-through materials; materials that do not use these maps
def plain(x):
 """Drop the source tags of a resolved spec; a plain spec stays as it is."""
 if isinstance(x,dict):return plain(x['value']) if set(x)=={'value','source','from'} else {k:plain(v) for k,v in x.items()}
 return [plain(v) for v in x] if isinstance(x,list) else x
lin=lambda c:np.where(c<=.04045,c/12.92,((np.maximum(c,.04045)+.055)/1.055)**2.4)
srgb=lambda l:255*np.where(l<=.0031308,l*12.92,1.055*np.maximum(l,.0031308)**(1/2.4)-.055)
cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
r3=lambda x:round(float(x),3)
class Look:
 """The drawn triangles of each material, and its maps read at points of the surface."""
 def __init__(s,path):
  s.g=g=Glb(path);s.pics={};s.prims={};s.low=set();s.bare=[];W=g.world()
  for i,n in enumerate(g.nodes):
   name=n.get('name','')
   if 'mesh' not in n or re.match('U(CX|BX|SP|CP)_',name):continue
   for p in g.j['meshes'][n['mesh']]['primitives']:
    m=p.get('material');assert p.get('mode',4)==4,f'{name} is not made of triangles'
    if m is None:s.bare.append(name);continue
    if re.search(r'_LOD[1-9]',name):s.low.add(m);continue
    a=p['attributes'];v=g.acc(a['POSITION']).astype(float)@W[i][:3,:3].T+W[i][:3,3];f=g.acc(p['indices']).reshape(-1,3).astype(int) if 'indices' in p else np.arange(len(v)).reshape(-1,3);t=v[f]
    s.prims.setdefault(m,[]).append(dict(a=a,f=f,t=t,area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2,name=name))
 def mats(s):return s.g.j.get('materials',[])
 def picture(s,t):
  x=s.g.j['textures'][t['index']];i=x['source']
  if i not in s.pics:
   v=s.g.j['bufferViews'][s.g.j['images'][i]['bufferView']];o=v.get('byteOffset',0);im=Image.open(io.BytesIO(s.g.bin[o:o+v['byteLength']]));assert im.mode in('RGB','RGBA','L','P'),f'picture mode {im.mode}';s.pics[i]=np.asarray(im.convert('RGB'))
  return s.pics[i],s.g.j['samplers'][x['sampler']] if 'sampler' in x else {}
 def texel(s,t,U):
  """Row and column in the picture for every point."""
  im,k=s.picture(t);x=t.get('extensions',{}).get('KHR_texture_transform',{});assert not x.get('rotation'),'turned textures are not supported';j=x.get('texCoord',t.get('texCoord',0));assert U.get(j) is not None,f'the mesh lacks TEXCOORD_{j}'
  u=U[j]*x.get('scale',[1,1])+np.array(x.get('offset',[0,0]),float);assert np.isfinite(u).all(),'broken UVs';h,w=im.shape[:2];q=np.empty((len(u),2),int)
  for c,(n,m) in enumerate(((w,'wrapS'),(h,'wrapT'))):m=k.get(m,10497);z=u[:,c];z=z.clip(0,1) if m==33071 else 1-abs(z%2-1) if m==33648 else z%1;q[:,c]=np.floor(z*n).clip(0,n-1)
  return im,q[:,1],q[:,0]
 def slot(s,mi,mask=False):
  """Area-weighted samples: luminance as sRGB, roughness, metal, tilt of the normal in degrees, occlusion."""
  P=s.prims[mi];m=s.mats()[mi];pb=m['pbrMetallicRoughness'];A=np.concatenate([p['area'] for p in P]);assert A.sum()>0,'no surface';r=np.random.default_rng(1);k=r.choice(len(A),N,p=A/A.sum());a,b=r.random((2,N,1));z=(a+b>1).ravel();a[z],b[z]=1-a[z],1-b[z];w=np.stack([1-a-b,a,b],1)
  def att(n,d=None):
   L=[s.g.acc(p['a'][n]).astype(float)[p['f']] if n in p['a'] else d and np.full((*p['f'].shape,len(d)),d,float) for p in P]
   return None if any(x is None for x in L) else (np.concatenate([x[...,:3] for x in L])[k]*w).sum(1)
  U={i:att(f'TEXCOORD_{i}') for i in range(4)};im,y,x=s.texel(pb['baseColorTexture'],U);c=lin(im[y,x]/255)*np.array(pb.get('baseColorFactor',[1]*4)[:3])*(1 if mask else att('COLOR_0',[1,1,1]));o,y,x=s.texel(pb['metallicRoughnessTexture'],U);q=o[y,x]/255
  R=dict(L=srgb((c@[.2126,.7152,.0722]).clip(0,1)),ro=(q[:,1]*pb.get('roughnessFactor',1)).clip(0,1),me=(q[:,2]*pb.get('metallicFactor',1)).clip(0,1),at=(y,x),size=o.shape[:2],P=(np.concatenate([p['t'] for p in P])[k]*w).sum(1),V=np.concatenate([p['t'] for p in P]))
  if 'normalTexture' in m:n,y,x=s.texel(m['normalTexture'],U);t=n[y,x]/127.5-1;R['len']=np.linalg.norm(t,axis=1);t[:,:2]*=m['normalTexture'].get('scale',1);R.update(tilt=np.degrees(np.arctan2(np.hypot(t[:,0],t[:,1]),t[:,2])))
  if 'occlusionTexture' in m:n,y,x=s.texel(m['occlusionTexture'],U);R['ao']=n[y,x,0]/255
  # more points for texel neighbors: roughness 3 texels apart, only where the surface uses both
  k=r.choice(len(A),4*N,p=A/A.sum());a,b=r.random((2,4*N,1));z=(a+b>1).ravel();a[z],b[z]=1-a[z],1-b[z];w=np.stack([1-a-b,a,b],1);U={i:att(f'TEXCOORD_{i}') for i in range(4)};o,y,x=s.texel(pb['metallicRoughnessTexture'],U);R['cover']=np.zeros(o.shape[:2],bool);R['cover'][y,x]=1;R['orm']=o;return R
def lag(R,paint,k=3):
 M=R['cover']&(R['orm'][...,2]<128) if paint else R['cover'];x=R['orm'][...,1].astype(float);p=((M[:,k:]&M[:,:-k],x[:,k:],x[:,:-k]),(M[k:]&M[:-k],x[k:],x[:-k]));a=np.concatenate([v[m] for m,v,_ in p]);b=np.concatenate([v[m] for m,_,v in p]);return (float(np.corrcoef(a,b)[0,1]) if len(a)>=200 and a.std()>0 and b.std()>0 else None),len(a)
def follows(R):
 """Difference between edge and open surface, and between cavity and open surface, in standard deviations. Only a report."""
 from scipy.spatial import cKDTree
 V=R['V'];u,i=np.unique(np.round(V.reshape(-1,3)/1e-5).astype(np.int64),axis=0,return_inverse=True);f=i.reshape(-1,3);n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]);l=np.linalg.norm(n,axis=1);k=l>1e-14;f,n=f[k],n[k]/l[k,None];e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);w=np.tile(np.arange(len(f)),3);o=np.lexsort((e[:,1],e[:,0]));e,w=e[o],w[o];j=np.flatnonzero((e[1:]==e[:-1]).all(1));E=u[e[j[(n[w[j]]*n[w[j+1]]).sum(1)<.94]]]*1e-5;out={};d=lambda x,a,b:r3((x[a].mean()-x[b].mean())/x.std()) if x.std()>1e-4 and a.any() and b.any() else 0.
 if len(E):r=np.random.default_rng(3);L=np.linalg.norm(E[:,1]-E[:,0],axis=1);q=r.choice(len(E),N,p=L/L.sum());t=r.random((N,1));D,_=cKDTree(E[q,0]*(1-t)+E[q,1]*t).query(R['P']);a,b=D<=np.percentile(D,20),D>=np.percentile(D,60);out.update(edge_roughness=d(R['ro'],a,b),edge_metal=d(R['me'],a,b))
 if 'ao' in R:c=R['ao']<.5;out.update(cavity_roughness=d(R['ro'],c,~c),cavity_share=r3(c.mean()))
 return out
def measure(path,spec):
 """Rows of (check, value, limit, passed), and the samples behind them."""
 S=plain(spec);G,T=S['geometry'],S['slots'];master=S['material_mode']=='master_material_blend';O=[];L=None;R={};find={};need_mask=master or G.get('mask_channels_required')
 names=MASTER if master else ORM+['mask_channels']*bool(need_mask)
 try:L=Look(path)
 except Exception as e:return [(c,f'unreadable: {type(e).__name__} {e}'[:120],'a readable .glb',False) for c in names],{}
 def slots():
  bad=[] if T else ['the spec has no slots'];M=[m.get('name') for m in L.mats()]
  for k,t in T.items():
   n=t['material_name'];i=[i for i,x in enumerate(M) if x==n and i in L.prims]
   if len(i)!=1:bad.append(f'{k}: {len(i)} drawn materials named {n}');continue
   find[k]=i[0];m=L.mats()[i[0]];pb=m.get('pbrMetallicRoughness',{});bad+=[f'{k}: {e}' for e in m.get('extensions',{}) if e in OTHER]
   if not master:bad+=[f'{k}: no {w}' for w,x in (('base color map',pb.get('baseColorTexture')),('roughness and metal map',pb.get('metallicRoughnessTexture')),('normal map',m.get('normalTexture') or not t['normal_required'])) if not x]
  for i in (set(L.prims)|L.low)-set(find.values()):bad.append(f'material {M[i]} is not in the spec')
  bad+=[f'{n} has no material' for n in L.bare];return bad or {k:max(L.picture(L.mats()[i]['pbrMetallicRoughness']['baseColorTexture'])[0].shape) if not master else 'found' for k,i in find.items()},'exactly one drawn material per slot with its maps, and none outside the spec',not bad
 def blend():
  ok=G['blend_modes_allowed'];bad=[]
  for i in set(L.prims)|L.low:
   m=L.mats()[i];a=m.get('alphaMode','OPAQUE');own=next((T[k]['blend_mode'] for k,j in find.items() if j==i),None);bad+=[f"{m.get('name')}: {a}"] if a not in ok or a=='BLEND'!=own else [];bad+=[f"{m.get('name')}: {e}" for e in m.get('extensions',{}) if e in SOLID and own!='BLEND']
  return bad or 'ok',f"alphaMode in {ok}, BLEND only for slots that ask for it, no transmission",not bad and bool(L.prims)
 def uvs():
  need,top=G['uv_sets_required'],G['uv_sets_max'];bad=[];V={}
  for k,p in [(k,p) for k,i in find.items() for p in L.prims[i]]:
   a=p['a'];n=sum(x.startswith('TEXCOORD_') for x in a);bad+=[f'{k}: no {u}' for u in need if u not in a]+([f'{k}: {n} UV sets'] if top and n>top else [])
   for u in need:
    if u in a:
     t=L.g.acc(a[u]).astype(float)[p['f']];z=float(abs(cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum()/2)
     if not z>1e-6:bad.append(f'{k}: {u} covers no area')
     elif u!='TEXCOORD_0' and 'TEXCOORD_0' in a:x=np.c_[L.g.acc(a['TEXCOORD_0']).astype(float),np.ones(len(L.g.acc(a[u])))];y=L.g.acc(a[u]).astype(float);d=y-x@np.linalg.lstsq(x,y,rcond=None)[0];e=float(np.sqrt((d**2).sum(1).mean())/max(np.ptp(y,axis=0).max(),1e-9));V[k]=min(V.get(k,9.),r3(e));bad+=[f'{k}: {u} is only a moved or scaled copy of TEXCOORD_0 ({e:.3f})'] if e<.02 else []
  return bad or V or 'ok',f'{need} on every mesh, at most {top}; further sets differ from the best fitted copy of the first by 0.02 of their span',not bad and bool(find)
 def masks():
  src=G.get('mask_source');V={};bad=[]
  if src not in('COLOR_0','texture'):return f'mask_source is {src!r}','COLOR_0 or texture',False
  for k,i in find.items():
   if src=='COLOR_0':
    if any('COLOR_0' not in p['a'] for p in L.prims[i]):bad.append(f'{k}: no COLOR_0');continue
    c=np.concatenate([L.g.acc(p['a']['COLOR_0']).astype(float)[:,:3] for p in L.prims[i]])
   else:
    q=[j for j,x in enumerate(L.g.j.get('images',[])) if 'mask' in x.get('name','').lower()];assert q,'no picture named mask';L.g.j.setdefault('textures',[]).append(dict(source=q[0]));c=L.picture(dict(index=len(L.g.j['textures'])-1))[0].reshape(-1,3)/255
   sd=c.std(0);own=[x for x in range(3) if sd[x]>=.05 and all((c[:,x]-c[:,y]).std()>=.05 for y in range(x))];V[k]=sd.round(3).tolist();bad+=[f'{k}: spread {V[k]}, {len(own)} separate masks'] if len(own)<2 else []
  return bad or V,f'{src}: at least two of R, G and B with a spread of 0.05 and different from each other',not bad and bool(find)
 def every(f,limit):
  """One measurement per slot; a slot that the rule does not cover returns None."""
  def run():
   assert find and len(find)==len(T),'a slot has no material';V={};bad=[]
   for k,i in find.items():
    if k not in R:R[k]=L.slot(i,bool(need_mask))
    x=f(T[k],R[k])
    if x:V[k]=x[0];bad+=[] if x[1] else [k]
   return dict(V,failed=bad) if bad else V or 'not asked for by the spec',limit,not bad
  return run
 paint=lambda t:t['metallic']==0 and t['metal_share_max']>.005
 def part(t,R):x=R['ro'][R['me']<.5] if paint(t) else R['ro'];return x if len(x)>=200 else R['ro']
 def albedo(t,R):
  if t['albedo_srgb'] is None:return None
  d=R['L'][R['me']<.5]
  if len(d)<200:return 'no non-metal surface',False
  lo,hi=t['albedo_srgb'];m,out=float(np.median(d)),float(((d<min(30,lo))|(d>max(240,hi))).mean());return [round(m,1),r3(out)],lo<=m<=hi and out<=.05
 def f0(t,R):
  on=R['me']>=.5
  if t['metallic']==1:x=float(np.median(R['L'][on])) if on.sum()>=200 else 0.;return round(x,1),x>=t['f0_srgb_min']
  return (lambda x:(round(x,1),x>=110))(float(np.median(R['L'][on]))) if on.sum()>=20 else None
 def metal(t,R):half=float(((R['me']>.15)&(R['me']<.85)).mean());on=float((R['me']>=.5).mean());return [r3(half),r3(on)],half<=.02 and (on>=.9 if t['metallic']==1 else on<=t['metal_share_max'])
 def level(t,R):x=part(t,R);lo,hi=t['roughness_range'];a,m,b=(float(q) for q in np.percentile(x,(5,50,95)));e=1e-6+.5/255;return [r3(a),r3(m),r3(b)],lo-e<=m<=hi+e and a>=lo-.05-e and b<=hi+.05+e
 def spread(t,R):x=float(part(t,R).std());return (round(x,4),x>=t['roughness_std_min']) if t['roughness_rule']=='varied' or t['roughness_std_min']>0 else None
 def smooth(t,R):
  if t['roughness_rule']!='varied' or t['roughness_std_min']<=0 or part(t,R).std()<t['roughness_std_min']:return None
  x,n=lag(R,paint(t));return ('too few texels',False) if x is None else (r3(x),x>=.3)
 def normal(t,R):
  if not t['normal_required']:return None
  if 'tilt' not in R:return 'no normal map',False
  a=R['tilt'];m,o,ok=float(a.mean()),float((a>1).mean()),float(((abs(R['len']-1)<.15)&(a<90)).mean());return [round(m,2),r3(o),r3(ok)],m>=.6 and o>=.1 and ok>=.95
 F=dict(slots_and_maps=slots,blend_modes=blend,uv_sets=uvs,mask_channels=masks,
  albedo_range=every(albedo,'[median, share outside 30 to 240] of the non-metal surface: median inside albedo_srgb, share at most 0.05'),
  metal_reflectance=every(f0,'median base color of the metal: f0_srgb_min or brighter on metal slots, 110 where paint is worn off'),
  metal_on_or_off=every(metal,'[half metal, metal]: at most 0.02 half metal; metal slots at least 0.9 metal, others at most metal_share_max'),
  roughness_level=every(level,'[5%, median, 95%]: median inside roughness_range, the others within 0.05 of it; painted slots without their bare metal'),
  roughness_varies=every(spread,'standard deviation at least roughness_std_min on the visible surface'),
  roughness_not_noise=every(smooth,'texels 3 apart correlate by at least 0.3'),
  normal_has_detail=every(normal,'[mean tilt, share over 1 degree, share of valid normals]: at least 0.6 degrees, 0.1 and 0.95'))
 for c in names:
  try:v,l,ok=F[c]()
  except Exception as e:v,l,ok=f'unreadable: {type(e).__name__} {e}'[:120],'a readable, complete file',False
  O.append((c,v,l,bool(ok)))
 return O,R
def grade(path,spec):return measure(path,spec)[0]
def report(path,spec):
 """The checks plus what is only reported: where roughness and metal follow edges and cavities."""
 O,R=measure(path,spec);return dict(checks={c:dict(value=v,limit=l,passed=k) for c,v,l,k in O},reported={k:follows(x) for k,x in R.items()})
GRADE=dict(lookdev_orm=grade,lookdev_smooth=grade,lookdev_master=grade);EXT=dict.fromkeys(GRADE,'.glb')
FAULTS=dict(
 lookdev_orm=dict(flat_roughness='roughness_varies',varies_only_outside_the_islands='roughness_varies',white_noise_roughness='roughness_not_noise',black_albedo='albedo_range',color_factor_darkens='albedo_range',flat_normal='normal_has_detail',metal_baked_black='metal_reflectance',roughness_and_metal_swapped='metal_on_or_off',metal_at_128='metal_on_or_off',metal_factor_half='metal_on_or_off',roughness_factor_polishes='roughness_level',slot_without_material='slots_and_maps'),
 lookdev_smooth=dict(polished_to_a_mirror='roughness_level',toy_with_bare_metal='metal_on_or_off',paper_white_toy='albedo_range',see_through_glass='blend_modes'),
 lookdev_master=dict(missing_second_uv='uv_sets',second_uv_is_a_scaled_copy='uv_sets',translucent_blend='blend_modes',transmission='blend_modes',mask_in_second_color='mask_channels',grey_mask='mask_channels'))
if __name__=='__main__':
 a=sys.argv[1:]
 if len(a)<2:raise SystemExit(__doc__)
 r=report(a[0],json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')))
 for c,v in r['checks'].items():print('PASS' if v['passed'] else 'FAIL',c,v['value'],'| needs',v['limit'])
 for k,v in r['reported'].items():print('report',k,v)
 if '--save' in a:pathlib.Path(a[a.index('--save')+1]).write_text(json.dumps(r,indent=1)+'\n')
 raise SystemExit(not all(v['passed'] for v in r['checks'].values()))
