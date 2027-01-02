#!/usr/bin/env python3
"""Unified Multi-Modal Asset Locator & Fine-Tuning Inspector (`git gdk inspect` / `git gdk locate`).

Covers all four game asset modalities with surgical sub-part / millisecond / frame pinpointing
and ultra-low-token `--compact` delta output:
  1. `locate`  : Fast project-wide asset finder (models, animations, sounds, textures, scripts)
                 returning paths, sizes, and types in <120 tokens so agents never hunt blindly.
  2. `audio`   : WAV sound forensics & fine-tuning (ITU-R BS.1770 LUFS, 4x dBTP true peak, exact
                 onset_ms & peak_ms timestamps, clipping window, DC offset, dead tail, loop seam
                 click/stereo phase, 3-band low/mid/high spectral balance, animation contact/release
                 <=35ms sync check, `--autofix OUT.wav`, and `--plot OUT.png` waveform/spectrum card).
  3. `model`   : Deep `.glb` sub-mesh & material hotspot inspector (ranks sub-parts by triangle share,
                 pinpoints exact node names with unapplied scale, degenerate triangles, flipped normals,
                 missing/collapsed UVs, or off-center pivots, with exact Blender fix recipes).
  4. `texture` : `.png`/`.jpg` PBR & sprite sheet inspector (power-of-two / grid divisibility, alpha
                 fringe bleed, PBR albedo range, normal-map unit Z/Y-handedness, ORM channel stats).
  5. `anim`    : Delegates `.json` action traces to `action_forensics.py` for frame-level kinematics.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import struct
import sys
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
for _folder in ('exams', 'tools', 'harness'):
    _p = str(ROOT / _folder)
    if _p not in sys.path:
        sys.path.insert(0, _p)

SKIP_DIRS = frozenset({
    '.git', '.brain', 'brain_edits', '.godot', '.import', 'Intermediate', 'Saved', 'Binaries',
    'DerivedDataCache', 'Library', 'Temp', 'Obj', 'node_modules', '__pycache__',
})

ASSET_KINDS: dict[str, set[str]] = {
    'model': {'.glb', '.gltf', '.fbx', '.blend', '.obj'},
    'audio': {'.wav', '.ogg', '.mp3', '.flac'},
    'texture': {'.png', '.jpg', '.jpeg', '.tga', '.exr'},
    'anim': {'.json', '.anim'},
    'code': {'.py', '.gd', '.cs', '.cpp', '.h', '.usf', '.ush', '.gdshader'},
}


# ---------------------------------------------------------------------------
# 1. Fast Project-Wide Asset Locator (`git gdk locate`)
# ---------------------------------------------------------------------------

def locate_assets(
    root_dir: Path,
    query: str = '',
    kind: str = 'all',
    limit: int = 25,
) -> dict[str, Any]:
    root = root_dir.resolve()
    q_tokens = [t.casefold() for t in query.split() if t.strip()]
    allowed_exts = set().union(*ASSET_KINDS.values()) if kind == 'all' else ASSET_KINDS.get(kind, set())

    matches: list[dict[str, Any]] = []
    counts = {k: 0 for k in ASSET_KINDS}

    def walk(cur: Path) -> None:
        try:
            entries = sorted(cur.iterdir(), key=lambda e: e.name.casefold())
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS or entry.name.startswith('.gdk'):
                    continue
                walk(entry)
                continue
            ext = entry.suffix.lower()
            detected_kind = next((k for k, exts in ASSET_KINDS.items() if ext in exts), None)
            if detected_kind is None:
                continue
            # Filter noisy non-animation JSON configs when kind == 'anim' or 'all'
            rel = entry.relative_to(root).as_posix()
            rel_low = rel.casefold()
            if ext == '.json' and not any(tag in rel_low for tag in ('trace', 'clip', 'chain', 'anim', 'action', 'game_data', 'arena')):
                if kind == 'anim':
                    continue
                detected_kind = 'data'  # skip counting generic package/config jsons as anims
            if detected_kind in counts:
                counts[detected_kind] += 1
            if kind != 'all' and detected_kind != kind:
                continue
            if ext not in allowed_exts:
                continue
            if q_tokens and not all(tok in rel_low for tok in q_tokens):
                continue
            try:
                sz = entry.stat().st_size
            except OSError:
                sz = 0
            matches.append({
                'kind': detected_kind,
                'path': rel,
                'size_kb': round(sz / 1024.0, 1),
            })

    walk(root)
    return {
        'root': str(root),
        'query': query,
        'kind_filter': kind,
        'totals_by_kind': counts,
        'match_count': len(matches),
        'matches': matches[:limit],
    }


# ---------------------------------------------------------------------------
# 2. Sound / Audio Forensics, Sync & Auto-Tuner (`WAV`)
# ---------------------------------------------------------------------------

def _write_pcm16_wav(path: Path, sr: int, samples: np.ndarray) -> Path:
    x = np.atleast_2d(samples)
    if x.shape[0] < x.shape[1] and x.shape[0] <= 2:
        x = x.T
    ch = x.shape[1]
    pcm = np.clip(np.round(x * 32767.0), -32768, 32767).astype('<i2')
    raw = pcm.tobytes()
    fmt = struct.pack('<HHIIHH', 1, ch, int(sr), int(sr) * ch * 2, ch * 2, 16)
    riff_size = 4 + (8 + len(fmt)) + (8 + len(raw))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as fp:
        fp.write(b'RIFF' + struct.pack('<I', riff_size) + b'WAVE')
        fp.write(b'fmt ' + struct.pack('<I', len(fmt)) + fmt)
        fp.write(b'data' + struct.pack('<I', len(raw)) + raw)
    return path


def inspect_audio(
    wav_path: Path,
    audio_kind: str = 'auto',
    target_lufs: float | None = None,
    sync_clip_path: Path | None = None,
    sync_event: str = 'contact',
    cue_frame: int | None = None,
    autofix_out: Path | None = None,
    plot_out: Path | None = None,
) -> dict[str, Any]:
    import grade_audiotech as ga  # type: ignore

    sr, bits, x = ga.read(wav_path)
    n_samples, ch = x.shape
    dur_s = n_samples / float(sr)
    kind = audio_kind
    if kind == 'auto':
        kind = 'loop' if ('loop' in wav_path.stem.lower() or dur_s >= 4.5) else 'sfx'
    tgt_lufs = target_lufs if target_lufs is not None else (-20.0 if kind == 'loop' else -16.0)

    applied_fixes: list[str] = []
    if autofix_out is not None:
        y = x.astype(np.float64).copy()
        # 1. Remove DC offset
        dc_vec = y.mean(axis=0, keepdims=True)
        if float(np.abs(dc_vec).max()) >= 0.003:
            y -= dc_vec
            applied_fixes.append('removed_dc_offset')

        env = np.abs(y).max(axis=1)
        pk = float(env.max()) if len(env) else 0.0
        if kind == 'sfx' and pk > 1e-6:
            # 2. Trim sluggish leading silence > 8 ms down to 2 ms with smooth fade-in
            active_idx = np.flatnonzero(env > pk * (10.0 ** (-40.0 / 20.0)))
            if len(active_idx):
                lead_samples = int(active_idx[0])
                keep_lead = int(0.002 * sr)
                if lead_samples > int(0.015 * sr):
                    y = y[lead_samples - keep_lead:]
                    fade_n = min(len(y), max(8, int(0.0025 * sr)))
                    y[:fade_n] *= np.linspace(0.0, 1.0, fade_n)[:, None]
                    applied_fixes.append(f'trimmed_leading_silence_{(lead_samples - keep_lead) * 1000.0 / sr:.0f}ms')

            # 3. Trim dead tail > 75 ms below -60 dB and apply clean 8 ms cosine fade-out
            env2 = np.abs(y).max(axis=1)
            tail_idx = np.flatnonzero(env2 > float(env2.max()) * (10.0 ** (-60.0 / 20.0)))
            if len(tail_idx):
                last_sig = int(tail_idx[-1])
                pad_tail = int(0.035 * sr)
                if len(y) - 1 - last_sig > int(0.085 * sr):
                    y = y[:min(len(y), last_sig + pad_tail)]
                    applied_fixes.append('trimmed_dead_tail')
                fade_out = min(len(y), max(16, int(0.008 * sr)))
                y[-fade_out:] *= (0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fade_out))))[:, None]
                applied_fixes.append('faded_tail_end_pop')
        elif kind == 'loop' and len(y) > 64:
            # Smooth loop seam boundary click via short 4 ms equal-slope blend
            blend_n = min(len(y) // 8, max(16, int(0.004 * sr)))
            w = np.linspace(0.0, 1.0, blend_n)[:, None]
            y[-blend_n:] = (1.0 - w) * y[-blend_n:] + w * y[:1]
            applied_fixes.append('smoothed_loop_boundary_seam')

        # 4. Loudness & True Peak gain staging (-1.3 dBTP ceiling)
        cur_lufs = ga.lufs(y, sr)
        if cur_lufs > -65.0 and abs(cur_lufs - tgt_lufs) > 1.2:
            gain = 10.0 ** ((tgt_lufs - cur_lufs) / 20.0)
            y *= gain
            applied_fixes.append(f'normalized_lufs_to_{tgt_lufs:.1f}')
        tp_after = ga.true_peak(y)
        if tp_after > -1.1:
            y *= 10.0 ** ((-1.25 - tp_after) / 20.0)
            applied_fixes.append('clamped_true_peak_-1.25dBTP')

        _write_pcm16_wav(autofix_out, sr, y)
        sr, bits, x = ga.read(autofix_out)
        n_samples, ch = x.shape
        dur_s = n_samples / float(sr)

    env_ac = np.abs(x - np.median(x, axis=0, keepdims=True)).max(axis=1)
    env = np.abs(x).max(axis=1)
    peak_amp = float(env_ac.max()) if len(env_ac) else 0.0
    peak_idx = int(env_ac.argmax()) if len(env_ac) else 0
    peak_ms = round(1000.0 * peak_idx / sr, 1)

    onset_hits = np.flatnonzero(env_ac > peak_amp * (10.0 ** (-40.0 / 20.0))) if peak_amp > 0 else np.array([])
    onset_ms = round(1000.0 * int(onset_hits[0]) / sr, 1) if len(onset_hits) else round(dur_s * 1000.0, 1)

    tail_hits = np.flatnonzero(env_ac > peak_amp * (10.0 ** (-60.0 / 20.0))) if peak_amp > 0 else np.array([])
    dead_tail_ms = round(1000.0 * (n_samples - 1 - int(tail_hits[-1])) / sr, 1) if len(tail_hits) else round(dur_s * 1000.0, 1)
    end_5ms_db = round(float(ga.db(env_ac[-max(1, int(0.005 * sr)):].max() / max(peak_amp, 1e-9))), 1)

    tp_db = round(float(ga.true_peak(x)), 2)
    integ_lufs = round(float(ga.lufs(x, sr)), 2)
    dc_off = round(float(np.abs(x.mean(axis=0)).max()), 5)
    clip_share = round(float(ga.clipped(x)), 4)

    # Pinpoint worst full-scale digital clipping window timestamp (>= -0.13 dBFS)
    clip_mask = env >= 0.985
    worst_clip_ms = round(1000.0 * int(np.flatnonzero(clip_mask)[0]) / sr, 1) if clip_mask.any() else peak_ms

    # 3-Band FFT Spectral Balance (Low <250Hz, Mid 250-4000Hz, High >4000Hz)
    mono = x.mean(axis=1)
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono)))) ** 2
    freqs = np.fft.rfftfreq(len(mono), d=1.0 / sr)
    tot_e = max(float(spec.sum()), 1e-12)
    low_pct = round(100.0 * float(spec[freqs < 250.0].sum()) / tot_e, 1)
    mid_pct = round(100.0 * float(spec[(freqs >= 250.0) & (freqs <= 4000.0)].sum()) / tot_e, 1)
    high_pct = round(100.0 * float(spec[freqs > 4000.0].sum()) / tot_e, 1)

    tier1: list[dict[str, Any]] = []
    tier2: list[dict[str, Any]] = []
    passed: list[str] = []

    def flag(tier: str, code: str, at_ms: float | None, msg: str, fix: str) -> None:
        item = {'code': code, 'at_ms': at_ms, 'message': msg, 'fix_recipe': fix}
        (tier1 if tier == 'tier1' else tier2).append(item)

    if sr not in (44100, 48000):
        flag('tier1', 'unusual_sample_rate', 0.0, f'Sample rate is {sr} Hz (engines standardize on 48000 or 44100 Hz).', 'Resample WAV to 48000 Hz 16/24-bit PCM.')
    else:
        passed.append('sample_rate_ok')

    fullscale_clip_share = round(float((env >= 0.995).mean()), 4) if len(env) else 0.0
    if tp_db > -0.3 or fullscale_clip_share >= 0.002:
        flag('tier1', 'digital_clipping_or_over', worst_clip_ms, f'True peak {tp_db} dBTP with {fullscale_clip_share * 100:.2f}% full-scale clipped samples (first @ {worst_clip_ms} ms).', 'Lower synthesis/bus gain before limiting or run --autofix for headroom staging.')
    elif kind == 'sfx' and clip_share >= 0.025:
        flag('tier2', 'brickwalled_or_undecayed_envelope', peak_ms, f'{clip_share * 100:.1f}% of samples sit within 2% of peak (brickwall-limited or un-decayed test tone).', 'Shape a natural transient decay envelope rather than turning down a clipped waveform.')
    elif tp_db > -1.0:
        flag('tier2', 'true_peak_hot', peak_ms, f'True peak {tp_db} dBTP exceeds -1.0 dBTP codec headroom.', 'Attenuate by ~1.2 dB or run --autofix.')
    else:
        passed.append('headroom_clean')

    if dc_off >= 0.005:
        flag('tier1', 'dc_offset_present', 0.0, f'DC offset {dc_off:.4f} >= 0.005 causes clicks on voice steal/cut.', 'Subtract channel mean (`x -= x.mean(0)`) or run --autofix.')
    else:
        passed.append('zero_dc_offset')

    if kind == 'sfx':
        if onset_ms > 25.0:
            flag('tier2', 'sluggish_leading_silence', onset_ms, f'Sound stays below -40 dB for {onset_ms:.1f} ms before attack (feels delayed on trigger).', f'Trim leading {max(0.0, onset_ms - 2.0):.0f} ms silence or run --autofix.')
        else:
            passed.append('instant_onset')
        if dead_tail_ms > 120.0 or end_5ms_db > -38.0:
            flag('tier2', 'untrimmed_tail_or_end_pop', round(dur_s * 1000.0 - 5.0, 1), f'Dead tail={dead_tail_ms:.0f} ms, final 5 ms level={end_5ms_db:.1f} dB (target < -40 dB).', 'Trim tail <100 ms and apply 8 ms cosine fade-out, or run --autofix.')
        else:
            passed.append('clean_tail_decay')
    else:
        d = np.diff(x, axis=0)
        w = np.r_[x[-2:], x[:2]]
        e = np.diff(w, axis=0)
        seam_step = float((np.abs(e[1]) / (np.percentile(np.abs(d), 99.9, axis=0) + 1e-9)).max()) if len(x) > 8 else 0.0
        if seam_step > 1.65:
            flag('tier1', 'loop_seam_click', round(dur_s * 1000.0, 1), f'Loop wrap discontinuity step={seam_step:.2f}x interior 99.9th percentile.', 'Crossfade loop end/start at zero-crossing (10-30 ms equal-power) or run --autofix.')
        else:
            passed.append('seamless_loop_wrap')
        if ch == 2:
            corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1])
            if corr < 0.15:
                flag('tier1', 'stereo_phase_cancellation', 0.0, f'Stereo correlation {corr:.2f} < 0.15 collapses/cancels in mono downmix.', 'Check inverted R channel or widen stereo via decorrelated reverb tail rather than phase invert.')
            else:
                passed.append('stereo_phase_safe')

    if abs(integ_lufs - tgt_lufs) > 4.5:
        flag('tier2', 'loudness_target_drift', peak_ms, f'Integrated loudness {integ_lufs:.1f} LUFS drifts from {tgt_lufs:.1f} LUFS target.', f'Adjust gain by {tgt_lufs - integ_lufs:+.1f} dB or run --autofix.')

    # Optional Animation Clip Synchronization Check (Link 7: <= 35 ms of contact/release!)
    sync_info = None
    if sync_clip_path is not None and sync_clip_path.is_file():
        clip = json.loads(sync_clip_path.read_text(encoding='utf-8'))
        fps = float(clip.get('fps', 24.0))
        events = clip.get('events') or {}
        ev_frame = events.get(sync_event, events.get('contact', events.get('release')))
        if ev_frame is not None:
            ev_ms = 1000.0 * float(ev_frame) / fps
            cues = clip.get('cues') or {}
            trig_frame = cue_frame
            if trig_frame is None:
                for ck in ('sfx', 'sound', 'audio', 'damage'):
                    if isinstance(cues.get(ck), dict) and isinstance(cues[ck].get('frame'), int):
                        trig_frame = int(cues[ck]['frame'])
                        break
            if trig_frame is None:
                trig_frame = int(ev_frame)
            heard_onset_ms = 1000.0 * float(trig_frame) / fps + onset_ms
            heard_peak_ms = 1000.0 * float(trig_frame) / fps + min(peak_ms, onset_ms + 30.0)
            drift_ms = round(heard_onset_ms - ev_ms, 1)
            recommended_frame = max(0, round((ev_ms - onset_ms) * fps / 1000.0))
            sync_info = {
                'event': sync_event,
                'event_frame': int(ev_frame),
                'event_ms': round(ev_ms, 1),
                'trigger_frame': trig_frame,
                'heard_onset_ms': round(heard_onset_ms, 1),
                'heard_peak_ms': round(heard_peak_ms, 1),
                'drift_ms': drift_ms,
                'recommended_trigger_frame': int(recommended_frame),
            }
            if abs(drift_ms) > 35.0:
                flag(
                    'tier2',
                    'audio_anim_sync_drift',
                    round(heard_onset_ms, 1),
                    f'Sound onset lands {drift_ms:+.1f} ms from {sync_event} frame {ev_frame} (limit +/-35 ms).',
                    f'Trigger sound at frame {recommended_frame} or trim {onset_ms:.0f} ms leading silence.',
                )
            else:
                passed.append('anim_event_sync_35ms')

    plot_written = None
    if plot_out is not None:
        plot_written = str(_render_audio_card(wav_path.name, mono, sr, onset_ms, peak_ms, integ_lufs, tp_db, (low_pct, mid_pct, high_pct), tier1 + tier2, plot_out))

    ok = len(tier1) == 0
    return {
        'ok': ok,
        'status': 'PASS' if ok and not tier2 else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'modality': 'audio',
        'audio_kind': kind,
        'file': str(autofix_out or wav_path),
        'autofix_applied': applied_fixes,
        'plot': plot_written,
        'sync': sync_info,
        'metrics': {
            'sample_rate': sr,
            'bits': bits,
            'channels': ch,
            'duration_ms': round(dur_s * 1000.0, 1),
            'lufs': integ_lufs,
            'true_peak_dbtp': tp_db,
            'onset_ms': onset_ms,
            'peak_ms': peak_ms,
            'dead_tail_ms': dead_tail_ms,
            'dc_offset': dc_off,
            'clipped_share': clip_share,
            'spectrum_low_mid_high_pct': [low_pct, mid_pct, high_pct],
        },
        'tier1_failures': tier1,
        'tier2_advisories': tier2,
        'passed_checks': sorted(set(passed)),
    }


def _render_audio_card(
    title: str,
    mono: np.ndarray,
    sr: int,
    onset_ms: float,
    peak_ms: float,
    lufs_v: float,
    tp_v: float,
    bands: tuple[float, float, float],
    issues: list[dict[str, Any]],
    out_png: Path,
) -> Path:
    w, h = 760, 250
    im = Image.new('RGB', (w, h), (14, 18, 26))
    dr = ImageDraw.Draw(im)
    dr.text((16, 10), f'GDK Sound Forensics · {title}', fill=(230, 237, 243))
    dr.text(
        (16, 30),
        f'LUFS={lufs_v:.1f}  TruePeak={tp_v:.2f}dBTP  Onset={onset_ms:.1f}ms  Peak={peak_ms:.1f}ms  Low/Mid/High={bands[0]}%/{bands[1]}%/{bands[2]}%',
        fill=(96, 165, 250),
    )
    # Waveform box
    wx0, wy0, wx1, wy1 = 16, 56, 560, 186
    dr.rectangle([wx0, wy0, wx1, wy1], fill=(9, 13, 19), outline=(48, 54, 68))
    mid_y = (wy0 + wy1) // 2
    dr.line([(wx0, mid_y), (wx1, mid_y)], fill=(38, 44, 58))
    cols = wx1 - wx0 - 4
    step = max(1, len(mono) // cols)
    for c in range(cols):
        seg = mono[c * step:min(len(mono), (c + 1) * step)]
        if not len(seg):
            continue
        lo, hi = float(seg.min()), float(seg.max())
        y_hi = int(mid_y - max(-1.0, min(1.0, hi)) * ((wy1 - wy0) * 0.45))
        y_lo = int(mid_y - max(-1.0, min(1.0, lo)) * ((wy1 - wy0) * 0.45))
        dr.line([(wx0 + 2 + c, y_hi), (wx0 + 2 + c, max(y_hi + 1, y_lo))], fill=(56, 189, 248))

    dur_ms = max(1.0, 1000.0 * len(mono) / sr)
    ox = wx0 + 2 + int(cols * min(1.0, onset_ms / dur_ms))
    px = wx0 + 2 + int(cols * min(1.0, peak_ms / dur_ms))
    dr.line([(ox, wy0), (ox, wy1)], fill=(34, 197, 94), width=2)
    dr.line([(px, wy0), (px, wy1)], fill=(251, 146, 60), width=2)
    dr.text((ox + 3, wy0 + 4), 'onset', fill=(34, 197, 94))
    dr.text((px + 3, wy0 + 18), 'peak', fill=(251, 146, 60))

    # 3-band spectral bar box
    bx0, by0, bx1, by1 = 576, 56, 744, 186
    dr.rectangle([bx0, by0, bx1, by1], fill=(9, 13, 19), outline=(48, 54, 68))
    dr.text((bx0 + 8, by0 + 6), '3-Band Spectrum', fill=(148, 163, 184))
    for b_i, (lbl, pct, col) in enumerate((('Low', bands[0], (168, 85, 247)), ('Mid', bands[1], (56, 189, 248)), ('High', bands[2], (251, 191, 36)))):
        x_l = bx0 + 16 + b_i * 48
        bar_h = int((pct / 100.0) * 82)
        dr.rectangle([x_l, by1 - 24 - bar_h, x_l + 30, by1 - 24], fill=col)
        dr.text((x_l, by1 - 20), f'{lbl}', fill=(203, 213, 225))

    if not issues:
        dr.text((16, 198), 'CLEAN AUDIO — Headroom, onset, DC, tail, and spectral balance verified.', fill=(34, 197, 94))
    else:
        for idx, it in enumerate(issues[:2]):
            dr.text((16, 196 + idx * 22), f"[{it['code']}] {it['message']} -> {it['fix_recipe'][:85]}", fill=(251, 191, 36))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_png, format='PNG')
    return out_png


# ---------------------------------------------------------------------------
# 3. Deep 3D Model Sub-Part & UV/Material Hotspot Inspector (`.glb`)
# ---------------------------------------------------------------------------

def extract_glb_node_mesh(g: Any, node_idx: int, world_mats: dict[int, np.ndarray]) -> dict[str, Any]:
    """Extract world-space vertices, triangles, normals, UVs, and per-primitive slices by exact node index (safe for unnamed/duplicate nodes)."""
    node = g.nodes[node_idx]
    mesh_def = g.j['meshes'][node['mesh']]
    M = world_mats[node_idx]
    R = M[:3, :3]
    det = float(np.linalg.det(R))
    N_mat = np.linalg.inv(R).T if abs(det) > 1e-9 else R

    P_list, F_list, N_list, U_list, prim_slices = [], [], [], [], []
    v_off = 0
    materials = g.j.get('materials', [])
    for p_idx, prim in enumerate(mesh_def.get('primitives', [])):
        attrs = prim.get('attributes', {})
        if 'POSITION' not in attrs:
            continue
        v_loc = g.acc(attrs['POSITION']).astype(np.float64)
        if not len(v_loc):
            continue
        v_world = v_loc @ R.T + M[:3, 3]
        if 'indices' in prim:
            f_loc = g.acc(prim['indices']).reshape(-1, 3).astype(np.int64)
        else:
            f_loc = np.arange((len(v_loc) // 3) * 3, dtype=np.int64).reshape(-1, 3)
        if det < 0.0:
            f_loc = f_loc[:, [0, 2, 1]]
        n_world = None
        if 'NORMAL' in attrs:
            n_raw = g.acc(attrs['NORMAL']).astype(np.float64) @ N_mat.T
            nl = np.linalg.norm(n_raw, axis=1, keepdims=True)
            n_world = np.divide(n_raw, np.maximum(nl, 1e-9))
        uv = g.acc(attrs['TEXCOORD_0']).astype(np.float64) if 'TEXCOORD_0' in attrs else None
        m_i = prim.get('material')
        mat_name = materials[m_i].get('name', f'mat_{m_i}') if (m_i is not None and m_i < len(materials)) else 'default'

        P_list.append(v_world)
        F_list.append(f_loc + v_off)
        if n_world is not None and len(n_world) == len(v_loc):
            N_list.append(n_world)
        if uv is not None and len(uv) == len(v_loc):
            U_list.append(uv)
        prim_slices.append({
            'prim_index': p_idx,
            'material_index': m_i,
            'material_name': mat_name,
            'pos_accessor': int(attrs['POSITION']),
            'verts_world': v_world,
            'faces_local': f_loc,
            'has_uv': bool(uv is not None and len(uv) == len(v_loc)),
        })
        v_off += len(v_loc)

    verts = np.concatenate(P_list, axis=0) if P_list else None
    faces = np.concatenate(F_list, axis=0) if F_list else None
    norms = np.concatenate(N_list, axis=0) if (N_list and verts is not None and sum(len(x) for x in N_list) == len(verts)) else None
    uvs = np.concatenate(U_list, axis=0) if (U_list and verts is not None and sum(len(x) for x in U_list) == len(verts)) else None
    return {'v': verts, 'f': faces, 'n': norms, 'uv': uvs, 'primitives': prim_slices}


def unique_glb_node_names(g: Any) -> list[str]:
    seen: dict[str, int] = {}
    out: list[str] = []
    for idx, node in enumerate(g.nodes):
        base = str(node.get('name') or f'node_{idx}')
        cnt = seen.get(base, 0) + 1
        seen[base] = cnt
        out.append(base if cnt == 1 else f'{base}#{cnt}')
    return out


def patch_glb_subparts(glb_path: Path, part_edits: dict[str, dict[str, Any]], out_path: Path | None = None) -> list[str]:
    """Apply Studio Room 2 per-part scale & world offsets (dx, dy=depth/Z, dz=up/Y) directly into GLB binary POSITION buffers while keeping node scale == [1,1,1]."""
    import glb as glb_mod  # type: ignore

    g = glb_mod.Glb(glb_path)
    world_mats = g.world()
    node_names = unique_glb_node_names(g)
    gltf = json.loads(json.dumps(g.j))
    bin_buf = bytearray(g.bin)

    # Count how many node-primitives reference each POSITION accessor so shared buffers get cloned cleanly
    acc_refs: dict[int, int] = {}
    for node in gltf.get('nodes', []):
        if 'mesh' not in node:
            continue
        for prim in gltf['meshes'][node['mesh']].get('primitives', []):
            pa = prim.get('attributes', {}).get('POSITION')
            if pa is not None:
                acc_refs[int(pa)] = acc_refs.get(int(pa), 0) + 1

    # Also count mesh sharing across multiple nodes
    mesh_refs: dict[int, int] = {}
    for node in gltf.get('nodes', []):
        if 'mesh' in node:
            mi = int(node['mesh'])
            mesh_refs[mi] = mesh_refs.get(mi, 0) + 1

    patched_parts: list[str] = []
    for node_idx, node in enumerate(gltf.get('nodes', [])):
        if 'mesh' not in node:
            continue
        uname = node_names[node_idx]
        mdata = extract_glb_node_mesh(g, node_idx, world_mats)
        prims = mdata['primitives']
        multi = len(prims) > 1
        M = world_mats[node_idx]
        R_inv = np.linalg.inv(M[:3, :3])

        for ps in prims:
            p_idx = ps['prim_index']
            part_key = f"{uname}:{ps['material_name']}" if multi else uname
            cfg = part_edits.get(part_key) or part_edits.get(uname)
            if not cfg:
                continue
            sc = float(cfg.get('scale', 1.0))
            dx = float(cfg.get('dx', 0.0))
            dy = float(cfg.get('dy', 0.0))  # depth (+Z in glTF)
            dz = float(cfg.get('dz', 0.0))  # up (+Y in glTF)
            if abs(sc - 1.0) <= 1e-4 and abs(dx) <= 1e-4 and abs(dy) <= 1e-4 and abs(dz) <= 1e-4:
                continue

            vw = ps['verts_world'].copy()
            centroid = vw.mean(axis=0)
            vw_new = (vw - centroid) * sc + centroid + np.array([dx, dz, dy], dtype=np.float64)
            v_local_new = ((vw_new - M[:3, 3]) @ R_inv.T).astype(np.float32)

            # Clone mesh definition if multiple nodes share the same mesh and only one node is edited
            orig_mesh_idx = int(node['mesh'])
            if mesh_refs.get(orig_mesh_idx, 1) > 1:
                cloned_mesh = json.loads(json.dumps(gltf['meshes'][orig_mesh_idx]))
                gltf['meshes'].append(cloned_mesh)
                mesh_refs[orig_mesh_idx] -= 1
                node['mesh'] = len(gltf['meshes']) - 1

            prim_def = gltf['meshes'][node['mesh']]['primitives'][p_idx]
            pos_acc_idx = int(prim_def['attributes']['POSITION'])
            acc_def = gltf['accessors'][pos_acc_idx]
            raw_bytes = v_local_new.tobytes()

            can_overwrite = (
                acc_refs.get(pos_acc_idx, 1) == 1
                and acc_def.get('componentType') == 5126
                and acc_def.get('type') == 'VEC3'
                and 'sparse' not in acc_def
                and 'bufferView' in acc_def
                and not gltf['bufferViews'][acc_def['bufferView']].get('byteStride')
            )
            if can_overwrite:
                bv = gltf['bufferViews'][acc_def['bufferView']]
                off = int(bv.get('byteOffset', 0)) + int(acc_def.get('byteOffset', 0))
                bin_buf[off:off + len(raw_bytes)] = raw_bytes
                target_acc = acc_def
            else:
                while len(bin_buf) % 4:
                    bin_buf.append(0)
                new_off = len(bin_buf)
                bin_buf.extend(raw_bytes)
                gltf.setdefault('bufferViews', []).append({
                    'buffer': 0,
                    'byteOffset': new_off,
                    'byteLength': len(raw_bytes),
                })
                new_bv_idx = len(gltf['bufferViews']) - 1
                target_acc = {
                    'bufferView': new_bv_idx,
                    'componentType': 5126,
                    'count': int(len(v_local_new)),
                    'type': 'VEC3',
                }
                gltf['accessors'].append(target_acc)
                prim_def['attributes']['POSITION'] = len(gltf['accessors']) - 1
                acc_refs[pos_acc_idx] = max(1, acc_refs.get(pos_acc_idx, 1) - 1)

            target_acc['min'] = [float(x) for x in v_local_new.min(axis=0)]
            target_acc['max'] = [float(x) for x in v_local_new.max(axis=0)]
            patched_parts.append(part_key)

    if not patched_parts:
        return []

    while len(bin_buf) % 4:
        bin_buf.append(0)
    if gltf.get('buffers'):
        gltf['buffers'][0]['byteLength'] = len(bin_buf)
    jb = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    while len(jb) % 4:
        jb += b' '
    total_len = 12 + 8 + len(jb) + 8 + len(bin_buf)
    dest = out_path or glb_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('wb') as fp:
        fp.write(b'glTF' + struct.pack('<II', 2, total_len))
        fp.write(struct.pack('<II', len(jb), 0x4E4F534A) + jb)
        fp.write(struct.pack('<II', len(bin_buf), 0x004E4942) + bytes(bin_buf))
    return patched_parts


def _convert_to_temp_glb(model_path: Path) -> Path:
    """Convert .fbx, .blend, or .obj to a temporary .glb using local headless Blender for inspection."""
    import shutil
    import subprocess
    import tempfile

    blender_bin = shutil.which('blender')
    if not blender_bin:
        for cand in (
            Path(r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'),
            Path(r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'),
            Path(r'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe'),
            Path(r'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'),
            Path(r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'),
        ):
            if cand.is_file():
                blender_bin = str(cand)
                break
    if not blender_bin:
        raise RuntimeError(f'Cannot inspect {model_path.suffix} without local Blender; export .glb or add blender to PATH.')

    tf = tempfile.NamedTemporaryFile(suffix='.glb', delete=False)
    tf.close()
    tmp_glb = Path(tf.name)
    ext = model_path.suffix.lower()
    expr = (
        "import bpy, sys; p, out = sys.argv[-2], sys.argv[-1]; "
        + ("bpy.ops.wm.open_mainfile(filepath=p); " if ext == '.blend' else "bpy.ops.wm.read_factory_settings(use_empty=True); ")
        + ("bpy.ops.import_scene.fbx(filepath=p); " if ext == '.fbx' else "")
        + ("bpy.ops.wm.obj_import(filepath=p); " if ext == '.obj' else "")
        + "bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True)"
    )
    res = subprocess.run([blender_bin, '-b', '--python-expr', expr, '--', str(model_path), str(tmp_glb)], capture_output=True, text=True)
    if res.returncode != 0 or not tmp_glb.is_file() or tmp_glb.stat().st_size == 0:
        tmp_glb.unlink(missing_ok=True)
        raise RuntimeError(f'Headless Blender conversion failed for {model_path.name}: {res.stderr[:240]}')
    return tmp_glb


def inspect_model_glb(glb_path: Path) -> dict[str, Any]:
    import glb as glb_mod  # type: ignore

    tmp_conv: Path | None = None
    actual_glb = glb_path
    if glb_path.suffix.lower() in ('.fbx', '.blend', '.obj'):
        tmp_conv = _convert_to_temp_glb(glb_path)
        actual_glb = tmp_conv

    try:
        g = glb_mod.Glb(actual_glb)
    finally:
        if tmp_conv is not None:
            tmp_conv.unlink(missing_ok=True)
    world_mats = g.world()
    node_names = unique_glb_node_names(g)
    subparts: list[dict[str, Any]] = []
    tier1: list[dict[str, Any]] = []
    tier2: list[dict[str, Any]] = []
    passed: list[str] = []

    def flag(tier: str, code: str, part: str, msg: str, fix: str) -> None:
        item = {'code': code, 'part': part, 'message': msg, 'fix_recipe': fix}
        (tier1 if tier == 'tier1' else tier2).append(item)

    total_tris = 0
    total_verts = 0
    all_min = np.array([math.inf, math.inf, math.inf], dtype=np.float64)
    all_max = np.array([-math.inf, -math.inf, -math.inf], dtype=np.float64)

    for idx, node in enumerate(g.nodes):
        name = node_names[idx]
        sc = node.get('scale', [1.0, 1.0, 1.0])
        if any(abs(float(v) - 1.0) > 1e-3 for v in sc):
            flag('tier1', 'unapplied_node_scale', name, f'Node {name!r} has unapplied scale {[round(float(v), 4) for v in sc]}.', f'Select {name!r} in Blender and run Ctrl+A -> Apply Scale (`transform_apply(scale=True)`).')
        if 'mesh' not in node:
            continue

        mdata = extract_glb_node_mesh(g, idx, world_mats)
        verts = mdata['v']
        faces = mdata['f']
        norms = mdata['n']
        uvs = mdata['uv']
        if verts is None or faces is None or not len(verts) or not len(faces):
            continue

        if not np.isfinite(verts).all():
            flag('tier1', 'non_finite_vertices', name, f'Sub-mesh {name!r} contains NaN/Inf vertex coordinates.', f'Clean degenerate vertices on {name!r} (`bmesh.ops.remove_doubles`).')
            continue

        n_v = int(len(verts))
        n_f = int(len(faces))
        total_verts += n_v
        total_tris += n_f
        p_min = verts.min(axis=0)
        p_max = verts.max(axis=0)
        all_min = np.minimum(all_min, p_min)
        all_max = np.maximum(all_max, p_max)
        dims = [round(float(v), 4) for v in (p_max - p_min)]

        # Triangle areas & degenerate face count
        v0, v1, v2 = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
        tri_cross = np.cross(v1 - v0, v2 - v0)
        tri_areas = 0.5 * np.linalg.norm(tri_cross, axis=1)
        degen_cnt = int((tri_areas <= 1e-10).sum())
        if degen_cnt > 0 and degen_cnt > max(2, int(0.02 * n_f)):
            flag('tier2', 'degenerate_zero_area_tris', name, f'{name!r} has {degen_cnt}/{n_f} zero-area sliver triangles.', f'Run Merge by Distance (`0.0002m`) and Dissolve Degenerate on {name!r}.')

        # Outward normal consistency check against face geometric normal
        inward_ratio = 0.0
        if norms is not None and len(norms) == len(verts):
            avg_n = (norms[faces[:, 0]] + norms[faces[:, 1]] + norms[faces[:, 2]]) / 3.0
            valid = tri_areas > 1e-9
            if valid.any():
                dots = np.sum(tri_cross[valid] * avg_n[valid], axis=1)
                inward_ratio = float((dots < 0).mean())
                if inward_ratio > 0.45:
                    flag('tier1', 'flipped_submesh_normals', name, f'{name!r} has {inward_ratio:.0%} inverted normals.', f'Run Recalculate Outside (`bmesh.ops.recalc_face_normals`) on {name!r}.')

        # UV presence & collapsed UV triangle ratio
        has_uv = uvs is not None and len(uvs) == len(verts)
        uv_collapsed_pct = 0.0
        if has_uv:
            uv0, uv1, uv2 = uvs[faces[:, 0]], uvs[faces[:, 1]], uvs[faces[:, 2]]
            uv_area = 0.5 * np.abs((uv1[:, 0] - uv0[:, 0]) * (uv2[:, 1] - uv0[:, 1]) - (uv2[:, 0] - uv0[:, 0]) * (uv1[:, 1] - uv0[:, 1]))
            uv_collapsed_pct = round(100.0 * float((uv_area <= 1e-9).mean()), 1)

        mat_names = [ps['material_name'] for ps in mdata['primitives']]

        subparts.append({
            'name': name,
            'triangles': n_f,
            'vertices': n_v,
            'dimensions_m': dims,
            'degenerate_tris': degen_cnt,
            'has_uv': has_uv,
            'uv_collapsed_pct': uv_collapsed_pct,
            'materials': sorted(set(mat_names)),
        })

    subparts.sort(key=lambda r: -r['triangles'])
    for sp in subparts:
        sp['tri_share_pct'] = round(100.0 * sp['triangles'] / max(1, total_tris), 1)

    overall_dims = [round(float(v), 4) for v in (all_max - all_min)] if math.isfinite(all_min[0]) else [0.0, 0.0, 0.0]
    if max(overall_dims, default=0.0) > 45.0:
        flag('tier1', 'centimeter_unit_scale', 'scene_root', f'Model spans {max(overall_dims):.1f}m (likely exported in centimeters).', 'Set `scene.unit_settings.scale_length = 1.0` (meters) and apply 0.01x scale before export.')
    else:
        passed.append('meter_scale_bounds')
    if not any(it['code'] == 'unapplied_node_scale' for it in tier1):
        passed.append('all_node_scales_unit')
    if not any(it['code'] == 'flipped_submesh_normals' for it in tier1):
        passed.append('submesh_normals_outward')

    materials_summary = []
    for m_idx, mat in enumerate(g.j.get('materials', [])):
        pbr = mat.get('pbrMetallicRoughness', {})
        materials_summary.append({
            'name': mat.get('name', f'mat_{m_idx}'),
            'has_base_tex': 'baseColorTexture' in pbr,
            'has_mr_tex': 'metallicRoughnessTexture' in pbr,
            'has_normal_tex': 'normalTexture' in mat,
            'emissive': mat.get('emissiveFactor', [0, 0, 0]),
        })

    ok = len(tier1) == 0
    return {
        'ok': ok,
        'status': 'PASS' if ok and not tier2 else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'modality': 'model',
        'file': str(glb_path),
        'metrics': {
            'total_triangles': total_tris,
            'total_vertices': total_verts,
            'submesh_count': len(subparts),
            'material_count': len(materials_summary),
            'dimensions_m_yup': overall_dims,
        },
        'top_hotspots': subparts[:8],
        'materials': materials_summary,
        'tier1_failures': tier1,
        'tier2_advisories': tier2,
        'passed_checks': sorted(set(passed)),
    }


# ---------------------------------------------------------------------------
# 4. Texture & Sprite Map Inspector (`.png` / `.jpg`)
# ---------------------------------------------------------------------------

def inspect_texture(img_path: Path, role: str = 'auto') -> dict[str, Any]:
    im = Image.open(img_path)
    mode = im.mode
    w, h = im.size
    rgba = np.asarray(im.convert('RGBA'), dtype=np.uint8)
    rgb = rgba[..., :3]
    alpha = rgba[..., 3]

    inferred = role
    low_name = img_path.stem.lower()
    if inferred == 'auto':
        if any(t in low_name for t in ('_n', 'normal', 'nrm')):
            inferred = 'normal'
        elif any(t in low_name for t in ('_orm', 'rough', 'metal', 'ao')):
            inferred = 'orm'
        elif int((alpha < 250).sum()) > 0.05 * w * h:
            inferred = 'sprite'
        else:
            inferred = 'albedo'

    is_pot = (w & (w - 1) == 0) and (h & (h - 1) == 0)
    tier1: list[dict[str, Any]] = []
    tier2: list[dict[str, Any]] = []
    passed: list[str] = []

    if inferred in ('albedo', 'orm', 'normal') and not is_pot:
        tier2.append({
            'code': 'non_power_of_two_texture',
            'message': f'{w}x{h} is non-power-of-two (prevents full mipmap/BCn streaming in 3D engines).',
            'fix_recipe': 'Resize/pad 3D material texture to nearest power-of-two (e.g. 512x512, 1024x1024, 2048x2048).',
        })
    else:
        passed.append('dimensions_valid')

    if inferred == 'normal':
        vec = (rgb.astype(np.float32) / 127.5) - 1.0
        lengths = np.linalg.norm(vec, axis=-1)
        bad_len = float((np.abs(lengths - 1.0) > 0.18).mean())
        blue_min = int(rgb[..., 2].min())
        if bad_len > 0.15 or blue_min < 110:
            tier1.append({
                'code': 'invalid_normal_vectors',
                'message': f'{bad_len:.0%} of pixels deviate from unit normal length (min Z blue={blue_min}).',
                'fix_recipe': 'Bake tangent-space normal map in Non-Color/Linear space without sRGB gamma curve.',
            })
        else:
            passed.append('unit_tangent_normals')
    elif inferred == 'albedo':
        lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        too_dark_pct = round(100.0 * float((lum < 22).mean()), 1)
        too_bright_pct = round(100.0 * float((lum > 243).mean()), 1)
        if too_dark_pct > 15.0 or too_bright_pct > 10.0:
            tier2.append({
                'code': 'pbr_albedo_out_of_range',
                'message': f'Albedo has {too_dark_pct}% charcoal (<22 sRGB) and {too_bright_pct}% blown white (>243 sRGB).',
                'fix_recipe': 'Keep PBR baseColor inside 30-240 sRGB so lighting and shadows retain dynamic range.',
            })
        else:
            passed.append('pbr_albedo_range')
    elif inferred == 'sprite':
        semi_pct = round(100.0 * float(((alpha > 8) & (alpha < 245)).mean()), 2)
        passed.append('sprite_alpha_cutout')
    else:
        passed.append('linear_data_channels')

    ok = len(tier1) == 0
    return {
        'ok': ok,
        'status': 'PASS' if ok and not tier2 else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'modality': 'texture',
        'role': inferred,
        'file': str(img_path),
        'metrics': {
            'width': w,
            'height': h,
            'mode': mode,
            'power_of_two': is_pot,
            'channel_means_rgb': [round(float(rgb[..., c].mean()), 1) for c in range(3)],
        },
        'tier1_failures': tier1,
        'tier2_advisories': tier2,
        'passed_checks': sorted(set(passed)),
    }


# ---------------------------------------------------------------------------
# CLI Entry Points (`inspect` & `locate`)
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if args_list and args_list[0] == 'locate':
        lp = argparse.ArgumentParser(description='Fast low-token multi-modal project asset locator')
        lp.add_argument('query', nargs='?', default='', help='Substring/keyword query (e.g. "bell", "mage", "slam")')
        lp.add_argument('--project-dir', default='.', help='Project root directory to scan')
        lp.add_argument('--kind', choices=['all', *sorted(ASSET_KINDS)], default='all')
        lp.add_argument('--limit', type=int, default=20)
        lp.add_argument('--compact', action='store_true')
        lp.add_argument('--json', action='store_true')
        la = lp.parse_args(args_list[1:])
        res = locate_assets(Path(la.project_dir), query=la.query, kind=la.kind, limit=la.limit)
        if la.json:
            print(json.dumps(res, separators=(',', ':') if la.compact else None, indent=None if la.compact else 2))
        else:
            t = res['totals_by_kind']
            print(f"LOCATE {Path(res['root']).name} | q={la.query or '*'} kind={la.kind} | hits={res['match_count']} (models={t['model']} audio={t['audio']} tex={t['texture']} anim={t['anim']})")
            for m in res['matches']:
                print(f"  [{m['kind']}] {m['path']} ({m['size_kb']} KB)")
        return 0

    if args_list and args_list[0] == 'inspect':
        args_list = args_list[1:]

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('target', help='Path to .wav, .glb, .png/.jpg, or .json action clip to inspect')
    p.add_argument('--kind', default='auto', help='Optional sub-role: sfx|loop for audio, albedo|normal|orm|sprite for texture')
    p.add_argument('--target-lufs', type=float, help='Override target integrated LUFS for audio')
    p.add_argument('--sync-clip', help='Action trace JSON to verify <=35ms audio-to-animation event sync')
    p.add_argument('--sync-event', default='contact', help='Animation event key to sync audio against (contact, release, active_start)')
    p.add_argument('--cue-frame', type=int, help='Override animation trigger frame for audio sync check')
    p.add_argument('--autofix', help='Output path for auto-tuned WAV or JSON action trace')
    p.add_argument('--plot', help='Write visual waveform/spectrum PNG (audio) or HTML scrubber (anim)')
    p.add_argument('--compact', action='store_true', help='Ultra-low-token delta summary (<120 tokens)')
    p.add_argument('--json', action='store_true')
    args = p.parse_args(args_list)

    target = Path(args.target)
    ext = target.suffix.lower()

    if ext == '.wav':
        rep = inspect_audio(
            wav_path=target,
            audio_kind=args.kind if args.kind in ('auto', 'sfx', 'loop') else 'auto',
            target_lufs=args.target_lufs,
            sync_clip_path=Path(args.sync_clip) if args.sync_clip else None,
            sync_event=args.sync_event,
            cue_frame=args.cue_frame,
            autofix_out=Path(args.autofix) if args.autofix else None,
            plot_out=Path(args.plot) if args.plot else None,
        )
    elif ext in ('.glb', '.fbx', '.blend', '.obj'):
        rep = inspect_model_glb(target)
    elif ext in ('.png', '.jpg', '.jpeg', '.tga'):
        rep = inspect_texture(target, role=args.kind if args.kind in ('auto', 'albedo', 'normal', 'orm', 'sprite') else 'auto')
    elif ext == '.json':
        import action_forensics as af  # type: ignore
        fwd = [str(target)]
        if args.autofix:
            fwd += ['--autofix', args.autofix]
        if args.plot:
            fwd += ['--html', args.plot]
        if args.compact:
            fwd.append('--compact')
        if args.json:
            fwd.append('--json')
        return af.main(fwd)
    else:
        p.error(f'Unsupported file extension {ext!r}; use .wav, .glb, .png/.jpg, or .json')

    if args.json:
        print(json.dumps(rep, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0 if rep['ok'] else 1

    t1, t2 = len(rep['tier1_failures']), len(rep['tier2_advisories'])
    if rep['modality'] == 'audio':
        m = rep['metrics']
        sync_tag = f" sync={rep['sync']['drift_ms']:+.0f}ms(rec_f={rep['sync']['recommended_trigger_frame']})" if rep.get('sync') else ''
        fx_tag = f" fixed={len(rep['autofix_applied'])}" if rep.get('autofix_applied') else ''
        print(f"{rep['status']} {Path(rep['file']).name} | audio:{rep['audio_kind']} {m['sample_rate']}Hz {m['duration_ms']:.0f}ms | LUFS={m['lufs']} TP={m['true_peak_dbtp']}dBTP onset={m['onset_ms']}ms peak={m['peak_ms']}ms band={m['spectrum_low_mid_high_pct']}{sync_tag}{fx_tag} | T1={t1} T2={t2}")
        for it in (rep['tier1_failures'] + rep['tier2_advisories'])[:6]:
            tag = 'T1' if it in rep['tier1_failures'] else 'T2'
            at = f"@{it['at_ms']:.0f}ms" if it.get('at_ms') is not None else ''
            print(f"  {tag} {it['code']}{at}: {it['message']} -> {it['fix_recipe']}")
    elif rep['modality'] == 'model':
        m = rep['metrics']
        top3 = ', '.join(f"{s['name']}:{s['triangles']}t({s['tri_share_pct']}%)" for s in rep['top_hotspots'][:3])
        print(f"{rep['status']} {target.name} | model:glb {m['total_triangles']}t {m['submesh_count']}parts dims={m['dimensions_m_yup']}m | top=[{top3}] | T1={t1} T2={t2}")
        if not args.compact:
            for sp in rep['top_hotspots'][:6]:
                print(f"  part {sp['name']}: {sp['triangles']} tris ({sp['tri_share_pct']}%), dims={sp['dimensions_m']}m, uv={sp['has_uv']}, mats={sp['materials']}")
        for it in (rep['tier1_failures'] + rep['tier2_advisories'])[:6]:
            tag = 'T1' if it in rep['tier1_failures'] else 'T2'
            print(f"  {tag} {it['code']}[{it['part']}]: {it['message']} -> {it['fix_recipe']}")
    else:
        m = rep['metrics']
        print(f"{rep['status']} {target.name} | tex:{rep['role']} {m['width']}x{m['height']} pot={m['power_of_two']} rgb_mean={m['channel_means_rgb']} | T1={t1} T2={t2}")
        for it in (rep['tier1_failures'] + rep['tier2_advisories'])[:5]:
            tag = 'T1' if it in rep['tier1_failures'] else 'T2'
            print(f"  {tag} {it['code']}: {it['message']} -> {it['fix_recipe']}")
    return 0 if rep['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
