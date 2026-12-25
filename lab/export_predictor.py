"""Export the selected round 2 movement model to Godot with raw-snapshot parity cases. Usage: python3 export_predictor.py"""
import json,math,pathlib,random
L=pathlib.Path(__file__).resolve().parent;m=json.loads((L.parent/'training/suite/batches/0003/round2/model.json').read_text());h=m['hidden'];S=[(14,h),(h,),(h,h),(h,),(h,2),(2,)]
W=m['weights']
def predict(pos,age,H):
 """pos: 5 snapshots newest first; age: seconds before the newest; H: horizon seconds."""
 o=pos[0];v=[(o[k]-pos[1][k])/age[1] for k in (0,1)];l=math.hypot(*v);a=math.atan2(v[1],v[0]) if l>.2 else 0.;c,s=math.cos(a),math.sin(a);rot=lambda x,y:(c*x+s*y,-s*x+c*y)
 x=[q for p in pos[1:] for q in rot(p[0]-o[0],p[1]-o[1])]+[t*5 for t in age[1:]]+[H*4,l/6]
 for i in (0,2,4):
  n=S[i][1];y=[W[i+1][j]+sum(x[k]*W[i][k*n+j] for k in range(len(x))) for j in range(n)];x=[max(0,q) for q in y] if i<4 else y
 lv=rot(*v);q=[lv[k]*H+x[k]*H*6 for k in (0,1)];return [o[0]+c*q[0]-s*q[1],o[1]+s*q[0]+c*q[1]]
if __name__=='__main__':
 # agree with the feature-level cases stored by training
 for c in m['parity']:
  x=c['x']
  for i in (0,2,4):
   n=S[i][1];y=[W[i+1][j]+sum(x[k]*W[i][k*n+j] for k in range(len(x))) for j in range(n)];x=[max(0,q) for q in y] if i<4 else y
  assert all(abs(c['m'][k]*c['m'][2]+x[k]*c['m'][2]*6-c['y'][k])<1e-3 for k in (0,1))
 r=random.Random(3);cases=[]
 for _ in range(20):
  age=[0.];v=[r.uniform(-6,6),r.uniform(-6,6)];p=[[r.uniform(-50,50),r.uniform(-50,50)]]
  for i in range(4):d=r.choice([.05,.05,.0417,.0583,.1]);age.append(age[-1]+d);v=[q+r.uniform(-1,1) for q in v];p.append([p[-1][k]-v[k]*d for k in (0,1)])
  H=r.uniform(.05,.25);cases.append(dict(pos=p,age=age,h=H,out=predict(p,age,H)))
 (L/'godot/assets/movement_model.json').write_text(json.dumps(dict(hidden=h,weights=W,cases=cases),separators=(',',':'))+'\n');print('hidden',h,'params',sum(map(len,W)))
