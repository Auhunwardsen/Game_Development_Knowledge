"""Discover together to catch import collisions, then partition modules without skipping tests."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
MEDIA = {'test_bake_high_to_low','test_contact_sheet','test_ingest_mesh',
         'test_material_library','test_optimize_asset','test_vram_compression'}


def cases(suite):
    for test in suite:
        if isinstance(test,unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


def main(group):
    suite = list(cases(unittest.defaultTestLoader.discover(str(ROOT/'tests'))))
    names = sorted({case.__class__.__module__ for case in suite} - MEDIA - {'test_tracks'})
    groups = {name:str(i%3) for i,name in enumerate(names)}
    groups.update({name:'media' for name in MEDIA})
    groups['test_tracks'] = 'tracks'
    chosen = [case for case in suite if groups[case.__class__.__module__]==group]
    if unittest.defaultTestLoader.errors:
        raise RuntimeError(unittest.defaultTestLoader.errors)
    if not chosen:
        raise ValueError('empty test group')
    print('Discovered',len(suite),'selected',len(chosen),flush=True)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(chosen))
    return not result.wasSuccessful() or bool(result.skipped)


if __name__=='__main__':
    raise SystemExit(main(sys.argv[1]))
