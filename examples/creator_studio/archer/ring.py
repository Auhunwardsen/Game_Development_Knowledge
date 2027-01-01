"""Bright circle check: pictures in a circle with every mesh in its own bright colour. ring.py PROJECT FRAME [head]"""
import sys,json,colorsys
P_=sys.argv[1]; F_=int(sys.argv[2]); part=sys.argv[3] if len(sys.argv)>3 else ''
exec(open('check_archer_v3.py').read().split("REST={}")[0].replace('sys.argv[1]','P_').replace('int(sys.argv[2]) if len(sys.argv)>2 else 1','1'))
p=json.load(open(P_)); O=[o for o in p['objects'] if o['bone'] not in ('root','tree') and not o['bone'].startswith(('chip','bark'))]
for k,o in enumerate(O):   # neighbours in the list get far-apart hues
    h=(k*.381966)%1; c=colorsys.hsv_to_rgb(h,(1,.75)[k%2],(1,.8,1)[k%3]); o['color']='#'+''.join('%02x'%int(255*x) for x in c); o.update(texSlot=-1,emissive=.45,roughness=.9,metallic=0)
    for q in ('scanRgba','scanW','scanH','uvDirect'): o.pop(q,None)
p['objects']=O; json.dump(p,open('ring.json','w'))
b,R=W(F_)['head' if part else 'pelvis']; t=b+R@A([0,.08,0]) if part else b+A([.12,.18,0]); d=.55 if part else 2.15
json.dump([dict(f=F_,yaw=k*math.pi/4,pitch=.12 if k%2 else -.05,dist=d,t=[float(x) for x in t],n=str(k)) for k in range(8)],open('ring_s.json','w'))
