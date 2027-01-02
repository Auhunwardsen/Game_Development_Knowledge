"""Attach an existing independent game repository without replacing any game files."""
import argparse
import json
import os
from pathlib import Path
from harness import studio as s
from tools.install_hooks import install


def attach(root,settings,moved_from=None):
    root = s.project(root)
    existing = s.linked(root)
    if existing and any(existing.get(k)!=v for k,v in settings.items()):
        raise ValueError('link already exists with different settings')
    link = existing or s.validate(dict(schema=1,hub='gameknowledge.hub',**settings))
    registry = s.read(s.REGISTRY,[])
    if not isinstance(registry,list) or not all(isinstance(x,str) for x in registry):
        raise ValueError('invalid projects.json')
    if moved_from:
        previous = Path(moved_from).resolve()
        if previous.exists() or not existing or previous not in [Path(x).resolve() for x in registry]:
            raise ValueError('expected existing link and a missing, registered old game directory')
        registry = [x for x in registry if Path(x).resolve()!=previous]
    if s.git(root,'ls-files','--',s.INBOX):
        raise ValueError('tracked inbox. Follow the inbox migration in docs/OLD_GAME_LINK.md before reattaching')
    if not s.inbox_private(root):
        ignore = root/'.gitignore'
        if ignore.is_symlink() or ignore.resolve().parent != root:
            raise ValueError('redirected .gitignore')
        with ignore.open('ab') as out:
            out.write(b'\n/GDK_INBOX.md\n')
        if not s.inbox_private(root):
            raise ValueError('could not protect local inbox')
    if (root/s.INBOX).exists():
        list(s.candidates(root,link))
    install(root,link.get('profile'))
    s.git(root,'config','--local','gameknowledge.hub',str(s.ROOT))
    files = {s.LINK:json.dumps(link,indent=2)+'\n', s.INBOX:'# Reusable lessons\n',
             'AGENTS.md':"""# Attached game
Locate the hub using git config --local --get gameknowledge.hub. Verify the hub location and read its AGENTS.md and agents/ROUTING.md.
If git gdk is installed, run git gdk task "<request>" --maker NAME from the game.
Require independent review and git gdk finish ID before reporting completion.
List all agent, role and skill paths with python -B harness/context.py --catalog.
Use Python 3.11+ (python3 on Unix). Choose one or two task specialties with --roles after the task.
From that hub run python -B harness/context.py "<task>" --project-dir "<game root>".
Read the link, planned scope and current style approval. Check MCP and Git read-only first.
Read HANDOFF.md in this game first if it exists. Rewrite it before you stop, for the next agent: now, next, blocked, watch out.
The hub's python tools/handoff.py new "<game root>" starts one.
Wait for approval before editing. Never edit the hub during game work.
Append reusable findings locally to GDK_INBOX.md as - [scope] observation -> rule.
Run the milestone hook on completion. Report blocked evidence explicitly.
"""}
    for name,text in files.items():
        if not (root/name).exists():
            with (root/name).open('x',encoding='utf8',newline='\n') as out:
                out.write(text)
    if root not in [Path(x).resolve() for x in registry]:
        registry.append(str(root))
    if registry!=s.read(s.REGISTRY,[]):
        s.dump(s.REGISTRY,registry)
    return link


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir',required=True)
    for field in ('engine','version','genre','perspective','implementation','style','profile'):
        parser.add_argument('--'+field)
    parser.add_argument('--moved-from')
    parser.add_argument('--roles',nargs='+')
    args = vars(parser.parse_args())
    root = args.pop('project_dir')
    previous = args.pop('moved_from')
    try:
        result = attach(root,{k:v for k,v in args.items() if v},previous)
        print('From the hub, run python -B harness/context.py --catalog for agents, roles and skills.')
        print('Attached',result['engine'],result['version'],result['style'])
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
