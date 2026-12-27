"""Export the gated movement predictor (batch 0006: two frozen experts and a gate; batch 0015: a third network for rough movement) to Godot, with raw-snapshot parity cases. Usage: python3 export_gated.py"""
import json,math,pathlib,random
import numpy as np
L=pathlib.Path(__file__).resolve().parent;B=L.parent/'training/suite/batches'
def net(p):
 o=json.loads((B/p/'model.json').read_text());k=o['hidden'];w=[[round(x,5) for x in q] for q in o['weights']];return dict(hidden=k,inputs=len(w[0])//k,weights=w)
E=[net('0005/round5'),net('0006/round7')];G=json.loads((B/'0006/round8/report.json').read_text())['gate_weights']
R3=net('0015/round13');CUT=json.loads((B/'0015/round14/report.json').read_text())['cut']
def forward(e,x):
 n=e['hidden'];S=((e['inputs'],n),(n,),(n,n),(n,),(n,2),(2,));w=[np.array(a).reshape(s) for a,s in zip(e['weights'],S)];return np.maximum(np.maximum(x@w[0]+w[1],0)@w[2]+w[3],0)@w[4]+w[5]
def predict(pos,age,H):
 """pos: 8 snapshots newest first; age: seconds before the newest; H: horizon seconds."""
 p=np.array(pos);t=np.array(age);v=(p[0]-p[1])/t[1];l=math.hypot(*v);a=math.atan2(v[1],v[0]) if l>.2 else 0.;R=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]]);q=(p-p[0])@R.T;tail=[H*4,l/6];x=lambda k:np.r_[q[1:k].ravel(),t[1:k]*5,tail]
 res=q.copy();basis=[];f=[]
 for d in range(4): # line, parabola and cubic residuals by Gram-Schmidt
  b=(t/t[-1])**d
  for c in basis:b=b-c*(b@c)
  b=b/np.linalg.norm(b);basis.append(b);res=res-np.outer(b,b@res)
  if d:f.append(math.log(math.sqrt((res**2).sum()/(2*(7-d)))+.003))
 if f[2]>CUT:return (p[0]+((R@v)*H+forward(R3,np.r_[x(8),(np.array(f)+4)/2])*H*6)@R).tolist(),2.
 z=1/(1+math.exp(-max(-30,min(30,float(np.dot(G,f+[l/5,H*4,1]))))));o=[forward(e,x(k)) for e,k in zip(E,(5,8))];return (p[0]+((R@v)*H+(o[0]+(o[1]-o[0])*z)*H*6)@R).tolist(),z
if __name__=='__main__':
 r=random.Random(9);C=[]
 for i in range(30):
  age=[0.];v=[r.uniform(-6,6),r.uniform(-6,6)];p=[[r.uniform(-50,50),r.uniform(-50,50)]];shake=(i%3)*.05
  for _ in range(7):d=r.choice([.05,.05,.0417,.0583,.1]);age.append(age[-1]+d);v=[q+r.uniform(-1,1) for q in v];p.append([p[-1][k]-v[k]*d+r.gauss(0,shake) for k in (0,1)])
  H=r.uniform(.05,.25);o,z=predict(p,age,H);C.append(dict(pos=p,age=age,h=H,out=o,gate=z))
 (L/'godot/assets/movement_gate.json').write_text(json.dumps(dict(experts=E,gate=G,rough=R3['weights'],cut=CUT,cases=C),separators=(',',':'))+'\n');print('third network answers',sum(c['gate']==2 for c in C),'of',len(C));print('gate from',round(min(c['gate'] for c in C),3),'to',round(max(c['gate'] for c in C),3))
