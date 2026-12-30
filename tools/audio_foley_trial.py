"""Measure field-recorded foley; derive one mono 48k game cue from a licensed local recording."""
import argparse, hashlib, json, sys
from pathlib import Path
import numpy as np
from scipy.signal import stft
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'exams'))
import grade_audiotech as ga
def measure(p):
    sr,bits,x=ga.read(p)
    mono=x.mean(axis=1)
    freq,t,s=stft(mono,fs=sr,nperseg=min(1024,len(mono)),noverlap=min(512,max(0,len(mono)//2-1)))
    mag=np.abs(s);total=float(mag.sum());peak=float(abs(mono).max());n=max(1,int(.02*sr))
    rms=np.array([np.sqrt(np.mean(mono[i:i+n]**2)) for i in range(0,len(mono),n)])
    active=rms>max(rms.max()*10**(-30/20),1e-5)
    onset=np.flatnonzero(abs(mono)>peak*10**(-40/20))
    return {'sample_rate':sr,'bits':bits,'channels':x.shape[1],'duration_s':len(x)/sr,'lufs':ga.lufs(x,sr),'true_peak_dbtp':ga.true_peak(x),'dc_offset':float(abs(x.mean(0)).max()),'onset_ms':float(onset[0]/sr*1000) if len(onset) else None,'active_20ms_fraction':float(active.mean()),'spectral_centroid_hz':float((mag*freq[:,None]).sum()/max(total,1e-12)),'crest_db':ga.db(peak/max(np.sqrt(np.mean(mono**2)),1e-9)),'tail_relative_db':ga.db(abs(mono[-max(1,int(.005*sr)):]).max()/max(peak,1e-9))}
def write_pcm(path,x,sr):
    import wave
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes(np.rint(np.clip(x,-.9999,.9999)*32767).astype('<i2').tobytes())
def derive(source,out,begin,duration,target=-20):
    sr,bits,x=ga.read(source)
    if sr!=48000:raise ValueError('Decode source to 48k first')
    # Preserve real recording timing; crop rather than arbitrarily pitch/stretch.
    y=x.mean(1)[round(begin*sr):round(begin*sr)+round(duration*sr)].copy()
    if len(y)!=round(duration*sr):raise ValueError('Crop outside recording')
    y-=y.mean();y[:round(.012*sr)]*=np.linspace(0,1,round(.012*sr));y[-round(.06*sr):]*=np.cos(np.linspace(0,np.pi/2,round(.06*sr)))**2
    gain=min(target-ga.lufs(y[:,None],sr),-1.5-ga.true_peak(y[:,None]))
    y*=10**(gain/20);write_pcm(out,y,sr)
    return {'source_start_s':begin,'duration_s':duration,'gain_db':gain,'fade_in_ms':12,'fade_out_ms':60,'target_lufs':target,'time_stretch':1,'sha256':hashlib.sha256(Path(out).read_bytes()).hexdigest(),'metrics':measure(out)}
def main():
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('--out');p.add_argument('--start',type=float,default=0);p.add_argument('--duration',type=float,default=25/12);p.add_argument('--target',type=float,default=-20);args=p.parse_args()
    print(json.dumps(derive(args.source,args.out,args.start,args.duration,args.target) if args.out else measure(args.source),indent=2))
if __name__=='__main__':main()
