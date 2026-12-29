"""Engine-neutral position math for testing a native rig. All vectors in one rigid frame.
Never supply a solved pose as FK. Distances use meters, angles use radians.
"""
from dataclasses import dataclass
from math import acos, cos, exp, isfinite, pi, sin, sqrt

EPS = 1e-8
ZERO = (0., 0., 0.)


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def scale(v, k):
    return tuple(x*k for x in v)


def sub(a, b):
    return add(a, scale(b, -1))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def length(v):
    return sqrt(dot(v, v))


def unit(v):
    size = length(v)
    if size < EPS:
        raise ValueError('Undefined direction')
    return scale(v, 1/size)


def smooth(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def spring(position, velocity, goal, dt, omega=18.):
    """Exact critically damped update for a constant target during dt."""
    if dt < 0 or omega <= 0:
        raise ValueError('Invalid time or frequency')
    error = sub(position, goal)
    rate = add(velocity, scale(error, omega))
    decay = exp(-omega*dt)
    return (add(goal, scale(add(error, scale(rate, dt)), decay)),
            scale(sub(velocity, scale(rate, omega*dt)), decay))


@dataclass
class Plant:
    world: tuple | None = None

    def sample(self, fk_world, begin=False, end=False, reset=False):
        if reset or end:
            self.world = None
        elif begin and self.world is None:
            self.world = tuple(fk_world)
        return self.world


@dataclass(frozen=True)
class Limb:
    base: tuple
    middle: tuple
    tip: tuple
    target: tuple
    pole: tuple
    alpha: float
    arm: bool

    def lengths(self):
        for point in (self.base, self.middle, self.tip, self.target, self.pole):
            if len(point)!=3 or not all(map(isfinite,point)):
                raise ValueError('Expected finite 3D vectors')
        a, b = length(sub(self.middle,self.base)), length(sub(self.tip,self.middle))
        if min(a,b)<EPS or not 0<=self.alpha<=1:
            raise ValueError('Invalid segment length or alpha')
        return a,b

    def demand(self, push):
        total = sum(self.lengths())
        v = sub(self.target,add(self.base,push))
        d = length(v)
        if d <= .85*total:
            return ZERO
        activation = smooth((d/total-.85)/.10)
        return scale(unit(v), self.alpha*activation*min(d-.85*total,.20*total))


def body_goals(limbs, push=ZERO):
    """Return cumulative body target offsets represented as incremental shares.
    Feed these to bounded native body controls, never translate deform joints.
    """
    pulls = {key:limb.demand(push) for key,limb in limbs.items()}
    def mean(keys):
        active = [pulls[k] for k in keys if length(pulls[k])>EPS]
        total = ZERO
        for v in active:
            total = add(total,v)
        return scale(total,1/max(1,len(active)))
    arms = [k for k,v in limbs.items() if v.arm]
    trunk = mean(arms)
    return dict(pelvis=add(push,scale(mean(limbs),.15)),
                lumbar=scale(trunk,.15),chest=scale(trunk,.30),
                clavicles={k:scale(pulls[k],.40) for k in arms})


def limit_core(previous, requested, plants, flex=(2.,155.)):
    """Bound translation with respect to hard contacts, before native body rotations."""
    bounds = []
    for limb in plants:
        a,b = limb.lengths()
        reach = lambda angle:sqrt(a*a+b*b+2*a*b*cos(angle*pi/180))
        bounds.append((sub(limb.target,limb.base),reach(flex[1]),reach(flex[0])))

    def feasible(offset):
        return all(lo<=length(sub(v,offset))<=hi for v,lo,hi in bounds)

    if feasible(requested):
        return requested
    if not feasible(previous):
        raise ValueError('No feasible fallback. Step or regrip.')
    low,high = previous,requested
    for _ in range(6):
        mid = scale(add(low,high),.5)
        if feasible(mid):
            low = mid
        else:
            high = mid
    return low


def bend_direction(axis, hint, previous=None):
    """hint and previous are directions in the current root frame."""
    def project(v):
        return sub(v,scale(axis,dot(v,axis)))
    old = project(previous) if previous is not None else ZERO
    bend = project(hint)
    if length(bend)<1e-4:
        bend = old
    if length(bend)<1e-4:
        basis = min(((1,0,0),(0,1,0),(0,0,1)),key=lambda v:abs(dot(v,axis)))
        bend = project(basis)
    if dot(bend,old)<0:
        bend = scale(bend,-1.)
    return unit(bend)


def solve(limb, corrected_base, previous=None, flex=(2.,155.)):
    """Analytic correction after the native body pass. Return knee/elbow, end, pole, residual.
    For a free limb the caller supplies the body-carried FK offset and bypasses IK.
    """
    a,b = limb.lengths()
    carried = sub(corrected_base,limb.base)
    if limb.alpha==0:
        return add(limb.middle,carried),add(limb.tip,carried),previous,0.
    if not 0<flex[0]<flex[1]<180:
        raise ValueError('Invalid flexion limits')
    reach = lambda degrees:sqrt(a*a+b*b+2*a*b*cos(degrees*pi/180))
    aim = sub(limb.target,corrected_base)
    if length(aim)<EPS:
        aim = sub(limb.tip,limb.base)
    if length(aim)<EPS:
        aim = sub(limb.middle,limb.base)
    axis = unit(aim)
    pole = bend_direction(axis,limb.pole,previous)
    d = min(reach(flex[0]),max(reach(flex[1]),length(sub(limb.target,corrected_base))))
    x = (a*a-b*b+d*d)/(2*d)
    upper = add(scale(axis,x),scale(pole,sqrt(max(0.,a*a-x*x))))
    lower = sub(scale(axis,d),upper)
    # Arc blend segment directions rather than positions to preserve both lengths.
    def arc(fk, ik, size):
        if limb.alpha==1:
            return ik
        u,v = unit(fk),unit(ik)
        angle = acos(max(-1.,min(1.,dot(u,v))))
        if angle<EPS:
            return ik
        tangent = sub(v,scale(u,dot(u,v)))
        tangent = unit(tangent) if length(tangent)>EPS else bend_direction(u,pole)
        t = angle*limb.alpha
        return scale(add(scale(u,cos(t)),scale(tangent,sin(t))),size)
    joint = add(corrected_base,arc(sub(limb.middle,limb.base),upper,a))
    tip = add(joint,arc(sub(limb.tip,limb.middle),lower,b))
    return joint,tip,pole,length(sub(tip,limb.target))


if __name__=='__main__':
    leg = Limb((0,0,.8),(.3,0,.4),ZERO,ZERO,(1,0,0),1.,False)
    for drop in (0.,.1,.3,.5):
        pelvis = body_goals({'leg':leg},(0,0,-drop))['pelvis']
        knee,foot,_,error = solve(leg,add(leg.base,pelvis))
        print(f'Drop {drop:.2f} m, knee {knee}, lock residual {error:.6f} m')
        if error>1e-6:
            raise SystemExit('Lock failed')
