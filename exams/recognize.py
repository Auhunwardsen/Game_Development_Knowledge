#!/usr/bin/env python3
"""Can movement be recognized from pictures and from video? Clips are filmed at random angles, distances, light and compression.
Learns on some characters and is tested on characters, cameras and seeds it never saw. Compares video with single pictures and with chance.
Usage: recognize.py CLIP_DIR --write        (CLIP_DIR holds one folder per seed from make_animations.py OUT SEED good; first 75% train, rest test)
       recognize.py CLIP_DIR --blind OUT N  unlabeled film strips for a person or an agent to name, with the key kept in a separate file
       recognize.py --score KEY.json ANSWERS.json"""
import json,pathlib,sys
import numpy as np
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
CL=[('biped',x) for x in ('walk','jog','sprint','jump','stand','grab')]+[('quadruped',x) for x in ('walk','trot','gallop')];NAMES=[f'{a} {b}' for a,b in CL];LOOP={'walk','jog','sprint','trot','gallop'}
def film(A,k,r,p):
 import pixels as X
 from PIL import Image
 a,c=CL[k];V=A[a].clip(c);fps=30;n=60;s=r.uniform(.55,1.25)*(95 if a=='biped' else 150);yaw=r.uniform(-.9,.9)+(np.pi if r.random()<.5 else 0);bg=np.array(r.integers(90,230,3));fg=tuple(int(x) for x in r.integers(20,235,3))
 while abs(np.array(fg)-bg).sum()<150:fg=tuple(int(x) for x in r.integers(20,235,3))
 at=(160+r.uniform(-15,15),215+r.uniform(-10,10));o=int(r.integers(len(V)));F=[]
 for i in range(n):
  j=(o+2*i)%(len(V)-1) if c in LOOP else min(len(V)-1,max(0,2*i-int(o*.15)));im=Image.new('RGB',(320,240),tuple(int(x) for x in bg));X.draw(im,V[j],A[a].f,yaw,s,at,fg);q=np.asarray(im).astype(float)*np.linspace(.92,1.05,240)[:,None,None]+r.normal(0,5,(240,320,1));F.append(np.clip(q,0,255).astype(np.uint8))
 X.write(p,F,fps,crf=int(r.integers(22,34)))
def shape(F):
 """Per-frame outline measurements, scaled by the figure's own size."""
 bg=np.concatenate([F[:,:,:8],F[:,:,-8:]],2).astype(float).mean((0,2))[:,None];M=abs(F.astype(float)-bg).sum(3)>75;out=[]
 M&=np.roll(M,1,1)&np.roll(M,1,2) # drop lone noisy pixels
 S=np.median([np.ptp(np.flatnonzero(m.any(1))) if m.any() else 1 for m in M])+1
 for m in M:
  y,x=np.nonzero(m)
  if len(y)<20:out.append(np.zeros(11));continue
  t,b=y.min(),y.max();h=b-t+1;w=lambda a,c:(lambda q:np.ptp(q) if len(q) else 0)(x[(y>=t+a*h)&(y<=t+c*h)]);out.append(np.array([h,np.ptp(x),x.std(),y.std(),w(0,.2),w(.2,.45),w(.45,.7),w(.7,1),b-F.shape[1]*.85,y.mean()-b,len(y)/S])/S)
 return np.array(out)
def features(Q,video):
 if not video:return Q[len(Q)//2]
 s=Q-Q.mean(0);f=abs(np.fft.rfft(s*np.hanning(len(s))[:,None],axis=0))[1:16];k=np.r_[0:11];return np.r_[Q.mean(0),Q.std(0),Q.min(0),Q.max(0),(f/(f.sum(0)+1e-6)).ravel(),Q[-1]-Q[0]]
def fit(X,y,n,r,steps=1500,l2=2e-3):
 """Plain softmax regression."""
 m,s=X.mean(0),X.std(0)+1e-6;Z=np.c_[(X-m)/s,np.ones(len(X))];W=np.zeros((Z.shape[1],n));Y=np.eye(n)[y];V=0
 for _ in range(steps):P=np.exp((lambda q:q-q.max(1,keepdims=True))(Z@W));P/=P.sum(1,keepdims=True);V=.9*V-.3*(Z.T@(P-Y)/len(Z)+l2*W);W=W+V
 return lambda x:(np.c_[(x-m)/s,np.ones(len(x))]@W).argmax(1)
def clips(root,per=3):
 import multiprocessing as mp
 D=sorted((p for p in root.iterdir() if p.is_dir()),key=lambda p:int(p.name))
 with mp.Pool() as P:return D,P.starmap(one,[(d,per) for d in D])
def one(d,per):
 import pixels as X
 import tempfile
 A={a:X.Actor(d/f'{a}.glb') for a in ('biped','quadruped')};r=np.random.default_rng([int(d.name),11]);o=[]
 with tempfile.TemporaryDirectory() as t:
  for k in range(len(CL)):
   for _ in range(per):p=pathlib.Path(t)/'c.mp4';film(A,k,r,p);o.append((k,shape(X.read(p)[0])))
 return o
def main(a):
 if a[0]=='--score':
  k,q=(json.loads(pathlib.Path(p).read_text()) for p in a[1:3]);ok=[k[i]==q.get(i) for i in k];[print('miss',i,'was',k[i],'answered',q.get(i)) for i in k if k[i]!=q.get(i)];print(f'{sum(ok)}/{len(ok)}');return 0
 root=pathlib.Path(a[0])
 if '--blind' in a:
  import pixels as X
  from PIL import Image,ImageDraw
  out=pathlib.Path(a[2]);N=int(a[3]);out.mkdir(parents=True,exist_ok=True);r=np.random.default_rng();D=[p for p in root.iterdir() if p.is_dir()];key={};rows=[]
  for i in range(N):
   d=D[r.integers(len(D))];k=int(r.integers(len(CL)));film({x:X.Actor(d/f'{x}.glb') for x in ('biped','quadruped')},k,r,out/'c.mp4');F=X.read(out/'c.mp4')[0];s=np.concatenate([F[j][40:235,60:260] for j in range(0,32,4)],1);im=Image.fromarray(s);ImageDraw.Draw(im).text((4,4),f'{i+1}',fill=(255,0,0));rows.append(np.asarray(im));key[str(i+1)]=NAMES[k]
  (out/'c.mp4').unlink();Image.fromarray(np.concatenate(rows,0)).save(out/'strips.png');(out/'key.json').write_text(json.dumps(key));print('wrote',out/'strips.png','(do not open key.json before answering)');return 0
 D,R=clips(root);c=int(len(D)*.75);r=np.random.default_rng(0);res={}
 for v in (True,False):
  T=[(k,features(q,v)) for o in R[:c] for k,q in o];E=[(k,features(q,v)) for o in R[c:] for k,q in o];y=np.array([k for k,_ in T]);X=np.stack([f for _,f in T]);g=fit(X,y,len(CL),r);e=np.array([k for k,_ in E]);P=g(np.stack([f for _,f in E]));sh=fit(X,r.permutation(y),len(CL),r)(np.stack([f for _,f in E]));cm=np.zeros((len(CL),)*2,int);np.add.at(cm,(e,P),1)
  res['video' if v else 'single picture']=dict(accuracy=round(float((P==e).mean()),4),trained_on_shuffled_labels=round(float((sh==e).mean()),4),tested=len(e),per_class={n:round(float(cm[i,i]/cm[i].sum()),3) for i,n in enumerate(NAMES)},confused=[f'{NAMES[i]} taken for {NAMES[j]}: {cm[i,j]}' for i in range(len(CL)) for j in range(len(CL)) if i!=j and cm[i,j]])
 rep=dict(classes=NAMES,train_characters=c,test_characters=len(D)-c,results=res);print(json.dumps(rep,indent=1))
 if '--write' in a:(H.parent/'training/suite/recognition.json').write_text(json.dumps(rep,indent=1)+'\n')
 return 0
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
