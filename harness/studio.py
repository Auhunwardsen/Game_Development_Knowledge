"""Game-local links and private, curator-reviewed intake."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
H = ROOT/'harness'
LINK = '.gdk_link.json'
LESSONS = 'LESSONS.md'
IN_GAME = ROOT.name == '.brain' # this is the copy that brain.py put into a game
INBOX = LESSONS if IN_GAME else 'GDK_INBOX.md'
GAME = 'GAME.md'
GDK = 'python .brain/gdk.py' if IN_GAME else 'git gdk' # how an agent here calls the commands
ARRIVED = ROOT/'lessons/inbox'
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
    if IN_GAME and root != ROOT.parent:
        raise ValueError('this copy of the brain belongs to the game around it')
    if not IN_GAME and (root.is_relative_to(ROOT) or ROOT.is_relative_to(root)):
        raise ValueError('the game and hub must be separate')
    if Path(git(root,'rev-parse','--show-toplevel')).resolve() != root:
        raise ValueError('expected a game repository root')
    args = ('rev-parse','--path-format=absolute','--git-common-dir')
    if not IN_GAME and git(root,*args) == git(ROOT,*args):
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


def settings(root):
    """The choices a game keeps in the first lines of its own GAME.md, or None while the engine is open."""
    path = Path(root)/GAME
    if path.is_symlink():
        raise ValueError('redirected GAME.md')
    if not path.is_file():
        return None
    text = re.sub(r'<!--.*?-->','',path.read_text(encoding='utf-8-sig'),flags=re.S).split('\n## ')[0]
    found = {k.lower():v.strip() for k,v in re.findall(r'^(Engine|Version|Style|Genre|Perspective|Implementation|Roles):[ \t]*(.*)$',text,re.M|re.I)}
    engine = found.get('engine','').lower()
    if engine in ('','unspecified'):
        return None
    link = {k:found.get(k) or 'unspecified' for k in ('version','style','genre','perspective','implementation')}
    link.update(schema=1,engine=engine,style=link['style'].lower(),roles=found.get('roles','gameplay').replace(',',' ').split())
    try:
        return validate(link)
    except ValueError as exc:
        raise ValueError('GAME.md: '+str(exc)) from exc


def private_names(root):
    """Words that must not leave the game: its folder name and the names listed in GAME.md."""
    path = Path(root)/GAME
    text = path.read_text(encoding='utf-8-sig') if path.is_file() else ''
    title = re.search(r'^# (.+)$',text,re.M)
    listed = ','.join(re.findall(r'^Private names:(.*)$',text,re.M|re.I))
    title = [n for n in (Path(root).resolve().name,title[1] if title else '') if len(n.strip())>2]
    return {n.strip() for n in [*title,*listed.split(',')] if plain(n)}


def plain(text):
    """One spelling for BP_OldMaren, Old  Maren and old-maren, so that a name is found however it is written."""
    text = re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)',' ',unicodedata.normalize('NFKC',text))
    return ' '.join(re.sub(r'[\W_]+',' ',text).casefold().split())


def named(line,names):
    line = ' '+plain(line)+' '
    return any(f' {n} ' in line or len(n)>5 and n.replace(' ','') in line.split() for n in map(plain,names))


def linked(root):
    if IN_GAME:
        return settings(root)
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
    if IN_GAME:
        out = [line.replace('GDK_INBOX.md',INBOX) for line in out]
    for row in read(RULES):
        if row['scope'] in scopes(link) and row.get('status')=='verified' and not (IN_GAME and row.get('only_here')):
            if not valid_proof(row):
                raise ValueError('stale rule evidence '+row['id'])
            out.append('['+row['scope']+'] '+row['rule'])
    return out+['']


UNSAFE = re.compile(r'(?i)\b(password|secret|token=|api.key|lore|storyline|(story|plot) (beat|arc|twist|point|hole|line)s?)\b|[a-z]:[\\/]|/home/|/Users/|https?://|@|[<>\x60]'
                    r'|\b(content|assets|source|scenes|scripts|res:|saved|resources|prefabs|levels|maps)[\\/]+\w|\w\.(uasset|umap|uproject|tscn|tres|gd|cs|cpp|h|unity|prefab|mat|blend|fbx|glb|gltf|obj|png|jpe?g|tga|exr|psd|wav|ogg|mp3|flac)\b')
INACTIVE = re.compile(r'(?i)\b(stale|rejected)\b') # marks that the old inbox puts on a line that was dealt with


LESSON = re.compile(r'- \[([a-zA-Z0-9_:-]+)\] (.{1,240}?) -> (.{1,300})')


def lesson(line):
    m = LESSON.fullmatch(line)
    if not m or not m[2].strip() or not m[3].strip():
        return None
    scope,summary,rule = (x.strip() for x in m.groups())
    return dict(key=digest(scope+' '+' '.join(rule.casefold().split())),scope=scope,summary=summary,rule=rule)


def unsafe(line):
    return not line.isprintable() or bool(UNSAFE.search(line.replace(' -> ',' ')))


def known_scopes():
    spec = read(H/'studio.json')
    return {'universal',*('engine:'+e for e in spec['engines']),*('style:'+e for e in spec['styles'])}


def lessons(text,allowed,names=()):
    """(rows that are fit to leave a game, [(line, why not)]). Headings and comments are skipped."""
    rows,wrong = {},[]
    for line in re.sub(r'<!--.*?-->','',text,flags=re.S).splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        row = lesson(line)
        if not row:
            wrong.append((line,'write it as - [universal] what went wrong -> what to do'))
        elif row['scope'] not in allowed:
            wrong.append((line,'['+row['scope']+'] does not fit this game\'s engine or style in GAME.md'))
        elif unsafe(line):
            wrong.append((line,'holds a path, a link, a secret or a story word'))
        elif named(line,names):
            wrong.append((line,'names something that belongs to this game'))
        else:
            rows.setdefault(row['key'],row)
    return list(rows.values()),wrong


def own_brain(root):
    return (Path(root)/'.brain/VERSION.json').is_file()


def inbox_private(root):
    if IN_GAME: # LESSONS.md travels with the game; brain.py checks every line before one leaves
        return True
    return (not git(root,'ls-files','--',INBOX) and
            subprocess.run(['git','-C',str(root),'check-ignore','-q','--',INBOX]).returncode == 0)


def candidates(root,link):
    if not inbox_private(root):
        raise ValueError('inbox is tracked or exposed. Follow the inbox migration in docs/OLD_GAME_LINK.md')
    path = root/INBOX
    if path.is_symlink() or path.stat().st_size>1_000_000:
        raise ValueError('unsafe inbox')
    if IN_GAME:
        rows,_ = lessons(path.read_text(encoding='utf-8-sig'),scopes(link),private_names(root))
        yield from ((x['key'],{k:x[k] for k in ('scope','summary','rule')}) for x in rows)
        return
    for n,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        if not line.strip() or line.startswith('#'):
            continue
        row = lesson(line)
        if not row or row['scope'] not in scopes(link):
            raise ValueError(f'invalid or mismatched inbox scope on line {n}')
        if unsafe(line) or INACTIVE.search(line):
            raise ValueError(f'private, unsafe or inactive entry on line {n}')
        yield row.pop('key'),row


def arrived():
    """Lessons that games sent, and every reason a file in lessons/ is not plain lesson text."""
    rows,errors = {},[]
    for path in sorted((ROOT/'lessons').rglob('*')):
        name = path.relative_to(ROOT).as_posix()
        if path.is_dir() and not path.is_symlink() or name=='lessons/README.md':
            continue
        if path.is_symlink() or path.parent!=ARRIVED or not re.fullmatch(r'[0-9a-f]{16}\.md',path.name) or path.stat().st_size>20_000:
            errors.append(name+': only small lessons/inbox/<16 hex digits>.md files belong here')
            continue
        text = path.read_text(encoding='utf-8-sig',errors='replace')
        good,wrong = lessons(text,known_scopes())
        if any(line.strip() and line!='# Lessons from a game' and not lesson(line) for line in text.splitlines()): # a heading or comment could hide text
            wrong.append((name,'only the heading and lesson lines are allowed'))
        errors += [f'{name}: {why}' for _,why in wrong]
        rows.update({x['key']:{k:x[k] for k in ('scope','summary','rule')} for x in good})
    return rows,errors


def harvest():
    if os.getenv('AGENT_ROLE')!='retrain-curator':
        raise ValueError('harvest requires retrain-curator')
    known = {x['id'] for x in read(RULES)}
    sent,errors = arrived()
    pending = {key:row for key,row in sent.items() if key not in known}
    for i,name in enumerate(read(REGISTRY,[]),1):
        if own_brain(name): # it left the old link: its lessons come only through brain.py, after the owner's yes
            continue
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
    if IN_GAME: # the tests stay in the brain, which proved the rule before it was copied
        return True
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


ASSETS = {'.uasset','.umap','.uproject','.upk','.pak','.dna','.glb','.gltf','.fbx','.obj','.blend','.blend1','.usd','.usda','.usdc','.usdz',
          '.abc','.stl','.ply','.vdb','.ztl','.zpr','.spp','.sbs','.sbsar','.ma','.mb','.max','.bvh','.unitypackage','.prefab','.unity',
          '.tscn','.tres','.pck','.png','.jpg','.jpeg','.webp','.gif','.tga','.tif','.tiff','.bmp','.exr','.hdr','.dds','.ktx','.ktx2','.psd',
          '.kra','.ase','.aseprite','.wav','.mp3','.ogg','.flac','.aif','.aiff','.m4a','.bank','.mp4','.mov','.webm','.mkv','.avi','.zip',
          '.7z','.rar','.tgz','.gz','.ttf','.otf','.woff','.woff2'}


def prohibited(name,fixtures=None):
    """Game files belong in the game. Only the test files listed in harness/test_files.json may be here."""
    if name in (read(H/'test_files.json')['files'] if fixtures is None else fixtures):
        return False
    path = Path(name.lower())
    return (path.suffix in ASSETS or path.name.endswith('.gdk_creator.json') or
            bool(set(path.parts) & {'saved','intermediate','deriveddatacache','local-private','.brain'}) or
            path.name in {'projects.json','harvest_queue.md','.gdk_link.json','gdk_inbox.md','trial_log.md','style_guide.md','game.md','lessons.md'})


def checks():
    fixtures = set(read(H/'test_files.json')['files'])
    errors = [name+': game files belong in the game' for name in git(ROOT,'ls-files','-z').split('\0') if prohibited(name,fixtures)]
    for name,sha in read(H/'test_files.json')['files'].items(): # the same name with other content is a new file
        if (ROOT/name).is_file() and hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=sha:
            errors.append(name+': differs from the test file that was allowed')
    errors += arrived()[1]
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
