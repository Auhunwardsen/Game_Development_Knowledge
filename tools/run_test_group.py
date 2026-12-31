"""4-Tier non-restrictive test and validation runner (plus CI shard groups 0, 1, 2, media, tracks).

Usage:
  python tools/run_test_group.py tier0    # Pre-commit smoke (<15s): schemas, boundaries, SSOT, creativity contract
  python tools/run_test_group.py tier1    # Hard Engine & Suite Gate (~25-40s): all 16 condensed suites
  python tools/run_test_group.py tier2    # Craft Lens (non-blocking style/lookdev/audio/feel advisories)
  python tools/run_test_group.py tier3    # Nightly Soak: GDK_DEEP_FUZZ=1 (30,500+ fuzz cases + offline exam tracks)
  python tools/run_test_group.py 0|1|2|media|tracks   # CI shard partitions
"""
import os
from pathlib import Path
import subprocess
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MEDIA = {'tests.test_media_pipeline_tools', 'test_media_pipeline_tools'}
TRACKS = {'tests.test_twins', 'test_twins'}
TIER0_MODULES = (
    'tests.test_studio.HookLocation',
    'tests.test_creative_freedom',
    'tests.test_skill_gate.SkillGate',
    'tests.test_skill_gate.Standard',
)
TIER2_MODULES = (
    'tests.test_creative_freedom',
    'tests.test_materials_and_lookdev',
    'tests.test_audio_graders',
    'tests.test_gameplay_and_systems',
)


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def run_gate_checks():
    for script in ('tools/audit_repository.py', 'harness/verify.py', 'harness/gate.py'):
        proc = subprocess.run(
            [sys.executable, '-B', str(ROOT / script)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        if proc.returncode != 0:
            sys.stderr.write(f'FAIL {script}:\n{proc.stdout}{proc.stderr}\n')
            return False
    return True


def run_tier(tier_name):
    start = time.monotonic()
    loader = unittest.defaultTestLoader
    if tier_name in ('tier0', 'smoke'):
        if not run_gate_checks():
            return 1
        suite = loader.loadTestsFromNames(list(TIER0_MODULES))
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        elapsed = time.monotonic() - start
        print(f'Tier 0 smoke finished in {elapsed:.2f}s ({result.testsRun} tests)', flush=True)
        return 0 if result.wasSuccessful() else 1

    if tier_name in ('tier1', 'engine', 'all'):
        if not run_gate_checks():
            return 1
        suite = loader.discover(str(ROOT / 'tests'))
        if loader.errors:
            raise RuntimeError(loader.errors)
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        elapsed = time.monotonic() - start
        print(f'Tier 1 engine & suite gate finished in {elapsed:.2f}s ({result.testsRun} tests)', flush=True)
        return 0 if result.wasSuccessful() else 1

    if tier_name in ('tier2', 'craft'):
        suite = loader.loadTestsFromNames(list(TIER2_MODULES))
        result = unittest.TextTestRunner(verbosity=1).run(suite)
        elapsed = time.monotonic() - start
        status = 'CLEAN' if result.wasSuccessful() else 'ADVISORIES_LOGGED'
        print(f'Tier 2 craft lens ({status}, non-blocking) finished in {elapsed:.2f}s ({result.testsRun} tests)', flush=True)
        return 0

    if tier_name in ('tier3', 'soak'):
        env = dict(os.environ, GDK_DEEP_FUZZ='1')
        proc = subprocess.run(
            [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests'],
            cwd=ROOT,
            env=env,
        )
        if proc.returncode != 0:
            return proc.returncode
        track_proc = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'exams/run.py'), '--tier', 'a'],
            cwd=ROOT,
            env=env,
        )
        elapsed = time.monotonic() - start
        print(f'Tier 3 soak finished in {elapsed:.2f}s', flush=True)
        return track_proc.returncode

    return None


def main(group):
    tier_rc = run_tier(group.lower())
    if tier_rc is not None:
        return tier_rc

    suite = list(cases(unittest.defaultTestLoader.discover(str(ROOT / 'tests'))))
    if unittest.defaultTestLoader.errors:
        raise RuntimeError(unittest.defaultTestLoader.errors)
    all_mods = sorted({case.__class__.__module__ for case in suite})
    core_mods = [m for m in all_mods if m not in MEDIA and m not in TRACKS]
    groups = {name: str(i % 3) for i, name in enumerate(core_mods)}
    for name in all_mods:
        if name in MEDIA:
            groups[name] = 'media'
        elif name in TRACKS:
            groups[name] = 'tracks'
    chosen = [case for case in suite if groups.get(case.__class__.__module__) == group]
    if not chosen:
        raise ValueError('empty test group: ' + group)
    print('Discovered', len(suite), 'selected', len(chosen), flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(chosen))
    return int(not result.wasSuccessful())


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    raise SystemExit(main(sys.argv[1]))
