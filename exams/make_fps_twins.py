"""Broken copies of the golden shooter pack, each with one fault, made by editing the finished file. make_fps_twins.py OUT [NAME ...]"""
import json,pathlib,shutil,struct,subprocess,sys,wave
import numpy as np
from grade_fps_slice import GOLD
R,G,T,E,S='SK_Rifle_Carbine','SK_FragGrenade','SK_TacticalTruck','SFX_Truck_Engine_Idle_Loop','SFX_Rifle_Shot_Dry'
class Edit:
 def __init__(s,n):b=(GOLD/f'{n}.glb').read_bytes();k=struct.unpack_from('<I',b,12)[0];s.j=json.loads(b[20:20+k]);s.b=bytearray(b[28+k:]);s.n={x.get('name'):i for i,x in enumerate(s.j['nodes'])}
 def arr(s,i):
  a=s.j['accessors'][i];v=s.j['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']];t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];return np.frombuffer(s.b,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
 def put(s,i,x):a=s.j['accessors'][i];o=s.j['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0);d=np.asarray(x,s.arr(i).dtype).tobytes();s.b[o:o+len(d)]=d
 def new(s,x,ct,t):s.b.extend(b'\0'*(-len(s.b)%4));d=np.ascontiguousarray(x).tobytes();s.j['bufferViews'].append(dict(buffer=0,byteOffset=len(s.b),byteLength=len(d)));s.b.extend(d);s.j['accessors'].append(dict(bufferView=len(s.j['bufferViews'])-1,componentType=ct,count=len(x),type=t));return len(s.j['accessors'])-1
 def prim(s,mesh):return s.j['meshes'][s.j['nodes'][s.n[mesh]]['mesh']]['primitives'][0]
 def joint(s,b):return next(k['joints'].index(s.n[b]) for k in s.j['skins'])
 def save(s,p):s.b.extend(b'\0'*(-len(s.b)%4));s.j['buffers']=[dict(byteLength=len(s.b))];d=json.dumps(s.j,separators=(',',':')).encode();d+=b' '*(-len(d)%4);p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(d)+len(s.b))+struct.pack('<II',len(d),0x4E4F534A)+d+struct.pack('<II',len(s.b),0x004E4942)+s.b)
def rot(ax,d):a=np.radians(d)/2;q=[0.,0,0,float(np.cos(a))];q[ax]=float(np.sin(a));return q
def channel(e,clip,bone,path):a=next(a for a in e.j['animations'] if a['name']==clip);return next(a['samplers'][c['sampler']] for c in a['channels'] if c['target']['node']==e.n[bone] and c['target']['path']==path)
def muzzle(e):e.j['nodes'][e.n['socket_muzzle']]['rotation']=rot(1,1.5)
def five(e):
 a=e.prim(R+'_LOD0')['attributes'];w,j=e.arr(a['WEIGHTS_0']).copy(),e.arr(a['JOINTS_0']).copy();i=np.flatnonzero(j[:,0]==e.joint('magazine'))[100];w[i]=[.6,.1,.1,.1];j[i]=[j[i,0],e.joint('receiver'),e.joint('trigger'),e.joint('bolt_carrier')];e.put(a['WEIGHTS_0'],w);e.put(a['JOINTS_0'],j);W=np.zeros((len(w),4),'<f4');K=np.zeros((len(w),4),'u1');W[i,0]=.1;K[i,0]=e.joint('charging_handle');a['WEIGHTS_1']=e.new(W,5126,'VEC4');a['JOINTS_1']=e.new(K,5121,'VEC4')
def noao(e):e.j['materials'][0].pop('occlusionTexture')
def late(e):
 done=set()
 for a in e.j['animations']:
  for s in a['samplers']:
   if s['input'] not in done:done.add(s['input']);k=e.arr(s['input'])+1/30;e.put(s['input'],k);A=e.j['accessors'][s['input']];A['min'],A['max']=[float(k.min())],[float(k.max())]
def sink(e):
 for w in ('wheel_FL','wheel_FR','wheel_RL','wheel_RR'):e.j['nodes'][e.n[w]]['translation'][1]-=.02
 done=set()
 for s in e.j['animations'][0]['samplers']:
  c=next(c for c in e.j['animations'][0]['channels'] if e.j['animations'][0]['samplers'][c['sampler']] is s)
  if c['target']['path']=='translation' and c['target']['node'] in [e.n[w] for w in ('wheel_FL','wheel_FR','wheel_RL','wheel_RR')] and s['output'] not in done:done.add(s['output']);x=e.arr(s['output']).copy();x[:,1]-=.02;e.put(s['output'],x)
def lod(e):e.j['nodes'][e.n[R+'_LOD1']]['mesh']=e.j['nodes'][e.n[R+'_LOD0']]['mesh']
def wall(e):
 p=e.prim(R+'_LOD0');f=e.arr(p['indices']).reshape(-1,3).copy();v=e.arr(p['attributes']['POSITION']);n=e.arr(p['attributes']['NORMAL']);m=e.arr(p['attributes']['JOINTS_0'])[:,0]==e.joint('magazine');k=(n[f][:,:,0]>.999).all(1)&m[f].all(1)&(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>2e-4);assert k.any();f[k]=f[k][:,:1];e.put(p['indices'],f.reshape(-1,1))
def soft(e):
 a=e.prim(T+'_LOD0')['attributes'];v,n=e.arr(a['POSITION']),e.arr(a['NORMAL']).copy();_,i=np.unique(np.round(v/.04).astype(int),axis=0,return_inverse=True);i=i.ravel();s=np.zeros((i.max()+1,3));np.add.at(s,i,n);l=np.linalg.norm(s,axis=1,keepdims=True);q=(s/np.maximum(l,1e-9))[i];e.put(a['NORMAL'],np.where(l[i]>.2,q,n))
def stretch(e):a=e.prim(R+'_LOD0')['attributes'];t=e.arr(a['TEXCOORD_0']).copy();m=e.arr(a['JOINTS_0'])[:,0]==e.joint('magazine');t[m]=t[m].mean(0)+(t[m]-t[m].mean(0))*.6;e.put(a['TEXCOORD_0'],t)
def tilted(e):e.j['nodes'][e.n['wheel_FL']]['rotation']=rot(1,4)
def huge(e):e.j['nodes'][e.n[G]]['scale']=[2.54]*3
def nohull(e):e.j['nodes'][e.n['UCX_SK_TacticalTruck_02']]['name']='Collision_Cab'
def dent(e):a=e.prim('UCX_'+G)['attributes']['POSITION'];v=e.arr(a).copy();b=np.linalg.norm(v-v[np.argmax(v[:,0])],axis=1)<1e-6;v[b]*=[.55,1,1];e.put(a,v)
def early(e):
 s=channel(e,'Grenade_PullPin','spoon','rotation');q=e.arr(s['output']).copy();e.put(s['output'],np.r_[q[8:],np.repeat(q[-1:],8,0)])
def stuck(e):s=channel(e,'Rifle_Fire_Cycle','bolt_carrier','translation');x=e.arr(s['output']).copy();x[-1,2]-=.004;e.put(s['output'],x)
def spin(e,g):
 for w in ('wheel_FL','wheel_FR','wheel_RL','wheel_RR'):
  c=channel(e,'Truck_Wheel_Spin_Loop',w,'rotation');q=e.arr(c['output']).copy();e.put(c['output'],g(q))
def hitch(e):spin(e,lambda q:np.r_[q[:1],q[:1],q[2:]])
def ease(e):spin(e,lambda q:np.array([[np.sin(a/2),0,0,np.cos(a/2)] for a in (lambda t:2*np.pi*(t-.03*np.sin(2*np.pi*t)))(np.linspace(0,1,len(q)))]))
def swap(e,paint=0):
 import io;from PIL import Image
 m=e.j['materials'][0];i=e.j['images'][e.j['textures'][m['pbrMetallicRoughness']['metallicRoughnessTexture']['index']]['source']];v=e.j['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);R_,G_,B_=Image.open(io.BytesIO(bytes(e.b[o:o+v['byteLength']]))).convert('RGB').split();f=io.BytesIO();Image.merge('RGB',(R_,G_,B_.point(lambda x:max(x,89))) if paint else (R_,B_,G_)).save(f,'PNG');e.b.extend(b'\0'*(-len(e.b)%4));v['byteOffset']=len(e.b);v['byteLength']=len(f.getvalue());e.b.extend(f.getvalue());i['mimeType']='image/png'
def wav(n):
 with wave.open(str(GOLD/f'{n}.wav')) as w:return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
def out(p,x):
 with wave.open(str(p),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(np.clip(np.round(x),-32768,32767).astype('<i2').tobytes())
def mp3(p):
 x=wav(E);q=p.with_suffix('.tmp.wav');out(q,np.r_[x,np.zeros(1920)]);subprocess.run([shutil.which('ffmpeg') or 'ffmpeg','-v','error','-y','-i',str(q),'-c:a','libmp3lame','-b:a','192k',str(p)],check=True);q.unlink()
def gap(p):x=wav(E);x[-1920:]=0;out(p,x)
TWINS={ # name: (file, how, the check that must catch it, asked for by the user)
 'muzzle_socket_turned':(R,muzzle,'socket_alignment',1),'fifth_bone_on_one_magazine_point':(R,five,'bones_and_weights',1),'occlusion_dropped':(G,noao,'orm_with_occlusion',1),'loop_starts_on_frame_one':(T,late,'clip_frames',1),'loop_hitches_on_frame_one':(T,hitch,'moving_parts',1),'wheels_two_cm_under_ground':(T,sink,'size_and_ground',1),'mp3_with_40_ms_gap':(E+'.mp3',mp3,'length_and_format',1),'shot_clips':(S+'.wav',lambda p:out(p,wav(S)*1.45),'true_peak_and_dc',1),
 'spin_speeds_up_and_slows':(T,ease,'moving_parts',0),'roughness_and_metal_swapped':(R,swap,'metal_is_on_or_off',0),'paint_is_one_third_metal':(G,lambda e:swap(e,1),'metal_is_on_or_off',0),'lod1_is_lod0':(R,lod,'triangle_budgets',0),'magazine_side_missing':(R,wall,'closed_solids',0),'panels_smoothed_over_edges':(T,soft,'flat_faces_shade_flat',0),'magazine_texture_stretched':(R,stretch,'even_texel_density',0),'wheel_joint_turned_4_degrees':(T,tilted,'joint_axes',0),'exported_in_inches':(G,huge,'size_and_ground',0),'cab_hull_misnamed':(T,nohull,'collision_hull',0),'hull_with_a_dent':(G,dent,'collision_hull',0),'lever_opens_before_pin_is_out':(G,early,'moving_parts',0),'bolt_stops_4_mm_short':(R,stuck,'moving_parts',0),
 'loop_ends_in_40_ms_of_silence':(E+'.wav',gap,'clean_ends',0),'shot_sits_off_center':(S+'.wav',lambda p:out(p,wav(S)*.9+90),'true_peak_and_dc',0),'shot_cut_short':(S+'.wav',lambda p:out(p,wav(S)[:-4800]),'length_and_format',0),'idle_6_db_too_loud':(E+'.wav',lambda p:out(p,wav(E)*1.6),'clean_ends',0),'shot_ends_in_a_click':(S+'.wav',lambda p:out(p,np.r_[wav(S)[:-20],np.full(20,2500.)]),'clean_ends',0)}
def make(O,names=None):
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);r={}
 for k in names or TWINS:
  n,f,c,_=TWINS[k];p=O/(f'{n}--{k}.glb' if '.' not in n else n.replace('.',f'--{k}.'))
  if '.' in n:f(p)
  else:e=Edit(n);f(e);e.save(p)
  r[k]=(p,c)
 return r
if __name__=='__main__':
 from grade_fps_slice import grade
 bad=0
 for k,(p,c) in make(sys.argv[1],sys.argv[2:]).items():F=[x[0] for x in grade(p) if not x[3]];ok=c in F;bad+=not ok;print('caught' if ok else 'MISSED',k,'by',F,next((str(x[1])[:90] for x in grade(p) if x[0]==c),''))
 raise SystemExit(bool(bad))
