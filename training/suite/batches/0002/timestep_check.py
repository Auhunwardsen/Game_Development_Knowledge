"""Original numerical check: spring stability and tunneling at common physics rates. No engine, no training."""
import json,math,sys,random
def spring(method,f,zeta,rate,seconds=10.0):
 """1 m initial offset, zero velocity. Returns (max|x| over last 20%, RMS error vs exact)."""
 w=2*math.pi*f;h=1/rate;x,v=1.0,0.0;n=int(seconds*rate);tail=0.0;se=0.0;wd=w*math.sqrt(max(0,1-zeta*zeta))
 for i in range(1,n+1):
  if method=='explicit':a=-w*w*x-2*zeta*w*v;x,v=x+h*v,v+h*a
  elif method=='semi_implicit':v+=h*(-w*w*x-2*zeta*w*v);x+=h*v
  else:v=(v-h*w*w*x)/(1+2*h*zeta*w+h*h*w*w);x+=h*v  # implicit (soft-constraint style)
  if not abs(x)<1e6:return float('inf'),float('inf')
  t=i*h;ex=math.exp(-zeta*w*t)*(math.cos(wd*t)+zeta*w/wd*math.sin(wd*t));se+=(x-ex)**2
  if i>.8*n:tail=max(tail,abs(x))
 return tail,math.sqrt(se/n)
def limit(method,zeta):
 """Smallest steps per period that does not diverge (bisection at 1 Hz; bounded growth near the limit is allowed)."""
 lo,hi=1.0,1000.0
 if spring(method,1,zeta,lo,400)[0]<=1e3:return None
 for _ in range(40):
  m=(lo+hi)/2
  if spring(method,1,zeta,m,400)[0]<=1e3:hi=m
  else:lo=m
 return hi
def analytic_limit(zeta):
 """Semi-implicit Euler with explicitly evaluated damping is stable for w*h < 2*(sqrt(1+z^2)-z)."""
 return math.pi/(math.sqrt(1+zeta*zeta)-zeta)
def tunnel(speed,rate,radius,wall,swept,trials=20000,seed=7):
 """Fraction of random start phases where a moving sphere is never detected against a fixed wall."""
 r=random.Random(seed);d=speed/rate;miss=0
 for _ in range(trials):
  x=-5-r.random()*d;hit=False
  while x<wall+radius+d:
   n=x+d
   if swept and x<=wall+radius and n>=-radius or -radius<=n<=wall+radius:hit=True;break
   x=n
  miss+=not hit
 return miss/trials
def main():
 out={'spring':[],'limits':{},'tunneling':[]}
 for f in (1.5,5,10,20):
  for rate in (30,60,120,240):
   for m in ('explicit','semi_implicit','implicit'):
    t,e=spring(m,f,.3,rate);out['spring'].append(dict(method=m,spring_hz=f,damping_ratio=.3,step_hz=rate,stable=t<=1,rms_error_m=None if e==float('inf') else round(e,5)))
 for m in ('semi_implicit','implicit'):
  for z in (0,.3,.7):out['limits'][f'{m}_zeta_{z}']=(lambda v:v and round(v,3))(limit(m,z))
 for z in (0,.3,.7):out['limits'][f'semi_implicit_zeta_{z}_analytic']=round(analytic_limit(z),3)
 for speed in (10,30,50,100,300):
  for rate in (60,120,240):
   out['tunneling'].append(dict(speed_mps=speed,step_hz=rate,radius_m=.1,wall_m=.1,discrete_miss=round(tunnel(speed,rate,.1,.1,False),4),swept_miss=round(tunnel(speed,rate,.1,.1,True),4)))
 return out
if __name__=='__main__':
 r=main();json.dump(r,open(sys.argv[1],'w'),indent=1) if len(sys.argv)>1 else print(json.dumps(r))
