"""Read the generic face mesh (468 points, centimetres) out of the MediaPipe face landmarker file (Apache 2.0)."""
import sys,struct,json,numpy as np
def fields(b):
    i=0
    def vi():
        nonlocal i; r=s=0
        while 1:
            x=b[i]; i+=1; r|=(x&127)<<s; s+=7
            if x<128: return r
    while i<len(b):
        k=vi(); f,w=k>>3,k&7
        if w==0: yield f,w,vi()
        elif w==5: yield f,w,b[i:i+4]; i+=4
        elif w==1: yield f,w,b[i:i+8]; i+=8
        elif w==2: n=vi(); yield f,w,b[i:i+n]; i+=n
def unpack(buf):
    out=[]
    for f,w,v in fields(buf): out.append((f,w,v if not isinstance(v,bytes) else len(v)))
    return out
if __name__=='__main__':
    b=open(sys.argv[1],'rb').read(); print(unpack(b)[:10])
    for f,w,v in fields(b):
        if isinstance(v,bytes) and len(v)>1000:
            vb=[];ib=[]; print(f,unpack(v)[:6])
            for g,x,y in fields(v):
                if x==5: vb.append(struct.unpack('<f',y)[0])
                elif x==2 and len(y)>1000: 
                    print('packed',g,len(y)); 
                    if not len(y)%4: vb=np.frombuffer(y,'<f4').tolist()
                elif x==0 and g==4: ib.append(y)
                elif x==0: print('v',g,y)
            print(len(vb),len(ib)); V=np.array(vb).reshape(-1,5); I=np.array(ib).reshape(-1,3); print(V[:,:3].min(0),V[:,:3].max(0),I.max()); json.dump(dict(v=V.round(5).tolist(),i=I.tolist()),open('canon.json','w'))
