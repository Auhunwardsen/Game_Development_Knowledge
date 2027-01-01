"""Timed mix for v3: release F492 and tree hit F532 at 120 fps; frame numbers below are in 60ths of a second. 48 kHz mono. Recordings are the CC0 files in sources/; fire, whoosh and chip ticks are synthesised here."""
import subprocess,sys,wave,numpy as np
src,out=sys.argv[1:3]; SR=48000; n=int(SR*6.6); mix=np.zeros(n); rng=np.random.default_rng(4); t=np.arange(n)/SR
def load(x):
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{src}/{x}.mp3','-ac','1','-ar','48000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float); return a/np.abs(a).max()
def onset(a): e=np.convolve(np.abs(a),np.ones(96)/96,'same'); return int(np.argmax(e>.25*e.max()))
def put(a,frame,g,pre=.002,dur=.9,fade=.15):
    o=max(0,onset(a)-int(pre*SR)); a=a[o:o+int(dur*SR)].copy(); k=min(len(a),int(fade*SR)); a[-k:]*=np.linspace(1,0,k)**2; s=int(frame/60*SR-pre*SR); a=a[:n-s]; mix[s:s+len(a)]+=a*g
def band(x,lo,hi): F=np.fft.rfft(x); f=np.fft.rfftfreq(len(x),1/SR); return np.fft.irfft(F*np.exp(-(np.log2(np.maximum(f,1)/np.sqrt(lo*hi))/(np.log2(hi/lo)/2))**4),len(x))
env=lambda p:np.interp(t*60,[a for a,_ in p],[b for _,b in p])
nz=rng.normal(size=n)
mix+=band(nz,180,900)*env([(0,0),(138,0),(143,.045),(150,.016),(245,.016),(250,.05),(264,.06),(269,.03),(396,.008)])   # fire body, louder in flight
for _ in range(110):  # crackle only while lit
    s=int(rng.uniform(142,392)/60*SR); k=int(SR*.006); mix[s:s+k]+=rng.normal(size=k)*np.exp(-np.arange(k)/60)*rng.uniform(.01,.045)
mix+=band(rng.normal(size=n),700,3200)*env([(0,0),(62,0),(70,.014),(90,.010),(97,.003),(100,0),(396,0)])*(1+.5*np.sin(t*90)) # arrow leaves the quiver
# limbs and leather creak as the draw weight builds (2.5 to 3.6 s), then quiet at full draw
cr=np.zeros(n)
for k in range(46):
    u=(k/46)**.8; s=int((2.55+1.02*u+rng.uniform(-.006,.006))*SR); k_=int(SR*.012); cr[s:s+k_]+=rng.normal(size=k_)*np.exp(-np.arange(k_)/110)*rng.uniform(.3,1)
mix+=band(cr,350,1500)*.085
put(load('bow-string-thwang'),247,.62,dur=.5); imp=load('arrow-impact'); e=np.convolve(np.abs(imp),np.ones(48)/48,'same'); imp=imp[max(0,int(np.argmax(np.diff(e[::24])))*24-96):]
def put0(a,frame,g,dur,fade):
    a=a[:int(dur*SR)].copy(); k=int(fade*SR); a[-k:]*=np.linspace(1,0,k)**2; s=int(frame/60*SR)-60; a=a[:n-s]; mix[s:s+len(a)]+=a*g
put0(imp,266,.80,.5,.15); put(load('wood-crack'),267,.42,dur=.8,fade=.3)
for f in (293,296,298,302,305): k=int(SR*.02); s=int(f/60*SR); mix[s:s+k]+=band(rng.normal(size=k),900,3000)*np.exp(-np.arange(k)/150)*.05 # chips land
mix[-2400:]*=np.linspace(1,0,2400); mix*=.70/np.abs(mix).max(); wave_=wave.open(out,'wb'); wave_.setnchannels(1); wave_.setsampwidth(2); wave_.setframerate(SR); wave_.writeframes((mix*32767).astype('<i2').tobytes()); wave_.close()
for f,nm in ((246,'release'),(266,'hit')):
    s=int(f/60*SR); w=np.abs(mix[s-1200:s+2400]); print(nm,'frame',f,'loudest rise at',round((np.argmax(np.diff(np.convolve(w,np.ones(48)/48,'valid')))-1200+48)/SR*1000,1),'ms after frame')
print('peak dBFS',round(20*np.log10(np.abs(mix).max()),1))
