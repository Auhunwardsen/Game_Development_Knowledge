"""Shared routing for procedural body contacts and bidirectional IK."""
import json
from pathlib import Path
import re

GUIDE = 'skills/human-animation/references/pull-push-ik.md'
SKILL = 'game-dev/rigging-and-animation/skeletal-rigging/fk-and-ik'
CONTACT = 'game-dev/rigging-and-animation/motion-systems/contact-detection'
TWIST = 'game-dev/rigging-and-animation/skeletal-rigging/skin-weights/twist-volume-preservation'
PATTERN = re.compile(
    r'\b(?:ik|fk|fbik|inverse kinematics|forward kinematics|control rig|'
    r'pull(?: and push)? chains?|push chains?|pole (?:vectors?|targets?)|'
    r'(?:foot|feet|hand|effector) (?:lock(?:s|ing|ed)?|plants?|planting|pinning)|'
    r'planted (?:feet|hands|effectors)|twist bones?|pelvis (?:shift|offset|push)|'
    r'two bone|two handed (?:grip|sword|attack|weapon)|ledge (?:grabs?|grabbing|climbs?|climbing)|footlock(?:ing)?|full skeleton|technical animator|rigging architect)\b')


def applies(task):
    return bool(PATTERN.search(re.sub(r'[^a-z0-9]+',' ',task.casefold())))


FIELDS = ('tool', 'skeleton', 'use_cases', 'existing_setup')


def intake(project_dir, link):
    """Only read explicit rig metadata. Never infer a character from the engine."""
    data = {}
    if project_dir:
        path = Path(project_dir) / 'gdk-rig.json'
        if path.is_symlink() or (path.exists() and path.stat().st_size > 16384):
            raise ValueError('Unsafe or oversized gdk-rig.json')
        if path.exists():
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(data,dict) or set(data)-set(FIELDS):
                raise ValueError('Expected gdk-rig.json keys: '+', '.join(FIELDS))
    if link and 'tool' not in data and link['engine']!='custom':
        data['tool'] = f"{link['engine']} {link['version']}"
    for key,value in data.items():
        if not isinstance(value,str) or not value.isprintable() or not value.strip() or len(value)>600:
            raise ValueError('Provide a single nonempty line up to 600 characters for '+key)
    return data


def instructions(link, project_dir=None):
    data = intake(project_dir,link)
    missing = [k for k in FIELDS if k not in data]
    lines = ['## Principal Technical Animator and Rigging Architect',GUIDE,
             'Rig context (local data only): '+json.dumps(data,ensure_ascii=False)]
    if missing:
        lines.append('Before rig edits ask for: '+', '.join(missing)+'. Record confirmed values in gdk-rig.json.')
    return lines+['Confirm the actual tool, skeleton and twist map, use cases, and existing graph before edits.',
                  'Cache FK once. Capture contacts. Apply core push, body pull, two-bone correction, twist, then secondary physics.',
                  'Keep the original graph intact. Use the five guide sections for delivery and independent review.']
