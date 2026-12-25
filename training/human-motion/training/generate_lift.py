#!/usr/bin/env python3
"""Original procedural multi-phase two-handed lift-and-return BVH baseline.
Analytic planar IK, fixed foot anchors and synchronized wrist/imaginary prop targets.
"""
import argparse,json,math
from pathlib import Path
from generate_walk import make_rig,traverse,write_hierarchy

# time, pelvis height, pelvis z, torso forward lean rad, hand y, hand z
KEYS=[
 (0.0,.84,0.,0.,.83,.03),
 (.55,.81,-.035,.10,.84,.12),
 (1.85,.50,-.17,.65,.52,.36),
 (2.15,.50,-.17,.65,.52,.36),
 (3.55,.84,0.,.12,1.00,.39),
 (4.2,.84,0.,.12,1.00,.39),
 (5.65,.50,-.17,.65,.52,.36),
 (5.95,.50,-.17,.65,.52,.36),
 (7.3,.84,0.,0.,.83,.03),
 (7.7,.84,0.,0.,.83,.03)]
def sample(t,keys):
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]:
            u=max(0,min(1,(t-a[0])/(b[0]-a[0])))
            s=u**3*(10-15*u+6*u*u)
            return [x+(y-x)*s for x,y in zip(a[1:],b[1:])]
    return list(keys[-1][1:])

def solve(d,z,l1,l2,bend_sign):
    r=math.hypot(d,z)
    if not abs(l1-l2)+1e-7<r<l1+l2-1e-7: raise ValueError(f'Unreachable IK target: {r:.4f}m')
    theta=math.atan2(z,d)
    a=theta+bend_sign*math.acos((l1*l1+r*r-l2*l2)/(2*l1*r))
    k=math.acos((r*r-l1*l1-l2*l2)/(2*l1*l2))
    b=a-bend_sign*k
    return a,b

def generate(out,fps,pace,reach):
    # Relative to measured examples, use a modest pelvis span (0.34 m), slow phases,
    # and contact holds. A different target depth/path is retargeted by the analytic solver.
    keys=[(t*pace,h,z,l,y,handz+reach*(1 if 1.85<=t<=5.95 else 0)) for t,h,z,l,y,handz in KEYS]
    duration=keys[-1][0]; count=math.ceil(duration*fps)+1
    rig=make_rig(); names=list(traverse(rig)); frames=[]; hands=[]; prop=[]; errors=[]
    for i in range(count):
        t=min(i/fps,duration); hip,z,lean,hy,hz=sample(t,keys)
        # shoulders are .34m above spine pivot, hips-to-spine .12m
        sy=hip+.12+.34*math.cos(lean); sz=z+.34*math.sin(lean)
        leg_a,leg_b=solve(hip-.07,-z,.45,.45,1)
        arm_a,arm_b=solve(sy-hy,hz-sz,.29,.26,-1)
        rot={name:(0.,0.,0.) for name in names}
        rot['Spine']=(0.,0.,math.degrees(lean))
        rot['Neck']=(0.,0.,-math.degrees(.60*lean))
        for side in ('Left','Right'):
            rot[side+'UpLeg']=(0.,0.,-math.degrees(leg_a))
            rot[side+'Leg']=(0.,0.,math.degrees(leg_a-leg_b))
            rot[side+'Foot']=(0.,0.,math.degrees(leg_b))
            rot[side+'Arm']=(0.,0.,math.degrees(-arm_a-lean))
            rot[side+'ForeArm']=(0.,0.,math.degrees(arm_a-arm_b))
            rot[side+'Hand']=(0.,0.,math.degrees(arm_b))
        fy=hip-.45*math.cos(leg_a)-.45*math.cos(leg_b)
        fz=z+.45*math.sin(leg_a)+.45*math.sin(leg_b)
        wy=sy-.29*math.cos(arm_a)-.26*math.cos(arm_b)
        wz=sz+.29*math.sin(arm_a)+.26*math.sin(arm_b)
        errors.append((math.hypot(fy-.07,fz),math.hypot(wy-hy,wz-hz)))
        hands.append((hy,hz))
        # A prop transform is separate metadata: held between hand anchors from grasp to set-down.
        if 2.0*pace<=t<=5.8*pace: center=(0.,hy,hz)
        else: center=(0.,.52,.36+reach)
        prop.append([round(t,5),*center])
        vals=[0.,hip,z]
        for n in names: vals.extend(rot[n])
        frames.append(' '.join(f'{v:.7f}' for v in vals))
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text('\n'.join(['HIERARCHY',*write_hierarchy(rig),'MOTION',f'Frames: {count}',f'Frame Time: {1/fps:.12f}',*frames])+'\n')
    max_speed=max(math.dist(a,b)*fps for a,b in zip(hands,hands[1:]))
    report={'animation':'original crouch, two-handed grasp, lift, hold, lower, release, stand',
            'frames':count,'fps':fps,'duration_s':(count-1)/fps,'phases':[{'time_s':t,'hip_y_m':h,'hand_y_m':y,'hand_z_m':hz} for t,h,z,l,y,hz in keys],
            'max_ankle_anchor_error_m':max(e[0] for e in errors),'max_wrist_target_error_m':max(e[1] for e in errors),
            'max_wrist_speed_m_s':max_speed,'prop_center_y_up_m':prop,
            'limitations':['Original analytic planar rig, not neural output or mocap','Imaginary prop center track only; build mesh, orient hands/fingers, add lateral balance and verify actual collisions/COM for production','Reference-derived timing/range is a soft design guide, not proof of physical realism']}
    out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('prop_center_y_up_m','phases')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path);p.add_argument('--fps',type=int,default=60);p.add_argument('--pace',type=float,default=1.0);p.add_argument('--reach-offset',type=float,default=0.0)
    a=p.parse_args()
    if a.output.suffix.lower()!='.bvh' or not 15<=a.fps<=120 or not .8<=a.pace<=2 or not -.06<=a.reach_offset<=.03:p.error('Use .bvh, 15–120 fps, pace .8–2, reach offset -.06–.03m')
    generate(a.output,a.fps,a.pace,a.reach_offset)
