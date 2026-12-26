"""Same solver cost, two ways: many iterations in one step, or many sub-steps with one iteration each. Hanging XPBD chain, no engine."""
import json,sys
def chain(substeps,iterations,end_mass,n=20,seconds=3.,dt=1/60):
 """Vertical chain of 1 m links. Returns the worst average stretch over the last second, in percent."""
 y=[-float(i) for i in range(n+1)];v=[0.]*(n+1);w=[0.]+[1.]*(n-1)+[1/end_mass];h=dt/substeps;worst=0.;steps=int(seconds/dt)
 for s in range(steps):
  for _ in range(substeps):
   p=y[:]
   for i in range(1,n+1):v[i]-=9.81*h;y[i]+=v[i]*h
   for _ in range(iterations):
    for i in range(n):
     d=y[i]-y[i+1]-1.;k=d/(w[i]+w[i+1]);y[i]-=w[i]*k;y[i+1]+=w[i+1]*k
   for i in range(1,n+1):v[i]=(y[i]-p[i])/h*.999
  if s>steps-60:worst=max(worst,(y[0]-y[n]-n)/n*100)
 return round(worst,3)
def main():return [dict(end_mass_ratio=m,solves_per_frame=c,iterations_only_stretch_pct=chain(1,c,m),substeps_only_stretch_pct=chain(c,1,m)) for m in (1,100) for c in (10,30)]
if __name__=='__main__':r=main();print(json.dumps(r,indent=1));json.dump(r,open(sys.argv[1],'w'),indent=1) if len(sys.argv)>1 else None
