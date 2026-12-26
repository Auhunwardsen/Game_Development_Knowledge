"""Small textured .glb files with a resolved spec, plus broken twins, for grade_lookdev.py. NumPy only, no Blender. Usage: make_lookdev.py OUT SEED
Pictures: lookdev_orm (painted, metal, polymer or tire, and glass slots on one texture set), lookdev_smooth (glass and a plastic toy), lookdev_master (a wall with two UV sets and masks in vertex color)."""
import io,json,pathlib,struct,sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
SIDES=[(a,s) for a in range(3) for s in (0,1)]
def box(lo,hi,cut=1):
 """Six separate faces: points, triangles and a 0 to 1 square on each face."""
 V=[];F=[];Q=[];lo,hi=np.array(lo,float),np.array(hi,float);g=np.linspace(0,1,cut+1)
 for a,s in SIDES:
  b,c=[(1,2),(2,0),(0,1)][a];u,v=(x.ravel() for x in np.meshgrid(g,g));p=np.zeros((len(u),3));p[:,a]=s;p[:,b]=u;p[:,c]=v;n=cut+1;k=np.array([i+j*n for j in range(cut) for i in range(cut)]);f=np.r_[np.c_[k,k+1,k+n+1],np.c_[k,k+n+1,k+n]];F.append((f if s else f[:,::-1])+sum(map(len,V)));V.append(lo+p*(hi-lo));Q.append(np.c_[u,v])
 return np.concatenate(V),np.concatenate(F),np.concatenate(Q)
def write(path,nodes,materials,pictures=()):
 """nodes: (name, [dict(material, f, attributes by glTF name)]). materials: glTF dicts. pictures: (name, array), texture i uses picture i."""
 J=dict(asset=dict(version='2.0',generator='gdk look-dev exam'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=[],meshes=[],materials=materials,accessors=[],bufferViews=[]);B=bytearray()
 def view(d):o=len(B);B.extend(d+b'\0'*(-len(d)%4));J['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(d)));return len(J['bufferViews'])-1
 def acc(a,ct):
  J['accessors'].append(dict(bufferView=view(a.tobytes()),componentType=ct,count=a.size if ct==5125 else len(a),type='SCALAR' if ct==5125 else f'VEC{a.shape[1]}',**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if ct==5126 else {})));return len(J['accessors'])-1
 for name,P in nodes:
  J['meshes'].append(dict(primitives=[dict(attributes={k:acc(np.asarray(v,'<f4'),5126) for k,v in p.items() if k.isupper()},indices=acc(np.asarray(p['f'],'<u4'),5125),**({} if p.get('material') is None else dict(material=p['material']))) for p in P]));J['nodes'].append(dict(name=name,mesh=len(J['meshes'])-1))
 for n,a in pictures:b=io.BytesIO();Image.fromarray(a).save(b,'PNG',compress_level=1);J.setdefault('images',[]).append(dict(name=n,mimeType='image/png',bufferView=view(b.getvalue())));J.setdefault('textures',[]).append(dict(source=len(J['images'])-1))
 X=sorted({e for m in materials for e in m.get('extensions',{})})
 if X:J['extensionsUsed']=X
 J['buffers']=[dict(byteLength=len(B))];j=json.dumps(J).encode();j+=b' '*(-len(j)%4);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))
q8=lambda x:np.clip(np.round(x),0,255).astype(np.uint8)
def field(r,n,s,M):
 """Soft noise with mean 0 and spread 1 on the texels of M, at most 1.9 away from 0."""
 x=gaussian_filter(r.normal(size=(n,n)),s,mode='wrap');x=(x-x[M].mean())/x[M].std();x=x.clip(-1.9,1.9);return x/x[M].std()
def asset(path,b,r,F=None):
 S=b['slots'];n=b['geometry']['texture_px'];K=list(S);cw,ch=n//6,n//len(K);pad=3;bc=np.full((n,n,3),90.);ro=np.full((n,n),.5);me=np.zeros((n,n));nm=np.dstack([np.full((n,n),128.)]*2+[np.full((n,n),255.)]);P=[];ao=np.full((n,n),1.);inside=np.zeros((n,n),bool)
 for i,k in enumerate(K):
  t=S[k];v,f,q=box((-.3+.05*i,.25*i,-.2),(.3-.05*i,.25*i+.25,.2));col=np.repeat(np.arange(6),4);uv=np.c_[(col*cw+pad+q[:,0]*(cw-2*pad))/n,(i*ch+pad+q[:,1]*(ch-2*pad))/n];P.append(dict(material=i,f=f,POSITION=v,TEXCOORD_0=uv))
  yy,xx=np.mgrid[:n,:n];cell=(yy//ch).clip(0,len(K)-1)==i;use=cell&(xx<6*cw);M=use&(xx%cw>=pad)&(xx%cw<cw-pad)&(yy%ch>=pad)&(yy%ch<ch-pad);inside|=M;lo,hi=t['roughness_range'];mid=(lo+hi)/2;g=field(r,n,r.uniform(3,5),M);sd=t['roughness_std_min'];amp=min(sd*r.uniform(1.25,1.5),(hi-lo)/3.6) if sd else 0.
  ro[cell]=(mid+amp*g)[cell];ao[cell]=(.75+.1*g)[cell];metal=t['metallic']==1;me[cell]=metal;base=np.array(b['colors'][k],float);bc[cell]=(base*(1+.03*g[...,None]))[cell].clip(33,236)
  if t['wear_exposes_metal'] and not metal:w=use&((xx%cw-pad<1)|(cw-pad-1-xx%cw<1));bc[w]=(176,174,170);me[w]=1;ro[w]=.35
  if t['normal_required']:h=field(r,n,1.2,M);gy,gx=np.gradient(h);nn=np.dstack([-gx*.09,gy*.09,np.ones_like(h)]);nn/=np.linalg.norm(nn,axis=2,keepdims=True);nm[cell]=((nn+1)*127.5)[cell]
  if F in('flat_roughness','varies_only_outside_the_islands') and k==b['spoil']:ro[cell]=mid if F[0]=='f' else np.where(M,mid,mid+.15*np.sin(xx*2.))[cell]
  if F=='white_noise_roughness' and k==b['spoil']:ro[cell]=(mid+amp*r.normal(size=(n,n)).clip(-2,2)*1.1)[cell]
  if F=='flat_normal' and k==b['spoil']:nm[cell]=(128,128,255)
  if F=='black_albedo' and not metal:bc[cell&(me<.5)]*=20/max(20,base.mean())
  if F=='metal_baked_black' and metal:bc[cell]=0
  if F=='polished_to_a_mirror' and k=='glass':ro[cell]=.02
  if F=='toy_with_bare_metal' and k=='shell':me[cell]=1;bc[cell]=180
  if F=='paper_white_toy' and k=='shell':bc[cell]=250
 orm=np.dstack([ao*255,ro*255,me*255])
 if F=='roughness_and_metal_swapped':orm=orm[...,[0,2,1]]
 if F=='metal_at_128':orm[...,2]=128
 pic=lambda i:dict(index=i);M=[dict(name=S[k]['material_name'],pbrMetallicRoughness=dict(baseColorTexture=pic(0),metallicRoughnessTexture=pic(1)),normalTexture=pic(2),occlusionTexture=pic(1)) for k in K];i=K.index(b['spoil']) if 'spoil' in b else 0
 if F=='color_factor_darkens':[m['pbrMetallicRoughness'].update(baseColorFactor=[.02,.02,.02,1]) for m,k in zip(M,K) if S[k]['metallic']==0]
 if F=='metal_factor_half':[m['pbrMetallicRoughness'].update(metallicFactor=.5) for m in M]
 if F=='roughness_factor_polishes':M[i]['pbrMetallicRoughness']['roughnessFactor']=.3
 if F=='slot_without_material':M[i]['name']='Material.001'
 if F=='see_through_glass':M[K.index('glass')]['extensions']=dict(KHR_materials_transmission=dict(transmissionFactor=1.))
 # a lower level with useless UVs and a hull without a material: both must be left out of the measurements
 low=[dict(p,TEXCOORD_0=p['TEXCOORD_0']*0) for p in P];v,f,_=box((-.3,0,-.2),(.3,.25*len(K),.2));write(path,[('SK_Demo_LOD0',P),('SK_Demo_LOD1',low),('UCX_SK_Demo',[dict(f=f,POSITION=v)])],M,[('BC',q8(bc)),('ORM',q8(orm)),('N',q8(nm))])
def master(path,b,r,F=None):
 """Wall blocks. UV0 tiles by the size in meters, UV1 gives every face its own place, vertex color holds three masks."""
 P=[];n=b['blocks'];side=int(np.ceil(np.sqrt(6*n)))
 for i in range(n):
  w,h,d=r.uniform(.8,2.,3);v,f,q=box((2*i,0,0),(2*i+w,h,d),6);k=np.repeat(np.arange(6),49)+6*i;size=np.array([(h,d),(h,d),(d,w),(d,w),(w,h),(w,h)])[np.repeat(np.arange(6),49)];uv0=q*size*b['tiles_per_meter'];uv1=(np.c_[k%side,k//side]+.04+q*.92)/side;x=np.stack([.5+.45*np.sin(v@r.normal(size=3)*2.5+r.uniform(0,6)) for _ in range(3)],1)
  p=dict(material=0,f=f,POSITION=v,TEXCOORD_0=uv0,TEXCOORD_1=uv1,COLOR_0=x)
  if F=='missing_second_uv':del p['TEXCOORD_1']
  if F=='second_uv_is_a_scaled_copy':p['TEXCOORD_1']=uv0*.07+[.1,.2]
  if F=='mask_in_second_color':p.update(COLOR_0=np.ones_like(x),COLOR_1=x)
  if F=='grey_mask':p['COLOR_0']=x[:,[0,0,0]]
  P.append(p)
 m=dict(name=b['slots']['wall']['material_name'],pbrMetallicRoughness=dict(roughnessFactor=.8,metallicFactor=0.))
 if b['mask_mode']:m.update(alphaMode='MASK',alphaCutoff=.5)
 if F=='translucent_blend':m['alphaMode']='BLEND'
 if F=='transmission':m['extensions']=dict(KHR_materials_transmission=dict(transmissionFactor=.5))
 write(path,[('SM_Wall',P)],[m])
MAKE=dict(lookdev_orm=asset,lookdev_smooth=asset,lookdev_master=master)
# class: roughness range, least spread, color range, metal, bare metal on edges, share of metal allowed, normal map needed
CLASS=dict(painted=([.45,.8],.03,[30,240],0,True,.5,True),metal=([.25,.6],.03,None,1,False,1.,True),tire=([.8,1.],.02,[34,80],0,False,.005,True),polymer=([.6,.85],.02,[30,240],0,False,.005,True),glass=([.1,.25],0.,[30,240],0,False,.005,False),toy=([.25,.5],0.,[30,240],0,False,.005,False))
def slot(c,name):R,sd,al,me,wear,share,nor=CLASS[c];return {'class':c,'material_name':name,'roughness_rule':'varied' if sd else 'smooth_intentional','roughness_range':R,'roughness_std_min':sd,'metallic':me,'metal_share_max':share,'f0_srgb_min':140,'wear_exposes_metal':wear,'albedo_srgb':al,'normal_required':nor,'blend_mode':'OPAQUE'}
def briefs(seed):
 r=np.random.default_rng([seed,71]);u=lambda a,b:int(r.integers(a,b));G=lambda **k:dict(dict(uv_sets_required=['TEXCOORD_0'],uv_sets_max=2,mask_channels_required=False,mask_source=None,blend_modes_allowed=['OPAQUE','MASK','BLEND']),**k)
 third=str(r.choice(['tire','polymer']));C=dict(body='painted',fittings='metal',**{third:third},glass='glass');paint=[u(60,170) for _ in range(3)];grey=u(150,215)
 one=dict(material_mode='single_asset_orm',geometry=G(texture_px=192),slots={k:slot(c,f'M_Demo_{k}') for k,c in C.items()},colors={'body':paint,'fittings':[grey,grey-u(0,8),grey-u(0,14)],third:[u(42,60)]*3,'glass':[40,46,52]},spoil=str(r.choice(['body','fittings',third])))
 toy=dict(material_mode='single_asset_orm',geometry=G(texture_px=96),slots=dict(shell=slot('toy','M_Toy_shell'),glass=slot('glass','M_Toy_glass')),colors=dict(shell=[u(150,220),u(50,120),u(40,90)],glass=[44,50,58]))
 wall=dict(material_mode='master_material_blend',geometry=G(uv_sets_required=['TEXCOORD_0','TEXCOORD_1'],uv_sets_max=4,mask_channels_required=True,mask_source='COLOR_0',blend_modes_allowed=['OPAQUE','MASK']),slots=dict(wall=dict(material_name='MI_Wall',blend_mode='OPAQUE')),blocks=u(2,5),tiles_per_meter=round(float(r.uniform(.4,1.5)),2),mask_mode=bool(r.random()<.5))
 return dict(lookdev_orm=one,lookdev_smooth=toy,lookdev_master=wall)
def main(O,seed,only=None):
 import grade_lookdev as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'lookdev.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,73]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
