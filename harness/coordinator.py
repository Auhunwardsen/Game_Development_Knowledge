"""Read the same department profiles used by people and local clients."""
from pathlib import Path
import re

from harness import rigging

SOURCE = Path(__file__).resolve().parents[1]/'agents/DEPARTMENTS.md'
DEFAULTS = dict(gameplay='Movement Designer',combat='Combat Designer',physics='Physics Engineer',
                ai='AI Designer',environment='Environment Artist',animation='Technical Animator',
                audio='Sound Designer',ui='Interface Designer',narrative='Narrative Designer',
                systems='Systems Designer',netcode='Network Engineer',performance='Performance Engineer',
                qa='Integration Tester')
DEFAULTS['technical-art']='Technical Artist'
ATTACK = ('Combat Designer','Gameplay Animator','Physics Engineer','VFX Artist',
          'Sound Designer','Camera Designer','AI Designer','Performance Engineer')
ATTACK_SKILLS = ['gameplay-and-controls/game-mechanics/fictional-virtual-combat-systems',
                 'rigging-and-animation/fictional-game-combat-animation/attack-and-ability-cohesion',
                 'rigging-and-animation/fictional-game-combat-animation/attack-obeys-the-body']
FLOW = ['input','intent','action','contact','outcome','feedback','cleanup']
COMBAT = ['intent','anticipation','active','contact or miss','outcome','feedback','recovery or cancel']


def profiles():
    teams={}
    for line in SOURCE.read_text(encoding='utf8').splitlines():
        if line.startswith('## '):
            lead,role,skill=line[3:].split(' | ')
            team=teams[lead]=dict(role=role,skill=skill,profiles={})
        elif line.startswith('- '):
            name,words,check=line[2:].split(' | ')
            team['profiles'][name]=dict(words=words.split(','),check=check)
    return teams


def plan(task,roles):
    teams=profiles()
    phrase=' '+re.sub('[^a-z0-9]+',' ',task.casefold())+' '
    def matches(words):
        return any(' '+word+' ' in phrase for word in words)
    selected={DEFAULTS[r] for r in roles}
    for team in teams.values():
        if team['role']=='retrain-curator':
            continue
        selected.update(k for k,v in team['profiles'].items() if matches(v['words']))
    attack=matches(['attack','attacks','melee','sword strike','sword swing'])
    if attack:
        selected.update(ATTACK)
    rig=rigging.applies(task)
    if rig:
        selected.update(['Rigging Architect','IK/FK Specialist','Technical Animator','Visual QA Specialist'])
    selected.add('Integration Tester')
    assignments=[]
    for lead,team in teams.items():
        chosen={k:v['check'] for k,v in team['profiles'].items() if k in selected}
        if chosen:
            assignments.append(dict(lead=lead,role=team['role'],skill=team['skill'],checks=chosen))
    guides=['docs/INTEGRATION_CONTRACT.md']
    if attack:
        guides.append('docs/ATTACK_COHESION.md')
    if rig:
        guides.append(rigging.GUIDE)
    return dict(attack=attack,assignments=assignments,events=COMBAT if attack else FLOW,guides=guides,
                integration_required=sum(a['role']!='qa-grader' for a in assignments)>1)


def render(plan):
    rows=['Production Coordinator | '+' → '.join(plan['events']),
          'Use one action ID, authoritative outcome and time base. Replay success and cancellation.',
          'Read: '+', '.join(plan['guides'])]
    for item in plan['assignments']:
        rows.append(f"{item['lead']} ({item['role']}, skills/{item['skill']}/SKILL.md)")
        rows.extend(f'  {name}: {check}' for name,check in item['checks'].items())
    if plan['integration_required']:
        rows.append('Independent review requires --integration with observed cross-department results.')
    return '\n'.join(rows)
