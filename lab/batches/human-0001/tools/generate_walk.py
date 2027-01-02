#!/usr/bin/env python3
"""Original analytic flat-ground walk baseline; BVH Y-up +Z travel, meters."""
import argparse
import json
import math
from pathlib import Path

def node(name, offset, *children):
    return (name, offset, children)

def make_rig():
    def arm(side, sign):
        return node(side+'Shoulder', (sign*.16,.17,0),
                    node(side+'Arm', (sign*.08,0,0),
                         node(side+'ForeArm', (0,-.29,0),
                              node(side+'Hand',(0,-.26,0)))))
    def leg(side, sign):
        return node(side+'UpLeg',(sign*.095,0,0),
                    node(side+'Leg',(0,-.45,0),
                         node(side+'Foot',(0,-.45,0),
                              node(side+'Toe',(0,-.07,.13)))))
    return node('Hips',(0,0,0),
                node('Spine',(0,.12,0),
                     node('Chest',(0,.17,0),
                          node('Neck',(0,.20,0),node('Head',(0,.10,0))),
                          arm('Left',1),arm('Right',-1))),
                leg('Left',1),leg('Right',-1))

def write_hierarchy(n, depth=0):
    name, off, kids=n
    indent='  '*depth
    lines=[indent+('ROOT ' if depth==0 else 'JOINT ')+name,indent+'{',
           indent+'  OFFSET '+' '.join(map(str,off)),
           indent+('  CHANNELS 6 Xposition Yposition Zposition Zrotation Yrotation Xrotation'
                   if depth==0 else '  CHANNELS 3 Zrotation Yrotation Xrotation')]
    if kids:
        for k in kids: lines += write_hierarchy(k,depth+1)
    else:
        end=(0,0,.07) if name.endswith('Toe') else ((0,.12,0) if name=='Head' else (0,-.10,0))
        lines += [indent+'  End Site',indent+'  {',indent+'    OFFSET '+' '.join(map(str,end)),indent+'  }']
    return lines+[indent+'}']

def traverse(n):
    yield n[0]
    for k in n[2]: yield from traverse(k)

def foot(t, phase, period, speed, stance):
    p=(t/period+phase) % 1
    stride=speed*period
    start=-stance*stride/2
    if p < stance:
        return .07, -start-p*stride, True
    u=(p-stance)/(1-stance)
    # Smooth world-space swing, with zero world velocity at lift/landing.
    s=u*u*(3-2*u)
    return .07+.095*math.sin(math.pi*u)**2, start+stride*s-(p-stance)*stride, False

def create(out, fps, cycles, speed):
    # Each frame has consistent period; chosen so default step frequency ~1.85Hz.
    period=round(1.08*fps)/fps
    stance=.62
    count=round(cycles*period*fps)+1
    rig=make_rig()
    names=list(traverse(rig))
    frames=[]
    max_residual=0.
    max_slide=0.
    prev={}
    for i in range(count):
        t=i/fps
        w=2*math.pi*t/period
        hip=.825-.014*math.cos(2*w)
        root_z=speed*t
        rot={n:(0.,0.,0.) for n in names}
        rot['Spine']=(1.3*math.sin(w),-3*math.sin(w),2.)
        rot['Chest']=(-.7*math.sin(w),4.5*math.sin(w),-1.)
        rot['Neck']=(0.,-1.5*math.sin(w),0.)
        for side, phase, sign in [('Left',0,1),('Right',.5,-1)]:
            y,z,planted=foot(t,phase,period,speed,stance)
            d=hip-y
            L=.45
            r=math.hypot(d,z)
            if r>=2*L or r<1e-8:
                raise ValueError(f'Unreachable foot at frame {i}: {r:.4f}m; reduce speed')
            theta=math.atan2(z,d)
            bend=math.acos(r/(2*L))
            a=theta+bend
            k=2*bend
            # X rotation maps downward vector toward -Z. Knee flexes backward.
            rot[side+'UpLeg']=(0.,0.,-math.degrees(a))
            rot[side+'Leg']=(0.,0.,math.degrees(k))
            rot[side+'Foot']=(0.,0.,math.degrees(a-k))
            fk_y=hip-L*math.cos(a)-L*math.cos(a-k)
            fk_z=root_z+L*math.sin(a)+L*math.sin(a-k)
            max_residual=max(max_residual,math.hypot(fk_y-y,fk_z-root_z-z))
            if planted and side in prev and prev[side][2]:
                max_slide=max(max_slide,math.hypot(fk_y-prev[side][0],fk_z-prev[side][1]))
            prev[side]=(fk_y,fk_z,planted)
            # Contralateral swing, flexed elbows, slight outward upper-arm abduction.
            swing=math.sin(w+phase*2*math.pi)
            rot[side+'Shoulder']=(sign*6.,0.,0.)
            rot[side+'Arm']=(sign*5.,0.,18*swing)
            rot[side+'ForeArm']=(0.,0.,-17-7*swing)
            rot[side+'Hand']=(0.,0.,2*math.sin(w+phase*2*math.pi+.4))
        vals=[0.,hip,root_z]
        for n in names: vals.extend(rot[n])
        frames.append(' '.join(f'{v:.7f}' for v in vals))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(['HIERARCHY',*write_hierarchy(rig),'MOTION',f'Frames: {count}',f'Frame Time: {1/fps:.12f}',*frames])+'\n')
    metrics={'frames':count,'fps':fps,'duration_s':(count-1)/fps,'root_distance_m':speed*(count-1)/fps,
             'stance_fraction':stance,'max_ankle_target_error_m':max_residual,
             'max_consecutive_stance_ankle_displacement_m':max_slide,
             'limitations':['flat ground, planar leg IK, fixed-length toy skeleton','no heel/toe roll, lateral pelvis shift, mesh, hands/facial detail or mocap','not a learned motion model; visual realism requires review']}
    out.with_suffix('.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(metrics,indent=2))
    return metrics

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--cycles',type=int,default=3)
    p.add_argument('--speed',type=float,default=1.15)
    a=p.parse_args()
    if a.output.suffix.lower()!='.bvh' or not 15<=a.fps<=120 or not 1<=a.cycles<=100 or not .5<=a.speed<=1.3:
        p.error('Use a .bvh path, 15-120 fps, 1-100 cycles, and .5-1.3 m/s')
    create(a.output,a.fps,a.cycles,a.speed)
