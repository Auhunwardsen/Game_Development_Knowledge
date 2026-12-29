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
OPTIONAL = {'detect_cmd', 'detect_path', 'skill_path', 'track', 'license', 'check'}
KINDS = {
    'ue_plugin',
    'godot_addon',
    'blender_addon',
    'cli_tool',
    'engine_runtime',
    'mcp_server',
    'asset_source',
}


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


def detected(item):
    if 'detect_path' in item:
        p = os.path.expandvars(item['detect_path'])
        local = ROOT / 'harness/local-private/tool_paths.json'
        if '$' in p and local.is_file():
            paths = json.loads(local.read_text(encoding='utf8'))
            p = re.sub(r'\$([A-Z_]+)', lambda m: paths.get(m[1], m[0]), p)
        if not p.strip() or '$' in p:
            return False
        path = ROOT / Path(p).expanduser()
        if item.get('kind') == 'asset_source':
            return path.is_dir()
        if item.get('kind') == 'ue_plugin':
            return path.is_file() and path.suffix.lower() == '.uplugin'
        return path.exists()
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


TOOL_STOPWORDS = frozenset(
    'a an the of to in on for and or is it its my i with when that this be are so from as at by not do does how make want need should too game into but use same'.split()
)


def section(query, deep, limit=None):
    limit = (8 if deep else 4) if limit is None else limit
    raw_words = set(re.findall(r'\w+', query.lower()))
    words = raw_words - TOOL_STOPWORDS
    engines = raw_words & {'blender', 'unity', 'unreal', 'godot'}
    if 'ue' in raw_words or 'ue5' in raw_words:
        engines.add('unreal')
    lines = ['## Available Tools & Plugins']
    guides = set()
    scored = []
    for index, item in enumerate(read()):
        if item['status'] != 'verified':
            continue
        targets = set(item['engines'])
        direct = item['id'].casefold() in query.casefold()
        if not direct and engines and not targets & (engines | {'any'}):
            continue
        overlap = len(words.intersection(set(re.findall(r'\w+', item['when_to_use'].lower())) - TOOL_STOPWORDS))
        engine_hit = bool(targets & engines)
        if not direct and not (engine_hit or overlap):
            continue
        scored.append((int(direct), overlap, int(engine_hit), -index, item))
    scored.sort(key=lambda row: row[:4], reverse=True)
    for _, _, _, _, item in scored[:limit]:
        desc = item['when_to_use']
        if not deep and len(desc) > 84:
            desc = desc[:81].rsplit(' ', 1)[0] + '...'
        lines.append('- ' + item['id'] + ' — ' + desc)
        if deep and 'skill_path' in item:
            guides.add(skill(item))
    if deep and len(scored) > limit:
        lines.append(f'- (+{len(scored) - limit} more matching tools in harness/toolbox.json)')
    if len(lines) == 1:
        lines.append('No matching verified tools.')
    else:
        lines.append('Check local availability with doctor.py before use.')
    for path in sorted(guides):
        lines.extend([path.relative_to(ROOT).as_posix(), path.read_text(encoding='utf8')])
    return lines + ['']
