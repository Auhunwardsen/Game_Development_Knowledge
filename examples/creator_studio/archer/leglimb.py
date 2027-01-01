def leg(f,s,foot,yaw):
    c={}; H,_=world(f,'thigh_'+s,c); PR=world(f,'pelvis',c)[1]; D=foot-H; d=min(np.linalg.norm(D),(TH+SH)*.9995); u=unit(D); fw=A([math.sin(yaw/deg),0,math.cos(yaw/deg)])
    a=(TH**2-SH**2+d*d)/(2*d); v=unit(fw-u*np.dot(fw,u)); k=H+u*a+v*math.sqrt(max(0,TH**2-a*a))
    def fr(y): y=-unit(y); x=unit(np.cross(y,fw)); return np.column_stack([x,y,np.cross(x,y)])
    U=fr(k-H); F=fr(foot-k); setk(f,'thigh_'+s,PR.T@U); setk(f,'shin_'+s,U.T@F); setk(f,'foot_'+s,F.T@Ry(yaw))
def limb(f,i,nockx):
    """Flex both limbs until tip-to-nock equals the fixed string length."""
    def tip(t):
        P=A([LX[0],LP[0],0]); R=Rz(t); Q=P+R@A([LX[1]-LX[0],LP[1]-LP[0],0]); R=R@Rz(t*1.05); W=Q+R@A([LX[2]-LX[1],LP[2]-LP[1],0]); R=R@Rz(t*1.1); return W+R@A([TIP[0]-LX[2],TIP[1]-LP[2],0]),R
    lo,hi=-4.,30.
    for _ in range(50):
        m=(lo+hi)/2; d=np.linalg.norm(tip(m)[0][:2]-A([nockx,0]))
        if d>HL: lo=m
        else: hi=m
    p,R=tip(lo); v=A([nockx,0,0])-p; rep['string']=max(rep.get('string',0),abs(np.linalg.norm(v)-HL))
    L=R.T@v; ang=math.atan2(L[0],-L[1])*deg   # string mesh hangs along -y (upper)
    for g,n in ((1,'up'),(-1,'lo')):
        for j,m in enumerate((1,1.05,1.1)): setk(f,f'bow_{n}_{j+1}',e=(0,0,g*lo*m))
        setk(f,'string_'+n,e=(0,0,g*ang))
