import re
def r(s,a,b,n=1):
    assert s.count(a)==n,(s.count(a),a); return s.replace(a,b)
top=open('top.py').read(); B=open('meshB_grip.py').read(); W=open('write.py').read(); A_=open('meshA.py').read(); lp=open('bottom_loop.py').read()
top=r(top,'DRAW=.672','DRAW=.632'); top=r(top,'AL=.80','AL=.84'); top=r(top,'inQ=qMouth-qAx*.20','inQ=qMouth-qAx*.285'); pass
top=r(top,"bone('twist1_'+s,'forearm_'+s,[g*.095,0,0],.05); bone('twist2_'+s,'forearm_'+s,[g*.175,0,0],.05)","bone('twist1_'+s,'forearm_'+s,[g*.12,0,0],.05); bone('twist2_'+s,'forearm_'+s,[g*.17,0,0],.05); bone('twist3_'+s,'forearm_'+s,[g*.215,0,0],.05)")
top=r(top,"setk(f,'twist1_'+s,Rx(pron*.33)); setk(f,'twist2_'+s,Rx(pron*.72))","[setk(f,f'twist{q}_{s}',Rx(pron*w_)) for q,w_ in ((1,.25),(2,.50),(3,.76))]")
B=r(B,'du in enumerate','du in enumerate') if 'du in enumerate' in B else B
B=r(B,'(AL+du)','(AL+du-.03)')
B=r(B,'GW,GD,gx0,gz0=17.6,10.,-5.4,-5.2; GTs=224','GW,GD,gx0,gz0=24.,10.,-5.4,-5.2; GTs=256'); B=r(B,'nx_,nz_=116,66','nx_,nz_=150,66'); B=r(B,'range(1100)','range(1500)')
B=r(B,'((-1.7,-2.6,2.3,1.1),(.9,-3.1,2.6,1.25),(2.9,-2.7,2.2,1.0),(5.6,-2.2,2.5,1.2))','((-1.7,-2.6,2.3,1.1),(.9,-3.1,2.6,1.25),(3.1,-2.7,2.2,1.0),(5.7,-3.2,2.5,1.2),(8.3,-2.7,2.4,1.1),(10.6,-3.2,2.7,1.25),(14.9,-2.5,2.4,1.15))')
B=r(B,'((1.35,.95,.15),(1.62,1.02,.09),(3.3,-.95,.20),(-.9,-.95,.17),(5.0,.8,.18),(2.1,-.9,.10))','((1.35,1.05,.15),(1.62,1.12,.09),(3.3,-.95,.20),(-.9,-.95,.17),(7.0,.9,.18),(5.1,-.9,.10),(11.3,-.9,.19),(13.4,.75,.14))')
B=r(B,'(2.1+9.6*math.cos(a),y_','(5.4+13.5*math.cos(a),y_')
W='''for _n in ('Tunic Skirt','Skirt Hem Trim'):
    _o=next(o for o in objs if o['name']==_n)
    def _w(v):
        k=.95*sm((.02-v[1])/.15); s_=sm((v[0]+.09)/.18); return [(0,1-k),(1,k*s_),(2,k*(1-s_))]
    skin(_o,['pelvis','thigh_L','thigh_R'],_w)
'''+W
W=W.replace('archer_v2','archer_v3').replace('v2_hit','v3_hit').replace('Impact v2','Impact v3').replace('mix_v2.wav','mix_v3.wav')
W=r(W,"json.dump(dict(out),open('/tmp/arch/v2/keys.json','w'))\n",''); W=W[:W.index('worst=max(rep')]+"print(dict(bones=len(bones),parts=len(objs),tris=sum(len(o['bakedMesh']['idx'])//3 for o in objs),string_err_mm=round(rep['string']*1000,3),**{k:float(v) for k,v in phys.items()},REL=REL,SEP=SEP,HIT=HIT,tree=treeC.round(3).tolist()))\nfor s in 'LR': print(s,'reach',J[s][:,0].max().round(3),'flex',J[s][:,1].min().round(),J[s][:,1].max().round(),'twist',J[s][:,2].min().round(),J[s][:,2].max().round(),'wrist',J[s][:,3].max().round(),int(J[s][:,3].argmax()),'draw',J[s][468].round(2))\n"
W=re.sub(r"vfxEmitters=\[.*\]\)","vfxEmitters=[])",W,count=1)
B=r(B,"'#e2b57a' if i%3 else '#6a4a35',.9)","'#ffb347' if i>=11 else '#e2b57a' if i%3 else '#6a4a35',.9,emis=1. if i>=11 else 0.)"); B=r(B,"l=rng.uniform(.014,.030)","l=rng.uniform(.014,.030) if i<11 else .009") 
lp=r(lp,"n=nockW[f]; d1=unit(ris(f)+bowR[f]@A([.0,0,0])-n) if f>GRAB else qAx","n=nockW[f]; qa=qAx_(f)"); lp=lp.replace("unit(qAx*(1-k)","unit(qa*(1-k)").replace("np.cross([0,0,1.],qAx)","np.cross([0,0,1.],qa)").replace(")),qAx))*-(1-k)",")),qa))*-(1-k)")
i=A_.index("for i in range(3): add(f'Scarf Tail"); j=A_.index("# head ---")
A_=A_[:i]+'''_sc=interp_rows([(.034,.016,.006),(.022,.020,.0075),(.006,.022,.007),(-.03,.027,.0065),(-.10,.030,.0052),(-.18,.032,.005),(-.25,.035,.0048),(-.300,.037,.0042),(-.304,.036,.0012)],30)
_o=add('Scarf Tail','scarf_1',*loft([((.0035*math.sin(y*38),y,.003*math.sin(y*30)-.030*sm((y+.016)/.045)),(w,0,0),(0,0,t)) for y,w,t in _sc],24,fn=lambda v,t:1+.05*math.sin(3*t+v*9),uvr=(1,3)),RUST,.95)
add('Scarf Knot','scarf_1',*loft([((0,.014+.024*math.cos(t),-.016),(.0245*math.sin(t)+.0004,0,0),(0,0,.0165*math.sin(t)+.0004)) for t in np.linspace(math.pi,0,15)],20,fn=lambda v,t:1+.07*math.sin(4*t+v*5),uvr=(1,1)),RUST,.95)
skin(_o,['scarf_1','scarf_2','scarf_3'],lambda v:blend([(.055,0),(.145,1),(.155,1),(.245,2)],-v[1]))
'''+A_[j:]
i=A_.index("add('Tunic Skirt'"); j=A_.index("# chest strap as a closed band"); A_=A_[:i]+open('skirt.py').read()+A_[j:]
i=A_.index("add('Tunic Body'"); A_=A_[:i]+A_[A_.index("add('Tunic Hips'"):]
i=A_.index("add('Neck','neck'"); j=A_.index("add('Scarf Wrap'")
A_=A_[:i]+'''skin(add('Neck','neck',*loft([((0,y,z),(0,0,-d),(w,0,0)) for y,w,d,z in ((-.060,.072,.050,-.006),(-.045,.062,.050,-.005),(-.02,.050,.047,-.002),(.01,.0485,.0485,-.001),(.04,.0470,.0485,.001),(.065,.0475,.0495,.003),(.085,.0480,.0520,.001),(.105,.0490,.0560,-.006),(.125,.0480,.0590,-.013),(.145,.040,.050,-.016))],28),SK,.8),['chest','neck','head'],lambda v:blend([(-.05,0),(.0,1),(.025,1),(.085,2)],v[1]))
'''+A_[j:]
a_=open('arms.py').read(); i=a_.index('def blend('); j=a_.index('rng_=lambda'); helpers=a_[i:j]; a_=a_[:i]+a_[j:]
lp=r(lp,"    limb(f,'',","    setk(f,'bow_riser',HG.T); limb(f,'',")
i=lp.index("    cl=[('head'"); lp=lp[:i]
lp=r(lp,"                for bid,off,r in colls:","                for bid,tb,mg in TBL:\n                    X,R=world(f,bid,c)\n                    for i_ in range(2*n):\n                        i=i_//2; m_=P[i] if i_%2 else (P[i]+(P[i-1] if i else O))/2; q=R.T@(m_-X)\n                        if tb[0,0]<q[1]<tb[-1,0]:\n                            k_r=[np.interp(q[1],tb[:,0],tb[:,z_]) for z_ in range(1,5)]; ex,ez=(q[0]-k_r[0])/(k_r[2]+mg[name]),(q[2]-k_r[1])/(k_r[3]+mg[name]); e_=math.hypot(ex,ez)\n                            if e_<1: q=A([k_r[0]+(q[0]-k_r[0])/e_,q[1],k_r[1]+(q[2]-k_r[1])/e_]); P[i]=P[i]+(X+R@q-m_)*(1 if i_%2 else 1.6)\n                if name=='braid':\n                    T_,tv_,tn_=CLOTH[0]; Q_=A([(P[i]+(P[i-1] if i else O))/2 if not h_ else P[i] for i in range(n) for h_ in (0,1)]); d_i,k_i=T_.query(Q_)\n                    for i_ in range(2*n):\n                        s_=float((Q_[i_]-tv_[k_i[i_]])@tn_[k_i[i_]])\n                        if s_<.034 and d_i[i_]<.075: P[i_//2]=P[i_//2]+tn_[k_i[i_]]*min(.034-s_,.02)*(1 if i_%2 else 1.2)\n                    X,R=world(f,'chest',c)\n                    for i in range(n):\n                        q=R.T@(P[i]-X)\n                        P[i]=P[i]-R[:,0]*(max(0,q[0]-.03)+min(0,q[0]+.075))*.25-R[:,2]*max(0,q[2]+.075)*.25\n                for bid,off,r in colls:")
W='''# the strap lies on the finished tunic all the way round
_tb=next(o for o in objs if o['name']=='Tunic Body'); _tp_=A(_tb['bakedMesh']['pos']).reshape(-1,3); _tp_=_tp_[abs(_tp_[:,0])<.19]; _R=[]
for i in range(61):
    t=2*math.pi*i/60; yy=-.02-.10*math.sin(t); d=A([math.sin(t),math.cos(t)]); q=_tp_[abs(_tp_[:,1]-yy)<.016]; k=q[:,[0,2]]@d; lat=abs(q[:,0]*d[1]-q[:,2]*d[0]); m=(k>0)&(lat<.016); _R.append(k[m].max() if m.any() else .12)
_R=A(_R); _R[-1]=_R[0]
for _ in range(3): _R[:-1]=np.maximum(_R[:-1],(.5*_R[:-1]+.25*(np.roll(_R[:-1],1)+np.roll(_R[:-1],-1))))
_R[-1]=_R[0]; _st=next(o for o in objs if o['name']=='Chest Strap'); _n=loft([(A([math.sin(t)*(k_+.0035),-.02-.10*math.sin(t),math.cos(t)*(k_+.0035)]),A([math.sin(t),0,math.cos(t)])*.0045,unit([-.10*math.cos(t)*0,1,0])*.014) for t,k_ in zip(np.linspace(0,2*math.pi,61),_R)],8,caps=False,uvr=(.3,4))
_st['bakedMesh']=dict(pos=[round(float(x),5) for x in A(_n[0]).ravel()],uv=[round(float(x),4) for x in A(_n[1]).ravel()],idx=[int(x) for x in np.asarray(_n[2]).ravel()]); _st['skin']=json.loads(json.dumps(_tb['skin']))
from scipy.spatial import cKDTree as _KT
_q=_KT(A(_tb['bakedMesh']['pos']).reshape(-1,3)).query(A(_n[0]))[1]; _st['bone']=_tb['bone']; _st['skin']=dict(bones=_tb['skin']['bones'],j=[int(x) for x in A(_tb['skin']['j']).reshape(-1,4)[_q].ravel()],w=[float(x) for x in A(_tb['skin']['w']).reshape(-1,4)[_q].ravel()])
def madeOf(n):
    for k,m in (('Flame','energy'),('Sleeve','wool'),('Chip','wood'),('Hand ','flesh'),('Arm ','flesh'),('Neck','flesh'),('Head and Face','flesh'),('Eye','flesh'),('Lash','hair'),('Brow','hair'),('Ear','flesh'),('nail','bone'),('Hair Band','wool'),('Braid Tie','wool'),('Hair','hair'),('Lock','hair'),('Strand','hair'),('Braid','hair'),('Bodkin','steel'),('Vane','hair'),('Nock','bone'),('Shaft','leather' if 'Boot' in n else 'wood'),('Buckle','bronze'),('Trim','wool'),('Tunic','wool'),('Scarf','wool'),('Thigh','wool'),('Binding','bronze'),('Band','leather'),('Bow','wood'),('Limb','wood'),('Tip','bone'),('String','wool'),('Serving','wool'),('Boot','leather'),('Belt','leather'),('Strap','leather'),('Bracer','leather'),('Quiver','leather'),('Hanger','leather'),('Pitch','leather'),('Stone','stone'),('Rock','stone'),('Trunk','wood'),('Bark','wood'),('Root','wood'),('Branch','wood'),('Heartwood','wood')):
        if k in n: return m
for o in objs:   # faces squashed to a line draw nothing and break tangents on export
    _M=o['bakedMesh']; _p=A(_M['pos'],float).reshape(-1,3); _t=A(_M['idx'],int).reshape(-1,3); _k=np.linalg.norm(np.cross(_p[_t[:,1]]-_p[_t[:,0]],_p[_t[:,2]]-_p[_t[:,0]]),axis=1)>2e-12
    if not _k.all(): _M['idx']=[int(x) for x in _t[_k].ravel()]
for o in objs:
    m=madeOf(o['name']); o['name'].startswith('Chip') and o.update(free=True)
    if re.search('Lace|Quiver Band',o['name']): m='bronze'
    elif o['name']=='Bow Grip': m='leather'
    elif re.search('Trunk|Bark|Branch',o['name']): m='bark'
    elif o['name']=='Braid Root Wrap': m='wool'
    if m: o['material']=m; o['texSlot']=-1; o['metallic']=1. if m in ('bronze','steel') else 0.
    if m=='flesh' and not o['name'].startswith('Eyeball'): o['roughness']=.6
    if o['name'].startswith('Eyeball'): o['relief']=0.
    if 'nail' in o['name']: o['relief']=.15
    else: print('no material:',o['name'])
    M=o['bakedMesh']; p_=A(M['pos']).reshape(-1,3); t_=A(M['idx'],int).reshape(-1,3)
    if o['name'].startswith('Hand '):   # two points of the grown skin that landed on each other are moved apart
        _,w_=np.unique(np.round(p_/(np.ptp(p_)*2e-5)),axis=0,return_inverse=True); w_=w_.ravel(); first={}; same=A([first.setdefault(x,i) for i,x in enumerate(w_)]); t_=same[t_]; n0=len(t_)
        for _ in range(4):   # an edge shared by four faces is closed up to one point
            t_=t_[(t_[:,0]!=t_[:,1])&(t_[:,1]!=t_[:,2])&(t_[:,0]!=t_[:,2])]; k_=np.sort(t_,1); _,iv,ct=np.unique(k_,axis=0,return_inverse=True,return_counts=True); t_=t_[ct[iv.ravel()]==1]
            e_=np.sort(np.vstack([t_[:,[0,1]],t_[:,[1,2]],t_[:,[2,0]]]),1); ee,ct=np.unique(e_,axis=0,return_counts=True); bad=ee[ct>2]
            if not len(bad): break
            for a,b in bad: t_[t_==b]=a
        M['idx']=[int(x) for x in t_.ravel()]; print(o['name'],'faces closed up',n0-len(t_),'left',len(bad))
'''+W
W='''for f in FR_ALL:   # knuckle helpers follow at half the bend
    for s in 'LR':
        for k in list(FY)+['thumb']:
            for j in (1,2,3): q=keys[f][f'{k}_{j}_{s}']; setk(f,f'{k}_h{j}_{s}',slerp(np.eye(3),E(q['rx'],q['ry'],q['rz']),.5))
'''+W
W='''for k in ('index','middle','ring'):   # smooth the solved string fingers and hold them from the grab to the release
    ks=sorted(HK); ds=[drawC[q][0] for q in ks]; a=A([[np.interp(drawC[f][0],ds,[HK[q][k][j] for q in ks]) for j in range(3)] for f in range(NOCK,REL+1)])
    for f in range(GRAB-20,REL+10):
        u=sm((f-GRAB+20)/20) if f<GRAB else 1 if f<=REL+2 else 1-sm((f-REL-2)/7)
        for j in range(3): q=keys[f][f'{k}_{j+1}_R']; q['ry']=float(q['ry']*(1-u)+a[min(max(f,NOCK),REL)-NOCK][j]*u)
'''+W
lp=r(lp,'fo=sm((tl-REL/FPS-.02)/.07) if f>REL else 0','rt=max(0.,tl-REL/FPS-.012); fo=1-math.exp(-rt*29)*(math.cos(rt*36)+.805*math.sin(rt*36)) if f>REL else 0')
i=lp.index("    [setk(f,f'thumb_{j+1}_L'")
lp=lp[:i]+'''    pn=c_ if f<=S(1.1) else 1.; tk=sm((f-NOCK-8)/34) if f>GRAB else 0.; op=fo
    for j in range(3):
        setk(f,f'thumb_{j+1}_L',TGR[j]); setk(f,f'thumb_{j+1}_R',slerp(slerp(TPR[j],TTR[j],tk),TOR[j],c_))
'''+lp[lp.index("    setk(f,'bow_riser'"):]
lp=r(lp,"state={}; HK={}","hkL={k:[(0,-a,0) for a in hook[k]] for k in hook}\nTPINCH,_x,_v=thumbTo(A([.104,.020,.028]),.001,{k:hkL[k] for k in hkL}); print('thumb pinch',_x.round(),round(float(_v),2)); TTUCK,_x,_v=thumbTo(A([.060,-.012,.0165]),.001,{k:hkL[k] for k in hkL}); print('thumb tuck',_x.round(),round(float(_v),2)); TOPEN=[TH1(32,30,0),(0,-14,0),(0,-16,0)]; TGR=thumbR(GL['thumb']); TPR,TTR,TOR=[thumbR(x,'R') for x in (TPINCH,TTUCK,TOPEN)]\nstate={}; HK={}")
W='''for i_ in range(4):   # hair has no sharp corners in time: soften the moments it lands on the cloth
    m_=smooth(A([E(*(keys[f][f'braid_{i_+1}'][q] for q in ('rx','ry','rz'))).ravel() for f in FR_ALL]),2.6)
    for f in FR_ALL: Q_=m_[f].reshape(3,3); setk(f,f'braid_{i_+1}',frame_xy(Q_[:,0],Q_[:,1]))
'''+W
W='''def solidT(nm):
    o=next(o for o in objs if o['name']==nm); v=A(o['bakedMesh']['pos']).reshape(-1,3); v=v[abs(v[:,0])<.135] if nm=='Tunic Body' else v; t=[]
    for y in np.linspace(v[:,1].min(),v[:,1].max(),24): q=v[np.argsort(abs(v[:,1]-y))[:60]]; t.append((y,(q[:,0].max()+q[:,0].min())/2,(q[:,2].max()+q[:,2].min())/2,max(1e-4,np.ptp(q[:,0])/2),max(1e-4,np.ptp(q[:,2])/2)))
    return o['bone'],A(t),dict(braid=.036,scarf=.024)
TBL=[solidT('Tunic Body'),solidT('Tunic Hips')]
from scipy.spatial import cKDTree
_to=next(o for o in objs if o['name']=='Tunic Body'); _tj=A(_to['skin']['j']).reshape(-1,4); _tw=A(_to['skin']['w']).reshape(-1,4); _ti=A(_to['bakedMesh']['idx']).reshape(-1,3); _tp=A(_to['bakedMesh']['pos']).reshape(-1,3)
def restW(b): return A(B[b]['rest'])+(restW(B[b]['parent']) if B[b]['parent'] else 0)
_tq=_tp+restW('chest'); _tr0=[restW(b) for b in _to['skin']['bones']]; _keep=(_tp[:,2]<.06)
def tunicAt(f):   # the cloth as it is posed in this frame, so the braid slides over sleeves and back
    c={}; X=[world(f,b,c) for b in _to['skin']['bones']]; M=A([R for _,R in X]); t=A([p-R@r_ for (p,R),r_ in zip(X,_tr0)]); v=np.einsum('vk,vkij,vj->vi',_tw,M[_tj],_tq)+np.einsum('vk,vki->vi',_tw,t[_tj])
    n=np.cross(v[_ti[:,1]]-v[_ti[:,0]],v[_ti[:,2]]-v[_ti[:,0]]); m=np.zeros_like(v)
    for q in range(3): np.add.at(m,_ti[:,q],n)
    return cKDTree(v[_keep]),v[_keep],(m/(np.linalg.norm(m,axis=1)[:,None]+1e-12))[_keep]
CLOTH=[None]
for f in FR_ALL:
    CLOTH[0]=tunicAt(f); verlet(f,'braid',4,.105,'head',[('head',(0,.09,0),.118),('neck',(0,.03,0),.075),('chest',(.10,.10,-.01),.085),('chest',(-.10,.10,-.01),.085)],.5); verlet(f,'scarf',3,.10,'chest',[],.5)
'''+W
i=B.index("    add('Thigh '+s"); j=B.index("    add('Boot Shaft '+s")
B=B[:i]+'''    LG=interp_rows([(.0,.078,.080,0),(-.10,.083,.086,0),(-.22,.071,.075,.002),(-.32,.0575,.062,.003),(-.375,.0535,.0585,.005),(-.41,.0530,.0580,.004),(-.45,.0505,.0530,-.001),(-.50,.0530,.0565,-.006),(-.55,.0535,.0575,-.007),(-.62,.046,.049,-.005)],34)
    skin(add('Thigh '+s,'thigh_'+s,*loft([((0,y,z),(w,0,0),(0,0,d_)) for y,w,d_,z in LG],24),CLO,.92),['thigh_'+s,'shin_'+s],lambda v:blend([(.345,0),(.475,1)],-v[1]))
'''+B[j:]
i=A_.index('# head ---'); A_=A_[:i]
open('build_archer_v3.py','w').write(top+open('leglimb.py').read()+open('hands.py').read()+lp+helpers+A_+a_+open('flesh.py').read()+open('face.py').read()+open('hair.py').read()+open('strands.py').read()+'\nglobals().update({k:v for k,v in _G0.items() if k!="_G0"})\n'+open('tunic.py').read()+'for s,g in (("L",1),("R",-1)):\n'+B+W)
