"""Grade finished videos from pixels and sound only: no skeleton, no timing data from the maker."""
import numpy as np
import pixels as X
from grade_audio import onsets
def shift(a,b,m):
 """Sub-pixel sideways shift between two one-line pictures."""
 a,b=a-a.mean(),b-b.mean();R=range(-m,m+1);n=len(a);s=np.array([(a[max(0,-k):n-max(0,k)]*b[max(0,k):n-max(0,-k)]).sum() for k in R]);i=int(np.clip(s.argmax(),1,len(s)-2));d=s[i-1]-2*s[i]+s[i+1];return i-m+(.5*(s[i-1]-s[i+1])/d if d else 0)
def pace(s,sr=48000):
 """Seconds between repeating sounds, from how well the loudness curve lines up with itself."""
 e=np.log(np.sqrt((s[:len(s)//96*96].reshape(-1,96)**2).mean(1))+.01);e-=e.mean();q=np.array([(e[:-k]*e[k:]).mean() for k in range(140,450)]);i=next((k for k in range(1,len(q)-1) if q[k]>=max(q[k-1],q[k+1]) and q[k]>=.8*q.max()),int(np.clip(q.argmax(),1,len(q)-2))) # the shortest clear repeat; two steps also repeat
 d=q[i-1]-2*q[i]+q[i+1];return (140+i+.5*(q[i-1]-q[i+1])/d)*96/sr
def walking(p,b):
 F,fps=X.read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));G=F.astype(float).mean(3);ground=int(abs(np.diff(np.median(G[:,:,5:60],(0,2)))).argmax())+1;M=X.fmask(F[:,:ground],np.array(F[0,5,5],np.int16));h=np.flatnonzero(M.any((0,2)));tall=ground-h[0]
 low=M[:,ground-int(.13*tall):];w=np.array([(lambda q:q[-1]-q[0] if len(q) else 0)(np.flatnonzero(m.any(0))) for m in low]).astype(float);w=np.convolve(w,np.ones(5)/5,'same');pk=[i for i in range(4,len(w)-4) if w[i]==w[i-4:i+5].max() and w[i]>.75*w.max()];P=[]
 for i in pk:
  if not P or i-P[-1]>.25*fps:P.append(i)
 P=[next(j for j in range(i,-1,-1) if j==0 or w[j-1]<.97*w[i]) for i in P] # a foot lands when the legs first reach their widest, not in the middle of that moment
 st=np.array(P)/fps;x=X.sound(p);o=onsets(x,48000);L=np.array([np.sqrt((x[int(t*48000):int(t*48000)+2400]**2).mean()) for t in o]);half=.45*np.median(np.diff(st)) # the loudest onset near each landing; a step can also have a quieter second sound
 d=np.array([o[k[L[k].argmax()]]-t if len(k:=np.flatnonzero(abs(o-t)<half)) else 1. for t in st[1:-1]]);add('step_sounds_match_feet',1000*np.median(d),'middle offset within 40 ms',abs(np.median(d))<.04)
 a=np.median(np.diff(st));c=pace(X.sound(p));add('sound_pace_matches_picture',c/a,'within 4%',abs(c/a-1)<.04)
 L=6;fl=np.array([shift(G[i,ground+14:ground+24].mean(0),G[i+L,ground+14:ground+24].mean(0),30) for i in range(0,len(F)-L,3)]);so=M[:,ground-4:ground-1].any(1).astype(float);fo=[shift(so[i],so[i+L],30) for i in range(0,len(F)-L,3) if so[i].sum()>4 and so[i+L].sum()>4 and abs(so[i].sum()-so[i+L].sum())<4]
 r=np.median(fo)/np.median(fl);add('feet_and_floor_move_together',r,'speed ratio 0.92 to 1.08',.92<r<1.08);return C
def blast(p,b):
 F,fps=X.read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));A=F.astype(float);H=F.shape[1];px=H/b['view_m'];ch=abs(A-A[:10].mean(0)).sum(3);area=(ch>60).sum((1,2));on=int(np.argmax(area>150))
 dif=abs(np.diff(A.mean((1,2,3)),prepend=A[0].mean()));k=ch[on+3]>60;y,x=np.nonzero(k);r=(x.max()-x.min()+1+y.max()-y.min()+1)/4/px;add('marker_size_in_picture',r-b['radius_m'],'within 12 cm of the damage radius',abs(r-b['radius_m'])<.12)
 off=on+3+int(np.argmax([abs(ch[i]-ch[on+3]).mean()>8 for i in range(on+3,len(F))]));lead=(off-on)/fps;add('enough_warning',lead,'at least 0.7 s before the blast',lead>=.7)
 s=X.sound(p);e=np.sqrt(np.convolve(s**2,np.ones(96)/96,'same'));t=int(np.argmax(e>.1*e.max()))/48000;d=t-off/fps;add('sound_arrives_after_distance',d-b['distance_m']/343,'within 50 ms of distance / 343 m/s',abs(d-b['distance_m']/343)<.05);return C
GRADE=dict(walking=walking,blast=blast)
FAULTS=dict(walking={'sound_is_late':'step_sounds_match_feet','sound_slightly_late':'step_sounds_match_feet','sound_slightly_early':'step_sounds_match_feet','steps_at_the_wrong_pace':'sound_pace_matches_picture','floor_moves_too_fast':'feet_and_floor_move_together'},blast={'marker_too_small':'marker_size_in_picture','too_little_warning':'enough_warning','sound_ignores_distance':'sound_arrives_after_distance'})
