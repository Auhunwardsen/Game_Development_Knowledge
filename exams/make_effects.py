"""Draw the effects and texture exam and its broken twins. Usage: make_effects.py OUT SEED"""
import json,pathlib,sys
import numpy as np
from PIL import Image
def save(p,a):Image.fromarray(np.round(np.clip(a,0,1)*255).astype(np.uint8)).save(p)
def grid(n):y,x=np.mgrid[0:n,0:n]/(n-1)*2-1;return x,y
def explosion(r,b,F=None):
 """8 by 8 flipbook: sparks and smoke that start fast, cool from yellow to red, then fade out."""
 n,N=b['cell'],64;x,y=grid(n);K=170;a=r.uniform(0,6.28,K);sp=r.uniform(.02,.95,K)**.6;sz=r.uniform(.03,.15,K);O=np.zeros((8*n,8*n,4))
 for f in range(N):
  t=f/(N-1);u=t if F!='starts_too_slowly' else t**3;grow=1-np.exp(-6*u);R=.78*(1.6 if F=='cut_off_by_cell' else 1)*(.3 if F=='wastes_texture_space' else 1);w=.3 if F=='wastes_texture_space' else 1;D=np.zeros((n,n));H=np.zeros((n,n))
  life=np.clip(u/.05,0,1)*np.clip(1-u,0,1)**1.4 if F!='pops_off_at_the_end' else np.clip(u/.05,0,1)*(1-.5*u)
  if F=='strobes':life*=.25+.75*(f//3%2)
  for i in range(K):
   px,py=np.cos(a[i])*sp[i]*grow*R,np.sin(a[i])*sp[i]*grow*R-.12*u*w;s=(sz[i]*(.5+.9*grow))*w;g=np.exp(-((x-px)**2+(y-py)**2)/(s*s)*2);D+=g;H+=g*(1.5-sp[i])
  edge=np.clip((1-np.maximum(abs(x),abs(y)))/.12,0,1) if F!='cut_off_by_cell' else 1;al=(1-np.exp(-1.1*D))*life*edge;h=np.clip((np.exp(-3.2*u) if F!='strobes' else .8)*1.3*np.clip(H/2,0,1),0,1);c=np.stack([.15+.85*np.clip(h*2.2,0,1),.12+.8*np.clip(h*1.5-.15,0,1),.1+.5*np.clip(h*2-1,0,1)],2)
  if F=='pops_on_at_the_start' and f==0:al=np.exp(-(x*x+y*y)*6)
  i,j=divmod(f,8);O[i*n:i*n+n,j*n:j*n+n]=np.dstack([c,al])
 return O
def telegraph(r,b,F=None):
 """Two ground markers side by side: danger (left) and safe (right), each cell covering b['cell_m'] meters."""
 n=256;x,y=grid(n);d=np.hypot(x,y);px=2/n;q=b['danger_radius_m']/(b['cell_m']/2)*(1.2 if F=='wrong_radius' else 1);s=b['safe_radius_m']/(b['cell_m']/2);A=lambda e:np.clip(.5-e/px,0,1);ang=np.arctan2(y,x)
 ring=A(abs(d-q+.035)-.035);teeth=A(d-q)*(np.cos(ang*12)>.0)*A(q*.72-d);cross=0
 dang=np.maximum(ring,teeth);rim=np.maximum(A(abs(d-q+.035)-.055),0)*A(d-q);col=(1,.82,.1) if F!='hard_to_see' else (.42,.40,.36)
 safe=np.maximum(A(abs(d-s+.02)-.02),A(np.maximum(abs(x)-.09,abs(y)-.4*s)))
 safe=np.maximum(safe,A(np.maximum(abs(y)-.09,abs(x)-.4*s)))
 if F=='color_is_the_only_difference':safe=np.maximum(A(abs(d-q+.035)-.035),teeth)
 dark=lambda m,e:np.clip(m+e,0,1);out=np.zeros((n,2*n,4))
 for k,(m,c) in enumerate(((dang,col),(safe,(.45,.95,1.)))):
  halo=A(d-(q if k==0 or F=='color_is_the_only_difference' else s))*.55 if F!='hard_to_see' else 0*d;al=np.maximum(m,halo);C=np.array(c)*m[...,None]/np.maximum(al,1e-6)[...,None] if F!='hard_to_see' else np.ones((n,n,1))*np.array(c);out[:,k*n:k*n+n]=np.dstack([np.where((m>0)[...,None],np.maximum(C,0),.02),al])
 return out
def material(r,b,F=None):
 """Panels left to right: base color, normal (OpenGL, green up), occlusion/roughness/metal, height."""
 n=b['size'];y,x=np.mgrid[0:n,0:n]/n;H=np.zeros((n,n))
 for _ in range(70):
  k=r.integers(-12,13,2);k=k if abs(k).sum() else np.array([1,2]);k=k+(.5 if F=='seam_shows' else 0);H+=np.sin(2*np.pi*(k[0]*x+k[1]*y)+r.uniform(0,6.28))/(1+np.hypot(*k))
 H=(H-H.min())/np.ptp(H);wear=(H>.62).astype(float);sc=b['bump'];g=lambda ax:(np.roll(H,-1,ax)-np.roll(H,1,ax))*n/2*sc
 if F=='seam_shows':g=lambda ax:np.gradient(H,axis=ax)*n*sc
 dx,dy=g(1),g(0);N=np.dstack([-dx,dy,np.ones_like(H)]);N/=np.linalg.norm(N,axis=2,keepdims=True) # image rows run down, so green up is +dy
 if F=='green_channel_flipped':N[...,1]*=-1
 if F=='normals_not_unit':N=N*.7
 paint=np.array(b['paint']);base=paint*(1-wear[...,None])+np.array([.56,.56,.57])*wear[...,None];base=base*(.94+.12*(H-.5))[...,None]
 if F=='shadow_painted_in':base=base*(1.25-.9*y)[...,None]*.8
 if F=='base_color_too_dark':base=base*.06
 met=wear if F!='half_metal' else .5*np.ones_like(wear);orm=np.dstack([.7+.3*H,.7-.35*wear,met]);return np.concatenate([base,N*.5+.5,orm,np.dstack([H]*3)],1)
MAKE=dict(explosion=explosion,telegraph=telegraph,material=material)
def main(O,seed):
 import grade_effects as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,5]);u=lambda a,b:round(float(r.uniform(a,b)),3);R=u(2,4)
 B=dict(explosion=dict(cell=96,fps=30),telegraph=dict(cell_m=10,danger_radius_m=R,safe_radius_m=u(2,4)),material=dict(size=256,bump=u(.02,.05),paint=[u(.25,.7),u(.2,.6),u(.15,.5)]));(O/'effects.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]):save(O/(k+('--'+F if F else '')+'.png'),f(np.random.default_rng([seed,6]),B[k],F))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
