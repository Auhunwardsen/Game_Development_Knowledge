"""Seed-driven procedural materials, baked onto the UVs of a finished .glb and written back into it.
material_library.py IN.glb SPEC.json OUTDIR [--px N] [--slots SLOTS.json]     (runs itself in Blender's Python, found by exams/toolbox.py)
SPEC is a resolved spec, tagged or plain. Each slot becomes one material (material_name); all slots share the pictures T_*_BC, T_*_ORM (R occlusion, G roughness, B metal) and T_*_N (tangent space, +Y).
T_*_MaskMap.png is the Unity mask map (R metal, G occlusion, B detail 128, A 255 minus roughness). glTF has no place for it, so it stays a separate file: import it as linear data.
SLOTS says which faces belong to which slot: [{"rect":[u0,v0,u1,v1],"slot":"body","color":[r,g,b]}] in glTF UVs, color optional. Without it, the materials of IN.glb must already carry the names of the spec or of its slots.
Three scales: occlusion darkens cavities; smudges, dirt and worn edges; fine bump and roughness. Knobs per slot: seed, wear, grime, tint_srgb. Wear 0 exposes no metal.
Color, metal and roughness are baked through Emission, because a color bake turns metal black. Only materials, pictures and face lists change in the .glb: points, rig, clips, sockets, UCX_ hulls and detail levels stay byte for byte.
Same input, seed and Blender build give the same pictures on the CPU. On another machine expect differences of a few steps of 255."""
import json,pathlib,re,struct,subprocess,sys,time,zlib
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'exams'))
from glb import Glb
METAL=(176,174,170);DUST=(104,92,72)
# color in sRGB, where the roughness sits in its range (0 to 1), depth of the fine bump in texels, pattern of the bump
PRESETS=dict(
 tactical_metal=dict(color=(182,180,176),level=.42,bump=.42,pattern='brushed'),
 tactical_polymer=dict(color=(58,59,56),level=.5,bump=.55,pattern='stipple'),
 painted_military=dict(color=(98,100,68),level=.5,bump=.6,pattern='cast'),
 rubber_tire=dict(color=(50,49,48),level=.5,bump=.5,pattern='cast'),
 reflective_glass=dict(color=(42,48,53),level=.33,bump=0.,pattern=None),
 toy_plastic=dict(color=(196,62,44),level=.4,bump=0.,pattern=None),
 stylized_matte=dict(color=(150,132,104),level=.5,bump=0.,pattern=None))
class LookError(ValueError):pass
def plain(x):
 if isinstance(x,dict):return plain(x['value']) if set(x)=={'value','source','from'} else {k:plain(v) for k,v in x.items()}
 return [plain(v) for v in x] if isinstance(x,list) else x
lin=lambda c:[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in (float(v)/255 for v in c)]
def png(p,a):
 """8-bit PNG; Blender's Python has no Pillow. a: rows from the top, 3 or 4 channels."""
 h,w,c=a.shape;ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d));pathlib.Path(p).write_bytes(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,8,{3:2,4:6}[c],0,0,0))+ch(b'IDAT',zlib.compress(np.c_[np.zeros((h,1),'u1'),a.reshape(h,-1)].tobytes(),6))+ch(b'IEND',b''))
def mask_map(orm):return np.ascontiguousarray(np.dstack([orm[...,2],orm[...,0],np.full(orm.shape[:2],128,'u1'),255-orm[...,1]]))
# ---- which faces belong to which slot
def drawn(g):
 """(node, primitive) of everything an engine draws; collision hulls are left alone."""
 return [(n,p) for n in g.nodes if 'mesh' in n and not n.get('name','').startswith(('UCX_','UBX_','USP_','UCP_')) for p in g.j['meshes'][n['mesh']]['primitives']]
def faces(g,p):return g.acc(p['indices']).reshape(-1,3).astype(int) if 'indices' in p else np.arange(g.j['accessors'][p['attributes']['POSITION']]['count']).reshape(-1,3)
def assign(g,p,spec,rects):
 """Slot number and color row (-1: the slot's own color) of every face."""
 T=spec['slots'];K=list(T);f=faces(g,p)
 if not rects:
  n=g.j['materials'][p['material']]['name'] if 'material' in p else None;k=[i for i,s in enumerate(K) if n in (s,T[s]['material_name'])]
  if not k:raise LookError(f'material {n!r} is not a slot of the spec; give a slots file')
  return np.full(len(f),k[0]),np.full(len(f),-1)
 if 'TEXCOORD_0' not in p['attributes']:raise LookError('a drawn mesh has no UVs')
 c=g.acc(p['attributes']['TEXCOORD_0'])[f].mean(1);s=np.full(len(f),-1);q=s.copy()
 for i,r in enumerate(rects):
  if r['slot'] not in K:raise LookError(f"slots file names {r['slot']!r}, the spec has {K}")
  a,b,c_,d=r['rect'];m=(s<0)&(c[:,0]>=a)&(c[:,0]<=c_)&(c[:,1]>=b)&(c[:,1]<=d);s[m]=K.index(r['slot']);q[m]=i if r.get('color') else -1
 if (s<0).any():raise LookError(f'{(s<0).sum()} faces lie in no rectangle of the slots file')
 return s,q
# ---- Blender: shaders and bakes
def surface(name,t,size,grain,rects_used):
 """One procedural material that ends in plain sockets: base color, roughness and metal, bump."""
 import bpy
 k=PRESETS[t['preset']];metal=t['metallic']==1;wear,grime=float(t['wear'] or 0),float(t['grime'] or 0);lo,hi=t['roughness_range'];varied=t['roughness_rule']=='varied' and t['roughness_std_min']>0;flat=k['bump']==0 and not varied;m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();sock=bpy.types.NodeSocket
 def nd(kind,**o):
  x=N.new('ShaderNode'+kind);[setattr(x,a,v) for a,v in o.items()];return x
 def put(v,s):
  if isinstance(v,sock):L.new(v,s)
  else:s.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and s.type=='RGBA' else v
 def ma(op,a,b=0.,clamp=False):x=nd('Math',operation=op,use_clamp=clamp);put(a,x.inputs[0]);put(b,x.inputs[1]);return x.outputs[0]
 add=lambda a,b:ma('ADD',a,b);mul=lambda a,b:ma('MULTIPLY',a,b);sub=lambda a,b:ma('SUBTRACT',a,b)
 def ramp(v,a,b):x=nd('MapRange',clamp=True);put(v,x.inputs[0]);x.inputs[1].default_value=a;x.inputs[2].default_value=b;return x.outputs[0]
 def mix(f,a,b,kind='MIX'):x=nd('Mix',data_type='RGBA',blend_type=kind);put(f,x.inputs[0]);put(a,x.inputs[6]);put(b,x.inputs[7]);return x.outputs[2]
 def space(stretch=(1,1,1)):
  x=nd('Mapping');L.new(nd('TexCoord').outputs['Object'],x.inputs[0]);x.inputs['Location'].default_value=[float(v) for v in np.random.default_rng([int(t['seed']),17]).uniform(-40,40,3)*size];x.inputs['Scale'].default_value=stretch;return x.outputs[0]
 co=space()
 def noise(step,detail=3,at=None):
  """Noise with features about `step` meters wide, moved to mean 0 and spread about 1."""
  x=nd('TexNoise');L.new(at or co,x.inputs['Vector']);x.inputs['Scale'].default_value=1/step;x.inputs['Detail'].default_value=detail;return mul(sub(x.outputs[0],.5),13.)
 big,mid,fine=noise(size/5),noise(max(size/22,grain*2),4),noise(grain,1)
 # large scale: cavities, from the occlusion picture that was baked first
 a=nd('TexImage');a.image=bpy.data.images['ao'];cav=ma('SUBTRACT',1.,a.outputs['Color'],True)
 # middle scale: worn edges (a rounded normal differs from the real one near corners) and dirt
 bv=nd('Bevel',samples=8);bv.inputs['Radius'].default_value=max(size*.009,grain*.8);dt=nd('VectorMath',operation='DOT_PRODUCT');L.new(bv.outputs[0],dt.inputs[0]);L.new(nd('NewGeometry').outputs['Normal'],dt.inputs[1]);edge=mul(ramp(sub(1.,dt.outputs['Value']),.004,.16),ramp(cav,.62,.42))
 if wear>0 and not flat: # chips along corners, and a few scuffs on open surface; at wear 0 the mask does not exist
  T=1.25-1.1*wear**.6;worn=ma('MAXIMUM',ramp(mul(edge,ma('MAXIMUM',add(.75,mul(mid,.2)),0.)),T,T+.08),ramp(sub(add(mul(noise(size/34,8,space((1.,1.,.55))),.85),mul(big,.55)),mul(cav,2.)),2.85-1.3*wear,2.95-1.3*wear))
 else:worn=0.
 dirt=mul(ma('ADD',ramp(cav,.25,.85),mul(ramp(add(big,mul(mid,.45)),.55,1.9),.6),True),grime) if not flat else 0.
 own=t['tint_srgb'] or k['color'];col=nd('Attribute',attribute_name='part_color');base=mix(col.outputs['Alpha'],lin(own),col.outputs['Color']) if rects_used else mix(0.,lin(own),lin(own))
 shade=1. if t['preset']=='reflective_glass' else ma('MAXIMUM',ma('SUBTRACT',1.,mul(cav,.22)),.6)
 if not flat:tone=add(1.,add(mul(big,.03),mul(mid,.03)));shade=mul(shade,tone)
 rough=lo+k['level']*(hi-lo);me=1. if metal else 0.;edge_rough=None
 if varied:
  amp=max(t['roughness_std_min']*1.35,(hi-lo)*.13);rough=add(rough,mul(add(add(mul(big,.75),mul(mid,.6)),mul(fine,.22)),amp));rough=add(rough,mul(dirt,amp*1.1))
  if not isinstance(worn,float):rough=sub(rough,mul(worn,amp*1.3 if metal else amp))
  rough=ma('MINIMUM',ma('MAXIMUM',rough,lo+.01),hi-.01)
 elif not flat:rough=add(rough,mul(big,.01))
 grey=nd('RGBToBW');L.new(base,grey.inputs[0]);dark=ma('DIVIDE',lin([150 if metal else 34]*3)[0],grey.outputs[0]);x=nd('VectorMath',operation='SCALE');L.new(base,x.inputs[0]);put(ma('MINIMUM',ma('MAXIMUM',shade,dark),1.12),x.inputs['Scale']);base=x.outputs[0] # darkening stops at sRGB 34, or 150 on metal, where it would leave the lawful range
 if not flat:base=mix(dirt,base,mix(.45,lin(own),lin(METAL if metal else DUST))) if not metal else base
 if not isinstance(worn,float):
  if t['wear_exposes_metal'] and not metal:base=mix(worn,base,lin(METAL));me=worn;rough=add(mul(rough,sub(1.,worn)),mul(worn,.36))
  elif not metal:y=nd('VectorMath',operation='SCALE');L.new(base,y.inputs[0]);put(add(1.,mul(worn,.35)),y.inputs['Scale']);base=y.outputs[0]
 # small scale: bump about the size of a few texels, so the picture can hold it; lower where those texels are big, or a truck would look hammered
 bump=None
 if k['bump'] and t['normal_required']:
  if k['pattern']=='brushed':h=add(mul(noise(grain*.8,1,space((.06,.06,1.))),.8),mul(fine,.25))
  elif k['pattern']=='stipple':v=nd('TexVoronoi');L.new(co,v.inputs['Vector']);v.inputs['Scale'].default_value=1/(grain*1.1);h=add(mul(v.outputs['Distance'],-2.6),mul(fine,.3))
  else:h=add(add(mul(fine,.75),mul(noise(grain*2.6,2),.9)),mul(mid,.2))
  if not isinstance(worn,float):h=sub(h,mul(worn,1.5))
  b=nd('Bump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=grain/5*k['bump']*.2*min(1.,max(.3,(.004/grain)**.35));L.new(h,b.inputs['Height']);bump=b.outputs[0]
 j=nd('CombineColor');put(rough,j.inputs[0]);put(me,j.inputs[1]);E=nd('Emission');E.inputs['Strength'].default_value=1.;D=nd('BsdfDiffuse')
 if bump:L.new(bump,D.inputs['Normal'])
 out=nd('OutputMaterial');return m,dict(color=(base,E),data=(j.outputs[0],E),normal=(None,D)),out
def bake(g,spec,rects,px,quick=False):
 """Bakes level 0 at px and returns color, ORM and normal pictures (rows from the top) and seconds."""
 import bpy
 V=[];C=[];S=[];Q=[];U=[];M=[];o=0;W=g.world()
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n or n.get('name','').startswith(('UCX_','UBX_','USP_','UCP_')) or re.search('_LOD[1-9]',n.get('name','')):continue
  for p in g.j['meshes'][n['mesh']]['primitives']:
   a=p['attributes'];f=faces(g,p);s,q=assign(g,p,spec,rects)
   if 'TEXCOORD_0' not in a or 'NORMAL' not in a:raise LookError(n.get('name','')+' needs UVs and normals')
   V.append(g.acc(a['POSITION']).astype(float)@W[i][:3,:3].T+W[i][:3,3]);M.append(g.acc(a['NORMAL']).astype(float)@W[i][:3,:3].T);U.append(g.acc(a['TEXCOORD_0']).astype(float));C.append(f+o);S.append(s);Q.append(q);o+=len(V[-1])
 V,M,U,F,S,Q=map(np.concatenate,(V,M,U,C,S,Q));ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2;keep=ar>1e-14;F,S,Q,ar=F[keep],S[keep],Q[keep],ar[keep]
 uv=U[F].copy();z=np.rint(uv*16384).astype(np.int64);_,first,back=np.unique(np.sort(z[:,:,0]+(z[:,:,1]<<24),axis=1),axis=0,return_index=True,return_inverse=True);twin=first[back.ravel()]!=np.arange(len(F));uv[twin,:,0]+=1. # parts that share one chart: only the first copy is baked
 d=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];dens=float(np.sqrt((abs(d[0][:,0]*d[1][:,1]-d[0][:,1]*d[1][:,0])/2)[~twin].sum()/ar[~twin].sum())*px);size=float(np.ptp(V,axis=0).max());B=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.seed=0;sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False;sc.world=bpy.data.worlds.new('w')
 me=bpy.data.meshes.new('bake');me.from_pydata(B(V).tolist(),[],F.tolist());k=uv.reshape(-1,2);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.c_[k[:,0],1-k[:,1]].astype('f').ravel());me.shade_smooth();me.normals_split_custom_set_from_vertices(B(M).tolist())
 if rects:
  col=np.array([[*lin(r['color']),1.] if r.get('color') else [0.]*4 for r in rects]+[[0.]*4],'f')[Q];me.color_attributes.new('part_color','FLOAT_COLOR','CORNER').data.foreach_set('color',np.repeat(col,3,0).ravel())
 ob=bpy.data.objects.new('bake',me);sc.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True);sec={};margin=max(4,px//128)
 def run(mats,key,kind,samples,linear=True,**kw):
  im=bpy.data.images.new(key,px,px);im.colorspace_settings.name='Non-Color' if linear else 'sRGB'
  for m in mats:t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;t.name='target';m.node_tree.nodes.active=t
  sc.cycles.samples=samples;t0=time.time();bpy.ops.object.bake(type=kind,margin=margin,margin_type='EXTEND',use_clear=True,**kw);sec[key]=round(time.time()-t0,1);a=np.empty(px*px*4,'f');im.pixels.foreach_get(a)
  for m in mats:m.node_tree.nodes.remove(m.node_tree.nodes['target'])
  return np.round(a.reshape(px,px,4)[::-1,:,:3].clip(0,1)*255).astype('u1')
 # occlusion first, on one plain material: four times faster than under the procedural ones, and the shaders then read it
 p=bpy.data.materials.new('plain');p.use_nodes=True;me.materials.append(p);sc.world.light_settings.distance=size*spec['ao_distance_fraction'];ao=run([p],'ao','AO',16 if quick else 64)
 K=list(spec['slots']);me.materials.clear();made=[surface(k_,spec['slots'][k_],size,5/dens,bool(rects)) for k_ in K];[me.materials.append(x[0]) for x in made];me.polygons.foreach_set('material_index',S);me.update()
 def show(what):
  for m,ways,out in made:
   src,sh=ways[what]
   if src:m.node_tree.links.new(src,sh.inputs['Color'])
   m.node_tree.links.new(sh.outputs[0],out.inputs['Surface'])
  return [x[0] for x in made]
 n=2 if quick else 8;color=run(show('color'),'color','EMIT',n,False);data=run(show('data'),'data','EMIT',n);nor=run(show('normal'),'normal','NORMAL',n,normal_space='TANGENT')
 return color,np.ascontiguousarray(np.dstack([ao[...,0],data[...,0],np.where(data[...,1]>127,255,0).astype('u1')])),nor,dict(sec,texels_per_cm=round(dens/100,2)) # metal is on or off; the bake leaves in-between values where it smooths edges
# ---- materials through Blender's glTF exporter, then into the original file
def carrier(spec,files,out):
 """A triangle per slot, exported by Blender: this is where 'glTF Material Output' gives the occlusion channel its place."""
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True);K=list(spec['slots']);me=bpy.data.meshes.new('c');n=len(K);me.from_pydata([(i+x,y,0) for i in range(n) for x,y in ((0,0),(1,0),(0,1))],[],[(3*i,3*i+1,3*i+2) for i in range(n)]);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.tile(np.array([0,0,1,0,0,1],'f'),n));I=[]
 for p,cs in zip(files,('sRGB','Non-Color','Non-Color')):i=bpy.data.images.load(str(p));i.colorspace_settings.name=cs;i.name=pathlib.Path(p).stem;I.append(i)
 g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
 for k in K:
  m=bpy.data.materials.new(spec['slots'][k]['material_name']);m.use_nodes=True;m.use_backface_culling=True;N=m.node_tree.nodes;L=m.node_tree.links;P=N['Principled BSDF'];T=[]
  for i in I:t=N.new('ShaderNodeTexImage');t.image=i;T.append(t.outputs['Color'])
  s=N.new('ShaderNodeSeparateColor');q=N.new('ShaderNodeNormalMap');o=N.new('ShaderNodeGroup');o.node_tree=g;L.new(T[0],P.inputs['Base Color']);L.new(T[1],s.inputs[0]);L.new(s.outputs[0],o.inputs['Occlusion']);L.new(s.outputs[1],P.inputs['Roughness']);L.new(s.outputs[2],P.inputs['Metallic']);L.new(T[2],q.inputs['Color']);L.new(q.outputs[0],P.inputs['Normal']);me.materials.append(m)
 me.polygons.foreach_set('material_index',list(range(n)));ob=bpy.data.objects.new('c',me);bpy.context.scene.collection.objects.link(ob);bpy.ops.export_scene.gltf(filepath=str(out));return Glb(out)
def graft(g,c,spec,rects,out):
 """The original file with new materials and pictures. Faces are sorted into one primitive per slot; every other accessor keeps its bytes."""
 J=json.loads(json.dumps(g.j));K=list(spec['slots']);cut={};B=bytearray();views=[]
 for r in J.get('extensionsRequired',[]):raise LookError(f'the input needs {r}, which is not supported')
 for n,p in drawn(g):
  if id(p) not in cut:cut[id(p)]=(faces(g,p),assign(g,p,spec,rects)[0])
 def view(data,**k):B.extend(b'\0'*(-len(B)%4));views.append(dict(buffer=0,byteOffset=len(B),byteLength=len(data),**k));B.extend(data);return len(views)-1
 part=lambda x,v:x.bin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];moved={}
 def move(i):
  if i not in moved:v=g.j['bufferViews'][i];moved[i]=view(part(g,v),**{k:x for k,x in v.items() if k in('byteStride','target')})
  return moved[i]
 dead={p['indices'] for i,m in enumerate(g.j['meshes']) for p in m['primitives'] if id(p) in cut and 'indices' in p}-{p['indices'] for m in g.j['meshes'] for p in m['primitives'] if id(p) not in cut and 'indices' in p};new={};acc=[]
 for i,a in enumerate(J['accessors']):
  if i in dead:continue
  if 'sparse' in a:raise LookError('sparse accessors are not supported')
  if 'bufferView' in a:a['bufferView']=move(a['bufferView'])
  new[i]=len(acc);acc.append(a)
 for m,old in zip(J['meshes'],g.j['meshes']):
  P=[]
  for p,q in zip(m['primitives'],old['primitives']):
   p['attributes']={k:new[x] for k,x in p['attributes'].items()}
   for t in p.get('targets',[]):t.update({k:new[x] for k,x in t.items()})
   if id(q) not in cut:
    if 'indices' in p:p['indices']=new[p['indices']]
    P.append(p);continue
   f,s=cut[id(q)];ct,ty=(5123,'<u2') if f.max()<65535 else (5125,'<u4')
   for k in np.unique(s):acc.append(dict(bufferView=view(f[s==k].astype(ty).tobytes(),target=34963),componentType=ct,count=int(3*(s==k).sum()),type='SCALAR'));P.append(dict(p,indices=len(acc)-1,material=int(k)))
  m['primitives']=P
 J['accessors']=acc
 for s in J.get('skins',[]):
  if 'inverseBindMatrices' in s:s['inverseBindMatrices']=new[s['inverseBindMatrices']]
 for a in J.get('animations',[]):
  for s in a['samplers']:s['input'],s['output']=new[s['input']],new[s['output']]
 for k in('images','textures','samplers'):J.pop(k,None);J.update({k:json.loads(json.dumps(c.j[k]))} if k in c.j else {})
 for i in J['images']:i['bufferView']=view(part(c,c.j['bufferViews'][i['bufferView']]))
 by={m['name']:m for m in c.j['materials']};J['materials']=[]
 for k in K:
  m=json.loads(json.dumps(by[spec['slots'][k]['material_name']]));mode=spec['slots'][k].get('blend_mode') or 'OPAQUE';J['materials'].append(m)
  if mode!='OPAQUE':m['alphaMode']=mode
  if mode=='BLEND':m['pbrMetallicRoughness']['baseColorFactor']=[1,1,1,.35]
 J['bufferViews']=views;J['buffers']=[dict(byteLength=len(B)+(-len(B)%4))];B.extend(b'\0'*(-len(B)%4));j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);pathlib.Path(out).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))
def check(spec):
 """Problems that would only show up as odd pictures later."""
 if spec.get('material_mode')=='master_material_blend':raise LookError('master_material_blend blends tiling textures in the engine; there is nothing to bake per asset')
 for k,t in spec['slots'].items():
  if t.get('preset') not in PRESETS:raise LookError(f"{k}: preset {t.get('preset')!r} is not one of {', '.join(PRESETS)}")
  for w in('wear','grime'):
   if not 0<=float(t[w] or 0)<=1:raise LookError(f'{k}: {w} must be 0 to 1')
 if len({t['material_name'] for t in spec['slots'].values()})<len(spec['slots']):raise LookError('two slots share one material name')
def inside(src,spec,out,px,rects,quick):
 spec=plain(spec);check(spec);out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);src=pathlib.Path(src);g=Glb(src);n=src.stem.split('_',1)[-1] if src.stem.startswith(('SK_','SM_')) else src.stem;px=int(px or spec['geometry']['texture_px']);t0=time.time();color,orm,nor,sec=bake(g,spec,rects,px,quick);F=[out/f'T_{n}_{k}.png' for k in('BC','ORM','N')]
 for f,a in zip(F,(color,orm,nor)):png(f,np.ascontiguousarray(a))
 png(out/f'T_{n}_MaskMap.png',mask_map(orm));tmp=out/'carrier.glb';c=carrier(spec,F,tmp);graft(g,c,spec,rects,out/src.name);tmp.unlink();return dict(file=str(out/src.name),px=px,seconds=dict(sec,all=round(time.time()-t0,1)),pictures=[str(f) for f in (*F,out/f'T_{n}_MaskMap.png')])
def blender():
 import toolbox
 e=toolbox.find('blender')
 if not e:raise FileNotFoundError(toolbox.missing('blender'))
 return e
def in_blender(script,*args,timeout=1800):
 """Run a script in Blender's Python; returns its last RESULT= line."""
 e=blender();a=[e,script] if 'python' in pathlib.Path(e).name else [e,'-b','--factory-startup','--python-exit-code','1','-P',script,'--'];r=subprocess.run([str(x) for x in (*a,*args)],capture_output=True,text=True,errors='replace',timeout=timeout);m=[x for x in r.stdout.splitlines() if x.startswith('RESULT=')]
 if r.returncode or not m:raise RuntimeError((r.stdout+r.stderr)[-900:])
 return json.loads(m[-1][7:])
def retexture(src,spec,out,px=None,rects=None,quick=False):
 """Bake and write; returns the paths and seconds. spec is a dict; quick uses fewer samples, for tests."""
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);check(plain(spec));job=out/'job.json';job.write_text(json.dumps(dict(src=str(pathlib.Path(src).resolve()),spec=plain(spec),out=str(out.resolve()),px=px,rects=rects,quick=quick)))
 try:return in_blender(pathlib.Path(__file__).resolve(),'--job',job)
 finally:job.unlink()
if __name__=='__main__':
 a=sys.argv[1:];a=a[a.index('--')+1:] if '--' in a else a
 if a and a[0]=='--job':print('RESULT='+json.dumps(inside(**json.loads(pathlib.Path(a[1]).read_text()))),flush=True);raise SystemExit
 if len(a)<3:raise SystemExit(__doc__)
 opt=lambda k:a[a.index(k)+1] if k in a else None;read=lambda p:json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
 try:print(json.dumps(retexture(a[0],read(a[1]),a[2],opt('--px'),read(opt('--slots')) if opt('--slots') else None),indent=1))
 except (LookError,FileNotFoundError) as e:raise SystemExit(f'{type(e).__name__}: {e}')
