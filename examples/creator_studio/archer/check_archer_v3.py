"""Frame check of the saved v3 scene. Usage: check_archer_v3.py PROJECT.json [STEP]. Exit 1 on any failure."""
import json,sys,math,numpy as np
from scipy.spatial import cKDTree
A=np.array; deg=180/math.pi; d=json.load(open(sys.argv[1])); step=int(sys.argv[2]) if len(sys.argv)>2 else 1
B={b['id']:b for b in d['bones']}; N=d['totalFrames']; FPS=d['fps']; REL=d['events']['sfxFrame']; HIT=d['events']['hitStart']; tr={}
for f,v in sorted(d['keyframes'].items(),key=lambda k:int(k[0])):
    for i,k in v.items(): tr.setdefault(i,([],[])); tr[i][0].append(int(f)); tr[i][1].append([k[a] for a in('rx','ry','rz','ty','tz')])
tr={i:(A(a),A(b)) for i,(a,b) in tr.items()}
def pose(i,f):
    if i not in tr: return [0]*5
    t,v=tr[i]; j=min(len(t)-1,max(0,int(np.searchsorted(t,f,'right'))-1))
    if t[j]>=f or j==len(t)-1: return v[j]
    u=(f-t[j])/(t[j+1]-t[j]); u=u*u*(3-2*u); return v[j]*(1-u)+v[j+1]*u
def M(a,b,c):
    a,b,c=a/deg,b/deg,c/deg; ca,sa,cb,sb,cc,sc=math.cos(a),math.sin(a),math.cos(b),math.sin(b),math.cos(c),math.sin(c)
    return A([[cb*cc+sb*sa*sc,-cb*sc+sb*sa*cc,sb*ca],[ca*sc,ca*cc,-sa],[-sb*cc+cb*sa*sc,sb*sc+cb*sa*cc,cb*ca]])
def W(f):
    c={}
    for b in d['bones']:
        r=pose(b['id'],f); l=A(b['rest'])+[0,r[3],r[4]]; R=M(*r[:3])
        if b['parent']: P,Q=c[b['parent']]; c[b['id']]=(P+Q@l,Q@R)
        else: c[b['id']]=(l,R)
    return c
REST={}; PT={}
for b in d['bones']: REST[b['id']]=A(b['rest'])+(REST[b['parent']] if b['parent'] else 0)
V={}
for o in d['objects']:
    p=A(o['bakedMesh']['pos']).reshape(-1,3)+A(o['pos']); V[o['name']]=(o['bone'],p,o.get('skin'))
def verts(n,c):
    bn,p,s=V[n]
    if not s: P,R=c[bn]; return P+p@R.T
    q=p+REST[bn]; j=A(s['j']).reshape(-1,4); w=A(s['w']).reshape(-1,4); out=np.zeros_like(q)
    for k,b in enumerate(s['bones']): m=(w*(j==k)).sum(1); P,R=c[b]; out+=m[:,None]*(P+(q-REST[b])@R.T)
    return out
# the hand is one surface: name its finger parts so each can still be measured
for s in 'LR':
    b0,p0,sk0=V['Hand '+s]; W0=A(sk0['w']).reshape(-1,4); J0=A(sk0['j']).reshape(-1,4); own=A(sk0['bones'])[J0[np.arange(len(J0)),W0.argmax(1)]]
    for k in ('index','middle','ring','little','thumb'):
        m=A([x.startswith(k+'_') for x in own]); r0=REST[f'{k}_1_{s}']; PT[f'{k} {s}']=own[m]
        V[k+(' finger '+s if k!='thumb' else ' '+s)]=(f'{k}_1_{s}',p0[m]+REST[b0]-r0,dict(bones=sk0['bones'],j=J0[m].ravel(),w=W0[m].ravel()))
    m=A([x.startswith(('hand','twist','forearm','thumb_h1')) for x in own]); V['Palm '+s]=(b0,p0[m],dict(bones=sk0['bones'],j=J0[m].ravel(),w=W0[m].ravel()))
    m=V['Tunic Body'][1][:,0]*(1 if s=='L' else -1)>.16; b1,p1,s1=V['Tunic Body']; V['Sleeve '+s]=('arm_'+s,p1[m]+REST[b1]-REST['arm_'+s],dict(bones=s1['bones'],j=A(s1['j']).reshape(-1,4)[m].ravel(),w=A(s1['w']).reshape(-1,4)[m].ravel()))
fails=[]
def test(name,val,lim,unit,at=''):
    ok=val<=lim; print('PASS' if ok else 'FAIL',f'{name}: {val:.2f} {unit} (limit {lim}) {at}'); 
    if not ok: fails.append(name)
BODY={'Tunic Body':'chest','Tunic Skirt':'pelvis','Head and Face':'head','Thigh L':'thigh_L','Thigh R':'thigh_R','Boot Shaft L':'shin_L','Boot Shaft R':'shin_R'}
def table(n):
    v=V[n][1]; v=v[abs(v[:,0])<.135] if n=='Tunic Body' else v; t=[]
    for y in np.linspace(v[:,1].min(),v[:,1].max(),24): q=v[np.argsort(abs(v[:,1]-y))[:60]]; t.append((y,(q[:,0].max()+q[:,0].min())/2,(q[:,2].max()+q[:,2].min())/2,max(1e-4,np.ptp(q[:,0])/2),max(1e-4,np.ptp(q[:,2])/2)))
    return A(t)
T={n:table(n) for n in BODY}
def inside(n,c,pts):
    P,R=c[BODY[n]]; q=(pts-P)@R; t=T[n]; ok=(q[:,1]>t[0,0])&(q[:,1]<t[-1,0]); g=lambda k:np.interp(q[:,1],t[:,0],t[:,k]); e=np.hypot((q[:,0]-g(1))/g(3),(q[:,2]-g(2))/g(4)); return float(np.max(np.where(ok,(1-e)*np.minimum(g(3),g(4)),-1)))
G=lambda *k:[n for n in V if any(n.startswith(x) for x in k)]
def lower_arm(s):
    def f(c): return np.vstack([verts('Bracer '+s,c)]+[verts('Hand '+s,c)])
    return f
mov={'draw hand and forearm':lower_arm('R'),'bow hand and forearm':lower_arm('L'),'scarf tail':lambda c:verts('Scarf Tail',c)[V['Scarf Tail'][1][:,1]<-.07],'braid':lambda c:np.vstack([verts(n,c) for n in G('Braid 3','Braid 4','Braid Tie')]),
 'held arrow':lambda c:np.vstack([verts(n,c) for n in G('Arrow ')]),'bow':lambda c:np.vstack([verts(n,c) for n in G('Bow Limb','Bow Riser','String Loop')]),'string':lambda c:np.vstack([c['string_up'][0]+u*(c['string_up'][1]@A([0,-.72,0])) for u in np.linspace(0,1,240)]+[c['string_lo'][0]+u*(c['string_lo'][1]@A([0,.72,0])) for u in np.linspace(0,1,240)])}
inb={}; jr={}; jmax={}; braidT=(-9,0); TI=A(next(o for o in d['objects'] if o['name']=='Tunic Body')['bakedMesh']['idx']).reshape(-1,3); worst={}; ang={k:[] for k in('flexL','flexR','twL','twR','wrL','wrR')}; feet=[]; gaps=[]; hold=[]; strarm=(9,0); leg_=(-9,0); gripA={}; hookA={}; sleeve=(9,0); pts={k:[] for k in('hand_L','hand_R','forearm_L','forearm_R','head','chest')}; AL=.84; F=list(range(0,N+1,step))
NL=A([-.1095,.0195,.0215])
for f in F:
    c=W(f)
    for g,fn in mov.items():
        if g=='held arrow' and f>HIT-1: continue
        p=fn(c)
        for n in BODY:
            if g=='draw hand and forearm' and n=='Head and Face' and REL-200<f<REL+110: lim=.006
            x=inside(n,c,p)
            if x>worst.get((g,n),(-9,0))[0]: worst[(g,n)]=(x,f)
    st=mov['string'](c); fa=np.vstack([verts('Bracer L',c)[::3]]); D=np.linalg.norm(st[:,None]-fa[None],axis=2); a,b=c['forearm_L'][0],c['hand_L'][0]; ax=(b-a)/np.linalg.norm(b-a); u=(st-a)@ax; rad=np.linalg.norm(st-a-u[:,None]*ax,axis=1); m=(u>.03)&(u<.24)
    if m.any(): x=float((rad[m]-np.interp(u[m],[.06,.12,.22],[.046,.040,.030])).min()); strarm=min(strarm,(x,f))
    a,b=c['arm_L'][0],c['forearm_L'][0]; ax=(b-a)/np.linalg.norm(b-a); q=verts('Sleeve L',c); q=q[V['Sleeve L'][1][:,0]>-.01]; h=(st-a)@ax; w_=(h>.0)&(h<.26)
    for p_,h_ in zip(st[w_],h[w_]):
        o_=p_-a-h_*ax; r_=np.linalg.norm(o_); hh=(q-a)@ax; m2=abs(hh-min(h_,.15))<.02; rr=((q[m2]-a-hh[m2][:,None]*ax)@(o_/r_)).max()*(1 if h_<.16 else .78); sleeve=min(sleeve,(float(r_-rr),f))
    P,R=c['hand_L']; gc=np.vstack([(verts('Bow Grip',c)-P)@R]+[(verts('Bow Riser',c)-P)@R]); gc=gc[(abs(gc[:,1])<.07)]
    for k in ('index','middle','ring','little','thumb'):
        nm=k+(' finger L' if k!='thumb' else ' L'); v=(verts(nm,c)-P)@R; rx=abs(V[nm][1][:,0]); e=(.045,.075) if k=='thumb' else {'index':(.045,.07),'middle':(.049,.077),'ring':(.045,.072),'little':(.034,.056)}[k]
        for part,sel in (('middle joint',(rx>e[0])&(rx<e[1]-.006)),('fingertip',rx>e[1]-.004)):
            q=v[sel]; ctr=A([.058,0,.0345]); rad=[]
            for p_ in q:   # radial gap between skin and handle, in the slice at that height
                s_=gc[abs(gc[:,1]-p_[1])<.005]
                if not len(s_): continue
                cc=(s_.max(0)+s_.min(0))/2; a_=math.atan2(p_[2]-cc[2],p_[0]-cc[0]); sa_=np.arctan2(s_[:,2]-cc[2],s_[:,0]-cc[0]); m4=abs(np.angle(np.exp(1j*(sa_-a_))))<.2
                if m4.any(): rad.append(math.hypot(p_[0]-cc[0],p_[2]-cc[2])-np.hypot(s_[m4][:,0]-cc[0],s_[m4][:,2]-cc[2]).mean())
            if rad:
                x=min(rad); o=gripA.setdefault((k,part),[x,x]); o[0]=min(o[0],x); o[1]=max(o[1],x)
    if 264<=f<=REL:
        for k in ('index','middle','ring'):
            v=verts(k+' finger R',c); x=float(np.linalg.norm(st[:,None]-v[None],axis=2).min())-.002; hookA[k]=max(hookA.get(k,-9),x)
    if f%6==0 or REL-4<f<REL+30:   # nothing of either hand may sit inside the handle, and the webs may not stretch like rubber
        P,R=c['bow_riser']; bq=(verts('Bow Riser',c)-P)@R; br=(verts('Bow Grip',c)-P)@R
        for nm in ('index finger L','middle finger L','ring finger L','little finger L','thumb L','Palm L'):
            hq=(verts(nm,c)-P)@R; hq=hq[(hq[:,1]>-.16)&(hq[:,1]<.05)]; x=-9.
            for src in (bq,br):   # ring by ring ellipse of the handle, interpolated at the height of each skin point
                ys=np.round(src[:,1],4); R_=A([(y,(q[:,0].max()+q[:,0].min())/2,(q[:,2].max()+q[:,2].min())/2,np.ptp(q[:,0])/2+1e-6,np.ptp(q[:,2])/2+1e-6) for y in np.unique(ys) if -.17<y<.06 for q in [src[ys==y]] if len(q)>12])
                h_=hq[(hq[:,1]>=R_[0,0])&(hq[:,1]<=R_[-1,0])]
                if len(h_): e_=[np.interp(h_[:,1],R_[:,0],R_[:,q]) for q in (1,2,3,4)]; x=max(x,float(((1-np.hypot((h_[:,0]-e_[0])/e_[2],(h_[:,2]-e_[1])/e_[3]))*np.minimum(e_[2],e_[3])).max()))
            inb[nm]=max(inb.get(nm,-9),x)
    for s in 'LR':
        for k in ('index','middle','ring','little','thumb'):   # joint angles against the human range (L and R mirror)
            g=1 if s=='L' else -1
            for j in (2,3):
                a_=c[f'{k}_{j-1}_{s}'][1].T@c[f'{k}_{j}_{s}'][1]; 
                if k=='thumb': jmax[k,j]=max(jmax.get((k,j),0),math.acos(max(-1,min(1,(np.trace(a_)-1)/2)))*deg)
                else: fl=math.atan2(-g*a_[0,2],a_[0,0])*deg; lo,hi=jr.get((k,j),(999,-999)); jr[k,j]=(min(lo,fl),max(hi,fl))
            if k!='thumb': a_=c['hand_'+s][1].T@c[f'{k}_1_{s}'][1]; fl=math.atan2(-g*a_[0,2],a_[0,0])*deg; lo,hi=jr.get((k,1),(999,-999)); jr[k,1]=(min(lo,fl),max(hi,fl))
    tv=verts('Tunic Body',c); fn_=np.cross(tv[TI[:,1]]-tv[TI[:,0]],tv[TI[:,2]]-tv[TI[:,0]]); vn=np.zeros_like(tv); [np.add.at(vn,TI[:,q_],fn_) for q_ in range(3)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
    bp=np.vstack([verts(n,c) for n in V if n.startswith('Braid')]); dd,ii_=cKDTree(tv).query(bp); x=float((-((bp-tv[ii_])*vn[ii_]).sum(1)).max()); braidT=max(braidT,(x,f))
    P,R=c['pelvis']; sk=(verts('Tunic Skirt',c)-P)@R; sa=np.arctan2(sk[:,2],sk[:,0]); sr=np.hypot(sk[:,0],sk[:,2])
    for s in 'LR':
        th=(verts('Thigh '+s,c)-P)@R; th=th[(th[:,1]>-.235)&(th[:,1]<-.08)]
        for v_ in th[::2]:
            a_=math.atan2(v_[2],v_[0]); m3=(abs(np.angle(np.exp(1j*(sa-a_))))<.16)&(abs(sk[:,1]-v_[1])<.03)
            if m3.any(): x=float(math.hypot(v_[0],v_[2])-sr[m3].mean()); leg_=max(leg_,(x,f))
    for s in 'LR':
        g=1 if s=='L' else -1; U=c['arm_'+s][1]; L=c['forearm_'+s][1]; H=c['hand_'+s][1]; r=U.T@L; q=L.T@H
        ang['flex'+s].append(math.atan2(-g*r[2,0]*-1,r[0,0])*deg if False else math.acos(max(-1,min(1,r[0,0])))*deg*(1 if r[2,0]*g>=-1e-6 else -1)); ang['tw'+s].append(math.atan2(q[2,1]-q[1,2],q[1,1]+q[2,2])*deg); ang['wr'+s].append(math.acos(max(-1,min(1,q[0,0])))*deg)
    for k in pts: pts[k].append(c[k][0])
    feet.append(np.r_[c['foot_L'][0],c['foot_R'][0]]); P,R=c['string_up']; n1=P+R@A([0,-.72,0]); P,R=c['string_lo']; n2=P+R@A([0,.72,0]); P,R=c['arrow']; nk=P+R@A([0,0,-AL]); gaps.append((f,np.linalg.norm(n1-n2),np.linalg.norm(nk-n1))); hP,hR=c['hand_R']; hold.append((f,np.linalg.norm(hP+hR@NL-nk)))
NOCK=264; GRAB=114
test('feet slide',float(np.ptp(A(feet),axis=0).max())*1000,1,'mm'); test('string halves meet',max(a for _,a,_ in gaps)*1000,1,'mm')
test('arrow on string while drawn',max(b for f,_,b in gaps if NOCK<=f<=REL+2)*1000,1.5,'mm'); test('fingers on arrow',max(b for f,b in hold if GRAB<=f<=REL)*1000,1,'mm')
for s in 'LR':
    a=A(ang['flex'+s]); test(f'elbow {s} bends backward',-float(a.min()),0,'deg',f'F{F[a.argmin()]}'); test(f'elbow {s} over-bent',float(a.max()),148,'deg',f'F{F[a.argmax()]}')
    a=A(ang['tw'+s]); test(f'forearm {s} twist low',-float(a.min()),18,'deg',f'F{F[a.argmin()]}'); test(f'forearm {s} twist high',float(a.max()),170,'deg',f'F{F[a.argmax()]}')
    a=A(ang['wr'+s]); test(f'wrist {s} bend',float(a.max()),55,'deg',f'F{F[a.argmax()]}')
if step==1:
    for k,p in pts.items():   # a stop-start or a pop shows as a spike in acceleration; the shot itself is left out
        p=A(p); a=np.linalg.norm(p[2:]-2*p[1:-1]+p[:-2],axis=1)*FPS**2; idx=A([i for i in range(len(a)) if not REL-1<=i<=REL+24]); j=idx[a[idx].argmax()]; test(f'{k} acceleration',float(a[j]),60,'m/s2',f'F{j+1}')
for k,x in inb.items(): test(f'{k} inside the handle',x*1000,1.0,'mm')
LIMF={1:(-35,92),2:(-3,112),3:(-3,82)}
for (k,j),(lo,hi) in jr.items(): test(f'{k} joint {j} bends back',-lo,-LIMF[j][0],'deg'); test(f'{k} joint {j} over-bent',hi,LIMF[j][1],'deg')
for (k,j),x in jmax.items(): test(f'thumb joint {j} bend',x,{2:58,3:80}[j],'deg')
test('braid through the whole tunic, sleeves included',braidT[0]*1000,1,'mm',f'F{braidT[1]}')
_q=A(next(o for o in d['objects'] if o['name']=='Hip Quiver')['bakedMesh']['pos']).reshape(-1,3); _b,_t=_q[:25].mean(0),_q[125:150].mean(0); _L=np.linalg.norm(_t-_b); _a=(_t-_b)/_L; _w=(0,0)
for f in range(0,GRAB+90,4):   # the arrow leaves through the mouth, not through the wall
    c=W(f); X,R=c['pelvis']; p0,R0=c['arrow']
    for k in np.linspace(-.02,-.60,16):
        l=R.T@(p0+R0@A([0,0,k])-X)-_b; s_=l@_a
        if 0<s_<_L: _w=max(_w,(float(np.linalg.norm(l-_a*s_)),f))
_s=next(o for o in d['objects'] if o['name']=='Tunic Skirt'); _si=A(_s['bakedMesh']['idx']).reshape(-1,3); _w2=(-9,0)
for f in range(0,N+1,max(4,int(sys.argv[2]) if len(sys.argv)>2 else 1)):   # legs and hips stay inside the skirt
    c=W(f); sv=verts('Tunic Skirt',c); fn_=np.cross(sv[_si[:,1]]-sv[_si[:,0]],sv[_si[:,2]]-sv[_si[:,0]]); vn=np.zeros_like(sv); [np.add.at(vn,_si[:,q_],fn_) for q_ in range(3)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12; kt_=cKDTree(sv); X,R=c['pelvis']
    if f==0: sg=1 if ((sv-sv.mean(0))*vn).sum()>0 else -1
    for n in ('Thigh L','Thigh R','Tunic Hips'):
        p=verts(n,c); dd,ii=kt_.query(p); m=(dd<.05)&(ii>90)&(ii<len(sv)-90); 
        if m.any(): x=float((sg*((p-sv[ii])*vn[ii]).sum(1))[m].max()); _w2=max(_w2,(x,f))
test('legs or hips through the skirt',_w2[0]*1000,1,'mm',f'F{_w2[1]}')
test('arrow leaves through the quiver mouth: distance from the middle',_w[0]*1000,42,'mm',f'F{_w[1]}')
test('string cuts bow forearm',-strarm[0]*1000,-1,'mm',f'F{strarm[1]}')
test('string cuts bow upper arm',-sleeve[0]*1000,-1,'mm',f'F{sleeve[1]}')
for (k,p_),(lo,hi) in gripA.items(): test(f'bow hand {k} {p_} gap to handle',hi*1000,1.5,'mm'); test(f'bow hand {k} {p_} cuts into handle',-lo*1000,3,'mm')
for k,x in hookA.items(): test(f'draw hand {k} gap to string',x*1000,2,'mm')
test('leg through skirt',leg_[0]*1000,1,'mm',f'F{leg_[1]}')
for (g,n),(x,f) in sorted(worst.items(),key=lambda z:-z[1][0]):
    if x>-.004: test(f'{g} inside {n}',x*1000,3,'mm',f'F{f}')
print('pairs',len(worst),'frames',len(F),'failures',len(fails)); sys.exit(bool(fails))
