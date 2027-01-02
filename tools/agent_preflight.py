#!/usr/bin/env python3
"""One-command fast Agent Preflight & Error-Prevention Runner (`git gdk preflight`).

Chains 3D mesh engine_gate + 4-panel silhouette/style gate + numbered frame contact sheet
+ multi-archetype action forensics (with optional `--autofix` and `--html` scrubber) in < 1s,
emitting a single prioritized `next_fixes` checklist so agents fix issues on the first iteration.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import action_forensics  # type: ignore
import asset_inspector  # type: ignore
import silhouette_gate  # type: ignore


def build_frame_strip_sheet(frame_files: list[Path], out_png: Path, title: str) -> Path:
    """Stitch numbered animation frames + a final 3-pose onion-skin composite panel in <25ms."""
    from PIL import Image, ImageDraw
    import numpy as np

    imgs = [Image.open(fp).convert('RGBA') for fp in frame_files]
    w, h = imgs[0].size

    # Build 3-pose onion-skin composite from early / mid / impact frames
    picks = [imgs[0], imgs[len(imgs) // 2], imgs[-2 if len(imgs) >= 3 else -1]]
    tints = [(96, 165, 250, 0.34), (251, 146, 60, 0.52), (248, 250, 252, 0.90)]
    onion = Image.new('RGBA', (w, h), (22, 27, 38, 255))
    for im_p, (tr, tg, tb, op) in zip(picks, tints):
        arr = np.asarray(im_p.resize((w, h), resample=Image.Resampling.NEAREST), dtype=np.float32).copy()
        if op < 0.85:
            arr[..., 0] = 0.45 * arr[..., 0] + 0.55 * tr
            arr[..., 1] = 0.45 * arr[..., 1] + 0.55 * tg
            arr[..., 2] = 0.45 * arr[..., 2] + 0.55 * tb
        arr[..., 3] *= op
        onion = Image.alpha_composite(onion, Image.fromarray(arr.astype(np.uint8), mode='RGBA'))

    panels = [(fp.stem, im) for fp, im in zip(frame_files, imgs)] + [('onion_skin_3pose', onion)]
    cols = min(4, len(panels))
    rows = (len(panels) + cols - 1) // cols
    pad, head_h = 10, 28
    sheet = Image.new('RGBA', (pad + cols * (w + pad), head_h + rows * (h + 24 + pad)), (14, 18, 25, 255))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 6), f'{title} · Sequence Strip & 3-Pose Onion-Skin', fill=(226, 232, 240))

    yy, xx = np.indices((h, w))
    chk_mask = ((yy // 14) + (xx // 14)) % 2 == 0
    bg_arr = np.zeros((h, w, 4), dtype=np.uint8)
    bg_arr[chk_mask] = (38, 44, 58, 255)
    bg_arr[~chk_mask] = (48, 55, 72, 255)
    checker = Image.fromarray(bg_arr, mode='RGBA')

    for idx, (lbl, pim) in enumerate(panels):
        r_i, c_i = divmod(idx, cols)
        px = pad + c_i * (w + pad)
        py = head_h + r_i * (h + 24 + pad)
        pim_fit = pim.resize((w, h), resample=Image.Resampling.NEAREST)
        cell = pim_fit if lbl == 'onion_skin_3pose' else Image.alpha_composite(checker, pim_fit)
        sheet.paste(cell, (px, py))
        dr.rectangle([px - 1, py - 1, px + w, py + h], outline=(64, 74, 90))
        dr.text((px + 4, py + h + 4), f'{idx + 1}. {lbl}', fill=(148, 163, 184))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(out_png, format='PNG')
    return out_png


def run_preflight(
    name: str,
    out_dir: Path,
    render_path: Path | None = None,
    glb_path: Path | None = None,
    frames_dir: Path | None = None,
    clip_path: Path | None = None,
    audio_path: Path | None = None,
    sync_event: str = 'contact',
    visual_style: str = 'pixel_hd2d',
    motion_style: str | None = None,
    archetypes: list[str] | None = None,
    forbid_black_outline: bool = False,
    outline_hex: str | None = None,
    accent_hex: str | None = None,
    forbid_accents: list[str] | None = None,
    key_light: str = 'upper_left',
    autofix: bool = False,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    next_fixes: list[dict[str, Any]] = []
    outputs: dict[str, str] = {}
    visual_rep = None
    model_rep = None
    action_rep = None
    audio_rep = None

    given = {'render': render_path, 'glb': glb_path, 'frames-dir': frames_dir, 'clip': clip_path, 'audio': audio_path}
    for option, path in given.items():
        if path is None:
            continue
        usable = any(path.glob('*.png')) if option == 'frames-dir' and path.is_dir() else path.is_file() and option != 'frames-dir'
        if not usable:
            wanted = 'a folder with .png frames' if option == 'frames-dir' else 'a file'
            next_fixes.append({'priority': 'P0_TIER1_INPUT', 'code': f'missing_{option}', 'problem': f'--{option} {path.name} is not {wanted}, so nothing in it was checked', 'fix': 'Correct the path or export the file, then run again.'})
    missing = {f['code'].removeprefix('missing_') for f in next_fixes}
    render_path, glb_path, frames_dir, clip_path, audio_path = (None if o in missing else p for o, p in given.items())

    if render_path is not None:
        proof_png = out_dir / f'{name}_proof_4panel.png'
        visual_rep = silhouette_gate.analyze_visual(
            image_path=render_path,
            visual_style=visual_style,
            forbid_black_outline=forbid_black_outline,
            outline_hex=outline_hex,
            accent_hex=accent_hex,
            forbid_accents=forbid_accents,
            key_light=key_light,
            glb_path=glb_path,
            proof_out=proof_png,
            title=name,
        )
        outputs['proof_sheet'] = str(proof_png)
        for it in visual_rep['tier1_failures']:
            next_fixes.append({'priority': 'P0_TIER1_VISUAL', 'code': it['code'], 'problem': it['message'], 'fix': it['fix_recipe']})
        for it in visual_rep['tier2_advisories']:
            next_fixes.append({'priority': 'P1_TIER2_VISUAL', 'code': it['code'], 'problem': it['message'], 'fix': it['fix_recipe']})
    elif glb_path is not None:
        glb_rep = silhouette_gate.audit_glb_readonly(
            glb_path,
            style_profile=silhouette_gate.VISUAL_STYLES[visual_style]['style_profile'],
        )
        visual_rep = {'ok': len(glb_rep['tier1_failures']) == 0, 'glb': glb_rep, 'tier1_failures': glb_rep['tier1_failures'], 'tier2_advisories': []}
        for fail in glb_rep['tier1_failures']:
            next_fixes.append({
                'priority': 'P0_TIER1_GLB',
                'code': f"glb_{fail['check']}",
                'problem': f"{fail['actual']} (expected {fail['expected']})",
                'fix': 'Apply rotation & scale in Blender, verify meter units, and recalculate normals outside.',
            })

    if glb_path is not None and glb_path.is_file():
        model_rep = asset_inspector.inspect_model_glb(glb_path)
        for it in model_rep['tier1_failures']:
            if not any(existing['code'].endswith(it['code']) for existing in next_fixes):
                next_fixes.append({'priority': 'P0_TIER1_MODEL', 'code': f"{it['code']}[{it['part']}]", 'problem': it['message'], 'fix': it['fix_recipe']})
        for it in model_rep['tier2_advisories']:
            next_fixes.append({'priority': 'P1_TIER2_MODEL', 'code': f"{it['code']}[{it['part']}]", 'problem': it['message'], 'fix': it['fix_recipe']})

    if frames_dir is not None and frames_dir.is_dir():
        frame_files = sorted(frames_dir.glob('*.png'))
        if frame_files:
            sheet_png = out_dir / f'{name}_contact_sheet.png'
            build_frame_strip_sheet(frame_files, sheet_png, title=name)
            outputs['contact_sheet'] = str(sheet_png)

    if clip_path is not None:
        clip_data = json.loads(clip_path.read_text(encoding='utf-8'))
        applied: list[str] = []
        if autofix:
            clip_data, applied = action_forensics.autofix_clip(clip_data, motion_style=motion_style, archetypes_override=archetypes)
            fixed_json = out_dir / f'{name}_autofixed_clip.json'
            fixed_json.write_text(json.dumps(clip_data, indent=2), encoding='utf-8')
            outputs['autofixed_clip'] = str(fixed_json)

        action_rep = action_forensics.analyze_clip(clip_data, motion_style=motion_style, archetypes_override=archetypes)
        if applied:
            action_rep['autofix_applied'] = applied
        html_path = out_dir / f'{name}_forensics.html'
        frame_imgs: dict[int, str | Path] = {}
        if frames_dir is not None and frames_dir.is_dir():
            for idx, fp in enumerate(sorted(frames_dir.glob('*.png'))):
                frame_imgs[idx] = fp
        action_forensics.render_html_report(clip_data, action_rep, html_path, title=f'{name} · Action Forensics', frame_images=frame_imgs or None)
        outputs['forensics_html'] = str(html_path)

        for it in action_rep['tier1_failures']:
            loc = f" (frame {it['frame']})" if it['frame'] is not None else ''
            next_fixes.append({'priority': 'P0_TIER1_ACTION', 'code': it['code'], 'problem': it['message'] + loc, 'fix': it['fix_recipe']})
        for it in action_rep['tier2_advisories']:
            loc = f" (frame {it['frame']})" if it['frame'] is not None else ''
            next_fixes.append({'priority': 'P1_TIER2_ACTION', 'code': it['code'], 'problem': it['message'] + loc, 'fix': it['fix_recipe']})

    if audio_path is not None and audio_path.is_file():
        audio_plot = out_dir / f'{name}_audio_forensics.png'
        autofix_wav = (out_dir / f'{name}_autofixed.wav') if autofix else None
        effective_clip = Path(outputs['autofixed_clip']) if 'autofixed_clip' in outputs else clip_path
        audio_rep = asset_inspector.inspect_audio(
            wav_path=audio_path,
            sync_clip_path=effective_clip,
            sync_event=sync_event,
            autofix_out=autofix_wav,
            plot_out=audio_plot,
        )
        outputs['audio_card'] = str(audio_plot)
        if autofix_wav is not None and autofix_wav.is_file():
            outputs['autofixed_audio'] = str(autofix_wav)
        for it in audio_rep['tier1_failures']:
            at = f" (@{it['at_ms']:.0f}ms)" if it.get('at_ms') is not None else ''
            next_fixes.append({'priority': 'P0_TIER1_AUDIO', 'code': it['code'], 'problem': it['message'] + at, 'fix': it['fix_recipe']})
        for it in audio_rep['tier2_advisories']:
            at = f" (@{it['at_ms']:.0f}ms)" if it.get('at_ms') is not None else ''
            next_fixes.append({'priority': 'P1_TIER2_AUDIO', 'code': it['code'], 'problem': it['message'] + at, 'fix': it['fix_recipe']})

    if not any((visual_rep, model_rep, action_rep, audio_rep)) and not next_fixes:
        next_fixes.append({'priority': 'P0_TIER1_INPUT', 'code': 'nothing_checked', 'problem': 'No check ran: pictures alone make a contact sheet, not a grade', 'fix': 'Add --render, --glb, --clip or --audio.'})
    tier1_blocking = [f for f in next_fixes if f['priority'].startswith('P0_')]
    ok = len(tier1_blocking) == 0
    report = {
        'ok': ok,
        'status': 'PASS' if ok and not next_fixes else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'asset': name,
        'outputs': outputs,
        'next_fixes': next_fixes,
        'visual': visual_rep,
        'model': model_rep,
        'action': action_rep,
        'audio': audio_rep,
    }
    summary_json = out_dir / f'{name}_preflight.json'
    summary_json.write_text(json.dumps(report, indent=2), encoding='utf-8')
    outputs['preflight_json'] = str(summary_json)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True, help='Asset or character/action identifier (e.g. SM_Trial_Mage)')
    parser.add_argument('--out-dir', required=True, help='Directory for proof sheet, contact sheet, HTML scrubber, and JSON')
    parser.add_argument('--render', help='Path to hero RGBA cutout PNG')
    parser.add_argument('--glb', help='Path to exported .glb mesh')
    parser.add_argument('--frames-dir', help='Optional directory of rendered sequence PNGs for contact sheet & HTML scrubber')
    parser.add_argument('--clip', help='Optional action trace JSON for multi-archetype forensics')
    parser.add_argument('--audio', help='Optional .wav sound effect or loop to inspect and sync against --clip')
    parser.add_argument('--sync-event', default='contact', help='Animation event key to sync --audio against (contact, release, active_start)')
    parser.add_argument('--visual-style', choices=sorted(silhouette_gate.VISUAL_STYLES), default='pixel_hd2d')
    parser.add_argument('--motion-style', choices=sorted(action_forensics.MOTION_STYLES))
    parser.add_argument('--archetype', dest='archetypes', nargs='+', choices=action_forensics.ARCHETYPES)
    parser.add_argument('--forbid-black-outline', action='store_true')
    parser.add_argument('--outline-hex')
    parser.add_argument('--accent')
    parser.add_argument('--forbid-accents', nargs='+', default=[])
    parser.add_argument('--key-light', choices=silhouette_gate.KEY_LIGHTS, default='upper_left')
    parser.add_argument('--autofix', action='store_true', help='Auto-repair fixable mechanical action & audio faults before grading')
    parser.add_argument('--compact', action='store_true', help='Ultra-low-token delta output (<100 tokens; full details saved to preflight_json)')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    if not any((args.render, args.glb, args.clip, args.frames_dir, args.audio)):
        parser.error('Supply at least one of --render, --glb, --clip, --frames-dir, or --audio')

    rep = run_preflight(
        name=args.name,
        out_dir=Path(args.out_dir),
        render_path=Path(args.render) if args.render else None,
        glb_path=Path(args.glb) if args.glb else None,
        frames_dir=Path(args.frames_dir) if args.frames_dir else None,
        clip_path=Path(args.clip) if args.clip else None,
        audio_path=Path(args.audio) if args.audio else None,
        sync_event=args.sync_event,
        visual_style=args.visual_style,
        motion_style=args.motion_style,
        archetypes=args.archetypes,
        forbid_black_outline=args.forbid_black_outline,
        outline_hex=args.outline_hex,
        accent_hex=args.accent,
        forbid_accents=args.forbid_accents,
        key_light=args.key_light,
        autofix=args.autofix,
    )
    p0 = sum(1 for x in rep['next_fixes'] if x['priority'].startswith('P0_'))
    p1 = sum(1 for x in rep['next_fixes'] if x['priority'].startswith('P1_'))
    if args.json:
        out_p = {'ok': rep['ok'], 'status': rep['status'], 'asset': rep['asset'], 'p0': p0, 'p1': p1, 'outputs': rep['outputs'], 'next_fixes': rep['next_fixes'][:6]} if args.compact else rep
        print(json.dumps(out_p, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
    elif args.compact:
        print(f"{rep['status']} {rep['asset']} | P0={p0} P1={p1} | json={rep['outputs'].get('preflight_json', '')}")
        for fx in rep['next_fixes'][:6]:
            print(f"  {fx['priority'][:2]} {fx['code']}: {fx['problem']} -> {fx['fix']}")
    else:
        print(f"[{rep['status']}] Preflight {rep['asset']} | Blocking={p0} | Advisories={p1}")
        for k, v in rep['outputs'].items():
            print(f'  {k}: {v}')
        if not rep['next_fixes']:
            print('  Zero fixes needed — ready for staging or human review.')
        else:
            print('  Prioritized Agent Fix Queue:')
            for idx, fx in enumerate(rep['next_fixes'], 1):
                print(f"    {idx}. [{fx['priority']} · {fx['code']}] {fx['problem']}")
                print(f"       -> {fx['fix']}")
    return 0 if rep['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
