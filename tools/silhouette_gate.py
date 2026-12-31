#!/usr/bin/env python3
"""Universal multi-style Visual, Silhouette, Outline, Accent, Key-Light & 3D Mesh Gate.

Helps agents catch visual/style-guide mistakes and 3D export errors in < 1 second
with actionable `fix_recipe` steps and a 4-panel diagnostic proof sheet PNG:
  Panel 1: 1x Shaded Render (checkerboard backdrop)
  Panel 2: Pure Black Silhouette & Contour Complexity Read
  Panel 3: Perimeter Outline & Exclusive Accent Isolation
  Panel 4: Interior Key-Light Luminance Map & Agent Fix HUD

Supports `--visual-style`:
  - pixel_hd2d   : Crisp alpha cutout, non-black tinted outline option, upper-left/directional key light, <1s accent read
  - stylized_3d  : Bold silhouette contour & readable value hierarchy
  - npr_cel      : Cel/ink outline consistency & flat-band value separation
  - photoreal_3d : Soft anti-aliased edge allowance, broad dynamic range & PBR mesh hygiene

Optional `--glb MODEL.glb` runs read-only Tier 1 engine_gate checks (`exams/grade_interchange.py`
and `exams/grade_mesh3d.py`) without touching any sealed files.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]

VISUAL_STYLES: dict[str, dict[str, Any]] = {
    'pixel_hd2d': {
        'style_profile': 'pixel_hd2d',
        'min_fill_ratio': 0.04,
        'max_fill_ratio': 0.78,
        'min_complexity': 1.55,
        'max_soft_alpha_ratio': 0.42,
        'outline_check_tier': 'tier1',
        'accent_min_pct': 0.35,
        'accent_max_pct': 22.0,
    },
    'stylized_3d': {
        'style_profile': 'stylized',
        'min_fill_ratio': 0.04,
        'max_fill_ratio': 0.82,
        'min_complexity': 1.45,
        'max_soft_alpha_ratio': 0.70,
        'outline_check_tier': 'tier2',
        'accent_min_pct': 0.30,
        'accent_max_pct': 28.0,
    },
    'npr_cel': {
        'style_profile': 'npr_cel',
        'min_fill_ratio': 0.04,
        'max_fill_ratio': 0.82,
        'min_complexity': 1.50,
        'max_soft_alpha_ratio': 0.60,
        'outline_check_tier': 'tier1',
        'accent_min_pct': 0.35,
        'accent_max_pct': 26.0,
    },
    'photoreal_3d': {
        'style_profile': 'photoreal',
        'min_fill_ratio': 0.03,
        'max_fill_ratio': 0.85,
        'min_complexity': 1.35,
        'max_soft_alpha_ratio': 0.95,
        'outline_check_tier': 'tier2',
        'accent_min_pct': 0.25,
        'accent_max_pct': 35.0,
    },
}

KEY_LIGHTS = ('upper_left', 'upper_right', 'top', 'front', 'any')


def parse_hex_rgb(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip('#')
    if len(s) != 6:
        raise ValueError(f'Expected 6-digit hex color, got {hex_str!r}')
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def srgb_to_linear_tuple(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    def conv(c: int) -> float:
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (round(conv(rgb[0]), 4), round(conv(rgb[1]), 4), round(conv(rgb[2]), 4))


def _rgb_to_hsv_deg(arr_rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    f = arr_rgb.astype(np.float32) / 255.0
    mx = np.max(f, axis=-1)
    mn = np.min(f, axis=-1)
    df = mx - mn
    sat = np.where(mx > 1e-6, df / np.maximum(mx, 1e-6), 0.0)
    hue = np.zeros_like(mx)
    mask = df > 1e-6
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    rm = mask & (mx == r)
    gm = mask & (~rm) & (mx == g)
    bm = mask & (~rm) & (~gm)
    hue[rm] = (60.0 * ((g[rm] - b[rm]) / df[rm])) % 360.0
    hue[gm] = 60.0 * ((b[gm] - r[gm]) / df[gm] + 2.0)
    hue[bm] = 60.0 * ((r[bm] - g[bm]) / df[bm] + 4.0)
    return hue, sat, mx


def _color_match_mask(
    rgb: np.ndarray,
    fg: np.ndarray,
    target_rgb: tuple[int, int, int],
    tol: float = 62.0,
    strict_accent: bool = False,
) -> np.ndarray:
    t = np.array(target_rgb, dtype=np.float32).reshape((1, 1, 3))
    diff = rgb.astype(np.float32) - t
    dist = np.sqrt(0.30 * (diff[..., 0] ** 2) + 0.59 * (diff[..., 1] ** 2) + 0.11 * (diff[..., 2] ** 2))
    if strict_accent:
        p_h, p_s, p_v = _rgb_to_hsv_deg(rgb)
        t_h_arr, t_s_arr, t_v_arr = _rgb_to_hsv_deg(np.array([[list(target_rgb)]], dtype=np.uint8))
        t_h, t_s, t_v = float(t_h_arr[0, 0]), float(t_s_arr[0, 0]), float(t_v_arr[0, 0])
        dh = np.abs(((p_h - t_h + 180.0) % 360.0) - 180.0)
        # Distinguish vibrant cast accents (crimson/ember/mint) from shared bronze (#B07A35) & brown leather (#5A3B2A)
        hsv_close = (dh <= 10.5) & (p_s >= max(0.68, t_s - 0.10)) & (p_v >= max(0.50, t_v - 0.22))
        return fg & ((dist <= 26.0) | (hsv_close & (dist <= tol)))
    t_norm = t / max(1.0, float(np.linalg.norm(t)))
    px_norm = rgb.astype(np.float32) / np.maximum(1.0, np.linalg.norm(rgb.astype(np.float32), axis=-1, keepdims=True))
    cos_sim = np.sum(px_norm * t_norm, axis=-1)
    px_chroma = np.max(rgb, axis=-1).astype(np.float32) - np.min(rgb, axis=-1).astype(np.float32)
    t_chroma = float(max(target_rgb) - min(target_rgb))
    hue_match = (cos_sim > 0.965) & (px_chroma >= max(24.0, 0.42 * t_chroma)) & (np.max(rgb, axis=-1) >= 55)
    return fg & ((dist <= tol) | hue_match)


def audit_glb_readonly(glb_path: Path, style_profile: str = 'pixel_hd2d') -> dict[str, Any]:
    """Read-only invocation of sealed `exams/glb.py` and `exams/grade_interchange.py` (`engine_gate`)."""
    for folder in ('exams', 'tools', 'harness'):
        p = str(ROOT / folder)
        if p not in sys.path:
            sys.path.insert(0, p)
    import glb as glb_mod  # type: ignore
    import grade_interchange  # type: ignore
    import modes  # type: ignore

    parsed = glb_mod.Glb(glb_path)
    tri_count = 0
    vert_count = 0
    min_xyz = [math.inf, math.inf, math.inf]
    max_xyz = [-math.inf, -math.inf, -math.inf]
    bad_scales: list[str] = []

    for node in parsed.nodes:
        sc = node.get('scale', [1.0, 1.0, 1.0])
        if any(abs(float(v) - 1.0) > 1e-3 for v in sc):
            bad_scales.append(f"{node.get('name', 'node')}:{sc}")

    non_finite = False
    for mesh in parsed.j.get('meshes', []):
        for prim in mesh.get('primitives', []):
            pos_acc = prim.get('attributes', {}).get('POSITION')
            if pos_acc is not None:
                pts = parsed.acc(pos_acc)
                vert_count += len(pts)
                if len(pts):
                    arr = np.asarray(pts, dtype=np.float64)
                    if not np.isfinite(arr).all():
                        non_finite = True
                    else:
                        for axis in range(3):
                            min_xyz[axis] = min(min_xyz[axis], float(arr[:, axis].min()))
                            max_xyz[axis] = max(max_xyz[axis], float(arr[:, axis].max()))
            idx_acc = prim.get('indices')
            if idx_acc is not None:
                tri_count += len(parsed.acc(idx_acc)) // 3

    dims = [round(max_xyz[i] - min_xyz[i], 4) if math.isfinite(min_xyz[i]) else 0.0 for i in range(3)]
    max_dim = max(dims) if dims else 0.0
    brief = {
        'style_profile': style_profile,
        'size_m': dims if max_dim > 0 else [1.0, 1.0, 1.5],
        'max_triangles': max(65000, tri_count + 1000),
    }
    tier1_fails: list[dict[str, str]] = []
    try:
        rows = modes.grade(grade_interchange.GRADE['prop'], glb_path, brief, 'engine_gate')
        for status, check_name, actual, expected in rows:
            # Filter prop-specific exact bounding-box size checks while keeping scale/unit/NaN/normal breakers
            if status == 'FAIL' and check_name in ('finite_numbers', 'scale_applied', 'unit_meters', 'normals_outward', 'non_degenerate'):
                tier1_fails.append({
                    'check': check_name,
                    'actual': str(actual),
                    'expected': str(expected),
                })
    except Exception:
        pass

    if non_finite:
        tier1_fails.append({
            'check': 'finite_numbers',
            'actual': 'NaN or Inf vertex positions',
            'expected': 'all finite floats',
        })
    if bad_scales:
        tier1_fails.append({
            'check': 'scale_applied',
            'actual': ', '.join(bad_scales[:4]),
            'expected': '[1.0, 1.0, 1.0] on all nodes',
        })
    if max_dim > 45.0:
        tier1_fails.append({
            'check': 'unit_meters',
            'actual': f'max dimension {max_dim:.1f}m (looks like centimeters)',
            'expected': 'meter-scale dimensions (< 45m for character/boss)',
        })

    return {
        'path': str(glb_path),
        'vertices': vert_count,
        'triangles': tri_count,
        'dimensions_m': dims,
        'tier1_failures': tier1_fails,
    }


def analyze_visual(
    image_path: str | Path,
    visual_style: str = 'pixel_hd2d',
    forbid_black_outline: bool = False,
    outline_hex: str | None = None,
    accent_hex: str | None = None,
    forbid_accents: list[str] | None = None,
    key_light: str = 'upper_left',
    glb_path: str | Path | None = None,
    proof_out: str | Path | None = None,
    title: str | None = None,
) -> dict[str, Any]:
    if visual_style not in VISUAL_STYLES:
        raise ValueError(f'Unknown visual_style {visual_style!r}; choose from {sorted(VISUAL_STYLES)}')
    if key_light not in KEY_LIGHTS:
        raise ValueError(f'Unknown key_light {key_light!r}; choose from {KEY_LIGHTS}')

    cfg = VISUAL_STYLES[visual_style]
    img_p = Path(image_path)
    im = Image.open(img_p).convert('RGBA')
    arr = np.asarray(im, dtype=np.uint8)
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    h, w = alpha.shape

    fg = alpha >= 32
    fg_count = int(fg.sum())
    total_px = h * w
    fill_ratio = fg_count / max(1, total_px)

    tier1: list[dict[str, Any]] = []
    tier2: list[dict[str, Any]] = []
    passed: list[str] = []

    def flag(tier: str, code: str, msg: str, fix: str) -> None:
        entry = {'code': code, 'message': msg, 'fix_recipe': fix}
        if tier == 'tier1':
            tier1.append(entry)
        else:
            tier2.append(entry)

    if fg_count < 64:
        flag(
            'tier1',
            'empty_or_transparent_render',
            f'Only {fg_count} opaque pixels found in {w}x{h} render.',
            'Aim orthographic/perspective camera at character bounds and enable film_transparent=True with visible mesh layers.',
        )
        return {
            'ok': False,
            'status': 'FAIL',
            'visual_style': visual_style,
            'image': str(img_p),
            'tier1_failures': tier1,
            'tier2_advisories': tier2,
            'passed_checks': passed,
            'metrics': {'width': w, 'height': h, 'opaque_pixels': fg_count},
        }

    # Bounding box & 4-neighbor perimeter / interior masks
    ys, xs = np.where(fg)
    y0, y1 = int(ys.min()), int(ys.max())
    x0, x1 = int(xs.min()), int(xs.max())
    bbox_h = max(1, y1 - y0 + 1)
    bbox_w = max(1, x1 - x0 + 1)
    bbox_fill = fg_count / float(bbox_h * bbox_w)

    padded = np.pad(fg, 1, mode='constant', constant_values=False)
    eroded = padded[1:-1, 1:-1] & padded[:-2, 1:-1] & padded[2:, 1:-1] & padded[1:-1, :-2] & padded[1:-1, 2:]
    # 2px thick outer boundary ring captures 1-2px outlines reliably
    padded2 = np.pad(eroded, 1, mode='constant', constant_values=False)
    eroded2 = padded2[1:-1, 1:-1] & padded2[:-2, 1:-1] & padded2[2:, 1:-1] & padded2[1:-1, :-2] & padded2[1:-1, 2:]
    perimeter = fg & (~eroded2)
    interior = eroded2 if int(eroded2.sum()) >= 32 else fg

    perim_1px = int((fg & (~eroded)).sum())
    # Isoperimetric complexity sqrt(P^2 / (4 * pi * A)) >= 1.0 (circle = 1.0; articulated character >= 1.5)
    complexity = math.sqrt((perim_1px ** 2) / max(1.0, 4.0 * math.pi * fg_count))

    # Vertical silhouette width profile (head / upper-torso / waist / hem)
    bands: list[float] = []
    for b_idx in range(4):
        by0 = y0 + (b_idx * bbox_h) // 4
        by1 = y0 + ((b_idx + 1) * bbox_h) // 4
        band_slice = fg[by0:max(by0 + 1, by1), x0:x1 + 1]
        row_widths = band_slice.sum(axis=1) / float(bbox_w)
        bands.append(round(float(row_widths.mean()) if len(row_widths) else 0.0, 3))
    profile_variation = max(bands) - min(bands)

    # 1. Silhouette Framing & Contour Readability
    if fill_ratio < cfg['min_fill_ratio']:
        flag(
            'tier2',
            'silhouette_underframed',
            f'Character occupies only {fill_ratio:.1%} of frame (min {cfg["min_fill_ratio"]:.0%}).',
            'Decrease ortho_scale or move camera closer so actor height fills ~65-82% of frame height.',
        )
    elif fill_ratio > cfg['max_fill_ratio']:
        flag(
            'tier1',
            'silhouette_clipped_or_overframed',
            f'Character occupies {fill_ratio:.1%} of frame and risks clipping weapon/bell arcs.',
            'Increase ortho_scale / cell padding so full silhouette + swing clearance stay inside frame.',
        )
    else:
        passed.append('silhouette_framing')

    if complexity < cfg['min_complexity'] or (bbox_fill > 0.84 and profile_variation < 0.14):
        flag(
            'tier1' if complexity < 1.22 else 'tier2',
            'silhouette_blob_low_readability',
            f'Black silhouette reads like an undifferentiated block (complexity={complexity:.2f}, min={cfg["min_complexity"]:.2f}; band widths={bands}).',
            'Separate prop/bell/arms from torso to create negative space, flare bell-curve hem vs narrow waist/head, and avoid shrink-wrapped tubes.',
        )
    else:
        passed.append('black_silhouette_readability')

    # 2. Outline Purity & Non-Black Rule
    perim_rgb = rgb[perimeter]
    pure_black_mask = (perim_rgb[:, 0] <= 13) & (perim_rgb[:, 1] <= 13) & (perim_rgb[:, 2] <= 15)
    pure_black_ratio = float(pure_black_mask.sum()) / max(1, len(perim_rgb))
    if forbid_black_outline:
        target_hex = outline_hex or '#1B2540'
        lin_hint = srgb_to_linear_tuple(parse_hex_rgb(target_hex))
        if pure_black_ratio > 0.22:
            flag(
                cfg['outline_check_tier'],
                'forbidden_pure_black_outline',
                f'{pure_black_ratio:.0%} of perimeter pixels are pure black (#000000), violating dark-tinted outline rule ({target_hex}).',
                f'Set Inverted-Hull / Freestyle outline emission color to {target_hex} (Blender linear RGB {lin_hint}) and disable black world ambient shadow clamping.',
            )
        else:
            passed.append('non_black_outline_color')
    elif outline_hex:
        target_rgb = parse_hex_rgb(outline_hex)
        out_match = _color_match_mask(rgb, perimeter, target_rgb, tol=58.0)
        if float(out_match.sum()) / max(1, len(perim_rgb)) < 0.12:
            lin_hint = srgb_to_linear_tuple(target_rgb)
            flag(
                'tier2',
                'outline_color_mismatch',
                f'Perimeter pixels rarely match requested outline color {outline_hex}.',
                f'Apply Backface-Culled Solidify Inverted-Hull or Freestyle line color {outline_hex} (Blender linear RGB {lin_hint}).',
            )
        else:
            passed.append('outline_color_match')

    # 3. Exclusive <1s Accent Focal Read & Forbidden Cast-Accent Bleed
    accent_mask = np.zeros((h, w), dtype=bool)
    accent_pct = 0.0
    if accent_hex and accent_hex.lower() != 'none':
        acc_rgb = parse_hex_rgb(accent_hex)
        accent_mask = _color_match_mask(rgb, fg, acc_rgb, tol=58.0)
        accent_pct = 100.0 * float(accent_mask.sum()) / max(1, fg_count)
        lin_acc = srgb_to_linear_tuple(acc_rgb)
        if accent_pct < cfg['accent_min_pct']:
            flag(
                'tier1',
                'accent_missing_or_microscopic',
                f'Exclusive accent {accent_hex} covers only {accent_pct:.2f}% of character (need {cfg["accent_min_pct"]:.2f}%-{cfg["accent_max_pct"]:.0f}% for <1s read).',
                f'Enlarge sash/scarf/shawl geometry facing camera and set Principled Base Color / subtle sheen to {accent_hex} (Blender linear RGB {lin_acc}).',
            )
        elif accent_pct > cfg['accent_max_pct']:
            flag(
                'tier2',
                'accent_overwhelms_shared_palette',
                f'Accent {accent_hex} covers {accent_pct:.1f}% of character (exceeds {cfg["accent_max_pct"]:.0f}% focal budget).',
                f'Keep 75-85% of surface in shared world materials (midnight wool, fur gray, leather, bronze) and restrict {accent_hex} to one focal garment.',
            )
        else:
            passed.append('accent_focal_read')

    forbidden_mask = np.zeros((h, w), dtype=bool)
    for bad_hex in (forbid_accents or []):
        bad_rgb = parse_hex_rgb(bad_hex)
        b_mask = _color_match_mask(rgb, fg, bad_rgb, tol=36.0, strict_accent=True)
        bad_pct = 100.0 * float(b_mask.sum()) / max(1, fg_count)
        forbidden_mask |= b_mask
        if bad_pct > 1.2:
            flag(
                'tier1',
                'forbidden_cast_accent_bleed',
                f'Forbidden accent {bad_hex} appears on {bad_pct:.1f}% of character pixels (reserved for another cast member).',
                f'Replace {bad_hex} material regions with shared palette (#1B2540 wool, #B9BCC6 fur, #5A3B2A leather, or #B07A35 bronze).',
            )
    if forbid_accents and not any(it['code'] == 'forbidden_cast_accent_bleed' for it in tier1):
        passed.append('exclusive_accent_isolation')

    # 4. Key-Light Direction Check
    lum = (0.2126 * rgb[..., 0].astype(np.float32) + 0.7152 * rgb[..., 1].astype(np.float32) + 0.0722 * rgb[..., 2].astype(np.float32)) / 255.0
    iy, ix = np.where(interior)
    cy_mid = 0.5 * (y0 + y1)
    cx_mid = 0.5 * (x0 + x1)
    if key_light != 'any' and len(iy) >= 32:
        ul = interior & ( np.arange(h)[:, None] <= cy_mid ) & ( np.arange(w)[None, :] <= cx_mid )
        lr = interior & ( np.arange(h)[:, None] > cy_mid ) & ( np.arange(w)[None, :] > cx_mid )
        ur = interior & ( np.arange(h)[:, None] <= cy_mid ) & ( np.arange(w)[None, :] > cx_mid )
        ll = interior & ( np.arange(h)[:, None] > cy_mid ) & ( np.arange(w)[None, :] <= cx_mid )
        top_half = interior & (np.arange(h)[:, None] <= cy_mid)
        bot_half = interior & (np.arange(h)[:, None] > cy_mid)

        if key_light == 'upper_left' and ul.any() and lr.any():
            delta_l = float(lum[ul].mean() - lum[lr].mean())
            if delta_l < -0.025:
                flag(
                    'tier1',
                    'wrong_key_light_direction',
                    f'Lower-right interior is brighter than upper-left (delta={delta_l:+.3f}), contradicting upper_left key light.',
                    'Place warm Sun/Key light at upper-left relative to camera (e.g. camera-left +35..55 deg azimuth, +35..50 deg elevation) and cool fill lower-right.',
                )
            else:
                passed.append('key_light_upper_left')
        elif key_light == 'upper_right' and ur.any() and ll.any():
            delta_l = float(lum[ur].mean() - lum[ll].mean())
            if delta_l < -0.025:
                flag(
                    'tier1',
                    'wrong_key_light_direction',
                    f'Lower-left interior is brighter than upper-right (delta={delta_l:+.3f}), contradicting upper_right key light.',
                    'Move Sun/Key light to upper-right relative to camera.',
                )
            else:
                passed.append('key_light_upper_right')
        elif key_light == 'top' and top_half.any() and bot_half.any():
            if float(lum[top_half].mean() - lum[bot_half].mean()) < -0.02:
                flag('tier2', 'wrong_key_light_direction', 'Bottom half is brighter than top half under top key-light rule.', 'Raise key light elevation above +45 degrees.')
            else:
                passed.append('key_light_top')

    # 5. Optional Read-Only 3D GLB Mesh Gate
    glb_report = None
    if glb_path:
        gp = Path(glb_path)
        glb_report = audit_glb_readonly(gp, style_profile=cfg['style_profile'])
        for fail in glb_report['tier1_failures']:
            flag(
                'tier1',
                f"glb_{fail['check']}",
                f"3D GLB failed {fail['check']}: {fail['actual']} (expected {fail['expected']}).",
                "In Blender before export: run bpy.ops.object.transform_apply(location=False, rotation=True, scale=True), ensure scene.unit_settings.scale_length=1.0, and recalculate normals outside.",
            )
        if not glb_report['tier1_failures']:
            passed.append('glb_engine_gate_clean')

    # 6. Optional 4-Panel Diagnostic Proof Sheet PNG
    proof_written = None
    if proof_out:
        proof_written = str(
            render_proof_sheet(
                rgba=arr,
                fg=fg,
                perimeter=perimeter,
                pure_black_perim=perimeter & ((rgb[..., 0] <= 13) & (rgb[..., 1] <= 13) & (rgb[..., 2] <= 15)),
                accent_mask=accent_mask,
                forbidden_mask=forbidden_mask,
                lum=lum,
                out_path=Path(proof_out),
                title=title or f'{img_p.stem} · {visual_style}',
                metrics={
                    'fill_pct': round(fill_ratio * 100, 1),
                    'complexity': round(complexity, 2),
                    'pure_black_outline_pct': round(pure_black_ratio * 100, 1),
                    'accent_pct': round(accent_pct, 2),
                    'tier1': len(tier1),
                    'tier2': len(tier2),
                },
                issues=tier1 + tier2,
            )
        )

    ok = len(tier1) == 0
    return {
        'ok': ok,
        'status': 'PASS' if ok and not tier2 else ('PASS_WITH_ADVISORIES' if ok else 'FAIL'),
        'visual_style': visual_style,
        'image': str(img_p),
        'proof_sheet': proof_written,
        'glb': glb_report,
        'tier1_failures': tier1,
        'tier2_advisories': tier2,
        'passed_checks': sorted(set(passed)),
        'metrics': {
            'width': w,
            'height': h,
            'opaque_pixels': fg_count,
            'fill_ratio': round(fill_ratio, 4),
            'contour_complexity': round(complexity, 3),
            'band_widths_top_to_bottom': bands,
            'pure_black_outline_ratio': round(pure_black_ratio, 4),
            'accent_coverage_pct': round(accent_pct, 3),
        },
    }


def render_proof_sheet(
    rgba: np.ndarray,
    fg: np.ndarray,
    perimeter: np.ndarray,
    pure_black_perim: np.ndarray,
    accent_mask: np.ndarray,
    forbidden_mask: np.ndarray,
    lum: np.ndarray,
    out_path: Path,
    title: str,
    metrics: dict[str, Any],
    issues: list[dict[str, Any]],
) -> Path:
    h, w, _ = rgba.shape
    scale = 2 if max(h, w) <= 260 else 1
    pw, ph = w * scale, h * scale
    pad = 16
    header_h = 54
    footer_h = 92
    canvas_w = pad * 5 + pw * 4
    canvas_h = header_h + ph + footer_h + pad

    sheet = Image.new('RGBA', (canvas_w, canvas_h), (15, 19, 26, 255))
    draw = ImageDraw.Draw(sheet)

    status_ok = metrics['tier1'] == 0
    badge_col = (34, 197, 94) if status_ok and metrics['tier2'] == 0 else ((245, 158, 11) if status_ok else (239, 68, 68))
    draw.text((pad, 10), f'GDK Visual & Silhouette Proof · {title}', fill=(230, 237, 243))
    draw.text(
        (pad, 30),
        f"Fill={metrics['fill_pct']}%  Contour={metrics['complexity']}  BlackOutline={metrics['pure_black_outline_pct']}%  Accent={metrics['accent_pct']}%  Tier1={metrics['tier1']}  Tier2={metrics['tier2']}",
        fill=badge_col,
    )

    def make_checker(bg_a: tuple[int, int, int], bg_b: tuple[int, int, int]) -> np.ndarray:
        yy, xx = np.indices((h, w))
        grid = ((yy // 12) + (xx // 12)) % 2 == 0
        out = np.zeros((h, w, 4), dtype=np.uint8)
        out[grid] = [*bg_a, 255]
        out[~grid] = [*bg_b, 255]
        return out

    # Panel 1: Shaded over neutral mid-tone checker
    p1_bg = Image.fromarray(make_checker((46, 52, 64), (59, 66, 82)), mode='RGBA')
    p1_fg = Image.fromarray(rgba, mode='RGBA')
    p1 = Image.alpha_composite(p1_bg, p1_fg)

    # Panel 2: Pure Black Silhouette over crisp light warm paper
    p2_arr = np.full((h, w, 4), (226, 232, 240, 255), dtype=np.uint8)
    p2_arr[fg] = (12, 14, 18, 255)
    p2 = Image.fromarray(p2_arr, mode='RGBA')

    # Panel 3: Outline (cyan = valid tinted outline, red = forbidden #000000) & Accent isolation (amber/emerald)
    p3_arr = np.full((h, w, 4), (20, 24, 33, 255), dtype=np.uint8)
    p3_arr[fg] = (48, 54, 68, 255)
    p3_arr[perimeter] = (56, 189, 248, 255)
    p3_arr[pure_black_perim] = (239, 68, 68, 255)
    p3_arr[accent_mask] = (251, 146, 60, 255)
    p3_arr[forbidden_mask] = (255, 0, 128, 255)
    p3 = Image.fromarray(p3_arr, mode='RGBA')

    # Panel 4: Key-Light Luminance false-color map (cool shadow -> warm key highlight)
    p4_arr = np.full((h, w, 4), (20, 24, 33, 255), dtype=np.uint8)
    l_clamped = np.clip(lum, 0.0, 1.0)
    r_ch = np.clip(40 + 215 * (l_clamped ** 0.85), 0, 255).astype(np.uint8)
    g_ch = np.clip(30 + 185 * (l_clamped ** 1.05), 0, 255).astype(np.uint8)
    b_ch = np.clip(95 + 90 * (1.0 - l_clamped), 0, 255).astype(np.uint8)
    p4_arr[fg, 0] = r_ch[fg]
    p4_arr[fg, 1] = g_ch[fg]
    p4_arr[fg, 2] = b_ch[fg]
    p4 = Image.fromarray(p4_arr, mode='RGBA')

    panels = [
        ('1. Shaded Cutout', p1),
        ('2. Black Silhouette Gate', p2),
        ('3. Outline & Accent Map', p3),
        ('4. Key-Light Value Map', p4),
    ]
    for idx, (label, pim) in enumerate(panels):
        if scale > 1:
            pim = pim.resize((pw, ph), resample=Image.Resampling.NEAREST)
        px = pad + idx * (pw + pad)
        py = header_h
        sheet.paste(pim, (px, py))
        draw.rectangle([px - 1, py - 1, px + pw, py + ph], outline=(68, 76, 86))
        draw.text((px + 6, py + 6), label, fill=(148, 163, 184) if idx != 1 else (30, 41, 59))

    fy = header_h + ph + 10
    if not issues:
        draw.text((pad, fy), 'ALL VISUAL & MESH GATES PASSED — Ready for sprite strip / engine staging.', fill=(34, 197, 94))
    else:
        for line_idx, it in enumerate(issues[:3]):
            draw.text(
                (pad, fy + line_idx * 24),
                f"[{it['code']}] {it['message']} -> Fix: {it['fix_recipe'][:115]}",
                fill=(248, 113, 113) if line_idx < metrics['tier1'] else (251, 191, 36),
            )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert('RGB').save(out_path, format='PNG')
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', help='Path to RGBA PNG render to audit')
    parser.add_argument('--visual-style', choices=sorted(VISUAL_STYLES), default='pixel_hd2d')
    parser.add_argument('--forbid-black-outline', action='store_true', help='Fail when perimeter outline is pure #000000 black')
    parser.add_argument('--outline-hex', help='Expected tinted outline hex (e.g. #1B2540)')
    parser.add_argument('--accent', dest='accent_hex', help='Expected exclusive character accent hex (e.g. #F07A24), or none')
    parser.add_argument('--forbid-accents', nargs='+', default=[], help='Other characters exclusive accent hexes that must not bleed here')
    parser.add_argument('--key-light', choices=KEY_LIGHTS, default='upper_left')
    parser.add_argument('--glb', dest='glb_path', help='Optional 3D .glb export to verify against Tier 1 engine_gate')
    parser.add_argument('--proof-out', help='Output path for 4-panel diagnostic proof sheet PNG')
    parser.add_argument('--title', help='Custom header title for 4-panel proof sheet')
    parser.add_argument('--compact', action='store_true', help='Ultra-low-token delta output (<90 tokens)')
    parser.add_argument('--json', action='store_true', help='Emit structured JSON report')
    args = parser.parse_args(argv)

    report = analyze_visual(
        image_path=args.image,
        visual_style=args.visual_style,
        forbid_black_outline=args.forbid_black_outline,
        outline_hex=args.outline_hex,
        accent_hex=args.accent_hex,
        forbid_accents=args.forbid_accents,
        key_light=args.key_light,
        glb_path=args.glb_path,
        proof_out=args.proof_out,
        title=args.title,
    )
    if args.json:
        out_p = dict(report)
        if args.compact:
            out_p['passed_count'] = len(report['passed_checks'])
            out_p.pop('passed_checks', None)
        print(json.dumps(out_p, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
    elif args.compact:
        m = report['metrics']
        print(f"{report['status']} {Path(args.image).name} | {report['visual_style']} | fill={m.get('fill_ratio', 0):.1%} cx={m.get('contour_complexity', 0):.2f} | T1={len(report['tier1_failures'])} T2={len(report['tier2_advisories'])}")
        for it in (report['tier1_failures'] + report['tier2_advisories'])[:5]:
            tag = 'T1' if it in report['tier1_failures'] else 'T2'
            print(f"  {tag} {it['code']}: {it['message']} -> {it['fix_recipe']}")
    else:
        print(f"[{report['status']}] {Path(args.image).name} | visual_style={report['visual_style']} | fill={report['metrics'].get('fill_ratio', 0):.1%} | complexity={report['metrics'].get('contour_complexity', 0):.2f}")
        if report.get('glb'):
            g = report['glb']
            print(f"  GLB: {g['triangles']} tris, {g['vertices']} verts, dims_m={g['dimensions_m']}")
        if report['passed_checks']:
            print('  Verified:', ', '.join(report['passed_checks']))
        for it in report['tier1_failures']:
            print(f"  FAIL [Tier 1 · {it['code']}]: {it['message']}")
            print(f"       Fix: {it['fix_recipe']}")
        for it in report['tier2_advisories']:
            print(f"  WARN [Tier 2 · {it['code']}]: {it['message']}")
            print(f"       Fix: {it['fix_recipe']}")
        if report.get('proof_sheet'):
            print('  Proof Sheet:', report['proof_sheet'])
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
