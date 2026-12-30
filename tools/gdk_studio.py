#!/usr/bin/env python3
"""Universal Multi-Room Interactive Asset & Animation Studio (`git gdk studio`).

Generates a 100% offline, zero-dependency, self-contained HTML5 Workbench uniting four
part-level fine-tuning studios for any attached game project, plus deterministic zero-token
patch application (`--apply-patch PATCH.json`):

  1. Animation & Part-Layer Studio : Frame scrubber, onion-skin, per-part capsule/limb/weapon/AoE
                                     solo & mute toggles, live event/hitbox sliders, and frame-accurate
                                     WebAudio cue playback during animation preview.
  2. 3D Model & Sub-Part Studio    : Interactive 3D orbit/pan/zoom viewport reading `.glb` sub-meshes,
                                     shaded/wireframe/normal/black-silhouette modes, clickable sub-part
                                     outliner (solo/hide/highlight individual parts), and per-part
                                     transform/note fine-tuning controls.
  3. Sound & Sync Studio           : Interactive waveform + 3-band spectrum, live WebAudio playback with
                                     real-time Gain (dB), Trim Start/End (ms), Pitch, and High-Shelf EQ
                                     preview, synced against animation events.
  4. Sprite, Silhouette & Palette  : Integer pixel-grid loupe (1x-8x), live Shaded / Pure-Black Silhouette /
                                     Outline-Accent isolation toggle, pixel `#RRGGBB` eyedropper, and
                                     project `STYLE_GUIDE.md` palette swatch matcher.

Every adjustment across all four rooms records into a `< 80-token` `studio_patch.json` delta so
humans and agents communicate exact part/frame/ms edits with minimal token usage, or apply
mechanical clip/audio edits directly via `git gdk studio --apply-patch studio_patch.json`.
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for _folder in ('exams', 'tools', 'harness'):
    _p = str(ROOT / _folder)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import action_forensics as af  # type: ignore
import asset_inspector as ai  # type: ignore


def _extract_glb_preview(glb_path: Path, max_tris_per_part: int = 1200) -> dict[str, Any]:
    import glb as glb_mod  # type: ignore

    tmp_conv: Path | None = None
    actual_glb = glb_path
    if glb_path.suffix.lower() in ('.fbx', '.blend', '.obj'):
        tmp_conv = ai._convert_to_temp_glb(glb_path)
        actual_glb = tmp_conv
    try:
        g = glb_mod.Glb(actual_glb)
    finally:
        if tmp_conv is not None:
            tmp_conv.unlink(missing_ok=True)

    info = ai.inspect_model_glb(glb_path)
    world_mats = g.world()
    node_names = ai.unique_glb_node_names(g)
    parts_out: list[dict[str, Any]] = []

    # Map material baseColor factors (linear -> sRGB hex)
    mat_colors: list[str] = []
    for mat in g.j.get('materials', []):
        fac = mat.get('pbrMetallicRoughness', {}).get('baseColorFactor', [0.65, 0.68, 0.75, 1.0])
        em = mat.get('emissiveFactor', [0.0, 0.0, 0.0])
        rgb_srgb = []
        for c_i in range(3):
            lin = min(1.0, max(0.0, float(fac[c_i]) + 0.65 * float(em[c_i])))
            sr = lin * 12.92 if lin <= 0.0031308 else 1.055 * (lin ** (1.0 / 2.4)) - 0.055
            rgb_srgb.append(int(round(min(255.0, max(0.0, sr * 255.0)))))
        mat_colors.append('#{:02X}{:02X}{:02X}'.format(*rgb_srgb))

    for idx, node in enumerate(g.nodes):
        if 'mesh' not in node:
            continue
        uname = node_names[idx]
        mdata = ai.extract_glb_node_mesh(g, idx, world_mats)
        prims = mdata['primitives']
        if not prims:
            continue
        multi = len(prims) > 1
        for ps in prims:
            verts = ps['verts_world']
            faces = ps['faces_local']
            if verts is None or faces is None or not len(verts) or not len(faces):
                continue
            full_tris = int(len(faces))
            if len(faces) > max_tris_per_part:
                step = max(1, len(faces) // max_tris_per_part)
                faces = faces[::step]
            m_idx = ps['material_index']
            col = mat_colors[m_idx] if (m_idx is not None and m_idx < len(mat_colors)) else '#8B9BB4'
            mat_name = ps['material_name']
            part_key = f'{uname}:{mat_name}' if multi else uname
            parts_out.append({
                'name': part_key,
                'color': col,
                'material': mat_name,
                'tris': full_tris,
                'has_uv': bool(ps['has_uv']),
                'v': [[round(float(x), 4) for x in row] for row in verts],
                'f': [[int(i) for i in row] for row in faces],
            })

    return {
        'id': glb_path.stem,
        'file': glb_path.name,
        'path': str(glb_path),
        'metrics': info['metrics'],
        'issues': info['tier1_failures'] + info['tier2_advisories'],
        'parts': parts_out,
    }


def _extract_clip_bundle(clip_path: Path, frames_dir: Path | None = None, linked_audio_id: str | None = None) -> dict[str, Any]:
    clip = json.loads(clip_path.read_text(encoding='utf-8'))
    rep = af.analyze_clip(clip)
    _, norm_frames = af._normalize_body_and_feet(clip)
    dim = 3
    for nf in norm_frames:
        for pk in ('source', 'object', 'tip', 'target', 'com'):
            pt_cand = nf.get(pk)
            if isinstance(pt_cand, (list, tuple)) and len(pt_cand) >= 2:
                dim = len(pt_cand)
                break
        else:
            continue
        break
    up_idx = int((clip.get('body') or {}).get('up', 2 if dim >= 3 else 1)) if isinstance(clip.get('body'), dict) else (2 if dim >= 3 else 1)

    def proj(pt: list[float] | None) -> list[float] | None:
        if pt is None:
            return None
        return [round(float(pt[0]), 4), round(float(pt[up_idx]), 4)]

    part_names: set[str] = set()
    viz_frames: list[dict[str, Any]] = []
    for idx, f in enumerate(norm_frames):
        p2d = {}
        for k, (p0, p1, rad) in (f.get('parts') or {}).items():
            part_names.add(k)
            p2d[k] = [proj(p0), proj(p1), round(float(rad), 4)]
        pr = f.get('projectile') or {}
        aoe = f.get('aoe') or f.get('beam') or {}
        viz_frames.append({
            'i': idx,
            'source': proj(f.get('source')),
            'object': proj(f.get('object')),
            'tip': proj(f.get('tip')),
            'target': proj(f.get('target')),
            'com': proj(f.get('com')),
            'parts': p2d,
            'feet': {k: {'at': proj(v['at']), 'planted': bool(v.get('planted'))} for k, v in (f.get('feet') or {}).items()},
            'projectile': {'pos': proj(pr.get('pos')), 'radius': float(pr.get('radius', 0.05))} if pr.get('pos') else None,
            'aoe': {
                'center': proj(aoe.get('center') or f.get('source')),
                'visual_radius': float(aoe.get('visual_radius', aoe.get('visual_width', 0.0))),
                'hitbox_radius': float(aoe.get('hitbox_radius', aoe.get('hitbox_width', 0.0))),
                'active': bool(aoe.get('active', False)),
            } if aoe else None,
            'bvh': f.get('bvh_overlaps') or [],
        })

    thumbs: dict[str, str] = {}
    if frames_dir and frames_dir.is_dir():
        for fp in sorted(frames_dir.glob('*.png'))[:12]:
            if fp.stat().st_size <= 600_000:
                m = re.match(r'f(\d+)', fp.stem)
                key = str(int(m[1])) if m else fp.stem
                thumbs[key] = 'data:image/png;base64,' + base64.b64encode(fp.read_bytes()).decode('ascii')

    events = clip.get('events') or {}
    cues = clip.get('cues') or {}
    default_sfx_frame = (
        (cues.get('sfx') or {}).get('frame')
        if isinstance(cues.get('sfx'), dict)
        else events.get('release', events.get('contact', 0))
    )
    return {
        'id': clip_path.stem,
        'file': clip_path.name,
        'path': str(clip_path),
        'report': rep,
        'events': events,
        'sfx_frame': int(default_sfx_frame or 0),
        'linked_audio': linked_audio_id or '',
        'ground': float((clip.get('body') or {}).get('ground', 0.0)) if isinstance(clip.get('body'), dict) else 0.0,
        'target_radius': float(clip.get('target_radius', 0.08)),
        'part_layers': sorted(part_names),
        'frames': viz_frames,
        'thumbs': thumbs,
    }


def _extract_audio_bundle(wav_path: Path, max_embed_bytes: int = 900_000) -> dict[str, Any]:
    import grade_audiotech as ga  # type: ignore

    rep = ai.inspect_audio(wav_path)
    sr, _bits, x = ga.read(wav_path)
    mono = x.mean(axis=1)
    # Downsample waveform envelope to 240 bins for instant canvas drawing
    bins = 240
    step = max(1, len(mono) // bins)
    peaks = [round(float(np.abs(mono[i * step:min(len(mono), (i + 1) * step)]).max()), 4) for i in range(min(bins, (len(mono) + step - 1) // step))]

    data_uri = ''
    if wav_path.stat().st_size <= max_embed_bytes:
        data_uri = 'data:audio/wav;base64,' + base64.b64encode(wav_path.read_bytes()).decode('ascii')
    else:
        # Embed first 2.5s preview clip for oversized ambient loops so WebAudio still plays offline
        preview_n = min(len(x), int(2.5 * sr))
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tf:
            tmp_p = Path(tf.name)
        try:
            ai._write_pcm16_wav(tmp_p, sr, x[:preview_n])
            data_uri = 'data:audio/wav;base64,' + base64.b64encode(tmp_p.read_bytes()).decode('ascii')
        finally:
            tmp_p.unlink(missing_ok=True)

    return {
        'id': wav_path.stem,
        'file': wav_path.name,
        'path': str(wav_path),
        'metrics': rep['metrics'],
        'status': rep['status'],
        'issues': rep['tier1_failures'] + rep['tier2_advisories'],
        'peaks': peaks,
        'data_uri': data_uri,
    }


def _extract_sprite_bundle(png_path: Path) -> dict[str, Any]:
    rep = ai.inspect_texture(png_path, role='sprite')
    data_uri = 'data:image/png;base64,' + base64.b64encode(png_path.read_bytes()).decode('ascii')
    return {
        'id': png_path.stem,
        'file': png_path.name,
        'path': str(png_path),
        'metrics': rep['metrics'],
        'data_uri': data_uri,
    }


STUDIO_ROOMS = ('all', 'anim', 'model', 'audio', 'sprite', 'lighting', 'level')


def _extract_level_bundle(level_path: Path, project_dir: Path) -> dict[str, Any]:
    raw = json.loads(level_path.read_text(encoding='utf-8'))
    items: list[dict[str, Any]] = []
    if isinstance(raw, dict) and isinstance(raw.get('layout'), list):
        for idx, row in enumerate(raw['layout']):
            if isinstance(row, list) and len(row) >= 4:
                items.append({
                    'key': f'layout:{idx}',
                    'kind': str(row[0]),
                    'x': round(float(row[1]), 3),
                    'y': round(float(row[2]), 3),
                    'z': round(float(row[3]), 3),
                    'yaw': round(float(row[4]) if len(row) > 4 else 0.0, 2),
                    'scale': round(float(row[5]) if len(row) > 5 else 1.0, 3),
                })
        for actor_k in ('hero', 'boss'):
            if isinstance(raw.get(actor_k), list) and len(raw[actor_k]) >= 2:
                pt = raw[actor_k]
                items.append({
                    'key': f'spawn:{actor_k}',
                    'kind': actor_k.upper(),
                    'x': round(float(pt[0]), 3),
                    'y': round(float(pt[1]), 3),
                    'z': round(float(pt[2]) if len(pt) > 2 else 0.0, 3),
                    'yaw': 0.0,
                    'scale': 1.0,
                })
    elif isinstance(raw, dict):
        for list_k in ('entities', 'actors', 'spawns', 'nodes', 'objects'):
            if isinstance(raw.get(list_k), list):
                for idx, ent in enumerate(raw[list_k]):
                    if isinstance(ent, dict):
                        pos = ent.get('pos') or ent.get('position') or [ent.get('x', 0), ent.get('y', 0), ent.get('z', 0)]
                        items.append({
                            'key': f'{list_k}:{idx}',
                            'kind': str(ent.get('type') or ent.get('name') or f'Actor_{idx}'),
                            'x': round(float(pos[0]), 3),
                            'y': round(float(pos[1]), 3),
                            'z': round(float(pos[2]) if len(pos) > 2 else 0.0, 3),
                            'yaw': round(float(ent.get('yaw', ent.get('rot', 0.0))), 2),
                            'scale': round(float(ent.get('scale', 1.0)), 3),
                        })
                break
    cam = raw.get('camera') if isinstance(raw, dict) and isinstance(raw.get('camera'), dict) else {'pos': [0.0, -18.0, 5.5], 'target': [0.0, 0.0, 2.0], 'fov': 45}
    rel = level_path.relative_to(project_dir).as_posix() if level_path.resolve().is_relative_to(project_dir.resolve()) else str(level_path)
    return {'id': level_path.stem, 'file': rel, 'path': str(level_path), 'camera': cam, 'items': items}


def apply_studio_patch(patch_path: Path, project_dir: Path) -> dict[str, Any]:
    """Deterministically apply exported `studio_patch.json` edits to 3D GLBs, clips, WAVs, and level layouts in 0 LLM tokens."""
    patch = json.loads(patch_path.read_text(encoding='utf-8'))
    applied: list[str] = []
    model_notes: dict[str, Any] = {}

    for model_rel, part_edits in (patch.get('models') or {}).items():
        if not isinstance(part_edits, dict):
            continue
        mp = Path(model_rel) if Path(model_rel).is_absolute() else (project_dir / model_rel)
        if not mp.is_file():
            matches = list(project_dir.rglob(Path(model_rel).name))
            if matches:
                mp = matches[0]
        out_glb = Path(part_edits['__out_path__']) if isinstance(part_edits.get('__out_path__'), str) else mp
        clean_edits = {k: v for k, v in part_edits.items() if isinstance(v, dict) and not k.startswith('__')}
        if mp.is_file() and mp.suffix.lower() == '.glb' and clean_edits:
            patched_parts = ai.patch_glb_subparts(mp, clean_edits, out_path=out_glb)
            if patched_parts:
                applied.append(f'updated_model:{out_glb.name}[{",".join(patched_parts)}]')
        notes_only = {k: v['note'] for k, v in clean_edits.items() if v.get('note')}
        if notes_only:
            model_notes[model_rel] = notes_only

    for clip_rel, edits in (patch.get('clips') or {}).items():
        cp = Path(clip_rel) if Path(clip_rel).is_absolute() else (project_dir / clip_rel)
        if not cp.is_file():
            matches = list(project_dir.rglob(Path(clip_rel).name))
            if matches:
                cp = matches[0]
        if not cp.is_file():
            continue
        clip = json.loads(cp.read_text(encoding='utf-8'))
        if 'fps' in edits:
            clip['fps'] = float(edits['fps'])
        events = clip.setdefault('events', {})
        if 'release' in edits and edits['release'] is not None:
            if 'active_start' in events and 'release' not in events:
                events['active_start'] = int(edits['release'])
            else:
                events['release'] = int(edits['release'])
        if 'contact' in edits and edits['contact'] is not None:
            if 'active_end' in events and 'contact' not in events:
                events['active_end'] = int(edits['contact'])
            else:
                events['contact'] = int(edits['contact'])
        for ek in ('telegraph_start', 'start', 'active_start', 'active_end', 'end'):
            if ek in edits and edits[ek] is not None:
                events[ek] = int(edits[ek])
        if 'sfx_frame' in edits and edits['sfx_frame'] is not None:
            clip.setdefault('cues', {})['sfx'] = {'frame': int(edits['sfx_frame'])}
        if 'hitbox_scale' in edits and abs(float(edits['hitbox_scale']) - 1.0) > 1e-3:
            hs = float(edits['hitbox_scale'])
            if 'target_radius' in clip:
                clip['target_radius'] = round(float(clip['target_radius']) * hs, 4)
            for f in clip.get('frames') or []:
                if isinstance(f.get('projectile'), dict) and 'radius' in f['projectile']:
                    f['projectile']['radius'] = round(float(f['projectile']['radius']) * hs, 4)
                for k in ('aoe', 'beam'):
                    if isinstance(f.get(k), dict):
                        for rk in ('hitbox_radius', 'hitbox_width'):
                            if rk in f[k]:
                                f[k][rk] = round(float(f[k][rk]) * hs, 4)
        out_cp = Path(edits['out_path']) if edits.get('out_path') else cp
        out_cp.write_text(json.dumps(clip, indent=2), encoding='utf-8')
        applied.append(f'updated_clip:{out_cp.name}')

    for wav_rel, edits in (patch.get('audio') or {}).items():
        wp = Path(wav_rel) if Path(wav_rel).is_absolute() else (project_dir / wav_rel)
        if not wp.is_file():
            matches = list(project_dir.rglob(Path(wav_rel).name))
            if matches:
                wp = matches[0]
        if not wp.is_file():
            continue
        import grade_audiotech as ga  # type: ignore
        sr, _bits, x = ga.read(wp)
        y = x.astype(np.float64).copy()
        trim_s = max(0, int(float(edits.get('trim_start_ms', 0.0)) * sr / 1000.0))
        trim_e = max(0, int(float(edits.get('trim_end_ms', 0.0)) * sr / 1000.0))
        if trim_s > 0 and trim_s < len(y) - 32:
            y = y[trim_s:]
            fi = min(len(y), max(8, int(0.0025 * sr)))
            y[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        if trim_e > 0 and trim_e < len(y) - 32:
            y = y[:len(y) - trim_e]
            fo = min(len(y), max(16, int(0.008 * sr)))
            y[-fo:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fo))))[:, None]
        pitch_st = float(edits.get('pitch_st', 0.0))
        if abs(pitch_st) > 0.05 and len(y) > 16:
            rate = 2.0 ** (pitch_st / 12.0)
            new_len = max(16, int(round(len(y) / rate)))
            src_t = np.linspace(0.0, len(y) - 1, new_len)
            y = np.stack([np.interp(src_t, np.arange(len(y)), y[:, ch_i]) for ch_i in range(y.shape[1])], axis=1)
        shelf_db = float(edits.get('high_shelf_db', 0.0))
        if abs(shelf_db) > 0.05 and len(y) > 8:
            freqs = np.fft.rfftfreq(len(y), d=1.0 / sr)
            # Smooth 2400 Hz high-shelf response matching WebAudio Biquad highshelf
            weight = 1.0 / (1.0 + (2400.0 / np.maximum(freqs, 1.0)) ** 2)
            gain_curve = 10.0 ** ((shelf_db * weight) / 20.0)
            for ch_i in range(y.shape[1]):
                Y_f = np.fft.rfft(y[:, ch_i])
                y[:, ch_i] = np.fft.irfft(Y_f * gain_curve, n=len(y))
        gain_db = float(edits.get('gain_db', 0.0))
        if abs(gain_db) > 0.05:
            y *= 10.0 ** (gain_db / 20.0)
        tp_after = ga.true_peak(y)
        if tp_after > -1.05:
            y *= 10.0 ** ((-1.2 - tp_after) / 20.0)
        out_target = Path(edits['out_path']) if edits.get('out_path') else wp
        ai._write_pcm16_wav(out_target, sr, y)
        applied.append(f'updated_audio:{out_target.name}')

    for lvl_rel, edits in (patch.get('levels') or {}).items():
        lp = Path(lvl_rel) if Path(lvl_rel).is_absolute() else (project_dir / lvl_rel)
        if not lp.is_file():
            matches = list(project_dir.rglob(Path(lvl_rel).name))
            if matches:
                lp = matches[0]
        if not lp.is_file():
            continue
        raw = json.loads(lp.read_text(encoding='utf-8'))
        if 'camera_fov' in edits and isinstance(raw.get('camera'), dict):
            raw['camera']['fov'] = float(edits['camera_fov'])
        for item_key, delta in (edits.get('items') or {}).items():
            if ':' not in item_key:
                continue
            prefix, rest = item_key.split(':', 1)
            if prefix == 'layout' and isinstance(raw.get('layout'), list):
                idx = int(rest)
                if 0 <= idx < len(raw['layout']):
                    row = raw['layout'][idx]
                    if 'x' in delta: row[1] = round(float(delta['x']), 3)
                    if 'y' in delta: row[2] = round(float(delta['y']), 3)
                    if 'z' in delta: row[3] = round(float(delta['z']), 3)
                    if 'yaw' in delta and len(row) > 4: row[4] = round(float(delta['yaw']), 2)
                    if 'scale' in delta and len(row) > 5: row[5] = round(float(delta['scale']), 3)
            elif prefix == 'spawn':
                if isinstance(raw.get(rest), list) and len(raw[rest]) >= 2:
                    if 'x' in delta: raw[rest][0] = round(float(delta['x']), 3)
                    if 'y' in delta: raw[rest][1] = round(float(delta['y']), 3)
                    if 'z' in delta and len(raw[rest]) > 2: raw[rest][2] = round(float(delta['z']), 3)
            elif prefix in ('entities', 'actors', 'spawns', 'nodes', 'objects') and isinstance(raw.get(prefix), list):
                idx = int(rest)
                if 0 <= idx < len(raw[prefix]) and isinstance(raw[prefix][idx], dict):
                    ent = raw[prefix][idx]
                    if isinstance(ent.get('pos'), list) and len(ent['pos']) >= 2:
                        if 'x' in delta: ent['pos'][0] = round(float(delta['x']), 3)
                        if 'y' in delta: ent['pos'][1] = round(float(delta['y']), 3)
                        if 'z' in delta and len(ent['pos']) > 2: ent['pos'][2] = round(float(delta['z']), 3)
                    elif isinstance(ent.get('position'), list) and len(ent['position']) >= 2:
                        if 'x' in delta: ent['position'][0] = round(float(delta['x']), 3)
                        if 'y' in delta: ent['position'][1] = round(float(delta['y']), 3)
                        if 'z' in delta and len(ent['position']) > 2: ent['position'][2] = round(float(delta['z']), 3)
                    else:
                        for ax in ('x', 'y', 'z'):
                            if ax in delta: ent[ax] = round(float(delta[ax]), 3)
                    if 'yaw' in delta: ent['yaw'] = round(float(delta['yaw']), 2)
                    if 'scale' in delta: ent['scale'] = round(float(delta['scale']), 3)
        out_lp = Path(edits['out_path']) if edits.get('out_path') else lp
        out_lp.write_text(json.dumps(raw, indent=2), encoding='utf-8')
        applied.append(f'updated_level:{out_lp.name}')

    return {
        'ok': True,
        'applied': applied,
        'remaining_model_part_notes': model_notes,
        'remaining_sprite_notes': patch.get('sprites') or {},
        'remaining_lighting_recipe': patch.get('lighting') or {},
    }


def build_studio_html(
    project_dir: Path,
    out_html: Path,
    glbs: list[Path],
    clips: list[tuple[Path, Path | None, str | None]],
    wavs: list[Path],
    sprites: list[Path],
    levels: list[Path] | None = None,
    initial_room: str = 'anim',
    title: str | None = None,
) -> Path:
    palette: list[str] = []
    style_doc = project_dir / 'STYLE_GUIDE.md'
    if style_doc.is_file():
        palette = list(dict.fromkeys(m.upper() for m in re.findall(r'#[0-9A-Fa-f]{6}\b', style_doc.read_text(encoding='utf-8-sig'))))[:14]

    models_data = [_extract_glb_preview(gp) for gp in glbs if gp.is_file()]
    audio_data = [_extract_audio_bundle(wp) for wp in wavs if wp.is_file()]
    clips_data = [_extract_clip_bundle(cp, fdir, aid) for cp, fdir, aid in clips if cp.is_file()]
    sprites_data = [_extract_sprite_bundle(sp) for sp in sprites if sp.is_file()]
    levels_data = [_extract_level_bundle(lp, project_dir) for lp in (levels or []) if lp.is_file()]
    if not levels_data:
        levels_data = [{
            'id': 'default_stage',
            'file': 'stage_layout.json',
            'path': '',
            'camera': {'pos': [0, -18, 5.5], 'target': [0, 0, 2.0], 'fov': 45},
            'items': [
                {'key': 'spawn:hero', 'kind': 'HERO', 'x': -3.5, 'y': 0.0, 'z': 0.0, 'yaw': 0.0, 'scale': 1.0},
                {'key': 'spawn:boss', 'kind': 'BOSS', 'x': 3.5, 'y': 0.0, 'z': 0.0, 'yaw': 180.0, 'scale': 1.0},
            ],
        }]

    start_room = 'anim' if initial_room == 'all' else initial_room
    studio_title = title or f'{project_dir.name} · GDK 6-Room Multi-Discipline Studio'
    payload = json.dumps({
        'project': project_dir.name,
        'initial_room': start_room,
        'palette': palette,
        'models': models_data,
        'clips': clips_data,
        'audio': audio_data,
        'sprites': sprites_data,
        'levels': levels_data,
    })

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(studio_title)}</title>
<style>
  :root {{ --bg:#0b0f17; --panel:#141a24; --panel2:#1b2332; --ink:#e6edf3; --muted:#8b949e; --accent:#38bdf8; --ok:#22c55e; --warn:#f59e0b; --bad:#ef4444; --border:#2a3446; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink); font:13px/1.45 system-ui,-apple-system,Segoe UI,sans-serif; }}
  header {{ display:flex; align-items:center; justify-content:space-between; gap:12px; padding:12px 18px; background:var(--panel); border-bottom:1px solid var(--border); flex-wrap:wrap; }}
  .tabs {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .tab {{ padding:7px 14px; border-radius:7px; border:1px solid var(--border); background:var(--panel2); color:var(--ink); cursor:pointer; font-weight:600; }}
  .tab.active {{ background:#0284c7; border-color:#38bdf8; color:#fff; }}
  button, select, input[type=text], input[type=number] {{ background:var(--panel2); color:var(--ink); border:1px solid var(--border); border-radius:6px; padding:5px 9px; font-size:12.5px; }}
  button {{ cursor:pointer; }}
  button:hover {{ border-color:var(--accent); }}
  .btn-primary {{ background:#0284c7; border-color:#38bdf8; color:#fff; font-weight:600; }}
  .room {{ display:none; padding:16px; }}
  .room.active {{ display:grid; gap:14px; }}
  .two-col {{ grid-template-columns:minmax(480px,1.45fr) minmax(320px,1fr); }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:10px; padding:13px; }}
  canvas {{ width:100%; background:#070a10; border:1px solid #1e2636; border-radius:8px; display:block; }}
  .row {{ display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-top:8px; }}
  .part-list {{ max-height:250px; overflow:auto; border:1px solid var(--border); border-radius:7px; padding:6px; background:#0d121b; }}
  .part-item {{ display:flex; align-items:center; justify-content:space-between; padding:5px 7px; border-radius:5px; cursor:pointer; margin-bottom:3px; }}
  .part-item:hover, .part-item.sel {{ background:#1e293b; border-left:3px solid var(--accent); }}
  .pill {{ display:inline-block; padding:2px 7px; border-radius:999px; font-size:11px; background:#1e293b; color:var(--accent); }}
  .swatch {{ width:22px; height:22px; border-radius:5px; border:1px solid #fff4; display:inline-block; cursor:pointer; }}
  label.slider {{ display:grid; grid-template-columns:130px 1fr 56px; align-items:center; gap:8px; margin:5px 0; font-size:12px; }}
  pre#patchBox {{ margin:8px 0 0; padding:9px; background:#070a10; border:1px solid var(--border); border-radius:7px; font-size:11.5px; color:#93c5fd; max-height:130px; overflow:auto; white-space:pre-wrap; }}
</style>
</head>
<body>
<header>
  <div>
    <strong style="font-size:15px">{html.escape(studio_title)}</strong>
    <span class="pill" id="patchCount">0 pending edits</span>
  </div>
  <div class="tabs">
    <button id="tab-anim" class="tab active" onclick="showRoom('anim', this)">1. Animation Studio</button>
    <button id="tab-model" class="tab" onclick="showRoom('model', this)">2. 3D Model &amp; Parts</button>
    <button id="tab-audio" class="tab" onclick="showRoom('audio', this)">3. Sound &amp; Mix</button>
    <button id="tab-sprite" class="tab" onclick="showRoom('sprite', this)">4. Sprite &amp; Palette</button>
    <button id="tab-lighting" class="tab" onclick="showRoom('lighting', this)">5. Lighting &amp; VFX</button>
    <button id="tab-level" class="tab" onclick="showRoom('level', this)">6. Level &amp; Arena</button>
  </div>
  <div style="display:flex;gap:6px">
    <button class="btn-primary" onclick="copyPatch()">Copy &lt;60-Token Agent Patch</button>
    <button onclick="downloadPatch()">Save studio_patch.json</button>
  </div>
</header>

<!-- ROOM 1: ANIMATION & PART-LAYER STUDIO -->
<section id="room-anim" class="room two-col active">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Clip: <select id="animSelect" onchange="selectClip(this.value)"></select></div>
      <div>Linked SFX: <select id="animAudioSelect" onchange="linkAnimAudio(this.value)"></select></div>
    </div>
    <canvas id="animCanvas" width="820" height="420" style="height:400px;margin-top:8px"></canvas>
    <div class="row">
      <button class="btn-primary" id="animPlayBtn" onclick="toggleAnimPlay()">Play + Synced SFX</button>
      <button onclick="stepAnim(-1)">&lt;</button>
      <button onclick="stepAnim(1)">&gt;</button>
      <input id="animScrub" type="range" min="0" max="23" value="0" style="flex:1" oninput="setAnimFrame(Number(this.value))">
      <span id="animFrameLbl" style="min-width:92px">Frame 0</span>
      <label><input type="checkbox" id="animOnion" checked onchange="drawAnim()"> Onion-skin</label>
      <label><input type="checkbox" id="animThumbBg" checked onchange="drawAnim()"> Sprite PiP</label>
    </div>
  </div>
  <div class="card" style="display:flex;flex-direction:column;gap:10px">
    <div>
      <strong>Per-Part Layer Solo &amp; Visibility</strong>
      <div id="animLayers" class="row"></div>
    </div>
    <div>
      <strong>Live Timing, Hitbox &amp; Audio Sync Fine-Tuning</strong>
      <label class="slider">Playback FPS <input id="slFps" type="range" min="6" max="60" value="24" oninput="tuneClip('fps', Number(this.value))"><span id="vFps">24</span></label>
      <label class="slider">Release / Active Frame <input id="slRel" type="range" min="0" max="23" value="7" oninput="tuneClip('release', Number(this.value))"><span id="vRel">7</span></label>
      <label class="slider">Contact Frame <input id="slHit" type="range" min="0" max="23" value="11" oninput="tuneClip('contact', Number(this.value))"><span id="vHit">11</span></label>
      <label class="slider">SFX Trigger Frame <input id="slSfx" type="range" min="0" max="23" value="7" oninput="tuneClip('sfx_frame', Number(this.value))"><span id="vSfx">7</span></label>
      <label class="slider">AoE/Hitbox Scale <input id="slHbox" type="range" min="0.5" max="1.5" step="0.02" value="1.0" oninput="tuneClip('hitbox_scale', Number(this.value))"><span id="vHbox">1.00x</span></label>
    </div>
    <div>
      <strong>Forensics Diagnostics (click to jump to frame)</strong>
      <div id="animIssues" class="part-list" style="max-height:155px"></div>
    </div>
  </div>
</section>

<!-- ROOM 2: 3D MODEL & SUB-PART STUDIO -->
<section id="room-model" class="room two-col">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>3D GLB Model: <select id="modelSelect" onchange="selectModel(this.value)"></select></div>
      <div>
        Shader:
        <select id="modelMode" onchange="drawModel()">
          <option value="shaded">Shaded + Key Light</option>
          <option value="wire">Wireframe Overlay</option>
          <option value="normal">World Normal Check</option>
          <option value="silhouette">Pure Black Silhouette Gate</option>
        </select>
        <button onclick="resetOrbit()">Reset Camera</button>
      </div>
    </div>
    <canvas id="modelCanvas" width="820" height="440" style="height:420px;margin-top:8px;cursor:grab"></canvas>
    <div class="row" style="color:var(--muted);font-size:12px">
      Drag left-mouse to orbit 360° · Scroll wheel to zoom · Click any sub-part on the right to Solo / Highlight / Fine-Tune.
    </div>
  </div>
  <div class="card" style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;justify-content:space-between;align-items:center">
      <strong>Sub-Part Outliner (<span id="partCountLbl">0</span> parts)</strong>
      <div>
        <button onclick="soloSelectedPart()">Solo Selected</button>
        <button onclick="showAllParts()">Show All</button>
      </div>
    </div>
    <div id="partList" class="part-list"></div>
    <div id="partInspector" style="border-top:1px solid var(--border);padding-top:8px">
      <strong id="selPartTitle">Select a sub-part</strong>
      <label class="slider">Part Scale <input id="slPScale" type="range" min="0.5" max="1.6" step="0.02" value="1.0" oninput="tunePart()"><span id="vPScale">1.00x</span></label>
      <label class="slider">Offset dX (m) <input id="slPDx" type="range" min="-0.4" max="0.4" step="0.01" value="0" oninput="tunePart()"><span id="vPDx">0.00</span></label>
      <label class="slider">Offset dY/Depth (m) <input id="slPDy" type="range" min="-0.4" max="0.4" step="0.01" value="0" oninput="tunePart()"><span id="vPDy">0.00</span></label>
      <label class="slider">Offset dZ/Up (m) <input id="slPDz" type="range" min="-0.4" max="0.4" step="0.01" value="0" oninput="tunePart()"><span id="vPDz">0.00</span></label>
      <div class="row"><input id="partNote" type="text" placeholder="Agent fine-tune instruction for this part..." style="flex:1" oninput="tunePart()"></div>
    </div>
  </div>
</section>

<!-- ROOM 3: SOUND & SYNC STUDIO -->
<section id="room-audio" class="room two-col">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Audio Asset: <select id="audioSelect" onchange="selectAudio(this.value)"></select></div>
      <div style="display:flex;gap:6px">
        <button class="btn-primary" onclick="playTunedAudio()">Play Live WebAudio Preview</button>
      </div>
    </div>
    <canvas id="audioCanvas" width="820" height="280" style="height:260px;margin-top:8px"></canvas>
    <div id="audioMetrics" class="row" style="color:var(--muted)"></div>
  </div>
  <div class="card">
    <strong>Real-Time WebAudio Fine-Tuning Rack</strong>
    <label class="slider">Gain Trim (dB) <input id="slAGain" type="range" min="-18" max="26" step="0.5" value="0" oninput="tuneAudio()"><span id="vAGain">0.0 dB</span></label>
    <label class="slider">Trim Leading (ms) <input id="slATrimS" type="range" min="0" max="250" step="1" value="0" oninput="tuneAudio()"><span id="vATrimS">0 ms</span></label>
    <label class="slider">Trim Tail (ms) <input id="slATrimE" type="range" min="0" max="500" step="5" value="0" oninput="tuneAudio()"><span id="vATrimE">0 ms</span></label>
    <label class="slider">Pitch (semitones) <input id="slAPitch" type="range" min="-12" max="12" step="0.5" value="0" oninput="tuneAudio()"><span id="vAPitch">0.0 st</span></label>
    <label class="slider">Bronze/High Shelf (dB) <input id="slAHigh" type="range" min="-12" max="18" step="0.5" value="0" oninput="tuneAudio()"><span id="vAHigh">0.0 dB</span></label>
    <div style="margin-top:10px">
      <strong>Sound Forensics Advisories</strong>
      <div id="audioIssues" class="part-list" style="max-height:130px;margin-top:5px"></div>
    </div>
  </div>
</section>

<!-- ROOM 4: SPRITE, SILHOUETTE & PALETTE LOUPE -->
<section id="room-sprite" class="room two-col">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Sprite / Render: <select id="spriteSelect" onchange="selectSprite(this.value)"></select></div>
      <div>
        View Gate:
        <select id="spriteMode" onchange="drawSprite()">
          <option value="shaded">1. Shaded Cutout</option>
          <option value="silhouette">2. Pure Black Silhouette Gate</option>
          <option value="outline">3. Perimeter Outline Isolation (#000000 = Red)</option>
        </select>
        Zoom:
        <select id="spriteZoom" onchange="resetSpritePan(); drawSprite()">
          <option value="1" selected>1x Exact</option><option value="2">2x Integer Loupe</option><option value="4">4x Texel Grid</option><option value="8">8x Micro Grid</option>
        </select>
      </div>
    </div>
    <canvas id="spriteCanvas" width="760" height="420" style="height:410px;margin-top:8px;cursor:crosshair"></canvas>
  </div>
  <div class="card">
    <strong>STYLE_GUIDE.md Official Swatches &amp; Live Eyedropper</strong>
    <div id="paletteBar" class="row" style="margin:8px 0 12px"></div>
    <div id="eyedropReadout" style="padding:10px;background:#0d121b;border:1px solid var(--border);border-radius:7px">
      Click any pixel on the sprite canvas to inspect exact <code>#RRGGBB</code>, alpha, and nearest official palette swatch.
    </div>
    <div class="row" style="margin-top:10px">
      <input id="spriteNote" type="text" placeholder="Record silhouette/outline/accent note for agent..." style="flex:1" oninput="tuneSprite()">
    </div>
  </div>
</section>

<!-- ROOM 5: LIGHTING, SHADER & VFX STUDIO -->
<section id="room-lighting" class="room two-col">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <strong>Live Key/Fill Lighting, Outline &amp; VFX Pulse Preview</strong>
      <div>Target Mesh: <select id="litModelSelect" onchange="drawLighting()"></select></div>
    </div>
    <canvas id="litCanvas" width="800" height="420" style="height:400px;margin-top:8px"></canvas>
  </div>
  <div class="card">
    <strong>Lighting, Rim/Outline &amp; VFX Curve Controls</strong>
    <label class="slider">Key Light Azimuth <input id="slLAz" type="range" min="-180" max="180" value="-135" oninput="tuneLighting()"><span id="vLAz">-135°</span></label>
    <label class="slider">Key Light Elevation <input id="slLEl" type="range" min="-20" max="85" value="42" oninput="tuneLighting()"><span id="vLEl">42°</span></label>
    <label class="slider">Key Energy <input id="slLEn" type="range" min="0.2" max="6.0" step="0.1" value="3.4" oninput="tuneLighting()"><span id="vLEn">3.4</span></label>
    <label class="slider">Cool Fill Ratio <input id="slLFill" type="range" min="0.05" max="1.2" step="0.05" value="0.35" oninput="tuneLighting()"><span id="vLFill">0.35</span></label>
    <label class="slider">VFX Ring Radius (m) <input id="slLVfx" type="range" min="0.0" max="2.8" step="0.05" value="1.1" oninput="tuneLighting()"><span id="vLVfx">1.10m</span></label>
    <div class="row">
      Key Color: <input id="colLKey" type="color" value="#FFE0A3" onchange="tuneLighting()">
      Fill Color: <input id="colLFill" type="color" value="#4A5570" onchange="tuneLighting()">
      Outline Hex: <input id="colLOut" type="color" value="#1B2540" onchange="tuneLighting()">
    </div>
  </div>
</section>

<!-- ROOM 6: LEVEL, ARENA & CAMERA LAYOUT STUDIO -->
<section id="room-level" class="room two-col">
  <div class="card">
    <div class="row" style="margin-top:0;justify-content:space-between">
      <div>Stage / Level JSON: <select id="lvlSelect" onchange="selectLevel(this.value)"></select></div>
      <div style="color:var(--muted);font-size:12px">Click &amp; drag any marker on the spatial grid to reposition spawns &amp; props</div>
    </div>
    <canvas id="lvlCanvas" width="820" height="420" style="height:400px;margin-top:8px;cursor:pointer"></canvas>
  </div>
  <div class="card" style="display:flex;flex-direction:column;gap:10px">
    <div>
      <strong>Camera &amp; Stage Controls</strong>
      <label class="slider">Camera FOV (deg) <input id="slCamFov" type="range" min="20" max="95" value="46" oninput="tuneLevelCam()"><span id="vCamFov">46°</span></label>
    </div>
    <div>
      <strong>Selected Stage Actor: <span id="selLvlActor" style="color:var(--accent)">none</span></strong>
      <label class="slider">World X (m) <input id="slLX" type="range" min="-40" max="40" step="0.1" value="0" oninput="tuneLevelItem()"><span id="vLX">0.0</span></label>
      <label class="slider">World Y/Depth (m) <input id="slLY" type="range" min="-25" max="60" step="0.1" value="0" oninput="tuneLevelItem()"><span id="vLY">0.0</span></label>
      <label class="slider">Yaw (deg) <input id="slLYaw" type="range" min="-180" max="360" step="1" value="0" oninput="tuneLevelItem()"><span id="vLYaw">0°</span></label>
      <label class="slider">Scale <input id="slLScl" type="range" min="0.2" max="3.0" step="0.05" value="1.0" oninput="tuneLevelItem()"><span id="vLScl">1.00x</span></label>
    </div>
    <div id="lvlList" class="part-list" style="max-height:170px"></div>
  </div>
</section>

<div style="padding:0 16px 18px">
  <div class="card">
    <strong>Compact Agent Patch Preview (<code>git gdk studio --apply-patch studio_patch.json</code> or paste into chat in &lt;60 tokens)</strong>
    <pre id="patchBox">{{}}</pre>
  </div>
</div>

<script>
const STUDIO = {payload};
const PATCH = {{ project: STUDIO.project, clips: {{}}, models: {{}}, audio: {{}}, sprites: {{}}, lighting: {{}}, levels: {{}} }};

function updatePatchUI() {{
  const clean = {{ project: PATCH.project }};
  ['clips','models','audio','sprites','lighting','levels'].forEach(k => {{ if (Object.keys(PATCH[k]).length) clean[k] = PATCH[k]; }});
  const txt = JSON.stringify(clean);
  document.getElementById('patchBox').textContent = JSON.stringify(clean, null, 2);
  const cnt = ['clips','models','audio','sprites','lighting','levels'].reduce((a, k) => a + Object.keys(PATCH[k]).length, 0);
  document.getElementById('patchCount').textContent = cnt + ' tuned studio(s) · ~' + Math.ceil(txt.length / 4) + ' tokens';
}}
function copyPatch() {{
  navigator.clipboard.writeText(document.getElementById('patchBox').textContent);
  document.getElementById('patchCount').textContent = 'Copied compact patch to clipboard!';
}}
function downloadPatch() {{
  const blob = new Blob([document.getElementById('patchBox').textContent], {{type:'application/json'}});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'studio_patch.json'; a.click();
}}
function showRoom(id, btn) {{
  document.querySelectorAll('.room').forEach(r => r.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('room-' + id).classList.add('active');
  btn.classList.add('active');
}}

// ---------------- WebAudio Engine ----------------
let actx = null;
const decodedAudio = {{}};
async function ensureAudio(id) {{
  if (!id) return null;
  const item = STUDIO.audio.find(a => a.id === id);
  if (!item || !item.data_uri) return null;
  if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)();
  if (actx.state === 'suspended') await actx.resume();
  if (!decodedAudio[id]) {{
    const res = await fetch(item.data_uri);
    const buf = await res.arrayBuffer();
    decodedAudio[id] = await actx.decodeAudioData(buf);
  }}
  return {{ item, buffer: decodedAudio[id] }};
}}
async function triggerWebAudio(id) {{
  const loaded = await ensureAudio(id);
  if (!loaded) return;
  const cfg = (PATCH.audio[loaded.item.file] || {{}});
  const src = actx.createBufferSource();
  src.buffer = loaded.buffer;
  src.playbackRate.value = Math.pow(2, (cfg.pitch_st || 0) / 12);
  const shelf = actx.createBiquadFilter();
  shelf.type = 'highshelf'; shelf.frequency.value = 2400; shelf.gain.value = cfg.high_shelf_db || 0;
  const gain = actx.createGain();
  gain.gain.value = Math.pow(10, (cfg.gain_db || 0) / 20);
  src.connect(shelf); shelf.connect(gain); gain.connect(actx.destination);
  const startS = Math.min(loaded.buffer.duration * 0.9, (cfg.trim_start_ms || 0) / 1000);
  const durS = Math.max(0.04, loaded.buffer.duration - startS - ((cfg.trim_end_ms || 0) / 1000));
  src.start(0, startS, durS);
}}

// ---------------- Room 1: Animation & Part-Layer Studio ----------------
let curClipIdx = 0, animFrame = 0, animPlaying = false, animLastTs = 0, animAcc = 0;
const layerVis = {{ weapon:true, projectile:true, aoe:true, feet:true }};
const thumbCache = {{}};

function drawEmptyBanner(canvasId, msg) {{
  const cv = document.getElementById(canvasId); if (!cv) return;
  const ctx = cv.getContext('2d');
  ctx.fillStyle = '#090d14'; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.fillStyle = '#8b949e'; ctx.font = '13px sans-serif';
  ctx.fillText(msg, 24, Math.round(cv.height / 2));
}}

function initAnimRoom() {{
  const sel = document.getElementById('animSelect');
  STUDIO.clips.forEach((c, i) => sel.add(new Option(c.id + ' (' + c.report.motion_style + ')', i)));
  const asel = document.getElementById('animAudioSelect');
  asel.add(new Option('(none)', ''));
  STUDIO.audio.forEach(a => asel.add(new Option(a.file, a.id)));
  if (STUDIO.clips.length) selectClip(0);
  else drawEmptyBanner('animCanvas', 'No action trace JSON loaded in this session (--clip).');
}}
function selectClip(i) {{
  curClipIdx = Number(i); animFrame = 0;
  const c = STUDIO.clips[curClipIdx]; if (!c || !c.frames.length) return;
  document.getElementById('animScrub').max = c.frames.length - 1;
  document.getElementById('slRel').max = c.frames.length - 1;
  document.getElementById('slHit').max = c.frames.length - 1;
  document.getElementById('slSfx').max = c.frames.length - 1;
  document.getElementById('slFps').value = c.report.fps; document.getElementById('vFps').textContent = c.report.fps;
  const rel = c.events.release ?? c.events.active_start ?? 0;
  const hit = c.events.contact ?? c.events.active_end ?? 0;
  document.getElementById('slRel').value = rel; document.getElementById('vRel').textContent = rel;
  document.getElementById('slHit').value = hit; document.getElementById('vHit').textContent = hit;
  document.getElementById('slSfx').value = c.sfx_frame; document.getElementById('vSfx').textContent = c.sfx_frame;
  document.getElementById('slHbox').value = 1.0; document.getElementById('vHbox').textContent = '1.00x';
  document.getElementById('animAudioSelect').value = c.linked_audio || (STUDIO.audio[0] ? STUDIO.audio[0].id : '');
  c.linked_audio = document.getElementById('animAudioSelect').value;

  const lay = document.getElementById('animLayers'); lay.innerHTML = '';
  [...c.part_layers, 'weapon', 'projectile', 'aoe', 'feet'].forEach(k => {{
    if (!(k in layerVis)) layerVis[k] = true;
    const lbl = document.createElement('label');
    lbl.style.cssText = 'background:#1b2332;padding:3px 8px;border-radius:5px;border:1px solid #2a3446;font-size:11.5px';
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = layerVis[k];
    cb.onchange = () => {{ layerVis[k] = cb.checked; drawAnim(); }};
    lbl.append(cb, ' ' + k); lay.appendChild(lbl);
  }});
  const iss = document.getElementById('animIssues'); iss.innerHTML = '';
  const allIss = [...c.report.tier1_failures, ...c.report.tier2_advisories];
  if (!allIss.length) iss.innerHTML = '<div style="color:var(--ok);padding:6px">All Tier-1 &amp; Tier-2 motion checks clean.</div>';
  allIss.forEach(it => {{
    const d = document.createElement('div'); d.className = 'part-item';
    d.textContent = `[${{it.code}}] ${{it.frame != null ? 'f'+it.frame+': ' : ''}}${{it.message}}`;
    if (it.frame != null) d.onclick = () => setAnimFrame(it.frame);
    iss.appendChild(d);
  }});
  drawAnim();
}}
function linkAnimAudio(aid) {{ if (STUDIO.clips[curClipIdx]) STUDIO.clips[curClipIdx].linked_audio = aid; }}
function tuneClip(field, val) {{
  const c = STUDIO.clips[curClipIdx]; if (!c) return;
  const rec = (PATCH.clips[c.file] = PATCH.clips[c.file] || {{}});
  rec[field] = val;
  if (field === 'fps') {{ c.report.fps = val; document.getElementById('vFps').textContent = val; }}
  if (field === 'release') {{
    if ('active_start' in c.events && !('release' in c.events)) c.events.active_start = val; else c.events.release = val;
    document.getElementById('vRel').textContent = val;
  }}
  if (field === 'contact') {{
    if ('active_end' in c.events && !('contact' in c.events)) c.events.active_end = val; else c.events.contact = val;
    document.getElementById('vHit').textContent = val;
  }}
  if (field === 'sfx_frame') {{ c.sfx_frame = val; document.getElementById('vSfx').textContent = val; }}
  if (field === 'hitbox_scale') {{ c._hboxScale = val; document.getElementById('vHbox').textContent = val.toFixed(2) + 'x'; }}
  updatePatchUI(); drawAnim();
}}
function setAnimFrame(f) {{
  const c = STUDIO.clips[curClipIdx];
  if (!c || !c.frames || !c.frames.length) return;
  animFrame = Math.max(0, Math.min(c.frames.length - 1, f));
  drawAnim();
}}
function stepAnim(d) {{ if (STUDIO.clips[curClipIdx]) setAnimFrame(animFrame + d); }}
function toggleAnimPlay() {{
  if (!STUDIO.clips[curClipIdx]) return;
  animPlaying = !animPlaying;
  document.getElementById('animPlayBtn').textContent = animPlaying ? 'Pause' : 'Play + Synced SFX';
  animLastTs = performance.now();
}}
function drawAnim() {{
  const c = STUDIO.clips[curClipIdx];
  if (!c || !c.frames || !c.frames.length) {{ drawEmptyBanner('animCanvas', 'No action trace JSON loaded.'); return; }}
  const cv = document.getElementById('animCanvas'), ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  let xs = [], ys = [c.ground];
  c.frames.forEach(f => {{
    [f.source, f.object, f.tip, f.target, f.com, f.projectile && f.projectile.pos, f.aoe && f.aoe.center].forEach(p => {{ if (p) {{ xs.push(p[0]); ys.push(p[1]); }} }});
    Object.values(f.parts || {{}}).forEach(cap => {{ if (cap[0]) {{ xs.push(cap[0][0]); ys.push(cap[0][1]); }} if (cap[1]) {{ xs.push(cap[1][0]); ys.push(cap[1][1]); }} }});
  }});
  if (!xs.length) {{ xs = [-1, 1]; ys.push(1.5); }}
  const minX = Math.min(...xs) - 0.7, maxX = Math.max(...xs) + 0.7, minY = Math.min(...ys) - 0.3, maxY = Math.max(...ys) + 0.6;
  const sc = Math.min((cv.width - 70) / Math.max(0.5, maxX - minX), (cv.height - 70) / Math.max(0.5, maxY - minY));
  const toS = p => [35 + (p[0] - minX) * sc, cv.height - 35 - (p[1] - minY) * sc];

  const [gx0, gy0] = toS([minX, c.ground]), [gx1] = toS([maxX, c.ground]);
  ctx.strokeStyle = '#2a3446'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(gx0, gy0); ctx.lineTo(gx1, gy0); ctx.stroke();

  function drawPose(idx, alpha, ghost) {{
    if (idx < 0 || idx >= c.frames.length) return;
    const f = c.frames[idx];
    ctx.save(); ctx.globalAlpha = alpha;
    if (layerVis.aoe && f.aoe && f.aoe.center && f.aoe.visual_radius > 0) {{
      const [ax, ay] = toS(f.aoe.center);
      ctx.strokeStyle = ghost || '#38bdf8'; ctx.setLineDash([5,4]); ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(ax, ay, f.aoe.visual_radius * sc, 0, Math.PI*2); ctx.stroke(); ctx.setLineDash([]);
      if (f.aoe.active && f.aoe.hitbox_radius > 0) {{
        ctx.strokeStyle = ghost || '#f43f5e';
        ctx.beginPath(); ctx.arc(ax, ay, f.aoe.hitbox_radius * (c._hboxScale || 1.0) * sc, 0, Math.PI*2); ctx.stroke();
      }}
    }}
    Object.entries(f.parts || {{}}).forEach(([pname, cap]) => {{
      if (layerVis[pname] === false || !cap[0] || !cap[1]) return;
      const [x0, y0] = toS(cap[0]), [x1, y1] = toS(cap[1]);
      ctx.strokeStyle = ghost || (pname.includes('bell') ? '#f59e0b' : '#60a5fa');
      ctx.lineWidth = Math.max(4, cap[2] * sc * 1.6); ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    }});
    if (layerVis.weapon && f.object && f.tip) {{
      const [x0, y0] = toS(f.object), [x1, y1] = toS(f.tip);
      ctx.strokeStyle = ghost || '#fbbf24'; ctx.lineWidth = 5; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
    }}
    if (layerVis.projectile && f.projectile && f.projectile.pos) {{
      const [px, py] = toS(f.projectile.pos);
      ctx.fillStyle = ghost || '#fb923c';
      ctx.beginPath(); ctx.arc(px, py, Math.max(6, f.projectile.radius * sc * (c._hboxScale || 1.0)), 0, Math.PI*2); ctx.fill();
    }}
    ctx.restore();
  }}

  if (document.getElementById('animOnion').checked) {{
    drawPose(animFrame - 2, 0.16, '#64748b');
    drawPose(animFrame - 1, 0.30, '#94a3b8');
    drawPose(animFrame + 1, 0.18, '#38bdf8');
  }}
  const f = c.frames[animFrame];
  if (f.target) {{
    const [tx, ty] = toS(f.target);
    ctx.strokeStyle = '#ef444499'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(tx, ty, Math.max(6, c.target_radius * (c._hboxScale || 1.0) * sc), 0, Math.PI*2); ctx.stroke();
  }}
  drawPose(animFrame, 1.0, null);
  if (layerVis.feet) {{
    Object.values(f.feet || {{}}).forEach(ft => {{
      if (!ft.at) return;
      const [fx, fy] = toS(ft.at);
      ctx.fillStyle = ft.planted ? '#22c55e' : '#eab308';
      ctx.fillRect(fx - 4, fy - 4, 8, 8);
    }});
  }}
  if (document.getElementById('animThumbBg').checked && c.thumbs) {{
    const keys = Object.keys(c.thumbs).map(Number).filter(n => !isNaN(n)).sort((a,b)=>a-b);
    if (keys.length) {{
      const nearest = keys.reduce((prev, curr) => Math.abs(curr - animFrame) < Math.abs(prev - animFrame) ? curr : prev);
      const uri = c.thumbs[String(nearest)];
      if (!thumbCache[uri]) {{ const im = new Image(); im.onload = drawAnim; im.src = uri; thumbCache[uri] = im; }}
      if (thumbCache[uri].complete) {{
        ctx.imageSmoothingEnabled = false;
        ctx.strokeStyle = '#38bdf8'; ctx.strokeRect(cv.width - 172, 12, 160, 120);
        ctx.drawImage(thumbCache[uri], cv.width - 172, 12, 160, 120);
        ctx.fillStyle = '#94a3b8'; ctx.fillText('Nearest Render f' + nearest, cv.width - 168, 145);
      }}
    }}
  }}
  ctx.fillStyle = '#e6edf3'; ctx.font = '12px sans-serif';
  const tags = [];
  if (animFrame === (c.events.release ?? c.events.active_start)) tags.push('RELEASE/ACTIVE');
  if (animFrame === (c.events.contact ?? c.events.active_end)) tags.push('CONTACT/END');
  if (animFrame === c.sfx_frame) tags.push('SFX_TRIGGER');
  const spdArr = (c.report.telemetry && c.report.telemetry.tip_speeds_mps) || [];
  const spdVal = Number(spdArr[animFrame] ?? 0);
  ctx.fillText(`Frame ${{animFrame}}/${{c.frames.length-1}}  Speed=${{spdVal.toFixed(2)}}m/s  ${{tags.join(' · ')}}`, 14, 22);
  document.getElementById('animScrub').value = animFrame;
  document.getElementById('animFrameLbl').textContent = `Frame ${{animFrame}} / ${{c.frames.length - 1}}`;
}}

// ---------------- Room 2: 3D Model & Sub-Part Orbit Studio ----------------
let curModelIdx = 0, selPartName = '', orbitYaw = -0.65, orbitPitch = 0.22, orbitZoom = 1.0, dragging = false, lastMX = 0, lastMY = 0;
const partHidden = {{}};

function initModelRoom() {{
  const sel = document.getElementById('modelSelect');
  STUDIO.models.forEach((m, i) => sel.add(new Option(`${{m.file}} (${{m.metrics.total_triangles}} tris, ${{m.parts.length}} parts)`, i)));
  const cv = document.getElementById('modelCanvas');
  cv.onmousedown = e => {{ dragging = true; lastMX = e.clientX; lastMY = e.clientY; }};
  window.addEventListener('mouseup', () => dragging = false);
  window.addEventListener('mousemove', e => {{
    if (!dragging) return;
    orbitYaw += (e.clientX - lastMX) * 0.012;
    orbitPitch = Math.max(-1.35, Math.min(1.35, orbitPitch + (e.clientY - lastMY) * 0.012));
    lastMX = e.clientX; lastMY = e.clientY; drawModel();
  }});
  cv.onwheel = e => {{ e.preventDefault(); orbitZoom = Math.max(0.35, Math.min(3.5, orbitZoom * (e.deltaY < 0 ? 1.1 : 0.9))); drawModel(); }};
  if (STUDIO.models.length) selectModel(0);
  else drawEmptyBanner('modelCanvas', 'No 3D .glb model loaded in this session (--glb).');
}}
function resetOrbit() {{ orbitYaw = -0.65; orbitPitch = 0.22; orbitZoom = 1.0; drawModel(); }}
function selectModel(i) {{
  curModelIdx = Number(i);
  const m = STUDIO.models[curModelIdx]; if (!m) return;
  document.getElementById('partCountLbl').textContent = m.parts.length;
  selPartName = m.parts[0] ? m.parts[0].name : '';
  renderPartList(); loadPartSliders(); drawModel();
}}
function renderPartList() {{
  const m = STUDIO.models[curModelIdx]; if (!m) return;
  const el = document.getElementById('partList'); el.innerHTML = '';
  m.parts.forEach(p => {{
    const row = document.createElement('div');
    row.className = 'part-item' + (p.name === selPartName ? ' sel' : '');
    const key = m.file + ':' + p.name;
    const cb = document.createElement('input'); cb.type = 'checkbox'; cb.checked = !partHidden[key];
    cb.onclick = e => {{ e.stopPropagation(); partHidden[key] = !cb.checked; drawModel(); }};
    const lbl = document.createElement('span');
    lbl.innerHTML = `<span class="swatch" style="width:11px;height:11px;background:${{p.color}};margin-right:6px"></span>${{p.name}} <small style="color:var(--muted)">(${{p.tris}}t · ${{p.has_uv ? 'UV' : 'no-UV'}})</small>`;
    row.onclick = () => {{ selPartName = p.name; renderPartList(); loadPartSliders(); drawModel(); }};
    const left = document.createElement('div'); left.style.display = 'flex'; left.style.alignItems = 'center'; left.style.gap = '6px';
    left.append(cb, lbl); row.appendChild(left); el.appendChild(row);
  }});
}}
function soloSelectedPart() {{
  const m = STUDIO.models[curModelIdx]; if (!m || !selPartName) return;
  m.parts.forEach(p => partHidden[m.file + ':' + p.name] = (p.name !== selPartName));
  renderPartList(); drawModel();
}}
function showAllParts() {{
  const m = STUDIO.models[curModelIdx]; if (!m) return;
  m.parts.forEach(p => partHidden[m.file + ':' + p.name] = false);
  renderPartList(); drawModel();
}}
function loadPartSliders() {{
  const m = STUDIO.models[curModelIdx]; if (!m || !selPartName) return;
  document.getElementById('selPartTitle').textContent = 'Fine-Tune Sub-Part: ' + selPartName;
  const cfg = ((PATCH.models[m.file] || {{}})[selPartName]) || {{}};
  document.getElementById('slPScale').value = cfg.scale || 1.0; document.getElementById('vPScale').textContent = (cfg.scale || 1.0).toFixed(2) + 'x';
  document.getElementById('slPDx').value = cfg.dx || 0; document.getElementById('vPDx').textContent = (cfg.dx || 0).toFixed(2);
  document.getElementById('slPDy').value = cfg.dy || 0; document.getElementById('vPDy').textContent = (cfg.dy || 0).toFixed(2);
  document.getElementById('slPDz').value = cfg.dz || 0; document.getElementById('vPDz').textContent = (cfg.dz || 0).toFixed(2);
  document.getElementById('partNote').value = cfg.note || '';
}}
function tunePart() {{
  const m = STUDIO.models[curModelIdx]; if (!m || !selPartName) return;
  const sc = Number(document.getElementById('slPScale').value);
  const dx = Number(document.getElementById('slPDx').value);
  const dy = Number(document.getElementById('slPDy').value);
  const dz = Number(document.getElementById('slPDz').value);
  const note = document.getElementById('partNote').value.trim();
  document.getElementById('vPScale').textContent = sc.toFixed(2) + 'x';
  document.getElementById('vPDx').textContent = dx.toFixed(2);
  document.getElementById('vPDy').textContent = dy.toFixed(2);
  document.getElementById('vPDz').textContent = dz.toFixed(2);
  PATCH.models[m.file] = PATCH.models[m.file] || {{}};
  PATCH.models[m.file][selPartName] = {{ scale: sc, dx, dy, dz, ...(note ? {{note}} : {{}}) }};
  updatePatchUI(); drawModel();
}}
function hexToRgb(h) {{ const n = parseInt(h.slice(1), 16); return [(n>>16)&255, (n>>8)&255, n&255]; }}
function drawModel() {{
  const m = STUDIO.models[curModelIdx];
  if (!m || !m.parts.length) {{ drawEmptyBanner('modelCanvas', 'No 3D .glb model loaded.'); return; }}
  const cv = document.getElementById('modelCanvas'), ctx = cv.getContext('2d');
  const mode = document.getElementById('modelMode').value;
  ctx.fillStyle = mode === 'silhouette' ? '#e2e8f0' : '#090d14';
  ctx.fillRect(0, 0, cv.width, cv.height);

  let minX=1e9, minY=1e9, minZ=1e9, maxX=-1e9, maxY=-1e9, maxZ=-1e9;
  m.parts.forEach(p => p.v.forEach(v => {{
    if (v[0]<minX) minX=v[0]; if (v[0]>maxX) maxX=v[0];
    if (v[1]<minY) minY=v[1]; if (v[1]>maxY) maxY=v[1];
    if (v[2]<minZ) minZ=v[2]; if (v[2]>maxZ) maxZ=v[2];
  }}));
  const cx = (minX+maxX)/2, cy = (minY+maxY)/2, cz = (minZ+maxZ)/2;
  const span = Math.max(0.4, maxX-minX, maxY-minY, maxZ-minZ);
  const scalePx = (Math.min(cv.width, cv.height) * 0.72 / span) * orbitZoom;
  const cyaw = Math.cos(orbitYaw), syaw = Math.sin(orbitYaw), cp = Math.cos(orbitPitch), sp = Math.sin(orbitPitch);

  // Transform into uniform meter-scale right-handed view space (+X right, +Y up, +Z toward viewer) BEFORE pixel projection
  function toView(vx, vy, vz) {{
    const x0 = vx - cx, y0 = vy - cy, z0 = vz - cz;
    const x1 = x0 * cyaw + z0 * syaw;
    const z1 = -x0 * syaw + z0 * cyaw;
    const y2 = y0 * cp - z1 * sp;
    const z2 = y0 * sp + z1 * cp;
    return [x1, y2, z2];
  }}

  const tris = [];
  m.parts.forEach(p => {{
    if (partHidden[m.file + ':' + p.name]) return;
    const cfg = ((PATCH.models[m.file] || {{}})[p.name]) || {{}};
    const psc = cfg.scale || 1.0, pdx = cfg.dx || 0, pdy_up = cfg.dz || 0, pdz_depth = cfg.dy || 0;
    let pcx=0, pcy=0, pcz=0;
    p.v.forEach(v => {{ pcx+=v[0]; pcy+=v[1]; pcz+=v[2]; }});
    pcx /= p.v.length; pcy /= p.v.length; pcz /= p.v.length;

    const vv = p.v.map(v => toView(pcx + (v[0]-pcx)*psc + pdx, pcy + (v[1]-pcy)*psc + pdy_up, pcz + (v[2]-pcz)*psc + pdz_depth));
    const tv = vv.map(v => [cv.width/2 + v[0]*scalePx, cv.height/2 - v[1]*scalePx, v[2]]);
    const baseRgb = hexToRgb(p.color);
    const isSel = p.name === selPartName;
    p.f.forEach(f => {{
      const va = vv[f[0]], vb = vv[f[1]], vc = vv[f[2]];
      if (!va || !vb || !vc) return;
      const ux = vb[0]-va[0], uy = vb[1]-va[1], uz = vb[2]-va[2];
      const wx = vc[0]-va[0], wy = vc[1]-va[1], wz = vc[2]-va[2];
      let nx = uy*wz - uz*wy, ny = uz*wx - ux*wz, nz = ux*wy - uy*wx;
      const nl = Math.hypot(nx, ny, nz) || 1;
      nx/=nl; ny/=nl; nz/=nl;
      if (nz < 0) {{ nx = -nx; ny = -ny; nz = -nz; }}
      const a = tv[f[0]], b = tv[f[1]], c = tv[f[2]];
      tris.push({{ a, b, c, z: (va[2]+vb[2]+vc[2])/3, nx, ny, nz, rgb: baseRgb, isSel }});
    }});
  }});

  tris.sort((p, q) => p.z - q.z);
  tris.forEach(t => {{
    ctx.beginPath(); ctx.moveTo(t.a[0], t.a[1]); ctx.lineTo(t.b[0], t.b[1]); ctx.lineTo(t.c[0], t.c[1]); ctx.closePath();
    if (mode === 'silhouette') {{
      ctx.fillStyle = '#0f131a'; ctx.fill();
    }} else if (mode === 'normal') {{
      const r = Math.round((t.nx*0.5+0.5)*255), g = Math.round((t.ny*0.5+0.5)*255), b = Math.round((t.nz*0.5+0.5)*255);
      ctx.fillStyle = `rgb(${{r}},${{g}},${{b}})`; ctx.fill();
    }} else {{
      // Upper-left warm key light (-X, +Y, +Z in right-handed view space)
      const lit = Math.max(0.22, Math.min(1.22, 0.34 + 0.78 * Math.max(0, -0.52*t.nx + 0.56*t.ny + 0.64*t.nz)));
      const boost = t.isSel ? 24 : 0;
      const r = Math.min(255, Math.round(t.rgb[0]*lit + boost)), g = Math.min(255, Math.round(t.rgb[1]*lit + boost)), b = Math.min(255, Math.round(t.rgb[2]*lit + boost));
      ctx.fillStyle = `rgb(${{r}},${{g}},${{b}})`; ctx.fill();
      if (mode === 'wire' || t.isSel) {{
        ctx.strokeStyle = t.isSel ? '#38bdf888' : '#ffffff22'; ctx.lineWidth = t.isSel ? 1.1 : 0.6; ctx.stroke();
      }}
    }}
  }});
}}

// ---------------- Room 3: Sound & Sync Studio ----------------
let curAudioIdx = 0;
function initAudioRoom() {{
  const sel = document.getElementById('audioSelect');
  STUDIO.audio.forEach((a, i) => sel.add(new Option(`${{a.file}} (${{a.metrics.lufs}} LUFS, ${{a.metrics.duration_ms}}ms)`, i)));
  if (STUDIO.audio.length) selectAudio(0);
  else drawEmptyBanner('audioCanvas', 'No .wav audio asset loaded in this session (--audio).');
}}
function selectAudio(i) {{
  curAudioIdx = Number(i);
  const a = STUDIO.audio[curAudioIdx]; if (!a) return;
  const cfg = PATCH.audio[a.file] || {{}};
  document.getElementById('slAGain').value = cfg.gain_db || 0;
  document.getElementById('slATrimS').value = cfg.trim_start_ms || 0;
  document.getElementById('slATrimE').value = cfg.trim_end_ms || 0;
  document.getElementById('slAPitch').value = cfg.pitch_st || 0;
  document.getElementById('slAHigh').value = cfg.high_shelf_db || 0;
  renderAudioUI();
}}
function tuneAudio() {{
  const a = STUDIO.audio[curAudioIdx]; if (!a) return;
  PATCH.audio[a.file] = {{
    gain_db: Number(document.getElementById('slAGain').value),
    trim_start_ms: Number(document.getElementById('slATrimS').value),
    trim_end_ms: Number(document.getElementById('slATrimE').value),
    pitch_st: Number(document.getElementById('slAPitch').value),
    high_shelf_db: Number(document.getElementById('slAHigh').value),
  }};
  updatePatchUI(); renderAudioUI();
}}
function playTunedAudio() {{ const a = STUDIO.audio[curAudioIdx]; if (a) triggerWebAudio(a.id); }}
function renderAudioUI() {{
  const a = STUDIO.audio[curAudioIdx]; if (!a) return;
  const cfg = PATCH.audio[a.file] || {{}};
  document.getElementById('vAGain').textContent = (cfg.gain_db || 0).toFixed(1) + ' dB';
  document.getElementById('vATrimS').textContent = (cfg.trim_start_ms || 0) + ' ms';
  document.getElementById('vATrimE').textContent = (cfg.trim_end_ms || 0) + ' ms';
  document.getElementById('vAPitch').textContent = (cfg.pitch_st || 0).toFixed(1) + ' st';
  document.getElementById('vAHigh').textContent = (cfg.high_shelf_db || 0).toFixed(1) + ' dB';
  const m = a.metrics;
  document.getElementById('audioMetrics').textContent =
    `${{m.sample_rate}} Hz · ${{m.duration_ms}} ms · Est. LUFS=${{(m.lufs + (cfg.gain_db||0)).toFixed(1)}} · Onset=${{m.onset_ms}} ms · Peak=${{m.peak_ms}} ms · Low/Mid/High=${{m.spectrum_low_mid_high_pct.join('% / ')}}%`;

  const iss = document.getElementById('audioIssues'); iss.innerHTML = '';
  if (!a.issues.length) iss.innerHTML = '<div style="color:var(--ok);padding:6px">Audio headroom, onset, and tail clean.</div>';
  a.issues.forEach(it => {{
    const d = document.createElement('div'); d.className = 'part-item';
    d.textContent = `[${{it.code}}] ${{it.message}} -> ${{it.fix_recipe}}`;
    iss.appendChild(d);
  }});

  const cv = document.getElementById('audioCanvas'), ctx = cv.getContext('2d');
  ctx.clearRect(0, 0, cv.width, cv.height);
  const gainLin = Math.pow(10, (cfg.gain_db || 0) / 20);
  const n = a.peaks.length, w = cv.width - 40, mid = cv.height / 2;
  a.peaks.forEach((pk, idx) => {{
    const x = 20 + (idx / Math.max(1, n)) * w;
    const h = Math.min(mid - 14, pk * gainLin * (mid - 16));
    ctx.strokeStyle = (pk * gainLin > 0.98) ? '#ef4444' : '#38bdf8';
    ctx.lineWidth = Math.max(2, w / n - 1);
    ctx.beginPath(); ctx.moveTo(x, mid - h); ctx.lineTo(x, mid + h); ctx.stroke();
  }});
  const tsX = 20 + Math.min(1, (cfg.trim_start_ms || 0) / Math.max(1, m.duration_ms)) * w;
  const teX = 20 + Math.max(0, 1 - (cfg.trim_end_ms || 0) / Math.max(1, m.duration_ms)) * w;
  ctx.fillStyle = '#ef444433'; ctx.fillRect(20, 10, tsX - 20, cv.height - 20); ctx.fillRect(teX, 10, 20 + w - teX, cv.height - 20);
}}

// ---------------- Room 4: Sprite, Silhouette & Palette Loupe ----------------
let curSpriteIdx = 0, spritePanX = 0, spritePanY = 0, spriteDragging = false, spLastX = 0, spLastY = 0, spriteMoved = false;
let lastOffCanvas = null, lastDrawOrigin = [0, 0, 1];
const spriteImgs = {{}};
function resetSpritePan() {{ spritePanX = 0; spritePanY = 0; }}
function nearestSwatch(rgb) {{
  if (!STUDIO.palette || !STUDIO.palette.length) return null;
  let best = STUDIO.palette[0], bestD = 1e9;
  STUDIO.palette.forEach(hx => {{
    const t = hexToRgb(hx);
    const d = Math.hypot(rgb[0]-t[0], rgb[1]-t[1], rgb[2]-t[2]);
    if (d < bestD) {{ bestD = d; best = hx; }}
  }});
  return {{ hex: best, dist: Math.round(bestD) }};
}}
function initSpriteRoom() {{
  const sel = document.getElementById('spriteSelect');
  STUDIO.sprites.forEach((s, i) => sel.add(new Option(`${{s.file}} (${{s.metrics.width}}x${{s.metrics.height}})`, i)));
  const pb = document.getElementById('paletteBar');
  STUDIO.palette.forEach(hx => {{
    const sw = document.createElement('span'); sw.className = 'swatch'; sw.style.background = hx; sw.title = hx;
    sw.onclick = () => document.getElementById('eyedropReadout').innerHTML = `Official STYLE_GUIDE swatch: <b>${{hx}}</b>`;
    pb.appendChild(sw);
  }});
  const cv = document.getElementById('spriteCanvas');
  cv.onmousedown = e => {{ spriteDragging = true; spriteMoved = false; spLastX = e.clientX; spLastY = e.clientY; }};
  window.addEventListener('mouseup', () => spriteDragging = false);
  cv.onmousemove = e => {{
    if (!spriteDragging) return;
    const dx = e.clientX - spLastX, dy = e.clientY - spLastY;
    if (Math.hypot(dx, dy) > 2) spriteMoved = true;
    spritePanX += dx; spritePanY += dy; spLastX = e.clientX; spLastY = e.clientY;
    drawSprite();
  }};
  cv.onclick = e => {{
    if (spriteMoved || !lastOffCanvas) return;
    const r = cv.getBoundingClientRect();
    const cx = (e.clientX - r.left) * (cv.width / r.width);
    const cy = (e.clientY - r.top) * (cv.height / r.height);
    const [ox, oy, zoom] = lastDrawOrigin;
    const ix = Math.floor((cx - ox) / zoom), iy = Math.floor((cy - oy) / zoom);
    if (ix < 0 || iy < 0 || ix >= lastOffCanvas.width || iy >= lastOffCanvas.height) {{
      document.getElementById('eyedropReadout').innerHTML = 'Clicked outside sprite bounds (drag to pan zoomed sprite).';
      return;
    }}
    const px = lastOffCanvas.getContext('2d').getImageData(ix, iy, 1, 1).data;
    const hx = '#' + [px[0],px[1],px[2]].map(v => v.toString(16).padStart(2,'0')).join('').toUpperCase();
    const near = nearestSwatch(px);
    const nearHtml = near ? ` · Nearest Swatch: <span class="swatch" style="width:13px;height:13px;background:${{near.hex}};vertical-align:middle"></span> <b>${{near.hex}}</b> (&Delta;RGB=${{near.dist}})` : '';
    document.getElementById('eyedropReadout').innerHTML =
      `Texel (${{ix}}, ${{iy}}): <span class="swatch" style="width:14px;height:14px;background:${{hx}};vertical-align:middle"></span> <b>${{hx}}</b> · Alpha=${{px[3]}}${{nearHtml}}`;
  }};
  if (STUDIO.sprites.length) selectSprite(0);
  else drawEmptyBanner('spriteCanvas', 'No sprite or render PNG loaded in this session (--sprite).');
}}
function selectSprite(i) {{
  curSpriteIdx = Number(i); resetSpritePan();
  const s = STUDIO.sprites[curSpriteIdx]; if (!s) return;
  document.getElementById('spriteNote').value = (PATCH.sprites[s.file] || {{}}).note || '';
  drawSprite();
}}
function tuneSprite() {{
  const s = STUDIO.sprites[curSpriteIdx]; if (!s) return;
  const note = document.getElementById('spriteNote').value.trim();
  if (note) PATCH.sprites[s.file] = {{ note }}; else delete PATCH.sprites[s.file];
  updatePatchUI();
}}
function drawSprite() {{
  const s = STUDIO.sprites[curSpriteIdx];
  if (!s) {{ drawEmptyBanner('spriteCanvas', 'No sprite PNG loaded.'); return; }}
  const cv = document.getElementById('spriteCanvas'), ctx = cv.getContext('2d');
  if (!spriteImgs[s.id]) {{
    const im = new Image(); im.onload = drawSprite; im.src = s.data_uri; spriteImgs[s.id] = im; return;
  }}
  const im = spriteImgs[s.id]; if (!im.complete) return;
  const mode = document.getElementById('spriteMode').value;
  const zoom = Math.max(1, Math.round(Number(document.getElementById('spriteZoom').value)));

  const srcOff = document.createElement('canvas'); srcOff.width = im.width; srcOff.height = im.height;
  srcOff.getContext('2d').drawImage(im, 0, 0);
  lastOffCanvas = srcOff;

  const off = document.createElement('canvas'); off.width = im.width; off.height = im.height;
  const octx = off.getContext('2d'); octx.drawImage(im, 0, 0);
  const imgData = octx.getImageData(0, 0, off.width, off.height);
  const d = imgData.data, w = off.width, h = off.height;
  if (mode === 'silhouette') {{
    for (let i = 0; i < d.length; i += 4) {{
      if (d[i+3] >= 32) {{ d[i]=12; d[i+1]=15; d[i+2]=22; d[i+3]=255; }}
    }}
    octx.putImageData(imgData, 0, 0);
  }} else if (mode === 'outline') {{
    const alphaCopy = new Uint8Array(w * h);
    for (let p = 0; p < w * h; p++) alphaCopy[p] = d[p*4+3];
    for (let y = 1; y < h - 1; y++) {{
      for (let x = 1; x < w - 1; x++) {{
        const p = y * w + x;
        if (alphaCopy[p] < 32) continue;
        const edge = alphaCopy[p-1]<32 || alphaCopy[p+1]<32 || alphaCopy[p-w]<32 || alphaCopy[p+w]<32;
        if (edge) {{
          const isBlack = d[p*4]<=13 && d[p*4+1]<=13 && d[p*4+2]<=15;
          d[p*4] = isBlack ? 239 : 56; d[p*4+1] = isBlack ? 68 : 189; d[p*4+2] = isBlack ? 68 : 248;
        }} else {{
          d[p*4] = Math.round(d[p*4]*0.35); d[p*4+1] = Math.round(d[p*4+1]*0.35); d[p*4+2] = Math.round(d[p*4+2]*0.35);
        }}
      }}
    }}
    octx.putImageData(imgData, 0, 0);
  }}

  ctx.fillStyle = mode === 'silhouette' ? '#e2e8f0' : '#131924';
  ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.imageSmoothingEnabled = false;
  const dw = off.width * zoom, dh = off.height * zoom;
  const ox = Math.round((cv.width - dw) / 2 + spritePanX), oy = Math.round((cv.height - dh) / 2 + spritePanY);
  lastDrawOrigin = [ox, oy, zoom];
  ctx.drawImage(off, ox, oy, dw, dh);
  if (zoom >= 4) {{
    ctx.strokeStyle = '#ffffff14'; ctx.lineWidth = 1;
    const xStart = Math.max(ox, 0), xEnd = Math.min(ox + dw, cv.width);
    const yStart = Math.max(oy, 0), yEnd = Math.min(oy + dh, cv.height);
    for (let gx = ox; gx <= xEnd; gx += zoom) {{ if (gx >= xStart) {{ ctx.beginPath(); ctx.moveTo(gx, yStart); ctx.lineTo(gx, yEnd); ctx.stroke(); }} }}
    for (let gy = oy; gy <= yEnd; gy += zoom) {{ if (gy >= yStart) {{ ctx.beginPath(); ctx.moveTo(xStart, gy); ctx.lineTo(xEnd, gy); ctx.stroke(); }} }}
  }}
}}

// Master Animation + Synced WebAudio Loop
function tick(ts) {{
  if (animPlaying && STUDIO.clips[curClipIdx]) {{
    const c = STUDIO.clips[curClipIdx];
    animAcc += ((ts - animLastTs) / 1000) * c.report.fps;
    if (animAcc >= 1) {{
      const steps = Math.floor(animAcc); animAcc -= steps;
      for (let s = 0; s < steps; s++) {{
        animFrame = (animFrame + 1) % c.frames.length;
        if (animFrame === c.sfx_frame && c.linked_audio) triggerWebAudio(c.linked_audio);
      }}
      drawAnim();
    }}
  }}
  animLastTs = ts;
  requestAnimationFrame(tick);
}}

// ---------------- Room 5: Lighting, Shader & VFX Studio ----------------
function initLightingRoom() {{
  const sel = document.getElementById('litModelSelect');
  STUDIO.models.forEach((m, i) => sel.add(new Option(m.file, i)));
  drawLighting();
}}
function tuneLighting() {{
  const az = Number(document.getElementById('slLAz').value);
  const el = Number(document.getElementById('slLEl').value);
  const en = Number(document.getElementById('slLEn').value);
  const fl = Number(document.getElementById('slLFill').value);
  const vf = Number(document.getElementById('slLVfx').value);
  const kc = document.getElementById('colLKey').value.toUpperCase();
  const fc = document.getElementById('colLFill').value.toUpperCase();
  const oc = document.getElementById('colLOut').value.toUpperCase();
  document.getElementById('vLAz').textContent = az + '°';
  document.getElementById('vLEl').textContent = el + '°';
  document.getElementById('vLEn').textContent = en.toFixed(1);
  document.getElementById('vLFill').textContent = fl.toFixed(2);
  document.getElementById('vLVfx').textContent = vf.toFixed(2) + 'm';
  PATCH.lighting = {{ key_az_deg: az, key_el_deg: el, key_energy: en, fill_ratio: fl, vfx_radius_m: vf, key_hex: kc, fill_hex: fc, outline_hex: oc }};
  updatePatchUI(); drawLighting();
}}
function drawLighting() {{
  const cv = document.getElementById('litCanvas'), ctx = cv.getContext('2d');
  const oc = document.getElementById('colLOut').value;
  const kc = hexToRgb(document.getElementById('colLKey').value);
  const fc = hexToRgb(document.getElementById('colLFill').value);
  const az = Number(document.getElementById('slLAz').value) * Math.PI / 180;
  const el = Number(document.getElementById('slLEl').value) * Math.PI / 180;
  const en = Number(document.getElementById('slLEn').value) / 3.4;
  const fl = Number(document.getElementById('slLFill').value);
  const vfxR = Number(document.getElementById('slLVfx').value);
  ctx.fillStyle = '#0a0f1a'; ctx.fillRect(0, 0, cv.width, cv.height);

  // Right-handed view light direction (+X right, +Y up, +Z toward viewer; az=-135° -> upper-left front key)
  const lx = Math.cos(az)*Math.cos(el), ly = Math.sin(el), lz = -Math.sin(az)*Math.cos(el);
  const m = STUDIO.models[Number(document.getElementById('litModelSelect').value || 0)];
  if (!m) {{ drawEmptyBanner('litCanvas', 'No 3D .glb model loaded for live relighting.'); return; }}
  let minY=1e9, maxY=-1e9;
  m.parts.forEach(p => p.v.forEach(v => {{ if(v[1]<minY)minY=v[1]; if(v[1]>maxY)maxY=v[1]; }}));
  const cy = (minY+maxY)/2, sc = cv.height * 0.64 / Math.max(0.5, maxY-minY);
  if (vfxR > 0.05) {{
    ctx.strokeStyle = document.getElementById('colLKey').value + 'AA'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.ellipse(cv.width/2, cv.height - 48, vfxR * sc * 0.8, vfxR * sc * 0.24, 0, 0, Math.PI*2); ctx.stroke();
  }}
  const tris = [];
  m.parts.forEach(p => {{
    const base = hexToRgb(p.color);
    const vv = p.v.map(v => [v[0]*0.82 - v[2]*0.55, v[1]-cy, v[2]*0.82 + v[0]*0.55]);
    const tv = vv.map(v => [cv.width/2 + v[0]*sc, cv.height/2 - v[1]*sc, v[2]]);
    p.f.forEach(f => {{
      const va=vv[f[0]], vb=vv[f[1]], vc=vv[f[2]]; if(!va||!vb||!vc) return;
      let nx = (vb[1]-va[1])*(vc[2]-va[2]) - (vb[2]-va[2])*(vc[1]-va[1]);
      let ny = (vb[2]-va[2])*(vc[0]-va[0]) - (vb[0]-va[0])*(vc[2]-va[2]);
      let nz = (vb[0]-va[0])*(vc[1]-va[1]) - (vb[1]-va[1])*(vc[0]-va[0]);
      const nl = Math.hypot(nx,ny,nz)||1; nx/=nl; ny/=nl; nz/=nl;
      if (nz < 0) {{ nx=-nx; ny=-ny; nz=-nz; }}
      const a=tv[f[0]], b=tv[f[1]], c=tv[f[2]];
      tris.push({{a,b,c,z:(va[2]+vb[2]+vc[2])/3,nx,ny,nz,base}});
    }});
  }});
  tris.sort((p,q)=>p.z-q.z);
  ctx.fillStyle = oc;
  tris.forEach(t => {{
    ctx.beginPath(); ctx.moveTo(t.a[0]-2,t.a[1]); ctx.lineTo(t.b[0]+2,t.b[1]); ctx.lineTo(t.c[0],t.c[1]+2); ctx.closePath(); ctx.fill();
  }});
  tris.forEach(t => {{
    const ndl = Math.max(0, t.nx*lx + t.ny*ly + t.nz*lz) * en;
    const r = Math.min(255, Math.round(t.base[0]*(fl*fc[0]/255 + ndl*kc[0]/255)));
    const g = Math.min(255, Math.round(t.base[1]*(fl*fc[1]/255 + ndl*kc[1]/255)));
    const b = Math.min(255, Math.round(t.base[2]*(fl*fc[2]/255 + ndl*kc[2]/255)));
    ctx.fillStyle = `rgb(${{r}},${{g}},${{b}})`;
    ctx.beginPath(); ctx.moveTo(t.a[0],t.a[1]); ctx.lineTo(t.b[0],t.b[1]); ctx.lineTo(t.c[0],t.c[1]); ctx.closePath(); ctx.fill();
  }});
  ctx.fillStyle = document.getElementById('colLKey').value;
  ctx.fillText(`Key Sun Vector: (${{lx.toFixed(2)}}, ${{ly.toFixed(2)}}, ${{lz.toFixed(2)}}) · Outline: ${{oc}}`, 14, 22);
}}

// ---------------- Room 6: Level, Arena & Camera Layout Studio ----------------
let curLvlIdx = 0, selItemIdx = 0, draggingLvl = false;
function initLevelRoom() {{
  const sel = document.getElementById('lvlSelect');
  STUDIO.levels.forEach((l, i) => sel.add(new Option(`${{l.file}} (${{l.items.length}} actors)`, i)));
  const cv = document.getElementById('lvlCanvas');
  cv.onmousedown = e => {{
    const l = STUDIO.levels[curLvlIdx]; if (!l) return;
    const [wx, wy] = screenToLevel(e, cv, l);
    let best = -1, bestD = 1e9;
    l.items.forEach((it, idx) => {{ const d = Math.hypot(it.x - wx, it.y - wy); if (d < bestD) {{ bestD = d; best = idx; }} }});
    if (best >= 0 && bestD < 4.5) {{ selItemIdx = best; draggingLvl = true; syncLevelSliders(); drawLevel(); }}
  }};
  window.addEventListener('mouseup', () => draggingLvl = false);
  cv.onmousemove = e => {{
    if (!draggingLvl) return;
    const l = STUDIO.levels[curLvlIdx]; if (!l) return;
    const [wx, wy] = screenToLevel(e, cv, l);
    const it = l.items[selItemIdx];
    it.x = Math.round(wx * 10) / 10; it.y = Math.round(wy * 10) / 10;
    syncLevelSliders(); recordLevelItemPatch(l, it); drawLevel();
  }};
  if (STUDIO.levels.length) selectLevel(0);
}}
function levelBounds(l) {{
  const xs = l.items.map(i=>i.x).concat([l.camera.pos[0], -10, 10]);
  const ys = l.items.map(i=>i.y).concat([l.camera.pos[1], -10, 10]);
  return [Math.min(...xs)-6, Math.max(...xs)+6, Math.min(...ys)-6, Math.max(...ys)+6];
}}
function screenToLevel(e, cv, l) {{
  const r = cv.getBoundingClientRect();
  const sx = (e.clientX - r.left) * (cv.width / r.width), sy = (e.clientY - r.top) * (cv.height / r.height);
  const [minX, maxX, minY, maxY] = levelBounds(l);
  const sc = Math.min((cv.width-60)/(maxX-minX), (cv.height-60)/(maxY-minY));
  return [minX + (sx - 30)/sc, minY + (cv.height - 30 - sy)/sc];
}}
function selectLevel(i) {{
  curLvlIdx = Number(i); selItemIdx = 0;
  const l = STUDIO.levels[curLvlIdx]; if (!l) return;
  document.getElementById('slCamFov').value = l.camera.fov || 45;
  document.getElementById('vCamFov').textContent = (l.camera.fov || 45) + '°';
  renderLevelList(); syncLevelSliders(); drawLevel();
}}
function renderLevelList() {{
  const l = STUDIO.levels[curLvlIdx]; if (!l) return;
  const el = document.getElementById('lvlList'); el.innerHTML = '';
  l.items.forEach((it, idx) => {{
    const d = document.createElement('div'); d.className = 'part-item' + (idx === selItemIdx ? ' sel' : '');
    d.textContent = `${{it.kind}} [${{it.key}}] · (${{it.x}}, ${{it.y}}, z=${{it.z}})`;
    d.onclick = () => {{ selItemIdx = idx; renderLevelList(); syncLevelSliders(); drawLevel(); }};
    el.appendChild(d);
  }});
}}
function syncLevelSliders() {{
  const l = STUDIO.levels[curLvlIdx]; if (!l || !l.items[selItemIdx]) return;
  const it = l.items[selItemIdx];
  document.getElementById('selLvlActor').textContent = `${{it.kind}} (${{it.key}})`;
  document.getElementById('slLX').value = it.x; document.getElementById('vLX').textContent = it.x.toFixed(1);
  document.getElementById('slLY').value = it.y; document.getElementById('vLY').textContent = it.y.toFixed(1);
  document.getElementById('slLYaw').value = it.yaw; document.getElementById('vLYaw').textContent = Math.round(it.yaw) + '°';
  document.getElementById('slLScl').value = it.scale; document.getElementById('vLScl').textContent = it.scale.toFixed(2) + 'x';
}}
function recordLevelItemPatch(l, it) {{
  PATCH.levels[l.file] = PATCH.levels[l.file] || {{ items: {{}} }};
  PATCH.levels[l.file].items[it.key] = {{ x: it.x, y: it.y, z: it.z, yaw: it.yaw, scale: it.scale }};
  updatePatchUI(); renderLevelList();
}}
function tuneLevelCam() {{
  const l = STUDIO.levels[curLvlIdx]; if (!l) return;
  const fov = Number(document.getElementById('slCamFov').value);
  l.camera.fov = fov; document.getElementById('vCamFov').textContent = fov + '°';
  PATCH.levels[l.file] = PATCH.levels[l.file] || {{ items: {{}} }};
  PATCH.levels[l.file].camera_fov = fov;
  updatePatchUI(); drawLevel();
}}
function tuneLevelItem() {{
  const l = STUDIO.levels[curLvlIdx]; if (!l || !l.items[selItemIdx]) return;
  const it = l.items[selItemIdx];
  it.x = Number(document.getElementById('slLX').value);
  it.y = Number(document.getElementById('slLY').value);
  it.yaw = Number(document.getElementById('slLYaw').value);
  it.scale = Number(document.getElementById('slLScl').value);
  syncLevelSliders(); recordLevelItemPatch(l, it); drawLevel();
}}
function drawLevel() {{
  const l = STUDIO.levels[curLvlIdx]; if (!l) return;
  const cv = document.getElementById('lvlCanvas'), ctx = cv.getContext('2d');
  ctx.fillStyle = '#080c13'; ctx.fillRect(0, 0, cv.width, cv.height);
  const [minX, maxX, minY, maxY] = levelBounds(l);
  const sc = Math.min((cv.width-60)/(maxX-minX), (cv.height-60)/(maxY-minY));
  const toS = (x, y) => [30 + (x - minX)*sc, cv.height - 30 - (y - minY)*sc];

  ctx.strokeStyle = '#172030'; ctx.lineWidth = 1;
  for (let gx = Math.ceil(minX/4)*4; gx <= maxX; gx += 4) {{ const [sx] = toS(gx, 0); ctx.beginPath(); ctx.moveTo(sx, 10); ctx.lineTo(sx, cv.height-10); ctx.stroke(); }}
  for (let gy = Math.ceil(minY/4)*4; gy <= maxY; gy += 4) {{ const [,sy] = toS(0, gy); ctx.beginPath(); ctx.moveTo(10, sy); ctx.lineTo(cv.width-10, sy); ctx.stroke(); }}

  if (l.camera && l.camera.pos) {{
    const [cx, cy] = toS(l.camera.pos[0], l.camera.pos[1]);
    const [tx, ty] = toS((l.camera.target||[0,0])[0], (l.camera.target||[0,0])[1]);
    const ang = Math.atan2(ty - cy, tx - cx), half = ((l.camera.fov || 45) * Math.PI / 360);
    ctx.fillStyle = '#38bdf816'; ctx.strokeStyle = '#38bdf866';
    ctx.beginPath(); ctx.moveTo(cx, cy);
    ctx.lineTo(cx + Math.cos(ang - half)*260, cy + Math.sin(ang - half)*260);
    ctx.lineTo(cx + Math.cos(ang + half)*260, cy + Math.sin(ang + half)*260);
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }}

  l.items.forEach((it, idx) => {{
    const [sx, sy] = toS(it.x, it.y);
    const isSpawn = it.key.startsWith('spawn:');
    const col = it.kind === 'HERO' ? '#22c55e' : (it.kind === 'BOSS' ? '#f43f5e' : (it.kind.includes('Lamp') || it.kind.includes('Candle') ? '#fbbf24' : '#60a5fa'));
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.arc(sx, sy, idx === selItemIdx ? 7 : (isSpawn ? 6 : 4), 0, Math.PI*2); ctx.fill();
    if (idx === selItemIdx || isSpawn) {{
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = '#e6edf3'; ctx.font = '11px sans-serif'; ctx.fillText(it.kind, sx + 8, sy + 4);
    }}
  }});
}}

initAnimRoom(); initModelRoom(); initAudioRoom(); initSpriteRoom(); initLightingRoom(); initLevelRoom(); updatePatchUI();
if (STUDIO.initial_room && document.getElementById('tab-' + STUDIO.initial_room)) {{
  showRoom(STUDIO.initial_room, document.getElementById('tab-' + STUDIO.initial_room));
}}
requestAnimationFrame(tick);
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding='utf-8')
    return out_html


def auto_collect_project_assets(
    project_dir: Path,
    query: str = '',
) -> tuple[list[Path], list[tuple[Path, Path | None, str | None]], list[Path], list[Path], list[Path]]:
    loc = ai.locate_assets(project_dir, query=query, kind='all', limit=120)
    glbs: list[Path] = []
    clips: list[tuple[Path, Path | None, str | None]] = []
    wavs: list[Path] = []
    sprites: list[Path] = []
    levels: list[Path] = []

    for m in loc['matches']:
        p = project_dir / m['path']
        ext = p.suffix.lower()
        if ext == '.glb' and len(glbs) < 6:
            glbs.append(p)
        elif ext == '.wav' and len(wavs) < 8:
            wavs.append(p)
        elif ext == '.png' and ('hero' in p.stem.lower() or 'f0' in p.stem.lower() or 'f1' in p.stem.lower()) and len(sprites) < 8:
            sprites.append(p)
        elif ext == '.json':
            low = p.stem.lower()
            if any(t in low for t in ('arena', 'level', 'stage')) and len(levels) < 4:
                levels.append(p)
            elif any(t in low for t in ('trace', 'chain')) and len(clips) < 6:
                try:
                    data = json.loads(p.read_text(encoding='utf-8'))
                    if isinstance(data, dict) and isinstance(data.get('frames'), list) and 'fps' in data:
                        fdir = p.parent / 'frames_hd2d' if (p.parent / 'frames_hd2d').is_dir() else None
                        clips.append((p, fdir, None))
                except Exception:
                    pass
    return glbs, clips, wavs, sprites, levels


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-dir', default='.', help='Attached game root directory')
    p.add_argument('--studio', choices=STUDIO_ROOMS, default='all', help='Open all 6 studios or focus on a specific discipline room')
    p.add_argument('--out', help='Output HTML path for the Multi-Room Studio workbench')
    p.add_argument('--query', default='', help='Optional filter query when auto-collecting project assets')
    p.add_argument('--glb', nargs='*', default=[], help='Explicit .glb model(s) to load in Room 2 & Room 5')
    p.add_argument('--clip', nargs='*', default=[], help='Explicit .json action trace(s) to load in Room 1')
    p.add_argument('--audio', nargs='*', default=[], help='Explicit .wav sound(s) to load in Room 3')
    p.add_argument('--sprite', nargs='*', default=[], help='Explicit .png sprite(s) to load in Room 4')
    p.add_argument('--level', nargs='*', default=[], help='Explicit .json level/arena layout(s) to load in Room 6')
    p.add_argument('--apply-patch', help='Apply an exported studio_patch.json deterministically in 0 tokens')
    p.add_argument('--title', help='Custom Studio header title')
    p.add_argument('--compact', action='store_true')
    p.add_argument('--json', action='store_true')
    args = p.parse_args(argv)

    proj = Path(args.project_dir).resolve()
    if args.apply_patch:
        res = apply_studio_patch(Path(args.apply_patch), proj)
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0

    if any((args.glb, args.clip, args.audio, args.sprite, args.level)):
        glbs = [Path(x) for x in args.glb]
        wavs = [Path(x) for x in args.audio]
        sprites = [Path(x) for x in args.sprite]
        levels = [Path(x) for x in args.level]
        clips = []
        for cx in args.clip:
            cp = Path(cx)
            fdir = cp.parent / 'frames_hd2d' if (cp.parent / 'frames_hd2d').is_dir() else None
            aid = wavs[0].stem if wavs else None
            clips.append((cp, fdir, aid))
    else:
        glbs, clips, wavs, sprites, levels = auto_collect_project_assets(proj, query=args.query)

    out_html = Path(args.out) if args.out else (proj / 'gdk_studio.html')
    written = build_studio_html(proj, out_html, glbs, clips, wavs, sprites, levels=levels, initial_room=args.studio, title=args.title)
    summary = {
        'ok': True,
        'studio': args.studio,
        'studio_html': str(written),
        'rooms_loaded': {
            'clips': len(clips),
            'models': len(glbs),
            'audio': len(wavs),
            'sprites': len(sprites),
            'levels': max(1, len(levels)),
        },
    }
    if args.json:
        print(json.dumps(summary, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
    else:
        r = summary['rooms_loaded']
        print(f"STUDIO_READY {written} | mode={args.studio} | clips={r['clips']} models={r['models']} audio={r['audio']} sprites={r['sprites']} levels={r['levels']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
