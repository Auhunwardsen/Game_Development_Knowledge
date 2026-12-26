"""Grade the first-person shooter pack from its finished files alone. grade_fps_slice.py [FOLDER] [--tools] [--save FILE]
The measurements share no code with lab/fps_slice, which built the pack. Axes in the files: X to the left, Y up, Z forward, meters."""
import io,json,math,pathlib,re,shutil,subprocess,sys,tempfile,wave
import numpy as np
from PIL import Image
from glb import Glb,weld,areas,open_edges,volume
HERE=pathlib.Path(__file__).resolve().parent;GOLD=HERE/'golden/fps_slice'
W4=('wheel_FL','wheel_FR','wheel_RL','wheel_RR')
SPEC=dict(
 SK_Rifle_Carbine=dict(tris=18000,size=[(.04,.08),(.25,.40),(.70,.95)],ground=None,tex=2048,density=(10.24,20.48),flat=.0085,bones=dict(root=None,receiver='root',bolt_carrier='receiver',magazine='receiver',trigger='receiver',charging_handle='receiver'),clips=dict(Rifle_Fire_Cycle=6,Rifle_Reload_Tactical=60),hulls=0),
 SK_FragGrenade=dict(tris=3500,size=[(.05,.09),(.09,.11),(.05,.09)],ground=.002,tex=1024,density=(20,80),flat=.003,bones=dict(root=None,pin='root',spoon='root'),clips=dict(Grenade_PullPin=30),hulls=1,slack=.004,loose=('pin','spoon')),
 SK_TacticalTruck=dict(tris=25000,size=[(1.8,2.2),(1.9,3.),(4.6,5.)],ground=.002,tex=2048,density=(1,8),flat=.06,bones=dict(root=None,turret_ring='root',**{w:'root' for w in W4}),clips=dict(Truck_Wheel_Spin_Loop=30),hulls=5,slack=.08,loose=W4))
SOUND=dict(SFX_Rifle_Shot_Dry=dict(s=.4,rise=.02),SFX_Rifle_Mag_Click=dict(s=.25,rise=.1),SFX_Grenade_PinPull=dict(s=.3,rise=.15),SFX_Grenade_Explode=dict(s=1.5,rise=.12),SFX_Truck_Engine_Idle_Loop=dict(s=4.,loop=True,lufs=-18))
MODEL=['triangle_budgets','size_and_ground','closed_solids','flat_faces_shade_flat','even_texel_density','bones_and_weights','joint_axes','orm_with_occlusion','metal_is_on_or_off','clip_frames','moving_parts']
CHECKS=dict(SK_Rifle_Carbine=MODEL+['socket_alignment'],SK_FragGrenade=MODEL+['collision_hull'],SK_TacticalTruck=MODEL+['collision_hull'])
AUDIO=['length_and_format','true_peak_and_dc','clean_ends'];ang=lambda R:math.degrees(math.acos(min(1,max(-1,(np.trace(R)-1)/2))))
def model(path,only=None):
 p=pathlib.Path(path);n=re.sub(r'--.*','',p.stem);s=SPEC[n];g=Glb(p);O=[]
 def check(name,f):
  try:v,limit,ok=f()
  except Exception as e:v,limit,ok=f'unreadable: {type(e).__name__} {e}'[:120],'a readable, complete file',False
  O.append((name,v,limit,bool(ok)))
 lod=[f'{n}_LOD{i}' for i in range(3)];M={}
 def mesh(i):
  if i not in M:M[i]=g.mesh(lod[i],True)
  return M[i]
 def prim(i):return g.j['meshes'][g.nodes[g.name[lod[i]]]['mesh']]['primitives'][0]['attributes']
 def joints():return g.j['skins'][g.nodes[g.name[lod[0]]]['skin']]['joints']
 def of(b,i=0):m=mesh(i);k=joints().index(g.name[b]);return m['v'][(m['joints'][np.arange(len(m['v'])),m['weights'].argmax(1)]==k)]
 def posed(i):
  # What an engine draws: every point moved by its joints (rest pose times inverse bind), not the stored points.
  m=mesh(i);W=g.world();k=g.j['skins'][g.nodes[g.name[lod[i]]]['skin']];B=g.acc(k['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1);Q=np.stack([W[j]@b for j,b in zip(k['joints'],B)]);a=prim(i);out=np.zeros((len(m['v']),3));v=np.c_[g.acc(a['POSITION']).astype(float),np.ones(len(m['v']))]
  for s_ in range(sum(x.startswith('JOINTS_') for x in a)):
   J=g.acc(a[f'JOINTS_{s_}']).astype(int);w=g.acc(a[f'WEIGHTS_{s_}']).astype(float)
   for c in range(4):out+=w[:,c,None]*np.einsum('nij,nj->ni',Q[J[:,c]],v)[:,:3]
  return out
 def budgets():t=[int((areas(mesh(i)['v'],mesh(i)['f'])>1e-12).sum()) for i in range(3)];return t,f"LOD0 at most {s['tris']}, LOD1 at most 50% and LOD2 at most 25% of it",0<t[0]<=s['tris'] and 0<t[1]<=.5*t[0] and 0<t[2]<=.25*t[0]
 def size():
  V=[posed(i) for i in range(3)];v=V[0];d=np.ptp(v,axis=0);low=[float(x[:,1].min()) for x in V];ok=all(a<=x<=b for x,(a,b) in zip(d,s['size']));near=all(np.abs(np.ptp(V[i],axis=0)[2]-d[2])<.03*d[2] for i in (1,2))
  if s['ground'] is None:return d.round(3).tolist(),f"width, height, length in meters within {s['size']}; the grip or receiver holds the origin",ok and near and v[:,2].min()<-.1 and np.linalg.norm(v,axis=1).min()<.03
  return [*d.round(3).tolist(),[round(x*1000,1) for x in low]],f"meters within {s['size']}; lowest point of LOD0 within {s['ground']*1000:.0f} mm of 0, LOD1 and LOD2 within 15 mm",ok and near and abs(low[0])<=s['ground'] and all(abs(x)<=.015 for x in low[1:])
 def solid():
  r=[];ok=True
  for i in range(3):m=mesh(i);u,f=weld(m['v'],m['f']);k=joints();o=open_edges(f);V=volume(u,f);r.append((int(o),round(V*1e6,1)));ok&=o==0 and V>0
  return r,'0 open edges and a positive volume at every detail level',ok
 def shade():
  m=mesh(0);v,f=m['v'],m['f'];e=np.stack([v[f[:,(k+1)%3]]-v[f[:,k]] for k in range(3)],1);c=np.cross(e[:,0],-e[:,2]);A=np.linalg.norm(c,axis=1);alt=A/np.maximum(np.linalg.norm(e,axis=2).max(1),1e-12);big=alt>s['flat'];fn=c[big]/A[big,None];d=np.degrees(np.arccos(np.clip((m['n'][f[big]]*fn[:,None]).sum(2),-1,1)));w=float(d.max());return round(w,1),'degrees between corner normals and the face, at most 17 on every face wider than '+f"{s['flat']*1000:g} mm; narrower ones are bevels and round shoulders",w<=17
 def density():
  m=mesh(0);v,f,t=m['v'],m['f'],m['uv']*s['tex'];A=areas(v,f);a,b,c=(t[f[:,k]] for k in range(3));U=np.abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0])/2;k=A>np.percentile(A,30);q=np.sqrt(U[k]/A[k])/100;w=A[k];o=np.argsort(q);cum=np.cumsum(w[o])/w.sum();lo,mid,hi=(float(q[o][np.searchsorted(cum,x)]) for x in (.03,.5,.97));return [round(x,2) for x in (lo,mid,hi)],f"pixels per cm (3%, middle, 97% of the surface): middle within {s['density']}, the others within 20% of it",s['density'][0]<=mid<=s['density'][1]+.01 and lo>=.8*mid and hi<=1.2*mid and m['uv'].min()>=0 and m['uv'].max()<=1
 def bones():
  J=joints();names={g.nodes[j].get('name'):j for j in J};bad=[b for b in s['bones'] if b not in names]+[x for x in names if x not in s['bones']];bad+=[f'{b} under the wrong parent' for b,q in s['bones'].items() if b in names and q and g.nodes[g.parent[names[b]]].get('name')!=q];top=0;off=0.
  for i in range(3):
   a=prim(i);w=np.concatenate([g.acc(a[k]).astype(float) for k in sorted(a) if k.startswith('WEIGHTS_')],1);j=np.concatenate([g.acc(a[k]).astype(int) for k in sorted(a) if k.startswith('JOINTS_')],1);top=max(top,int((w>1e-4).sum(1).max()));off=max(off,float(np.abs(w.sum(1)-1).max()));bad+=['joint number'] if j.max()>=len(J) else []
   bad+=[f'{b} moves nothing at LOD{i}' for b in s['bones'] if b!='root' and b in names and not (j[w>.5]==J.index(names[b])).any()]
  return bad or [top,round(off,5)],'the bones of the brief, 1 to 4 influences per point, weights that add to 1',not bad and top<=4 and off<.005
 def axes():
  W=g.world();r={b:round(ang(W[g.name[b]][:3,:3]),2) for b in s['bones']};bad={b:x for b,x in r.items() if x>.1}
  for w in s['bones']:
   if w.startswith('wheel'):
    v=of(w);c=W[g.name[w]][:3,3];q=np.abs((v.min(0)+v.max(0))/2-c)[1:].max()
    if q>.004:bad[w]=f'{q*1000:.0f} mm off its wheel'
  if s['bones'].get('wheel_FL'):x=[W[g.name[w]][:3,3] for w in W4];bad.update({} if x[0][0]>0>x[1][0] and x[0][2]>0>x[2][2] and x[2][0]>0>x[3][0] else {'wheels':'swapped'})
  return bad or 'ok','every joint has X left, Y up, Z forward within 0.1 degrees; wheels turn around their own middle',not bad
 def orm():
  m=g.j['materials'];assert len(m)==1;m=m[0];p=m['pbrMetallicRoughness'];src=lambda t:g.j['textures'][t['index']]['source'];o,r=m.get('occlusionTexture'),p.get('metallicRoughnessTexture')
  if not o:return 'no occlusion texture','one ORM picture used for occlusion, roughness and metal',False
  v=g.j['bufferViews'][g.j['images'][src(r)]['bufferView']];im=np.asarray(Image.open(io.BytesIO(g.bin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'),float);sd=[round(float(im[...,k].std()),1) for k in range(3)];return [im.shape[0],sd],f"{s['tex']} px, one ORM picture for occlusion, roughness and metal, each channel with content",src(o)==src(r) and im.shape[:2]==(s['tex'],)*2 and min(sd)>3 and 'baseColorTexture' in p
 def metal():
  # Read the picture only where the surface uses it: 40,000 random points, spread by real area.
  m=mesh(0);x=g.j['textures'][g.j['materials'][0]['pbrMetallicRoughness']['metallicRoughnessTexture']['index']]['source'];v=g.j['bufferViews'][g.j['images'][x]['bufferView']];im=np.asarray(Image.open(io.BytesIO(g.bin[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'));A=areas(m['v'],m['f']);r=np.random.default_rng(1);k=r.choice(len(A),40000,p=A/A.sum());a,b=r.random((2,40000));z=a+b>1;a[z],b[z]=1-a[z],1-b[z];t=m['uv'][m['f'][k]];q=t[:,0]+a[:,None]*(t[:,1]-t[:,0])+b[:,None]*(t[:,2]-t[:,0]);q=(q*im.shape[0]).astype(int).clip(0,im.shape[0]-1);c=im[q[:,1],q[:,0]];mid=float(((c[:,2]>38)&(c[:,2]<217)).mean());on=float((c[:,2]>=217).mean());ro=float((c[:,1]<26).mean())
  return [round(mid,3),round(on,3),round(ro,3)],'share of the surface with half metal (at most 0.02), with metal (0.002 to 0.8), and mirror smooth (at most 0.02)',mid<=.02 and .002<=on<=.8 and ro<=.02
 def frames():
  A={a['name']:a for a in g.j['animations']};bad=[c for c in s['clips'] if c not in A]+[c for c in A if c not in s['clips']]
  for c,N in s['clips'].items():
   if c in A:
    t=[g.acc(q['input']).ravel().astype(float)*30 for q in A[c]['samplers']];a,b=min(x[0] for x in t),max(x[-1] for x in t)
    if abs(a)>1e-3 or abs(b-N)>1e-2:bad.append(f'{c} runs {a:.2f} to {b:.2f}')
  return bad or 'ok','first key on frame 0, last key on frame '+', '.join(map(str,s['clips'].values()))+' at 30 fps',not bad
 def motion():
  bad=[];R=lambda c:(lambda P:(P,[g.world(p) for p in P]))(g.clip(c,30)[1]);loc=lambda W,b:np.array([np.linalg.inv(w[g.name[s['bones'][b]]])@w[g.name[b]] for w in W])
  if n=='SK_Rifle_Carbine':
   P,W=R('Rifle_Fire_Cycle');L=loc(W,'bolt_carrier');z=L[:,2,3]-L[0,2,3];bad+=[] if z.min()<-.05 and z[1:3].min()==z.min() and abs(z[-1])<5e-4 and np.abs(L[:,:2,3]-L[0,:2,3]).max()<5e-4 else [f'bolt travels {z.min()*1000:.0f} mm and ends {z[-1]*1000:.1f} mm off'];T=loc(W,'trigger');bad+=[] if max(ang(T[0,:3,:3].T@x[:3,:3]) for x in T)>8 else ['trigger still']
   P,W=R('Rifle_Reload_Tactical');L=loc(W,'magazine');y=L[:,1,3]-L[0,1,3];bad+=[] if y.min()<-.2 and abs(y[-1])<5e-4 else ['magazine does not leave and return'];B,C=(loc(W,b)[:,2,3] for b in ('bolt_carrier','charging_handle'));seat=np.flatnonzero(np.abs(y)>.002).max();pull=np.flatnonzero(B-B[0]<-.01).min();bad+=[] if B.min()-B[0]<-.05 and C.min()-C[0]<-.05 and abs(B[-1]-B[0])<5e-4 and pull>seat else ['bolt is not released after the magazine is in']
  elif n=='SK_FragGrenade':
   P,W=R('Grenade_PullPin');L=loc(W,'pin');d=L[:,:3,3]-L[0,:3,3];e=np.linalg.norm(d[-1]);T=loc(W,'spoon');a=np.array([ang(T[0,:3,:3].T@x[:3,:3]) for x in T]);out=np.linalg.norm(d,axis=1)[np.flatnonzero(a>2).min()] if (a>2).any() else 0;ax=abs(d[-1]@L[0,:3,0])/max(e,1e-9);bad+=[] if e>.035 and ax>.99 else [f'pin moves {e*1000:.0f} mm, {ax:.2f} along its axis'];bad+=[] if a.max()>80 and out>.030 and abs(a[-1]-a[-2])<4 else [f'lever opens {a.max():.0f} degrees when the pin is {out*1000:.0f} mm out']
  else:
   P,W=R('Truck_Wheel_Spin_Loop');m=mesh(0);k=joints()
   for w in W4:
    T=loc(W,w)[:,:3,:3];st=[T[i].T@T[i+1] for i in range(len(T)-1)];a=np.array([math.degrees(math.atan2(x[2,1],x[1,1])) for x in st]);side=max(np.abs(x[:,0]-[1,0,0]).max() for x in st);v=of(w)-W[0][g.name[w]][:3,3];low=min(float((v@x.T)[:,1].min()) for x in T)+W[0][g.name[w]][1,3]
    if np.abs(a-12).max()>.2 or side>1e-3 or ang(T[0].T@T[-1])>.1 or low<-.004:bad.append(f'{w}: {a.min():.1f} to {a.max():.1f} degrees a frame, lowest {low*1000:.0f} mm')
  return bad or 'ok',dict(SK_Rifle_Carbine='bolt goes back 50 mm or more within 2 frames and returns; magazine leaves and returns, then the bolt is released',SK_FragGrenade='pin leaves along its own axis, and the lever opens only after it is 30 mm out',SK_TacticalTruck='each wheel turns 12 degrees forward every frame, ends where it began and never sinks under the ground')[n],not bad
 def sockets():
  W=g.world();v=mesh(0)['v'];bad=[];want=dict(socket_muzzle=None,socket_optic=None,socket_foregrip=None)
  for k in want:
   i=g.name[k];a=ang(W[i][:3,:3]);q=W[i][:3,3];bad+=[f'{k} turned {a:.1f} degrees'] if a>.25 else [];bad+=[f'{k} not on the receiver'] if g.nodes[g.parent[i]].get('name')!='receiver' else [];bad+=[f'{k} has a mesh'] if 'mesh' in g.nodes[i] else []
   if k=='socket_muzzle':end=v[v[:,2]>v[:,2].max()-.001];c=(end.min(0)+end.max(0))/2;d=np.abs(q-c).max();bad+=[f'muzzle {d*1000:.1f} mm off the end of the barrel'] if d>.001 else []
   else:
    near=v[(np.abs(v[:,0])<.012)&(np.abs(v[:,2]-q[2])<.03)];y=near[:,1].max() if k=='socket_optic' else near[:,1].min();bad+=[f'{k} {abs(q[1]-y)*1000:.1f} mm off the surface'] if abs(q[1]-y)>.002 or abs(q[0])>1e-4 else []
  return bad or 'ok','three empty nodes under the receiver, Z forward and Y up within 0.25 degrees, on the end of the barrel, the top rail and the underside',not bad
 def hull():
  H=[x for x in g.name if x.startswith('UCX_')];want=[f'UCX_{n}'] if s['hulls']==1 else [f'UCX_{n}_{i:02d}' for i in range(s['hulls'])];bad=[] if sorted(H)==sorted(want) else [f'names {sorted(H)}'];m=mesh(0);k=[joints().index(g.name[b]) for b in s['loose']];v=m['v'][~np.isin(m['joints'][np.arange(len(m['v'])),m['weights'].argmax(1)],k)];v=v[~((v[:,1]<.5)|(np.abs(v[:,0])>.84)&(v[:,1]>1.34)|(v[:,1]>2.4))] if n=='SK_TacticalTruck' else v;best=np.full(len(v),9.)
  for h in H:
   q=g.mesh(h,True);u,f=weld(q['v'],q['f']);c=np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]);c/=np.linalg.norm(c,axis=1,keepdims=True);d=np.einsum('ik,ik->i',c,u[f[:,0]]);bad+=[h+' is not convex'] if (u@c.T-d).max()>1e-4 or open_edges(f) or volume(u,f)<=0 else [];bad+=[h+' has too many corners'] if len(u)>96 else [];best=np.minimum(best,(v@c.T-d).max(1))
  out=float(best.max());bad+=[f'model sticks out {out*1000:.0f} mm'] if out>s['slack'] else [];return bad or [len(H),round(out*1000,1)],f"{', '.join(want[:1])}{' and on' if len(want)>1 else ''}: closed, convex, and the body no more than {s['slack']*1000:.0f} mm outside"+(' (axles, mirrors, air intake and aerial are left out on purpose)' if n=='SK_TacticalTruck' else ''),not bad
 F=dict(zip(MODEL,(budgets,size,solid,shade,density,bones,axes,orm,metal,frames,motion)),socket_alignment=sockets,collision_hull=hull)
 for c in CHECKS[n]:check(c,F[c])
 return O
def decode(p):
 """Samples, rate. A WAV is read directly; anything else goes through FFmpeg."""
 if p.suffix=='.wav':
  with wave.open(str(p)) as w:assert w.getsampwidth()==2;return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels())/32768,w.getframerate()
 r=subprocess.run([shutil.which('ffmpeg') or 'ffmpeg','-v','error','-i',str(p),'-f','s16le','-ac','1','-ar','48000','-'],capture_output=True,check=True).stdout;return np.frombuffer(r,'<i2').reshape(-1,1)/32768,48000
def kweight(x,sr):
 """Loudness by ITU-R BS.1770 with both gates, for 48 kHz mono."""
 from scipy.signal import lfilter
 assert sr==48000;y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x);y=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y);b,h=int(.4*sr),int(.1*sr);P=np.array([(y[i:i+b]**2).mean() for i in range(0,len(y)-b+1,h)]);L=lambda p:-.691+10*np.log10(np.maximum(p,1e-12));P=P[L(P)>-70];P=P[L(P)>L(P.mean())-10];return float(L(P.mean()))
def sound(path):
 from scipy.signal import resample_poly
 p=pathlib.Path(path);n=re.sub(r'--.*','',p.stem);s=SOUND[n];loop=s.get('loop')
 try:
  x,sr=decode(p);ch=x.shape[1];x=x[:,0];N=round(s['s']*48000);y=np.tile(x,3) if loop else np.r_[np.zeros(64),x,np.zeros(64)];tp=20*math.log10(max(1e-9,np.abs(resample_poly(y,8,1)).max()));dc=abs(float(x.mean()));flat=int((np.abs(x)>=32766/32768).sum());O=[(AUDIO[0],[p.suffix,sr,ch,len(x)],f'WAV or Ogg Vorbis, 48 kHz mono, exactly {N} samples',p.suffix in('.wav','.ogg') and sr==48000 and ch==1 and len(x)==N),(AUDIO[1],[round(tp,2),round(dc,5),flat],'true peak at most -1 dBTP, mean under 0.001, no clipped sample',tp<=-1. and dc<.001 and flat==0)]
  if loop:
   d=np.abs(np.diff(x));seam=abs(float(x[0]-x[-1]))/np.percentile(d,99.5);w=480;r=np.sqrt((np.r_[x[-24000:],x[:24000]][:48000//w*w].reshape(-1,w)**2).mean(1));quiet=float(np.convolve(r,np.ones(3)/3,'valid').min()/np.median(r));L=kweight(np.tile(x,3),sr);O.append((AUDIO[2],[round(seam,2),round(quiet,2),round(L,1)],f"step at the seam at most 1.5 times a usual large one, no 30 ms hole around it (over 0.25 of the usual level), {s['lufs']} LUFS within 0.5",seam<=1.5 and quiet>.25 and abs(L-s['lufs'])<=.5))
  else:e=np.abs(x);m=e.max();first=int(np.argmax(e))/sr;O.append((AUDIO[2],[round(float(e[0]/m),4),round(float(np.abs(x[-48:]).max()/m),4),round(first,3)],f"starts and ends in silence (under 1% of the peak), loudest within {s['rise']} s",e[0]<.01*m and np.abs(x[-48:]).max()<.01*m and first<=s['rise']))
  return O
 except Exception as e:return [(c,f'unreadable: {type(e).__name__}','a readable sound file',False) for c in AUDIO]
def grade(p):p=pathlib.Path(p);return model(p) if p.suffix=='.glb' else sound(p)
def files(d=GOLD):return sorted(p for p in pathlib.Path(d).iterdir() if p.suffix in('.glb','.wav','.ogg','.mp3'))
if __name__=='__main__':
 a=sys.argv[1:];save=a[a.index('--save')+1] if '--save' in a else None;d=pathlib.Path(a[0]) if a and not a[0].startswith('--') else GOLD;bad=0;out={}
 for p in files(d):
  R=grade(p);out[p.name]={c:dict(value=v if isinstance(v,(str,list,int,float)) else str(v),limit=l,passed=k) for c,v,l,k in R};bad+=sum(not r[3] for r in R);print(p.name,f'{sum(r[3] for r in R)} of {len(R)}');[print('  FAIL',c,v,'|',l) for c,v,l,k in R if not k]
 rep=dict(files=out)
 if '--tools' in a:
  import fps_slice_tools as T;rep['programs']=T.run(d);bad+=sum(x['result']=='FAIL' for x in rep['programs'].values())
 if save:pathlib.Path(save).write_text(json.dumps(rep,indent=1)+'\n')
 raise SystemExit(bool(bad))
