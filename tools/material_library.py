"""Seed-driven procedural materials, baked onto the UVs of a finished .glb and written back into it.
material_library.py IN.glb SPEC.json OUTDIR [--px N] [--slots SLOTS.json]     (runs itself in Blender's Python, found by exams/toolbox.py)
SPEC is a resolved spec, tagged or plain. Each slot becomes one material (material_name); all slots share the pictures T_*_BC, T_*_ORM (R occlusion, G roughness, B metal) and T_*_N (tangent space, +Y).
T_*_MaskMap.png is the Unity mask map (R metal, G occlusion, B detail 128, A 255 minus roughness). glTF has no place for it, so it stays a separate file: import it as linear data.
SLOTS says which faces belong to which slot: [{"rect":[u0,v0,u1,v1],"slot":"body","color":[r,g,b]}] in glTF UVs, color optional. Without it, the materials of IN.glb must already carry the names of the spec or of its slots.
Every size is in meters, so a truck and a toy get different detail: reality_alignment.fabrication.slots gives the width of five breakup layers (smudge, patch, scuff, chip, grain). A layer narrower than breakup_min_texels or wider than half the model is left out and listed under scale.detail_handoff: fine ones belong in a tiling detail texture in the engine. scale.detail_maps holds the documents for material.extras.detail_maps (harness/schemas/detail_maps.schema.json) of slots whose layer really is too fine at the measured texel density; the row of that layer carries the same document as detail_map. They are reported, not written into the .glb.
Dirt has three directions: wear_bottom (low parts, up to grime_height_m), wear_top (faces that look up), wear_cavity (occlusion). They say where, the slot's grime says how much. Tires get their own roughness on tread, sidewall and shoulder, hubs on wheels too. A spec without reality_alignment uses class defaults and the result says so.
Knobs per slot: seed, wear, grime, tint_srgb. Wear 0 exposes no metal.
Color, metal and roughness are baked through Emission, because a color bake turns metal black. Only materials, pictures and face lists change in the .glb: points, rig, clips, sockets, UCX_ hulls and detail levels stay byte for byte.
Same input, seed and Blender build give the same pictures on the CPU. On another machine expect differences of a few steps of 255."""
import json,pathlib,re,struct,subprocess,sys,time,zlib
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent/'exams'))
sys.path.insert(0,str(HERE))
import resolve_spec as R
from glb import Glb
METAL=(176,174,170);DUST=(112,99,77);FADE=(146,138,118);SOIL=(58,52,43) # bare metal; dried mud low down, pale dust on top, dark dirt in cavities
# color in sRGB, where the roughness sits in its range (0 to 1), strength of the bump (1: heights as in RELIEF), pattern of the bump
PRESETS=dict(
 tactical_metal=dict(color=(182,180,176),level=.42,bump=.8,pattern='brushed'),
 tactical_polymer=dict(color=(58,59,56),level=.5,bump=.8,pattern='stipple'),
 painted_military=dict(color=(98,100,68),level=.5,bump=1.,pattern='cast'),
 rubber_tire=dict(color=(50,49,48),level=.5,bump=1.,pattern='cast'),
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
# ---- sizes in meters, from the reality_alignment section of the spec
LAYERS=('smudge','patch','scuff','chip','grain')
# widths of the breakup layers in meters, then how strongly dirt gathers low down, on top and in cavities. Starting points; only for specs without a reality_alignment section, and tests keep them equal to harness/ontologies/reality_alignment.json
CLASS=dict(painted=((.25,.06,.02,.006,.0006),(.6,.3,.5)),metal=((.03,.012,.006,.003,.0002),(.1,.1,.4)),polymer=((.03,.01,.005,None,.0005),(.1,.1,.4)),tire=((.15,.05,.015,None,.001),(.6,.3,.5)),glass=((None,)*5,(0,0,0)),toy=((.02,.008,.003,None,.0002),(0,0,.1)),natural=((.5,.12,.03,None,.002),(.5,.4,.5)),other=((.1,.03,.01,None,.001),(.1,.1,.3)))
STANDS=dict(vehicle=.9,environment=1,prop=.3,character=.5) # kinds that stand on the ground, and how high dirt climbs, in meters
RELIEF=dict(smudge=.002,patch=.0035,scuff=.0035,chip=.0035,grain=.0035) # height of the bump (standard deviation) as a share of the layer width: 0.2 mm on 60 mm waves
CAST=dict(scuff=.05,chip=.035,grain=.012) # the same in millimeters for the archetype cast_iron: a painted sand casting keeps a rough skin. Starting points
FIELDS=[f'breakup_{k}_m' for k in LAYERS]+['wear_bottom','wear_top','wear_cavity','grime_height_m','zone_tread','zone_sidewall','zone_shoulder','zone_hub']
def fabrication(spec):
 """Sizes and wear directions of each slot, the smallest layer in texels, and a sentence that says where they come from."""
 T=spec['slots'];F=(spec.get('reality_alignment') or {}).get('fabrication');up=F.get('up_axis') if F else '+Y' if spec.get('kind') in STANDS else None;out={}
 if up not in('+Y',None):raise LookError(f'reality_alignment.fabrication.up_axis is {up!r}: +Y or null')
 for k,t in T.items():
  c=t.get('class');toy=t['preset']=='toy_plastic';b,w=CLASS['toy' if toy else 'natural' if c in('stone','wood') else c if c in CLASS else 'other'];d=dict(zip(FIELDS,(*b,*w,.02 if up and toy else STANDS[spec['kind']] if up else None,*((.95,.86,.90) if c=='tire' and not toy else (None,)*3),.55 if spec.get('kind')=='vehicle' and k=='trim' and not toy else None)))
  if F:
   x=F.get('slots',{}).get(k)
   if x is None:raise LookError(f'reality_alignment.fabrication.slots lacks {k}')
   x=dict(x);x.setdefault('grime_height_m',F.get('grime_height_m'));[x.setdefault(a,v) for a,v in (F.get('zones') or {}).items() if a in FIELDS];miss=[a for a in FIELDS[:8] if a not in x]
   if miss:raise LookError(f"reality_alignment.fabrication.slots.{k} lacks {', '.join(miss)}")
   d={a:x.get(a) for a in FIELDS};d['cast']=x.get('archetype')=='cast_iron'
  for a in FIELDS:
   v=d[a]
   if v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not (0<=v<=1 if a[:5] in('wear_','zone_') else 0<v<1000)):raise LookError(f'{k}: {a} is {v!r}')
  if not up:d.update(wear_bottom=0,wear_top=0,grime_height_m=None)
  if not d['grime_height_m']:d['wear_bottom']=0
  out[k]=d
 n=(F or {}).get('breakup_min_texels',4)
 return out,n,'reality_alignment of the spec' if F else 'no reality_alignment in the spec: class defaults for a real object'
def handoff(rows,docs):
 """Rows of left-out layers and {slot: detail map document}, joined: only a layer that is really too fine keeps its detail map."""
 rows=[dict(x,detail_map=docs[x['slot']]) if x['layer']==docs.get(x['slot'],{}).get('layer') and 'tiling' in x['why'] else x for x in rows];return rows,{x['slot']:x['detail_map'] for x in rows if 'detail_map' in x}
def smooth(t):return PRESETS[t['preset']]['bump']==0 and not (t['roughness_rule']=='varied' and t['roughness_std_min']>0)
def depth(d,layer,w):
 """Height of the bump of one layer in meters, as a standard deviation."""
 return CAST[layer]/1000 if d.get('cast') and layer in CAST else RELIEF[layer]*w
def split(d,dens,size,least):
 """Layers that this texture can hold, and those it can't (too fine for the texels, or wider than half the model). dens: texels per meter."""
 keep={};drop=[]
 for k in LAYERS:
  w=d[f'breakup_{k}_m']
  if w is None:continue
  if w*dens>=least and w<=size/2:keep[k]=w
  else:drop.append(dict(layer=k,width_m=w,texels=round(w*dens,2),why='too fine: give it to a tiling detail texture' if w*dens<least else 'wider than half the model'))
 return keep,drop
def joined(f,n):
 """A label for each of n points; points that share a row of f, directly or through others, get the same one."""
 a=np.arange(n)
 while 1:
  b=a.copy()
  for k in range(f.shape[1]):np.minimum.at(b,f[:,k],a[f].min(1))
  b=b[b]
  if (a==b).all():return a
  a=b
def wheels(V,F,own,nodes):
 """Wheels found in the faces of the tire slot: center, axis, radius and half width of each. nodes: places of joints or nodes named wheel, if any."""
 u=np.unique(F[own]);P=V[u];out=[]
 if len(nodes):g=np.stack([np.linalg.norm(P-c,axis=1) for c in nodes]).argmin(0)
 else: # without names: parts whose boxes touch belong together
  i=np.unique(np.round(V/1e-5).astype(np.int64),axis=0,return_inverse=True)[1].ravel();q=joined(i[F[own]],i.max()+1)[i[u]];K,q=np.unique(q,return_inverse=True);q=q.ravel();lo=np.array([P[q==k].min(0) for k in range(len(K))]);hi=np.array([P[q==k].max(0) for k in range(len(K))]);g=joined(np.argwhere(((lo[:,None]<=hi[None])&(hi[:,None]>=lo[None])).all(2)),len(K))[q]
 for k in np.unique(g):
  p=P[g==k]
  if len(p)<12:continue
  c=(p.min(0)+p.max(0))/2;a=np.linalg.svd(p-p.mean(0),full_matrices=False)[2][2];z=(p-c)@a;r=np.linalg.norm(p-c-np.outer(z,a),axis=1).max()
  if np.ptp(z)<1.6*r:out.append((c,a,r,np.ptp(z)/2))
 return out
# ---- Blender: shaders and bakes
def surface(name,t,d,at,rects_used):
 """One procedural material that ends in plain sockets: base color, roughness and metal, bump. d: sizes and wear of the slot in meters. at: size, ground height, texels per meter, smallest layer, turned masks."""
 import bpy
 size,dens=at['size'],at['dens'];keep,_=split(d,dens,size,at['least']);k=PRESETS[t['preset']];metal=t['metallic']==1;wear,grime=float(t['wear'] or 0),float(t['grime'] or 0);lo,hi=t['roughness_range'];span=hi-lo;varied=t['roughness_rule']=='varied' and t['roughness_std_min']>0;flat=smooth(t);m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;N.clear();sock=bpy.types.NodeSocket
 def nd(kind,**o):
  x=N.new('ShaderNode'+kind);[setattr(x,a,v) for a,v in o.items()];return x
 def put(v,s):
  if isinstance(v,sock):L.new(v,s)
  else:s.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and s.type=='RGBA' else v
 def ma(op,a,b=0.,clamp=False):x=nd('Math',operation=op,use_clamp=clamp);put(a,x.inputs[0]);put(b,x.inputs[1]);return x.outputs[0]
 add=lambda a,b:ma('ADD',a,b);mul=lambda a,b:ma('MULTIPLY',a,b);sub=lambda a,b:ma('SUBTRACT',a,b)
 def ramp(v,a,b):x=nd('MapRange',clamp=True);put(v,x.inputs[0]);x.inputs[1].default_value=a;x.inputs[2].default_value=b;return x.outputs[0]
 def mix(f,a,b,kind='MIX'):x=nd('Mix',data_type='RGBA',blend_type=kind);put(f,x.inputs[0]);put(a,x.inputs[6]);put(b,x.inputs[7]);return x.outputs[2]
 attr=lambda n:nd('Attribute',attribute_name=n).outputs['Fac']
 def space(n,stretch=(1,1,1)):
  x=nd('Mapping');L.new(nd('TexCoord').outputs['Object'],x.inputs[0]);x.inputs['Location'].default_value=[float(v) for v in np.random.default_rng([int(t['seed']),17,n]).uniform(-40,40,3)*size];x.inputs['Scale'].default_value=stretch;return x.outputs[0]
 def noise(w,detail=3,stretch=(1,1,1),n=0):
  """Noise with features about w meters wide and none under 2 texels, moved to mean 0 and spread about 1."""
  x=nd('TexNoise');L.new(space(n,stretch),x.inputs['Vector']);x.inputs['Scale'].default_value=1/w;x.inputs['Detail'].default_value=max(0.,min(detail,np.log2(w*dens/2)));return mul(sub(x.outputs[0],.5),13. if detail>1 else 11.)
 def total(L_):
  y=L_[0]
  for x in L_[1:]:y=add(y,x)
  return y
 tone={k_:noise(w,3 if k_ in('smudge','patch') else 1,n=i) for i,(k_,w) in enumerate(keep.items())};W=dict(smudge=.75,patch=.6,scuff=.4,chip=.25,grain=.2);norm=sum(W[x]**2 for x in keep)**.5 or 1.
 broad=total([mul(v,W[x]/norm) for x,v in tone.items()]) if keep else 0.;fine=tone[list(keep)[-1]] if keep else 0. # broad: all layers together; fine: the finest one
 # cavities, from the occlusion picture that was baked first
 a=nd('TexImage');a.image=bpy.data.images['ao'];cav=ma('SUBTRACT',1.,a.outputs['Color'],True)
 # wear directions: low parts, faces that look up, cavities
 geo=nd('NewGeometry');P=nd('SeparateXYZ');U=nd('SeparateXYZ');L.new(geo.outputs['Position'],P.inputs[0]);L.new(geo.outputs['Normal'],U.inputs[0]);side=0 if at['turn']=='sideways' else 2;z,up=P.outputs[side],U.outputs[side]
 if at['turn']=='upside_down':z,up=sub(at['low'][2]+at['top'][2],z),mul(up,-1.)
 low=ma('ADD',ramp(z,at['low'][side]+(d['grime_height_m'] or 1.),at['low'][side]),0.,True) if d['wear_bottom'] else 0.;top=ramp(up,.5,.9) if d['wear_top'] else 0.;deep=(ramp(cav,.25,.85) if at['turn']!='inside_out' else ramp(cav,.3,0.)) if d['wear_cavity'] else 0.
 if d['wear_bottom'] and keep:low=mul(low,ma('MINIMUM',ma('MAXIMUM',add(1.,mul(broad,.3)),.2),1.6)) # splashes instead of an even band
 low,top,deep=(mul(x,d[y]) if isinstance(x,sock) else 0. for x,y in((low,'wear_bottom'),(top,'wear_top'),(deep,'wear_cavity')))
 # worn edges, outward ones only: a rounded normal differs from the real one near corners, and short occlusion rays find inward corners, also where two parts only touch
 worn=0.
 if wear>0 and not flat: # at wear 0 the mask does not exist
  w=edge_width(t,dens,at['least']);T=1.25-1.1*wear**.6
  if w:bv=nd('Bevel',samples=8);bv.inputs['Radius'].default_value=w;dt=nd('VectorMath',operation='DOT_PRODUCT');L.new(bv.outputs[0],dt.inputs[0]);L.new(geo.outputs['Normal'],dt.inputs[1]);near=nd('AmbientOcclusion',samples=16);near.inputs['Distance'].default_value=w*4;edge=mul(ramp(sub(1.,dt.outputs['Value']),.004,.16),ramp(near.outputs['AO'],.8,.95));worn=ramp(mul(edge,ma('MAXIMUM',add(.75,mul(fine,.2)),0.)),T,T+.08)
  hit=[x for x in('chip','scuff') if x in keep] # chips on open surface only where the texture holds their real size
  if hit:x=ramp(sub(add(mul(noise(keep[hit[0]],4,(1.,1.,.55),9),.85),mul(broad,.55)),mul(cav,2.)),2.85-1.3*wear,2.95-1.3*wear);worn=ma('MAXIMUM',worn,x) if isinstance(worn,sock) else x
 own=t['tint_srgb'] or k['color'];col=nd('Attribute',attribute_name='part_color');base=mix(col.outputs['Alpha'],lin(own),col.outputs['Color']) if rects_used else mix(0.,lin(own),lin(own))
 shade=1. if t['preset']=='reflective_glass' else ma('MAXIMUM',ma('SUBTRACT',1.,mul(cav,.22)),.6)
 if not flat:shade=mul(shade,add(1.,mul(broad,.03)))
 rough=lo+(.45*span if varied else k['level']*span);me=1. if metal else 0.
 if varied:
  if d['zone_tread'] and at['wheels']:r,n=attr('wheel_r'),attr('wheel_n');tr=ramp(r,.92,.94);sw=mul(sub(1.,tr),mul(ramp(n,.3,.4),ramp(r,.58,.62)));ot=sub(sub(1.,tr),sw);rough=add(add(mul(tr,d['zone_tread']),mul(sw,d['zone_sidewall'])),mul(ot,d['zone_shoulder'] or .9))
  elif d['zone_hub'] and at['wheels']:h_=attr('hub');rough=add(mul(sub(1.,h_),rough),mul(h_,d['zone_hub']))
  amp=.8*max(t['roughness_std_min']*1.35,span*.13);rough=add(rough,mul(broad,amp)) if keep else rough
  for x,g in((low,1.2),(top,1.8),(deep,.7)):rough=add(rough,mul(x,g*grime*span)) if isinstance(x,sock) else rough
  if isinstance(worn,sock):rough=sub(rough,mul(worn,amp*1.3 if metal else amp))
  rough=ma('MINIMUM',ma('MAXIMUM',rough,lo+.01),hi-.01)
 elif not flat and keep:rough=add(rough,mul(broad,.01))
 grey=nd('RGBToBW');L.new(base,grey.inputs[0]);dark=ma('DIVIDE',lin([150 if metal else 34]*3)[0],grey.outputs[0]);x=nd('VectorMath',operation='SCALE');L.new(base,x.inputs[0]);put(ma('MINIMUM',ma('MAXIMUM',shade,dark),1.12),x.inputs['Scale']);base=x.outputs[0] # darkening stops at sRGB 34, or 150 on metal, where it would leave the lawful range
 if not flat and not metal:
  for x,g,c in((deep,1.6,SOIL),(top,2.2,FADE),(low,2.2,DUST)):base=mix(ma('MULTIPLY',x,g*grime,True),base,lin(c)) if isinstance(x,sock) else base
 if isinstance(worn,sock):
  if t['wear_exposes_metal'] and not metal:base=mix(worn,base,lin(METAL));me=worn;rough=add(mul(rough,sub(1.,worn)),mul(worn,.36))
  elif not metal:y=nd('VectorMath',operation='SCALE');L.new(base,y.inputs[0]);put(add(1.,mul(worn,.35)),y.inputs['Scale']);base=y.outputs[0]
 # bump in real meters: each layer that fits is as high as RELIEF says, so nothing is exaggerated to be seen
 bump=None
 if k['bump'] and t['normal_required'] and keep:
  h=total([mul(noise(w,1,n=i),depth(d,x,w)*k['bump']) for i,(x,w) in enumerate(keep.items())]);x,w=list(keep.items())[-1]
  if k['pattern']=='brushed':h=add(h,mul(noise(w,1,(.06,.06,1.),7),RELIEF[x]*w*k['bump']))
  elif k['pattern']=='stipple':v=nd('TexVoronoi');L.new(space(8),v.inputs['Vector']);v.inputs['Scale'].default_value=1/w;h=sub(h,mul(v.outputs['Distance'],RELIEF[x]*w*3*k['bump']))
  if isinstance(worn,sock):h=sub(h,mul(worn,.00012)) # about the thickness of a paint coat
  b=nd('Bump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=1.;L.new(h,b.inputs['Height']);bump=b.outputs[0]
 j=nd('CombineColor');put(rough,j.inputs[0]);put(me,j.inputs[1]);E=nd('Emission');E.inputs['Strength'].default_value=1.;D=nd('BsdfDiffuse')
 if bump:L.new(bump,D.inputs['Normal'])
 out=nd('OutputMaterial');return m,dict(color=(base,E),data=(j.outputs[0],E),normal=(None,D)),out
def edge_width(t,dens,least):
 """Width of worn edges in meters: the middle of the slot's bevel. None when that is narrower than the smallest layer."""
 w=sum(t.get('bevel_mm') or [1,3])/2000;return w if w*dens>=least else None
def bake(g,spec,rects,px,quick=False,turn=None):
 """Bakes level 0 at px and returns color, ORM and normal pictures (rows from the top), seconds, and what was reported. turn: upside_down, sideways (heights and normals) or inside_out (cavities), broken wear directions for tests."""
 import bpy
 V=[];C=[];S=[];Q=[];U=[];M=[];o=0;W=g.world()
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n or n.get('name','').startswith(('UCX_','UBX_','USP_','UCP_')) or re.search('_LOD[1-9]',n.get('name','')):continue
  for p in g.j['meshes'][n['mesh']]['primitives']:
   a=p['attributes'];f=faces(g,p);s,q=assign(g,p,spec,rects)
   if 'TEXCOORD_0' not in a or 'NORMAL' not in a:raise LookError(n.get('name','')+' needs UVs and normals')
   V.append(g.acc(a['POSITION']).astype(float)@W[i][:3,:3].T+W[i][:3,3]);M.append(g.acc(a['NORMAL']).astype(float)@W[i][:3,:3].T);U.append(g.acc(a['TEXCOORD_0']).astype(float));C.append(f+o);S.append(s);Q.append(q);o+=len(V[-1])
 V,M,U,F,S,Q=map(np.concatenate,(V,M,U,C,S,Q));ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)/2;keep=ar>1e-14;F,S,Q,ar=F[keep],S[keep],Q[keep],ar[keep]
 uv=U[F].copy();z=np.rint(uv*16384).astype(np.int64);_,first,back=np.unique(np.sort(z[:,:,0]+(z[:,:,1]<<24),axis=1),axis=0,return_index=True,return_inverse=True);back=back.ravel();twin=first[back]!=np.arange(len(F));uv[twin,:,0]+=1. # parts that share one chart: only the first copy is baked
 d=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];dens=float(np.sqrt((abs(d[0][:,0]*d[1][:,1]-d[0][:,1]*d[1][:,0])/2)[~twin].sum()/ar[~twin].sum())*px);size=float(np.ptp(V,axis=0).max());fab,least,basis=fabrication(spec);Y=V[F][:,:,1].mean(1);lift=float(abs(Y-Y[first[back]]).max());B=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]]
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.seed=0;sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False;sc.world=bpy.data.worlds.new('w')
 me=bpy.data.meshes.new('bake');me.from_pydata(B(V).tolist(),[],F.tolist());k=uv.reshape(-1,2);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.c_[k[:,0],1-k[:,1]].astype('f').ravel());me.shade_smooth();me.normals_split_custom_set_from_vertices(B(M).tolist())
 if rects:
  col=np.array([[*lin(r['color']),1.] if r.get('color') else [0.]*4 for r in rects]+[[0.]*4],'f')[Q];me.color_attributes.new('part_color','FLOAT_COLOR','CORNER').data.foreach_set('color',np.repeat(col,3,0).ravel())
 K=list(spec['slots']);tire=[i for i,k_ in enumerate(K) if fab[k_]['zone_tread']];hubs=[i for i,k_ in enumerate(K) if fab[k_]['zone_hub'] and not fab[k_]['zone_tread']];found=wheels(V,F,np.isin(S,tire),np.array([W[i][:3,3] for i,n in enumerate(g.nodes) if re.match('wheel',n.get('name',''),re.I)]).reshape(-1,3)) if np.isin(S,tire).any() else []
 if found:
  D_=np.stack([np.linalg.norm(V-c,axis=1) for c,*_ in found]);q=D_.argmin(0);c,a,R_,w_=(np.array([x[i] for x in found])[q] for i in range(4));z_=((V-c)*a).sum(1);rr=np.linalg.norm(V-c-a*z_[:,None],axis=1)/R_
  for n_,v_ in(('wheel_r',rr),('wheel_n',abs((M*a).sum(1))/np.maximum(np.linalg.norm(M,axis=1),1e-9)),('hub',((rr<.8)&(abs(z_)<w_*1.25)).astype(float))):me.attributes.new(n_,'FLOAT','POINT').data.foreach_set('value',v_.astype('f'))
 told=dict(basis=basis,texels_per_cm=round(dens/100,2),layers={},detail_handoff=[],edge_wear={},relief_mm={},wheels=len(found),zones={K[i]:[a[5:] for a in FIELDS if a[:5]=='zone_' and fab[K[i]][a] and found] for i in tire+hubs},shared_parts_height_difference_m=round(lift,3))
 for k_ in K:
  if smooth(spec['slots'][k_]):told['layers'][k_]='smooth on purpose: no breakup, relief or dirt';continue
  keep_,drop_=split(fab[k_],dens,size,least);told['layers'][k_]=keep_;told['detail_handoff']+=[dict(slot=k_,**x) for x in drop_];t_=spec['slots'][k_];told['relief_mm'][k_]={x:round(depth(fab[k_],x,w)*PRESETS[t_['preset']]['bump']*1000,4) for x,w in keep_.items()}
  if (t_['wear'] or 0)>0:
   w_=edge_width(t_,dens,least);b_=sum(t_.get('bevel_mm') or [1,3])/2000
   if w_:told['edge_wear'][k_]=dict(width_m=round(w_,4),texels=round(w_*dens,1))
   else:told['detail_handoff'].append(dict(slot=k_,layer='worn edges',width_m=round(b_,4),texels=round(b_*dens,2),why='too fine: give it to an edge mask or decals in the engine'))
 told['detail_handoff'],told['detail_maps']=handoff(told['detail_handoff'],R.detail_documents(spec))
 at=dict(size=size,dens=dens,least=least,low=B(V[np.unique(F)]).min(0).tolist(),top=B(V[np.unique(F)]).max(0).tolist(),turn=turn,wheels=len(found));ob=bpy.data.objects.new('bake',me);sc.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True);sec={};margin=max(4,px//128)
 def run(mats,key,kind,samples,linear=True,**kw):
  im=bpy.data.images.new(key,px,px);im.colorspace_settings.name='Non-Color' if linear else 'sRGB'
  for m in mats:t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;t.name='target';m.node_tree.nodes.active=t
  sc.cycles.samples=samples;t0=time.time();bpy.ops.object.bake(type=kind,margin=margin,margin_type='EXTEND',use_clear=True,**kw);sec[key]=round(time.time()-t0,1);a=np.empty(px*px*4,'f');im.pixels.foreach_get(a)
  for m in mats:m.node_tree.nodes.remove(m.node_tree.nodes['target'])
  return np.round(a.reshape(px,px,4)[::-1,:,:3].clip(0,1)*255).astype('u1')
 # occlusion first, on one plain material: four times faster than under the procedural ones, and the shaders then read it
 p=bpy.data.materials.new('plain');p.use_nodes=True;me.materials.append(p);sc.world.light_settings.distance=size*spec['ao_distance_fraction'];ao=run([p],'ao','AO',16 if quick else 64)
 me.materials.clear();made=[surface(k_,spec['slots'][k_],fab[k_],at,bool(rects)) for k_ in K];[me.materials.append(x[0]) for x in made];me.polygons.foreach_set('material_index',S);me.update()
 def show(what):
  for m,ways,out in made:
   src,sh=ways[what]
   if src:m.node_tree.links.new(src,sh.inputs['Color'])
   m.node_tree.links.new(sh.outputs[0],out.inputs['Surface'])
  return [x[0] for x in made]
 n=2 if quick else 8;color=run(show('color'),'color','EMIT',n,False);data=run(show('data'),'data','EMIT',n);nor=run(show('normal'),'normal','NORMAL',n,normal_space='TANGENT')
 return color,np.ascontiguousarray(np.dstack([ao[...,0],data[...,0],np.where(data[...,1]>127,255,0).astype('u1')])),nor,sec,told # metal is on or off; the bake leaves in-between values where it smooths edges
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
 fabrication(spec)
 for k,d in R.detail_documents(spec).items():
  e=R.check_document(d,'detail_maps')
  if e:raise LookError(f"detail_maps.slots.{k}: {e[0]['path']} {e[0]['message']}")
def inside(src,spec,out,px,rects,quick,turn=None):
 spec=plain(spec);check(spec);out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);src=pathlib.Path(src);g=Glb(src);n=src.stem.split('_',1)[-1] if src.stem.startswith(('SK_','SM_')) else src.stem;px=int(px or spec['geometry']['texture_px']);t0=time.time();color,orm,nor,sec,told=bake(g,spec,rects,px,quick,turn);F=[out/f'T_{n}_{k}.png' for k in('BC','ORM','N')]
 for f,a in zip(F,(color,orm,nor)):png(f,np.ascontiguousarray(a))
 png(out/f'T_{n}_MaskMap.png',mask_map(orm));tmp=out/'carrier.glb'
 # For uniformly smooth slots, store exact roughness per material in glTF.
 # Filtering a shared low-resolution atlas otherwise mixes adjacent slots.
 # Keep the standalone ORM and Unity maps fully baked for external tools.
 if all(smooth(t) for t in spec['slots'].values()):
  import tempfile
  with tempfile.TemporaryDirectory(dir=out) as folder:
   neutral=pathlib.Path(folder)/F[1].name
   packed=orm.copy();packed[...,1]=255
   png(neutral,packed)
   c=carrier(spec,[F[0],neutral,F[2]],tmp)
  slots={t['material_name']:t for t in spec['slots'].values()}
  for material in c.j['materials']:
   t=slots[material['name']]
   lo,hi=t['roughness_range']
   material['pbrMetallicRoughness']['roughnessFactor']=lo+(hi-lo)*PRESETS[t['preset']]['level']
 else:
  c=carrier(spec,F,tmp)
 graft(g,c,spec,rects,out/src.name);tmp.unlink();return dict(file=str(out/src.name),px=px,seconds=dict(sec,all=round(time.time()-t0,1)),scale=told,pictures=[str(f) for f in (*F,out/f'T_{n}_MaskMap.png')])
def blender():
 import toolbox
 e=toolbox.find('blender')
 if not e:raise FileNotFoundError(toolbox.missing('blender'))
 return e
def in_blender(script,*args,timeout=1800):
 """Run a script in Blender's Python; returns its last RESULT= line."""
 e=blender();a=[e,script] if 'python' in pathlib.Path(e).name else [e,'-b','--factory-startup','--python-exit-code','1','-P',script,'--'];import app_guard;code,text=app_guard.run([str(x) for x in (*a,*args)],'blender',timeout=timeout);m=[x for x in text.splitlines() if x.startswith('RESULT=')]
 if code or not m:raise RuntimeError(text[-900:])
 return json.loads(m[-1][7:])
def retexture(src,spec,out,px=None,rects=None,quick=False,turn=None):
 """Bake and write; returns the paths and seconds. spec is a dict; quick uses fewer samples, and turn breaks the wear directions; both are for tests."""
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True);check(plain(spec));job=out/'job.json';job.write_text(json.dumps(dict(src=str(pathlib.Path(src).resolve()),spec=plain(spec),out=str(out.resolve()),px=px,rects=rects,quick=quick,turn=turn)))
 try:return in_blender(pathlib.Path(__file__).resolve(),'--job',job)
 finally:job.unlink()
if __name__=='__main__':
 a=sys.argv[1:];a=a[a.index('--')+1:] if '--' in a else a
 if a and a[0]=='--job':print('RESULT='+json.dumps(inside(**json.loads(pathlib.Path(a[1]).read_text()))),flush=True);raise SystemExit
 if len(a)<3:raise SystemExit(__doc__)
 opt=lambda k:a[a.index(k)+1] if k in a else None;read=lambda p:json.loads(pathlib.Path(p).read_text(encoding='utf-8'))
 try:print(json.dumps(retexture(a[0],read(a[1]),a[2],opt('--px'),read(opt('--slots')) if opt('--slots') else None),indent=1))
 except (LookError,FileNotFoundError) as e:raise SystemExit(f'{type(e).__name__}: {e}')
