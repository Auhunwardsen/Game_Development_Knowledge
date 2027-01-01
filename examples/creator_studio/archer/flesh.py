# ------------------------------------------------------------------ flesh: one closed skin grown over bone, muscle and web, then tied to the bones
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def cone(p,a,b,ra,rb,sq=None):
    """Rounded cone from a to b. sq=(axis,scale) flattens it."""
    a,b=A(a,float),A(b,float); d=b-a; q=p-a
    if sq is not None: n=A(sq[0],float); h=q@n; q=q+np.outer(h*(1/sq[1]-1),n); d=d+n*(d@n)*(1/sq[1]-1)
    t=np.clip(q@d/max(1e-12,d@d),0,1); return np.linalg.norm(q-t[:,None]*d,axis=1)-(ra*(1-t)+rb*t)
def grow(fn,lo,hi,h):
    """Surface nets: a smooth closed mesh of fn=0."""
    lo=A(lo,float); n=(np.ceil((A(hi)-lo)/h)).astype(int)+1; ax=[lo[i]+h*np.arange(n[i]) for i in range(3)]; G_=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3)
    F=np.concatenate([fn(G_[i:i+60000]) for i in range(0,len(G_),60000)]).reshape(n); S_=F<0; c=n-1
    cor=[(i,j,k) for i in (0,1) for j in (0,1) for k in (0,1)]; sl=lambda M,o:M[o[0]:o[0]+c[0],o[1]:o[1]+c[1],o[2]:o[2]+c[2]]
    cnt=sum(sl(S_,o).astype(int) for o in cor); act=(cnt>0)&(cnt<8); acc=np.zeros(tuple(c)+(3,)); num=np.zeros(tuple(c))
    for i,a in enumerate(cor):
        for b in cor[i+1:]:
            if sum(abs(x-y) for x,y in zip(a,b))!=1: continue
            fa,fb=sl(F,a),sl(F,b); x=(fa<0)!=(fb<0); t=np.where(x,fa/np.where(x,fa-fb,1),0); acc+=x[...,None]*(A(a)+t[...,None]*(A(b)-A(a))); num+=x
    ii=np.full(tuple(c),-1); ii[act]=np.arange(act.sum()); P=lo+h*(np.argwhere(act)+acc[act]/num[act][:,None]); T_=[]
    for d in range(3):
        u,v=(d+1)%3,(d+2)%3; a=[slice(1,c[0]),slice(1,c[1]),slice(1,c[2])]; a[d]=slice(0,c[d]); b=list(a); b[d]=slice(1,c[d]+1); s0,s1=S_[tuple(a)],S_[tuple(b)]
        for fl,m in ((0,s0&~s1),(1,~s0&s1)):
            e=np.argwhere(m); e[:,u]+=1; e[:,v]+=1; o=lambda x,y:ii[tuple((e-np.eye(3,dtype=int)[u]*x-np.eye(3,dtype=int)[v]*y).T)]; q=(o(1,1),o(0,1),o(0,0),o(1,0)); q=q[::-1] if fl else q; T_+=[np.stack([q[0],q[1],q[2]],1),np.stack([q[0],q[2],q[3]],1)]
    T_=np.vstack(T_)
    for _ in range(3):   # settle on the surface
        g=np.stack([(fn(P+e*1e-4)-fn(P-e*1e-4))/2e-4 for e in np.eye(3)],1); P=P-(fn(P)/np.maximum(.3,(g*g).sum(1)))[:,None]*g
    return P,T_
def nbr(T_,n):
    from scipy.sparse import coo_matrix
    e=np.vstack([T_[:,[0,1]],T_[:,[1,2]],T_[:,[2,0]]]); e=np.vstack([e,e[:,::-1]]); M=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); M.data[:]=1; from scipy.sparse import diags
    return diags(1/np.maximum(1,np.asarray(M.sum(1)).ravel()))@M
def four(W_):
    o=np.argsort(-W_,1)[:,:4]; w=np.take_along_axis(W_,o,1); return o,w/w.sum(1,keepdims=True)
def fk(bl,par,rest,rot):
    """Bone frames for a small rig: par index (-1 = fixed), rest offset, local rotation."""
    X=[]
    for b in bl:
        R=rot.get(b,np.eye(3)); r=A(rest[b],float)
        if par[b] is None: X.append((r,R))
        else: P,Q=X[bl.index(par[b])]; X.append((P+Q@r,Q@R))
    return X
def lbs(o,w,X,X0):
    Rs=A([R@R0.T for (_,R),(_,R0) in zip(X,X0)]); ts=A([p-R@R0.T@p0 for (p,R),(p0,R0) in zip(X,X0)]); return np.einsum('vk,vkij->vij',w,Rs[o]),np.einsum('vk,vki->vi',w,ts[o])
def sculptSkin(name,bn,P,T_,bl,W_,X,X0,col,uv,org,mirror=False,after=None,**k):
    """P was sculpted with the joints at X. Take it back to the rest pose X0 so the skin moves with the bones."""
    o,w=four(W_); M,t=lbs(o,w,X,X0); Q=np.linalg.solve(M,(P-t)[...,None])[...,0]
    if after is not None: Q=after(Q,o,w)
    Q=Q-org
    if mirror: Q=Q*A([-1,1,1]); T_=T_[:,::-1]
    m=add(name,bn,Q,uv,T_,col,**k); m['skin']=dict(bones=bl,j=[int(x) for x in o.ravel()],w=[round(float(x),4) for x in w.ravel()]); return m
HX={}   # hand rig in the left hand frame
HB=['forearm','twist3','hand']; par={'forearm':None,'twist3':None,'hand':None}; rst=dict(forearm=[-FA,0,0],twist3=[-FA+.215,0,0],hand=[0,0,0])
for k in list(FY)+['thumb']:
    for j in (1,2,3):
        b=f'{k}_{j}'; pa='hand' if j==1 else f'{k}_{j-1}'; r=B[b+'_L']['rest']
        for n_ in (f'{k}_h{j}',b): HB.append(n_); par[n_]=pa; rst[n_]=r
def handX(ang):
    rot={}
    for k,a in ang.items():
        Rs_=thumbR(a) if k=='thumb' else [E(*x) for x in a]
        for j in (1,2,3): R=Rs_[j-1]; rot[f'{k}_{j}']=R; rot[f'{k}_h{j}']=slerp(np.eye(3),R,.5)
    return fk(HB,par,rst,rot)
SCULPT=dict(index=[(0,-4,8),(0,-4,0),(0,-3,0)],middle=[(0,-4,1.5),(0,-4,0),(0,-3,0)],ring=[(0,-5,-5.5),(0,-4,0),(0,-3,0)],little=[(0,-5,-13),(0,-4,0),(0,-3,0)],thumb=[TH1(34,38,4),(0,-12,0),(0,-10,0)])
X0=handX({}); XS=handX(SCULPT); TL=.0245
def chainS(k): q=[XS[HB.index(f'{k}_{j}')] for j in (1,2,3)]; q=[(p_,R_@D0) for p_,R_ in q] if k=='thumb' else q; L_=FL[k][2] if k in FL else TL; return [q[0][0],q[1][0],q[2][0],q[2][0]+q[2][1]@A([L_,0,0])],[x[1] for x in q]
CS={k:chainS(k) for k in list(FY)+['thumb']}
def fingerF(k,p):
    Q,R=CS[k]; r=radii(k); d=None
    for j in range(3):
        b=Q[j+1]-(unit(Q[3]-Q[2])*r[3]*.95 if j==2 else 0); rb=r[j+1] if j<2 else r[3]*.97
        c=cone(p,Q[j],b,r[j]*(.97 if j else 1),rb); z=R[j][:,2]; L_=np.linalg.norm(Q[j+1]-Q[j]); m=Q[j]+(Q[j+1]-Q[j])*(.48 if j<2 else .56)
        c=smin(c,np.linalg.norm((p-(m+z*r[j]*.20))@np.column_stack([R[j][:,0]*.62,R[j][:,1],z]),axis=1)-r[j]*.80,.004)   # soft pad of each phalanx
        d=c if d is None else smin(d,c,.0006)
        if j: kn=np.linalg.norm(p-(Q[j]-(R[j][:,2]+R[j-1][:,2])*r[j]*.16),axis=1)-r[j]*.77; d=smin(d,kn,.0010)     # bone heads make the knuckle
    return d
MC={k:A([.013,FY[k]*.50+.001,-.001+(.0015 if k in('index','middle') else 0)]) for k in FY}
def palmF(p):
    d=None; un=lambda d,c,k:c if d is None else smin(d,c,k)
    for k in FY: q=CS[k][0][0]; d=un(d,cone(p,MC[k],q+A([-.002,0,.0008]),.0096,FR[k]*.82),.0155)
    ks=list(FY)
    for a,b in zip(ks,ks[1:]):   # flesh between the knuckles and the finger webs, about 40 % up the first phalanx
        qa,qb=CS[a][0],CS[b][0]; f_=.36; A1,B1=qa[0]+(qa[1]-qa[0])*f_,qb[0]+(qb[1]-qb[0])*f_; d=un(d,cone(p,(qa[0]+qb[0])/2+A([-.006,0,.001]),(A1+B1)/2+A([0,0,.0012]),.0088,.0052),.009)
    d=smin(d,cone(p,[.060,.024,.0075],[.060,-.027,.0070],.0098,.0092),.010)              # pad under the knuckles
    d=smin(d,cone(p,[.014,-.0165,.0050],[.056,-.0300,.0050],.0108,.0102),.011)             # little finger side of the palm
    Q=CS['thumb'][0]; d=smin(d,cone(p,[.016,.010,.0060],Q[0]+(Q[1]-Q[0])*.62+A([0,-.002,.001]),.0110,.0118),.012)   # thumb muscles
    d=smin(d,cone(p,Q[0],Q[1],.0105,.0094),.008)
    I0,I1=MC['index'],CS['index'][0][0]
    for u,v,r in ((.25,.30,.0095),(.50,.50,.0085),(.72,.68,.0068),(.90,.82,.0050)): d=smin(d,cone(p,Q[0]+(Q[1]-Q[0])*u,I0+(I1-I0)*v,r,r),.010)   # web between thumb and index
    wr=np.sqrt((p[:,1]/np.interp(p[:,0],[-.10,-.06,-.03,-.005,.02],[.0290,.0268,.0255,.0262,.0290]))**2+((p[:,2])/np.interp(p[:,0],[-.10,-.06,-.03,-.005,.02],[.0225,.0196,.0178,.0168,.0150]))**2); d=smin(d,-smin(-(wr-1)*.019,-(p[:,0]-.016),.034),.017)
    d=smin(d,np.linalg.norm(p-A([-.012,-.017,-.0106]),axis=1)-.0044,.010)                  # wrist bone
    for k in FY: q=CS[k][0][0]; d=smin(d,np.linalg.norm(p-q-A([-.002,0,-FR[k]*.20]),axis=1)-FR[k]*.70,.005)      # knuckles: bone close under the skin, only just visible on an open hand
    d=-smin(-d,np.linalg.norm((p-A([.036,-.004,.0300]))*A([.62,1,1]),axis=1)-.0125,.010) # hollow of the palm
    return d
def handF(p):
    b=palmF(p); d=None
    for k in FY: c=smin(b,fingerF(k,p),.0050); d=c if d is None else np.minimum(d,c)
    d=np.minimum(d,smin(b,fingerF('thumb',p),.008)); return np.maximum(d,-.088-p[:,0])
HP,HT=grow(handF,(-.0905,-.075,-.045),(.190,.105,.100),.0021); print('hand',len(HP),'verts',len(HT),'tris')
HN=nbr(HT,len(HP))
def along(k,p):
    """Distance along a bent finger from its first joint, and distance from its bone line."""
    Q,_=CS[k]; best=None; s0=0
    for j in range(3):
        d=Q[j+1]-Q[j]; L_=np.linalg.norm(d); t=(p-Q[j])@d/L_; tc=np.clip(t,-9 if j==0 else 0,9 if j==2 else L_); D=np.linalg.norm(p-Q[j]-np.outer(tc,d/L_),axis=1); cur=(D,s0+tc)
        best=cur if best is None else (np.where(D<best[0],D,best[0]),np.where(D<best[0],cur[1],best[1])); s0+=L_
    return best[1],best[0]
SM=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1))
def handW(p):
    W_=np.zeros((len(p),len(HB))); ix=HB.index; al={k:along(k,p) for k in CS}; free_=np.ones(len(p)); ss=A([np.exp(-np.maximum(0,al[k][1]-.003)/.0032) for k in FY]); ss=ss/ss.sum(0)
    def chainW(k,sh,t0,t1):
        x=al[k][0]; L1=np.linalg.norm(CS[k][0][1]-CS[k][0][0]); L2=L1+np.linalg.norm(CS[k][0][2]-CS[k][0][1]); w=radii(k)[1]*.85
        g=[SM((x-t0)/(t1-t0)) ,SM((x-t1)/(t1-t0)),SM((x-L1+w)/w),SM((x-L1)/w),SM((x-L2+w*.9)/w/.9),SM((x-L2)/w/.9)]; nm=[f'{k}_h1',f'{k}_1',f'{k}_h2',f'{k}_2',f'{k}_h3',f'{k}_3']
        for i,n_ in enumerate(nm): W_[:,ix(n_)]+=sh*(g[i]-(g[i+1] if i<5 else 0))
        return sh*(1-g[0])
    th=SM(1-(al['thumb'][1]-.0125)/.020); oth=np.min([al[k][1] for k in FY],0); th=th*SM((oth-al['thumb'][1]+.010)/.016); th=np.where((al['thumb'][0]>.040)&(al['thumb'][1]<oth),1,th); rest_=chainW('thumb',th,-.014,.006)
    for i,k in enumerate(FY): rest_=rest_+chainW(k,ss[i]*(1-th),-.013,.001)
    arm_=SM((-.030-p[:,0])/.030); W_[:,ix('hand')]+=rest_*(1-arm_); W_[:,ix('twist3')]+=rest_*arm_
    for _ in range(7): W_=.5*W_+.5*(HN@W_)
    return W_
HW=handW(HP); HUV=np.column_stack([HP[:,1]*6,HP[:,0]*6])
def bowSkinContact(Q,o,w):
    """The handle never leaves this hand, so press the flesh flat against it where they meet and let it bulge beside the contact."""
    M,t=lbs(o,w,handX(GL),X0); p=np.einsum('vij,vj->vi',M,Q)+t; q=(p-OFFH)@HG.T; y=q[:,1]; S_=A([bowsec(v) for v in y]); gr=np.where((y>-.1335)&(y<-.0315),.0016,0)+.0002; a,b=S_[:,2]+gr,S_[:,3]+gr; dx,dz=q[:,0]-S_[:,0],q[:,2]-S_[:,1]; e=np.hypot(dx/a,dz/b); dep=np.where(abs(y)<.2,np.maximum(0,(1-e)*np.minimum(a,b)),0)
    disp=np.zeros_like(q)
    for _ in range(30):
        m=e<1
        # leave by the side each patch of skin came from: follow the outward normal of the ellipse
        n_=np.column_stack([dx/a**2,0*dx,dz/b**2]); n_/=np.linalg.norm(n_,axis=1)[:,None]+1e-9; st=np.where(m,(1-e)*np.minimum(a,b)+1e-5,0)[:,None]*n_; disp=disp+st; disp=np.where(m[:,None],disp,.55*disp+.45*(HN@disp)); q2=q+disp; dx,dz=q2[:,0]-S_[:,0],q2[:,2]-S_[:,1]; e=np.hypot(dx/a,dz/b)
    m=e<1; k_s=np.where(m,1/np.maximum(e,.05),1); q2=q+disp; q2[:,0]=S_[:,0]+dx*k_s; q2[:,2]=S_[:,1]+dz*k_s
    print('flesh pressed by the handle: deepest mm',round(float(dep.max()*1000),1),'points',int((dep>0).sum()),'by part',{n_:round(float(dep[(HW.argmax(1)==i)].max()*1000),1) for i,n_ in enumerate(HB) if (HW.argmax(1)==i).any() and dep[(HW.argmax(1)==i)].max()>.0005})
    return np.linalg.solve(M,(q2@HG+OFFH-t)[...,None])[...,0]
for s in 'LR':
    m=sculptSkin('Hand '+s,'hand_'+s,HP,HT,[b+'_'+s for b in HB],HW,XS,X0,SK,HUV,A([0,0,0.]),s=='R',bowSkinContact if s=='L' else None,rough=.8); g=1 if s=='L' else -1
    for k in CS:
        r=radii(k)[3]; L_=FL[k][2] if k in FL else TL
        nT=(MX@D0@MX if s=='R' else D0) if k=='thumb' else np.eye(3); NP_,NU_,NI_=loft([((g*(L_*.60+dx),0,-r*.87-.0006*(1-abs(dx)/.006)),(0,r*.62*w_,0),(0,0,r*.22*w_)) for dx,w_ in ((-.0062,.3),(-.0045,.85),(0,1),(.0045,.92),(.0066,.35))],12); add(f'{k} nail {s}',f'{k}_3_{s}',A(NP_)@nT.T,NU_,NI_,'#eebfa4',.45)
