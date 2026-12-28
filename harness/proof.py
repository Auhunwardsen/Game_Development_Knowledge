"""Evidence requirements shared by the adoption gate and the offline doctor."""
import importlib
import json
import math
from pathlib import Path
import sys
import tempfile
import subprocess
import os

ROOT = Path(__file__).resolve().parents[1]
EXAMS = ROOT/'exams'
sys.path.insert(0, str(EXAMS))


def paired(rule):
    import gate
    try:
        e = rule['evidence']
        dev, held = e['dev'], e['held_out']
        start, end = e['seeds']
        n = end-start+1
        before, after = (list(map(int,e[key].split('/'))) for key in ('without','with_lesson'))
        if not (0 <= before[0] < after[0] <= n == before[1] == after[1]):
            return False
        for part, size in ((dev,n//2),(held,n-n//2)):
            fixes = part['fixed']
            if type(fixes) is not int or not 0 <= fixes <= size or part['broke'] != 0:
                return False
            if not math.isclose(part['p'],2.**-fixes):
                return False
        return (after[0]-before[0] == dev['fixed']+held['fixed']
                and gate.accept(dev,held,len(e['regressions']),cost=gate.tokens(rule))[0])
    except (KeyError,ValueError,TypeError,AttributeError,OverflowError):
        return False


def inspect(rule, mapping, results):
    errors = []
    key = rule.get('check','')
    if not paired(rule):
        errors.append('missing or inconsistent paired evidence')
    if not isinstance(key,str) or key not in mapping or '/' not in key:
        return errors+['unmapped check']
    kind, name = key.split('/',1)
    area = rule.get('area')
    import run
    if area not in run.AREAS or not (EXAMS/f'make_{area}.py').is_file():
        return errors+['no fixture generator']
    grader = importlib.import_module(run.AREAS[area][0])
    if not callable(grader.GRADE.get(kind)) or name not in grader.FAULTS.get(kind,{}).values():
        errors.append('missing grader or broken twin')
    r = results.get(key,{})
    if not (r.get('briefs') and r.get('passed') == r['briefs'] and r.get('faults') and r.get('caught') == r['faults']):
        errors.append('no successful positive and negative record')
    return errors


def live(area, rules):
    import run
    import app_guard
    import shutil
    if area=='audio' and not shutil.which('ffmpeg'):
        raise FileNotFoundError('ffmpeg')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        cmd = [str(EXAMS/f'make_{area}.py'),tmp,'401']
        if area == 'animations':
            import importlib.util
            exe = os.environ.get('BPY_PYTHON')
            if not exe and not importlib.util.find_spec('bpy'):
                raise FileNotFoundError('BPY_PYTHON or bpy')
            code, log = app_guard.run([exe or sys.executable,*cmd],'blender')
            if code:
                raise RuntimeError(log[-250:])
        else:
            subprocess.run([sys.executable,*cmd],check=True,capture_output=True,timeout=300)
        grades = run.grade_set(folder,area)
        for rule in rules:
            kind, name = rule['check'].split('/',1)
            row = grades.get(kind,{}).get(name,{})
            yield rule['id'], bool(row.get('passed') and row.get('caught') and not row.get('missed'))


def adopted(book, nodes):
    return [r for r in book+nodes if r.get('status')=='adopted' or r.get('adopted') is True]


def records():
    return tuple(json.loads((ROOT/path).read_text(encoding='utf8')) for path in
                 ('exams/map.json','training/suite/exams.json','training/suite/tree.json'))


def violations(book):
    mapping, results, tree = records()
    errors = []
    for rule in adopted(book,tree['nodes']):
        try:
            issues = inspect(rule,mapping,results['latest'])
        except ImportError as exc:
            issues = ['BLOCKED '+str(exc)]
        errors.extend(rule['id']+' '+issue for issue in issues)
    return errors
