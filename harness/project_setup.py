"""Portable game detection and project-scoped agent entry points."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys

from harness import studio as s, coordinator

ENGINE_GITIGNORES = {
    'ue5': '/Binaries/\n/DerivedDataCache/\n/Intermediate/\n/Saved/\n*.VC.db\n*.opensdf\n*.sdf\n*.sln\n/GDK_INBOX.md\n',
    'godot': '/.godot/\n/android/\n*.import.tmp\n/GDK_INBOX.md\n',
    'unity': '/[Ll]ibrary/\n/[Tt]emp/\n/[Oo]bj/\n/[Bb]uild/\n/[Bb]uilds/\n/[Ll]ogs/\n/UserSettings/\n/GDK_INBOX.md\n',
    'custom': '/build/\n/dist/\n/GDK_INBOX.md\n',
}


def _resolve_ue_guid(guid):
    local = s.H / 'local-private/engine_versions.json'
    if not local.is_file():
        return None
    try:
        bindings = json.loads(local.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return None
    mapped = bindings.get(str(guid))
    return str(mapped) if mapped and re.fullmatch(r'5\.\d+(?:\.\d+)?', str(mapped)) else None


def _portable_python():
    exe = Path(sys.executable).as_posix()
    if '/.gemini/tasks/' in exe.replace('\\', '/'):
        return 'python' if os.name == 'nt' else 'python3'
    return exe


def detect(root, engine=None, version=None):
    candidates = [('ue5', p) for p in root.glob('*.uproject')]
    for kind, name in [('godot','project.godot'), ('unity','ProjectSettings/ProjectVersion.txt'),
                       ('custom','gdk-engine.json')]:
        if (root/name).is_file():
            candidates.append((kind,root/name))
    if engine:
        candidates = [item for item in candidates if item[0] == engine]
    if len(candidates)>1:
        raise ValueError('Ambiguous engine markers. Select --engine or use a single project root.')
    if not candidates:
        if any((root/name).is_file() for name in ('project.godot','ProjectSettings/ProjectVersion.txt','gdk-engine.json')) or list(root.glob('*.uproject')):
            raise ValueError('Engine conflicts with project metadata')
        if not engine or not version:
            raise ValueError('No engine marker. Specify --engine and --version.')
        return engine,version
    kind,path = candidates[0]
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError('Redirected engine metadata')
    text = path.read_text(encoding='utf-8-sig')
    if kind in ('ue5','custom'):
        meta = json.loads(text)
        if not isinstance(meta,dict):
            raise ValueError('Invalid engine metadata')
        found = meta.get('EngineAssociation' if kind=='ue5' else 'version')
        if kind=='ue5' and not re.fullmatch(r'5\.\d+(?:\.\d+)?',str(found)):
            found = _resolve_ue_guid(found)
    else:
        pattern = (r'^\s*m_EditorVersion:\s*(\S+)' if kind=='unity' else
                   r'^\s*config/features\s*=\s*PackedStringArray\(\s*"(\d+\.\d+(?:\.\d+)?)"')
        match = re.search(pattern,text,re.M)
        found = match[1] if match else None
    if not version and not found:
        raise ValueError('Engine version unavailable. Supply --version (or map Unreal GUID in harness/local-private/engine_versions.json).')
    if found and version and found!=version and not (kind in ('ue5','godot') and version.startswith(str(found)+'.')):
        raise ValueError('Specified version conflicts with project metadata')
    return kind,version or found


def hardware():
    info = {'logical_cpus':os.cpu_count(), 'ram_mib':None, 'gpu_vram_mib':None}
    try:
        if sys.platform=='win32':
            import ctypes
            data = (ctypes.c_ulonglong*8)()
            data[0] = ctypes.sizeof(data)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(data)):
                info['ram_mib'] = data[1]//2**20
        else:
            info['ram_mib'] = os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')//2**20
    except (AttributeError,ValueError,OSError):
        pass
    try:
        output = subprocess.check_output(['nvidia-smi','--query-gpu=memory.total','--format=csv,noheader,nounits'],
                                         stderr=subprocess.DEVNULL,text=True,timeout=3)
        info['gpu_vram_mib'] = [int(x) for x in output.splitlines()] or None
    except (OSError,ValueError,subprocess.SubprocessError):
        pass
    return info


def pointers():
    guide = ('Use the trusted hub from `git config --local --get gameknowledge.hub`. '
             'Read its AGENTS.md and agents/ROUTING.md. Paths below are hub-relative. '
             'Run `git gdk catalog`, `git gdk brief "request"` (minimum-token dispatch), `git gdk locate "query"`, `git gdk inspect <file> --compact`, `git gdk studio`, `git gdk preflight --compact`, and `git gdk task "request" --maker NAME --compact` from the game. '
             'Read HANDOFF.md in this game first if it exists, and rewrite it before you stop. '
             'Honor the project and approval rules. Never edit the hub. '
             'Only report completion after independent review and a successful `git gdk finish ID`.\n')
    for path in ('CLAUDE.md','GEMINI.md','.github/copilot-instructions.md'):
        yield path,guide
    for file in sorted(s.ROOT.glob('skills/*/SKILL.md')):
        name = 'gdk-'+file.parent.name
        header = file.read_text(encoding='utf8').split('---',2)[1]
        desc = re.search(r'^description: (.+)',header,re.M)[1]
        body = f'---\nname: {name}\ndescription: {json.dumps(desc)}\n---\n\n'+guide
        body += f"Read `{file.relative_to(s.ROOT).as_posix()}` and resolve references from that directory.\n"
        for folder in ('.agents','.claude','.gemini','.github'):
            yield f'{folder}/skills/{name}/SKILL.md',body
    # Curator work belongs in the hub, never in a game's worker definitions.
    for path in sorted(s.ROOT.glob('agents/roles/*.md'))+[s.ROOT/'agents/specialists/technical-artist.md']:
        if path.stem in ('retrain-curator','unreal-cpp-multiplayer'):
            continue
        name = 'gdk-'+path.stem
        desc = 'Game development '+path.stem.replace('-',' ')
        body = 'Follow `'+path.relative_to(s.ROOT).as_posix()+'` in the hub. '+guide
        yield from agent_files(name,desc,body,path.stem=='qa-grader')
    yield from agent_files('gdk-production-coordinator','Plan cross-department dependencies',
                           'Locate the trusted hub with git config --local --get gameknowledge.hub. '
                           'Read agents/DEPARTMENTS.md and docs/INTEGRATION_CONTRACT.md. '
                           'Preview with git gdk plan "request". Assign only relevant profiles. '
                           'Never self-approve or change game files.',True)
    for lead,team in coordinator.profiles().items():
        if team['role']=='retrain-curator':
            continue
        name='gdk-'+lead.lower().replace(' ','-')
        role=team['role']
        location='agents/specialists' if role=='technical-artist' else 'agents/roles'
        body=(f'Read the {lead} section of agents/DEPARTMENTS.md and {location}/{role}.md. '
              f'Use skills/{team["skill"]}/SKILL.md and docs/INTEGRATION_CONTRACT.md. '
              'Coordinate only assigned checks. '+guide)
        readonly=role=='qa-grader'
        if readonly:
            body=body.split('Run `git gdk catalog')[0]+'Return evidence to the reviewer.'
        yield from agent_files(name,lead,body,readonly)


def agent_files(name,desc,body,readonly):
    if readonly:
        body=body.split('Run `git gdk catalog')[0]
        body='Read only. Never edit files or approve your own work. '+body
    md = f'---\nname: {name}\ndescription: {desc}\n---\n\n'+body
    yield f'.claude/agents/{name}.md',md
    yield f'.gemini/agents/{name}.md',md
    yield f'.github/agents/{name}.agent.md',md
    toml = f'name = "{name}"\ndescription = "{desc}"\ndeveloper_instructions = {json.dumps(body)}\n'
    if readonly:
        toml += 'sandbox_mode = "read-only"\n'
    yield f'.codex/agents/{name}.toml',toml


def _is_managed_pointer(rel_path):
    parts = Path(rel_path).parts
    return len(parts) >= 3 and parts[-1].startswith('gdk-') or (len(parts) >= 3 and parts[-2].startswith('gdk-'))


def _scaffold_starter_files(root, link):
    ignore = root / '.gitignore'
    if not ignore.exists():
        ignore.write_text(ENGINE_GITIGNORES.get(link['engine'], ENGINE_GITIGNORES['custom']), encoding='utf8', newline='\n')
    if link['engine'] == 'ue5':
        for folder in ('Content', 'Config'):
            (root / folder).mkdir(exist_ok=True)
    style_doc = root / 'STYLE_GUIDE.md'
    if not style_doc.exists():
        engine_label = f"UE {link['version']}" if link['engine'] == 'ue5' else f"{link['engine']} {link['version']}"
        profile_hint = {'hd2d': 'pixel_hd2d', '2d': 'pixel_hd2d', 'voxel': 'retro_lowpoly'}.get(link['style'], 'stylized')
        style_doc.write_text(
            f"# Style Guide ({root.name})\n\n"
            f"Engine: {engine_label}\n"
            f"Style: {link['style']}\n"
            f"Style Profile: {profile_hint}\n\n"
            "## Visual & Audio Pillars\n"
            "- Core palette & materials: define 3-5 primary swatches and surface rules.\n"
            "- Proportions & silhouette: readable at gameplay camera distance without relying on color alone.\n"
            "- Feel & pacing: tier-2 craft heuristics remain non-blocking advisories under your chosen style_profile.\n",
            encoding='utf8',
            newline='\n',
        )


def setup(root,args):
    from attach_game import attach
    existing = s.linked(root)
    fields = ('engine','version','style','genre','perspective','implementation','roles','profile')
    settings = {k:getattr(args,k) for k in fields if getattr(args,k,None)}
    if not existing:
        kind,version = detect(root,getattr(args,'engine',None),getattr(args,'version',None))
        settings.update(engine=kind,version=version)
        for key in ('style','genre','perspective','implementation'):
            settings.setdefault(key,'unspecified')
        settings.setdefault('roles',['gameplay'])
    elif any((root/name).exists() for name in ('project.godot','ProjectSettings/ProjectVersion.txt','gdk-engine.json')) or list(root.glob('*.uproject')):
        detect(root,existing['engine'],existing['version'])
    alias = '!'+shlex.join([_portable_python(),'-B',(s.ROOT/'gdk.py').as_posix()])
    previous = subprocess.run(['git','-C',str(root),'config','--get','alias.gdk'],capture_output=True,text=True)
    if previous.returncode==0 and previous.stdout.strip()!=alias:
        managed = subprocess.run(['git','-C',str(root),'config','--local','--get','gameknowledge.managedAlias'],
                                 capture_output=True,text=True)
        if managed.returncode or previous.stdout.strip()!=managed.stdout.strip():
            raise ValueError('Existing git gdk alias belongs to the user')
    if (root/'AGENTS.md').is_symlink():
        raise ValueError('Redirected AGENTS.md')
    no_agents = getattr(args, 'no_agents', False)
    refresh_agents = getattr(args, 'refresh_agents', False)
    scaffold = getattr(args, 'scaffold', False)
    files = [] if no_agents else list(pointers())
    for name,_ in files:
        path=root/name
        if any(p.is_symlink() for p in [path,*path.parents] if p.is_relative_to(root)):
            raise ValueError('Redirected agent path '+name)
        if any(p.exists() and not p.is_dir() for p in path.parents if p.is_relative_to(root)):
            raise ValueError('Invalid agent directory '+name)
    # Fill only previously unspecified metadata, never replace an existing choice.
    pending={}
    if existing:
        for field in ('style','genre','perspective','implementation'):
            if existing.get(field)=='unspecified' and field in settings:
                pending[field]=settings.pop(field)
        if not existing.get('profile') and 'profile' in settings:
            pending['profile']=settings.pop('profile')
        s.validate(dict(existing,**pending))
    if scaffold and not existing:
        # Pre-create engine .gitignore before attach() appends /GDK_INBOX.md if needed
        ignore = root / '.gitignore'
        if not ignore.exists():
            ignore.write_text(ENGINE_GITIGNORES.get(settings['engine'], ENGINE_GITIGNORES['custom']), encoding='utf8', newline='\n')
    link = attach(root,settings)
    if pending:
        link.update(pending)
        s.dump(root/s.LINK,link)
    if scaffold:
        _scaffold_starter_files(root, link)
    for key in ('alias.gdk','gameknowledge.managedAlias'):
        s.git(root,'config','--local',key,alias)
    refreshed = 0
    for name,text in files:
        path=root/name
        if path.exists():
            if refresh_agents and path.is_file() and _is_managed_pointer(name):
                if path.read_bytes() != text.encode('utf8'):
                    s.atomic(path, text)
                    refreshed += 1
                continue
            if not path.is_file() or path.read_bytes()!=text.encode():
                print('Preserved existing',name)
            continue
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x',encoding='utf8',newline='\n') as out:
            out.write(text)
    extra = f' | refreshed {refreshed} pointers' if refresh_agents else ''
    print('Attached',link['engine'],link['version'],'| git gdk catalog | git gdk recommend | git gdk doctor'+extra)
