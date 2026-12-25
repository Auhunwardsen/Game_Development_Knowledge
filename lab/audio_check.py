"""Synthesize original footstep variations and measure them with FFmpeg. Usage: python audio_check.py ASSET_DIR"""
import json,math,pathlib,random,re,struct,subprocess,sys,wave
D=pathlib.Path(sys.argv[1]);SR=48000;R={}
for k in range(4):
 r=random.Random(100+k);n=int(SR*(.18+.02*k));lp=0;y=[]
 for i in range(n):
  t=i/SR;lp+=(r.uniform(-1,1)-lp)*(.18+.04*k);thud=math.sin(2*math.pi*(95-120*t+6*k)*t)*math.exp(-t*38);grit=lp*(math.exp(-t*30)+.35*math.exp(-abs(t-.07)*90))
  y.append((.8*thud+.9*grit)*min(1,i/48)*min(1,(n-i)/480))
 g=10**(-3/20)/max(map(abs,y));p=D/f'step_{k}.wav'
 with wave.open(str(p),'wb') as w:w.setparams((1,2,SR,0,'NONE',''));w.writeframes(b''.join(struct.pack('<h',round(v*g*32767)) for v in y))
 e=subprocess.run(['ffmpeg','-hide_banner','-i',str(p),'-af','volumedetect,astats=metadata=0','-f','null','-'],capture_output=True,text=True).stderr
 tp=subprocess.run(['ffmpeg','-hide_banner','-i',str(p),'-af','aresample=192000,volumedetect','-f','null','-'],capture_output=True,text=True).stderr
 f=lambda s,t:float(re.search(s+r'\s*:?\s*(-?[\d.]+)',t)[1])
 R[p.name]=dict(seconds=round(n/SR,3),sample_peak_db=f('max_volume',e),oversampled_peak_db=f('max_volume',tp),rms_db=f('RMS level dB',e),dc_offset=f('DC offset',e))
(D/'audio_report.json').write_text(json.dumps(R,indent=1)+'\n');print(json.dumps(R))
