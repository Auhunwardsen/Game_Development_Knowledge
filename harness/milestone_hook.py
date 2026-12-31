"""Git entry point. No model calls, project writes or commit vetoes."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

H = Path(__file__).resolve().parent
FILES = ('MILESTONES.md', 'CHECKLIST.md', 'TODO.md')


def detect(root):
    meta = subprocess.check_output(['git', '-C', str(root), 'log', '-1', '--first-parent',
                                    '--format=%s', '--name-only', 'HEAD']).decode('utf8','replace').splitlines()
    subject = meta[0].lower()
    if subject.startswith(('final:', 'release:')):
        return 'final'
    fallback = 'milestone' if subject.startswith(('milestone:', 'slice:')) else None
    if not set(FILES).intersection(meta[1:]):
        return fallback
    result = subprocess.run(['git', '-C', str(root), 'show', '--root', '--first-parent',
                             '--no-ext-diff', '--no-textconv', '--no-color', '--format=%s',
                             '-U0', 'HEAD', '--', *FILES], capture_output=True, check=True)
    lines = result.stdout.decode('utf8', 'replace').splitlines()
    delta = Counter()
    for line in lines[1:]:
        match = re.match(r'^([+-])\s*-\s+\[[xX]\]\s*(.*)', line)
        if match:
            delta[match[2].strip().casefold()] += 1 if match[1] == '+' else -1
    added = [s for s, count in delta.items() if count > 0]
    if any(re.search(r'\b(final|release)\b', s) for s in added):
        return 'final'
    return 'milestone' if added else fallback


def commands(root, mode):
    brain = [sys.executable, str(H/'brain_upgrade.py'), '--project', str(root), '--queue-only']
    doctor = [sys.executable, str(H/'doctor.py'), '--project-dir', str(root), '--json']
    profile = subprocess.run(['git','-C',str(root),'config','--local','--get','gameknowledge.profile'],
                             text=True, capture_output=True, encoding='utf-8', errors='replace').stdout.strip()
    if profile and not (root/'doctor_queries.json').exists():
        doctor.extend(['--profile',profile])
    if mode == 'final':
        brain.append('--force')
        doctor.append('--verify-skills')
    else:
        doctor.append('--incremental')
    return brain, doctor


def process(root, mode, folder, scope):
    import time
    # Serialize queue updates across games. The OS releases the lock on process exit.
    with (folder/'queue.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            for _ in range(120):
                try:
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(.25)
            else:
                raise TimeoutError('queue busy')
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        brain, doctor = commands(root, mode)
        def run(cmd):
            return subprocess.run(cmd, cwd=H.parent, capture_output=True, text=True,
                                  encoding='utf8', errors='replace', timeout=600)
        upgrade = run(brain)
    check = run(doctor)
    report = json.loads(check.stdout or '{}')
    queued = 'REVIEW REQUIRED' in upgrade.stdout
    blocked = bool(upgrade.returncode or check.returncode or not report.get('ok'))
    data = dict(mode=mode, blocked=blocked, queued=queued, doctor=report,
                summary=upgrade.stdout.splitlines(), errors=(upgrade.stderr+check.stderr)[-1000:])
    if report.get('counts',{}).get('local_lessons'):
        data['pending_harvest'] = report['counts']['local_lessons']
    if queued or blocked or mode == 'final' or data.get('pending_harvest'):
        path = folder / (scope + '-' + mode + '.json')
        temp = path.with_suffix(f'.{os.getpid()}.tmp')
        temp.write_text(json.dumps(data, indent=2), encoding='utf8')
        temp.replace(path)
        print('Game knowledge', mode, 'BLOCKED' if blocked else 'review')
        print('Retrain candidates', 'queued' if queued else 'no new queue', 'pending harvest',data.get('pending_harvest',0),
              ','.join(sorted({i['code'] for i in report.get('issues',[]) if i['level'] != 'WARN'}))[:160])
        print('Curator report', path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--project-dir', required=True, type=Path)
    parser.add_argument('--mode', choices=('milestone','final'))
    args = parser.parse_args()
    root = args.project_dir.resolve()
    mode = args.mode or detect(root)
    if not mode:
        return
    # Resolve the real metadata path for normal, separate and linked Git dirs.
    git_dir = subprocess.check_output(['git','-C',str(root),'rev-parse','--absolute-git-dir'],text=True,encoding='utf-8',errors='replace').strip()
    folder = Path(git_dir)/'gdk/milestones'
    folder.mkdir(parents=True, exist_ok=True)
    scope = hashlib.sha256(str(root).encode()).hexdigest()
    # Inherited Git variables point at the game. Hub subprocesses must not use them.
    for key in list(os.environ):
        if key.startswith('GIT_'):
            del os.environ[key]
    os.environ['PYTHONUTF8'] = '1'
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['AGENT_ROLE'] = 'game-specialist'
    if args.mode:
        process(root, mode, folder, scope)
        return
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
    with (folder/(scope+'.log')).open('ab') as log:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--project-dir', str(root),
                          '--mode', mode], cwd=H.parent, stdin=subprocess.DEVNULL, stdout=log,
                         stderr=log, **options)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('Game knowledge BLOCKED', str(exc)[:180], file=sys.stderr)
