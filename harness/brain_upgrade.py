"""Collect recurring faults for curator review. No automatic skill promotion."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
import evidence
from approval_state import inactive

H = Path(__file__).resolve().parent
LEGACY = {'project/lighting_setup':'visual', 'project/editor_restarts':'pipeline',
          'props/ammo_crate':'pipeline', 'unreal_blueprint':'gameplay',
          'unreal_input':'gameplay', 'unreal_editor':'performance'}
LOCAL = re.compile(r'\b(story|lore|plot|dialogue|storyline|art|style|palette|costume|character design|artwork|narrative|project specific)\b', re.I)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def harvest(records, threshold, report=False):
    groups = defaultdict(dict)
    private = set()
    causes = {}
    for row, local in records:
        if row.get('kind') not in ('real_failure','false_positive_grader'):
            continue
        if inactive(row):
            continue
        asset = row.get('asset_or_domain','')
        domain = row.get('domain', LEGACY.get(asset, asset.split('/')[0]))
        cause = ' '.join(row.get('root_cause','').casefold().split())
        if not cause:
            continue
        key = sha(json.dumps([domain,row['kind'],cause]))
        text = ' '.join(str(v) for k,v in row.items() if k != 'project_profile').replace('_',' ').replace('-',' ')
        if (row.get('project_local_only') or row.get('scope') in ('project','project_local_only')
                or row.get('reusable') is False or (local and row.get('reusable') is not True)
                or LOCAL.search(text) or evidence.PRIVATE.search(str(row))):
            private.add(key)
            continue
        if domain not in evidence.DOMAINS:
            continue
        identity = (row.get('project_profile'), row.get('incident_id') or asset)
        seen = row.get('seen',1)
        if type(seen) is not int or seen < 1:
            raise ValueError('invalid strike count')
        causes[key] = cause
        group = groups[domain,key,row['kind']]
        group[identity] = max(group.get(identity,0),seen)
    queue = {domain:[] for domain in evidence.DOMAINS}
    for (domain,key,kind), incidents in sorted(groups.items()):
        strikes = sum(incidents.values())
        if strikes >= threshold and key not in private:
            if report:
                print(domain,key[:12],strikes,causes[key][:90])
            queue[domain].append(dict(id=key, kind=kind, strikes=strikes))
    return queue, len(private)


def upgrade(project, threshold, force, queue_only=False):
    paths = [H/'evidence.jsonl']
    profile = None
    if project:
        root = Path(project)
        if root.is_dir():
            paths.extend(p for p in (root/'evidence.jsonl',root/'harness/evidence.jsonl',
                                      root/'retrain_candidates.jsonl') if p.is_file() and not p.samefile(paths[0]))
        elif root.is_file() and root.suffix == '.jsonl':
            paths.append(root)
        else:
            import context
            context.profile_terms(project)
            profile = project
    records = ((r, i>0) for i,path in enumerate(paths) for r in evidence.rows(path)
               if not profile or r.get('project_profile') == profile)
    queue, private = harvest(records,threshold,report=True)
    print(' '.join(f'{d}={len(items)}' for d,items in queue.items()),'project_local_only='+str(private))
    out = H/'pending_candidates.json'
    state = json.loads(out.read_text(encoding='utf8')) if out.exists() else {}
    scope = sha(str(Path(project).resolve()) if project and not profile else profile or 'global')
    changed = state.get(scope) != queue and (scope in state or any(queue.values()))
    tasks = sha((H/'retrieval_tasks.json').read_text(encoding='utf8'))
    learn = json.loads((H/'retrieval.json').read_text(encoding='utf8')).get('tasks_sha256') != tasks
    request = H/'local-private/milestones'/(scope + '-request.json')
    if project and (Path(project)/'.git').exists():
        metadata = subprocess.run(['git','-C',project,'rev-parse','--absolute-git-dir'],
                                  capture_output=True,text=True,encoding='utf-8',errors='replace')
        if metadata.returncode == 0:
            request = Path(metadata.stdout.strip())/'gdk/milestones'/request.name
        elif queue_only:
            raise ValueError('missing game Git directory')
    if queue_only and project and not (Path(project)/'.git').exists():
        raise ValueError('missing game repository')
    if queue_only:
        # A worker may stage only hashed evidence. Curators recompute from source.
        if changed or force or learn:
            request.parent.mkdir(parents=True,exist_ok=True)
            previous = json.loads(request.read_text()) if request.exists() else {}
            data = dict(queue=queue, force=force or previous.get('force',False), learn=learn)
            tmp = request.with_suffix('.tmp')
            tmp.write_text(json.dumps(data,sort_keys=True))
            tmp.replace(request)
            print('REVIEW REQUIRED')
        else:
            print('UP_TO_DATE')
        return 0
    force = force or request.exists()
    if not (changed or force or learn):
        print('UP_TO_DATE')
        return 0
    if os.getenv('AGENT_ROLE','retrain-curator') != 'retrain-curator':
        raise ValueError('only retrain-curator may update the queue')
    if learn:
        subprocess.run([sys.executable,str(H/'context.py'),'--learn'],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,str(H/'gate.py')],check=True,capture_output=True)
    if changed:
        if any(queue.values()):
            state[scope] = queue
        else:
            del state[scope]
        tmp = out.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,sort_keys=True,indent=2)+'\n',encoding='utf8')
        tmp.replace(out)
    request.unlink(missing_ok=True)
    print('REVIEW REQUIRED' if any(queue.values()) else 'UP_TO_DATE')
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project')
    parser.add_argument('--project-dir',type=Path)
    parser.add_argument('--json',action='store_true')
    parser.add_argument('--min-strikes',type=int,default=2)
    parser.add_argument('--queue-only',action='store_true',help='caller runs doctor separately')
    parser.add_argument('--force',action='store_true')
    args = parser.parse_args()
    if args.min_strikes < 2:
        parser.error('min-strikes must be at least two')
    try:
        import doctor, contextlib, io
        directory = args.project_dir or (Path(args.project) if args.project and Path(args.project).is_dir() else None)
        profile = args.project if args.project and not Path(args.project).exists() else None
        if args.queue_only:
            sys.exit(upgrade(str(directory) if directory else args.project,args.min_strikes,args.force,queue_only=True))
        result = doctor.audit(directory,profile)
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            status = upgrade(str(directory) if directory else args.project,args.min_strikes,args.force)
        if args.json:
            print(json.dumps(dict(doctor=result,upgrade=log.getvalue().splitlines()),sort_keys=True))
        else:
            print(log.getvalue().strip())
            print('doctor',result['counts'],'issues',len(result['issues']))
        sys.exit(status or int(not result['ok']))
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        sys.exit(f'BLOCKED {exc}')
