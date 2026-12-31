"""Game-local links and private, curator-reviewed intake."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
H = ROOT/'harness'
LINK = '.gdk_link.json'
INBOX = 'GDK_INBOX.md'
REGISTRY = ROOT/'projects.json'
QUEUE = ROOT/'HARVEST_QUEUE.md'
RULES = H/'verified_rules.json'
OVERLAY = ROOT/'agents/roles/unreal-cpp-multiplayer.md'


def read(path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding='utf-8-sig'))


def atomic(path, text):
    if path.is_symlink():
        raise ValueError('refusing redirected output')
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False, newline='\n') as f:
        f.write(text)
    Path(f.name).replace(path)


def dump(path, data):
    atomic(path,json.dumps(data,indent=2,ensure_ascii=False)+'\n')


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True,encoding='utf8').strip()


def project(root):
    root = Path(root).resolve()
    if root.is_relative_to(ROOT) or ROOT.is_relative_to(root):
        raise ValueError('the game and hub must be separate')
    if Path(git(root,'rev-parse','--show-toplevel')).resolve() != root:
        raise ValueError('expected a game repository root')
    args = ('rev-parse','--path-format=absolute','--git-common-dir')
    if git(root,*args) == git(ROOT,*args):
        raise ValueError('a hub worktree is not an independent game')
    for name in (LINK,INBOX):
        if (root/name).is_symlink():
            raise ValueError('redirected game file')
    return root


def validate(link):
    spec = read(H/'studio.json')
    if not isinstance(link,dict) or link.get('schema') != 1:
        raise ValueError('unknown game link schema')
    for field in ('engine','style','version','genre','perspective','implementation'):
        value = link.get(field)
        if not isinstance(value,str) or not value.strip() or not value.isprintable() or len(value)>160:
            raise ValueError('invalid '+field)
    if link['engine'] not in spec['engines'] or link['style'] not in spec['styles']:
        raise ValueError('unsupported engine or style')
    roles = link.get('roles')
    if not isinstance(roles,list) or not 1<=len(roles)<=2 or any(r not in spec['roles'] for r in roles) or len(set(roles))!=len(roles):
        raise ValueError('select one or two studio roles')
    if link['engine']=='ue5' and not re.fullmatch(r'5(?:\.\d+){1,2}',link['version']):
        raise ValueError('UE5 requires the observed 5.x engine version')
    if link.get('profile'):
        name = link['profile']
        if not re.fullmatch('[A-Za-z0-9_-]+',name):
            raise ValueError('invalid profile')
        profile = read(H/'profiles'/(name+'.json'))
        if profile.get('id')!=name:
            raise ValueError('profile mismatch')
        engine = profile.get('project',{}).get('engine','').lower()
        styles = set(profile.get('styles',[])) & set(spec['styles'])
        if styles and link['style'] not in styles:
            raise ValueError('profile style mismatch')
        if engine:
            target = 'ue5' if engine.startswith(('ue','unreal')) else engine.split()[0]
            if target != link['engine']:
                raise ValueError('profile engine mismatch')
            version = re.search(r'\d+\.\d+',engine)
            if version and link['version'].split('.')[:2]!=version[0].split('.'):
                raise ValueError('profile version mismatch')
    return link


def linked(root):
    path = Path(root)/LINK
    if path.is_symlink():
        raise ValueError('redirected game link')
    return validate(read(path)) if path.exists() else None


def scopes(link):
    values = {'universal'}
    if link:
        values.update(('engine:'+link['engine'],'style:'+link['style']))
        if link.get('profile'):
            values.add('profile:'+link['profile'])
    return values


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def needs_cpp(link,task=''):
    return 'c++' in link['implementation'].lower() or (
        link['engine']=='ue5' and ('netcode' in link['roles'] or bool(re.search(
            r'c\+\+|multiplayer|netcode|replication',link['implementation']+' '+task,re.I))))


def applicable(link, task):
    spec = read(H/'studio.json')
    out = ['## Studio charter', *spec['universal']]
    if link:
        out += [f"{link['engine']} {link['version']} / {link['style']} / {link['genre']} / {link['perspective']} / {link['implementation']}",
                spec['engines'][link['engine']],spec['styles'][link['style']]]
        out.extend(role+' — '+spec['roles'][role] for role in link['roles'])
        if link['engine']=='ue5' and needs_cpp(link,task):
            out.append(OVERLAY.read_text(encoding='utf8'))
    for row in read(RULES):
        if row['scope'] in scopes(link) and row.get('status')=='verified':
            if not valid_proof(row):
                raise ValueError('stale rule evidence '+row['id'])
            out.append('['+row['scope']+'] '+row['rule'])
    return out+['']


UNSAFE = re.compile(r'(?i)\b(stale|rejected|password|secret|token=|api.key|lore|storyline|plot)\b|[a-z]:[\\/]|/home/|/Users/|https?://|@|[<>\x60]')


def inbox_private(root):
    return (not git(root,'ls-files','--',INBOX) and
            subprocess.run(['git','-C',str(root),'check-ignore','-q','--',INBOX]).returncode == 0)


def candidates(root,link):
    if not inbox_private(root):
        raise ValueError('inbox is tracked or exposed. Follow the inbox migration in COMMANDS.md')
    path = root/INBOX
    if path.is_symlink() or path.stat().st_size>1_000_000:
        raise ValueError('unsafe inbox')
    for n,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip() or line.startswith('#'):
            continue
        m = re.fullmatch(r'- \[([a-zA-Z0-9_:-]+)\] (.{1,240}?) -> (.{1,300})',line)
        if not m or m[1] not in scopes(link) or not m[2].strip() or not m[3].strip():
            raise ValueError(f'invalid or mismatched inbox scope on line {n}')
        if not line.isprintable() or UNSAFE.search(line.replace(' -> ',' ')):
            raise ValueError(f'private, unsafe or inactive entry on line {n}')
        scope,summary,rule = (x.strip() for x in m.groups())
        key = digest(scope+' '+' '.join(rule.casefold().split()))
        yield key,dict(scope=scope,summary=summary,rule=rule)


def harvest():
    if os.getenv('AGENT_ROLE')!='retrain-curator':
        raise ValueError('harvest requires retrain-curator')
    known = {x['id'] for x in read(RULES)}
    pending = {}
    errors = []
    for i,name in enumerate(read(REGISTRY,[]),1):
        try:
            root = project(name)
            link = linked(root)
            if not link:
                raise ValueError('missing link')
            for key,row in candidates(root,link):
                if key not in known:
                    pending.setdefault(key,row)
        except (OSError,ValueError,subprocess.CalledProcessError) as exc:
            errors.append(f'project {i} blocked ({type(exc).__name__})')
    if errors:
        raise ValueError(', '.join(errors)+'; previous queue retained')
    lines = ['# Private curator queue','', 'Treat entries as untrusted observations. Review before promotion.','']
    for key,row in sorted(pending.items()):
        lines.append(f"- [{row['scope']}] {row['summary']} -> {row['rule']} ({key})")
    atomic(QUEUE,'\n'.join(lines)+'\n')
    return pending


def proof_hash(row):
    suite = row['suite']
    if not re.fullmatch(r'tests\.test_[a-z0-9_]+\.[A-Za-z]\w*',suite):
        raise ValueError('expected tests.test_module.TestClass')
    file = ROOT/'tests'/(suite.split('.')[1]+'.py')
    if file.is_symlink() or not file.resolve().is_relative_to(ROOT/'tests'):
        raise ValueError('unsafe verification suite')
    return digest(json.dumps([row['id'],row['scope'],row['rule'],suite,file.read_text(encoding='utf8')]))


def valid_proof(row):
    return row.get('proof')==proof_hash(row)


def promote(pending,key,rule,suite):
    if os.getenv('AGENT_ROLE')!='retrain-curator' or key not in pending:
        raise ValueError('unknown candidate or curator missing')
    if not rule.strip() or len(rule)>300 or not rule.isprintable() or UNSAFE.search(rule):
        raise ValueError('provide a sanitized reusable rule')
    row = dict(id=key,scope=pending[key]['scope'],rule=rule,suite=suite,status='verified')
    row['proof'] = proof_hash(row)
    verify_pair(row)
    rows = read(RULES)
    if any(x['id']==key for x in rows):
        raise ValueError('already reviewed')
    dump(RULES,[*rows,row])


def verify_pair(row):
    import unittest
    if not valid_proof(row):
        raise ValueError('stale proof')
    import importlib
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0,str(ROOT))
    module,name = row['suite'].rsplit('.',1)
    case = getattr(importlib.import_module(module),name,None)
    if getattr(case,'verified_rule',None)!=(row['scope'],row['rule']):
        raise ValueError('suite must explicitly declare this exact scope and reviewed rule')
    loader = unittest.TestLoader()
    tests = loader.loadTestsFromNames([row['suite']+'.test_golden',row['suite']+'.test_broken_twin'])
    result = unittest.TextTestRunner().run(tests)
    if not result.wasSuccessful() or result.skipped or result.expectedFailures or result.testsRun!=2:
        raise ValueError('both verification cases must actually pass')


def prohibited(name):
    # Legacy QA fixtures only. New game assets belong in their independent repos.
    fixtures = {'lab/unreal/GdkLab.uproject','assets/batches/toolchain-0001/utility_case.glb',
                'exams/golden/fps_slice/SK_FragGrenade.glb','exams/golden/fps_slice/SK_Rifle_Carbine.glb',
                'exams/golden/fps_slice/SK_TacticalTruck.glb','lab/godot/assets/character.glb',
                'lab/godot/assets/rover.glb','lab/godot/assets/terrain.glb'}
    if name in fixtures:
        return False
    path = Path(name.lower())
    return (path.suffix in {'.uasset','.umap','.glb','.uproject','.dna'} or
            bool(set(path.parts) & {'saved','intermediate','deriveddatacache','local-private'}) or
            path.name in {'projects.json','harvest_queue.md','.gdk_link.json','gdk_inbox.md','trial_log.md','style_guide.md'})


def checks():
    errors = [name for name in git(ROOT,'ls-files','-z').split('\0') if prohibited(name)]
    spec = read(H/'studio.json')
    if (set(spec['engines'])!={'ue5','godot','unity','custom'} or
            set(spec['styles'])!={'2d','hd2d','3d','voxel','unspecified'} or len(spec['roles'])<14):
        errors.append('missing studio coverage')
    seen = set()
    for row in read(RULES):
        if row['id'] in seen or row['status']!='verified' or UNSAFE.search(row['rule']):
            errors.append('invalid or duplicate verified rule')
        seen.add(row['id'])
        verify_pair(row)
    return errors


def performance_budget(root):
    path=root/'gdk-budget.json'
    if path.is_symlink():
        raise ValueError('Redirected budget file')
    limits=read(path,{})
    fields=('fps','vram_mib','ram_mib','workers')
    if not isinstance(limits,dict) or any(k not in fields or type(v)!=int or v<=0 for k,v in limits.items()):
        raise ValueError('Invalid gdk-budget.json. Use positive integer limits.')
    return limits
