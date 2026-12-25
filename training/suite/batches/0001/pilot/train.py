"""Synthetic numerical training-pipeline calibration, not a formal category retraining.

Fit a two-coefficient residual of linear snapshot interpolation using noisy endpoint
velocities. Ground-truth trajectories are independently generated mathematical
curves, not copied game assets, music, human motion or live gameplay.
"""
import numpy as np, pathlib, json, hashlib, platform, time, sys
OUT=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else pathlib.Path(__file__).parent)
OUT.mkdir(parents=True,exist_ok=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,x):
 p=OUT/name;p.write_text(json.dumps(x,indent=2)+'\n');return p
def dataset(seed,groups,noise,complexity):
 rng=np.random.default_rng(seed)
 # Each group is one independently generated scalar trajectory (16 interior points).
 u=np.tile(np.linspace(.03,.97,16),(groups,1))
 c=rng.normal(0,1,(groups,4))
 a,b,d,e=[c[:,i,None] for i in range(4)]
 amp=rng.uniform(-.4,.4,(groups,1))*complexity
 freq=rng.uniform(1.,4.,(groups,1))
 phase=rng.uniform(-np.pi,np.pi,(groups,1))
 def pos(t):return a+b*t+d*t*t+e*t**3+amp*np.sin(freq*t+phase)
 def vel(t):return b+2*d*t+3*e*t*t+amp*freq*np.cos(freq*t+phase)
 p0,p1=pos(0),pos(1); delta=p1-p0
 v0=vel(0)+rng.normal(0,noise,(groups,1));v1=vel(1)+rng.normal(0,noise,(groups,1))
 linear=p0+delta*u
 x=np.stack([u*(1-u)**2*(v0-delta),-u*u*(1-u)*(v1-delta)],axis=-1).reshape(-1,2)
 y=(pos(u)-linear).reshape(-1)
 return x,y
specs={'pretrain':(101,256,0.,0.),'fine':(203,256,.15,1.),'post':(307,256,.65,1.),'validation_clean':(401,128,0.,1.),'validation_noisy':(409,128,.65,1.),'test_clean':(503,128,0.,1.),'test_noisy':(509,128,.65,1.)}
data={k:dataset(*v) for k,v in specs.items()}
def metrics(w,split):
 x,y=data[split];z=x@w-y
 return {'rmse':float(np.sqrt(np.mean(z*z))),'p95_absolute_error':float(np.quantile(np.abs(z),.95))}
def checkpoint(name,w):
 p=OUT/(name+'.json');write(p.name,{'coefficients':w.tolist(),'model':'two-coefficient Hermite residual','version':1});return p
def phase(name,split,w,steps,initial,reg=0.):
 x,y=data[split];w=w.copy()
 # full-batch gradient descent on a convex loss, step sized from Hessian.
 h=x.T@x/len(y)+reg*np.eye(2)
 lr=.8/np.linalg.eigvalsh(h).max()
 log=[]
 for i in range(steps):
  g=x.T@(x@w-y)/len(y)+reg*w
  w-=lr*g
  if i==0 or (i+1)%10==0:
   log.append({'update':i+1,'train_mse':float(np.mean((x@w-y)**2)),'weights':w.tolist()})
 p=checkpoint(name,w);l=write(name+'-log.json',log)
 return w,p,{'stage':name,'updates':steps,'input_checkpoint_sha256':digest(initial),'output_checkpoint_sha256':digest(p),'log_sha256':digest(l),'learning_rate':float(lr),'training_partition':split}
start=time.perf_counter()
w0=np.zeros(2);p0=checkpoint('initial',w0)
w1,p1,s1=phase('pretraining','pretrain',w0,120,p0)
w2,p2,s2=phase('fine_tuning','fine',w1,100,p1)
w3,p3,s3=phase('post_tuning','post',w2,100,p2,reg=.001)
# Lock selection using validation only. Test is reported after selecting.
candidates={'linear':w0,'analytic_hermite':np.ones(2),'pretraining':w1,'fine_tuning':w2,'post_tuning':w3}
validation={k:{s:metrics(w,s) for s in ('validation_clean','validation_noisy')} for k,w in candidates.items()}
# Application prioritizes noisy transport but still protects clean conditions.
# Require both selected validation errors <= linear baseline.
eligible=[k for k,v in validation.items() if all(v[s]['rmse']<=validation['linear'][s]['rmse'] for s in v)]
selected=min(eligible,key=lambda k:sum(validation[k][s]['rmse'] for s in validation[k]))
tests={k:{s:metrics(w,s) for s in ('test_clean','test_noisy')} for k,w in candidates.items()}
write('dataset-manifest.json',{'generator':'train.py','origin':'original deterministic math, no external training inputs','splits':{k:{'seed':v[0],'trajectory_groups':v[1],'velocity_noise_std':v[2],'complexity':v[3],'sample_count':len(data[k][1]),'feature_sha256':hashlib.sha256(data[k][0].tobytes()).hexdigest(),'label_sha256':hashlib.sha256(data[k][1].tobytes()).hexdigest()} for k,v in specs.items()},'split_isolation':'distinct group-generation seeds, no reused trajectories; same generator family, no real-world holdout'})
report={'status':'pipeline calibration only; formal category gates not satisfied','phases':[s1,s2,s3],'total_optimizer_updates':sum(s['updates'] for s in (s1,s2,s3)),'validation':validation,'selection':selected,'tests':tests,'regression_vs_linear_pass':all(tests[selected][s]['rmse']<=tests['linear'][s]['rmse'] for s in tests[selected]),'runtime_seconds':time.perf_counter()-start,'runtime':{'python':platform.python_version(),'numpy':np.__version__},'limitations':['scalar synthetic interpolation only; not live multiplayer, not human behavior; no formal category credit','endpoint slopes available, time normalized; not network buffering, clock or prediction validation','selection on validation, test reported once; no proof outside generator family']}
write('report.json',report);print(json.dumps({'selection':selected,'updates':report['total_optimizer_updates'],'tests':tests,'regression_vs_linear_pass':report['regression_vs_linear_pass']},indent=2))
