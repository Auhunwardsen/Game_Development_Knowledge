"""Export the clip for the repository's attack_chain.py. Usage: chain_archer_v3.py PROJECT.json CLIP.json"""
import sys,json,io,contextlib
ARGV_=list(sys.argv); sys.argv=[ARGV_[0],ARGV_[1],'57']
with contextlib.redirect_stdout(io.StringIO()):
    try: exec(open(__file__.replace('chain_','check_')).read())
    except SystemExit: pass
sys.argv=ARGV_
Fs=[]; r=lambda v:[round(float(x),4) for x in v]
T=W(HIT); hit=T['arrow'][0]; tree=[T['tree'][0]+A([0,y,0]) for y in (.3,2.8)]
for f in range(0,N+1):
    c=W(f); P=lambda i,o=(0,0,0):c[i][0]+c[i][1]@A(o,float); nk=P('arrow',(0,0,-.84)); tip=P('arrow')
    com=.50*P('spine_2')+.12*P('head',(0,.1,0))+.10*(P('hand_L')+P('hand_R'))/2+.28*(P('shin_L')+P('shin_R'))/2
    feet={s:dict(at=r(P('foot_'+s,(0,-.083,0))),planted=True) for s in 'LR'}
    Fs.append(dict(source=r(P('hand_R',(-.119,.0205,.0155))),object=r(nk) if f>=GRAB else None,tip=r(tip) if f>=GRAB else None,target=r(hit),root=[0,0,0],com=r(com),feet=feet,parts=dict(torso=[r(P('pelvis',(0,.05,0))),r(P('chest',(0,.05,0))),.09],head=[r(P('head',(0,.06,0))),r(P('head',(0,.14,0))),.075],legL=[r(P('thigh_L',(0,-.1,0))),r(P('foot_L',(0,.05,0))),.045],legR=[r(P('thigh_R',(0,-.1,0))),r(P('foot_R',(0,.05,0))),.045],braid=[r(P('braid_2')),r(P('braid_4',(0,-.1,0))),.02],scarf=[r(P('scarf_2')),r(P('scarf_3',(0,-.1,0))),.01])))
json.dump(dict(fps=120,height=1.72,frames=Fs,events=dict(start=0,release=REL,contact=HIT,end=N),cues=dict(effect=dict(event='contact',frame=HIT),sound=dict(event='contact',frame=HIT),camera='none: practice clip, camera is a smooth pan',damage='none: practice target, no health'),after='stays',target_radius=.06,
 body=dict(up=1,ground=0,height_m=1.72,weapon=dict(mass_kg=.045,length_m=.84,radius=.006),loose=['braid','scarf'],target_mass_kg='none: a rooted oak does not move',overlaps={'torso+braid':'rests on her back','torso+scarf':'rests on her chest'})),open(sys.argv[2],'w'))
