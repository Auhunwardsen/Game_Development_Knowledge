"""Registry metadata is data. Only run explicit version probes, never shell code."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'harness/toolbox.json'
FIELDS = {'id', 'kind', 'engines', 'when_to_use', 'status'}
OPTIONAL = {'detect_cmd', 'detect_path', 'skill_path', 'track', 'license', 'check', 'install_hint'}
KINDS = {
    'ue_plugin',
    'godot_addon',
    'blender_addon',
    'cli_tool',
    'engine_runtime',
    'mcp_server',
    'asset_source',
}
TOOL_STOPWORDS = frozenset(
    'a an the of to in on for and or is it its my i with when that this be are so from as at by not do does how make want need should too game into but use same'.split()
)


def validate(rows):
    if not isinstance(rows, list):
        raise ValueError('expected a list')
    seen = set()
    for item in rows:
        if not isinstance(item, dict) or not FIELDS <= item.keys() or set(item) - FIELDS - OPTIONAL:
            raise ValueError('invalid fields')
        if any(not isinstance(v, str) or not v.strip() or not v.isprintable()
               for k, v in item.items() if k != 'engines'):
            raise ValueError('expected single-line strings')
        name = item['id'].strip().casefold()
        if name in seen or item['kind'] not in KINDS or item['status'] not in ('candidate', 'verified', 'deprecated'):
            raise ValueError('duplicate ID or invalid kind/status for ' + name)
        seen.add(name)
        engines = item['engines']
        if not isinstance(engines, list) or not engines or not all(
                isinstance(e, str) and re.fullmatch(r'[a-z0-9_-]+', e) for e in engines):
            raise ValueError('invalid engines for ' + name)
        if ('detect_cmd' in item) == ('detect_path' in item):
            raise ValueError('one detector required for ' + name)
        if 'detect_cmd' in item and not re.fullmatch(r'[\w.+-]+(?: --version)?', item['detect_cmd']):
            raise ValueError('use an executable name with optional --version')
    return rows


def read():
    return validate(json.loads(FILE.read_text(encoding='utf8')))


def export_toolchain_registry(base_path=None):
    base_file = Path(base_path) if base_path is not None else (ROOT / 'research/toolchain-registry.json')
    payload = json.loads(base_file.read_text(encoding='utf8'))
    payload['canonical_toolbox'] = 'harness/toolbox.json'
    payload['verified_toolbox'] = read()
    return (json.dumps(payload, ensure_ascii=False, indent=1) + '\n').encode('utf8')


def skill(item):
    path = (ROOT / item['skill_path']).resolve()
    if path.name != 'SKILL.md' or not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError('missing or invalid skill for ' + item['id'])
    return path


def _resolve_detect_path(item):
    p = os.path.expandvars(item['detect_path'])
    local = ROOT / 'harness/local-private/tool_paths.json'
    if '$' in p and local.is_file():
        paths = json.loads(local.read_text(encoding='utf8'))
        p = re.sub(r'\$([A-Z_]+)', lambda m: paths.get(m[1], m[0]), p)
    if not p.strip() or '$' in p:
        return None
    path = Path(p).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    return path


def present(item):
    """Fast zero-subprocess presence probe for inline task recommendations."""
    if 'detect_path' in item:
        path = _resolve_detect_path(item)
        if path is None:
            return False
        if item.get('kind') == 'asset_source':
            return path.is_dir()
        if item.get('kind') == 'ue_plugin':
            return path.is_file() and path.suffix.lower() == '.uplugin'
        return path.exists()
    command = item['detect_cmd'].split()
    exe = shutil.which(command[0])
    return bool(exe and not Path(exe).resolve().is_relative_to(ROOT))


def detected(item):
    if 'detect_path' in item:
        return present(item)
    command = item['detect_cmd'].split()
    exe = shutil.which(command[0])
    if not exe or Path(exe).resolve().is_relative_to(ROOT):
        return False
    if len(command) == 1:
        return True
    try:
        return subprocess.run([exe, '--version'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=3).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def audit(report):
    try:
        rows = read()
    except (OSError, ValueError) as exc:
        report.flag('INVALID_TOOLBOX', exc)
        return
    for item in rows:
        if item['status'] != 'verified':
            continue
        report.counts['verified_tools'] += 1
        if 'skill_path' in item:
            try:
                skill(item)
            except ValueError:
                report.flag('BROKEN_TOOL_SKILL', item['id'])
        if not detected(item):
            report.flag('MISSING', item['id'], 'WARN')


def _score_items(query, engine=None):
    q_full = f'{query} {engine}' if engine else query
    raw_words = set(re.findall(r'\w+', q_full.lower()))
    words = raw_words - TOOL_STOPWORDS
    if engine and engine.lower() not in query.lower():
        words -= {engine.lower()}  # the game's engine alone does not make a tool fit the task
    engines = raw_words & {'blender', 'unity', 'unreal', 'godot'}
    if 'ue' in raw_words or 'ue5' in raw_words:
        engines.add('unreal')
    scored = []
    for index, item in enumerate(read()):
        if item['status'] != 'verified':
            continue
        targets = set(item['engines'])
        direct = item['id'].casefold() in q_full.casefold()
        if not direct and engines and not targets & (engines | {'any'}):
            continue
        id_words = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', item['id']).lower()
        haystack = set(re.findall(r'\w+', id_words + ' ' + item['when_to_use'].lower())) - TOOL_STOPWORDS
        overlap = len(words.intersection(haystack))
        engine_hit = bool(targets & engines)
        if engine and not direct and not overlap and engine.lower() not in id_words and engine.lower() not in query.lower():
            continue
        if not direct and not (engine_hit or overlap):
            continue
        scored.append((int(direct), overlap, int(engine_hit), -index, item))
    scored.sort(key=lambda row: row[:4], reverse=True)
    return [row[4] for row in scored]


def recommend(query, engine=None, limit=8):
    """Return task-scoped ready and optional-to-recommend tools without installing anything."""
    matches = _score_items(query, engine=engine)[:limit]
    out = []
    for item in matches:
        is_ready = present(item)
        out.append({
            'id': item['id'],
            'kind': item['kind'],
            'engines': item['engines'],
            'when_to_use': item['when_to_use'],
            'license': item.get('license', 'unspecified'),
            'installed': is_ready,
            'install_hint': item.get('install_hint', 'Configure path in harness/local-private/tool_paths.json or PATH'),
            'detector': item.get('detect_cmd') or item.get('detect_path'),
        })
    return out


def section(query, deep, limit=None):
    limit = (8 if deep else 4) if limit is None else limit
    scored = _score_items(query)[:limit]
    lines = ['## Available Tools & Plugins']
    guides = set()
    for item in scored:
        desc = item['when_to_use']
        if not deep and len(desc) > 48:
            desc = desc[:45].rsplit(' ', 1)[0] + '...'
        if deep:
            state = 'installed' if present(item) else ('optional: ' + item.get('install_hint', 'not installed'))
            lic = item.get('license', '')
            suffix = f' [{state}' + (f'; license: {lic}]' if lic else ']')
            lines.append('- ' + item['id'] + ' — ' + desc + suffix)
            if 'skill_path' in item:
                guides.add(skill(item))
        else:
            state = 'installed' if present(item) else 'optional, ' + item.get('license', 'license unknown')
            lines.append('- ' + item['id'] + ' — ' + desc + f' [{state}]')
    if len(lines) == 1:
        lines.append('No matching verified tools.')
    else:
        lines.append('How to get an optional one: harness/doctor.py --recommend "<task>".')
    for path in sorted(guides):
        lines.extend([path.relative_to(ROOT).as_posix(), path.read_text(encoding='utf8')])
    return lines + ['']
