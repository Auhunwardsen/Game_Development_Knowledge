#!/usr/bin/env python3
"""Recording, stems and hand-over checks on real files made by FFmpeg. Each check does the job the advised way and the common wrong way, and the wrong way must fail.
Usage: python3 lab/capture_checks.py OUT.json [SEED]   Needs ffmpeg and ffprobe on the PATH, NumPy and SciPy. No engine and no recording program is run."""
import hashlib,json,os,pathlib,shutil,signal,subprocess,sys,tempfile,time
import numpy as np
from scipy.io import wavfile
F=30
def ff(*a):return subprocess.run(['ffmpeg','-v','error','-y',*map(str,a)],capture_output=True,text=True)
def pictures(p):
 """How many pictures can be decoded, and a fingerprint of them."""
 r=subprocess.run(['ffmpeg','-v','quiet','-i',str(p),'-map','0:v:0','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','yuv420p','-'],capture_output=True);n=320*180*3//2;return len(r.stdout)//n,hashlib.sha256(r.stdout).hexdigest()
def clip(r,out,sec,*extra):ff('-f','lavfi','-i',f'testsrc2=size=320x180:rate={F}:duration={sec}','-f','lavfi','-i',f"sine=frequency={int(r.integers(200,900))}:duration={sec}",'-c:v','libx264','-preset','veryfast','-g',F,'-c:a','aac',*extra,out)
def crash(d,r):
 """The recorder is killed while it writes, as in a crash or a power cut."""
 live=float(r.uniform(7,9));o={};P={}
 for k,x in dict(mkv=('rec.mkv',()),fragments=('frag.mp4',('-movflags','+frag_keyframe+empty_moov')),mp4=('rec.mp4',())).items():
  P[k]=(d/x[0],subprocess.Popen(['ffmpeg','-v','quiet','-y','-re','-f','lavfi','-i',f'testsrc2=size=320x180:rate={F}','-c:v','libx264','-preset','veryfast','-tune','zerolatency','-g',str(F),*x[1],str(d/x[0])],stdin=subprocess.DEVNULL,start_new_session=True))
 time.sleep(live)
 for k,(f,p) in P.items():os.killpg(p.pid,signal.SIGKILL);p.wait();o[k]=round(pictures(f)[0]/F,1)
 return min(o['mkv'],o['fragments'])>live-6,o['mp4']>0,dict(recorded_seconds=round(live,1),readable_seconds=o)
def remux(d,r):
 """MKV to MP4 for the editor: copy the streams instead of encoding again."""
 a,b,c=d/'a.mkv',d/'b.mp4',d/'c.mp4';clip(r,a,4);ff('-i',a,'-c','copy',b);ff('-i',a,'-c:v','libx264','-c:a','aac',c);w=pictures(a);return pictures(b)==w,pictures(c)==w,dict(pictures=w[0])
def stems(d,r):
 """Three parts exported from bar one, silence included, against parts trimmed to their first sound."""
 sr=48000;n=sr*8;T=np.arange(n)/sr;S=[]
 for i in range(3):
  k=int(r.uniform(0,.6 if i else .05)*n);x=np.zeros(n);x[k:]=np.sin(6.283*r.uniform(80,900)*T[k:])*.2;x[k:k+480]*=np.linspace(0,1,480);S.append(x)
 mix=sum(S);wavfile.write(d/'mix.wav',sr,(mix*32767).round().astype(np.int16))
 def back(trim):
  o=np.zeros(n)
  for i,x in enumerate(S):
   y=x[np.flatnonzero(np.abs(x)>1e-4)[0]:] if trim else x;p=d/f'stem{i}{trim}.wav';wavfile.write(p,sr,(y*32767).round().astype(np.int16));z=wavfile.read(p)[1]/32767;o[:len(z)]+=z
  return float(np.abs(o-wavfile.read(d/'mix.wav')[1]/32767).max())
 a,b=back(False),back(True);return a<1e-3,b<1e-3,dict(worst_difference=round(a,6),trimmed=round(b,3))
def uneven(d,r):
 """A recording whose pictures arrive unevenly: convert by its time stamps, or treat the pictures as evenly spaced."""
 n=int(r.integers(150,240));gap=r.choice([1,1,1,2,4],n);t=np.cumsum(gap)/60.;q=d/'list.txt';dur=float(t[-1]);step=d/'step';step.mkdir(exist_ok=True)
 clip(r,d/'src.mp4',dur+1);ff('-i',d/'src.mp4','-frames:v',n,step/'%04d.png');T=np.r_[0,t[:-1]]
 q.write_text(''.join(f"file '{step}/{i+1:04}.png'\nduration {g/60:.6f}\n" for i,g in enumerate(gap)));vfr=d/'vfr.mkv';ff('-f','concat','-safe','0','-i',q,'-fps_mode','vfr','-c:v','libx264','-preset','veryfast',vfr)
 good,bad=d/'good.mp4',d/'bad.mp4';ff('-i',vfr,'-vf','fps=60','-c:v','libx264','-preset','veryfast',good);ff('-r','60','-i',vfr,'-c:v','libx264','-preset','veryfast',bad)
 L=lambda p:pictures(p)[0]/60;a,b=L(good),L(bad);return abs(a-dur)<.15,abs(b-dur)<.15,dict(seconds=round(dur,2),by_time_stamps=round(a,2),evenly_spaced=round(b,2))
def dropped(d,r):
 """Skipped pictures are found from the time stamps. The file's length alone shows nothing."""
 sec=8;p=d/'full.mkv';clip(r,p,sec);k=np.sort(r.choice(np.arange(20,sec*F-20),int(r.integers(4,15)),False));q=d/'holes.mkv';e='+'.join(f'eq(n\\,{int(i)})' for i in k);ff('-i',p,'-vf',f"select=not({e})",'-fps_mode','passthrough','-c:v','libx264','-preset','veryfast','-c:a','copy',q)
 def pts(x):return np.sort([float(v) for v in subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=pts_time','-of','csv=p=0',str(x)],capture_output=True,text=True).stdout.replace(',',' ').split()])
 miss=lambda x:int(np.maximum(0,np.round(np.diff(pts(x))*F)-1).sum());long=lambda x:float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(x)],capture_output=True,text=True).stdout)
 return miss(q)==len(k) and miss(p)==0,abs(long(q)-long(p))>.1,dict(removed=len(k),found=miss(q))
CHECKS=dict(recording_survives_a_crash=crash,remux_changes_no_picture=remux,stems_start_together=stems,uneven_recording_keeps_its_length=uneven,dropped_pictures_are_counted=dropped)
def main(out,seed=1):
 rep={}
 for i,(k,f) in enumerate(CHECKS.items()):
  with tempfile.TemporaryDirectory() as d:a,b,x=f(pathlib.Path(d),np.random.default_rng([seed,i]));rep[k]=dict(recommended=bool(a),wrong_way=bool(b),measured=x);print('PASS' if a and not b else 'FAIL',k,x)
 bad=[k for k,v in rep.items() if not v['recommended'] or v['wrong_way']];v=subprocess.run(['ffmpeg','-version'],capture_output=True,text=True).stdout.split()[2];pathlib.Path(out).write_text(json.dumps(dict(ffmpeg=v,seed=seed,checks=rep,failures=bad),indent=1)+'\n');return bool(bad)
if __name__=='__main__':
 if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise SystemExit('SKIPPED (ffmpeg not available)')
 raise SystemExit(main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 1))
