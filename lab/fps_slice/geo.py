"""Hard-surface parts as plain arrays, in glTF axes: X to the model's left, Y up, Z forward, meters. Bevel corners belong to the flat faces next to them, so big faces stay flat in shading. All detail levels of a part use the same texture charts."""
import numpy as np
class Part:
 def __init__(s):s.v=[];s.n=[];s.uv=[];s.c=[];s.f=[];s.charts=[];s.k=0
 def chart(s,w,h,kind='flat',edge=0.):s.charts.append((float(w),float(h),kind,edge));return len(s.charts)-1
 def add(s,v,n,uv,c,f):
  v,n=np.asarray(v,float).reshape(-1,3),np.asarray(n,float).reshape(-1,3);n=n/np.linalg.norm(n,axis=1,keepdims=True);f=np.asarray(f,int).reshape(-1,3).copy();g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);a=np.linalg.norm(g,axis=1);bad=(g*n[f].sum(1)).sum(1)<0;f[bad]=f[bad][:,::-1];f=f[a>1e-12]
  s.v.append(v);s.n.append(n);s.uv.append(np.asarray(uv,float).reshape(-1,2));s.c.append(np.full(len(v),c));s.f.append(f+s.k);s.k+=len(v)
 def done(s,R=None,t=(0,0,0)):
  z=np.zeros((0,3));v,n=(np.concatenate(x) if x else z for x in (s.v,s.n));R=np.eye(3) if R is None else np.asarray(R,float);f=np.concatenate(s.f) if s.f else z.astype(int)
  if np.linalg.det(R)<0:f=f[:,::-1]
  return dict(v=v@R.T+np.asarray(t,float),n=n@R.T,uv=np.concatenate(s.uv) if s.uv else np.zeros((0,2)),c=np.concatenate(s.c).astype(int) if s.c else np.zeros(0,int),f=f,charts=s.charts)
def ears(P):
 """Triangles of a simple polygon given counter-clockwise."""
 I=list(range(len(P)));T=[];X=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);guard=0
 while len(I)>3 and guard<9999:
  guard+=1;best=None
  for k in range(len(I)):
   a,b,c=I[k-1],I[k],I[(k+1)%len(I)];q=X(P[a],P[b],P[c])
   if q<=1e-14:continue
   if any(X(P[a],P[b],P[p])>=-1e-14 and X(P[b],P[c],P[p])>=-1e-14 and X(P[c],P[a],P[p])>=-1e-14 for p in I if p not in(a,b,c)):continue
   L=max(np.linalg.norm(np.subtract(P[a],P[b])),np.linalg.norm(np.subtract(P[b],P[c])),np.linalg.norm(np.subtract(P[c],P[a])));s=q/L/L
   if best is None or s>best[0]:best=(s,k,(a,b,c))
  if best is None:break
  T.append(best[2]);I.pop(best[1])
 return T+[tuple(I)] if len(I)==3 else T
def prism(poly,w,b=.001,c=None,lod=0,smooth=()):
 """A profile in (z,y), extruded w along X. b: bevel at the two ends; c: cut of the profile corners."""
 P=np.asarray(poly,float);A=(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1)).sum()
 if A<0:P=P[::-1]
 c=b if c is None else c;n=len(P);E=np.roll(P,-1,0)-P;L=np.linalg.norm(E,axis=1);D=E/L[:,None];N=np.c_[D[:,1],-D[:,0]];S=np.r_[0,np.cumsum(L)];cut=np.minimum(c,.3*np.minimum(L,np.roll(L,1)));lo,hi=P.min(0),P.max(0);s=Part();ch=np.array([np.linalg.norm(D[e]*cut[e]+D[e-1]*cut[e]) for e in range(n)]);sb=b*2**.5;us=np.zeros(n);[us.__setitem__(e,us[e-1]+L[e-1]-cut[e-1]-cut[e]+ch[e]) for e in range(1,n)];full=us[-1]+L[-1]-cut[-1]-cut[0]+ch[0];side=s.chart(full+ch[0]/2,w-2*b+2*sb,'side',sb);caps=[s.chart(*(hi-lo),'cap') for _ in (0,1)]
 if lod>1:b0=c0=0.
 else:b0,c0=b,1.
 k=cut*c0;Q=[];M=[];u=[];mid=ch[0]/2
 for e in range(n):Q+=[P[e]+D[e]*k[e],P[e]+D[e]*(L[e]-k[(e+1)%n])];M+=[N[e]]*2;u+=[mid+us[e]-(0 if c0 else ch[e]/2),mid+us[e]+L[e]-cut[e]-cut[(e+1)%n]+(0 if c0 else ch[(e+1)%n]/2)]
 Q=np.array(Q);M=np.array(M);u=np.array(u);H=w/2-b0;m=2*n
 # around the profile; the first point again closes the seam
 Qc=np.r_[Q,Q[:1]];Mc=np.r_[M,M[:1]];uc=np.r_[u,u[:1]+full];ring=lambda x,q,nn,v:(np.c_[np.full(len(q),x),q[:,1],q[:,0]],nn,np.c_[uc[:len(q)],np.full(len(q),v)])
 N3=np.c_[np.zeros(len(Mc)),Mc[:,1],Mc[:,0]];v0,v1=(sb,sb+w-2*b) if b0 else (0,w-2*b+2*sb);a=ring(-H,Qc,N3,v0);d=ring(H,Qc,N3,v1);F=[]
 for i in range(len(Qc)-1):
  if i%2==0 and i<m or (i%2==1 and b0):F+=[(i,i+1,i+1+len(Qc)),(i,i+1+len(Qc),i+len(Qc))]
 s.add(np.r_[a[0],d[0]],np.r_[a[1],d[1]],np.r_[a[2],d[2]],side,F)
 In=Q-M*b0
 for e in range(n): # a bevel wider than the corner cut would cross itself: meet at the inner corner instead
  j=(e+1)%n;x=N[e]@N[j];t=N[e][0]*N[j][1]-N[e][1]*N[j][0]
  if t>0 and b0*np.sqrt(max(0,1-x)/max(1e-9,1+x))>=k[j]*(1-1e-9):In[2*e+1]=In[2*j]=P[j]-b0*(N[e]+N[j])/(1+x)
 Ic=np.r_[In,In[:1]];Cap=np.array([p for i,p in enumerate(In) if np.linalg.norm(p-In[i-1])>1e-7])
 for x,g,cap in ((-1,sb,caps[0]),(1,sb+w-2*b,caps[1])):
  nx=np.tile([x,0,0],(len(Ic),1)).astype(float)
  if b0:
   o=ring(x*w/2,Ic,nx,g+x*sb);i_=ring(x*H,Qc,N3,g);F=[t for i in range(m) for t in ((i,i+1,i+1+len(Qc)),(i,i+1+len(Qc),i+len(Qc)))];s.add(np.r_[i_[0],o[0]],np.r_[i_[1],o[1]],np.r_[i_[2],o[2]],side,F)
  pts=Cap if b0 else P;s.add(np.c_[np.full(len(pts),x*w/2),pts[:,1],pts[:,0]],np.tile([x,0,0],(len(pts),1)),pts-lo,cap,ears(pts))
 return s
def box(size,b=.001,lod=0):x,y,z=size;return prism([(-z/2,-y/2),(z/2,-y/2),(z/2,y/2),(-z/2,y/2)],x,min(b,.24*min(size)),lod=lod)
def lathe(prof,sides,short=.003,lod=0,arc=40,one=False):
 """A profile of (z,r) turned around Z. Corners sharper than `arc` degrees stay hard."""
 P=np.asarray(prof,float);E=np.diff(P,axis=0);L=np.linalg.norm(E,axis=1);keep=L>1e-9;D=E/np.maximum(L,1e-12)[:,None];N=np.c_[-D[:,1],D[:,0]];s=Part();G=[] # N as (z,r); profile runs so that the outside is on its left when z rises
 for i in range(len(E)):
  flat=abs(E[i,1])>abs(E[i,0])*1.2 and L[i]>short;R=max(P[i,1],P[i+1,1]);j=G[-1] if G else None
  if one and j:j['i'].append(i);j['last']=L[i]
  elif j and not flat and not j['flat'] and min(R,j['R'])/max(R,j['R'])>.9 and (L[i]<=short or j['last']<=short or D[i]@D[i-1]>np.cos(np.radians(arc))):j['i'].append(i);j['R']=max(j['R'],R);j['last']=L[i]
  else:G.append(dict(i=[i],flat=flat and not one,R=P[:,1].max() if one else R,last=L[i]))
 a=np.arange(sides+1)*2*np.pi/sides;C,Sn=np.cos(a),np.sin(a);cosarc=np.cos(np.radians(arc))
 def nor(i,end):
  j=i+1 if end else i-1;closed=np.allclose(P[0],P[-1]);j=j%len(E) if closed else j
  return N[i]+N[j] if 0<=j<len(E) and D[i]@D[j]>cosarc else N[i]
 for g in G:
  if g['flat']:
   i=g['i'][0];R=g['R'];ch=s.chart(2*R,2*R,'disc');r0,r1=P[i,1],P[i+1,1];ax=np.sign(N[i,0]) or 1
   V=lambda k,m:np.c_[P[k,1]*C[:-1],P[k,1]*Sn[:-1],np.full(sides,P[k,0])];nn=lambda e:(lambda q:np.c_[q[1]*C[:-1],q[1]*Sn[:-1],np.full(sides,q[0])])(nor(i,e));uv=lambda V:V[:,:2]+R
   A,B=V(i,0),V(i+1,1);j=np.arange(sides);k=(j+1)%sides
   if min(r0,r1)<1e-9:
    X,e=(B,1) if r0<1e-9 else (A,0);s.add(X,np.tile([0,0,ax],(sides,1)) if abs(N[i,0])>.999 else nn(e),uv(X),ch,[(0,q,q+1) for q in range(1,sides-1)])
   else:s.add(np.r_[A,B],np.r_[nn(0),nn(1)],np.r_[uv(A),uv(B)],ch,np.r_[np.c_[j,k,k+sides],np.c_[j,k+sides,j+sides]])
  else:
   T=sum(L[i] for i in g['i']);ch=s.chart(2*np.pi*g['R'],T,'side',0.);h=0.
   for i in g['i']:
    j=np.arange(sides);m=sides+1;q0,q1=nor(i,0),nor(i,1);ring=lambda k,q,y:(np.c_[P[k,1]*C,P[k,1]*Sn,np.full(m,P[k,0])],np.c_[q[1]*C,q[1]*Sn,np.full(m,q[0])],np.c_[a*g['R'],np.full(m,y)]);A,B=ring(i,q0,h),ring(i+1,q1,h+L[i]);h+=L[i]
    if keep[i]:s.add(np.r_[A[0],B[0]],np.r_[A[1],B[1]],np.r_[A[2],B[2]],ch,np.r_[np.c_[j,j+1,j+1+m],np.c_[j,j+1+m,j+m]])
 return s
def cyl(r,l,sides,b=.0008,hole=0.,lod=0):
 b=min(b,.3*r,.3*l);h=l/2;P=[(-h,hole),(-h,r-b),(-h+b,r),(h-b,r),(h,r-b),(h,hole)]
 return lathe(P+([(-h,hole)] if hole else []),sides,short=max(.003,2*b),lod=lod)
def ring(R,r,sides,seg):t=np.arange(seg+1)*2*np.pi/seg;return lathe(np.c_[-r*np.cos(t),R+r*np.sin(t)],sides,arc=100,one=True)
RX=lambda d:(lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]))(np.radians(d))
RY=lambda d:(lambda a:np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]))(np.radians(d))
RZ=lambda d:(lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]))(np.radians(d))
def pack(rects,size,pad,cap):
 """Shelf packing at one scale for all charts. Returns pixels per meter and a place (x, y, turned) for each chart."""
 R=[(max(w,h),min(w,h),h>w) for w,h in rects];O=sorted(range(len(R)),key=lambda i:-R[i][1])
 def fit(k):
  x=y=sh=0;out={}
  for i in O:
   w,h=np.ceil(R[i][0]*k)+2*pad,np.ceil(R[i][1]*k)+2*pad
   if w>size:return None
   if x+w>size:x=0;y+=sh;sh=0
   if y+h>size:return None
   out[i]=(x+pad,y+pad,R[i][2]);x+=w;sh=max(sh,h)
  return out
 lo,hi=1.,cap
 if fit(cap):return cap,fit(cap)
 for _ in range(40):m=(lo+hi)/2;lo,hi=(m,hi) if fit(m) else (lo,m)
 return lo,fit(lo)
