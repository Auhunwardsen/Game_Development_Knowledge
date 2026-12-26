"""Tiny renderer and video file helpers for the picture and video exams."""
import subprocess
import numpy as np
from PIL import Image,ImageDraw
from glb import Glb
class Actor:
 """A skinned character or animal posed from its .glb clip."""
 def __init__(s,path,body='Body'):
  s.g=Glb(path);m=s.g.mesh(body);n=s.g.nodes[s.g.name[body]];k=s.g.j['skins'][n['skin']];s.f=m['f'];s.h=np.c_[m['v'],np.ones(len(m['v']))];s.J=k['joints'];s.B=s.g.acc(k['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float);s.w=m['weights'];s.j=m['joints'];s.c={}
 def clip(s,n,fps=60):
  if n not in s.c:
   T,P=s.g.clip(n,fps);V=[]
   for p in P:W=s.g.world(p);M=np.array([W[j]@b for j,b in zip(s.J,s.B)]);V.append(np.einsum('vk,vkij,vj->vi',s.w,M[s.j],s.h)[:,:3])
   s.c[n]=np.array(V)
  return s.c[n]
def draw(im,v,f,yaw,px,at,color):
 """Flat-shaded side view. yaw 0 looks along -X, so forward (+Z) points right."""
 c,q=np.cos(yaw),np.sin(yaw);x=v[:,2]*c-v[:,0]*q;d=v[:,0]*c+v[:,2]*q;p=np.c_[at[0]+x*px,at[1]-v[:,1]*px];a=np.stack([x,v[:,1],d],1);n=np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;s=.45+.55*np.clip(abs(n@np.array([.3,.6,.74])),0,1);D=ImageDraw.Draw(im)
 for i in np.argsort(d[f].mean(1)):D.polygon([tuple(p[k]) for k in f[i]],fill=tuple(int(q*s[i]) for q in color))
def write(path,frames,fps,wav=None,crf=23):
 h,w,_=frames[0].shape;c=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-']+(['-i',str(wav),'-c:a','aac','-b:a','192k'] if wav else [])+['-c:v','libx264','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p',str(path)]
 subprocess.run(c,input=b''.join(f.tobytes() for f in frames),check=True)
def read(path):
 o=subprocess.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate','-of','csv=p=0',str(path)],capture_output=True,text=True,check=True).stdout.strip().split(',');w,h=int(o[0]),int(o[1]);a,b=o[2].split('/')
 return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout,np.uint8).reshape(-1,h,w,3),int(a)/int(b)
def sound(path,sr=48000):return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)
def difference(a,b):
 """Mean difference per channel, 0 to 255, between two pictures of the same size (paths or arrays)."""
 f=lambda x:np.asarray(x if isinstance(x,np.ndarray) else Image.open(x).convert('RGB'),float);a,b=f(a),f(b);assert a.shape==b.shape,'sizes differ';return float(abs(a-b).mean())
def fmask(F,bg=None):
 """Foreground from pixels: difference from the per-pixel median over time, or from a given background color."""
 b=np.median(F[::max(1,len(F)//40)],0) if bg is None else bg;return abs(F.astype(np.int16)-b).sum(3)>70
