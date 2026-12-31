#!/usr/bin/env python3
"""Extract anonymous 2D motion tracks or optional MediaPipe body landmarks from local video.

No downloader, inference assets, training, or retargeting included. Only decoded video pixels
are used; sound is discarded. Results are observations, not a validated rig animation.
"""
from __future__ import annotations
import argparse, hashlib, json, math, shutil, subprocess
from pathlib import Path
import numpy as np

SCHEMA = 'gdk-motion-track/1'
def motion_center(previous, frame):
    diff=np.abs(frame.astype(np.float32)-previous.astype(np.float32))
    mask=np.maximum(diff-20,0)
    s=float(mask.sum())
    if s<50: return None
    y,x=np.indices(mask.shape)
    return {'x':round(float((x*mask).sum()/s/(mask.shape[1]-1)),5),
            'y':round(float((y*mask).sum()/s/(mask.shape[0]-1)),5),
            'strength':round(float(np.count_nonzero(mask)/mask.size),5)}

def seed_points(previous, frame, count=12):
    im=frame.astype(np.float32)
    dx=np.abs(np.roll(im,1,axis=1)-np.roll(im,-1,axis=1))
    dy=np.abs(np.roll(im,1,axis=0)-np.roll(im,-1,axis=0))
    moving=np.abs(im-previous.astype(np.float32))
    score=np.minimum(dx,dy)*(moving>18)
    score[:12]=score[-12:]=0; score[:,:12]=score[:,-12:]=0
    points=[]
    for _ in range(count):
        y,x=np.unravel_index(int(score.argmax()),score.shape)
        if score[y,x]<20:break
        points.append((int(x),int(y)))
        score[max(0,y-20):y+21,max(0,x-20):x+21]=0
    return points

def match_point(previous, frame, x, y, radius=10, half=3):
    h,w=frame.shape
    if not half<=x<w-half or not half<=y<h-half:return None
    template=previous[y-half:y+half+1,x-half:x+half+1].astype(np.float32)
    if template.std()<8:return None
    x0=max(half,x-radius);x1=min(w-half-1,x+radius)
    y0=max(half,y-radius);y1=min(h-half-1,y+radius)
    region=frame[y0-half:y1+half+1,x0-half:x1+half+1].astype(np.float32)
    windows=np.lib.stride_tricks.sliding_window_view(region,template.shape)
    errors=np.mean(np.abs(windows-template),axis=(-2,-1))
    iy,ix=np.unravel_index(int(errors.argmin()),errors.shape)
    err=float(errors[iy,ix])
    if err>28:return None
    # Ignore the immediate neighborhood, but reject distinct nearly equal minima:
    # periodic texture provides no evidence of which displacement is correct.
    alt=errors.copy()
    alt[max(0,iy-1):iy+2,max(0,ix-1):ix+2]=np.inf
    if float(alt.min())-err<1.0:return None
    return x0+ix,y0+iy,round(1-err/28,4)

def match_point_robust(previous, frame, x, y, radius=10, half=3):
    """Zero-mean normalized comparison; reject ambiguous, flat or extreme contrast patches."""
    h,w=frame.shape
    if not half<=x<w-half or not half<=y<h-half:return None
    template=previous[y-half:y+half+1,x-half:x+half+1].astype(np.float32)
    std=float(template.std())
    if std<8:return None
    x0,x1=max(half,x-radius),min(w-half-1,x+radius)
    y0,y1=max(half,y-radius),min(h-half-1,y+radius)
    region=frame[y0-half:y1+half+1,x0-half:x1+half+1].astype(np.float32)
    win=np.lib.stride_tricks.sliding_window_view(region,template.shape)
    centered=win-win.mean(axis=(-2,-1),keepdims=True)
    dev=np.sqrt(np.mean(centered*centered,axis=(-2,-1)))
    corr=np.mean(centered*(template-template.mean()),axis=(-2,-1))/np.maximum(dev*std,1e-5)
    corr=np.where((dev>=max(8,std*.4))&(dev<=std*2.5),corr,-2.)
    iy,ix=np.unravel_index(int(corr.argmax()),corr.shape);best=float(corr[iy,ix])
    if best<.85:return None
    alt=corr.copy();alt[max(0,iy-1):iy+2,max(0,ix-1):ix+2]=-2
    if best-float(alt.max())<.045:return None
    return x0+ix,y0+iy,round(min(1.,max(0.,best)),4)

def exposure_normalized(previous,frame):
    """Subtract global signed median exposure shift, preserving spatial motion."""
    delta=frame.astype(np.float32)-previous.astype(np.float32)
    offset=float(np.median(delta))
    return np.clip(frame.astype(np.float32)-offset,0,255).astype(np.uint8)

def extract_features(frames,fps):
    previous=None;tracks={};result=[];next_id=0
    for i,frame in enumerate(frames):
        points=[]; center=None
        if previous is not None:
            corrected=exposure_normalized(previous,frame)
            center=motion_center(previous,corrected)
            updated={}
            for id_,(x,y) in tracks.items():
                match=match_point_robust(previous,frame,x,y)
                if match is None:continue
                nx,ny,c=match
                reverse=match_point_robust(frame,previous,nx,ny)
                if reverse is None or math.hypot(reverse[0]-x,reverse[1]-y)>2:continue
                updated[id_]=(nx,ny)
                points.append({'id':id_,'x':round(nx/(frame.shape[1]-1),5),'y':round(ny/(frame.shape[0]-1),5),'confidence':c})
            if len(updated)<6:
                for x,y in seed_points(previous,corrected):
                    if any(math.hypot(x-px,y-py)<15 for px,py in updated.values()):continue
                    if len(updated)>=12:break
                    next_id+=1;id_=str(next_id);updated[id_]=(x,y)
                    points.append({'id':id_,'x':round(x/(frame.shape[1]-1),5),'y':round(y/(frame.shape[0]-1),5),'confidence':None})
            tracks=updated
        result.append({'t':round(i/fps,6),'points':points,'motion':center})
        previous=frame
    return result

def decoded_frames(video,width,height,fps,max_seconds,rgb=False):
    if not shutil.which('ffmpeg'):raise RuntimeError('ffmpeg not available')
    channels=3 if rgb else 1;pixfmt='rgb24' if rgb else 'gray';n=width*height*channels
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(video),'-t',str(max_seconds),'-an','-sn','-vf',f'fps={fps},scale={width}:{height}','-f','rawvideo','-pix_fmt',pixfmt,'-']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        assert p.stdout is not None
        for _ in range(math.ceil(max_seconds*fps)):
            raw=p.stdout.read(n)
            if not raw:break
            if len(raw)!=n:raise RuntimeError('Truncated decoded frame')
            yield np.frombuffer(raw,dtype=np.uint8).reshape((height,width,3) if rgb else (height,width))
        p.stdout.close()
        if p.wait(timeout=10)!=0:raise RuntimeError('ffmpeg decode failed')
    finally:
        if p.poll() is None:p.kill();p.wait()

def extract_pose(frames,fps,model):
    try:
        import mediapipe as mp
    except ImportError as e:raise RuntimeError('MediaPipe not installed; use feature mode or configure the SDK locally') from e
    vision=mp.tasks.vision
    opts=vision.PoseLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),running_mode=vision.RunningMode.VIDEO,num_poses=1)
    result=[]
    with vision.PoseLandmarker.create_from_options(opts) as landmarker:
        for i,f in enumerate(frames):
            timestamp=round(1000*i/fps)
            r=landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(f)),timestamp)
            points=[]
            if r.pose_landmarks:
                world=r.pose_world_landmarks[0] if r.pose_world_landmarks else []
                for j,p in enumerate(r.pose_landmarks[0]):
                    if not all(math.isfinite(v) for v in (p.x,p.y,p.z)):continue
                    visibility=getattr(p,'visibility',None);presence=getattr(p,'presence',None)
                    conf=[v for v in (visibility,presence) if v is not None and math.isfinite(v)]
                    if not conf:continue
                    q={'id':str(j),'x':float(p.x),'y':float(p.y),'z':float(p.z),'confidence':max(0.,min(1.,*conf))}
                    if j<len(world) and all(math.isfinite(v) for v in (world[j].x,world[j].y,world[j].z)):
                        q['world_estimate']=[float(world[j].x),float(world[j].y),float(world[j].z)]
                    points.append(q)
            result.append({'t':round(i/fps,6),'points':points,'motion':None})
    return result

def probe(video):
    p=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(video)],capture_output=True,text=True,check=True,timeout=15)
    s=json.loads(p.stdout)['streams'][0];return int(s['width']),int(s['height'])

def sha256(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('video',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fps',type=int,default=12);p.add_argument('--seconds',type=float,default=10)
    p.add_argument('--method',choices=['features','pose'],default='features');p.add_argument('--model',type=Path)
    p.add_argument('--source',required=True);p.add_argument('--license',required=True);p.add_argument('--rights-confirmed',action='store_true')
    a=p.parse_args(argv)
    if not a.rights_confirmed:p.error('Confirm footage rights and any required subject consent (--rights-confirmed).')
    if not a.video.is_file() or a.video.stat().st_size>250*1048576:p.error('Expected local video under 250 MiB.')
    if not 1<=a.fps<=30 or not 0<a.seconds<=60:p.error('fps 1–30, seconds 0–60.')
    if a.out.exists():p.error('Output exists; choose a new path.')
    if a.method=='pose' and (a.model is None or not a.model.is_file()):p.error('Pose mode needs an existing local .task model.')
    w,h=probe(a.video);scale=min(1,640/max(w,h));w=max(2,int(w*scale)//2*2);h=max(2,int(h*scale)//2*2)
    frames=decoded_frames(a.video,w,h,a.fps,a.seconds,a.method=='pose')
    result=extract_pose(frames,a.fps,a.model) if a.method=='pose' else extract_features(frames,a.fps)
    if not result:raise RuntimeError('No decoded frames')
    data={'schema':SCHEMA,'method':'mediapipe-pose-estimate' if a.method=='pose' else 'patch-feature-tracking','coordinate_space':'normalized image (x right, y down); estimated world coordinates only in pose mode','fps':a.fps,'width':w,'height':h,'source':a.source,'license':a.license,'source_sha256':sha256(a.video),'training_approved':False,'frames':result}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(data,allow_nan=False,indent=2)+'\n')
    print(f"EXTRACTED {len(result)} sampled frames; {sum(bool(f['points']) for f in result)} with observed points; {a.out}")
if __name__=='__main__':main()
