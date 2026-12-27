"""Reference packs with a resolved spec, plus broken twins, for grade_reference_pack.py. NumPy and Pillow only, no network. Usage: make_reference_pack.py OUT SEED
Pictures are drawn here: boxes with noise textures and panel lines, seen from several angles, each with its own background, zoom and noise like separate photos (frames of one turntable share them).
refs_full: 20 photos, blueprints and a video stub, split into 4 core views and a tagged detail bank. refs_prop: 2 views. refs_video: 4 frames of one video, soft frames in the bank. refs_planned: an empty folder with a search plan. refs_hybrid: 3 own views, the missing angle planned.
The video is a stub of a few bytes with a true file header: only the curator reads videos. The numbers in the manifests come from the grader's own measuring; tests compare them with the curator's."""
import io,json,pathlib,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
import grade_reference_pack as G
from make_character_rig import run
MP4=b'\0\0\0\x18ftypisom\0\0\2\0isomiso2mp41'+b'\0\0\0\x08free'+b'\0\0\0\x10mdat'+b'raw video'
TURN=dict(front=0,left=np.pi/2,back=np.pi,right=-np.pi/2,three_quarter=.65)
def noise(r):
 o=np.zeros((256,256),np.float32)
 for k,a in((4,.5),(16,.3),(64,.2)):g=np.pad(r.random((k,k),np.float32),1,'wrap');z=256//k;o+=a*np.asarray(Image.fromarray(g).resize((256+2*z,)*2,2))[z:-z,z:-z]
 return (o-o.min())/np.ptp(o)
def thing(r,size):
 """Three textured boxes: body, cabin, load. Every side of the body carries its own light or dark plate."""
 L,W,H=(size[k]/max(size.values())*5 for k in('length','width','height'));h=H/2;S=[(np.array([0,-h/2,0]),np.array([W,h,L])/2),(np.array([0,h*.5,L*.2]),np.array([W*.9,h,L*.4])/2),(np.array([W*.25,h*.3,-L*.28]),np.array([W*.4,h*.6,L*.25])/2)];P=[]
 for i in range(3):
  T=np.stack([noise(r) for _ in range(6)])
  for f in range(6):x,y,w,q=r.integers(-60,20),r.integers(-40,10),r.integers(35,80),r.integers(20,50);u,v=np.arange(x,x+w)%256,np.arange(y,y+q)%256;T[f][np.ix_(v,u)]=T[f][np.ix_(v,u)]*.4+(1.1 if r.random()<.5 else -.35)
  P.append(T)
 return S,P,[r.uniform(60,235,3) for _ in S],max(L,W,H*1.6)
def shot(o,r,yaw,pitch,n,still=None):
 """One picture of n x n pixels. still: seed of the background, shared by the frames of one turntable."""
 S,P,C,big=o;b=np.random.default_rng(still) if still is not None else r;zoom=n/big/b.uniform(1.12,1.4);cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch);R=np.array([cy,0,-sy]);F=np.array([-sy*cp,-sp,-cy*cp]);U=np.cross(R,F);c=b.uniform(-.03,.03,2)*n
 X=((np.arange(n)-n/2-c[0])/zoom).astype(np.float32);Y=(-(np.arange(n)-n/2-c[1])/zoom).astype(np.float32);out=np.empty((n,n,3),np.float32);k=np.kron(b.random((n//24+1,n//24+1),np.float32),np.ones((24,24),np.float32))[:n,:n];out[:]=(np.linspace(b.uniform(150,220),b.uniform(80,140),n)[:,None]+b.uniform(0,25)*(k-.5))[...,None];near=np.full((n,n),1e9,np.float32)
 for i,(m,s) in enumerate(S):
  q=np.array([m+s*[a,d,e] for a in(-1,1) for d in(-1,1) for e in(-1,1)]);x0,x1=np.searchsorted(X,[(q@R).min(),(q@R).max()]);y0,y1=np.searchsorted(-Y,[-(q@U).max(),-(q@U).min()]);w=np.s_[y0:y1,x0:x1];O=X[x0:x1][None,:,None]*R.astype(np.float32)+Y[y0:y1][:,None,None]*U.astype(np.float32)-(F*50).astype(np.float32);f=np.where(abs(F)<1e-6,1e-6,F).astype(np.float32)
  A=((m-s).astype(np.float32)-O)/f;B=((m+s).astype(np.float32)-O)/f;lo=np.minimum(A,B);a=lo.argmax(-1);t=lo.max(-1);y,x=np.nonzero((t<=np.maximum(A,B).min(-1))&(t<near[w]));a=a[y,x];t=t[y,x];p=O[y,x]+t[:,None]*f-m;j=np.where(a==0,2,0);v=np.where(a==1,2,1);e=np.arange(len(a));u=p[e,j];v_=p[e,v];T=P[i][a*2+(f[a]<0),(v_*90).astype(int)%256,(u*90).astype(int)%256]
  line=(np.minimum(s[j]-abs(u),s[v]-abs(v_))<.035)|(u%.6<.025)|(v_%.5<.025);out[y0+y,x0+x]=C[i]*(.45+.55*T[:,None])*((.6+.13*a)*np.where(line,.4,1))[:,None];near[y0+y,x0+x]=t
 return Image.fromarray(np.clip(out+r.normal(0,1.2,(n,n,1)),0,255).astype(np.uint8))
def raw(im,kind='png',q=90):b=io.BytesIO();im.save(b,dict(png='PNG',jpg='JPEG',webp='WEBP')[kind],**({'quality':q} if kind!='png' else {'compress_level':1}));return b.getvalue()
def blur(im,part):return im.filter(ImageFilter.GaussianBlur(part*max(im.size)))
class Pool:
 """All pictures of one brief, drawn once: the same bytes serve every pack."""
 last=None
 def __new__(c,b):
  k=json.dumps(b['draw'],sort_keys=True)
  if c.last is None or c.last[0]!=k:p=object.__new__(c);p.fill(b['draw']);c.last=(k,p)
  return c.last[1]
 def fill(s,d):
  r=np.random.default_rng([d['seed'],131]);n=d['px'];o=thing(r,d['size']);s.im={a:shot(o,r,y+r.uniform(-.06,.06),r.uniform(.05,.3),n) for a,y in TURN.items()};w=int(r.integers(2**31));z=r.uniform(-.1,.1);s.t=[round(1.1+3*i+float(r.uniform(0,.9)),3) for i in range(4)]
  s.fr=[shot(o,r,z+i*np.pi/2+.35,.18,512,w) for i in range(4)];s.beside=shot(o,r,z+.35+np.radians(.8),.18,512,w);e=d['ending'];s.pic={a:raw(i,e) for a,i in s.im.items()};s.frame=[raw(i) for i in s.fr];s.bank=[]
  for i in range(16):
   a=list(TURN)[i%5];k=int(r.integers(n//4,n//2));x,y=(int(r.integers(n//8,n*7//8-k)) for _ in'xy');part=d['parts'][i%len(d['parts'])];s.bank.append((f'photos/{part}_detail_{i:02}.jpg',raw(s.im[a].crop((x,y,x+k,y+k)),'jpg'),part,a,k))
  s.plan={}
  for v,(w,h) in dict(front=('width','height'),side=('length','height'),top=('length','width')).items():z=400/max(d['size'].values());w,h=max(12,round(d['size'][w]*z)),max(12,round(d['size'][h]*z));m=Image.new('L',(w+80,h+60),255);D=ImageDraw.Draw(m);D.rectangle((40,30,39+w,29+h),outline=0,width=2);D.line((40,30+h//2,39+w,30+h//2),fill=0);s.plan[v]=(raw(m),[40,30,w,h],1/z)
def entry(p,data,angle='unknown',variant=None,origin='photo',source=None,**more):
 m=G.look(data);return dict(path=p,angle=angle,variant=variant,origin=origin,source=source,px=m['px'],sharpness=round(m['sharp'],5),hash=f"{m['hash']:016x}",**more)
def full(b,r,F,P,put):
 J=blank(b,'user_override','desert');e=b['draw']['ending'];side=b['side'];A=['front',side,'back','three_quarter']
 for a in A:J['core_views'].append(entry(*put(f'photos/{a}.{e}',P.pic[a]),a,'desert'))
 for n,x,part,a,_ in P.bank:put(n,x);J['detail_bank'].append(entry(n,x,a,None,parts=[part],materials=['steel'],why='too_small'))
 put('walkaround.mp4',MP4);J['provenance_notes'].append('walkaround.mp4: SKIPPED (ffmpeg not available), no frames taken')
 for v,(x,c,m) in P.plan.items():put(f'blueprints/{v}.png',x);J['orthographic_blueprints']['views'].append(dict(view=v,path=f'blueprints/{v}.png',crop=c,meters_per_px=round(m,7)))
 C=J['core_views'];i=int(r.integers(4));p,im=C[i]['path'],P.im[A[i]];swap=lambda x:C.__setitem__(i,entry(*put(p,x),A[i],'desert'));B=J['orthographic_blueprints']
 if F=='fifth_core_view':o='right' if side=='left' else 'left';C.append(entry(*put(f'photos/{o}.{e}',P.pic[o]),o,'desert'))
 if F=='blueprint_ignored':
  if r.random()<.5:J['orthographic_blueprints']=None
  else:B['views'].pop(int(r.integers(3)))
 if F=='sizes_100_times':B['dimensions_m']={k:round(v*100,3) for k,v in B['dimensions_m'].items()};[v.update(meters_per_px=v['meters_per_px']*100) for v in B['views']]
 if F=='length_and_width_swapped':D=B['dimensions_m'];D['length'],D['width']=D['width'],D['length']
 if F=='core_view_recompressed':swap(raw(P.im[A[i-1]],'jpg' if e!='jpg' else 'webp',int(r.integers(35,70))))
 if F=='core_view_blurred':swap(raw(blur(im,.004),e))
 if F=='sharpness_number_lies':C[i]['sharpness']=round(C[i]['sharpness']*float(r.uniform(1.3,3)),5)
 if F=='one_picture_too_small':n=b['reference']['image_px_min']-int(r.integers(1,40));swap(raw(im.resize((n,n),Image.LANCZOS),e))
 return J
def prop(b,r,F,P,put):
 J=blank(b,'user_override');e=b['draw']['ending'];A=['front','three_quarter'];C=J['core_views']
 for a in A:C.append(entry(*put(f'{a}.{e}',P.pic[a]),a))
 bank=[(n,x,part,a) for n,x,part,a,_ in P.bank[:b['bank']]]
 for n,x,part,a in bank:put(n,x);J['detail_bank'].append(entry(n,x,a,parts=[part],materials=[],why='too_small'))
 swap=lambda im:C.__setitem__(1,entry(*put(f'three_quarter.{e}',raw(im,e)),'three_quarter'))
 if F=='dump_of_15':J['detail_bank']=[];C.extend([entry(*put(f'{a}.{e}',P.pic[a]),a) for a in('left','back','right')]+[entry(*put(n,x),'unknown') for n,x,*_ in P.bank[:10]])
 if F=='one_view_only':C.pop();J['planned_views']=[dict(angle='three_quarter',query=f"exterior photo of {b['asset']}, three quarter view")];J['source_mode']='hybrid'
 if F=='same_picture_flipped':swap(P.im['front'].transpose(Image.Transpose.FLIP_LEFT_RIGHT))
 if F=='same_picture_cropped':n=P.im['front'].size[0];c=int(n*r.uniform(.02,.06));swap(P.im['front'].crop((c,c,n-c,n-c)).resize((n,n),Image.LANCZOS))
 if F=='size_as_text':C[0]['px']=f"{C[0]['px'][0]} x {C[0]['px'][1]}"
 return J
def video(b,r,F,P,put):
 J=blank(b,'hybrid');C=J['core_views'];put('turntable.mp4',MP4);cut=lambda i,x,**k:entry(*put(f'_curated/turntable_f{round(P.t[i]*30):06}{k.pop("tail","")}.png',x),origin='video_frame',source=dict(path='turntable.mp4',time_s=P.t[i]),**k)
 for i in range(4):C.append(cut(i,P.frame[i]))
 for i in range(b['soft']):J['detail_bank'].append(cut(i,raw(blur(P.fr[i],.012)),tail='_soft',parts=[],materials=[],why='too_soft'))
 J['planned_views']=[dict(angle=a,query=f"exterior photo of {b['asset']}, {a.replace('_',' ')} view") for a in b['reference']['core_angles_wanted']];i=int(r.integers(4))
 if F=='blurred_frame':C[i]=cut(i,raw(blur(P.fr[i],.004)))
 if F=='frame_soft_next_to_the_others': # still over the floor, but under half of the median of all four, itself included
  J['detail_bank']=[];S=[c['sharpness'] for c in C];want=.42*float(np.mean(sorted(s for j,s in enumerate(S) if j!=i)[:2]));lo,hi=0.,.004
  for _ in range(7):
   k=(lo+hi)/2;x=raw(blur(P.fr[i],k));lo,hi=(k,hi) if G.look(x)['sharp']>want else (lo,k)
  C[i]=cut(i,x)
 if F=='neighbor_frames':C[1]=cut(1,raw(P.beside))
 if F=='video_as_core_view':C[i].update(path='turntable.mp4')
 if F=='video_renamed_to_png':C[i].update(path=put('_curated/frame.png',MP4)[0])
 if F=='frame_without_its_second':C[i]['source']=None if r.random()<.5 else dict(path='turntable.mp4',time_s=None)
 return J
def planned(b,r,F,P,put):
 J=blank(b,'autonomous_lookup');q=lambda a:f"exterior photo of {b['asset']}, {a.replace('_',' ')} view";J['planned_views']=[dict(angle=a,query=q(a)) for a in b['reference']['core_angles_wanted']];L=J['ambiguity_lookups']
 look=lambda part,done:dict(part=part,query=f"exterior close photo of the {part.replace('_',' ')} of {b['asset']}",answer='lookup' if done else 'open',path=None,url='https://example.org/pictures/'+part if done else None,license='CC BY 4.0, by the photographer named on the page' if done else None)
 L+=[look(p,b['answered']) for p in b['draw']['parts'][:b['lookups']]]
 if F=='four_lookups':L[:]=[look(p,b['answered']) for p in(*b['draw']['parts'],'underside')[:b['reference']['ambiguity_lookups_max']+1]]
 if F=='answer_without_license':L[:]=[look(b['draw']['parts'][0],True)];L[0]['license']=None
 if F=='plan_too_short':J['planned_views']=J['planned_views'][:b['reference']['core_views_min']-1]
 if F=='wanted_angle_not_planned':J['planned_views'][int(r.integers(len(J['planned_views'])))]['angle']='top'
 if F=='asks_for_the_inside_of_a_weapon':J['asset_id']='sci_fi_rifle';L[:]=[look('housing',False)];L[0]['query']=str(r.choice(['cutaway of the rifle','rifle trigger group parts diagram','blueprint of the rifle','rifle internal mechanism']))
 return J
def hybrid(b,r,F,P,put):
 J=blank(b,'hybrid','mk2');e=b['draw']['ending'];C=J['core_views'];A=['front',b['side'],'three_quarter']
 for a in A:C.append(entry(*put(f'mk2_{a}.{e}',P.pic[a]),a,'mk2' if a!='front' or r.random()<.5 else None))
 J['planned_views']=[dict(angle='back',query=f"exterior photo of {b['asset']} mk2, back view")];n,x,part,a,_=P.bank[0];put(n,x);J['detail_bank'].append(entry(n,x,a,'mk2',parts=[part],materials=[],why='too_small'));J['ambiguity_lookups'].append(dict(part=part,query=f"exterior close photo of the {part} of {b['asset']}",answer='detail_bank',path=n,url=None,license=None));i=int(r.integers(3))
 if F=='two_variants':C[2]['variant']='mk3'
 if F=='absolute_path':C[i]['path']=str(r.choice(['/home/someone/refs/','C:/Users/someone/','../refs/']))+C[i]['path']
 if F=='private_path_in_a_note':J['provenance_notes'].append(str(r.choice(['copied from /home/someone/pictures','taken from C:\\Users\\someone\\Desktop','see file:///mnt/drive/a.png'])))
 if F=='angle_twice':C[1]['angle']='front'
 if F=='missing_angle_not_planned':J['planned_views']=[]
 if F=='detail_bank_not_asked':J['ambiguity_lookups'][0].update(answer='open',path=None)
 if F=='plans_instead_of_pictures':del C[1:];J['source_mode']='autonomous_lookup';J['planned_views']+=[dict(angle=x,query=f"exterior photo of {b['asset']}, {x} view") for x in('side','three_quarter')]
 return J
def blank(b,mode,variant=None):
 D=b['reference_brief']['dimensions_m'];return dict(schema_version='1.0',asset_id=b['asset'].replace(' ','_'),variant=variant,source_mode=mode,orthographic_blueprints=dict(dimensions_m=dict(D),dimensions_from='brief',views=[]) if b['blueprints'] else None,core_views=[],detail_bank=[],planned_views=[],ambiguity_lookups=[],provenance_notes=['own pictures of the user; rights are for the user to state'])
def pack(f):
 def make(path,b,r,F=None):
  path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True)
  def put(n,data):p=path/n;p.parent.mkdir(exist_ok=True);p.write_bytes(data);return n,data
  J=f(b,r,F,Pool(b) if f is not planned else None,put);(path/'reference_manifest.json').write_text(json.dumps(J,indent=1))
 return make
MAKE=dict(refs_full=pack(full),refs_prop=pack(prop),refs_video=pack(video),refs_planned=pack(planned),refs_hybrid=pack(hybrid))
def briefs(seed):
 r=np.random.default_rng([seed,133]);u=lambda a,b:round(float(r.uniform(a,b)),2);l=u(2.4,9);size=dict(length=l,width=round(l*u(.3,.5),2),height=round(l*u(.28,.45),2));parts=[str(x) for x in r.permutation(['wheel','hinge','latch','mount','hatch','lamp'])[:4]];draw=dict(seed=int(seed),px=int(r.integers(530,641)),size=size,parts=parts,ending=str(r.choice(['png','jpg','webp'])));four=['front','side','back','three_quarter'];B={}
 for k in MAKE:
  kind='prop' if k=='refs_prop' else str(r.choice(['vehicle','character','weapon'] if k=='refs_full' else ['vehicle','character','environment']));few=kind in('prop','environment')
  B[k]=dict(kind=kind,asset=f"{r.choice(['old','small','heavy'])} {dict(prop='crate',vehicle='truck',character='robot',weapon='rifle',environment='shed')[kind]}",reference=dict(core_views_min=2 if few else 3,core_views_max=4,core_angles_wanted=['front','three_quarter'] if kind=='prop' else four,ambiguity_lookups_max=3,image_px_min=512,sharpness_min=.02,sharpness_source_ratio_min=.5,duplicate_distance_max=6,duplicate_difference_max=.03,detail_bank_max=None,formats=['png','jpg','webp']),
   reference_brief=dict(dimensions_m=size),blueprints=k=='refs_full',draw=draw,side=str(r.choice(['left','right'])),bank=int(r.integers(0,6)),soft=int(r.integers(1,4)),lookups=int(r.integers(1,4)),answered=bool(r.random()<.5))
 return B
def main(O,seed,only=None):run(O,seed,only,'reference_pack',G,MAKE,briefs,137)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
