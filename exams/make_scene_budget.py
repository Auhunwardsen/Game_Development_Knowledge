"""Baked meshes and scene settings with a resolved spec, plus broken twins, for grade_scene_budget.py. NumPy only, no Blender. Usage: make_scene_budget.py OUT SEED
baked_asset: boxes with a tiling first UV set and a packed second one. scene_look: a .json with light, picture, probe, shadow and streaming settings. baked_scene: a folder with both.
Each fault is sized from the limits of its own brief."""
import json,math,pathlib,sys
import numpy as np
from make_character_rig import run,save
from make_uv_forensics import box,neighbor,pack,uv
def asset(path,b,r,F=None):
 g=b['geometry'];l=b['rendering']['lightmap'];n=l['size_px'];px=max(g['uv_padding_px_min'],g['uv_padding_ratio']*n);N=[]
 for j in range(b['nodes']):
  F2=F if j==b['nodes']-1 else None;k=.5
  while True: # boxes shrink until the sheet has room for the density that is asked for
   C=[c for i in range(b['boxes']) for c in box((i*3+j*20,0,0),np.array(b['sizes'][i])*k,2,c=1.)];pack(C,(px+.02)/n)
   if min(c['k'] for c in C)*n>=1.1*l['texels_per_m_min']:break
   k*=.8
  if F2=='charts_overlap':neighbor(C,r)['at'][0]-=(px+3)/n
  if F2=='gap_half_a_texel_short':neighbor(C,r)['at'][0]-=.5/n
  if F2=='border_too_near':
   for c in C:c['at'][b['boxes']%2]-=.75*px/2/n
  if F2=='two_charts_in_one_place':i=int(r.integers(b['boxes']))*6;C[i+1]['at']=C[i]['at'].copy()
  if F2=='one_chart_too_coarse':c=C[int(r.integers(len(C)))];c['k']=.4*l['texels_per_m_min']/n
  o=np.cumsum([0]+[len(c['v']) for c in C]);P=dict(material=0,f=np.concatenate([c['f']+i for c,i in zip(C,o)]),POSITION=np.concatenate([c['v'] for c in C]),TEXCOORD_0=np.concatenate([c['q']*[c['w'],c['h']]*.7 for c in C]),TEXCOORD_1=np.concatenate([uv(c) for c in C]))
  if F2=='no_second_set':del P['TEXCOORD_1']
  N.append(dict(name=f'SM_Block_{j}',P=[P]))
 save(path,N,[dict(name='M_Master')])
def scene(b,r,F=None):
 e=b['rendering'];u=lambda a,c:round(float(r.uniform(a,c)),3);L=e['hlod']['levels'];lo,hi=e['exposure']['ev100'];span=min(hi-lo,e['exposure']['span_max_ev']);a=u(lo,hi-.8*span);c=a if e['exposure']['mode']=='fixed' else round(min(hi,a+span*u(.3,.8)),3);x0,z0=b['room'];O=[];H=[]
 for i in range(b['objects']):p=[i*3.,0.,round(float(r.uniform(-9,9)),2)];O.append(dict(name=f'house_{i}',min=p,max=[p[0]+u(1,2.5),u(2,5),p[2]+u(1,2.5)],occluder=i%2==0))
 def cluster(n,K,far):A=np.array([k['min'] for k in K]).min(0);B=np.array([k['max'] for k in K]).max(0);H.append(dict(name=n,kind=str(r.choice(e['hlod']['kinds'] or ['merged_mesh'])),children=[k['name'] for k in K],distance_m=far,min=A.tolist(),max=B.tolist()));return H[-1]
 K=[cluster(f'block_{i}',O[i::2],b['far']) for i in(0,1)]
 for l in range(1,L):K=[cluster(f'area_{l}',K,b['far']*2**l)]
 n=e['shadows']['cascades'];S=dict(cascades=n,distance_m=round(e['shadows']['distance_m']*u(.5,1),2),splits=[round(x*(1+.1*r.random()),3) for x in np.geomspace(.08,.5,n-1)]) if n else None;bl=e['bloom'];oc=e['occlusion'];pr=e['probes'];top=3.;k=b['probes']
 J=dict(tonemap=dict(operator=e['tonemapper']),exposure=dict(unit='EV100',mode=e['exposure']['mode'],min=a,max=c),bloom=dict(threshold=round(bl['threshold_min']+u(0,1),3),intensity=round(bl['intensity_max']*u(.2,1),3)),occlusion=dict(radius_m=u(*oc['radius_m']),intensity=round(oc['intensity_max']*u(.2,1),3)),lut=dict(size=e['lut']['size']) if e['lut']['size'] and b['with_lut'] else None,
  play_boxes=[dict(name='hall',min=[0,0,0],max=[x0*k,top,z0],indoor=b['indoor'])],probes=[dict(name=f'probe_{i}',center=[round(x0*(i+.5),4),top/2,z0/2],half_size=[round(x0/2+.1,4),top/2+.1,round(z0/2+.1,4)],blend_m=round(max(pr['blend_m'][0],u(.1,.5)*min(x0,z0,top)/2),3),resolution=pr['size_px'],box_projection=True) for i in range(k)],shadows=S,objects=O,hlod=H if L else [])
 if F=='key_misspelled':J['exposure']['minn']=J['exposure'].pop('min') if b['indoor'] else 5;J['exposure'].setdefault('min',a)
 if F=='darkest_above_brightest':J['exposure'].update(min=round((lo+hi)/2+1,3),max=round((lo+hi)/2-1,3))
 if F=='brighter_than_allowed':J['exposure'].update(min=hi+.5,max=hi+.5)
 if F=='splits_out_of_order':q=S['splits'];q[0],q[-1]=q[-1],q[0]
 if F=='object_in_two_clusters':H[0]['children'].append(H[1]['children'][0]);H[0].update(min=np.minimum(H[0]['min'],H[1]['min']).tolist(),max=np.maximum(H[0]['max'],H[1]['max']).tolist())
 if F=='object_in_no_cluster':H[int(r.integers(2))]['children'].pop()
 if F=='clusters_in_a_loop':H[0]['children'].append(H[-1]['name'])
 if F=='parent_switches_no_farther':H[-1]['distance_m']=b['far']*2**(L-2)
 if F=='parent_box_too_small':j=int(r.integers(3));h=H[int(r.integers(len(H)))];h['max'][j]=round(h['max'][j]-.05*(h['max'][j]-h['min'][j]),3)
 if F=='bloom_too_strong':J['bloom']['intensity']=1.2*bl['intensity_max']+.1
 if F=='occlusion_too_wide':J['occlusion'].update(radius_m=1.3*oc['radius_m'][1],intensity=max(.1,J['occlusion']['intensity']))
 if F=='no_occluder':[o.update(occluder=False) for o in O]
 if F=='other_tone_curve':J['tonemap']['operator']=str(r.choice([x for x in('aces','agx','filmic','neutral','linear') if x!=e['tonemapper']]))
 if F=='probe_leaves_a_hole':J['probes'][int(r.integers(k))]['half_size'][2]*=.8
 if F=='blend_wider_than_the_probe':p=J['probes'][int(r.integers(k))];p['blend_m']=round(1.2*min(p['half_size']),3)
 return J
def look(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps(scene(b,r,F),indent=1))
def both(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);look(path/'scene.json',b,r,F);asset(path/'SM_Demo.glb',b,r,'charts_overlap' if F=='lightmap_overlaps' else None)
MAKE=dict(baked_asset=asset,scene_look=look,baked_scene=both)
# tone curve, exposure mode and range, texels per meter, LUT, bloom
STYLE=dict(tactical=('aces','fixed',[8,15],4,32,.5),stylized=('neutral','clamped',[6,14],2,32,.8),virtual=('aces','clamped',[6,14],4,None,.5),film=('agx','clamped',[4,16],8,64,.5))
def briefs(seed):
 r=np.random.default_rng([seed,121]);B={};u=lambda a,b:round(float(r.uniform(a,b)),2)
 for k in MAKE:
  s='tactical' if k=='baked_scene' and r.random()<.5 else str(r.choice(list(STYLE)));tone,mode,ev,tex,lut,bloom=STYLE[s];deep=k=='scene_look'
  B[k]=dict(style=s,geometry=dict(uv_padding_ratio=.0078125,uv_padding_px_min=2),rendering=dict(lightmap=dict(baked=k!='scene_look',uv_set='TEXCOORD_1',size_px=int(r.choice([128,256,512,1024])),texels_per_m_min=tex),tonemapper=tone,exposure=dict(mode=mode,ev100=ev,span_max_ev=8),probes=dict(required=True,size_px=int(r.choice([128,256])),blend_m=[.25,5],box_projection_indoors=True),shadows=dict(cascades=4 if r.random()<.6 else 3,distance_m=int(r.choice([100,200]))),lut=dict(size=lut),bloom=dict(threshold_min=1,intensity_max=bloom),occlusion=dict(radius_m=[.2,1.5],intensity_max=2),hlod=dict(levels=int(r.integers(2,4)) if deep else 1,kinds=['merged_mesh','simplified_mesh']),culling=dict(occluders_flagged=True)),
   nodes=int(r.integers(1,3)),boxes=int(r.integers(2,5)),sizes=[[u(.4,2.5) for _ in range(3)] for _ in range(4)],room=[u(3,9),u(3,9)],objects=int(r.integers(4,12)),far=int(r.choice([40,80])),probes=int(r.integers(1,4)),indoor=bool(r.random()<.6),with_lut=bool(r.random()<.7))
 return B
def main(O,seed,only=None):
 import grade_scene_budget as G
 run(O,seed,only,'scene_budget',G,MAKE,briefs,123)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
