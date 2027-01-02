#!/usr/bin/env python3
"""Universal multi-archetype, multi-style Action & Animation Forensics Engine.

Supports:
  - Action archetypes (`archetype` or `archetypes`):
      * melee_coupled    : held weapons, coupled Body+Weapon CoM, swept blade arc, recoil/hitstop
      * projectile_spawn : ranged shots, spells, thrown items, emitter clearance, anti-tunneling sweep, caster recoil
      * ability_aoe_beam : shockwaves, bells/pulses, beams, summons, telegraph->active->dissipate, visual/hitbox sync
      * dash_transform   : lunges, pounces, dodge-rolls, mid-move form swaps (e.g. human->wolf continuity)
  - Pluggable motion styles (`motion_style`) — separates Tier 1 universal bugs from Tier 2 style physics:
      * grounded_heavy     : Earth-scaled gravity, torque buildup, CoM support balance, physical recoil
      * stepped_hd2d_anime : Allows 2s/3s stepped holds, 1-frame smears, hitstop freezes & declared air-stall windows
      * arcade_snappy      : Allows 1-3f startups, cancels, double-jumps & custom gravity curves (checks FPS parity)
      * floating_zero_g    : Levitating casters, flyers & zero-G actors (waives foot-plant/gravity drop, checks smooth drift)
  - Real 3D collision & rig checks:
      * Capsule/segment solid collision + floor penetration + optional Blender deformed-mesh BVHTree overlap records
      * 1-frame IK / elbow / knee bend-plane pole-flip detection
      * Interrupt / cancellation phantom-hit verification (`cancel_trace`)
  - Built-in physics authoring helpers (`coupled_body_offset`, `ballistic_z`, `damped_recoil`, `blender_bvh_probe`)
  - Self-contained interactive HTML onion-skin & telemetry scrubber (`--html OUT.html`)

Usage:
  python tools/action_forensics.py CLIP.json [--motion-style STYLE] [--archetype ARCH ...] [--html OUT.html] [--json]
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
from pathlib import Path
import sys
from typing import Any

MOTION_STYLES: dict[str, dict[str, Any]] = {
    'grounded_heavy': {
        'description': 'Grounded physical combat with Earth-scaled gravity, inertia ramp-up, CoM balance, and recoil.',
        'allow_stepped_holds': False,
        'allow_air_stall': False,
        'enforce_gravity': True,
        'gravity_tol': (0.72, 1.30),
        'max_vertical_g': 4.5,
        'enforce_footing': True,
        'foot_slip_tier': 'tier1',
        'max_foot_slip_m': 0.025,
        'enforce_com_balance': True,
        'com_tier': 'tier1',
        'max_unbalanced_s': 0.50,
        'max_post_hit_freeze_s': 0.16,
        'max_instant_accel_ratio': 0.58,
        'weight_tier': 'tier1',
        'recoil_tier': 'tier2',
    },
    'stepped_hd2d_anime': {
        'description': 'HD-2D / stylized limited-frame & anime combat: permits stepped 2s/3s holds, hitstop, smears, and declared air-stalls.',
        'allow_stepped_holds': True,
        'allow_air_stall': True,
        'enforce_gravity': True,
        'gravity_tol': (0.55, 1.65),
        'max_vertical_g': 8.0,
        'enforce_footing': True,
        'foot_slip_tier': 'tier2',
        'max_foot_slip_m': 0.035,
        'enforce_com_balance': True,
        'com_tier': 'tier2',
        'max_unbalanced_s': 0.65,
        'max_post_hit_freeze_s': 0.30,
        'max_instant_accel_ratio': 0.82,
        'weight_tier': 'tier2',
        'recoil_tier': 'tier2',
    },
    'arcade_snappy': {
        'description': 'Snappy arcade / character-action: instant startups, animation cancels, custom jump/fall gravity.',
        'allow_stepped_holds': True,
        'allow_air_stall': True,
        'enforce_gravity': False,
        'gravity_tol': (0.10, 4.00),
        'max_vertical_g': 20.0,
        'enforce_footing': False,
        'foot_slip_tier': 'tier2',
        'max_foot_slip_m': 0.060,
        'enforce_com_balance': False,
        'com_tier': 'tier2',
        'max_unbalanced_s': 99.0,
        'max_post_hit_freeze_s': 0.38,
        'max_instant_accel_ratio': 0.98,
        'weight_tier': 'tier2',
        'recoil_tier': 'tier2',
    },
    'floating_zero_g': {
        'description': 'Levitating casters, aerial creatures, ghosts, and zero-G combat.',
        'allow_stepped_holds': True,
        'allow_air_stall': True,
        'enforce_gravity': False,
        'gravity_tol': (-2.0, 2.0),
        'max_vertical_g': 12.0,
        'enforce_footing': False,
        'foot_slip_tier': 'tier2',
        'max_foot_slip_m': 0.10,
        'enforce_com_balance': False,
        'com_tier': 'tier2',
        'max_unbalanced_s': 99.0,
        'max_post_hit_freeze_s': 0.35,
        'max_instant_accel_ratio': 0.88,
        'weight_tier': 'tier2',
        'recoil_tier': 'tier2',
        'enforce_hover_smoothness': True,
    },
}

ARCHETYPES = ('melee_coupled', 'projectile_spawn', 'ability_aoe_beam', 'dash_transform')


# ---------------------------------------------------------------------------
# Vector & Geometry Helpers (2D & 3D)
# ---------------------------------------------------------------------------

def _sub(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> list[float]:
    return [float(x) - float(y) for x, y in zip(a, b)]


def _add(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> list[float]:
    return [float(x) + float(y) for x, y in zip(a, b)]


def _scale(a: list[float] | tuple[float, ...], k: float) -> list[float]:
    return [float(x) * k for x in a]


def _dot(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> float:
    return sum(float(x) * float(y) for x, y in zip(a, b))


def _cross3(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> list[float]:
    ax, ay, az = float(a[0]), float(a[1]), float(a[2]) if len(a) > 2 else 0.0
    bx, by, bz = float(b[0]), float(b[1]), float(b[2]) if len(b) > 2 else 0.0
    return [ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx]


def _norm(a: list[float] | tuple[float, ...]) -> float:
    return math.sqrt(sum(float(x) * float(x) for x in a))


def _dist(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> float:
    return _norm(_sub(a, b))


def _angle_deg(a: list[float] | tuple[float, ...], b: list[float] | tuple[float, ...]) -> float:
    na, nb = _norm(a), _norm(b)
    if na < 1e-9 or nb < 1e-9:
        return 0.0
    cos_v = max(-1.0, min(1.0, _dot(a, b) / (na * nb)))
    return math.degrees(math.acos(cos_v))


def point_segment_dist(p: list[float], a: list[float], b: list[float]) -> float:
    d = _sub(b, a)
    n2 = _dot(d, d)
    t = max(0.0, min(1.0, _dot(_sub(p, a), d) / n2)) if n2 > 1e-12 else 0.0
    proj = [float(a[i]) + t * d[i] for i in range(len(a))]
    return _dist(p, proj)


def segment_segment_dist(p: list[float], q: list[float], a: list[float], b: list[float]) -> float:
    d1, d2, r = _sub(q, p), _sub(b, a), _sub(p, a)
    A, E, B, C, F = _dot(d1, d1), _dot(d2, d2), _dot(d1, d2), _dot(d1, r), _dot(d2, r)
    den = A * E - B * B
    best = min(
        point_segment_dist(p, a, b),
        point_segment_dist(q, a, b),
        point_segment_dist(a, p, q),
        point_segment_dist(b, p, q),
    )
    if den > 1e-9 * A * E and den > 0.0:
        s = (B * F - C * E) / den
        t = (A * F - B * C) / den
        if 0.0 <= s <= 1.0 and 0.0 <= t <= 1.0:
            diff = [r[i] + s * d1[i] - t * d2[i] for i in range(len(r))]
            best = min(best, _norm(diff))
    return best


def _runs(flags: list[bool]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for idx, val in enumerate(flags):
        if val:
            if out and out[-1][1] == idx - 1:
                out[-1] = (out[-1][0], idx)
            else:
                out.append((idx, idx))
    return out


# ---------------------------------------------------------------------------
# Reusable Authoring Physics Solvers (for Blender / Engine Animation Scripts)
# ---------------------------------------------------------------------------

def coupled_body_offset(
    body_mass_kg: float,
    weapon_mass_kg: float,
    weapon_com_world: tuple[float, float, float] | list[float],
    support_xy: tuple[float, float] = (0.0, 0.0),
) -> tuple[float, float]:
    """Return horizontal (dx, dy) pelvis/torso counter-offset keeping shared CoM over `support_xy`."""
    if body_mass_kg <= 0:
        raise ValueError('body_mass_kg must be positive')
    ratio = max(0.0, float(weapon_mass_kg)) / float(body_mass_kg)
    wx, wy = float(weapon_com_world[0]), float(weapon_com_world[1])
    sx, sy = float(support_xy[0]), float(support_xy[1])
    dx = sx - ratio * (wx - sx)
    dy = sy - ratio * (wy - sy)
    return (dx, dy)


def ballistic_z(z_start: float, z_end: float, t: float, duration: float, g: float = 9.81) -> float:
    """Exact parabolic height z(t) under gravity `g` for t in [0, duration]. Never floats or hangs."""
    if duration <= 1e-6:
        return float(z_end)
    tau = max(0.0, min(float(duration), float(t)))
    vz0 = (float(z_end) - float(z_start) + 0.5 * float(g) * duration * duration) / duration
    return float(z_start) + vz0 * tau - 0.5 * float(g) * tau * tau


def damped_recoil(t_since_event: float, amplitude: float, decay: float = 6.5, freq_hz: float = 4.2) -> float:
    """Under-damped spring recoil response after a heavy strike, bell ring, or spell blast."""
    if t_since_event < 0.0:
        return 0.0
    return float(amplitude) * math.exp(-float(decay) * t_since_event) * math.sin(2.0 * math.pi * float(freq_hz) * t_since_event)


def overlap_depth(a: tuple, b: tuple, hits: list[tuple[int, int]]) -> float | None:
    """Deepest point of either surface inside the other, in metres; None when no sampled point lies inside.

    a and b are (verts, polys, tree) with outward faces. A closed mesh is tested against every corner of the
    other one. An open mesh, such as a cloth sheet, has an inside only near its surface, so there only the
    touching faces count and the answer is the least it can be."""
    deep = None
    for (verts, polys, _), (shell, skin, other), side in ((a, b, 0), (b, a, 1)):
        points = set()
        edges: dict[tuple[int, int], int] = {}
        for face in skin:
            for p, q in zip(face, [*face[1:], face[0]]):
                edges[min(p, q), max(p, q)] = edges.get((min(p, q), max(p, q)), 0) + 1
        if all(n == 2 for n in edges.values()):
            low, high = ([pick(v[k] for v in shell) for k in range(3)] for pick in (min, max))
            points.update(tuple(v) for v in verts if all(low[k] <= v[k] <= high[k] for k in range(3)))
        for face in {h[side] for h in hits}:
            corners = [verts[k] for k in polys[face]]
            points.update(tuple(c) for c in corners)
            points.update(tuple((p + q) / 2) for p, q in zip(corners, corners[1:] + corners[:1]))
            points.add(tuple(sum(corners[1:], corners[0].copy()) / len(corners)))
        for point in points:
            at, normal, _, far = other.find_nearest(point)
            if at is not None and sum((p - q) * n for p, q, n in zip(point, at, normal)) < 0:
                deep = max(deep or 0.0, far)
    return deep


GRIP_TOL = 0.02 / 1.8  # share of body height: 2 cm on an adult, the limit of the props card and exams/grade_animations.py


def blender_bvh_probe(
    mesh_objects: list[Any],
    depsgraph: Any = None,
    ignore_pairs: set[str] | tuple[str, ...] = (),
    ground_z: float | None = 0.0,
    ground_tol: float = 0.008,
) -> list[dict[str, Any]]:
    """Run inside Blender 5.x (`bpy`) to record real deformed triangle-mesh BVHTree overlaps on the active frame."""
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
    from mathutils.bvhtree import BVHTree  # type: ignore

    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    ignore = set(ignore_pairs)
    trees: list[tuple[str, tuple]] = []
    overlaps: list[dict[str, Any]] = []

    for obj in mesh_objects:
        if obj is None or getattr(obj, 'type', None) != 'MESH' or getattr(obj, 'hide_render', False):
            continue
        eval_obj = obj.evaluated_get(dg)
        mesh = eval_obj.to_mesh()
        try:
            mw = eval_obj.matrix_world
            verts = [mw @ v.co for v in mesh.vertices]
            polys = [tuple(p.vertices) for p in mesh.polygons]
            if not verts or not polys:
                continue
            min_z = min(v.z for v in verts)
            trees.append((obj.name, (verts, polys, BVHTree.FromPolygons(verts, polys))))
            if ground_z is not None and f'{obj.name}+floor' not in ignore and 'floor' not in ignore:
                pen = float(ground_z) - float(min_z)
                if pen > ground_tol:
                    overlaps.append({'pair': f'{obj.name}+floor', 'count': 1, 'depth_m': round(pen, 4)})
        finally:
            eval_obj.to_mesh_clear()

    for i in range(len(trees)):
        name_a, mesh_a = trees[i]
        for j in range(i + 1, len(trees)):
            name_b, mesh_b = trees[j]
            key1, key2 = f'{name_a}+{name_b}', f'{name_b}+{name_a}'
            if key1 in ignore or key2 in ignore:
                continue
            hits = mesh_a[2].overlap(mesh_b[2])
            if hits:
                depth = overlap_depth(mesh_a, mesh_b, hits)
                overlaps.append({'pair': key1, 'count': len(hits), 'depth_m': None if depth is None else round(depth, 4)})
    return overlaps


# ---------------------------------------------------------------------------
# Normalization & Archetype Inference
# ---------------------------------------------------------------------------

def infer_archetypes(clip: dict[str, Any], override: list[str] | None = None) -> list[str]:
    if override:
        bad = [a for a in override if a not in ARCHETYPES]
        if bad:
            raise ValueError(f'Unknown archetype(s): {bad}')
        return list(dict.fromkeys(override))
    raw = clip.get('archetypes') or ([clip['archetype']] if clip.get('archetype') else [])
    if raw:
        bad = [a for a in raw if a not in ARCHETYPES]
        if bad:
            raise ValueError(f'Unknown archetype(s): {bad}')
        return list(dict.fromkeys(raw))
    events = clip.get('events') or {}
    frames = clip.get('frames') or []
    found: list[str] = []
    if any(f.get('aoe') or f.get('beam') for f in frames) or 'active_start' in events:
        found.append('ability_aoe_beam')
    if any(f.get('form') for f in frames) or 'transform' in events:
        found.append('dash_transform')
    if 'release' in events or any(f.get('projectile') for f in frames):
        found.append('projectile_spawn')
    if not found:
        found.append('melee_coupled')
    return found


def _normalize_body_and_feet(clip: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Support both full v2 clips and legacy `chain_v1b.json` (`_ank` without `body` block)."""
    frames = clip['frames']
    H = float(clip['height'])
    fps = float(clip['fps'])
    raw_body = clip.get('body')
    if isinstance(raw_body, str) and raw_body.startswith('none:'):
        return {'disabled': raw_body}, frames

    dim = len(frames[0]['source'])
    body: dict[str, Any] = dict(raw_body) if isinstance(raw_body, dict) else {}
    body.setdefault('up', 2 if dim >= 3 else 1)
    body.setdefault('up_sign', 1)
    body.setdefault('ground', 0.0)
    body.setdefault('height_m', H if H < 10.0 else 1.75)
    body.setdefault('gravity', 1.0)
    body.setdefault('overlaps', {})

    # Infer weapon metadata for legacy clips when `tip` + `object` exist on frames
    if 'weapon' not in body:
        lengths = [
            _dist(f['tip'], f['object'])
            for f in frames
            if f.get('tip') is not None and f.get('object') is not None
        ]
        max_len = max(lengths) if lengths else 0.0
        if max_len > 0.05 * H and 'release' not in (clip.get('events') or {}):
            scale_m = float(body['height_m']) / H
            body['weapon'] = {
                'mass_kg': 9.0,
                'length_m': round(max_len * scale_m, 3),
                'radius': round(0.025 * H, 4),
            }
        else:
            body['weapon'] = 'none: ranged or unarmed'

    up = int(body['up'])
    sg = int(body['up_sign'])
    ground = float(body['ground'])
    high = lambda p: sg * (float(p[up]) - ground)

    # Auto-hydrate `feet` from legacy `_ank` when explicit `feet` is absent
    norm_frames: list[dict[str, Any]] = []
    for idx, f in enumerate(frames):
        nf = dict(f)
        if 'feet' not in nf and isinstance(nf.get('_ank'), dict):
            feet_map: dict[str, Any] = {}
            for side, pos in nf['_ank'].items():
                prev_pos = frames[max(0, idx - 1)].get('_ank', {}).get(side, pos)
                step_spd = _dist(pos, prev_pos) * fps
                is_low = high(pos) <= 0.075 * H
                feet_map[side] = {'at': list(pos), 'planted': bool(is_low and step_spd < 0.45 * H)}
            nf['feet'] = feet_map
        norm_frames.append(nf)
    return body, norm_frames


# ---------------------------------------------------------------------------
# Core Multi-Archetype, Multi-Style Forensics Engine
# ---------------------------------------------------------------------------

def analyze_clip(
    clip: dict[str, Any],
    motion_style: str | None = None,
    archetypes_override: list[str] | None = None,
) -> dict[str, Any]:
    style_name = motion_style or clip.get('motion_style') or 'grounded_heavy'
    if style_name not in MOTION_STYLES:
        raise ValueError(f'Unknown motion_style {style_name!r}; choose from {sorted(MOTION_STYLES)}')
    style = MOTION_STYLES[style_name]
    archetypes = infer_archetypes(clip, archetypes_override)

    frames_raw = clip.get('frames')
    fps = float(clip.get('fps', 0))
    H = float(clip.get('height', 0))
    events = clip.get('events') or {}
    cues = clip.get('cues') or {}
    if not isinstance(frames_raw, list) or len(frames_raw) < 3 or fps <= 0 or H <= 0:
        raise ValueError('Clip requires fps > 0, height > 0, and at least 3 frames')

    dt = 1.0 / fps
    n = len(frames_raw)
    dim = len(frames_raw[0]['source'])
    for idx, f in enumerate(frames_raw):
        for key in ('source', 'object', 'tip', 'target', 'root', 'second', 'second_grip', 'com'):
            pt = f.get(key)
            if pt is not None:
                if len(pt) != dim or not all(math.isfinite(float(v)) for v in pt):
                    raise ValueError(f'Frame {idx} field {key!r} has invalid dimension or non-finite value')

    body, frames = _normalize_body_and_feet(clip)
    tier1: list[dict[str, Any]] = []
    tier2: list[dict[str, Any]] = []
    passed_checks: list[str] = []

    def flag(tier: str, code: str, frame: int | None, message: str, fix_recipe: str | None = None) -> None:
        recipe = fix_recipe or DEFAULT_FIX_RECIPES.get(code, 'Inspect frame in --html scrubber and re-solve trajectory.')
        item = {'code': code, 'frame': frame, 'message': message, 'fix_recipe': recipe}
        if tier == 'tier1':
            tier1.append(item)
        else:
            tier2.append(item)

    # 1. Universal Event & Cue Order Checks (Tier 1)
    ordered_keys = [k for k in ('telegraph_start', 'start', 'release', 'active_start', 'contact', 'active_end', 'end') if k in events and events[k] is not None]
    event_vals = [int(events[k]) for k in ordered_keys]
    if any(v < 0 or v >= n for v in event_vals):
        flag('tier1', 'event_out_of_bounds', None, f'Event frame out of bounds [0, {n - 1}]: {events}')
    elif event_vals != sorted(event_vals):
        flag('tier1', 'event_order_broken', None, f'Events out of chronological order: { {k: events[k] for k in ordered_keys} }')
    else:
        passed_checks.append('event_order')

    hit_frame = events.get('contact', events.get('active_start'))
    dmg_cue = cues.get('damage')
    if isinstance(dmg_cue, dict) and isinstance(dmg_cue.get('frame'), int):
        if hit_frame is not None and dmg_cue['frame'] < int(hit_frame):
            flag('tier1', 'damage_before_contact', dmg_cue['frame'], f'Damage cue fires at frame {dmg_cue["frame"]} before contact/active frame {hit_frame}')
        else:
            passed_checks.append('damage_cue_timing')

    # 2. Universal Cancel / Interrupt Cleanup Check (Tier 1)
    cancel_trace = clip.get('cancel_trace')
    if isinstance(cancel_trace, dict) and isinstance(cancel_trace.get('frames'), list):
        c_frame = int(cancel_trace.get('cancel_frame', 0))
        lingering = [
            idx for idx, cf in enumerate(cancel_trace['frames'])
            if idx > c_frame + 1 and (cf.get('active_hitbox') or cf.get('damage_awarded') or cf.get('loop_fx_playing'))
        ]
        if lingering:
            flag('tier1', 'cancel_phantom_hit', lingering[0], f'Cancelled action still has active hitbox/damage/loop after frame {c_frame} (at frame {lingering[0]})')
        else:
            passed_checks.append('cancel_cleanup')

    # 3. Universal Solid Capsule, Floor & Deformed Mesh BVH Collision Checks (Tier 1)
    if not body.get('disabled'):
        up = int(body['up'])
        sg = int(body['up_sign'])
        ground = float(body['ground'])
        scale_m = float(body['height_m']) / H
        high = lambda p: sg * (float(p[up]) - ground)
        flat = lambda p: [float(x) for i, x in enumerate(p) if i != up]
        skip_overlaps = set(body.get('overlaps', {}).keys()) if isinstance(body.get('overlaps'), dict) else set(body.get('overlaps') or [])
        pen_tol = 0.012 * H
        weapon = body.get('weapon')
        armed = isinstance(weapon, dict)
        rel_frame = events.get('release')
        is_held = lambda i: frames[i].get('object') is not None and (rel_frame is None or i <= int(rel_frame))

        # Capsule self-collision & floor checks
        if all(isinstance(f.get('parts'), dict) and f['parts'] for f in frames):
            part_names = sorted(frames[0]['parts'].keys())
            inside_caps = lambda f, a, b: (
                float(f['parts'][a][2]) + float(f['parts'][b][2])
                - segment_segment_dist(f['parts'][a][0], f['parts'][a][1], f['parts'][b][0], f['parts'][b][1])
            )
            valid_pairs = [
                (a, b)
                for idx_a, a in enumerate(part_names)
                for b in part_names[idx_a + 1:]
                if inside_caps(frames[0], a, b) <= 0.0
                and f'{a}+{b}' not in skip_overlaps
                and f'{b}+{a}' not in skip_overlaps
            ]
            worst_hits: dict[tuple[str, str], tuple[float, int, int]] = {}
            for i, f in enumerate(frames):
                tip_pt = f.get('tip') or f.get('object')
                for pname, (p0, p1, rad) in f['parts'].items():
                    if style_name != 'floating_zero_g' and f'{pname}+floor' not in skip_overlaps and f'{pname} and floor' not in skip_overlaps:
                        floor_pen = float(rad) - min(high(p0), high(p1))
                        if floor_pen > pen_tol:
                            prev = worst_hits.get((pname, 'floor'), (0.0, i, 0))
                            worst_hits[(pname, 'floor')] = (max(prev[0], floor_pen), i if floor_pen > prev[0] else prev[1], prev[2] + 1)
                    if armed and is_held(i) and tip_pt is not None and pname not in skip_overlaps and f'weapon+{pname}' not in skip_overlaps:
                        w_pen = float(rad) + float(weapon.get('radius', 0.02 * H)) - segment_segment_dist(f['object'], tip_pt, p0, p1)
                        if w_pen > pen_tol:
                            prev = worst_hits.get(('weapon', pname), (0.0, i, 0))
                            worst_hits[('weapon', pname)] = (max(prev[0], w_pen), i if w_pen > prev[0] else prev[1], prev[2] + 1)
                if armed and f.get('object') is not None and tip_pt is not None and 'floor' not in skip_overlaps and 'weapon+floor' not in skip_overlaps:
                    wf_pen = -min(high(f['object']), high(tip_pt))
                    if wf_pen > pen_tol:
                        prev = worst_hits.get(('weapon', 'floor'), (0.0, i, 0))
                        worst_hits[('weapon', 'floor')] = (max(prev[0], wf_pen), i if wf_pen > prev[0] else prev[1], prev[2] + 1)
                for a, b in valid_pairs:
                    c_pen = inside_caps(f, a, b)
                    if c_pen > pen_tol:
                        prev = worst_hits.get((a, b), (0.0, i, 0))
                        worst_hits[(a, b)] = (max(prev[0], c_pen), i if c_pen > prev[0] else prev[1], prev[2] + 1)

            if worst_hits:
                for (a, b), (depth, f_idx, count) in sorted(worst_hits.items()):
                    flag('tier1', 'solid_penetration', f_idx, f'{a} penetrates {b} by {depth / H:.1%} of height (worst at frame {f_idx}, {count} frames total)')
            else:
                passed_checks.append('solid_capsules')

        # Deformed mesh BVH overlap records (from Blender `blender_bvh_probe`)
        bvh_worst: dict[str, tuple[int, float, int]] = {}
        unmeasured: dict[str, int] = {}
        for i, f in enumerate(frames):
            for ov in f.get('bvh_overlaps') or []:
                pair = str(ov.get('pair', 'mesh+mesh'))
                if pair in skip_overlaps or ov.get('phase_through'):
                    continue
                if ov.get('depth_m') is None:
                    unmeasured.setdefault(pair, i)
                    continue
                depth_m = float(ov['depth_m'])
                cnt = int(ov.get('count', 1))
                if depth_m > 0.008 * float(body['height_m']):
                    prev = bvh_worst.get(pair, (0, 0.0, i))
                    bvh_worst[pair] = (max(prev[0], cnt), max(prev[1], depth_m), i if depth_m > prev[1] else prev[2])
        for pair, (cnt, depth_m, f_idx) in sorted(bvh_worst.items()):
            flag('tier1', 'bvh_mesh_intersection', f_idx, f'Deformed mesh BVH overlap on {pair} ({cnt} triangle pairs, ~{depth_m * 100:.1f} cm at frame {f_idx})')
        for pair, f_idx in sorted(unmeasured.items()):
            flag('tier2', 'bvh_depth_not_measured', f_idx, f'{pair} touch at frame {f_idx}, but the depth could not be measured. Look at it')
        if any('bvh_overlaps' in f for f in frames) and not bvh_worst and not unmeasured:
            passed_checks.append('bvh_mesh_clean')

        # 1-Frame IK Bend-Plane Pole Flip Check (Tier 1)
        if dim >= 3 and any(isinstance(f.get('joints'), dict) for f in frames):
            prev_normals: dict[str, list[float]] = {}
            flipped_joints: set[str] = set()
            for i, f in enumerate(frames):
                for jname, triplet in (f.get('joints') or {}).items():
                    if len(triplet) != 3:
                        continue
                    u = _sub(triplet[1], triplet[0])
                    v = _sub(triplet[2], triplet[1])
                    bend_deg = _angle_deg(u, v)
                    if bend_deg < 14.0:
                        prev_normals.pop(jname, None)
                        continue
                    nrm = _cross3(u, v)
                    if _norm(nrm) > 1e-6:
                        if jname in prev_normals and jname not in flipped_joints:
                            flip = _angle_deg(prev_normals[jname], nrm)
                            if flip > 95.0:
                                flipped_joints.add(jname)
                                flag('tier1', 'ik_pole_flip', i, f'IK joint {jname!r} flips bend plane by {flip:.0f} deg in 1 frame at frame {i}')
                        prev_normals[jname] = nrm
            if not flipped_joints:
                passed_checks.append('ik_pole_stability')

    # 4. Telemetry Extraction (Speed, Angular Speed, CoM Height, Clearance)
    tip_speeds_mps = [0.0] * n
    ang_speeds_rads = [0.0] * n
    com_heights_m = [0.0] * n
    scale_m = (float(body['height_m']) / H) if not body.get('disabled') else 1.0
    up_idx = int(body.get('up', 2 if dim >= 3 else 1))
    up_sgn = int(body.get('up_sign', 1))
    ground_v = float(body.get('ground', 0.0))
    high_m = lambda p: up_sgn * (float(p[up_idx]) - ground_v) * scale_m

    for i, f in enumerate(frames):
        if f.get('com') is not None:
            com_heights_m[i] = round(high_m(f['com']), 4)
        elif f.get('root') is not None:
            com_heights_m[i] = round(high_m(f['root']), 4)
        pt_now = f.get('tip') or (f.get('projectile') or {}).get('pos') or f.get('object')
        pt_prev = frames[i - 1].get('tip') or (frames[i - 1].get('projectile') or {}).get('pos') or frames[i - 1].get('object') if i > 0 else None
        if i > 0 and pt_now is not None and pt_prev is not None:
            tip_speeds_mps[i] = round(_dist(pt_now, pt_prev) * scale_m / dt, 3)
        if i > 0 and f.get('tip') is not None and f.get('object') is not None and frames[i - 1].get('tip') is not None and frames[i - 1].get('object') is not None:
            d_now = _sub(f['tip'], f['object'])
            d_prev = _sub(frames[i - 1]['tip'], frames[i - 1]['object'])
            ang_speeds_rads[i] = round(math.radians(_angle_deg(d_now, d_prev)) / dt, 3)

    # 5. Motion-Style Body Physics (Footing, CoM Balance, Ballistic Gravity, Hover Smoothness)
    if not body.get('disabled'):
        flat = lambda p: [float(x) for i, x in enumerate(p) if i != up_idx]
        has_feet = all(isinstance(f.get('feet'), dict) and f['feet'] for f in frames)
        has_com = all(f.get('com') is not None for f in frames)
        planted_pts = lambda i: [v['at'] for v in frames[i]['feet'].values() if v.get('planted')] if has_feet else []

        if has_feet and style.get('enforce_footing'):
            max_slip = float(style['max_foot_slip_m'])
            slip_tier = str(style['foot_slip_tier'])
            slipped = False
            for foot_name in frames[0]['feet']:
                for a, z in _runs([bool(f['feet'][foot_name].get('planted')) for f in frames]):
                    pts = [frames[k]['feet'][foot_name]['at'] for k in range(a, z + 1)]
                    slip = max(_dist(flat(p), flat(pts[0])) for p in pts) * scale_m
                    if slip > max_slip:
                        slipped = True
                        flag(slip_tier, 'planted_foot_slip', a, f'Foot {foot_name!r} slides {slip * 100:.1f} cm while planted (frames {a}..{z})')
            if not slipped:
                passed_checks.append('foot_planting')

        if has_feet and has_com and style.get('enforce_com_balance'):
            unbalanced: list[bool] = []
            for i in range(n):
                p_down = planted_pts(i)
                if not p_down:
                    unbalanced.append(False)
                    continue
                j, k = max(0, i - 1), min(n - 1, i + 1)
                vel = [(b_v - a_v) * scale_m / max(dt, (k - j) * dt) for a_v, b_v in zip(flat(frames[j]['com']), flat(frames[k]['com']))]
                h_com = max(0.12, com_heights_m[i])
                xco = [c_v * scale_m + v_v / math.sqrt(9.81 / h_com) for c_v, v_v in zip(flat(frames[i]['com']), vel)]
                sup = [[x * scale_m for x in flat(p)] for p in p_down]
                min_d = min(point_segment_dist(xco, s0, s1) for s0 in sup for s1 in sup)
                unbalanced.append(min_d > 0.14 * float(body['height_m']))
            bal_tier = str(style['com_tier'])
            max_unbal = float(style['max_unbalanced_s'])
            bal_failed = False
            for a, z in _runs(unbalanced):
                if (z - a + 1) * dt > max_unbal or z == n - 1:
                    bal_failed = True
                    flag(bal_tier, 'com_off_balance', a, f'Extrapolated CoM stays outside support feet for {(z - a + 1) * dt:.2f}s (frames {a}..{z})')
            if not bal_failed:
                passed_checks.append('com_balance')

        if has_feet and has_com and style.get('enforce_gravity'):
            g_expected = 9.81 * float(body.get('gravity', 1.0))
            stall_windows = clip.get('air_stall_windows') or []
            in_stall = lambda idx: bool(style['allow_air_stall']) and any(int(w[0]) <= idx <= int(w[1]) for w in stall_windows)
            airborne_flags = [not planted_pts(i) and not in_stall(i) for i in range(n)]
            grav_failed = False
            for a, z in _runs(airborne_flags):
                span = z - a
                if span < 4 or span * dt < 0.10:
                    continue
                # Check if airborne CoM rises mid-flight after initial launch frame without upward impulse
                air_z = com_heights_m[a:z + 1]
                # Quadratic least-squares acceleration estimate: z(t) ~ z0 + v0*t - 0.5*acc*t^2
                ts = [(k - span / 2.0) * dt for k in range(span + 1)]
                m2 = sum(t * t for t in ts) / len(ts)
                m4 = sum(t ** 4 for t in ts) / len(ts)
                y0 = sum(air_z) / len(air_z)
                y2 = sum(t * t * y for t, y in zip(ts, air_z)) / len(ts)
                acc_down = -2.0 * (y2 - m2 * y0) / max(1e-9, (m4 - m2 * m2))
                lo_g, hi_g = style['gravity_tol']
                if not (lo_g * g_expected <= acc_down <= hi_g * g_expected):
                    grav_failed = True
                    tier_g = 'tier1' if acc_down <= 0.15 * g_expected else ('tier1' if style_name == 'grounded_heavy' else 'tier2')
                    flag(tier_g, 'airborne_gravity_violation', a, f'Airborne CoM (frames {a}..{z}) accelerates downward at {acc_down / 9.81:.2f}g instead of ~{g_expected / 9.81:.2f}g (float/hang detected)')
            if not grav_failed:
                passed_checks.append('ballistic_gravity')

        if style.get('enforce_hover_smoothness') and has_com:
            pops = [
                i for i in range(1, n)
                if _dist(frames[i]['com'], frames[i - 1]['com']) > 0.25 * H
            ]
            if pops:
                flag('tier1', 'hover_teleport_pop', pops[0], f'Floating actor CoM jumps >25% height in 1 frame at frame {pops[0]}')
            else:
                passed_checks.append('hover_smoothness')

    # 6. Archetype-Specific Forensics
    if 'melee_coupled' in archetypes:
        tol = GRIP_TOL * H
        rel_f = events.get('release')
        held_end = int(rel_f) if rel_f is not None else n
        slips = [
            i for i in range(held_end)
            if frames[i].get('object') is not None and _dist(frames[i]['object'], frames[i]['source']) > tol
        ]
        if slips:
            flag('tier1', 'melee_grip_desync', slips[0], f'Held weapon detaches from hand at frame {slips[0]} ({len(slips)} frames total)')
        else:
            passed_checks.append('melee_grip_lock')

        two_hand_slips = [
            i for i in range(held_end)
            if frames[i].get('second') is not None and frames[i].get('second_grip') is not None
            and _dist(frames[i]['second'], frames[i]['second_grip']) > tol
        ]
        if two_hand_slips:
            flag('tier1', 'two_hand_grip_desync', two_hand_slips[0], f'Off-hand leaves second_grip at frame {two_hand_slips[0]}')

        if events.get('contact') is not None:
            cf = int(events['contact'])
            t_pt = frames[cf].get('target')
            o_pt = frames[cf].get('object')
            tip_pt = frames[cf].get('tip') or o_pt
            if t_pt is not None and o_pt is not None and tip_pt is not None:
                miss = point_segment_dist(t_pt, o_pt, tip_pt) - (float(clip.get('target_radius', 0.0)) + tol)
                if miss > 0:
                    flag('tier1', 'melee_contact_miss', cf, f'Weapon misses target by {miss / H:.1%} of height on contact frame {cf}')
                else:
                    passed_checks.append('melee_contact_reach')

        # Weapon weight, torque buildup & post-hit freeze checks
        weapon = body.get('weapon') if not body.get('disabled') else None
        if isinstance(weapon, dict):
            w_tier = str(style['weight_tier'])
            inertia = max(1e-4, float(weapon.get('mass_kg', 5.0)) * (float(weapon.get('length_m', 1.0)) ** 2) / 3.0)
            strength = float(body.get('strength', 1.0))
            omega_cap = 31.1 * (inertia ** -0.28) * strength
            if style_name != 'grounded_heavy':
                omega_cap *= 1.35
            peak_omega = max(ang_speeds_rads)
            peak_idx = ang_speeds_rads.index(peak_omega)
            if peak_omega > omega_cap:
                # Extreme >2x human/weapon physics spike (like 2000 deg/s = 35 rad/s on a 9kg bronze sword) is Tier 1 in grounded/HD2D
                sev = 'tier1' if (peak_omega > 1.75 * omega_cap and style_name != 'arcade_snappy') else w_tier
                flag(sev, 'weapon_overspeed', peak_idx, f'Weapon swings at {peak_omega:.1f} rad/s ({math.degrees(peak_omega):.0f} deg/s) at frame {peak_idx}; inertia ceiling is ~{omega_cap:.1f} rad/s')

            if peak_omega > 3.0:
                lead = max(1, round(0.025 / dt))
                max_jump = float(style['max_instant_accel_ratio']) * peak_omega
                cf = events.get('contact')
                for i in range(lead, held_end):
                    # Stepped holds: skip intentional pose hold repeats if allow_stepped_holds is True
                    if style['allow_stepped_holds'] and ang_speeds_rads[i - 1] == 0.0 and i >= 2 and ang_speeds_rads[i - 2] > 0:
                        continue
                    delta_w = abs(ang_speeds_rads[i] - ang_speeds_rads[i - lead])
                    near_hit_decel = cf is not None and ang_speeds_rads[i] < ang_speeds_rads[i - lead] and abs(i - int(cf)) <= lead + 1
                    if delta_w > max_jump and not near_hit_decel:
                        sev = 'tier1' if (delta_w > 0.85 * peak_omega and style_name == 'grounded_heavy') else w_tier
                        word = 'accelerates' if ang_speeds_rads[i] > ang_speeds_rads[i - lead] else 'stops'
                        flag(sev, 'massless_impulse_spike', i, f'Weapon {word} by {delta_w:.1f} rad/s in {lead} frame(s) at frame {i} without torque ramp')
                        break

                if cf is not None and int(cf) < held_end - 2:
                    cf_i = int(cf)
                    hit_tip = frames[min(cf_i + 1, n - 1)].get('tip') or frames[min(cf_i + 1, n - 1)].get('object')
                    still_frames = 0
                    for k in range(cf_i + 1, held_end):
                        ktip = frames[k].get('tip') or frames[k].get('object')
                        if hit_tip is not None and ktip is not None and _dist(ktip, hit_tip) <= 0.005 * H:
                            still_frames += 1
                        else:
                            break
                    freeze_s = still_frames * dt
                    max_freeze = float(style['max_post_hit_freeze_s'])
                    if freeze_s > max_freeze:
                        sev = 'tier1' if freeze_s > 0.45 else w_tier
                        flag(sev, 'post_hit_dead_freeze', cf_i + 1, f'Weapon freezes dead still for {freeze_s:.2f}s ({still_frames} frames) after contact instead of recoiling/settling (style limit {max_freeze:.2f}s)')

    if 'projectile_spawn' in archetypes:
        rel_f = events.get('release')
        if rel_f is None:
            flag('tier1', 'projectile_missing_release', None, 'projectile_spawn archetype requires events.release frame')
        else:
            rf = int(rel_f)
            p_pos = (frames[rf].get('projectile') or {}).get('pos') or frames[rf].get('object')
            p_rad = float((frames[rf].get('projectile') or {}).get('radius', clip.get('projectile_radius', 0.03 * H)))
            if p_pos is None:
                flag('tier1', 'projectile_invisible_on_release', rf, f'Projectile position is missing on release frame {rf}')
            else:
                emit_gap = _dist(p_pos, frames[rf]['source'])
                max_emit_gap = 0.14 * H + tip_speeds_mps[rf] * dt / max(scale_m, 1e-6)
                if emit_gap > max_emit_gap:
                    flag('tier1', 'emitter_desync', rf, f'Projectile spawns {emit_gap / H:.1%} of height away from emitter socket at frame {rf}')
                else:
                    passed_checks.append('projectile_emitter_origin')

                # Check projectile doesn't spawn inside caster torso/head/legs
                parts_rf = frames[rf].get('parts') or {}
                spawn_Blocked = False
                for pname, (p0, p1, rad) in parts_rf.items():
                    if any(tag in pname.lower() for tag in ('hand', 'arm', 'glove', 'staff', 'bell', 'wand')):
                        continue
                    if point_segment_dist(p_pos, p0, p1) < float(rad) + p_rad * 0.5:
                        spawn_Blocked = True
                        flag('tier1', 'projectile_spawns_inside_body', rf, f'Projectile spawns inside caster part {pname!r} at frame {rf}')
                if not spawn_Blocked and parts_rf:
                    passed_checks.append('projectile_emitter_clearance')

            # Anti-tunneling continuous sweep & flight path checks
            flight_pts: list[tuple[int, list[float]]] = []
            for k in range(rf, n):
                pk = (frames[k].get('projectile') or {}).get('pos') or frames[k].get('object')
                if pk is not None:
                    flight_pts.append((k, pk))
            t_rad = float(clip.get('target_radius', 0.05 * H))
            swept_enabled = bool(clip.get('swept_collision', True))
            if len(flight_pts) >= 2:
                max_step = max(_dist(flight_pts[j][1], flight_pts[j - 1][1]) for j in range(1, len(flight_pts)))
                # Check at 30 Hz equivalent step (2x step at 60fps, 1.25x at 24fps)
                step_30hz = max_step * max(1.0, fps / 30.0)
                if step_30hz > 2.0 * (p_rad + t_rad) and not swept_enabled:
                    flag('tier1', 'projectile_tunneling_risk', rf + 1, f'Projectile travels {step_30hz / H:.2f}x height per 30Hz tick (> collider thickness) with swept_collision=False')
                else:
                    passed_checks.append('projectile_anti_tunneling')

                if events.get('contact') is not None:
                    cf = int(events['contact'])
                    t_pt = frames[cf].get('target')
                    p_cf = (frames[cf].get('projectile') or {}).get('pos') or frames[cf].get('object')
                    p_prev = (frames[max(rf, cf - 1)].get('projectile') or {}).get('pos') or frames[max(rf, cf - 1)].get('object')
                    if t_pt is not None and p_cf is not None:
                        sweep_d = point_segment_dist(t_pt, p_prev or p_cf, p_cf)
                        if sweep_d > p_rad + t_rad + 0.04 * H:
                            flag('tier1', 'projectile_contact_miss', cf, f'Swept projectile segment misses target by {(sweep_d - p_rad - t_rad) / H:.1%} height at contact frame {cf}')
                        else:
                            passed_checks.append('projectile_swept_hit')

                # Flight-law advisory / check
                flight_law = str(clip.get('flight_law', 'any'))
                if flight_law == 'homing_turn_capped' and len(flight_pts) >= 3:
                    max_turn = float(clip.get('max_turn_deg_s', 240.0))
                    for j in range(1, len(flight_pts) - 1):
                        v1 = _sub(flight_pts[j][1], flight_pts[j - 1][1])
                        v2 = _sub(flight_pts[j + 1][1], flight_pts[j][1])
                        turn_rate = _angle_deg(v1, v2) / dt
                        if turn_rate > max_turn * 1.15:
                            flag('tier2', 'homing_turn_spike', flight_pts[j][0], f'Projectile turns at {turn_rate:.0f} deg/s (cap {max_turn:.0f} deg/s)')
                            break

                # Caster release recoil advisory (e.g. Mage pushed/leaning back when fire escapes!)
                if clip.get('expect_caster_recoil', True) and rf >= 1 and rf + 2 < n and len(flight_pts) >= 2:
                    shot_dir = _sub(flight_pts[1][1], flight_pts[0][1])
                    caster_ref_before = frames[rf].get('com') or frames[rf]['source']
                    caster_ref_after = frames[min(n - 1, rf + 2)].get('com') or frames[min(n - 1, rf + 2)]['source']
                    recoil_vec = _sub(caster_ref_after, caster_ref_before)
                    if _norm(shot_dir) > 1e-6 and _dot(recoil_vec, shot_dir) > 0.02 * H * _norm(shot_dir):
                        flag(str(style['recoil_tier']), 'missing_caster_recoil', rf + 1, 'Caster drifts forward into the shot on release instead of absorbing/recoiling against projectile impulse')
                    else:
                        passed_checks.append('caster_release_recoil')

    if 'ability_aoe_beam' in archetypes:
        tel_start = int(events.get('telegraph_start', events.get('start', 0)))
        act_start = events.get('active_start', events.get('contact'))
        act_end = int(events.get('active_end', events.get('end', n - 1)))
        min_tel = int(clip.get('min_telegraph_frames', 1 if style_name == 'arcade_snappy' else 3))
        if act_start is None:
            flag('tier1', 'aoe_missing_active_start', None, 'ability_aoe_beam requires events.active_start or events.contact')
        else:
            as_i = int(act_start)
            if as_i - tel_start < min_tel:
                flag('tier1', 'aoe_insufficient_telegraph', as_i, f'Ability becomes active only {as_i - tel_start} frame(s) after telegraph start (minimum {min_tel} frames required)')
            else:
                passed_checks.append('aoe_telegraph_window')

            desynced = False
            for i in range(as_i, min(n, act_end + 1)):
                aoe = frames[i].get('aoe') or frames[i].get('beam')
                if not isinstance(aoe, dict):
                    continue
                vis_r = float(aoe.get('visual_radius', aoe.get('visual_width', 0.0)))
                hit_r = float(aoe.get('hitbox_radius', aoe.get('hitbox_width', 0.0)))
                if vis_r > 0 and hit_r > vis_r * 1.15 + 0.03 * H:
                    desynced = True
                    flag('tier1', 'aoe_unfair_hitbox', i, f'Active hitbox radius ({hit_r:.2f}) exceeds visual FX radius ({vis_r:.2f}) at frame {i}')
                    break
                if vis_r > 0 and hit_r < vis_r * 0.55:
                    desynced = True
                    flag('tier2', 'aoe_under_sized_hitbox', i, f'Active hitbox radius ({hit_r:.2f}) is much smaller than visual FX ({vis_r:.2f}) at frame {i}')
                    break
            if not desynced:
                passed_checks.append('aoe_hitbox_visual_sync')

            late_active = [
                i for i in range(act_end + 1, n)
                if ((frames[i].get('aoe') or frames[i].get('beam') or {}).get('active'))
            ]
            if late_active:
                flag('tier1', 'aoe_lingering_hitbox', late_active[0], f'AoE/beam hitbox remains active at frame {late_active[0]} after active_end ({act_end})')
            else:
                passed_checks.append('aoe_dissipation_cleanup')

    if 'dash_transform' in archetypes:
        tf_frame = events.get('transform')
        if tf_frame is None:
            forms = [f.get('form') for f in frames]
            for i in range(1, n):
                if forms[i] and forms[i - 1] and forms[i] != forms[i - 1]:
                    tf_frame = i
                    break
        missing_hurtbox = [
            i for i, f in enumerate(frames)
            if not f.get('invulnerable') and not f.get('parts') and not f.get('hurtbox_radius')
        ]
        if missing_hurtbox:
            flag('tier1', 'transform_missing_hurtbox', missing_hurtbox[0], f'Actor loses hurtbox/parts without invulnerable flag at frame {missing_hurtbox[0]}')
        else:
            passed_checks.append('dash_hurtbox_continuity')

        if tf_frame is not None:
            tf_i = int(tf_frame)
            if 1 <= tf_i < n - 1:
                p_prev = frames[tf_i - 1].get('com') or frames[tf_i - 1].get('root') or frames[tf_i - 1]['source']
                p_curr = frames[tf_i].get('com') or frames[tf_i].get('root') or frames[tf_i]['source']
                p_next = frames[tf_i + 1].get('com') or frames[tf_i + 1].get('root') or frames[tf_i + 1]['source']
                jump_in = _dist(p_curr, p_prev)
                jump_out = _dist(p_next, p_curr)
                if jump_in > 2.2 * max(jump_out, 0.04 * H) + 0.08 * H:
                    flag('tier1', 'transform_root_teleport', tf_i, f'Form swap teleports root/CoM by {jump_in / H:.1%} of height on transform frame {tf_i}')
                else:
                    passed_checks.append('transform_anchor_continuity')
                if _norm(_sub(p_curr, p_prev)) > 0.02 * H and _norm(_sub(p_next, p_curr)) > 0.02 * H:
                    defl = _angle_deg(_sub(p_curr, p_prev), _sub(p_next, p_curr))
                    if defl > 60.0:
                        flag('tier2', 'transform_momentum_kink', tf_i, f'Momentum deflects by {defl:.0f} deg across form-swap frame {tf_i}')

    ok = len(tier1) == 0
    return {
        'ok': ok,
        'status': 'PASS' if ok and not tier2 else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'motion_style': style_name,
        'archetypes': archetypes,
        'fps': fps,
        'frame_count': n,
        'duration_s': round((n - 1) * dt, 3),
        'height': H,
        'tier1_failures': tier1,
        'tier2_advisories': tier2,
        'passed_checks': sorted(set(passed_checks)),
        'telemetry': {
            'tip_speeds_mps': tip_speeds_mps,
            'ang_speeds_rads': ang_speeds_rads,
            'com_heights_m': com_heights_m,
            'peak_tip_speed_mps': max(tip_speeds_mps) if tip_speeds_mps else 0.0,
            'peak_ang_speed_rads': max(ang_speeds_rads) if ang_speeds_rads else 0.0,
        },
    }


# ---------------------------------------------------------------------------
# Self-Contained Interactive HTML Scrubber & Forensics Studio
# ---------------------------------------------------------------------------

def render_html_report(
    clip: dict[str, Any],
    report: dict[str, Any],
    out_path: str | Path,
    title: str = 'GDK Action & Animation Forensics Studio',
    frame_images: dict[int, str | Path] | None = None,
) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    _, norm_frames = _normalize_body_and_feet(clip)

    # Project 3D (X, Y, Z) -> 2D side/battle plane (X, Z) so any 2D or 3D clip scrubs cleanly
    dim = len(norm_frames[0]['source'])
    up_idx = int((clip.get('body') or {}).get('up', 2 if dim >= 3 else 1)) if isinstance(clip.get('body'), dict) else (2 if dim >= 3 else 1)
    horiz_idx = 0

    def proj(pt: list[float] | None) -> list[float] | None:
        if pt is None:
            return None
        return [round(float(pt[horiz_idx]), 4), round(float(pt[up_idx]), 4)]

    viz_frames: list[dict[str, Any]] = []
    thumbs: dict[str, str] = {}
    if frame_images:
        for f_idx, img_p in frame_images.items():
            p = Path(img_p)
            if p.is_file() and p.stat().st_size < 1_500_000:
                thumbs[str(f_idx)] = 'data:image/png;base64,' + base64.b64encode(p.read_bytes()).decode('ascii')

    for idx, f in enumerate(norm_frames):
        parts_2d = {}
        for k, (p0, p1, rad) in (f.get('parts') or {}).items():
            parts_2d[k] = [proj(p0), proj(p1), round(float(rad), 4)]
        proj_data = f.get('projectile') or {}
        aoe_data = f.get('aoe') or f.get('beam') or {}
        viz_frames.append({
            'i': idx,
            'source': proj(f.get('source')),
            'object': proj(f.get('object')),
            'tip': proj(f.get('tip')),
            'target': proj(f.get('target')),
            'com': proj(f.get('com')),
            'root': proj(f.get('root')),
            'parts': parts_2d,
            'feet': {k: {'at': proj(v['at']), 'planted': bool(v.get('planted'))} for k, v in (f.get('feet') or {}).items()},
            'projectile': {'pos': proj(proj_data.get('pos')), 'radius': float(proj_data.get('radius', 0.04))} if proj_data.get('pos') else None,
            'aoe': {
                'center': proj(aoe_data.get('center') or f.get('source')),
                'visual_radius': float(aoe_data.get('visual_radius', aoe_data.get('visual_width', 0.0))),
                'hitbox_radius': float(aoe_data.get('hitbox_radius', aoe_data.get('hitbox_width', 0.0))),
                'active': bool(aoe_data.get('active', False)),
            } if aoe_data else None,
            'form': f.get('form', ''),
            'bvh_overlaps': f.get('bvh_overlaps') or [],
        })

    payload = json.dumps({
        'report': report,
        'events': clip.get('events') or {},
        'ground': float((clip.get('body') or {}).get('ground', 0.0)) if isinstance(clip.get('body'), dict) else 0.0,
        'target_radius': float(clip.get('target_radius', 0.05)),
        'frames': viz_frames,
        'thumbs': thumbs,
    })

    badge_color = '#22c55e' if report['status'] == 'PASS' else ('#f59e0b' if report['status'] == 'PASS_WITH_ADVISORIES' else '#ef4444')
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  :root {{ --bg:#0d1117; --card:#161b22; --ink:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --bad:#ef4444; --warn:#f59e0b; --ok:#22c55e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:20px; background:var(--bg); color:var(--ink); font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif; }}
  .top {{ display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; margin-bottom:16px; }}
  .badge {{ padding:5px 12px; border-radius:999px; font-weight:700; background:{badge_color}22; color:{badge_color}; border:1px solid {badge_color}; }}
  .grid {{ display:grid; grid-template-columns:minmax(420px,1.35fr) minmax(320px,1fr); gap:16px; }}
  .card {{ background:var(--card); border:1px solid #30363d; border-radius:10px; padding:14px; }}
  canvas {{ width:100%; height:400px; background:#090d13; border-radius:8px; border:1px solid #21262d; display:block; }}
  .controls {{ display:flex; align-items:center; gap:8px; margin-top:10px; flex-wrap:wrap; }}
  button, select {{ background:#21262d; color:var(--ink); border:1px solid #3b434b; border-radius:6px; padding:5px 10px; cursor:pointer; }}
  button:hover {{ border-color:var(--accent); }}
  input[type=range] {{ flex:1; min-width:160px; }}
  .metrics {{ display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-top:10px; }}
  .metric {{ background:#0d1117; border:1px solid #21262d; border-radius:6px; padding:8px; font-size:12px; }}
  .metric b {{ display:block; font-size:15px; color:var(--accent); }}
  .issue {{ padding:7px 9px; border-radius:6px; margin-bottom:6px; font-size:13px; cursor:pointer; }}
  .t1 {{ background:#ef44441a; border-left:3px solid var(--bad); }}
  .t2 {{ background:#f59e0b1a; border-left:3px solid var(--warn); }}
  .ok-pill {{ display:inline-block; margin:2px 4px 2px 0; padding:2px 8px; border-radius:999px; font-size:11px; background:#22c55e1a; color:var(--ok); border:1px solid #22c55e44; }}
  #thumb {{ max-height:140px; border-radius:6px; border:1px solid #30363d; display:none; margin-top:8px; image-rendering:pixelated; }}
</style>
</head>
<body>
<div class="top">
  <div>
    <h2 style="margin:0">{html.escape(title)}</h2>
    <div style="color:var(--muted);font-size:13px">
      Archetypes: <b>{html.escape(', '.join(report['archetypes']))}</b> · Motion Style: <b>{html.escape(report['motion_style'])}</b> · {report['frame_count']} frames @ {report['fps']} FPS ({report['duration_s']}s)
    </div>
  </div>
  <span class="badge">{html.escape(report['status'])} · Tier1={len(report['tier1_failures'])} · Tier2={len(report['tier2_advisories'])}</span>
</div>
<div class="grid">
  <div class="card">
    <canvas id="vp" width="820" height="440"></canvas>
    <div class="controls">
      <button id="playBtn">Play</button>
      <button id="prevBtn">&lt;</button>
      <button id="nextBtn">&gt;</button>
      <input id="scrub" type="range" min="0" max="{report['frame_count'] - 1}" value="0">
      <span id="fLabel" style="min-width:95px;font-variant-numeric:tabular-nums">Frame 0</span>
      <label style="font-size:12px"><input id="onion" type="checkbox" checked> Onion-skin</label>
      <select id="spd"><option value="0.25">0.25x</option><option value="0.5">0.5x</option><option value="1" selected>1x</option></select>
    </div>
    <div class="metrics">
      <div class="metric">Object / Tip Speed<b id="mSpd">0.0 m/s</b></div>
      <div class="metric">Angular Speed<b id="mAng">0.0 rad/s</b></div>
      <div class="metric">CoM Height<b id="mCom">0.00 m</b></div>
      <div class="metric">Phase / Form<b id="mPhase">idle</b></div>
    </div>
    <img id="thumb" alt="Frame render preview">
  </div>
  <div class="card" style="display:flex;flex-direction:column;gap:10px;max-height:590px;overflow:auto">
    <div>
      <h3 style="margin:0 0 6px;font-size:14px">Kinematics Sparklines (click chart to scrub)</h3>
      <canvas id="chart" width="500" height="150" style="height:150px"></canvas>
    </div>
    <div>
      <h3 style="margin:0 0 6px;font-size:14px">Tier 1 Hard Invariants ({len(report['tier1_failures'])}) &amp; Tier 2 Style Advisories ({len(report['tier2_advisories'])})</h3>
      <div id="issues"></div>
    </div>
    <div>
      <h3 style="margin:0 0 6px;font-size:13px;color:var(--muted)">Verified Clean Gates</h3>
      <div id="passes"></div>
    </div>
  </div>
</div>
<script>
const DATA = {payload};
const vp = document.getElementById('vp'), ctx = vp.getContext('2d');
const ch = document.getElementById('chart'), cctx = ch.getContext('2d');
const scrub = document.getElementById('scrub'), fLabel = document.getElementById('fLabel');
let cur = 0, playing = false, lastTs = 0, acc = 0;

// Compute bounds across all frames
let xs = [], ys = [];
DATA.frames.forEach(f => {{
  [f.source, f.object, f.tip, f.target, f.com, f.root, f.projectile && f.projectile.pos].forEach(p => {{ if (p) {{ xs.push(p[0]); ys.push(p[1]); }} }});
  Object.values(f.parts || {{}}).forEach(c => {{ if (c[0]) {{ xs.push(c[0][0]); ys.push(c[0][1]); }} if (c[1]) {{ xs.push(c[1][0]); ys.push(c[1][1]); }} }});
}});
ys.push(DATA.ground);
const minX = Math.min(...xs) - 0.8, maxX = Math.max(...xs) + 0.8;
const minY = Math.min(...ys) - 0.35, maxY = Math.max(...ys) + 0.65;
function toScreen(p) {{
  const pad = 34, w = vp.width - pad*2, h = vp.height - pad*2;
  const s = Math.min(w / Math.max(0.5, maxX - minX), h / Math.max(0.5, maxY - minY));
  return [pad + (p[0] - minX) * s, vp.height - pad - (p[1] - minY) * s, s];
}}

function drawActor(idx, alpha, ghostColor) {{
  if (idx < 0 || idx >= DATA.frames.length) return;
  const f = DATA.frames[idx];
  ctx.save();
  ctx.globalAlpha = alpha;
  // AoE / Beam rings
  if (f.aoe && f.aoe.center && f.aoe.visual_radius > 0) {{
    const [cx, cy, s] = toScreen(f.aoe.center);
    ctx.strokeStyle = ghostColor || '#38bdf8';
    ctx.setLineDash([5, 4]);
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(cx, cy, f.aoe.visual_radius * s, 0, Math.PI*2); ctx.stroke();
    if (f.aoe.active && f.aoe.hitbox_radius > 0) {{
      ctx.strokeStyle = ghostColor || '#f43f5e';
      ctx.setLineDash([]);
      ctx.beginPath(); ctx.arc(cx, cy, f.aoe.hitbox_radius * s, 0, Math.PI*2); ctx.stroke();
    }}
    ctx.setLineDash([]);
  }}
  // Body capsules
  Object.entries(f.parts || {{}}).forEach(([name, cap]) => {{
    if (!cap[0] || !cap[1]) return;
    const [x0, y0, s] = toScreen(cap[0]), [x1, y1] = toScreen(cap[1]);
    ctx.strokeStyle = ghostColor || (name.includes('cloak') || name.includes('scarf') ? '#c084fc' : '#60a5fa');
    ctx.lineWidth = Math.max(3, cap[2] * s * 1.6);
    ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
  }});
  // Weapon / Object
  if (f.object && f.tip) {{
    const [x0, y0] = toScreen(f.object), [x1, y1] = toScreen(f.tip);
    ctx.strokeStyle = ghostColor || '#fbbf24';
    ctx.lineWidth = 5; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
  }}
  // Projectile
  if (f.projectile && f.projectile.pos) {{
    const [px, py, s] = toScreen(f.projectile.pos);
    ctx.fillStyle = ghostColor || '#fb923c';
    ctx.beginPath(); ctx.arc(px, py, Math.max(5, f.projectile.radius * s), 0, Math.PI*2); ctx.fill();
  }}
  ctx.restore();
}}

function render() {{
  ctx.clearRect(0, 0, vp.width, vp.height);
  const [gx0, gy0] = toScreen([minX, DATA.ground]), [gx1] = toScreen([maxX, DATA.ground]);
  ctx.strokeStyle = '#30363d'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(gx0, gy0); ctx.lineTo(gx1, gy0); ctx.stroke();

  // Trajectory trail
  ctx.strokeStyle = '#f59e0b55'; ctx.lineWidth = 2; ctx.beginPath();
  let started = false;
  DATA.frames.forEach(f => {{
    const p = (f.projectile && f.projectile.pos) || f.tip || f.object;
    if (p) {{ const [sx, sy] = toScreen(p); if (!started) {{ ctx.moveTo(sx, sy); started = true; }} else ctx.lineTo(sx, sy); }}
  }});
  ctx.stroke();

  if (document.getElementById('onion').checked) {{
    drawActor(cur - 2, 0.16, '#64748b');
    drawActor(cur - 1, 0.30, '#94a3b8');
    drawActor(cur + 1, 0.18, '#38bdf8');
  }}
  const f = DATA.frames[cur];
  if (f.target) {{
    const [tx, ty, s] = toScreen(f.target);
    ctx.strokeStyle = '#ef444488'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(tx, ty, Math.max(6, DATA.target_radius * s), 0, Math.PI*2); ctx.stroke();
  }}
  drawActor(cur, 1.0, null);

  // CoM plumb line & planted feet
  if (f.com) {{
    const [cx, cy] = toScreen(f.com);
    ctx.fillStyle = '#22c55e'; ctx.beginPath(); ctx.arc(cx, cy, 5, 0, Math.PI*2); ctx.fill();
    ctx.strokeStyle = '#22c55e55'; ctx.setLineDash([3,3]);
    ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx, gy0); ctx.stroke(); ctx.setLineDash([]);
  }}
  Object.values(f.feet || {{}}).forEach(ft => {{
    if (!ft.at) return;
    const [fx, fy] = toScreen(ft.at);
    ctx.fillStyle = ft.planted ? '#22c55e' : '#eab308';
    ctx.fillRect(fx - 4, fy - 4, 8, 8);
  }});
  if (f.bvh_overlaps && f.bvh_overlaps.length) {{
    ctx.fillStyle = '#ef4444'; ctx.font = 'bold 13px sans-serif';
    ctx.fillText('BVH OVERLAP: ' + f.bvh_overlaps.map(o => o.pair).join(', '), 14, 24);
  }}

  fLabel.textContent = `Frame ${{cur}} / ${{DATA.frames.length - 1}}`;
  scrub.value = cur;
  document.getElementById('mSpd').textContent = DATA.report.telemetry.tip_speeds_mps[cur].toFixed(2) + ' m/s';
  document.getElementById('mAng').textContent = DATA.report.telemetry.ang_speeds_rads[cur].toFixed(2) + ' rad/s';
  document.getElementById('mCom').textContent = DATA.report.telemetry.com_heights_m[cur].toFixed(2) + ' m';
  const evs = Object.entries(DATA.events).filter(([,v]) => v === cur).map(([k]) => k);
  document.getElementById('mPhase').textContent = (evs.join('+') || f.form || 'in-motion');

  const th = document.getElementById('thumb');
  if (DATA.thumbs[String(cur)]) {{ th.src = DATA.thumbs[String(cur)]; th.style.display = 'block'; }}
  else {{ th.style.display = 'none'; }}
  drawChart();
}}

function drawChart() {{
  cctx.clearRect(0, 0, ch.width, ch.height);
  const spds = DATA.report.telemetry.tip_speeds_mps, coms = DATA.report.telemetry.com_heights_m;
  const maxS = Math.max(1, ...spds), maxC = Math.max(1, ...coms), n = spds.length;
  function plot(arr, maxV, col) {{
    cctx.strokeStyle = col; cctx.lineWidth = 2; cctx.beginPath();
    arr.forEach((v, i) => {{
      const x = 10 + (ch.width - 20) * (i / Math.max(1, n - 1));
      const y = ch.height - 14 - (ch.height - 28) * (v / maxV);
      if (i === 0) cctx.moveTo(x, y); else cctx.lineTo(x, y);
    }});
    cctx.stroke();
  }}
  plot(spds, maxS, '#fbbf24');
  plot(coms, maxC, '#22c55e');
  const cx = 10 + (ch.width - 20) * (cur / Math.max(1, n - 1));
  cctx.strokeStyle = '#58a6ff'; cctx.lineWidth = 1.5;
  cctx.beginPath(); cctx.moveTo(cx, 4); cctx.lineTo(cx, ch.height - 4); cctx.stroke();
  DATA.report.tier1_failures.forEach(it => {{
    if (it.frame != null) {{
      const fx = 10 + (ch.width - 20) * (it.frame / Math.max(1, n - 1));
      cctx.fillStyle = '#ef4444'; cctx.fillRect(fx - 2, 2, 4, 10);
    }}
  }});
}}

const issuesEl = document.getElementById('issues');
if (!DATA.report.tier1_failures.length && !DATA.report.tier2_advisories.length) {{
  issuesEl.innerHTML = '<div style="color:var(--ok)">Zero Tier 1 bugs or Tier 2 advisories detected.</div>';
}}
function addIssue(it, cls, tag) {{
  const d = document.createElement('div'); d.className = 'issue ' + cls;
  const head = document.createElement('div');
  head.textContent = `[${{tag}} · ${{it.code}}] ${{it.frame != null ? 'f'+it.frame+': ' : ''}}${{it.message}}`;
  d.appendChild(head);
  if (it.fix_recipe) {{
    const fx = document.createElement('div');
    fx.style.cssText = 'margin-top:3px;font-size:11.5px;color:#93c5fd';
    fx.textContent = 'Fix: ' + it.fix_recipe;
    d.appendChild(fx);
  }}
  if (it.frame != null) d.onclick = () => {{ cur = it.frame; render(); }};
  issuesEl.appendChild(d);
}}
DATA.report.tier1_failures.forEach(it => addIssue(it, 't1', 'Tier 1'));
DATA.report.tier2_advisories.forEach(it => addIssue(it, 't2', 'Tier 2'));
const passEl = document.getElementById('passes');
DATA.report.passed_checks.forEach(p => {{
  const s = document.createElement('span'); s.className = 'ok-pill'; s.textContent = p; passEl.appendChild(s);
}});

scrub.oninput = e => {{ cur = Number(e.target.value); render(); }};
document.getElementById('prevBtn').onclick = () => {{ cur = Math.max(0, cur - 1); render(); }};
document.getElementById('nextBtn').onclick = () => {{ cur = Math.min(DATA.frames.length - 1, cur + 1); render(); }};
document.getElementById('onion').onchange = render;
ch.onclick = e => {{
  const r = ch.getBoundingClientRect();
  const u = Math.max(0, Math.min(1, (e.clientX - r.left - 10) / (r.width - 20)));
  cur = Math.round(u * (DATA.frames.length - 1)); render();
}};
document.getElementById('playBtn').onclick = e => {{
  playing = !playing; e.target.textContent = playing ? 'Pause' : 'Play'; lastTs = performance.now();
}};
function loop(ts) {{
  if (playing) {{
    const spd = Number(document.getElementById('spd').value);
    acc += ((ts - lastTs) / 1000) * DATA.report.fps * spd;
    if (acc >= 1) {{ const step = Math.floor(acc); acc -= step; cur = (cur + step) % DATA.frames.length; render(); }}
  }}
  lastTs = ts; requestAnimationFrame(loop);
}}
render(); requestAnimationFrame(loop);
</script>
</body>
</html>
"""
    out.write_text(doc, encoding='utf-8')
    return out


DEFAULT_FIX_RECIPES: dict[str, str] = {
    'event_out_of_bounds': 'Clamp all events.* frame indices to [0, len(frames) - 1].',
    'event_order_broken': 'Sort events chronologically: telegraph_start <= start <= release <= active_start <= contact <= active_end <= end.',
    'damage_before_contact': 'Set cues.damage.frame >= events.contact (or events.active_start), or run --autofix.',
    'cancel_phantom_hit': 'Clear active_hitbox, damage_awarded, and loop_fx_playing on all cancel_trace frames > cancel_frame + 1, or run --autofix.',
    'solid_penetration': 'Widen swing plane clearance outside torso/hip capsules and keep weapon tip/hilt above body.ground + pen_tol.',
    'bvh_depth_not_measured': 'Look at the pair up close at this frame. Close open meshes and turn inside-out faces, then run blender_bvh_probe() again.',
    'bvh_mesh_intersection': 'Adjust bone rotation / garment swing clearance at the flagged frame and re-run blender_bvh_probe().',
    'ik_pole_flip': 'Move the IK pole target outward in the limb bend plane (+Y/-Y knee/elbow offset >= 0.35m) so cross(upper, lower) stays stable.',
    'planted_foot_slip': 'Pin planted foot coordinates to the initial plant position across the planted run, or run --autofix.',
    'com_off_balance': 'Apply coupled_body_offset(body_mass_kg, weapon_mass_kg, weapon_com, support_xy) to counter-lean pelvis/CoM, or run --autofix.',
    'airborne_gravity_violation': 'Compute airborne CoM Z with ballistic_z(z_start, z_end, t, duration, g=9.81) or declare intentional air_stall_windows, or run --autofix.',
    'hover_teleport_pop': 'Interpolate floating CoM smoothly (< 25% height step per frame).',
    'melee_grip_desync': 'Lock frame.object directly to the hand socket (frame.source) on all held frames. --autofix corrects the recorded numbers only: fix the rig too, then record the export again.',
    'two_hand_grip_desync': 'Constrain off-hand IK target (frame.second) to frame.second_grip on two-handed frames. --autofix corrects the recorded numbers only: fix the rig too, then record the export again.',
    'melee_contact_miss': 'Extend reach or step root forward so segment(object, tip) passes within target_radius on events.contact.',
    'weapon_overspeed': 'Spread the strike arc over more frames (e.g. 4-6 frames at 24fps) to stay below the weapon inertia omega ceiling, or run --autofix.',
    'massless_impulse_spike': 'Ease angular velocity across 2-4 windup frames (cubic/sine torque ramp) instead of jumping in 1 frame, or run --autofix.',
    'post_hit_dead_freeze': 'Limit hitstop hold to <= style max_post_hit_freeze_s, then add damped_recoil() follow-through/settle, or run --autofix.',
    'projectile_missing_release': 'Add events.release specifying the spawn frame index.',
    'projectile_invisible_on_release': 'Populate frames[events.release].projectile = {"pos": [...], "radius": ...} at the emitter socket.',
    'emitter_desync': 'Spawn projectile at frames[release].source + forward_clearance, or run --autofix.',
    'projectile_spawns_inside_body': 'Offset emitter socket outside torso/head capsules along aim vector before spawning, or run --autofix.',
    'projectile_tunneling_risk': 'Enable swept_collision=true (continuous capsule/ray cast between prev_pos and pos each tick), or run --autofix.',
    'projectile_contact_miss': 'Aim flight trajectory so segment(prev_pos, pos) intersects target within projectile_radius + target_radius on contact frame.',
    'homing_turn_spike': 'Clamp homing angular turn rate per tick to max_turn_deg_s * dt.',
    'missing_caster_recoil': 'Apply backward damped_recoil() to caster CoM/torso on frames [release+1..release+5] opposite shot direction.',
    'aoe_missing_active_start': 'Set events.active_start (and events.telegraph_start) on the clip.',
    'aoe_insufficient_telegraph': 'Insert >= min_telegraph_frames between events.telegraph_start and events.active_start.',
    'aoe_unfair_hitbox': 'Clamp aoe.hitbox_radius <= aoe.visual_radius * 1.05 so damage never exceeds visible VFX, or run --autofix.',
    'aoe_under_sized_hitbox': 'Grow aoe.hitbox_radius to >= 0.75 * aoe.visual_radius so visible hits register reliably.',
    'aoe_lingering_hitbox': 'Set aoe.active = false for all frames > events.active_end, or run --autofix.',
    'transform_missing_hurtbox': 'Provide parts or hurtbox_radius on every non-invulnerable frame across the form swap.',
    'transform_root_teleport': 'Preserve world-space CoM/root continuity across events.transform (align human & creature root pivots).',
    'transform_momentum_kink': 'Carry pre-transform velocity vector smoothly through the transform frame.',
}


def scaffold_clip(
    archetype: str = 'melee_coupled',
    motion_style: str = 'stepped_hd2d_anime',
    fps: float = 24.0,
    height_m: float = 1.65,
) -> dict[str, Any]:
    """Generate a physically valid starter clip JSON so agents start from solved physics rather than guesswork."""
    if archetype not in ARCHETYPES:
        raise ValueError(f'Unknown archetype {archetype!r}')
    if motion_style not in MOTION_STYLES:
        raise ValueError(f'Unknown motion_style {motion_style!r}')
    dt = 1.0 / fps
    n = 24
    frames: list[dict[str, Any]] = []
    body_mass = 68.0

    if archetype == 'melee_coupled':
        w_len = 0.92
        w_mass = 4.5
        contact_f = 11
        for i in range(n):
            if i <= 6:
                u = i / 6.0
                ang = math.radians(115.0 + 35.0 * (u * u * (3 - 2 * u)))
            elif i <= contact_f:
                u = (i - 6) / float(contact_f - 6)
                s = u * u * (3 - 2 * u)
                ang = math.radians(150.0 - 162.0 * s)
            elif i <= contact_f + 2 and motion_style != 'grounded_heavy':
                ang = math.radians(-12.0)
            else:
                t_rec = (i - (contact_f + (2 if motion_style != 'grounded_heavy' else 0))) * dt
                ang = math.radians(-12.0) + damped_recoil(t_rec, amplitude=0.22, decay=5.5, freq_hz=3.5)
            hand = [0.22 + 0.14 * math.cos(ang), -0.22, 0.98 + 0.08 * math.sin(ang)]
            tip = [hand[0] + w_len * math.cos(ang), -0.22, max(0.08, hand[2] + w_len * math.sin(ang))]
            w_com = [0.5 * (hand[0] + tip[0]), -0.22, 0.5 * (hand[2] + tip[2])]
            cx, cy = coupled_body_offset(body_mass, w_mass, w_com, support_xy=(0.0, 0.0))
            frames.append({
                'source': [round(v, 4) for v in hand],
                'object': [round(v, 4) for v in hand],
                'tip': [round(v, 4) for v in tip],
                'target': [1.18, -0.22, 0.82],
                'com': [round(cx, 4), round(cy, 4), 0.90],
                'feet': {
                    'L': {'at': [-0.16, 0.12, 0.0], 'planted': True},
                    'R': {'at': [0.18, -0.12, 0.0], 'planted': True},
                },
                'parts': {
                    'torso': [[round(cx, 4), 0.0, 0.55], [round(cx, 4), 0.0, 1.32], 0.14],
                },
            })
        return {
            'archetype': 'melee_coupled',
            'motion_style': motion_style,
            'fps': fps,
            'height': height_m,
            'target_radius': 0.18,
            'events': {'start': 2, 'contact': contact_f, 'end': n - 1},
            'cues': {'damage': {'frame': contact_f}},
            'body': {'up': 2, 'up_sign': 1, 'ground': 0.0, 'height_m': height_m, 'weapon': {'mass_kg': w_mass, 'length_m': w_len, 'radius': 0.035}},
            'frames': frames,
        }

    if archetype == 'projectile_spawn':
        rel_f, hit_f = 7, 15
        for i in range(n):
            recoil_x = -abs(damped_recoil((i - rel_f) * dt, 0.14, decay=4.5, freq_hz=2.5)) if i >= rel_f else 0.0
            src = [round(0.32 + recoil_x, 4), 0.0, 1.12]
            proj = None
            if rel_f <= i <= hit_f + 2:
                u = min(1.0, (i - rel_f) / float(hit_f - rel_f))
                px = 0.36 + u * (2.20 - 0.36)
                pz = 1.12 + 0.12 * math.sin(math.pi * u) - 0.14 * u
                proj = {'pos': [round(px, 4), 0.0, round(pz, 4)], 'radius': 0.08}
            frames.append({
                'source': src,
                'target': [2.20, 0.0, 0.98],
                'com': [round(recoil_x * 0.8, 4), 0.0, 0.92],
                'projectile': proj,
                'feet': {'L': {'at': [-0.14, 0.1, 0.0], 'planted': True}, 'R': {'at': [0.14, -0.1, 0.0], 'planted': True}},
                'parts': {'torso': [[round(recoil_x * 0.8, 4), 0.0, 0.50], [round(recoil_x * 0.8, 4), 0.0, 1.35], 0.14]},
            })
        return {
            'archetype': 'projectile_spawn',
            'motion_style': motion_style,
            'fps': fps,
            'height': height_m,
            'swept_collision': True,
            'target_radius': 0.18,
            'events': {'start': 1, 'release': rel_f, 'contact': hit_f, 'end': n - 1},
            'cues': {'damage': {'frame': hit_f}},
            'body': {'up': 2, 'up_sign': 1, 'ground': 0.0, 'height_m': height_m, 'weapon': 'none: spell emitter'},
            'frames': frames,
        }

    if archetype == 'ability_aoe_beam':
        tel_f, act_s, act_e = 2, 8, 15
        for i in range(n):
            active = act_s <= i <= act_e
            if i < act_s:
                vr = 0.25 + 0.25 * ((i - tel_f) / max(1.0, float(act_s - tel_f))) if i >= tel_f else 0.0
                hr = 0.0
            elif active:
                u = (i - act_s) / max(1.0, float(act_e - act_s))
                vr = 0.65 + 1.15 * u
                hr = vr * 0.95
            else:
                vr, hr = 0.4, 0.0
            frames.append({
                'source': [0.0, 0.0, 1.15],
                'com': [0.0, 0.0, 0.88],
                'aoe': {'center': [0.0, 0.0, 0.15], 'visual_radius': round(vr, 4), 'hitbox_radius': round(hr, 4), 'active': active},
                'feet': {'L': {'at': [-0.18, 0.12, 0.0], 'planted': True}, 'R': {'at': [0.18, -0.12, 0.0], 'planted': True}},
                'parts': {'torso': [[0.0, 0.0, 0.45], [0.0, 0.0, 1.30], 0.16]},
            })
        return {
            'archetype': 'ability_aoe_beam',
            'motion_style': motion_style,
            'fps': fps,
            'height': height_m,
            'min_telegraph_frames': 4,
            'events': {'telegraph_start': tel_f, 'active_start': act_s, 'active_end': act_e, 'end': n - 1},
            'cues': {'damage': {'frame': act_s}},
            'body': {'up': 2, 'up_sign': 1, 'ground': 0.0, 'height_m': height_m, 'weapon': 'none: resonant shockwave'},
            'frames': frames,
        }

    # dash_transform
    tf_f, land_f = 8, 17
    for i in range(n):
        airborne = 5 <= i <= land_f
        if i < 5:
            x = round(0.06 * (i / 4.0), 4)
            foot_x = 0.0
        elif airborne:
            ua = (i - 5) / float(land_f - 5)
            x = round(0.06 + 1.98 * ua, 4)
            foot_x = x
        else:
            ul = (i - (land_f + 1)) / max(1.0, float(n - 1 - (land_f + 1)))
            x = round(2.04 + 0.03 * math.sin(math.pi * ul), 4)
            foot_x = 2.06
        z_com = round(ballistic_z(0.88, 0.68, (i - 5) * dt, (land_f - 5) * dt, g=9.81), 4) if airborne else (0.88 if i < 5 else 0.68)
        form = 'human' if i < tf_f else 'wolf'
        frames.append({
            'source': [round(x + 0.22, 4), 0.0, z_com],
            'com': [x, 0.0, z_com],
            'root': [x, 0.0, max(0.0, z_com - 0.68)],
            'form': form,
            'hurtbox_radius': 0.24 if form == 'human' else 0.22,
            'feet': {
                'L': {'at': [round(foot_x - 0.14, 4), 0.1, 0.0 if not airborne else round(z_com - 0.55, 4)], 'planted': not airborne},
                'R': {'at': [round(foot_x + 0.14, 4), -0.1, 0.0 if not airborne else round(z_com - 0.55, 4)], 'planted': not airborne},
            },
            'parts': {'body': [[x, 0.0, max(0.15, z_com - 0.30)], [x, 0.0, z_com + 0.30], 0.16]},
        })
    return {
        'archetype': 'dash_transform',
        'motion_style': motion_style,
        'fps': fps,
        'height': height_m,
        'events': {'start': 2, 'transform': tf_f, 'contact': 15, 'end': n - 1},
        'cues': {'damage': {'frame': 15}},
        'body': {'up': 2, 'up_sign': 1, 'ground': 0.0, 'height_m': height_m, 'weapon': 'none: shapeshift lunge'},
        'frames': frames,
    }


def autofix_clip(
    clip: dict[str, Any],
    motion_style: str | None = None,
    archetypes_override: list[str] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Deterministically repair common mechanical animation/action bugs in one pass."""
    fixed = json.loads(json.dumps(clip))
    applied: list[str] = []
    style_name = motion_style or fixed.get('motion_style') or 'grounded_heavy'
    style = MOTION_STYLES[style_name]
    archs = infer_archetypes(fixed, archetypes_override)
    fps = float(fixed['fps'])
    dt = 1.0 / fps
    H = float(fixed['height'])
    frames = fixed['frames']
    n = len(frames)
    events = fixed.setdefault('events', {})
    cues = fixed.setdefault('cues', {})

    body_norm, norm_frames = _normalize_body_and_feet(fixed)
    # Persist hydrated feet if legacy _ank was used
    if any('feet' not in f and '_ank' in f for f in frames):
        for idx, nf in enumerate(norm_frames):
            if 'feet' in nf:
                frames[idx]['feet'] = nf['feet']
        applied.append('hydrated_legacy_ank_to_feet')

    # 1. Damage cue before contact
    hit_f = events.get('contact', events.get('active_start'))
    if hit_f is not None and isinstance(cues.get('damage'), dict) and isinstance(cues['damage'].get('frame'), int):
        if cues['damage']['frame'] < int(hit_f):
            cues['damage']['frame'] = int(hit_f)
            applied.append(f'aligned_damage_cue_to_frame_{int(hit_f)}')

    # 2. Cancel phantom hit cleanup
    ct = fixed.get('cancel_trace')
    if isinstance(ct, dict) and isinstance(ct.get('frames'), list):
        cf_i = int(ct.get('cancel_frame', 0))
        cleaned_cancel = False
        for idx, cframe in enumerate(ct['frames']):
            if idx > cf_i + 1:
                for k in ('active_hitbox', 'damage_awarded', 'loop_fx_playing'):
                    if cframe.get(k):
                        cframe[k] = False
                        cleaned_cancel = True
        if cleaned_cancel:
            applied.append('cleared_cancel_phantom_hitboxes')

    # 3. Planted foot slip anchor lock
    if all(isinstance(f.get('feet'), dict) and f['feet'] for f in frames):
        for foot_name in frames[0]['feet']:
            for a, z in _runs([bool(f['feet'][foot_name].get('planted')) for f in frames]):
                anchor = list(frames[a]['feet'][foot_name]['at'])
                moved = False
                for k in range(a + 1, z + 1):
                    if _dist(frames[k]['feet'][foot_name]['at'], anchor) > 1e-4:
                        frames[k]['feet'][foot_name]['at'] = list(anchor)
                        if isinstance(frames[k].get('_ank'), dict) and foot_name in frames[k]['_ank']:
                            frames[k]['_ank'][foot_name] = list(anchor)
                        moved = True
                if moved:
                    applied.append(f'locked_planted_foot_{foot_name}_{a}_{z}')

    # 4. Airborne ballistic gravity repair
    up_idx = int(body_norm.get('up', 2 if len(frames[0]['source']) >= 3 else 1))
    scale_m = float(body_norm.get('height_m', H)) / H if not body_norm.get('disabled') else 1.0
    if not body_norm.get('disabled') and style.get('enforce_gravity') and all(f.get('com') is not None for f in frames):
        has_feet = all(isinstance(f.get('feet'), dict) and f['feet'] for f in frames)
        if has_feet:
            stall_w = fixed.get('air_stall_windows') or []
            in_stall = lambda idx: bool(style['allow_air_stall']) and any(int(w[0]) <= idx <= int(w[1]) for w in stall_w)
            air_flags = [not any(v.get('planted') for v in frames[i]['feet'].values()) and not in_stall(i) for i in range(n)]
            g_val = 9.81 * float(body_norm.get('gravity', 1.0))
            for a, z in _runs(air_flags):
                if (z - a) >= 4 and (z - a) * dt >= 0.10:
                    z_s = float(frames[a]['com'][up_idx]) * scale_m
                    z_e = float(frames[z]['com'][up_idx]) * scale_m
                    dur = (z - a) * dt
                    for k in range(a, z + 1):
                        zk = ballistic_z(z_s, z_e, (k - a) * dt, dur, g=g_val) / max(scale_m, 1e-6)
                        frames[k]['com'][up_idx] = round(zk, 4)
                    applied.append(f'solved_ballistic_com_z_{a}_{z}')

    # 5. Melee grip lock, overspeed smoothing, and post-hit dead freeze recoil
    if 'melee_coupled' in archs:
        rel_f = events.get('release')
        held_end = int(rel_f) if rel_f is not None else n
        clean_lens = [
            _dist(frames[i]['tip'], frames[i]['object'])
            for i in range(held_end)
            if frames[i].get('tip') is not None and frames[i].get('object') is not None
            and _dist(frames[i]['object'], frames[i]['source']) <= GRIP_TOL * H
        ]
        expected_len = sorted(clean_lens)[len(clean_lens) // 2] if clean_lens else None
        grip_fixed = False
        for i in range(held_end):
            if frames[i].get('object') is not None and _dist(frames[i]['object'], frames[i]['source']) > GRIP_TOL * H:
                old_obj = list(frames[i]['object'])
                frames[i]['object'] = list(frames[i]['source'])
                if frames[i].get('tip') is not None:
                    if expected_len is not None and abs(_dist(frames[i]['tip'], frames[i]['source']) - expected_len) <= 0.18 * expected_len:
                        pass
                    else:
                        delta = _sub(frames[i]['source'], old_obj)
                        frames[i]['tip'] = [round(v, 4) for v in _add(frames[i]['tip'], delta)]
                grip_fixed = True
            if frames[i].get('second') is not None and frames[i].get('second_grip') is not None:
                if _dist(frames[i]['second'], frames[i]['second_grip']) > GRIP_TOL * H:
                    frames[i]['second'] = list(frames[i]['second_grip'])
                    grip_fixed = True
        if grip_fixed:
            applied.append('locked_melee_hand_grips')

        # Post-hit dead freeze -> inject damped_recoil settle
        cf = events.get('contact')
        if cf is not None and int(cf) < held_end - 2:
            cf_i = int(cf)
            max_freeze_frames = max(1, int(float(style['max_post_hit_freeze_s']) * fps))
            start_recoil = min(held_end - 1, cf_i + max_freeze_frames)
            base_tip = frames[min(cf_i + 1, n - 1)].get('tip')
            base_obj = frames[min(cf_i + 1, n - 1)].get('object')
            if base_tip is not None and base_obj is not None:
                still_cnt = sum(
                    1 for k in range(cf_i + 1, held_end)
                    if frames[k].get('tip') is not None and _dist(frames[k]['tip'], base_tip) <= 0.005 * H
                )
                if still_cnt * dt > float(style['max_post_hit_freeze_s']):
                    w_len = max(0.05 * H, _dist(base_tip, base_obj))
                    d_vec = _sub(base_tip, base_obj)
                    base_ang = math.atan2(d_vec[up_idx], d_vec[0])
                    for k in range(start_recoil, held_end):
                        t_rec = (k - start_recoil + 1) * dt
                        ang_k = base_ang + damped_recoil(t_rec, amplitude=0.24, decay=4.5, freq_hz=3.2)
                        obj_k = frames[k]['object']
                        new_tip = list(frames[k]['tip'])
                        new_tip[0] = round(float(obj_k[0]) + w_len * math.cos(ang_k), 4)
                        new_tip[up_idx] = round(max(float(body_norm.get('ground', 0.0)) + 0.03 * H, float(obj_k[up_idx]) + w_len * math.sin(ang_k)), 4)
                        frames[k]['tip'] = new_tip
                    applied.append(f'injected_damped_recoil_after_frame_{start_recoil}')

    # 6. Projectile emitter clearance & anti-tunneling
    if 'projectile_spawn' in archs:
        if not fixed.get('swept_collision', True):
            fixed['swept_collision'] = True
            applied.append('enabled_swept_collision')
        rf = events.get('release')
        if rf is not None:
            rf_i = int(rf)
            p_obj = frames[rf_i].get('projectile')
            if isinstance(p_obj, dict) and p_obj.get('pos') is not None:
                src = frames[rf_i]['source']
                if _dist(p_obj['pos'], src) > 0.12 * H:
                    p_obj['pos'] = [round(float(src[0]) + 0.06 * H, 4), *[round(float(v), 4) for v in src[1:]]]
                    applied.append('snapped_projectile_release_to_emitter')

    # 7. AoE hitbox clamp & dissipation cleanup
    if 'ability_aoe_beam' in archs:
        act_end = int(events.get('active_end', events.get('end', n - 1)))
        aoe_fixed = False
        for i, f in enumerate(frames):
            aoe = f.get('aoe') or f.get('beam')
            if not isinstance(aoe, dict):
                continue
            vr = float(aoe.get('visual_radius', aoe.get('visual_width', 0.0)))
            if vr > 0 and 'hitbox_radius' in aoe and float(aoe['hitbox_radius']) > vr * 1.10:
                aoe['hitbox_radius'] = round(vr, 4)
                aoe_fixed = True
            if i > act_end and aoe.get('active'):
                aoe['active'] = False
                aoe_fixed = True
        if aoe_fixed:
            applied.append('clamped_and_cleaned_aoe_hitboxes')

    return fixed, applied


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clip', nargs='?', help='Path to action trace JSON file (omit when using --scaffold)')
    parser.add_argument('--scaffold', choices=ARCHETYPES, help='Generate a physically valid starter clip JSON for an archetype')
    parser.add_argument('--out', help='Output JSON path for --scaffold')
    parser.add_argument('--autofix', help='Repair mechanical bugs in clip and write fixed JSON to this path')
    parser.add_argument('--fps', type=float, default=24.0, help='FPS for --scaffold (default: 24)')
    parser.add_argument('--height', type=float, default=1.65, help='Actor height in meters for --scaffold (default: 1.65)')
    parser.add_argument('--motion-style', choices=sorted(MOTION_STYLES), help='Override clip motion_style profile')
    parser.add_argument('--archetype', dest='archetypes', nargs='+', choices=ARCHETYPES, help='Override action archetype(s)')
    parser.add_argument('--html', help='Write self-contained interactive HTML forensics scrubber')
    parser.add_argument('--title', default='GDK Action & Animation Forensics Studio')
    parser.add_argument('--compact', action='store_true', help='Ultra-low-token delta output (<120 tokens; strips frame arrays)')
    parser.add_argument('--json', action='store_true', help='Print structured JSON report')
    args = parser.parse_args(argv)

    if args.scaffold:
        style_s = args.motion_style or 'stepped_hd2d_anime'
        clip = scaffold_clip(args.scaffold, motion_style=style_s, fps=args.fps, height_m=args.height)
        target_out = Path(args.out or args.clip or f'scaffold_{args.scaffold}.json')
        target_out.parent.mkdir(parents=True, exist_ok=True)
        target_out.write_text(json.dumps(clip, indent=2), encoding='utf-8')
        clip_path = target_out
    else:
        if not args.clip:
            parser.error('Provide CLIP.json or --scaffold ARCHETYPE')
        clip_path = Path(args.clip)
        clip = json.loads(clip_path.read_text(encoding='utf-8'))

    applied_fixes: list[str] = []
    if args.autofix:
        clip, applied_fixes = autofix_clip(clip, motion_style=args.motion_style, archetypes_override=args.archetypes)
        fix_out = Path(args.autofix)
        fix_out.parent.mkdir(parents=True, exist_ok=True)
        fix_out.write_text(json.dumps(clip, indent=2), encoding='utf-8')
        clip_path = fix_out

    report = analyze_clip(clip, motion_style=args.motion_style, archetypes_override=args.archetypes)
    if applied_fixes:
        report['autofix_applied'] = applied_fixes
    if args.html:
        html_out = render_html_report(clip, report, args.html, title=args.title)
        report['html_report'] = str(html_out)

    if args.json:
        out_payload = dict(report)
        if args.compact:
            out_payload['telemetry'] = {
                'peak_tip_speed_mps': report['telemetry']['peak_tip_speed_mps'],
                'peak_ang_speed_rads': report['telemetry']['peak_ang_speed_rads'],
            }
            out_payload['passed_count'] = len(report['passed_checks'])
            out_payload.pop('passed_checks', None)
        print(json.dumps(out_payload, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
    elif args.compact:
        t1, t2 = len(report['tier1_failures']), len(report['tier2_advisories'])
        fx_note = f" fixed={len(applied_fixes)}" if applied_fixes else ''
        print(f"{report['status']} {clip_path.name} | {report['motion_style']} | {','.join(report['archetypes'])} | T1={t1} T2={t2} ok={len(report['passed_checks'])}{fx_note}")
        for item in (report['tier1_failures'] + report['tier2_advisories'])[:6]:
            tag = 'T1' if item in report['tier1_failures'] else 'T2'
            loc = f"@f{item['frame']}" if item['frame'] is not None else ''
            print(f"  {tag} {item['code']}{loc}: {item['message']} -> {item['fix_recipe']}")
    else:
        print(f"[{report['status']}] {clip_path.name} | style={report['motion_style']} | archetypes={','.join(report['archetypes'])} | {report['frame_count']}f @ {report['fps']}fps")
        if applied_fixes:
            print('  Auto-fixed:', ', '.join(applied_fixes))
        print(f"  Peak speed: {report['telemetry']['peak_tip_speed_mps']:.2f} m/s | Peak angular: {report['telemetry']['peak_ang_speed_rads']:.2f} rad/s")
        if report['passed_checks']:
            print('  Verified:', ', '.join(report['passed_checks']))
        for item in report['tier1_failures']:
            loc = f"frame {item['frame']}" if item['frame'] is not None else 'clip'
            print(f"  FAIL [Tier 1 · {item['code']}] ({loc}): {item['message']}")
            print(f"       Fix: {item['fix_recipe']}")
        for item in report['tier2_advisories']:
            loc = f"frame {item['frame']}" if item['frame'] is not None else 'clip'
            print(f"  WARN [Tier 2 · {item['code']}] ({loc}): {item['message']}")
            print(f"       Fix: {item['fix_recipe']}")
        if args.html:
            print('  HTML Scrubber:', report['html_report'])
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
