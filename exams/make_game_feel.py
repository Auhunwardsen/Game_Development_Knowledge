"""Made-up game feel numbers with a resolved spec, plus broken twins, for grade_game_feel.py. NumPy only. Usage: make_game_feel.py OUT SEED
feel_shooter: recoil curves in front. feel_brawler: freezes and rumble in front. feel_at_limits must pass: values right at their limits. feel_plain must pass: parts switched off with null, recoil that settles above its start, a flat top.
Each fault is sized from the limits of its own brief."""
import json,pathlib,sys
import numpy as np
from make_character_rig import run
r2=lambda x:round(float(x),2)
def ticks(span,hz,at):
 """Whole ticks inside a range of milliseconds, at 0 to 1 of the way."""
 lo,hi=int(np.ceil(span[0]*hz/1000-1e-9)),int(np.floor(span[1]*hz/1000+1e-9));return lo+int(round(at*(hi-lo)))
def recoil(b,r,F,i):
 g=b['gameplay']['recoil'];s=1/b['tick_hz'];lo,hi=g['recover_s'];K=int(g['kick_s_max']/s+1e-9);k=max(2,int(round(K*r.uniform(.4,1))));flat=b['flat_top'];rest=b['rest'];top=float(r.uniform(.8,6));T=lo+(hi-lo)*float(r.uniform(.3,.8));edge=b['edge']
 if F=='recoil_dips_while_kicking':k=max(3,k)
 if edge:k=K;T=(lo+1e-4 if i%2 else hi-1e-4)
 if F=='recoil_kick_too_slow':k=K+max(1,round(.15*K))
 if F=='recoil_recovers_too_slowly':T=hi*1.05
 n=int(T/s*1.15)+3;u=np.arange(1,k+1)/k;down=np.maximum(0,1-.98*np.arange(1,n+1)*s/T) # a straight line comes inside 2% exactly at T
 if not edge and F!='recoil_recovers_too_slowly':down=down**float(r.uniform(.9,1.))
 v=np.r_[0,1-(1-u)**float(r.uniform(1.2,2.5)),np.ones(flat),down] # the part of the way up
 if F=='recoil_stops_short_of_rest':v[k+1+flat:]=np.maximum(v[k+1+flat:],.05)
 if F=='recoil_dips_while_kicking':v[k-1]=v[k-2]-.03
 if F=='recoil_bounces_back_up':j=k+flat+max(2,int(.4*T/s));v[j+1]=v[j]+.04
 t=np.arange(len(v))*s*1000;side=float(r.choice([-1,1]))*top*float(r.uniform(.1,.4));y=side*v
 if F=='recoil_yaw_wobbles':y=y+.12*side*np.sin(np.arange(len(v))*s*2*np.pi*10)*(np.arange(len(v))>k)*np.clip(v*4,0,1)
 p=v*top
 if rest:p=np.where(np.arange(len(v))<=k,v*top,rest*top+v*top*(1-rest)) # settles above where it began
 q=slice(None,None,4) if F=='recoil_every_fourth_sample' else slice(None)
 return dict(name=f'kick_{i}',t_ms=np.round(t[q],4).tolist(),pitch_deg=np.round(p[q],5).tolist(),yaw_deg=np.round(y[q],5).tolist(),**(dict(rest_pitch_deg=round(rest*top,5)) if rest else {}))
def feel(b,r,F=None):
 g=b['gameplay'];hz=b['tick_hz'];ms=lambda n:r2(n*1000/hz);buf,coy=ticks(g['input_buffer_ms'],hz,b['at'][0]),ticks(g['coyote_ms'],hz,b['at'][1]);edge=b['edge']
 if F=='buffer_between_two_ticks':buf+=.5 if b['at'][0]<.5 else -.5
 if F=='buffer_one_tick_too_long':buf=ticks(g['input_buffer_ms'],hz,1)+1
 if F=='coyote_one_tick_too_short':coy=ticks(g['coyote_ms'],hz,0)-1
 # freezes: part of the longest, at rates that use part of the share
 top,most=g['hit_stop_ms_max'],g['hit_stop_share_max'];n=b['events'];H=[top if edge else r2(top*r.uniform(.3,1)) for _ in range(n)]
 if F=='freeze_a_little_too_long':H[-1]=r2(top*1.03)
 W=r.dirichlet(np.ones(n)*4)*most*(.9999 if edge else float(r.uniform(.5,.9)))
 if F=='freezes_add_up':W=np.ones(n)*most*1.2/n
 stops=[dict(event=f'hit_{i}',ms=h,per_s=round(w*1000/h,6)) for i,(h,w) in enumerate(zip(H,W))]
 lo,hi=g['haptic_amplitude'];L=g['haptic_ms_max'];duty=g['haptic_duty_max'];X=[]
 for i in range(n):
  k=int(r.integers(3,7));d=L if edge else L*float(r.uniform(.2,.95));t=np.round(np.linspace(0,d,k),1);A=np.round(r.uniform(lo,hi,(k,2)),3);A[0]=np.maximum(A[0],.05);A[-1]=0
  if edge:A[0]=hi
  X.append((t,A))
 if F=='motor_left_on':X[-1][1][-1,1]=round(max(.02,.1*hi),3)
 if F=='rumble_too_strong':X[0][1][0,0]=round(hi*1.05,3)
 D=r.dirichlet(np.ones(n)*4)*duty*(.9999 if edge else float(r.uniform(.4,.9)))
 if F=='rumble_adds_up':D=np.ones(n)*duty*1.2/n
 X=[dict(event=f'hit_{i}',per_s=round(w*1000/t[-1],6),keys=[dict(t_ms=float(a),low=float(l),high=float(h)) for a,(l,h) in zip(t,A)]) for i,((t,A),w) in enumerate(zip(X,D))]
 J=dict(tick_hz=hz,input_buffer_ms=ms(buf),coyote_ms=ms(coy),hit_stop=stops,recoil=[recoil(b,r,F if i==b['curves']-1 else None,i) for i in range(b['curves'])],haptics=X)
 for k in b['off']:J[k]=None
 if F=='key_misspelled':J['cyote_ms']=J['coyote_ms']
 return J
def write(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps(feel(b,r,F),indent=1))
MAKE=dict.fromkeys(('feel_shooter','feel_brawler','feel_at_limits','feel_plain'),write)
# buffer, coyote time, longest freeze
STYLE=dict(tactical=([60,150],[50,120],60),stylized=([60,200],[80,150],120),plain=([60,200],[50,150],120))
def briefs(seed):
 r=np.random.default_rng([seed,131]);B={};u=lambda a,b:round(float(r.uniform(a,b)),3)
 for k in MAKE:
  s='tactical' if k=='feel_shooter' and r.random()<.6 else str(r.choice(list(STYLE)));buf,coy,top=STYLE[s];edge=k=='feel_at_limits';plain=k=='feel_plain'
  B[k]=dict(style=s,gameplay=dict(input_buffer_ms=buf,coyote_ms=coy,hit_stop_ms_max=top,hit_stop_share_max=.1,recoil=dict(kick_s_max=.1,recover_s=[.1,.6]),haptic_amplitude=[0,1],haptic_ms_max=500,haptic_duty_max=.5),
   tick_hz=int(r.choice([100,200] if edge else [50,60,100,120,128])),at=[int(r.integers(2)),int(r.integers(2))] if edge else [u(0,1),u(0,1)],edge=edge,events=int(r.integers(1,5)),curves=int(r.integers(1,4)),flat_top=int(r.integers(1,4)) if plain else 0,rest=u(.1,.4) if plain else 0,
   off=[str(r.choice(['hit_stop','haptics']))] if plain else ['recoil'] if k=='feel_brawler' and r.random()<.3 else [])
 return B
def main(O,seed,only=None):
 import grade_game_feel as G
 run(O,seed,only,'game_feel',G,MAKE,briefs,133)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
