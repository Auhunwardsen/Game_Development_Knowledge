"""Runs the repository tests in parallel, and can run only the ones a change touches.

Usage:
  python tools/run_test_group.py quick    # while working: the tests that use the files you changed
  python tools/run_test_group.py full     # before a merge: every test and the gate scripts (same as tier1)
  python tools/run_test_group.py tier0    # pre-commit smoke: gate scripts, boundaries, creativity contract
  python tools/run_test_group.py tier2    # Craft Lens, non-blocking; its tests are part of full, so never run both
  python tools/run_test_group.py tier3    # full with GDK_DEEP_FUZZ=1 (30,500+ fuzz cases)
  python tools/run_test_group.py map      # record again which files each test uses (Linux with strace, minutes)
  python tools/run_test_group.py 0|1|2|media|tracks   # CI shards
Options: -j N (workers; default one per core, at most 8), --base REF (quick: compare with REF, default origin/main),
  --list (quick: only show what would run)
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
import json
import multiprocessing
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / 'tests/test_map.json'  # written by the map command, never by hand
GATES = ('tools/audit_repository.py', 'harness/verify.py', 'harness/gate.py')
MEDIA = {'test_media_pipeline_tools'}
TRACKS = {'test_twins'}
TIER0 = ('test_studio.HookLocation', 'test_creative_freedom', 'test_skill_gate.SkillGate', 'test_skill_gate.Standard')
TIER2 = ('test_creative_freedom', 'test_materials_and_lookdev', 'test_audio_graders', 'test_gameplay_and_systems')
# These start or look for real programs such as Blender, so they stay together in one worker: one session at a time.
APPS = ('test_media_pipeline_tools', 'test_local_env_and_hooks.Guarded', 'test_local_env_and_hooks.Unreal')
# Classes that read much of the repository or take long: the map lists their tests one by one.
SPLIT = ('test_repository.RepositoryTests', 'test_harness.Harness', 'test_twins.Tracks', 'test_local_env_and_hooks.Runner',
         'test_creative_freedom.MultiArchetypeActionForensicsAndPreflightTests')
SLOW_FIRST = ('test_twins', 'test_local_env_and_hooks', 'test_geometry_and_baking', 'test_repository', 'test_creative_freedom')


def under(test_id, names):
    return any(test_id == n or test_id.startswith(n + '.') for n in names)


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def discover():
    """{test ID: test}. A test file that cannot be loaded stops the run."""
    for p in (str(ROOT), str(ROOT / 'tests')):
        if p not in sys.path:
            sys.path.insert(0, p)
    loader = unittest.TestLoader()
    found = {t.id(): t for t in cases(loader.discover(str(ROOT / 'tests')))}
    if loader.errors:
        raise SystemExit('a test file cannot be loaded:\n' + loader.errors[0][-1500:])
    return found


# ---- parallel run
_TESTS = None


def _quiet():
    """Workers print nothing; failures come back as data."""
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    os.dup2(null, 2)


def _run_unit(ids):
    global _TESTS
    if _TESTS is None:
        _TESTS = discover()
    result = unittest.TestResult()
    started = set()
    start = result.startTest
    result.startTest = lambda test: (started.add(test.id()), start(test))[1]
    unittest.TestSuite([_TESTS[i] for i in ids]).run(result)
    bad = [(t.id(), text) for t, text in result.failures + result.errors]
    bad += [(t.id(), 'unexpected success') for t in result.unexpectedSuccesses]
    skipped = [(t.id(), why) for t, why in result.skipped]
    lost = [i for i in ids if i not in started]
    if lost and not bad and not skipped:
        bad.append((lost[0], f'{len(lost)} tests never started'))
    return len(started), bad, skipped


def units(found, ids):
    """Groups that must stay in one worker: whole classes that share a setup, and everything that uses real programs."""
    groups = {}
    for i in ids:
        case = type(found[i])
        shared = case.setUpClass.__func__ is not unittest.TestCase.setUpClass.__func__
        key = 'apps' if under(i, APPS) else i.rsplit('.', 1)[0] if shared else i
        groups.setdefault(key, []).append(i)
    first = {n: k for k, n in enumerate(SLOW_FIRST)}
    return sorted(groups.values(), key=lambda g: (len(g) == 1, first.get(g[0].split('.')[0], 99)))


def run(label, found, ids, workers, gates=True):
    """True when everything passed. The gate scripts run next to the tests."""
    begin = time.monotonic()
    env = {'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1'}
    for k, v in env.items():  # one math thread per worker, or the workers fight for the same cores
        os.environ.setdefault(k, v)
    scripts = [(s, subprocess.Popen([sys.executable, '-B', str(ROOT / s)], cwd=ROOT, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace'))
               for s in (GATES if gates else ())]
    total, bad, skipped = 0, [], []
    if ids:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context('spawn'),
                                 initializer=_quiet) as pool:
            for job in as_completed([pool.submit(_run_unit, g) for g in units(found, ids)]):
                n, b, s = job.result()
                total, bad, skipped = total + n, bad + b, skipped + s
    for name, proc in scripts:
        text = proc.communicate()[0]
        if proc.returncode:
            bad.append((name, text))
    for name, text in bad[:10]:
        print(f'FAIL {name}\n  ' + '\n  '.join(text.strip().splitlines()[-10:]))
    if len(bad) > 10:
        print(f'... and {len(bad) - 10} more')
    names = sorted({i for i, _ in bad if i.startswith('test_')})
    if names:
        print('Run only these again: python3 -m unittest ' + ' '.join('tests.' + n for n in names[:20]))
    for why in sorted({w for _, w in skipped}):
        print(why if why.startswith('SKIPPED') else f'SKIPPED ({why})', 'x', sum(w == why for _, w in skipped))
    print(f'{label}: {"FAIL" if bad else "PASS"}, {total} tests, {len(bad)} failed, {len(skipped)} skipped, '
          f'{time.monotonic() - begin:.0f} s on {workers} workers', flush=True)
    return not bad


# ---- which tests a change touches
def git(*args):
    return subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=ROOT, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')


def changed_files(base):
    """Everything that differs from where this branch left BASE: commits, edits and new files."""
    start = git('merge-base', 'HEAD', base)
    if start.returncode:
        raise SystemExit(f'cannot compare with {base}; fetch it, name another with --base, or run full')
    names = git('diff', '--name-only', '--no-renames', start.stdout.strip()).stdout.splitlines()
    return sorted({*names, *git('ls-files', '--others', '--exclude-standard').stdout.splitlines()})


def select(found, changed, table):
    """(test IDs to run, changed files no test is known to use).

    TABLE says which files every test opened when the map was recorded. A file it does not know counts for the tests
    that use the other files of its folder. A changed test file always runs, and so does a test newer than the map.
    """
    names = table['tests']
    folders = {}
    for f, tests in table['files'].items():
        folders.setdefault(f.rpartition('/')[0], set()).update(tests)
    picked, unknown = {i for i in found if not under(i, names)}, []
    for f in changed:
        tests = {names[k] for k in table['files'].get(f, folders.get(f.rpartition('/')[0], ()))}
        if re.fullmatch(r'tests/test_\w+\.py', f):
            tests.add(Path(f).stem)
        if not tests:
            unknown.append(f)
        picked |= {i for i in found if under(i, tests)}
    return picked, unknown


def record_map(found, workers):
    """Run every test under strace and write down which files of this repository it and its child programs opened."""
    if not shutil.which('strace'):
        print('SKIPPED (strace not available); record the map on Linux')
        return False
    keys = sorted({i if under(i, SPLIT) else i.rsplit('.', 1)[0] for i in found})
    tracked = set(git('ls-files', '--cached', '--others', '--exclude-standard').stdout.splitlines())
    base = os.fsencode(str(ROOT) + '/')

    def opened(key):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / 'log'
            subprocess.run(['strace', '-f', '-qq', '-s', '4096', '-e', 'trace=open,openat,execve', '-o', str(log), sys.executable, '-B',
                            '-m', 'unittest', 'tests.' + key], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            paths = {m.removeprefix(base) for m in re.findall(rb'"([^"]+)"', log.read_bytes())}
        # Python may read its compiled copy and never open the source
        return sorted({re.sub(r'__pycache__/([^/]+?)\.[^/]*\.pyc$', r'\1.py', os.fsdecode(m)) for m in paths} & tracked)

    files = {}
    with ThreadPoolExecutor(workers) as pool:
        for n, names in enumerate(pool.map(opened, keys)):
            for f in names:
                files.setdefault(f, []).append(n)
    rows = ',\n'.join(f'  {json.dumps(f)}: {json.dumps(files[f], separators=(",", ":"))}' for f in sorted(files))
    MAP.write_text('{\n "tests": ' + json.dumps(keys, indent=2) + ',\n "files": {\n' + rows + '\n }\n}\n', encoding='utf-8')
    print(f'{MAP.relative_to(ROOT).as_posix()}: {len(keys)} tests or test classes, {len(files)} files')
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('group')
    parser.add_argument('-j', type=int, default=min(os.cpu_count() or 1, 8))
    parser.add_argument('--base', default='origin/main')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args(argv)
    group = {'smoke': 'tier0', 'tier1': 'full', 'engine': 'full', 'all': 'full', 'craft': 'tier2', 'soak': 'tier3'}.get(args.group.lower(), args.group.lower())
    workers = max(1, args.j)
    if group not in ('quick', 'full', 'map', 'tier0', 'tier2', 'tier3', '0', '1', '2', 'media', 'tracks'):
        parser.error('unknown group ' + args.group)
    if group == 'tier3':
        os.environ['GDK_DEEP_FUZZ'] = '1'  # set before the test files are loaded
    found = discover()
    if group == 'map':
        return int(not record_map(found, workers))
    if group == 'quick':
        changed = changed_files(args.base)
        ids, unknown = select(found, changed, json.loads(MAP.read_text(encoding='utf-8')))
        print(f'{len(changed)} changed files touch {len(ids)} of {len(found)} tests. Run full once before the merge.')
        if unknown:
            print('No test is known to use: ' + ', '.join(unknown[:10]) + (' ...' if len(unknown) > 10 else ''))
        if args.list:
            print('\n'.join(sorted({i.rsplit('.', 1)[0] for i in ids})))
            return 0
        return int(not run('quick', found, sorted(ids), workers))
    if group in ('tier0', 'tier2'):
        ok = run(group, found, [i for i in found if under(i, TIER0 if group == 'tier0' else TIER2)], workers, gates=group == 'tier0')
        return 0 if group == 'tier2' else int(not ok)  # tier2 advises and never blocks
    if group in ('full', 'tier3'):
        return int(not run(group, found, list(found), workers))
    modules = sorted({i.split('.')[0] for i in found})
    core = [m for m in modules if m not in MEDIA | TRACKS]
    chosen = {'media': MEDIA, 'tracks': TRACKS}.get(group) or {m for k, m in enumerate(core) if str(k % 3) == group}
    ids = [i for i in found if i.split('.')[0] in chosen]
    if not ids:
        raise SystemExit('empty test group: ' + group)
    return int(not run(f'group {group}', found, ids, workers, gates=False))


if __name__ == '__main__':
    raise SystemExit(main())
