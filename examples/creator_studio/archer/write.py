# ------------------------------------------------------------------ write project
out={}; prev={}
for f in range(N+1):
    for i,k in keys[f].items():
        v={a:round(k[a],4) for a in k}
        if i in prev:   # keep angles continuous
            for a in ('rx','ry','rz'):
                while v[a]-prev[i][a]>180: v[a]=round(v[a]-360,4)
                while v[a]-prev[i][a]<-180: v[a]=round(v[a]+360,4)
        prev[i]=v; keys[f][i]=v
for i in {i for k in keys.values() for i in k}:   # drop keys that only repeat their neighbours
    for f in range(N+1):
        a,b,c=(keys.get(x,{}).get(i) for x in (f-1,f,f+1))
        same=lambda p,r:p is not None and r is not None and all(abs(p[x]-r[x])<1e-4 for x in p)
        if f in (0,N) or not(same(keys[f-1][i],keys[f][i]) and same(keys[f+1][i],keys[f][i])): out.setdefault(str(f),{})[i]=keys[f][i]
MEANT=[['Chest Strap','Tunic Body'],['Scarf Wrap','Tunic Body'],['Scarf Tail','Scarf Knot'],['Tunic Skirt','Skirt Hem Trim'],['Bow Riser','Bow Grip'],['Tunic Hips','Thigh L'],['Tunic Hips','Thigh R']]+[[a+s,b+s] for s in 'LR' for a,b in (('Sleeve Trim ','Tunic Body'),('Thigh ','Boot Cuff '),('Sleeve ','Tunic Body'),('Sleeve ','Bracer '),('Arm ','Tunic Body'),('Arm ','Bracer '))]+[[o['name'],o['name'][:6]+' '+o['name'].split()[2]] for o in objs if re.match(r'Bracer Lace',o['name'])]
MEANT=[[a,b[:-1] if b.startswith('Tunic Body') and b!='Tunic Body' else b] for a,b in MEANT]
base.update(meantToTouch=MEANT,lightTurn=90,bones=bones,objects=objs,keyframes=dict(sorted(out.items(),key=lambda k:int(k[0]))),fps=FPS,totalFrames=N,interp='cubic',ikFootL=False,ikFootR=False,coupleWeapon=False,motionQuality=None,motionReviewApproved=False,audioCues=[],
 events=dict(hitStart=HIT,hitEnd=HIT+2,hitStop=0,sfxFrame=REL,cancelFrame=N,multiHits=[[HIT,HIT+2]],multiSfx=[REL,HIT]),
 vfxEmitters=[dict(id='v2_hit',name='Tree Hit Embers',kind='sparks',bone='impact_fx',startFrame=HIT,endFrame=HIT+26,color='#ff8a2e',rate=30,speed=.85,size=.010,gravity=1.6)])
import base64,os,wave
W_=os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])),'mix_v2.wav')
if os.path.exists(W_):
    w=wave.open(W_,'rb'); base['customAudio']=dict(sampleRate=w.getframerate(),pcm16=base64.b64encode(w.readframes(w.getnframes())).decode()); base['audioCues']=[dict(id='cue_full_mix',bone='arrow',sound='custom',frame=0,pitch=1.,gainDb=0.)]
base['project_meta'].update(project_name='archer_v2',name='Flaming Arrow Tree Impact v2',imported_glbs=[])
json.dump(base,open(sys.argv[2],'w'),separators=(',',':'))
json.dump(dict(out),open('/tmp/arch/v2/keys.json','w'))
worst=max(rep['reach']); tri=sum(len(o['bakedMesh']['idx'])//3 for o in objs)
print(dict(bones=len(bones),parts=len(objs),tris=tri,max_arm_reach=[round(worst[0],3),*worst[1:]],string_len_err_m=rep['string'],wristL=round(rep['wristL']),wristR=round(rep['wristR']),hitTip=hitTip.round(3).tolist(),tree=treeC.round(3).tolist()))
print('over-reach',[(round(a,2),f,s) for a,f,s in rep['reach'] if a>.995][:8]); print('wristR',{f:rep['wR'][f] for f in range(0,151,10)},'wristL',{f:rep['wL'][f] for f in range(0,151,10)})
