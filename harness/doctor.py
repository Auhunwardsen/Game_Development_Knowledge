"""Offline retrieval, skill evidence and project wiring audit."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import context
import gate
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from harness import proof
from approval_state import inactive

ROOT = Path(__file__).resolve().parents[1]
H = ROOT/'harness'


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


class Report:
    def __init__(self):
        self.issues = []
        self.counts = collections.Counter()

    def flag(self, code, subject, level='FAIL'):
        self.issues.append(dict(code=code,subject=str(subject),level=level))

    def result(self):
        return dict(counts=dict(self.counts),issues=self.issues,
                    ok=not any(r['level']!='WARN' for r in self.issues))


def roles(report, root=ROOT):
    routing = root/'agents/ROUTING.md'
    files = [*root.glob('agents/roles/*.md'),*root.glob('agents/specialists/*.md')]
    actual = {p.stem for p in files if p.name not in ('ROLE_TEMPLATE.md','unreal-cpp-multiplayer.md')}
    if not (root/'agents/roles/unreal-cpp-multiplayer.md').is_file():
        report.flag('MISSING_OVERLAY','UE5 C++')
    routes = set(re.findall(r'\]\((?:roles|specialists)/([\w-]+)\.md\)',routing.read_text(encoding='utf8')))
    expected = set(gate.WORKERS)|{'retrain-curator','qa-grader'}
    for name in sorted((routes ^ actual)|(expected ^ routes)):
        report.flag('ROLE_MISMATCH',name)
    for p in [routing,*sorted(files)]:
        text = p.read_text(encoding='utf8')
        for link in re.findall(r'\]\(([^):#]+)(?:#[^)]*)?\)',text):
            if not (p.parent/link).exists():
                report.flag('BROKEN_LINK',p.name+' '+link)
        for link in re.findall(r'[\x60](skills/[\w-]+/SKILL.md)[\x60]',text):
            if not (root/link).is_file():
                report.flag('BROKEN_LINK',link)


def knowledge(report):
    mapping, results, tree = proof.records()
    nodes = {n['id']:n for n in tree['nodes']}
    x = context.Index()
    ranker = context.everyday(x) or x
    weights = context.weights()
    for key, concept in sorted(x.c.items()):
        report.counts['concepts'] += 1
        if key not in nodes or any(c not in mapping for c in concept.get('exams',[])):
            report.flag('ORPHAN_CONCEPT',key)
            continue
        query = nodes[key]['title']
        if key not in context.select(ranker,query,weights,nodes):
            if key in context.choices(query,nodes,None) and context.select(ranker,key,weights,nodes)[:1]==[key]:
                report.counts['resolved_concept_choices'] += 1
            else:
                report.flag('UNREACHABLE_CONCEPT',key)
        for path in sorted(set(context.dossiers(key)) | set(concept.get('dossiers',[]))):
            if not (ROOT/path).is_file():
                report.flag('BROKEN_DOSSIER',key+' '+path)
    for rule in proof.adopted(x.P,[]):
        report.counts['lessons'] += 1
        link = mapping.get(rule.get('check'),{})
        targets = link.get('proves',[])+link.get('partly_tests',[])
        if not any(k.endswith('/'+t) for t in targets for k in nodes):
            report.flag('ORPHAN_LESSON',rule['id'])
        if rule not in [l for _,l in context.lessons(x.P,rule['when']) if l['status']=='adopted'][:4]:
            report.flag('UNREACHABLE_LESSON',rule['id'])
    refs = context.ReferenceIndex()
    if not refs.rows:
        report.flag('MISSING_REFERENCES','datasets/items')
    for row in refs.rows:
        report.counts['references'] += 1
        if 'game-dev/'+row['branch'] not in nodes:
            report.flag('ORPHAN_REFERENCE',row['id'])
        query = row['q'] if row['kind']=='fact' else row['answer']
        if row['id'] not in {r['id'] for r in refs.rank(query,4)}:
            alias = 'ref:'+str(row['id'])
            if alias in context.choices(query,{},refs) and refs.rank(alias,1)==[row]:
                report.counts['resolved_reference_choices'] += 1
            else:
                report.flag('UNREACHABLE_REFERENCE',row['id'])
    return proof.adopted(x.P,tree['nodes']),mapping,results


def edit_dates():
    """Track the last change to each JSON record, independently of its neighbors."""
    import datetime
    dates = {}
    for source, field in [('harness/playbook.json','lessons'),('training/suite/tree.json','nodes')]:
        body = (ROOT/source).read_text(encoding='utf8')
        blame = subprocess.run(['git','-C',str(ROOT),'blame','--line-porcelain','--',source],
                               capture_output=True,text=True,encoding='utf8',errors='replace')
        if blame.returncode:
            continue
        stamps = [int(t) for t in re.findall(r'^committer-time (\d+)$',blame.stdout,re.M)]
        pos = body.index('[',body.index('"'+field+'"'))+1
        decoder = json.JSONDecoder()
        line = body.count('\n',0,pos)
        while pos < len(body):
            start = pos
            while body[pos] in ' \r\n\t,':
                pos += 1
            if body[pos]==']':
                break
            line += body.count('\n',start,pos)
            row,end = decoder.raw_decode(body,pos)
            last = line+body.count('\n',pos,end)
            ts = max(stamps[line:last+1],default=0)
            if ts:
                dates[row['id']] = datetime.datetime.fromtimestamp(ts,datetime.timezone.utc).date().isoformat()
            line,pos = last,end
    return dates


def skills(report, rules, mapping, results, verify):
    groups = collections.defaultdict(list)
    dates = edit_dates()
    for rule in rules:
        try:
            errors = proof.inspect(rule,mapping,results['latest'])
        except ImportError as exc:
            report.flag('DEPENDENCY',exc,'BLOCKED')
            continue
        for error in errors:
            report.flag('UNVERIFIED_SKILL',rule['id']+' '+error)
        verified = rule.get('verified_at') or results['rounds'][-1]['date']
        edited = rule.get('updated') or rule.get('last_edit') or dates.get(rule['id'])
        if edited and verified < edited:
            report.flag('STALE_VERIFICATION',rule['id'])
        if verify and rule.get('area') and rule.get('check') in mapping:
            groups[rule['area']].append(rule)
    for area, group in sorted(groups.items()):
        try:
            for name,passed in proof.live(area,group):
                if passed:
                    report.counts['live_pass'] += 1
                else:
                    report.flag('UNVERIFIED_SKILL',name+' live fixture')
        except (ImportError,FileNotFoundError) as exc:
            for rule in group:
                report.flag('DEPENDENCY',rule['id']+' '+str(exc),'BLOCKED')
        except Exception as exc:
            detail = exc.stderr.decode(errors='replace').splitlines()[-1] if isinstance(exc,subprocess.CalledProcessError) and exc.stderr else type(exc).__name__
            report.flag('GRADER_ERROR',area+' '+detail[:250])


def retrieve(query,profile,project=None):
    cmd = [sys.executable,str(H/'context.py'),query,'--deep']
    if profile:
        cmd.extend(['--profile',profile])
    if project:
        cmd.extend(['--project-dir',str(project)])
    return subprocess.run(cmd,check=True,capture_output=True,text=True,encoding='utf8',errors='replace').stdout


def profiles(report):
    for file in sorted((H/'profiles').glob('*.json')):
        data = load(file)
        report.counts['profiles'] += 1
        try:
            out = retrieve(data['description'],file.stem)
        except subprocess.CalledProcessError:
            report.flag('PROFILE_ERROR',file.stem)
            continue
        links = re.findall(r'^game-dev/([^ ]+) -> (.*)$',out,re.M)[:8]
        if not links or any(not any(p.endswith('/SKILL.md') and (ROOT/p).is_file()
                                    for p in paths.split(', ')) for _,paths in links):
            report.flag('PROFILE_DOSSIER',file.stem)
        matched = ' '.join(k for k,_ in links).lower()
        project = data.get('project',{})
        required = project.get('core_skills',[])
        if project.get('engine'):
            required = [*required,project['engine'].split()[0].lower().replace('ue','unreal')]
        if project.get('pipeline'):
            required = [*required,'application-toolchains']
        for token in required:
            if token.lower() not in matched:
                report.flag('PROFILE_MISS',file.stem+' '+token)
        if not set(context.words(data['description']+' '+file.stem)) & set(context.words(matched)):
            report.flag('PROFILE_MISS',file.stem+' genre/style')


def project_files(root):
    import os
    skip = {'.git','.brain','brain_edits','.godot','library','temp','obj','archive','archived','history','deriveddatacache',
            'saved','intermediate','binaries','node_modules','__pycache__'}
    for parent,dirs,names in os.walk(root):
        base = Path(parent)
        dirs[:] = sorted(d for d in dirs if d.lower() not in skip and not (base/d).is_symlink()
                         and (base/d).resolve().is_relative_to(root))
        for name in sorted(names):
            path = base/name
            if not path.is_symlink() and path.suffix.lower() in ('.fbx','.glb','.json'):
                yield path


def artifact_digest(root,name):
    path = (root/name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return None
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').digest()


def project_checks(report,root,profile,incremental=False,final=False):
    root = root.resolve()
    if not root.is_dir():
        report.flag('MISSING_PROJECT',root)
        return
    config = root/'doctor_queries.json'
    suite = load(config) if config.exists() else {}
    if isinstance(suite,list):
        suite = dict(queries=suite)
    import studio
    link = studio.linked(root)
    if link:
        if link.get('profile') and any(p and p!=link['profile'] for p in (profile,suite.get('profile'))):
            report.flag('PROFILE_MISMATCH','game link')
        profile = profile or link.get('profile')
        try:
            known = {row['id'] for row in studio.read(studio.RULES) if row.get('status')=='verified'}
            report.counts['local_lessons'] = len(set(dict(studio.candidates(root,link)))-known)
        except (OSError,ValueError) as exc:
            report.flag('INVALID_INBOX',str(exc))
    profile = profile or suite.get('profile')
    spec = {}
    if profile:
        context.profile_terms(profile)
        spec = load(H/'profiles'/(profile+'.json')).get('project',{})
    elif link:
        spec = dict(engine=('UE '+link['version'] if link['engine']=='ue5' else link['engine']+' '+link['version']))
    else:
        report.flag('MISSING_PROFILE','use --profile or doctor_queries.json')
    style = root/'STYLE_GUIDE.md'
    text = style.read_text(encoding='utf8') if style.exists() else ''
    if not text:
        report.flag('MISSING_STYLE',style.name,'WARN' if studio.IN_GAME else 'FAIL')
    engine = spec.get('engine','')
    if link and not engine:
        engine = ('UE' if link['engine']=='ue5' else link['engine'])+' '+link['version']
    described = re.search(r'(?im)^\s*(?:engine|engine version)\s*:\s*([^\n]+)',text)
    if described and engine and described[1].strip().casefold()!=engine.casefold():
        report.flag('STYLE_MISMATCH','engine')
    for term in spec.get('style_terms',[])+suite.get('style_terms',[]):
        if term.casefold() not in text.casefold():
            report.flag('STYLE_MISMATCH',term)
    projects = sorted(root.glob('*.uproject'))
    if engine.lower().startswith(('ue','unreal')) and not projects:
        report.flag('MISSING_PROJECT','*.uproject')
    for p in projects:
        actual = load(p)
        version = actual.get('EngineAssociation','')
        local = H/'local-private/engine_versions.json'
        bindings = load(local) if local.exists() else {}
        version = suite.get('engine_versions',{}).get(version,bindings.get(version,version))
        if engine and version != engine and version != engine.split()[-1]:
            report.flag('ENGINE_MISMATCH' if not version.startswith('{') else 'ENGINE_UNKNOWN',version,
                        'BLOCKED' if version.startswith('{') else 'FAIL')
        enabled = {a['Name'] for a in actual.get('Plugins',[]) if a.get('Enabled')}
        plugins = set(spec.get('plugins',[])+suite.get('plugins',[]))
        plugins.update(set(spec.get('pipeline',[])) & {'Inkpot','PaperZD'})
        for key in sorted(plugins-enabled):
            report.flag('PLUGIN_MISMATCH',key)
    for name in (['Content','Config'] if projects else [])+spec.get('directories',[])+suite.get('directories',[]):
        if not (root/name).is_dir():
            report.flag('MISSING_DIRECTORY',name)
    for path in sorted((root/'Config').glob('*.ini')):
        for line in path.read_text(encoding='utf8',errors='replace').splitlines():
            key,sep,value = line.partition('=')
            value = value.strip().strip('"')
            if sep and key.strip().lower().endswith(('path','file','directory')) and value and not value.startswith(('/Game/','/Script/','/Engine/','$','(')):
                if not (root/value).exists():
                    report.flag('BROKEN_CONFIG_PATH',path.name+' '+key)
    if link and not studio.IN_GAME:
        # A teammate's clone has the link file but no local hub until reattachment.
        config_hub = subprocess.run(['git','-C',str(root),'config','--local','--get','gameknowledge.hub'],
                                    capture_output=True,text=True,encoding='utf8')
        hub = Path(config_hub.stdout.strip())
        if config_hub.returncode or not hub.is_absolute() or hub.resolve()!=ROOT:
            report.flag('AGENT_POINTER','Reattach this game from the intended hub','WARN')
    if incremental:
        return
    if link and (root/'delivery.json').exists():
        sys.path.insert(0,str(ROOT))
        from exams.studio.grade_delivery import grade
        try:
            if not grade(root)['visual_approved']:
                report.flag('DELIVERY_APPROVAL_REQUIRED','delivery.json')
        except (OSError,ValueError,KeyError,TypeError,AttributeError,ImportError) as exc:
            report.flag('INVALID_DELIVERY',str(exc),'BLOCKED')
    elif link:
        report.flag('NO_DELIVERY_EVIDENCE','motion approval pending','BLOCKED' if final else 'WARN')
    for query in suite.get('queries',[]):
        out = retrieve(query.get('prompt') or query['query'],profile,root).partition('\n')[2].casefold()
        for field,present in [('must_include',True),('must_not_include',False)]:
            for term in query.get(field,[]):
                if (term.casefold() in out)!=present:
                    report.flag('QUERY_MISMATCH',field+' '+term)
    for path in project_files(root):
        if path.suffix.lower() in ('.fbx','.glb'):
            report.flag('RAW_BINARY',path.relative_to(root),'WARN')
        if path.name not in ('jobs.json','approvals.json','visual_approval.json','prompts.json'):
            continue
        data = load(path)
        rows = data if isinstance(data,list) else data.get('jobs',data.get('approvals',[data]))
        for row in rows:
            if inactive(row):
                report.flag('INACTIVE_ENTRY',path.relative_to(root))
                continue
            if row.get('approved') is not True and row.get('status')!='approved':
                continue
            files = row.get('images',[])+row.get('assets',[])
            if path.name=='visual_approval.json' and (row.get('human') is not True or not str(row.get('reviewer','')).strip()):
                report.flag('MISSING_HUMAN_REVIEW',path.relative_to(root))
            if files:
                digests = [v for f in files if (v:=artifact_digest(root,f)) is not None]
                actual = hashlib.sha256(b''.join(digests)).hexdigest() if len(digests)==len(files) else None
            else:
                artifact = root/(row.get('artifact') or row.get('path') or '')
                digest = artifact_digest(root,artifact)
                actual = digest.hex() if digest else None
            if not actual or row.get('asset_hash')!=actual:
                report.flag('STALE_APPROVAL',path.relative_to(root))


def audit(project=None,profile=None,verify=False,incremental=False):
    report = Report()
    if not incremental or verify:
        import tool_registry
        tool_registry.audit(report)
        roles(report)
        skills(report,*knowledge(report),verify)
        profiles(report)
    if project:
        project_checks(report,Path(project),profile,incremental and not verify,final=verify)
    return report.result()


def recommend_tools(query, project=None, profile=None, limit=8):
    import tool_registry
    engine = None
    if project:
        import studio
        link = studio.linked(Path(project).resolve())
        if link:
            engine = 'unreal' if link['engine'] == 'ue5' else link['engine']
            profile = profile or link.get('profile')
    if not engine and profile:
        context.profile_terms(profile)
        raw = load(H/'profiles'/(profile+'.json')).get('project',{}).get('engine','')
        if raw:
            tag = raw.split()[0].lower()
            engine = 'unreal' if tag == 'ue' else tag
    if not engine:
        q_words = set(re.findall(r'\w+', query.lower()))
        named = (q_words & {'godot', 'unity', 'blender', 'unreal'}) | ({'unreal'} if q_words & {'ue', 'ue5'} else set())
        if len(named) == 1:
            engine = next(iter(named))
    items = tool_registry.recommend(query, engine=engine, limit=limit)
    return {
        'ok': True,
        'auto_install': False,
        'query': query,
        'engine': engine or 'any',
        'ready': [r for r in items if r['installed']],
        'recommended_optional': [r for r in items if not r['installed']],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project-dir')
    parser.add_argument('--profile')
    parser.add_argument('--recommend',help='recommend verified free tools/plugins for a task (never installs)')
    parser.add_argument('--incremental',action='store_true',help='only check project wiring')
    parser.add_argument('--verify-skills',action='store_true')
    parser.add_argument('--json',action='store_true')
    args = parser.parse_args()
    if args.recommend:
        rec = recommend_tools(args.recommend, args.project_dir, args.profile)
        if args.json:
            print(json.dumps(rec, sort_keys=True))
        else:
            print(f"Tool recommendations for: {rec['query']} (engine: {rec['engine']}; auto-install: disabled)")
            for item in rec['ready']:
                print(f"  READY     {item['id']} [{item['license']}] — {item['when_to_use']}")
            for item in rec['recommended_optional']:
                print(f"  RECOMMEND {item['id']} [{item['license']}] — {item['when_to_use']} | Get/Enable: {item['install_hint']}")
            if not rec['ready'] and not rec['recommended_optional']:
                print('  No matching verified tools in harness/toolbox.json.')
        return 0
    try:
        result = audit(args.project_dir,args.profile,args.verify_skills,args.incremental)
    except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
        report = Report()
        report.flag('INVALID_INPUT',str(exc),'BLOCKED')
        result = report.result()
    if args.json:
        print(json.dumps(result,sort_keys=True))
    else:
        print(result['counts'],dict(collections.Counter(i['code'] for i in result['issues'])))
        for item in result['issues'][:10]:
            print(item['level'],item['code'],item['subject'])
    return int(not result['ok'])


if __name__=='__main__':
    sys.exit(main())
