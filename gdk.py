"""Install from a game checkout with python /path/to/hub/gdk.py setup. Then use git gdk."""
import argparse
import json
from pathlib import Path
import re
import secrets
import subprocess
import sys
from harness import studio as s, rigging, coordinator
from harness.project_setup import setup, hardware
from tools import skill_gate

HINTS = {
    'combat':'combat attack melee dodge weapon damage hit parry',
    'animation':'animation rig rigging retarget skeletal motion mocap sliding feet foot',
    'netcode':'multiplayer network replication rollback server matchmaking netcode',
    'physics':'physics collision gravity rigidbody traction ragdoll',
    'ai':'ai npc pathfinding navigation behaviour behavior enemy enemies chase patrol',
    'ui':'ui hud menu interface accessibility caption inventory button healthbar widget',
    'audio':'sound audio music mixer reverb dialogue voice footsteps',
    'environment':'environment level terrain foliage lighting world scene',
    'technical-art':'shader material texture mesh model asset blender vfx rendering crate barrel prop furniture',
    'performance':'performance optimize fps profiling vram memory latency stutter stutters stuttering lag laggy hitch',
    'narrative':'narrative story quest dialogue branching lore',
    'systems':'systems save economy persistence migration progression',
    'qa':'qa regression audit verify test validation review',
    'gameplay':'gameplay controls camera jump movement player input'
}
ART = {'technical-art','environment','animation'}
# Work that is seen on screen needs pictures or motion as proof, whatever role the words of the request point to.
SEEN = ('rigging-and-animation/','geometry-and-asset-modeling/','materials-and-rendering/','worlds-and-level-development/')
SEEN_WORDS = re.compile(r'(?i)\b(clipping|clips? through|feet|foot|boots?|hands?|landing|poses?|cape|skirt|hair|real weight|weightless|hud|menus?|buttons?|icons?|inventory|(health|stamina|mana|boss|progress|loading)[- ]?bars?|title screen|subtitles?|captions?|tooltips?|crosshair|minimap)\b')
GUIDES = {'technical-art':'technical-artist','environment':'technical-artist',
          'animation':'human-animation','audio':'asset-toolchain','qa':'qa-grader'}


def route(task,defaults):
    tokens=set(re.findall('[a-z0-9]+',re.sub(r'(?i)\b(health|stamina|mana|boss)[- ]bar','healthbar',task).casefold()))
    scores={role:sum(any(t==key or t==key+'s' for t in tokens) for key in words.split())
            for role,words in HINTS.items()}
    if rigging.applies(task):
        scores["animation"]=max(scores.values())+1
    from harness import context
    role=context.subject_role(task)
    if role: # clothes and hands are seen on screen, so they are never filed as plain gameplay
        scores[role]=max(scores.values())+1
    return sorted((k for k in scores if scores[k]),key=lambda k:-scores[k])[:2] or defaults


PARTS=4 # lessons one request can put in its audit before an attack or rig adds its own
VERBS='add|build|change|create|fix|give|improve|let|make|remove|replace|stop|tune'
JOINT=re.compile(r'(?i)\s*(?:[,;]\s*(?:(?:and|then|also)\s+)*|\b(?:and|then|plus|also)\s+)(?=(?:'+VERBS+r'|an?|the)\s)')
SMALL=re.compile(r'(?i)\b(?:'+VERBS+r'|an?|the|and|then|also|it|its|his|her|their|my|our|to|of|in|on|for|with)\b')


def parts(task):
    """Split a request with several problems; "the skirt and the legs" and "make it heavier" stay with what they belong to."""
    found=[]
    for piece in JOINT.split(task):
        words=re.findall(r'[a-z0-9]+',SMALL.sub(' ',piece.lower()))
        about_last=re.search(r'(?i)\b(?:it|its|them|they|their)\b',piece)
        if found and (about_last or not (len(words)>1 or words and re.match('(?i)(?:'+VERBS+r')\b',piece))):
            found[-1]+=' and '+piece
        else:
            found.append(piece)
    return found


def lessons_to_check(task,matches):
    """The best lesson of every problem in the request, best overall match first."""
    from harness import context
    chosen=matches[:1]
    pieces=parts(task)
    for piece in pieces if len(pieces)>1 else []:
        data={}
        context.pack(piece,refs=0,retrieval=data)
        found=data['matches']
        # A lesson that fits the part and the whole request beats one that fits the part alone.
        chosen+=([key for key in matches if key in found] or found)[:1]
    return list(dict.fromkeys(chosen))[:PARTS]


def budget(root,args):
    path=root/'gdk-budget.json'
    limits=s.performance_budget(root)
    fields=('fps','vram_mib','ram_mib','workers')
    updates={k:getattr(args,k) for k in fields if getattr(args,k,None) is not None}
    if updates:
        if min(updates.values())<=0:
            raise ValueError('Budgets must be positive')
        limits.update(updates)
        s.dump(path,limits)
    return limits


def storage(root):
    base=Path(s.git(root,'rev-parse','--path-format=absolute','--git-dir'))/'gdk-tasks'
    if base.is_symlink():
        raise ValueError('Redirected task storage')
    return base


def start(root,link,args):
    from harness import context
    task=args.request.strip()
    if not task or not args.maker.strip():
        raise ValueError('Task and maker are required')
    roles=args.roles or route(task,link['roles'])
    s.validate(dict(link,roles=roles))
    plan=coordinator.plan(task,roles)
    data={}
    pack=context.pack(task,project_dir=root,roles=roles,retrieval=data)
    version,known=skill_gate.skills()
    limits=budget(root,args)
    matches=data['matches']
    scope=[x.removeprefix('game-dev/') for x in (args.only or lessons_to_check(task,matches))]
    if rigging.applies(task):
        required=[k.removeprefix('game-dev/') for k in (rigging.SKILL,rigging.CONTACT,rigging.TWIST)]
        scope=list(dict.fromkeys(required+(scope if args.only else [])))
    if plan['attack']:
        scope=list(dict.fromkeys(scope+coordinator.ATTACK_SKILLS))
    if any(k not in known and k!='standard' for k in scope):
        raise ValueError('Unknown skill scope')
    visual=bool(plan["attack"] or ART.intersection(roles) or ART.intersection(route(task,[])) or 'standard' in scope
                or any(k.startswith(SEEN) for k in scope) or SEEN_WORDS.search(task))
    if visual and 'standard' not in scope:
        scope.append('standard')
    if args.milestone:
        scope=[]
    gap=not matches or args.gap
    if not scope and not args.milestone and not gap:
        raise ValueError('No scope selected')
    key=secrets.token_hex(6)
    folder=storage(root)/key
    folder.mkdir(parents=True)
    s.dump(folder/'task.json',dict(request=task,roles=roles,scope=scope,maker=args.maker,plan=plan,
                                   gap=gap,visual=visual,milestone=args.milestone,link=link,budget=limits))
    audit=folder/'audit.json'
    s.dump(audit,dict(project=root.name,made_by=args.maker,tree_version=version,
                      verdicts={},new_aspects='',task_id=key))
    if getattr(args, 'compact', False):
        print(format_brief(build_brief(task, root=root, link=link, roles=roles)))
    else:
        print(pack)
        print(coordinator.render(plan))
    print('Task',key,'| roles',', '.join(roles))
    print('Guides:',', '.join(dict.fromkeys(GUIDES.get(r,'game-specialist') for r in roles)))
    if not getattr(args, 'compact', False):
        print('Target budgets:',limits or 'unspecified')
        if visual or args.milestone:
            print('Delivery requires a confirmed style, explicit VRAM target, motion telemetry and human approval.')
            if link['style']=='unspecified' or 'vram_mib' not in limits:
                print('Configure style and VRAM, then start a new task before production.')
    print('Audit:',audit,'| scope:',scope or ('all skills' if args.milestone else 'unresolved'))
    if gap:
        print('Possible skill gap recorded privately. Review with '+s.GDK+' gap',key)
    print('NOT FINISHED. Independent QA required.')


def load_task(root,key):
    if not re.fullmatch('[a-f0-9]{12}',key):
        raise ValueError('Invalid task ID')
    folder=storage(root)/key
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Unknown task')
    for name in ('task.json','audit.json','review.json'):
        if (folder/name).is_symlink():
            raise ValueError('Redirected task file')
    return folder,s.read(folder/'task.json')


def queue_gap(root,link,args,folder,state):
    if not state['gap']:
        raise ValueError('No pending gap')
    if not args.rule and not args.dismiss:
        print('Private task:',state['request'])
        print('Supply --rule with a sanitized reusable candidate, or --dismiss with a known skill ID.')
        return
    if args.dismiss:
        if args.dismiss not in skill_gate.skills()[1]:
            raise ValueError('Unknown replacement skill')
        state['gap']=False
        if not state['milestone'] and args.dismiss not in state['scope']:
            state['scope'].append(args.dismiss)
        s.dump(folder/'task.json',state)
        print('Mapped to existing skill. Review required.')
        return
    rule=args.rule.strip()
    if not 1<=len(rule)<=300 or not rule.isprintable() or s.UNSAFE.search(rule) or ' -> ' in rule:
        raise ValueError('Use a short sanitized rule with no private data')
    existing=dict(s.candidates(root,link))
    scope='engine:'+link['engine']
    if not any(x['scope']==scope and x['rule'].casefold()==rule.casefold() for x in existing.values()):
        line=f'- [{scope}] Possible skill gap (source: observed only) -> {rule}\n'
        inbox=root/s.INBOX
        if inbox.stat().st_size+len(line.encode())+1>1_000_000:
            raise ValueError('Inbox full')
        with inbox.open('a',encoding='utf8') as out:
            out.write('\n'+line)
    print('Queued locally for curator review. Start a new task after coverage is available.')


def verify(root,link,args,folder,state):
    if state['gap']:
        raise ValueError('Unresolved skill gap')
    if state['link']!=link or state['budget']!=budget(root,args):
        raise ValueError('Project settings changed. Start a new task.')
    if s.git(root,'status','--porcelain','--untracked-files=normal'):
        raise ValueError('Review requires a clean game checkout')
    head=s.git(root,'rev-parse','--verify','HEAD')
    audit=folder/'audit.json'
    record=s.read(audit)
    version,known=skill_gate.skills()
    known.update(skill_gate.standard())
    if (record.get('task_id')!=args.id or record.get('made_by')!=state['maker']
            or record.get('tree_version')!=version):
        raise ValueError('Audit mismatch')
    verdicts=skill_gate.judge(record,known,state['scope'])
    if not any(status=='pass' and not k.startswith('standard/') for k,(status,_) in verdicts.items()):
        raise ValueError('At least one applicable skill must pass')
    if any(status!='pass' and status!='no' for status,_ in verdicts.values()):
        raise ValueError('Incomplete audit. Use '+s.GDK+' show '+args.id)
    if state['milestone'] and not skill_gate.grown(record):
        raise ValueError('Full audit requires new_aspects')
    signature=dict(head=head,audit=s.digest(audit.read_text(encoding='utf8')),
                   task=s.digest((folder/'task.json').read_text(encoding='utf8')))
    path=folder/'review.json'
    if rigging.applies(state['request']):
        rig=rigging.intake(root,link)
        missing=[k for k in rigging.FIELDS if k not in rig]
        if missing:
            raise ValueError('Incomplete gdk-rig.json: '+', '.join(missing))
        signature['rig']=s.digest(json.dumps(rig,sort_keys=True))
    if state['milestone'] or state['visual']:
        if 'vram_mib' not in state['budget']:
            raise ValueError('Set a project VRAM budget before starting a visual task or milestone')
        from exams.studio.grade_delivery import grade
        result=grade(root)
        if not result['visual_approved']:
            raise ValueError('Human delivery approval required')
        signature['delivery']=result['asset_hash']
    coordinated=state.get('plan',{}).get('integration_required')
    if args.action=='review':
        if coordinated and len(args.integration.split())<5:
            raise ValueError('Provide --integration with observed success and cancellation results')
        if not args.reviewer.strip() or args.reviewer.strip().casefold()==state['maker'].strip().casefold():
            raise ValueError('Independent reviewer required')
        if len(args.evidence.split())<3 or len(args.check.split())<3:
            raise ValueError('Record evidence and a repeatable check')
        s.dump(path,dict(signature=signature,integration=args.integration,reviewer=args.reviewer,evidence=args.evidence,check=args.check))
        print('Review recorded for',head)
        return
    review=s.read(path,{})
    if coordinated and len(review.get('integration','').split())<5:
        raise ValueError('Independent integration review missing')
    if review.get('signature')!=signature:
        raise ValueError('Missing or stale review. Run '+s.GDK+' review.')
    if not review.get('reviewer','').strip() or review['reviewer'].strip().casefold()==state['maker'].strip().casefold():
        raise ValueError('Invalid reviewer')
    if any(len(review.get(k,'').split())<3 for k in ('check','evidence')):
        raise ValueError('Missing review evidence')
    if skill_gate.main(['check',str(audit)]+(['--only',*state['scope']] if state['scope'] else [])):
        raise ValueError('Skill gate failed')


def sync_all(prune_missing=False):
    registry = s.read(s.REGISTRY, [])
    kept = []
    synced = []
    skipped = []
    for raw in registry:
        target = Path(raw)
        if s.own_brain(target):
            skipped.append((raw, 'has its own copy of the brain'))
            if not prune_missing:
                kept.append(raw)
            continue
        if not target.is_dir():
            skipped.append((raw, 'missing directory'))
            if not prune_missing:
                kept.append(raw)
            continue
        kept.append(str(target.resolve()))
        try:
            root = s.project(target)
            ns = argparse.Namespace(
                engine=None, version=None, style=None, genre=None, perspective=None,
                implementation=None, roles=None, profile=None, no_agents=False,
                scaffold=False, refresh_agents=True,
            )
            setup(root, ns)
            synced.append(str(root))
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            skipped.append((raw, str(exc)))
    if prune_missing and kept != registry:
        s.dump(s.REGISTRY, list(dict.fromkeys(kept)))
    print(f'Synced {len(synced)} project(s); skipped {len(skipped)}.')
    for path, reason in skipped:
        print(f'  SKIPPED {path}: {reason}')


PASSTHROUGH_TOOLS = {
    'forensics': ('tools/action_forensics.py', ()),
    'silhouette': ('tools/silhouette_gate.py', ()),
    'contact-sheet': ('tools/contact_sheet.py', ()),
    'preflight': ('tools/agent_preflight.py', ()),
    'inspect': ('tools/asset_inspector.py', ('inspect',)),
    'rig': ('tools/inspect_rig.py', ()),
    'locate': ('tools/asset_inspector.py', ('locate',)),
    'studio': ('tools/gdk_studio.py', ()),
    'creator': ('tools/gdk_creator.py', ()),
}


def build_brief(request, root=None, link=None, roles=None):
    from harness import context, tool_registry
    base = root if root is not None else Path.cwd()
    if link is None:
        try:
            link = s.linked(base)
        except Exception:
            link = None
    chosen_roles = roles or route(request, link['roles'] if link else ['gameplay'])
    profile = link.get('profile') if link else None
    engine = ('unreal' if link['engine'] == 'ue5' else link['engine']) if link else None
    idx = context.Index()
    tree = s.read(s.ROOT / 'training/suite/tree.json')
    nodes = {n['id']: n for n in tree['nodes']}
    top_ids = context.select(context.everyday(idx) or idx, request, context.weights(), nodes, profile, 3)
    if rigging.applies(request):
        top_ids = list(dict.fromkeys([rigging.SKILL, rigging.CONTACT, rigging.TWIST] + top_ids))[:3]
    entry_guides = list(dict.fromkeys(g for sid in top_ids for g in context.dossiers(sid) if g.endswith('/SKILL.md')))[:2]
    cards = context.first_cards(request, [g for sid in top_ids for g in context.dossiers(sid)])
    tools = tool_registry.recommend(request, engine=engine, limit=3)
    style_hash = 'none'
    palette = []
    style_file = base / 'STYLE_GUIDE.md'
    if style_file.is_file():
        raw_style = style_file.read_text(encoding='utf-8-sig')
        style_hash = s.digest(raw_style)[:8]
        palette = list(dict.fromkeys(m.upper() for m in re.findall(r'#[0-9A-Fa-f]{6}\b', raw_style)))[:10]
    return {
        'project': base.name,
        'engine': f"{link['engine']} {link['version']}" if link else 'unattached',
        'style': link.get('style', 'unspecified') if link else 'unspecified',
        'profile': profile or 'none',
        'roles': chosen_roles,
        'style_sha8': style_hash,
        'palette': palette,
        'skills': [sid.removeprefix('game-dev/') for sid in top_ids],
        'guides': entry_guides,
        'cards': cards,
        'rig': context.rig_line(request),
        'tools': [f"{t['id']}({'ready' if t['installed'] else 'opt'})" for t in tools],
        'verify': s.GDK+' preflight --name <Asset> --glb|--render|--clip|--audio <File> --out-dir <Dir> --compact',
    }


def format_brief(info):
    pal = ','.join(info['palette']) if info['palette'] else 'see STYLE_GUIDE.md'
    lines = [
        f"PROJECT: {info['project']} | {info['engine']} | style={info['style']} | profile={info['profile']} | roles={','.join(info['roles'])}",
        f"STYLE: sha8={info['style_sha8']} | palette={pal}",
        f"SKILLS: {' ; '.join(info['skills']) or 'none'} | guides={','.join(info['guides']) or 'AGENTS.md'}",
        *([f"BASICS: skills/creator-studio/references/{{{','.join(info['cards'])}}}.md"] if info.get('cards') else []),
        *(f"RIG: {line}" for line in info.get('rig', ())),
        f"TOOLS: {', '.join(info['tools']) or 'none'}",
        f"VERIFY: {info['verify']}",
    ]
    return '\n'.join(lines)


def tool_command(name, args):
    """Script and arguments for a passthrough tool. Opening a Studio always opens the one current Creator Studio."""
    script, prefix = PASSTHROUGH_TOOLS[name]
    flags = {a.split('=')[0] for a in args if a.startswith('--')}
    if (name == 'studio' and '--apply-patch' not in flags
            or name == 'creator' and flags <= {'--out', '--project-dir', '--title'}) and not {'--help', '-h'} & set(args):
        args = list(args)
        for flag, value in (('--project-dir', '.'), ('--out', 'Creator_Studio.html')):
            if flag not in flags:
                args += [flag, value]
        return 'tools/build_creator_studio.py', args
    return script, [*prefix, *args]


def main():
    for stream in (sys.stdout,sys.stderr):
        if hasattr(stream,'reconfigure'):
            stream.reconfigure(encoding='utf8',errors='replace')
    if len(sys.argv) > 1 and sys.argv[1] in PASSTHROUGH_TOOLS:
        rel_script, args = tool_command(sys.argv[1], sys.argv[2:])
        script = s.ROOT / rel_script
        proc = subprocess.run([sys.executable, '-B', str(script), *args])
        raise SystemExit(proc.returncode)
    p=argparse.ArgumentParser(description=__doc__)
    commands=p.add_subparsers(dest='action',required=True)
    init=commands.add_parser('setup')
    init.add_argument('--project-dir',default='.')
    init.add_argument('--no-agents',action='store_true')
    init.add_argument('--scaffold',action='store_true',help='Create starter engine .gitignore and STYLE_GUIDE.md if missing')
    init.add_argument('--refresh-agents',action='store_true',help='Refresh managed gdk-* skill and agent pointers from the hub')
    init.add_argument('--init-git',action='store_true',help='Initialize Git only in a directory outside an existing repository')
    for field in ('engine','version','style','genre','perspective','implementation','profile'):
        init.add_argument('--'+field)
    sync_cmd=commands.add_parser('sync',help='Refresh hub link, hook, and managed gdk-* agent/skill pointers in this game')
    sync_cmd.add_argument('--project-dir',default='.')
    sync_cmd.add_argument('--scaffold',action='store_true')
    sync_all_cmd=commands.add_parser('sync-all',help='Refresh all registered game projects in projects.json from the hub')
    sync_all_cmd.add_argument('--prune-missing',action='store_true',help='Remove deleted temporary or moved paths from projects.json')
    doc_cmd=commands.add_parser('doctor',help='Run project wiring and style checks on this attached game')
    doc_cmd.add_argument('--project-dir',default='.')
    doc_cmd.add_argument('--full',action='store_true',help='Also audit full hub knowledge and toolbox')
    doc_cmd.add_argument('--json',action='store_true')
    rec_cmd=commands.add_parser('recommend',help='Recommend verified free tools, plugins, and kits for a task (never auto-installs)')
    rec_cmd.add_argument('request')
    rec_cmd.add_argument('--project-dir',default='.')
    rec_cmd.add_argument('--json',action='store_true')
    brief_cmd=commands.add_parser('brief',help='Minimum-token (<150 tokens) progressive-disclosure dispatch card for agents')
    brief_cmd.add_argument('request')
    brief_cmd.add_argument('--project-dir',default='.')
    brief_cmd.add_argument('--roles',nargs='+',choices=HINTS)
    brief_cmd.add_argument('--json',action='store_true')
    commands.add_parser('creator',help='Headless Creator Studio tools: --scaffold, --compile, --classify and --ingest-*. Without them it builds the same Studio as studio')
    commands.add_parser('studio',help='Build the one current Creator Studio for this game, or --apply-patch studio_patch.json')
    commands.add_parser('locate',help='Fast low-token multi-modal project asset locator (models, audio, textures, animations, code)')
    commands.add_parser('rig',help='List what to clean up in the skeleton and skin of a .glb')
    commands.add_parser('inspect',help='Fine-tuning inspector for .wav audio (+anim sync & --autofix), .glb 3D sub-mesh hotspots, .png/.jpg textures, and .json clips')
    commands.add_parser('forensics',help='Multi-archetype, multi-style action & animation forensics (--scaffold, --autofix, --compact, --html)')
    commands.add_parser('silhouette',help='Multi-style visual, silhouette, outline, accent, key-light & GLB gate (--compact, --proof-out)')
    commands.add_parser('contact-sheet',help='Render 6-panel 3D PBR diagnostic contact-sheet PNG from a .glb')
    commands.add_parser('preflight',help='One-command fast agent preflight (GLB + 4-panel silhouette + strip + action forensics + audio sync)')
    commands.add_parser('catalog')
    preview=commands.add_parser('plan',help='preview department handoffs without creating a task')
    preview.add_argument('request')
    preview.add_argument('--roles',nargs='+',choices=HINTS)
    hw=commands.add_parser('hardware')
    for field in ('fps','vram-mib','ram-mib','workers'):
        hw.add_argument('--'+field,type=int)
    task=commands.add_parser('task')
    task.add_argument('request')
    task.add_argument('--maker',required=True)
    task.add_argument('--gap',action='store_true')
    task.add_argument('--compact',action='store_true',help='Emit <180-token dispatch summary instead of full context pack')
    group=task.add_mutually_exclusive_group()
    group.add_argument('--only',nargs='+')
    group.add_argument('--milestone',action='store_true')
    for cmd in (init,task):
        cmd.add_argument('--roles',nargs='+')
    for action in ('show','review','finish','gap','grade'):
        cmd=commands.add_parser(action)
        cmd.add_argument('id')
        if action=='review':
            cmd.add_argument('--integration',default='')
        if action=='grade':
            cmd.add_argument('skill')
            cmd.add_argument('--verdict',choices=('pass','fail','no'),required=True)
        if action in ('review','grade'):
            for field in ('reviewer','evidence','check'):
                cmd.add_argument('--'+field,required=True)
        if action=='gap':
            group=cmd.add_mutually_exclusive_group()
            group.add_argument('--rule')
            group.add_argument('--dismiss')
    args=p.parse_args()
    if s.IN_GAME and args.action in ('setup','sync','sync-all'):
        raise ValueError('This game has its own copy of the brain. Run: python brain.py')
    if args.action=='catalog':
        from harness.context import catalog
        print(catalog())
        print('Production Coordinator | agents/DEPARTMENTS.md')
        for lead,team in coordinator.profiles().items():
            print(lead+': '+', '.join(team['profiles']))
        return
    if args.action=='sync-all':
        return sync_all(args.prune_missing)
    if args.action=='brief':
        b_root = Path(args.project_dir).resolve()
        try:
            b_root = s.project(args.project_dir)
        except Exception:
            pass
        info = build_brief(args.request, root=b_root, roles=args.roles)
        print(json.dumps(info, separators=(',', ':')) if args.json else format_brief(info))
        return
    if args.action=='plan':
        link=s.linked(Path.cwd())
        roles=args.roles or route(args.request,link['roles'] if link else ['gameplay'])
        print(coordinator.render(coordinator.plan(args.request,roles)))
        return
    if args.action=='setup' and args.init_git:
        target=Path(args.project_dir).resolve(strict=True)
        if target.is_relative_to(s.ROOT) or s.ROOT.is_relative_to(target):
            raise ValueError('The game and hub must be separate')
        current=subprocess.run(['git','-C',str(target),'rev-parse','--git-dir'],capture_output=True)
        if current.returncode:
            subprocess.run(['git','-C',str(target),'init','-q'],check=True)
    root=s.project(getattr(args,'project_dir','.'))
    if args.action=='setup':
        return setup(root,args)
    if args.action=='sync':
        ns=argparse.Namespace(
            engine=None,version=None,style=None,genre=None,perspective=None,
            implementation=None,roles=None,profile=None,no_agents=False,
            scaffold=args.scaffold,refresh_agents=True,
        )
        return setup(root,ns)
    link=s.linked(root)
    if s.IN_GAME and not link:
        raise ValueError('Fill in Engine, Version and Style at the top of GAME.md first')
    if not s.IN_GAME and (not link or Path(s.git(root,'config','--local','--get','gameknowledge.hub')).resolve()!=s.ROOT):
        raise ValueError('Run setup from the intended hub')
    if args.action=='doctor':
        cmd=[sys.executable,'-B',str(s.ROOT/'harness/doctor.py'),'--project-dir',str(root)]
        if not args.full:
            cmd.append('--incremental')
        if args.json:
            cmd.append('--json')
        proc=subprocess.run(cmd,text=True)
        if proc.returncode:
            raise SystemExit(proc.returncode)
        return
    if args.action=='recommend':
        cmd=[sys.executable,'-B',str(s.ROOT/'harness/doctor.py'),'--recommend',args.request,'--project-dir',str(root)]
        if args.json:
            cmd.append('--json')
        subprocess.run(cmd,check=True,text=True)
        return
    if args.action=='hardware':
        print('Host:',hardware(),'Project limits:',budget(root,args))
        return
    if args.action=='task':
        return start(root,link,args)
    folder,state=load_task(root,args.id)
    if args.action=='gap':
        return queue_gap(root,link,args,folder,state)
    if args.action=='grade':
        if state['gap']:
            raise ValueError('Unresolved skill gap')
        path=folder/'audit.json'
        audit=s.read(path)
        _,known=skill_gate.skills()
        known.update(skill_gate.standard())
        if args.skill not in known or args.skill not in skill_gate.judge(audit,known,state['scope']):
            raise ValueError('Skill outside task scope')
        verdict=dict(verdict=args.verdict,why=args.evidence,check=args.check,checked_by=args.reviewer)
        problem=skill_gate.wrong(verdict,state['maker'])
        if problem or not args.reviewer.strip() or args.reviewer.strip().casefold()==state['maker'].strip().casefold():
            raise ValueError(problem or 'Independent reviewer required')
        audit['verdicts'][args.skill]=verdict
        s.dump(path,audit)
        print('Verdict recorded. Independent review still required.')
        return
    if args.action=='show':
        if 'plan' in state:
            print(coordinator.render(state['plan']))
        print('Task:',state['request'],'Audit:',folder/'audit.json')
        if state['gap']:
            raise ValueError('Unresolved skill gap')
        version,known=skill_gate.skills()
        known.update(skill_gate.standard())
        verdicts=skill_gate.judge(s.read(folder/'audit.json'),known,state['scope'])
        pending=[k for k,(status,_) in verdicts.items() if status not in ('pass','no')]
        for key in pending[:10]:
            print(key,known.get(key,{}).get('verification_check','Check the skill guide'))
        print(len(pending),'pending. Run',s.GDK,'finish',args.id,'to verify independent review.')
        return
    return verify(root,link,args,folder,state)


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,subprocess.CalledProcessError) as exc:
        sys.exit('NOT FINISHED: '+str(exc))
