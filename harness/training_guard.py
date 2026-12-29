"""Enforce AI-training and redistribution boundaries on third-party digital human and proprietary assets.

UE 5.6+ MetaHumans ship under the Unreal Engine EULA (permitted in any engine below the revenue threshold),
while legacy UE <= 5.5 MetaHumans and City Sample sub-packs remain UE-Only. Across every version, Epic's
MetaHuman terms and Reallusion's ActorCore EULA strictly forbid using their characters, DNA files, meshes,
textures or captures to build datasets or train/test AI models. OpenRigLogic (MIT) code and MPFB2 / CharMorph
Vitruvian (CC0) outputs are exempt.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# Identifiers that carry a strict No-AI-Training clause on assets, meshes, DNA rigs and captures.
# Use non-alphanumeric boundaries so underscore-separated filenames like SK_MetaHuman_Hero.glb match cleanly.
NO_AI_ASSET_RE = re.compile(
    r'(?i)(?:(?<![a-z0-9])metahumans?(?![a-z0-9])'
    r'|(?<![a-z0-9])rig_dna(?![a-z0-9])|\.dna(?![a-z0-9])'
    r'|(?<![a-z0-9])mhc[-_ ]?eula(?![a-z0-9])'
    r'|(?<![a-z0-9])actorcore(?![a-z0-9])'
    r'|(?<![a-z0-9])city[-_ ]sample(?![a-z0-9]))'
)

# Open-source code/tooling exceptions that mention MetaHuman or RigLogic in code/docs without bundling restricted character assets.
OPEN_CODE_ALLOW_RE = re.compile(
    r'(?i)(?:(?<![a-z0-9])openriglogic(?![a-z0-9])'
    r'|meta-human-dna-addon'
    r'|(?<![a-z0-9])mpfb2?(?![a-z0-9])'
    r'|(?<![a-z0-9])makehuman(?![a-z0-9])'
    r'|arkit[-_ ]blendshape[-_ ]helper)'
)

# Viral copyleft mesh lineages unsuitable for closed commercial game asset catalogs without full AGPL compliance.
AGPL_MESH_RE = re.compile(r'(?i)(?:(?<![a-z0-9])mb[-_ ]?lab(?![a-z0-9])|(?<![a-z0-9])agpl(?:[-_ ]?3(?:\.0)?)?(?![a-z0-9]))')

DELIVERY_LICENSES = ('CC0', 'CC-BY', 'free', 'original', 'UE-EULA', 'UE-Only')


def _text_blob(record):
    parts = []
    for key in ('id', 'title', 'url', 'uri', 'repo', 'source', 'origin', 'license',
                'artifact', 'semantic_intent', 'attribution', 'credit', 'folder'):
        val = record.get(key)
        if isinstance(val, str):
            parts.append(val)
    prov = record.get('provenance')
    if isinstance(prov, dict):
        for key in ('origin', 'attribution', 'license'):
            val = prov.get(key)
            if isinstance(val, str):
                parts.append(val)
        for sid in prov.get('source_ids', ()):
            if isinstance(sid, str):
                parts.append(sid)
    return ' | '.join(parts)


def is_training_prohibited_record(record):
    """True when a record describes MetaHuman / MHC / ActorCore / City Sample character assets or .dna rigs."""
    if not isinstance(record, dict):
        return False
    lic = str(record.get('license', '')).strip().upper()
    if lic in ('UE-EULA', 'UE-ONLY', 'MHC-EULA', 'METAHUMAN-EULA', 'ACTORCORE-EULA'):
        return True
    blob = _text_blob(record)
    if not blob:
        return False
    if OPEN_CODE_ALLOW_RE.search(blob) and str(record.get('type', '')).lower() in ('code', 'documentation', ''):
        if lic in ('MIT', 'GPL-3.0', 'GPL-3.0-OR-LATER', 'CC0', 'CC0-1.0', 'APACHE-2.0', 'BSD-3-CLAUSE'):
            return False
    return bool(NO_AI_ASSET_RE.search(blob))


def check_dataset_sources(sources):
    """Reject AI-restricted digital human or UE-only content repositories in harness/datasets/sources.json."""
    errors = []
    for key, meta in sorted((sources or {}).items()):
        rec = dict(meta, id=key) if isinstance(meta, dict) else {'id': key, 'source': str(meta)}
        if is_training_prohibited_record(rec):
            errors.append(f'dataset source {key!r} is restricted from AI dataset construction and model training')
        if AGPL_MESH_RE.search(_text_blob(rec)):
            errors.append(f'dataset source {key!r} carries AGPL/MB-Lab copyleft restrictions')
    return errors


def check_dataset_items(items_by_branch):
    """Reject dataset items extracted from AI-prohibited MetaHuman / ActorCore sources."""
    errors = []
    for branch, rows in sorted((items_by_branch or {}).items()):
        for row in rows:
            src = str(row.get('source', ''))
            path = str(row.get('path', ''))
            if path.lower().endswith('.dna') or NO_AI_ASSET_RE.search(src + ' ' + path):
                if not OPEN_CODE_ALLOW_RE.search(src + ' ' + path):
                    errors.append(f"dataset item {branch}:{row.get('id')} references AI-restricted source {src or path}")
    return errors


def check_study_files(paths):
    """Block extract_blender.py statistical mining on MetaHuman .dna rigs or restricted character exports."""
    bad = []
    for p in paths:
        s = Path(p).as_posix()
        if s.lower().endswith('.dna') or (NO_AI_ASSET_RE.search(s) and not OPEN_CODE_ALLOW_RE.search(s)):
            bad.append(Path(p).name)
    if bad:
        raise ValueError(
            'AI training and statistical dataset extraction are prohibited on MetaHuman / ActorCore files: '
            + ', '.join(sorted(bad)[:8])
        )


def validate_delivery_asset(key, item, engine):
    """Validate provenance, engine-lock rules, and no-AI-training compliance for game-local deliveries."""
    if not isinstance(item, dict):
        raise ValueError('unsupported provenance')
    lic = item.get('license')
    if item.get('human_made') is not True or lic not in DELIVERY_LICENSES:
        raise ValueError('unsupported provenance')
    blob = _text_blob(dict(item, id=str(key)))
    if AGPL_MESH_RE.search(blob):
        raise ValueError(
            f'AGPL/MB-Lab asset {key!r} cannot ship in proprietary builds; use MPFB2 (CC0) or CharMorph Vitruvian (CC0)'
        )
    if lic == 'UE-Only' and engine != 'ue5':
        raise ValueError(
            f'UE-Only asset {key!r} (such as legacy UE <= 5.5 MetaHumans or City Sample packs) requires engine ue5, not {engine}'
        )
    if (lic in ('UE-EULA', 'UE-Only') or is_training_prohibited_record(dict(item, id=str(key)))) and item.get('training_approved') is True:
        raise ValueError(f'asset {key!r} prohibits AI dataset or model training approval')
    if lic == 'CC-BY' and not str(item.get('attribution', '')).strip():
        raise ValueError('missing credit')


def audit(root=ROOT):
    """Repository-wide check: no .dna binaries tracked, and no MetaHuman/ActorCore record marked training-approved."""
    root = Path(root)
    errors = []
    sources_file = root / 'harness/datasets/sources.json'
    if sources_file.is_file():
        try:
            errors.extend(check_dataset_sources(json.loads(sources_file.read_text(encoding='utf-8'))))
        except Exception as exc:
            errors.append(f'harness/datasets/sources.json: {exc}')

    for p in sorted(root.rglob('asset-records.json')):
        if '.git' in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        try:
            rows = json.loads(p.read_text(encoding='utf-8'))
        except Exception:
            continue
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get('training_approved') is True and is_training_prohibited_record(row):
                    errors.append(f"{rel} {row.get('id')}: MetaHuman/ActorCore assets cannot set training_approved=true")

    for p in sorted(root.rglob('reference-records.json')):
        if '.git' in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        try:
            rows = json.loads(p.read_text(encoding='utf-8'))
        except Exception:
            continue
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                if (row.get('training_rights') == 'approved' or row.get('inspection') == 'training_approved') and is_training_prohibited_record(row):
                    errors.append(f"{rel} {row.get('id')}: MetaHuman/ActorCore references cannot approve AI training_rights")

    for p in sorted(root.rglob('*.dna')):
        if '.git' not in p.parts:
            errors.append(f"{p.relative_to(root).as_posix()}: binary .dna rigs belong in the local game repo, never in the public hub")

    return errors
