"""Fresh exercises and regression replay. No promotion or skill edits."""
import importlib
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / d) for d in ('harness', 'exams', 'tools', 'lab')]
import brain_upgrade

AREAS = {'unreal':'pipeline', 'audiotech':'audio', 'locomotion_camera':'animation',
         '2d_ui':'ui_accessibility', 'systems':'gameplay', 'performance':'performance',
         'economy_save':'architecture_saves', 'ai_contracts':'physics_ai', 'effects':'visual'}
SCENES = dict(each_character_has_its_own_sound='audio', contrast_against_the_brightest='ui_accessibility',
              an_attack_is_one_unbroken_chain='gameplay', an_attack_obeys_the_body='animation',
              every_part_reaches_the_ground='physics_ai', no_skill_is_left_unjudged='pipeline')


def signals(fps, speed, muted):
    events = []
    for frame in range(3 * fps):
        for at, kind in ((.18, 'near'), (.39, 'ready'), (.74, 'contact')):
            if (frame - 1) * speed / fps < at <= frame * speed / fps:
                events.append((frame, kind))
                if kind == 'contact':
                    events.extend([(frame, 'damage'), (frame, 'pulse')])
                elif not muted:
                    events.append((frame, 'cue_' + kind))
    return events


def aligned(events, fps, speed, muted):
    from math import ceil
    frames = [ceil(ms * fps / (1000 * speed)) for ms in (180, 390, 740)]
    expected = dict(zip(('near', 'ready', 'contact'), frames))
    expected.update(damage=frames[2], pulse=frames[2])
    if not muted:
        expected.update(cue_near=frames[0], cue_ready=frames[1])
    return len(events) == len(expected) and {k: f for f, k in events} == expected


def interactions():
    bad = {}
    for fps in (30, 60, 120):
        for speed in (.5, 1, 2):
            for muted in (False, True):
                args = fps, speed, muted
                events = signals(*args)
                twins = {
                    'early_damage': [(f - (k == 'damage'), k) for f, k in events],
                    'late_pulse': [(f + (k == 'pulse'), k) for f, k in events],
                    'missing_prompt': [(f, k) for f, k in events if k != 'ready'],
                    'duplicate': events + events[:1],
                    'audio': events + [(0, 'cue_ready')] if muted else
                             [(f, 'cue_ready' if k == 'cue_near' else k) for f, k in events]}
                if not aligned(events, *args):
                    bad['interaction/clean'] = 'gameplay'
                for fault, twin in twins.items():
                    if aligned(twin, *args):
                        bad['interaction/' + fault] = 'audio' if fault == 'audio' else 'gameplay'
    return bad


DOMAINS = {
    'gameplay': 'production-and-design gameplay-and-controls single-player-narrative',
    'visual': 'geometry-and-asset-modeling worlds-and-level-development materials-and-rendering',
    'animation': 'rigging-and-animation',
    'audio': 'audio-and-music',
    'physics_ai': 'npc-ai-and-behavior physics-and-vehicles',
    'architecture_saves': 'engine-architecture multiplayer-and-online',
    'ui_accessibility': 'interfaces-and-accessibility',
    'performance': 'performance-and-platforms',
    'pipeline': 'tools-and-content-pipeline testing-release-and-operations research-and-model-training application-toolchains',
}


def drill_domains(checks):
    tree = json.loads((ROOT/'training/suite/tree.json').read_text(encoding='utf8'))
    branches = {branch:domain for domain,names in DOMAINS.items() for branch in names.split()}
    result = {}
    for suffix in checks:
        matches = {branches[node['id'].split('/')[1]] for node in tree['nodes']
                   if node['id'] == suffix or node['id'].endswith('/'+suffix)}
        if len(matches) != 1:
            raise ValueError('missing or ambiguous drill mapping ' + suffix)
        result[suffix] = matches.pop()
    return result


def exercise(seed):
    import drill
    import scene_checks
    import run
    checks = drill.run(seed, 25)
    if not checks:
        raise ValueError('empty drill set')
    mapping = drill_domains(checks)
    bad = {'drill/' + k: mapping[k] for k, v in checks.items() if not v['pass']}
    exams = {}
    with TemporaryDirectory() as folder:
        d = Path(folder)
        scene_checks.main(d / 'scene.json', seed)
        scene = json.loads((d / 'scene.json').read_text())
        bad.update({'scene/' + k: SCENES.get(k, 'visual') for k in scene['failures']})
        for area, domain in AREAS.items():
            case = d / area
            case.mkdir()
            importlib.import_module('make_' + area).main(case, seed)
            results = run.grade_set(case, area)
            rows = {k + '/' + n: v for k, group in results.items() for n, v in group.items()}
            caught = sum(len(v['caught']) for v in rows.values())
            if not rows or not caught:
                bad[area + '/coverage'] = domain
            for name, row in rows.items():
                if not row['passed']:
                    bad[area + '/' + name] = domain
                for fault in row['missed']:
                    bad[area + '/' + name + '/' + fault.split(' (grader error')[0]] = domain
            exams[area] = dict(checks=len(rows), caught=caught)
    return dict(seed=seed, drills=checks, scenes=scene, exams=exams, failures=bad)


def remember(history, runs, fixed=None):
    history = dict(history)
    prior = history.pop('fixed', {})
    for run in runs:
        key = str(run['seed'])
        if run['failures'] or key in history:
            history[key] = run['failures']
    history = dict(list(history.items())[-24:])
    # Fixed interaction tests rerun every time and have one stable incident ID.
    if fixed or prior:
        history['fixed'] = prior if fixed is None else fixed
    return history


def candidates(history):
    rows = [(dict(domain=domain, kind='real_failure', incident_id=seed,
                  asset_or_domain='practice', root_cause=name), False)
            for seed, failures in history.items() for name, domain in failures.items()]
    return brain_upgrade.harvest(rows, 2)[0]


def unreal(env):
    if not all(env.get(k) for k in ('UE_PROJECT', 'UE_EDITOR', 'UE_SUITES')):
        return 'BLOCKED'
    project, editor = (Path(env[k]).resolve() for k in ('UE_PROJECT', 'UE_EDITOR'))
    suites = env['UE_SUITES'].split(',')
    if (not project.is_file() or project.suffix != '.uproject' or not editor.is_file()
            or editor.stem != 'UnrealEditor-Cmd' or len(editor.parents) < 3
            or not all(re.fullmatch(r'\w+(?:\.\w+)*', s) for s in suites)):
        return 'BLOCKED'
    version = editor.parents[2] / 'Build/Build.version'
    if not version.is_file():
        return 'BLOCKED'
    v = json.loads(version.read_text(encoding='utf-8-sig'))
    if (v['MajorVersion'], v['MinorVersion']) != (5, 9):
        return 'BLOCKED'
    import grade_unreal
    try:
        with TemporaryDirectory() as work:
            results = grade_unreal.run_suites(str(editor), str(project), suites, work)
    except grade_unreal.toolbox.app_guard.AppBlocked:
        return 'BLOCKED'
    return 'PASS' if all(results[s][0] for s in suites) else 'FAIL'


def main():
    seed, path = int(sys.argv[1]), Path(sys.argv[2])
    history = json.loads(path.read_text()) if path.exists() else {}
    runs = [exercise(seed)]
    previous = [int(k) for k in history if k != 'fixed' and int(k) != seed]
    if previous:
        runs.append(exercise(previous[seed % len(previous)]))
    faults = interactions()
    history = remember(history, runs, faults)
    path.write_text(json.dumps(history))
    queue = candidates(history)
    ue = unreal(os.environ)
    report = dict(runs=runs, regression_history=history, review_only=queue, unreal_59=ue, creative_review='PENDING',
                  interaction_failures=faults)
    Path('practice.json').write_text(json.dumps(report, indent=2))
    summary = [f"Seed {r['seed']} | {len(r['drills'])} drills | {len(r['exams'])} exams | "
               f"Failures {list(r['failures'])}" for r in runs]
    summary.append(f"UE 5.9 {ue} | Creative review PENDING | Interaction failures {list(faults)} | "
                   f"{sum(map(len,queue.values()))} recurring findings for review")
    summary.append(f"Exam checks {sum(x['checks'] for x in runs[0]['exams'].values())} | "
                   f"Twins caught {sum(x['caught'] for x in runs[0]['exams'].values())}")
    print(*summary, sep='\n')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
            print(*summary, sep='\n\n', file=out)
    return bool(ue == 'FAIL' or faults or any(r['failures'] for r in runs))


if __name__ == '__main__':
    raise SystemExit(main())
