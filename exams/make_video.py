"""Combined exams as finished videos with sound: several concepts must work together. Uses the assets already made in OUT. Usage: make_video.py OUT SEED"""
import json,pathlib,sys,tempfile
import numpy as np
from PIL import Image
def walking(O,r,b,F,p):
 """Side view of a walk over a marked floor, with one footstep sound per landing."""
 import make_audio as A,pixels as X
 fps,W,H,px=60,640,360,150;a=X.Actor(O/'biped.glb');V=a.clip('walk');N=int(b['seconds']*fps);ground=320;out=[]
 for i in range(N):
  im=Image.new('RGB',(W,H),(196,206,214));q=np.asarray(im).copy();q[ground:]=(120,112,100);x=np.arange(W)/px+b['walk_speed']*(1.2 if F=='floor_moves_too_fast' else 1)*i/fps;m=(np.sin(x*7.1)+np.sin(x*11.7+1)+np.sin(x*18.3+2))>.6;q[ground+12:ground+26,m]=(60,54,48);im=Image.fromarray(q);X.draw(im,V[i%(len(V)-1)],a.f,0,px,(W/2,ground),(70,110,190));out.append(np.asarray(im))
 S=np.zeros(int(b['seconds']*A.SR)+A.SR);step=A.footsteps(r,dict(takes=6)).reshape(6,-1);c=(len(V)-1)/fps*(.9 if F=='steps_at_the_wrong_pace' else 1)
 for k in range(int(b['seconds']/(c/2))+1):
  t=k*c/2+dict(sound_is_late=.18,sound_slightly_late=.07,sound_slightly_early=-.07).get(F,0);j=int(t*A.SR);x=step[k%6]
  if j<0:x=x[-j:];j=0
  S[j:j+len(x)]+=x[:max(0,len(S)-j)]*2.5
 with tempfile.NamedTemporaryFile(suffix='.wav') as w:A.save(w.name,S[:int(b['seconds']*A.SR)]);X.write(p,out,fps,w.name)
def blast(O,r,b,F,p):
 """Seen from above: a danger marker, then the blast, then its sound after the distance delay."""
 import make_audio as A,pixels as X
 fps,W,H=60,480,480;px=W/b['view_m'];g=np.ones((H,W,3))*np.array([.36,.33,.28])+r.normal(0,.015,(H,W,1));m=np.asarray(Image.open(O/'telegraph.png'))[:,:256];B=json.loads((O/'effects.json').read_text())['telegraph']
 z=B['cell_m']*b['radius_m']/B['danger_radius_m']*(.7 if F=='marker_too_small' else 1);n=int(z*px);m=np.asarray(Image.fromarray(m).resize((n,n),Image.BICUBIC)).astype(float)/255;e=np.asarray(Image.open(O/'explosion.png'));k=e.shape[0]//8;s=int(2*b['radius_m']*px*1.15);lead=.25 if F=='too_little_warning' else b['warning_s'];t1=.5+lead;out=[]
 def over(q,a,h):
  y=(H-h)//2;v=max(0,-y);d=a[v:v+min(h,H),v:v+min(h,W)];y=max(0,y);u=q[y:y+d.shape[0],y:y+d.shape[1]];u[:]=u*(1-d[...,3:])+d[...,:3]*d[...,3:]
 for i in range(int(3.6*fps)):
  t=i/fps;q=g.copy()
  if .5<=t<t1:over(q,m,n)
  f=int((t-t1)*30)
  if 0<=f<64:over(q,np.asarray(Image.fromarray(e[f//8*k:f//8*k+k,f%8*k:f%8*k+k]).resize((s,s),Image.BICUBIC)).astype(float)/255,s)
  out.append((np.clip(q,0,1)*255).astype(np.uint8))
 S=np.zeros(int(3.6*A.SR));x=A.impact(r,dict(pitch_hz=60,decay_s=.3));j=int((t1+(0 if F=='sound_ignores_distance' else b['distance_m']/343))*A.SR);S[j:j+len(x)]+=x[:len(S)-j]
 with tempfile.NamedTemporaryFile(suffix='.wav') as w:A.save(w.name,S);X.write(p,out,fps,w.name)
MAKE=dict(walking=walking,blast=blast)
def main(O,seed):
 import grade_video as G
 r=np.random.default_rng([seed,7]);u=lambda a,b:round(float(r.uniform(a,b)),3);n=json.loads((O/'animations.json').read_text())['biped'];R=u(2,3.4)
 B=dict(walking=dict(seconds=5,walk_speed=n['walk_speed']),blast=dict(view_m=10,radius_m=R,warning_s=u(.8,1.3),distance_m=u(60,250)));(O/'video.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]):f(O,np.random.default_rng([seed,8]),B[k],F,O/(k+('--'+F if F else '')+'.mp4'))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
