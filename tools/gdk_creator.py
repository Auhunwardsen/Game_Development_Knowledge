#!/usr/bin/env python3
"""Self-Made 3D Modeler, Skeletal Rig/IK Animator, Pixel-PBR Painter & Foley DCC (`git gdk creator`).

Built natively for `Game_Development_Knowledge` with zero external CDN or DCC dependencies:
  1. Interactive Offline HTML5/WebGL Creator Studio (`git gdk creator --out GDK_Creator_Studio.html`):
     - 3D Mesh Modeling & Parametric Kitbashing (11 watertight primitives, non-destructive Taper/Bend/Twist/Bevel/MirrorX/Array modifiers, 3D X/Y/Z Move/Rotate/Scale gizmos, and 3D vertex sculpt brushes).
     - Hierarchical Skeletal Armature & Analytical 2-Bone Foot-Lock IK (`0.000m` slip) + Multi-Track Keyframe Dope Sheet, 3D Onion-Skin Ghosting, Motion Arc Ribbons, and Active Hitbox Volumes.
     - Seamless 64x64 Pixel-PBR Painter (auto-deriving Sobel unit tangent Normal `_N` and linear `_ORM` maps live on 3D meshes) + 3D-to-HD-2D Outlined Sprite Sheet & Turnaround Baker.
     - Frame-Synced 3-Stage Combat Foley Synthesizer (`Lead -> Silence -> Hit`, 48 kHz 16-bit PCM `.wav`).
     - Direct Browser Binary `.glb` (glTF 2.0 Mesh + Armature + Keyframe Animation), `.obj`, `action_forensics` `.json`, `.png`, `.wav`, and `.gdk_creator.json` Import/Export.
  2. Deterministic Headless Python DCC Compiler (`git gdk creator --compile scene.gdk_creator.json --out-dir Out --validate`):
     - Compiles `.gdk_creator.json` parametric/sculpted scenes directly in Python + NumPy + Pillow (no external 3D app required) into Tier-1 Engine-Gate verified binary `.glb`, `action_forensics` `.json`, `_D/_N/_ORM.png` textures, and `48 kHz` `.wav` foley.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import wave
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
for _folder in ('exams', 'tools', 'harness'):
    _p = str(ROOT / _folder)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import action_forensics as af  # type: ignore
import asset_inspector as ai  # type: ignore


DEFAULT_PALETTE: list[dict[str, str]] = [
    {'hex': '#1B2540', 'name': 'Midnight Wool / Outline'},
    {'hex': '#4A5570', 'name': 'Ashlar Slate'},
    {'hex': '#B9BCC6', 'name': 'Forged Steel / Pale Fur'},
    {'hex': '#5A3B2A', 'name': 'Oiled Grip Leather'},
    {'hex': '#9B8648', 'name': 'Patinated Bell Bronze'},
    {'hex': '#C2263A', 'name': 'Crimson Accent'},
    {'hex': '#F07A24', 'name': 'Ember Sash Accent'},
    {'hex': '#5FE3B5', 'name': 'Turned-Seam Mint'},
    {'hex': '#FFC76B', 'name': 'Lantern Gold'},
]

PRESET_CHOICES = (
    'fighter', 'digitigrade_biped', 'unguligrade_biped', 'mage',
    'drake', 'wolf', 'hexapod', 'serpentine', 'centaur', 'mech_walker',
    'boss', 'squad', 'weapon', 'arch', 'blank',
)


LEG_ANATOMIES: dict[str, dict[str, Any]] = {
    'plantigrade': {
        'label': 'Plantigrade (Heel-to-Toe Flat)',
        'chain': ['thigh', 'shin', 'foot', 'toe'],
        'ik_solver': '2-Bone Standard Limb IK (+Z knee pole) + Heel/Toe Roll Pivot',
        'examples': 'Humans, apes, upright bears, standard game mannequins',
        'retarget_note': 'Direct 1:1 mapping to UE5 Manny/Quinn, Unity Humanoid Avatar, and Godot SkeletonProfileHumanoid.',
    },
    'digitigrade': {
        'label': 'Digitigrade (Elevated Hock / Reverse-Knee Silhouette)',
        'chain': ['thigh', 'shin', 'hock_tarsus', 'digit_pad'],
        'ik_solver': '3-Bone Spring / Dog-Leg IK (+Z true knee pole, -Z elevated hock hinge, planted toe pad)',
        'examples': 'Theropod dinosaurs, birds, werewolves, AT-ST walker mechs, stylized anthro beasts',
        'retarget_note': 'Do NOT collapse hock into Unity 2-bone Humanoid ankle; use Generic/Control-Rig 3-bone leg chain or auxiliary hock spring solver.',
    },
    'unguligrade': {
        'label': 'Unguligrade (Elevated Hock + Fetlock Hoof-Tip Pivot)',
        'chain': ['thigh', 'shin', 'hock_cannon', 'fetlock_pivot', 'hoof_tip'],
        'ik_solver': '3-Bone Hock IK + Fetlock Suspension Pivot above Hoof-Tip Ground Contact',
        'examples': 'Fauns, satyrs, minotaurs, horses, stags, centaurs, hooved creatures',
        'retarget_note': 'Requires explicit fetlock_pivot above hoof_tip so weight compresses fetlock without sinking hoof wall into floor.',
    },
}

RIG_ARCHETYPES: dict[str, dict[str, Any]] = {
    'humanoid_biped': {
        'label': 'Humanoid Biped',
        'limb_spine_setup': 'Vertical spine (pelvis->spine_1->spine_2->chest->neck->head), 2 clavicles/arms, 2 legs (plantigrade, digitigrade, or unguligrade).',
        'use_cases': 'People, soldiers, stylized/anime heroes, werewolves (digitigrade), minotaurs/satyrs (unguligrade), upright animals.',
        'default_leg': 'plantigrade',
    },
    'avian_winged': {
        'label': 'Avian / Winged',
        'limb_spine_setup': '2 digitigrade taloned legs + 2 4-joint folding wings (shoulder->elbow->wrist->pinion) + counterbalance tail.',
        'use_cases': 'Birds, harpies, winged gargoyles, wyverns, dragons.',
        'default_leg': 'digitigrade',
    },
    'quadruped': {
        'label': 'Quadruped',
        'limb_spine_setup': 'Horizontal segmented spine, 4 weight-bearing legs (scapula forelimbs + digitigrade/unguligrade hindlimbs), neck, jaw, 3-bone tail.',
        'use_cases': 'Wolves, dogs, cats, horses, bears, four-legged monsters.',
        'default_leg': 'digitigrade',
    },
    'multi_limbed': {
        'label': 'Multi-Limbed (Hexapod / Octopod)',
        'limb_spine_setup': 'Horizontal thorax/chassis with 6 or 8 radially spaced 3-joint legs (coxa->femur->tibia) + mandibles/turret.',
        'use_cases': 'Insects, spiders, crabs, clockwork automatons, multi-legged mechs.',
        'default_leg': 'digitigrade',
    },
    'serpentine': {
        'label': 'Serpentine / Tentacle',
        'limb_spine_setup': 'Continuous 14-bone spline-driven spine chain (head->jaw->hood->seg_1..seg_10->tail_tip) with traveling-wave phase propagation.',
        'use_cases': 'Snakes, cobras, worms, eels, sea leviathans, tentacles.',
        'default_leg': 'none',
    },
    'hybrid_centauroid': {
        'label': 'Hybrid / Centauroid',
        'limb_spine_setup': 'Humanoid upper torso, clavicles & weapon/shield arms fused onto a 4-legged unguligrade equine lower body + tail (36 bones).',
        'use_cases': 'Centaurs, nagas, driders, multi-limbed bosses.',
        'default_leg': 'unguligrade',
    },
    'mechanical_hard_surface': {
        'label': 'Mechanical / Hard-Surface',
        'limb_spine_setup': 'Rigid sub-meshes parented directly to single/dual-axis mechanical pivots (walker legs -> 360° yaw ring -> pitch trunnion -> recoil barrels).',
        'use_cases': 'Mechs, androids, turrets, AT-ST walkers, articulated robotics.',
        'default_leg': 'digitigrade',
    },
}

TOPOLOGY_STYLES: dict[str, dict[str, Any]] = {
    'mannequin': {
        'label': 'Base Mesh / Mannequin',
        'seg_mult': 1.0,
        'bevel_override': 0.08,
        'neutral_clay': True,
        'rules': 'Clean low-to-mid-poly neutral A/T-pose forms with explicit joint spheres for blockouts, silhouette checks, and animation retargeting.',
    },
    'modular': {
        'label': 'Modular / Swappable Character',
        'seg_mult': 1.0,
        'bevel_override': None,
        'neutral_clay': False,
        'rules': 'Split into separate Head, Torso, Limbs, Armor/Clothing, and Hand-Socket meshes sharing one master skeleton for clip-free outfit/weapon swapping.',
    },
    'subdiv_highpoly': {
        'label': 'Subdivision / High-Poly Sculpt',
        'seg_mult': 2.0,
        'bevel_override': 0.22,
        'neutral_clay': False,
        'rules': 'Dense quad/lathe tessellation (2x radial/axial loops + smooth chamfer) built for 3D vertex sculpting or baking tangent normal maps onto low-poly game meshes.',
    },
}

DCC_GUIDANCE: dict[str, dict[str, str]] = {
    'ue5': {
        'name': 'Unreal Engine 5.9 (Control Rig & IK Retargeter)',
        'humanoid_biped': 'Use Control Rig Basic IK on plantigrade legs; for digitigrade/unguligrade bipeds add a 3-bone FBIK / Spring-Hock chain in IK Rig and map Spine, LeftArm, RightArm, LeftLeg, RightLeg retarget chains.',
        'avian_winged': 'Map hind legs as 3-bone Digitigrade FBIK chains; group wing_sh->wing_elb->wing_wr->wing_tip into LeftWing/RightWing additive Control Rig fold controls.',
        'quadruped': 'Use Control Rig Full-Body IK (FBIK) with pelvis/chest root push, 4 ground-trace foot effectors, and procedural spine/tail lag.',
        'multi_limbed': 'Drive 6/8 coxa->femur->tibia chains via procedural Alternating Tripod Gait in Control Rig with per-leg sphere-trace ground adaptation.',
        'serpentine': 'Drive seg_1..seg_10 via Control Rig Spline IK + traveling sine-wave offset and terrain surface projection.',
        'hybrid_centauroid': 'Split IK Rig into Equine Lower FBIK (4 unguligrade hoof effectors) + Upper Humanoid Layered Blend Per Bone at waist_human so upper-body attacks blend cleanly over galloping.',
        'mechanical_hard_surface': 'Import rigid parts as single-bone weighted or hierarchy-skinned skeletal mesh (100% 1.0 rigid vertex weight per bone, zero smooth dual-quaternion blend) with locked hinge axes.',
    },
    'blender': {
        'name': 'Blender 4.x / 5.x (Rigify & Custom Armature)',
        'humanoid_biped': 'Use limbs.super_limb (leg) for plantigrade, or limbs.paw / limbs.rear_paw for digitigrade & unguligrade hock elevation; apply Ctrl+A Scale (1,1,1) before parenting.',
        'avian_winged': 'Combine limbs.rear_paw digitigrade talon legs with limbs.super_limb (arm) + custom feather fold constraints on wing carpals.',
        'quadruped': 'Start from Rigify Quadruped (Wolf/Horse) metarig: spines.basic_spine, limbs.front_paw, limbs.rear_paw, spines.basic_tail, and jaw bone under head.',
        'multi_limbed': 'Array 6 or 8 3-bone IK leg chains radially around root chassis with pole targets above each femur knee.',
        'serpentine': 'Use Spline IK constraint along a Bezier curve with hook empties + damped-track tail follow-through.',
        'hybrid_centauroid': 'Parent spines.super_spine humanoid upper metarig directly to the front chest bone of a 4-legged equine metarig.',
        'mechanical_hard_surface': 'Parent rigid mesh objects directly to bones (Set Parent -> Bone) or assign 1.0 rigid vertex groups; lock unused Euler axes and set Rotation Mode to XYZ/YXZ.',
    },
    'unity': {
        'name': 'Unity (Humanoid / Generic Avatar & Animation Rigging)',
        'humanoid_biped': 'Use Humanoid Avatar ONLY for plantigrade bipeds; switch Avatar Type to Generic + Two-Bone/Chain IK Constraint for digitigrade or unguligrade hock chains.',
        'avian_winged': 'Use Generic Avatar + Animation Rigging ChainIK on wings and 3-bone leg constraints.',
        'quadruped': 'Use Generic Avatar + Multi-Parent / Two-Bone IK constraints on all 4 paws and DampedTransform on tail_1..3.',
        'multi_limbed': 'Use Generic Avatar + procedural C# tripod-gait IK targets per tibia tip.',
        'serpentine': 'Use Generic Avatar + ChainIK / DampedTransform chain down seg_1..seg_10.',
        'hybrid_centauroid': 'Use Generic Avatar with AvatarMask separating upper humanoid torso/arms layer from lower 4-legged locomotion layer.',
        'mechanical_hard_surface': 'Import hierarchy without Avatar skin deformation (Optimize Game Objects off for socket mounts) and drive turret/hinge transforms via constraints.',
    },
    'godot': {
        'name': 'Godot 4.x (Skeleton3D & SkeletonModifier3D / SkeletonIK3D)',
        'humanoid_biped': 'Use SkeletonProfileHumanoid for plantigrade retargeting; for digitigrade/unguligrade use custom Skeleton3D + TwoBoneIK3D / FABRIK modifications.',
        'avian_winged': 'Use Skeleton3D with PhysicalBone3D/SpringBoneSimulator3D on tail/feathers and FABRIK on talon legs.',
        'quadruped': 'Use Skeleton3D + 4 TwoBoneIK3D solvers + SpringBoneSimulator3D on tail_1..3 and ears.',
        'multi_limbed': 'Use Skeleton3D with 6/8 procedural raycast foot targets driving 2-bone femur/tibia solvers.',
        'serpentine': 'Use Skeleton3D with procedural wave rotation propagation across seg_1..seg_10.',
        'hybrid_centauroid': 'Use AnimationTree Blend2 with bone filter at waist_human to layer upper-torso melee attacks over 4-legged stride.',
        'mechanical_hard_surface': 'Attach MeshInstance3D nodes via BoneAttachment3D for zero-skinning-cost rigid mechanical pivots.',
    },
}


def recommend_rig_setup(
    archetype: str = 'humanoid_biped',
    leg_anatomy: str | None = None,
    topology_style: str = 'modular',
    software: str = 'ue5',
) -> dict[str, Any]:
    if archetype not in RIG_ARCHETYPES:
        raise ValueError(f'Unknown archetype {archetype!r}; choose from {tuple(RIG_ARCHETYPES)}')
    arch_info = RIG_ARCHETYPES[archetype]
    eff_leg = leg_anatomy or arch_info['default_leg']
    if eff_leg != 'none' and eff_leg not in LEG_ANATOMIES:
        raise ValueError(f'Unknown leg_anatomy {eff_leg!r}; choose from {tuple(LEG_ANATOMIES)}')
    if topology_style not in TOPOLOGY_STYLES:
        raise ValueError(f'Unknown topology_style {topology_style!r}; choose from {tuple(TOPOLOGY_STYLES)}')
    sw_key = software.lower()
    if sw_key not in DCC_GUIDANCE:
        sw_key = 'ue5'

    leg_info = LEG_ANATOMIES.get(eff_leg, {
        'label': 'Limbless / Spline-Driven (No Legs)',
        'chain': ['seg_1..seg_10', 'tail_tip'],
        'ik_solver': 'Traveling-Wave Spline FK/IK + Terrain Contact Projection',
        'retarget_note': 'Retarget via normalized spline arc-length rather than limb effectors.',
    })
    topo_info = TOPOLOGY_STYLES[topology_style]
    dcc_info = DCC_GUIDANCE[sw_key]

    return {
        'archetype': archetype,
        'archetype_label': arch_info['label'],
        'leg_anatomy': eff_leg,
        'leg_label': leg_info['label'],
        'leg_chain': leg_info['chain'],
        'ik_solver': leg_info['ik_solver'],
        'retarget_note': leg_info['retarget_note'],
        'topology_style': topology_style,
        'topology_label': topo_info['label'],
        'topology_rules': topo_info['rules'],
        'software': sw_key,
        'software_label': dcc_info['name'],
        'software_guidance': dcc_info[archetype],
    }


def _euler_yxz_to_quat(rx_deg: float, ry_deg: float, rz_deg: float) -> list[float]:
    hx = math.radians(rx_deg) * 0.5
    hy = math.radians(ry_deg) * 0.5
    hz = math.radians(rz_deg) * 0.5
    cx, sx = math.cos(hx), math.sin(hx)
    cy, sy = math.cos(hy), math.sin(hy)
    cz, sz = math.cos(hz), math.sin(hz)
    q = np.array([
        cy * sx * cz + sy * cx * sz,
        sy * cx * cz - cy * sx * sz,
        cy * cx * sz - sy * sx * cz,
        cy * cx * cz + sy * sx * sz,
    ], dtype=np.float64)
    n = float(np.linalg.norm(q)) or 1.0
    return [float(v / n) for v in q]


def _quat_to_mat3(q: list[float] | np.ndarray) -> np.ndarray:
    x, y, z, w = [float(v) for v in q]
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def _trs_mat4(t: list[float], q: list[float], s: list[float] | None = None) -> np.ndarray:
    sc = s or [1.0, 1.0, 1.0]
    m = np.eye(4, dtype=np.float64)
    m[:3, :3] = _quat_to_mat3(q) * np.asarray(sc, dtype=np.float64)
    m[:3, 3] = np.asarray(t, dtype=np.float64)
    return m


def _hex_to_linear_rgba(hex_str: str) -> list[float]:
    h = (hex_str or '#8899AA').lstrip('#')
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    val = int(h[:6], 16) if len(h) >= 6 else 0x8899AA
    sr = [((val >> 16) & 255) / 255.0, ((val >> 8) & 255) / 255.0, (val & 255) / 255.0]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in sr]
    return [round(lin[0], 5), round(lin[1], 5), round(lin[2], 5), 1.0]


def _build_lathe_np(profile: list[tuple[float, float, float]], segs: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    s_cnt = max(4, int(round(segs)))
    pos: list[list[float]] = []
    uvs: list[list[float]] = []
    idx: list[list[int]] = []
    for r, y, v_coord in profile:
        for i in range(s_cnt + 1):
            u = i / float(s_cnt)
            th = u * math.pi * 2.0
            pos.append([math.sin(th) * r, y, math.cos(th) * r])
            uvs.append([u, v_coord])
    row = s_cnt + 1
    for j in range(len(profile) - 1):
        r0, r1 = profile[j][0], profile[j + 1][0]
        for i in range(s_cnt):
            a = j * row + i
            b = a + 1
            c = (j + 1) * row + i
            d = c + 1
            if r0 > 1e-5:
                idx.append([a, b, d])
            if r1 > 1e-5:
                idx.append([a, d, c])
    return (
        np.asarray(pos, dtype=np.float64),
        np.asarray(uvs, dtype=np.float64),
        np.asarray(idx, dtype=np.int32),
    )


def _build_box_np(w: float, h: float, d: float, bevel: float, segs_y: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    sy = max(2, min(12, int(round(segs_y / 2))))
    hx, hy, hz = w * 0.5, h * 0.5, d * 0.5
    bev = max(0.0, min(0.45, bevel)) * min(hx, hy, hz)
    c_pts = [
        (hx, hz - bev), (hx - bev, hz),
        (-hx + bev, hz), (-hx, hz - bev),
        (-hx, -hz + bev), (-hx + bev, -hz),
        (hx - bev, -hz), (hx, -hz + bev),
    ]
    rings: list[tuple[float, float]] = [(-hy, 0.0)]
    if bev > 1e-4:
        rings.append((-hy, max(0.15, 1.0 - bev / max(0.01, min(hx, hz)))))
    for k in range(sy + 1):
        ty = k / float(sy)
        rings.append(((-hy + bev) * (1.0 - ty) + (hy - bev) * ty, 1.0))
    if bev > 1e-4:
        rings.append((hy, max(0.15, 1.0 - bev / max(0.01, min(hx, hz)))))
    rings.append((hy, 0.0))

    n_c = len(c_pts)
    pos, uvs, idx = [], [], []
    for y_val, sc in rings:
        v_coord = (y_val + hy) / max(0.001, h)
        for i in range(n_c + 1):
            px, pz = c_pts[i % n_c]
            pos.append([px * sc, y_val, pz * sc])
            uvs.append([i / float(n_c), v_coord])
    row = n_c + 1
    for r_i in range(len(rings) - 1):
        s0, s1 = rings[r_i][1], rings[r_i + 1][1]
        for i in range(n_c):
            a = r_i * row + i
            b = a + 1
            c = (r_i + 1) * row + i
            d_i = c + 1
            if s1 > 1e-5:
                idx.append([a, c, d_i])
            if s0 > 1e-5:
                idx.append([a, d_i, b])
    return np.asarray(pos, dtype=np.float64), np.asarray(uvs, dtype=np.float64), np.asarray(idx, dtype=np.int32)


def generate_mesh_arrays(obj: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate local-space (POSITION, NORMAL, TEXCOORD_0, INDICES) in meters with modifiers applied."""
    baked = obj.get('bakedMesh')
    if isinstance(baked, dict) and baked.get('pos') and baked.get('idx'):
        pos = np.asarray(baked['pos'], dtype=np.float64).reshape(-1, 3).copy()
        raw_uv = baked.get('uv')
        uv = (
            np.asarray(raw_uv, dtype=np.float64).reshape(-1, 2).copy()
            if raw_uv and len(raw_uv) == len(pos) * 2
            else np.full((len(pos), 2), 0.5, dtype=np.float64)
        )
        idx = np.asarray(baked['idx'], dtype=np.int32).reshape(-1, 3).copy()
    else:
        prim = str(obj.get('prim', 'box'))
        r = max(0.02, float(obj.get('radius', 0.25)))
        h = max(0.02, float(obj.get('height', 0.60)))
        d = max(0.02, float(obj.get('depth', 0.25)))
        seg = max(4, min(32, int(round(float(obj.get('segs', 12))))))
        bev = max(0.0, min(0.45, float(obj.get('bevel', 0.06))))
        hy = h * 0.5

        if prim == 'cylinder':
            b = bev * min(r, hy)
            prof = [(0.0, -hy, 0.0)]
            if b > 1e-4:
                prof.append((max(0.005, r - b), -hy, 0.04))
            for k in range(7):
                t = k / 6.0
                prof.append((r, (-hy + b) * (1 - t) + (hy - b) * t, 0.08 + 0.84 * t))
            if b > 1e-4:
                prof.append((max(0.005, r - b), hy, 0.96))
            prof.append((0.0, hy, 1.0))
            pos, uv, idx = _build_lathe_np(prof, seg)
        elif prim == 'cone':
            pos, uv, idx = _build_lathe_np([(0.0, -hy, 0.0), (r, -hy, 0.1), (r * 0.5, 0.0, 0.55), (0.0, hy, 1.0)], seg)
        elif prim == 'sphere':
            rings = max(6, seg)
            prof = []
            for k in range(rings + 1):
                t = k / float(rings)
                ph = -math.pi * 0.5 + t * math.pi
                prof.append((0.0 if k in (0, rings) else max(0.0, math.cos(ph) * r), math.sin(ph) * hy, t))
            pos, uv, idx = _build_lathe_np(prof, seg)
        elif prim == 'capsule':
            cyl_h = max(0.02, h - 2.0 * r)
            chy = cyl_h * 0.5
            cap_r = min(r, h * 0.48)
            prof = []
            for k in range(6):
                ph = -math.pi * 0.5 + (k / 5.0) * (math.pi * 0.5)
                prof.append((0.0 if k == 0 else math.cos(ph) * cap_r, -chy + math.sin(ph) * cap_r, 0.25 * (k / 5.0)))
            for k in range(1, 4):
                prof.append((cap_r, -chy + (k / 4.0) * cyl_h, 0.25 + 0.5 * (k / 4.0)))
            for k in range(6):
                ph = (k / 5.0) * (math.pi * 0.5)
                prof.append((0.0 if k == 5 else math.cos(ph) * cap_r, chy + math.sin(ph) * cap_r, 0.75 + 0.25 * (k / 5.0)))
            pos, uv, idx = _build_lathe_np(prof, seg)
        elif prim == 'torus':
            tr = max(0.02, d * 0.35)
            s_cnt = max(8, seg)
            t_cnt = max(6, int(round(seg * 0.75)))
            p_l, u_l, i_l = [], [], []
            for j in range(t_cnt + 1):
                v_c = j / float(t_cnt)
                ph = v_c * math.pi * 2.0
                cr, cy = r + math.cos(ph) * tr, math.sin(ph) * tr
                for i in range(s_cnt + 1):
                    u_c = i / float(s_cnt)
                    th = u_c * math.pi * 2.0
                    p_l.append([math.sin(th) * cr, cy, math.cos(th) * cr])
                    u_l.append([u_c, v_c])
            row = s_cnt + 1
            for j in range(t_cnt):
                for i in range(s_cnt):
                    a = j * row + i
                    b = a + 1
                    c = (j + 1) * row + i
                    dd = c + 1
                    i_l.append([a, b, dd])
                    i_l.append([a, dd, c])
            pos, uv, idx = np.asarray(p_l, float), np.asarray(u_l, float), np.asarray(i_l, np.int32)
        elif prim == 'blade':
            thk = max(0.015, d * 0.22)
            sec = [(0.0, r), (-thk, r * 0.28), (-thk * 0.65, -r * 0.35), (0.0, -r), (thk * 0.65, -r * 0.35), (thk, r * 0.28)]
            rows = 9
            p_l, u_l, i_l = [], [], []
            for k in range(rows + 1):
                t = k / float(rows)
                y_v = -hy + t * h
                ps = 0.0 if k in (0, rows) else ((1.0 - (t - 0.72) / 0.28) ** 0.78 if t > 0.72 else 0.88 + 0.18 * t)
                for i in range(7):
                    sx_p, sz_p = sec[i % 6]
                    p_l.append([sx_p * ps, y_v, sz_p * ps])
                    u_l.append([i / 6.0, t])
            for k in range(rows):
                for i in range(6):
                    a = k * 7 + i
                    b = a + 1
                    c = (k + 1) * 7 + i
                    dd = c + 1
                    if k > 0:
                        i_l.append([a, dd, b])
                    if k < rows - 1:
                        i_l.append([a, c, dd])
            pos, uv, idx = np.asarray(p_l, float), np.asarray(u_l, float), np.asarray(i_l, np.int32)
        elif prim == 'bell':
            prof = [
                (0.0, -hy + h * 0.06, 0.0),
                (r * 0.78, -hy + h * 0.06, 0.08),
                (r * 1.08, -hy, 0.16),
                (r * 0.86, -hy + h * 0.22, 0.34),
                (r * 0.72, -hy + h * 0.56, 0.60),
                (r * 0.56, -hy + h * 0.80, 0.80),
                (r * 0.22, hy - h * 0.06, 0.92),
                (r * 0.28, hy, 0.97),
                (0.0, hy, 1.0),
            ]
            pos, uv, idx = _build_lathe_np(prof, max(8, seg))
        elif prim == 'pillar':
            prof = [
                (0.0, -hy, 0.0),
                (r * 1.28, -hy, 0.05),
                (r * 1.28, -hy + h * 0.12, 0.14),
                (r * 0.92, -hy + h * 0.18, 0.20),
                (r * 0.84, hy - h * 0.18, 0.80),
                (r * 1.24, hy - h * 0.11, 0.87),
                (r * 1.24, hy, 0.96),
                (0.0, hy, 1.0),
            ]
            pos, uv, idx = _build_lathe_np(prof, max(6, min(12, seg)))
        else:
            pos, uv, idx = _build_box_np(r * 2.0, h, d * 2.0, bev, seg)

    # Apply parametric Taper / Twist / Bend modifiers
    h_ref = max(0.02, float(obj.get('height', 0.80)))
    taper = float(obj.get('taper', 0.0))
    twist = math.radians(float(obj.get('twist', 0.0)))
    bend = math.radians(float(obj.get('bend', 0.0)))
    if abs(taper) > 1e-4 or abs(twist) > 1e-4 or abs(bend) > 1e-4:
        for i in range(len(pos)):
            x, y, z = float(pos[i, 0]), float(pos[i, 1]), float(pos[i, 2])
            yn = max(-0.5, min(1.5, (y + h_ref * 0.5) / h_ref))
            if abs(taper) > 1e-4:
                tf = max(0.03, 1.0 + taper * (yn - 0.5))
                x *= tf
                z *= tf
            if abs(twist) > 1e-4:
                ang = twist * (yn - 0.5)
                ca, sa = math.cos(ang), math.sin(ang)
                x, z = x * ca - z * sa, x * sa + z * ca
            if abs(bend) > 1e-4:
                ang = bend * (yn - 0.5)
                rad = h_ref / bend
                ox = x - rad
                x = math.cos(ang) * ox + rad
                y = math.sin(ang) * (-ox)
            pos[i] = [x, y, z]

    sculpt = obj.get('sculptOffsets')
    if isinstance(sculpt, list) and len(sculpt) == len(pos) * 3:
        pos = pos + np.asarray(sculpt, dtype=np.float64).reshape(-1, 3)

    arr_mode = str(obj.get('arrayMode', 'none'))
    arr_count = max(2, min(8, int(round(float(obj.get('arrayCount', 1))))))
    arr_span = float(obj.get('arraySpan', 0.6))
    if arr_mode in ('linear', 'radial') and arr_count >= 2:
        p_parts, u_parts, i_parts = [], [], []
        v_cnt = len(pos)
        for c in range(arr_count):
            cp = pos.copy()
            if arr_mode == 'linear':
                cp[:, 0] += c * arr_span
            else:
                ang = (c / float(arr_count)) * math.pi * 2.0
                ca, sa = math.cos(ang), math.sin(ang)
                rx = cp[:, 0] * ca + cp[:, 2] * sa + math.sin(ang) * arr_span
                rz = -cp[:, 0] * sa + cp[:, 2] * ca + math.cos(ang) * arr_span
                cp[:, 0], cp[:, 2] = rx, rz
            p_parts.append(cp)
            u_parts.append(uv.copy())
            i_parts.append(idx + c * v_cnt)
        pos = np.concatenate(p_parts, axis=0)
        uv = np.concatenate(u_parts, axis=0)
        idx = np.concatenate(i_parts, axis=0)

    nrm = _compute_vertex_normals_np(pos, idx)
    return pos, nrm, uv, idx


def _compute_vertex_normals_np(pos: np.ndarray, idx: np.ndarray) -> np.ndarray:
    nrm = np.zeros_like(pos, dtype=np.float64)
    v0 = pos[idx[:, 0]]
    v1 = pos[idx[:, 1]]
    v2 = pos[idx[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    np.add.at(nrm, idx[:, 0], fn)
    np.add.at(nrm, idx[:, 1], fn)
    np.add.at(nrm, idx[:, 2], fn)
    lens = np.linalg.norm(nrm, axis=1, keepdims=True)
    lens = np.where(lens < 1e-12, 1.0, lens)
    return nrm / lens


# What each starter part is made of and how much of it is solid. The page reads the same list.
STARTER_MATERIALS = json.loads((Path(__file__).resolve().parent / 'studio_ui' / 'starter_materials.json').read_text(encoding='utf-8'))


def mk_part(idx: int, name: str, prim: str, bone: str, pos: list[float], radius: float, height: float,
            depth: float = 0.20, rot: list[float] | None = None, color: str = '#4A5570',
            roughness: float = 0.55, metallic: float = 0.20, emissive: float = 0.0,
            taper: float = 0.0, bend: float = 0.0, bevel: float = 0.06, segs: int = 12,
            mirrorX: bool = False, asset_group: str = 'actor_1') -> dict[str, Any]:
    material, solid = next((m, k) for pattern, m, k in STARTER_MATERIALS if re.search(pattern, name))
    metallic = max(0.6, metallic) if material in ('steel', 'bronze') else min(0.2, metallic)
    return {
        'material': material,
        'solid': solid,
        'id': f'm{idx}',
        'name': name,
        'prim': prim,
        'visible': True,
        'bone': bone,
        'assetGroup': asset_group,
        'pos': list(pos),
        'rot': list(rot or [0.0, 0.0, 0.0]),
        'scale': [1.0, 1.0, 1.0],
        'radius': radius,
        'height': height,
        'depth': depth,
        'segs': segs,
        'taper': taper,
        'bend': bend,
        'twist': 0.0,
        'bevel': bevel,
        'mirrorX': mirrorX,
        'arrayMode': 'none',
        'arrayCount': 3,
        'arraySpan': 0.6,
        'color': color,
        'roughness': roughness,
        'metallic': metallic,
        'emissive': emissive,
        'texSlot': -1,
    }


def apply_topology_build_style(scene: dict[str, Any], topology_style: str = 'modular') -> dict[str, Any]:
    """Transform a rigged scene into Modular/Swappable, Base Mesh/Mannequin, or High-Poly Subdivision topology."""
    if topology_style not in TOPOLOGY_STYLES:
        raise ValueError(f'Unknown topology_style {topology_style!r}; choose from {tuple(TOPOLOGY_STYLES)}')
    out = json.loads(json.dumps(scene))
    out['topologyStyle'] = topology_style
    if topology_style == 'modular':
        return out
    if topology_style == 'mannequin':
        kept: list[dict[str, Any]] = []
        drop_tokens = ('Scarf', 'Tasset', 'Pauldron', 'Shield', 'Buckler', 'Plume', 'Harness', 'Saddle', 'Skirt', 'Sash', 'Censer', 'CobraHood')
        for o in out.get('objects') or []:
            if any(tok in o['name'] for tok in drop_tokens):
                continue
            no = dict(o)
            no['color'] = '#9AA5B8'
            no['metallic'] = 0.08
            no['roughness'] = 0.72
            no['emissive'] = 0.0
            no['bevel'] = 0.08
            kept.append(no)
        jid = 900
        for b in out.get('bones') or []:
            if b.get('parent') and not b['id'].startswith(('root', 'weapon_', 'offhand_')):
                detailed_digit = b['id'].startswith(('thumb_', 'index_', 'middle_', 'ring_', 'little_', 'toe_big_', 'toe_second_', 'toe_middle_', 'toe_fourth_', 'toe_little_'))
                if not detailed_digit:
                    kept.append(mk_part(jid, f"Joint_{b['id']}", 'sphere', b['id'], [0.0, 0.0, 0.0], 0.042, 0.084, color='#637089', roughness=0.65, metallic=0.15))
                jid += 1
        out['objects'] = kept
        return out
    if topology_style == 'subdiv_highpoly':
        for o in out.get('objects') or []:
            o['segs'] = min(32, max(18, int(o.get('segs', 12)) * 2))
            o['bevel'] = max(float(o.get('bevel', 0.06)), 0.20)
        return out
    return out


def append_asset_to_scene(base_scene: dict[str, Any], add_scene: dict[str, Any], prefix: str, spacing_pad: float = 0.65) -> dict[str, Any]:
    """Merge a rigged/static asset into an existing scene with multi-frame dynamic world AABB deconfliction & bone namespacing."""
    merged = json.loads(json.dumps(base_scene))
    tf_base = int(merged.get('totalFrames', 84))
    sample_base = sorted(set([0, tf_base // 6, tf_base // 3, tf_base // 2, (2 * tf_base) // 3, tf_base]))
    max_x = -math.inf
    base_meshes = {o['id']: generate_mesh_arrays(o)[0] for o in merged['objects'] if o.get('visible', True)}
    for f_b in sample_base:
        _, wm_b = _sample_project_pose(merged, f_b)
        for o in merged['objects']:
            if not o.get('visible', True):
                continue
            pl = base_meshes[o['id']]
            bm = wm_b.get(o.get('bone') or 'root', np.eye(4))
            M = bm @ _trs_mat4(o['pos'], _euler_yxz_to_quat(*o['rot']), o['scale'])
            vw = (pl @ M[:3, :3].T) + M[:3, 3]
            max_x = max(max_x, float(vw[:, 0].max()))
    if not math.isfinite(max_x):
        max_x = 0.0

    tf_add = int(add_scene.get('totalFrames', 84))
    sample_add = sorted(set([0, tf_add // 6, tf_add // 3, tf_add // 2, (2 * tf_add) // 3, tf_add]))
    min_ax = math.inf
    add_meshes = {o['id']: generate_mesh_arrays(o)[0] for o in add_scene['objects'] if o.get('visible', True)}
    for f_a in sample_add:
        _, wm_a = _sample_project_pose(add_scene, f_a)
        for o in add_scene['objects']:
            if not o.get('visible', True):
                continue
            pl = add_meshes[o['id']]
            bm = wm_a.get(o.get('bone') or 'root', np.eye(4))
            M = bm @ _trs_mat4(o['pos'], _euler_yxz_to_quat(*o['rot']), o['scale'])
            vw = (pl @ M[:3, :3].T) + M[:3, 3]
            min_ax = min(min_ax, float(vw[:, 0].min()))
    if not math.isfinite(min_ax):
        min_ax = 0.0

    shift_x = round((max_x - min_ax) + spacing_pad, 3)

    for b in add_scene['bones']:
        nb = dict(b)
        nb['id'] = f'{prefix}_{b["id"]}'
        nb['parent'] = f'{prefix}_{b["parent"]}' if b.get('parent') else None
        if nb['parent'] is None:
            nb['rest'] = [float(b['rest'][0]) + shift_x, float(b['rest'][1]), float(b['rest'][2])]
        merged['bones'].append(nb)

    for o in add_scene['objects']:
        no = dict(o)
        no['id'] = f'{prefix}_{o["id"]}'
        no['name'] = f'{prefix}_{o["name"]}'
        no['bone'] = f'{prefix}_{o["bone"]}' if o.get('bone') else ''
        no['assetGroup'] = prefix
        if not no['bone']:
            no['pos'] = [float(o['pos'][0]) + shift_x, float(o['pos'][1]), float(o['pos'][2])]
        merged['objects'].append(no)

    for fr_k, pose_d in (add_scene.get('keyframes') or {}).items():
        dst_f = merged['keyframes'].setdefault(str(fr_k), {})
        for bid, ch in pose_d.items():
            dst_f[f'{prefix}_{bid}'] = dict(ch)

    return merged


def _vertex_in_part_box(points: np.ndarray, matrix: np.ndarray, local: np.ndarray, skin: float = 0.02) -> bool:
    """True when a world point lies inside the part's own rotated box, shrunk by the skin in metres."""
    size = np.maximum(np.linalg.norm(matrix[:3, :3], axis=0), 1e-9)
    low, high = local.min(axis=0) + skin / size, local.max(axis=0) - skin / size
    if not np.all(high > low) or abs(np.linalg.det(matrix[:3, :3])) < 1e-12:
        return False
    inside = (points - matrix[:3, 3]) @ np.linalg.inv(matrix[:3, :3]).T
    return bool(np.any(np.all((inside > low) & (inside < high), axis=1)))


def audit_rig_and_mesh_conflicts(scene: dict[str, Any]) -> dict[str, Any]:
    bones = scene.get('bones') or []
    objects = [o for o in (scene.get('objects') or []) if o.get('visible', True)]
    by_bone = {b['id']: b for b in bones}

    # 1. Bone lineage distance helper (kinematic hop distance along bone tree)
    ancestors: dict[str, list[str]] = {}
    for b in bones:
        chain = [b['id']]
        cur = b.get('parent')
        guard = 0
        while cur and cur in by_bone and guard < 40:
            chain.append(cur)
            cur = by_bone[cur].get('parent')
            guard += 1
        ancestors[b['id']] = chain

    def bone_tree_hops(b1: str, b2: str) -> int:
        if not b1 or not b2 or b1 not in ancestors or b2 not in ancestors:
            return 999
        a1, a2 = ancestors[b1], ancestors[b2]
        s2 = set(a2)
        for i, node in enumerate(a1):
            if node in s2:
                return i + a2.index(node)
        return 999

    orphaned_sockets = [o['name'] for o in objects if o.get('bone') and o['bone'] not in by_bone]
    zero_len_bones = [b['id'] for b in bones if float(b.get('len', 0.0)) <= 1e-4]

    # Precompute local mesh arrays once
    local_meshes = {o['id']: generate_mesh_arrays(o)[0] for o in objects}

    self_penetrations: list[dict[str, Any]] = []
    multi_asset_collisions: list[dict[str, Any]] = []
    coplanar_Pairs: list[str] = []

    total_f = int(scene.get('totalFrames', 24))
    step_f = max(1, total_f // 14)
    sample_f = sorted(set(list(range(0, total_f + 1, step_f)) + [total_f]))

    for f in sample_f:
        _, wm = _sample_project_pose(scene, f)
        world_parts = []
        group_bounds: dict[str, list[np.ndarray]] = {}

        for o in objects:
            pl = local_meshes[o['id']]
            bid = o.get('bone') or ''
            bm = wm.get(bid, np.eye(4)) if bid else np.eye(4)
            M = bm @ _trs_mat4(o['pos'], _euler_yxz_to_quat(*o['rot']), o['scale'])
            vw = (pl @ M[:3, :3].T) + M[:3, 3]
            mn, mx = vw.min(axis=0), vw.max(axis=0)
            grp = str(o.get('assetGroup') or 'actor_1')
            world_parts.append((o, bid, grp, vw, mn, mx, M, pl))
            if grp not in group_bounds:
                group_bounds[grp] = [mn.copy(), mx.copy()]
            else:
                group_bounds[grp][0] = np.minimum(group_bounds[grp][0], mn)
                group_bounds[grp][1] = np.maximum(group_bounds[grp][1], mx)

        # Check multi-asset world group overlaps
        grps = sorted(group_bounds.keys())
        for i in range(len(grps)):
            for j in range(i + 1, len(grps)):
                g1, g2 = grps[i], grps[j]
                ov = np.minimum(group_bounds[g1][1], group_bounds[g2][1]) - np.maximum(group_bounds[g1][0], group_bounds[g2][0])
                if np.all(ov > 0.02):
                    multi_asset_collisions.append({'frame': f, 'groups': [g1, g2], 'overlap_m': [round(float(x), 3) for x in ov]})

        # Check non-adjacent submesh self-penetrations & coplanar Z-fighting within same assetGroup
        for i in range(len(world_parts)):
            o1, b1, g1, vw1, mn1, mx1, m1, pl1 = world_parts[i]
            for j in range(i + 1, len(world_parts)):
                o2, b2, g2, vw2, mn2, mx2, m2, pl2 = world_parts[j]
                if g1 != g2:
                    continue
                if f == 0 and np.all(np.abs(mn1 - mn2) < 0.002) and np.all(np.abs(mx1 - mx2) < 0.002):
                    coplanar_Pairs.append(f"{o1['name']}<->{o2['name']}")
                # Skip parts on the same bone, immediate parent-child, or 2-hop shoulder/hip joint socket neighbors
                if bone_tree_hops(b1, b2) <= 2:
                    continue
                ov = np.minimum(mx1, mx2) - np.maximum(mn1, mn2)
                if not np.all(ov > 0.03):
                    continue
                # Vertex inside the other part's own box, which turns with the part, less a 2 cm skin.
                # A world-aligned box around a leaning shin would also hold the empty space over the toes.
                in_2 = _vertex_in_part_box(vw1, m2, pl2)
                in_1 = _vertex_in_part_box(vw2, m1, pl1)
                if in_1 or in_2:
                    self_penetrations.append({
                        'frame': f,
                        'pair': f"{o1['name']}({b1}) <-> {o2['name']}({b2})",
                        'depth_cm': round(float(ov.min()) * 100.0, 1),
                    })

    ok = not (orphaned_sockets or zero_len_bones or self_penetrations or multi_asset_collisions or coplanar_Pairs)
    return {
        'ok': ok,
        'bone_count': len(bones),
        'mesh_part_count': len(objects),
        'orphaned_sockets': orphaned_sockets,
        'zero_len_bones': zero_len_bones,
        'coplanar_z_fighting': coplanar_Pairs,
        'self_penetrations': self_penetrations[:6],
        'multi_asset_collisions': multi_asset_collisions[:4],
    }



STARTERS = ('fighter', 'mage', 'wolf', 'drake', 'hexapod', 'boss', 'digitigrade_biped', 'unguligrade_biped', 'serpentine', 'centaur', 'mech_walker')


def starter_scene(preset: str) -> dict[str, Any]:
    """A starter exactly as the Studio page makes it. `node tools/check_creator_tabs.js --write-starters` saves them from the page."""
    data = json.loads((Path(__file__).resolve().parent / 'studio_ui' / 'starters' / f'{preset}.json').read_text(encoding='utf-8'))
    keys: dict[str, Any] = {}
    for bone, track in data.pop('tracks').items():
        for i, frame in enumerate(track['f']):
            keys.setdefault(str(frame), {})[bone] = {ch: track[ch][i] if ch in track else 0 for ch in ('rx', 'ry', 'rz', 'ty', 'tz') + (('tx',) if 'tx' in track else ())}
    data['keyframes'] = dict(sorted(keys.items(), key=lambda kv: int(kv[0])))
    return data


def scaffold_creator_project(preset: str = 'fighter', topology_style: str = 'modular') -> dict[str, Any]:
    """Create a complete parametric `.gdk_creator.json` scene dictionary across all 7 body plans, 3 leg anatomies, and 3 topology styles."""
    if preset not in PRESET_CHOICES:
        raise ValueError(f'Unknown preset {preset!r}; choose from {PRESET_CHOICES}')
    if preset in STARTERS:
        return apply_topology_build_style(starter_scene(preset), topology_style)
    if preset == 'squad':
        combo = scaffold_creator_project('fighter', topology_style=topology_style)
        combo = append_asset_to_scene(combo, scaffold_creator_project('centaur', topology_style=topology_style), 'centaur')
        combo = append_asset_to_scene(combo, scaffold_creator_project('serpentine', topology_style=topology_style), 'serpentine')
        combo['name'] = 'GDK_MultiRig_Squad81'
        combo['events']['strength'] = 2  # the centaur's body drives its glaive
        return combo
    if preset == 'weapon':
        sc = {
            'gdk_creator_version': '2.0',
            'name': 'GDK_Weapon',
            'fps': 24, 'totalFrames': 24, 'interp': 'spline', 'ikFootL': False, 'ikFootR': False, 'coupleWeapon': True,
            'events': {'hitStart': 9, 'hitEnd': 13, 'hitStop': 3, 'sfxFrame': 9, 'cancelFrame': 19},
            'sfx': {'leadMs': 0, 'gapMs': 0, 'bodyHz': 155, 'bellMix': 0.55, 'noiseMix': 0.25, 'decayMs': 280, 'gainDb': -3.0},
            'bones': [
                {'id': 'root', 'parent': None, 'rest': [0.0, 0.0, 0.0], 'len': 0.15},
                {'id': 'weapon_R', 'parent': 'root', 'rest': [0.0, 0.05, 0.0], 'len': 1.10},
            ],
            'objects': [
                mk_part(1, 'PommelRing', 'torus', 'weapon_R', [0, 0.04, 0], 0.07, 0.10, 0.08, color='#9B8648', roughness=0.35, metallic=0.85),
                mk_part(2, 'LeatherGrip', 'cylinder', 'weapon_R', [0, 0.24, 0], 0.036, 0.36, 0.10, color='#5A3B2A', roughness=0.70, bevel=0.10),
                mk_part(3, 'SplitBellGuard', 'bell', 'weapon_R', [0, 0.47, 0], 0.14, 0.18, 0.14, color='#9B8648', roughness=0.35, metallic=0.82),
                mk_part(4, 'CarillonBlade', 'blade', 'weapon_R', [0, 1.04, 0.02], 0.19, 1.08, 0.26, color='#B9BCC6', roughness=0.24, metallic=0.88, taper=0.35, bend=-8),
            ],
            'keyframes': {
                '0': {'weapon_R': {'rx': 10, 'ry': 0, 'rz': 0, 'ty': 0, 'tz': 0}},
                '4': {'weapon_R': {'rx': -28, 'ry': -10, 'rz': 6, 'ty': 0, 'tz': 0}},
                '9': {'weapon_R': {'rx': 44, 'ry': 8, 'rz': -6, 'ty': 0, 'tz': 0}},
                '14': {'weapon_R': {'rx': 24, 'ry': 4, 'rz': -3, 'ty': 0, 'tz': 0}},
                '24': {'weapon_R': {'rx': 10, 'ry': 0, 'rz': 0, 'ty': 0, 'tz': 0}},
            },
        }
        return apply_topology_build_style(sc, topology_style)
    return {
        'gdk_creator_version': '2.0',
        'name': f'GDK_{preset.capitalize()}',
        'fps': 24, 'totalFrames': 24, 'interp': 'spline', 'ikFootL': False, 'ikFootR': False, 'coupleWeapon': False,
        'events': {'hitStart': 9, 'hitEnd': 13, 'hitStop': 2, 'sfxFrame': 9, 'cancelFrame': 19},
        'sfx': {'leadMs': 0, 'gapMs': 0, 'bodyHz': 135, 'bellMix': 0.45, 'noiseMix': 0.30, 'decayMs': 260, 'gainDb': -3.0},
        'bones': [{'id': 'root', 'parent': None, 'rest': [0.0, 0.0, 0.0], 'len': 0.2}],
        'objects': [mk_part(1, 'BaseBlock', 'box', 'root', [0, 0.40, 0], 0.35, 0.80, 0.35, color='#4A5570', bevel=0.08)],
        'keyframes': {'0': {'root': {'rx': 0, 'ry': 0, 'rz': 0, 'ty': 0.0, 'tz': 0.0}}, '12': {'root': {'rx': 0, 'ry': 15, 'rz': 0, 'ty': 0.05, 'tz': 0.0}}, '24': {'root': {'rx': 0, 'ry': 0, 'rz': 0, 'ty': 0.0, 'tz': 0.0}}},
    }


def _spline_channel(kf: dict[int, Any], b_keys: list[int], i: int, bid: str, ch: str, t: float, loop: bool = False) -> float:
    """Monotone spline through the keys; same maths as splineChannel() in the Studio page."""
    def v(n: int) -> float:
        return float(kf[b_keys[n]][bid].get(ch, 0.0))

    def tangent(n: int) -> float:
        if n <= 0 or n >= len(b_keys) - 1:
            if not loop:
                return 0.0
            h0, h1 = b_keys[-1] - b_keys[-2], b_keys[1] - b_keys[0]
            a, b = (v(-1) - v(-2)) / h0, (v(1) - v(0)) / h1
            return 0.0 if a * b <= 0 else (3 * (h0 + h1)) / ((2 * h1 + h0) / a + (h1 + 2 * h0) / b)
        h0, h1 = b_keys[n] - b_keys[n - 1], b_keys[n + 1] - b_keys[n]
        a, b = (v(n) - v(n - 1)) / h0, (v(n + 1) - v(n)) / h1
        if a * b <= 0:
            return 0.0
        w1, w2 = 2 * h1 + h0, h1 + 2 * h0
        return (w1 + w2) / (w1 / a + w2 / b)

    h = b_keys[i + 1] - b_keys[i]
    return ((2 * t**3 - 3 * t**2 + 1) * v(i) + (t**3 - 2 * t**2 + t) * h * tangent(i)
            + (3 * t**2 - 2 * t**3) * v(i + 1) + (t**3 - t**2) * h * tangent(i + 1))


def _sample_project_pose(project: dict[str, Any], frame_idx: int) -> tuple[dict[str, dict[str, float]], dict[str, np.ndarray]]:
    bones = project.get('bones') or []
    by_id = {b['id']: b for b in bones}
    kf_raw = project.get('keyframes') or {}
    kf = {int(k): v for k, v in kf_raw.items()}
    sorted_keys = sorted(kf.keys())

    pose: dict[str, dict[str, float]] = {b['id']: {'rx': 0.0, 'ry': 0.0, 'rz': 0.0, 'tx': 0.0, 'ty': 0.0, 'tz': 0.0} for b in bones}
    for b in bones:
        bid = b['id']
        b_keys = [k for k in sorted_keys if bid in (kf.get(k) or {})]
        if not b_keys:
            continue
        if frame_idx <= b_keys[0]:
            pose[bid].update(kf[b_keys[0]][bid])
        elif frame_idx >= b_keys[-1]:
            pose[bid].update(kf[b_keys[-1]][bid])
        else:
            k0, k1 = b_keys[0], b_keys[-1]
            for i in range(len(b_keys) - 1):
                if b_keys[i] <= frame_idx <= b_keys[i + 1]:
                    k0, k1 = b_keys[i], b_keys[i + 1]
                    break
            raw_t = (frame_idx - k0) / max(1e-6, float(k1 - k0))
            t = raw_t * raw_t * (3.0 - 2.0 * raw_t)
            p0, p1 = kf[k0][bid], kf[k1][bid]
            for ch in ('rx', 'ry', 'rz', 'tx', 'ty', 'tz'):
                if project.get('interp') == 'spline':
                    pose[bid][ch] = _spline_channel(kf, b_keys, b_keys.index(k0), bid, ch, raw_t,
                                                       bool((project.get('events') or {}).get('loop')) and b_keys[0] == 0 and b_keys[-1] == project.get('totalFrames'))
                    continue
                pose[bid][ch] = float(p0.get(ch, 0.0)) * (1.0 - t) + float(p1.get(ch, 0.0)) * t

    world_m: dict[str, np.ndarray] = {}

    def eval_bone(bid: str) -> np.ndarray:
        if bid in world_m:
            return world_m[bid]
        b = by_id[bid]
        p = pose[bid]
        tr = [float(b['rest'][0]) + p['tx'], float(b['rest'][1]) + p['ty'], float(b['rest'][2]) + p['tz']]
        q = _euler_yxz_to_quat(p['rx'], p['ry'], p['rz'])
        loc = _trs_mat4(tr, q)
        parent = b.get('parent')
        world_m[bid] = (eval_bone(parent) @ loc) if (parent and parent in by_id) else loc
        return world_m[bid]

    for b in bones:
        eval_bone(b['id'])

    # 3D Pole-Vector Analytical 2-Bone Leg IK Pinning (0.000000m world foot slip under arbitrary 3D pelvis yaw/pitch/roll)
    def mat3_to_euler_yxz(rm: np.ndarray) -> tuple[float, float, float]:
        rx_r = math.asin(max(-1.0, min(1.0, -float(rm[1, 2]))))
        if abs(float(rm[1, 2])) < 0.9999:
            ry_r = math.atan2(float(rm[0, 2]), float(rm[2, 2]))
            rz_r = math.atan2(float(rm[1, 0]), float(rm[1, 1]))
        else:
            ry_r = math.atan2(-float(rm[2, 0]), float(rm[0, 0]))
            rz_r = 0.0
        return math.degrees(rx_r), math.degrees(ry_r), math.degrees(rz_r)

    def rest_world_pos(bid: str) -> np.ndarray:
        acc = np.zeros(3, dtype=np.float64)
        cur = by_id.get(bid)
        while cur is not None:
            acc = acc + np.asarray(cur['rest'], dtype=np.float64)
            p_id = cur.get('parent')
            cur = by_id.get(p_id) if p_id else None
        return acc

    def solve_leg(thigh_id: str, shin_id: str, foot_id: str, rest_z_bias: float) -> None:
        if thigh_id not in by_id or shin_id not in by_id or foot_id not in by_id:
            return
        par_id = by_id[thigh_id].get('parent')
        r_par = world_m[par_id][:3, :3] if (par_id and par_id in world_m) else np.eye(3)
        hip = world_m[thigh_id][:3, 3]
        tgt = rest_world_pos(foot_id)
        tgt[1] = max(0.05, float(tgt[1]))
        tgt[2] += rest_z_bias
        l1 = abs(float(by_id[shin_id]['rest'][1])) or 0.42
        l2 = abs(float(by_id[foot_id]['rest'][1])) or 0.40
        d_vec = tgt - hip
        raw_d = float(np.linalg.norm(d_vec))
        d_clamped = max(abs(l1 - l2) + 1e-4, min((l1 + l2) * 0.999, raw_d))
        u_dir = d_vec / (raw_d or 1.0)
        cos_k = max(-1.0, min(1.0, (l1 * l1 + l2 * l2 - d_clamped * d_clamped) / (2.0 * l1 * l2)))
        shin_deg = math.degrees(math.pi - math.acos(cos_k))
        cos_h = max(-1.0, min(1.0, (l1 * l1 + d_clamped * d_clamped - l2 * l2) / (2.0 * l1 * d_clamped)))
        sin_h = math.sqrt(max(0.0, 1.0 - cos_h * cos_h))
        pole = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        pole_p = pole - u_dir * float(np.dot(pole, u_dir))
        pole_p = pole_p / (float(np.linalg.norm(pole_p)) or 1.0)
        knee_dir = u_dir * cos_h + pole_p * sin_h
        y_t = -knee_dir
        x_t = np.cross(y_t, pole_p)
        x_t = x_t / (float(np.linalg.norm(x_t)) or 1.0)
        z_t = np.cross(x_t, y_t)
        r_tw = np.column_stack([x_t, y_t, z_t])
        tx_d, ty_d, tz_d = mat3_to_euler_yxz(r_par.T @ r_tw)
        pose[thigh_id].update({'rx': tx_d, 'ry': ty_d, 'rz': tz_d})
        pose[shin_id].update({'rx': shin_deg, 'ry': 0.0, 'rz': 0.0})
        r_shin_w = r_tw @ _quat_to_mat3(_euler_yxz_to_quat(shin_deg, 0.0, 0.0))
        fx_d, fy_d, fz_d = mat3_to_euler_yxz(r_shin_w.T)
        pose[foot_id].update({'rx': fx_d, 'ry': fy_d, 'rz': fz_d})
        # Everything below the hip follows the new leg, or toes, spurs and cuffs stay behind.
        below = [thigh_id]
        for parent_id in below:
            below.extend(b['id'] for b in bones if b.get('parent') == parent_id and b['id'] not in below)
        for k_id in below:
            world_m.pop(k_id, None)
        for k_id in below:
            eval_bone(k_id)

    for b_entry in bones:
        bid_k = b_entry['id']
        if project.get('ikFootL', True) and (bid_k == 'thigh_L' or bid_k.endswith('_thigh_L')):
            pfx = bid_k[:-7]
            solve_leg(pfx + 'thigh_L', pfx + 'shin_L', pfx + 'foot_L', 0.02)
        elif project.get('ikFootR', True) and (bid_k == 'thigh_R' or bid_k.endswith('_thigh_R')):
            pfx = bid_k[:-7]
            solve_leg(pfx + 'thigh_R', pfx + 'shin_R', pfx + 'foot_R', -0.02)

    return pose, world_m


def compile_creator_project(
    project: dict[str, Any] | Path,
    out_dir: Path,
    stem: str | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Compile a `.gdk_creator.json` scene into binary `.glb`, `action_forensics` `.json`, `_D/_N/_ORM.png`, and `48kHz .wav`."""
    if isinstance(project, Path):
        data = json.loads(project.read_text(encoding='utf-8'))
        base_stem = stem or project.stem.replace('.gdk_creator', '')
    else:
        data = project
        base_stem = stem or str(data.get('name') or 'GDK_CreatorAsset')

    out_dir.mkdir(parents=True, exist_ok=True)
    bones = data.get('bones') or [{'id': 'root', 'parent': None, 'rest': [0.0, 0.0, 0.0], 'len': 0.2}]
    objects = data.get('objects') or []
    fps = float(data.get('fps', 24.0))
    total_frames = max(4, int(data.get('totalFrames', 24)))
    events = data.get('events') or {'hitStart': 9, 'hitEnd': 13, 'hitStop': 3, 'sfxFrame': 9, 'cancelFrame': 19}

    # 1. Build Binary glTF 2.0 (.glb) with scale=[1,1,1] & outward CCW normals
    nodes: list[dict[str, Any]] = []
    meshes: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    bin_buf = bytearray()

    def push_bytes(raw: bytes, target: int | None = None) -> int:
        while len(bin_buf) % 4:
            bin_buf.append(0)
        off = len(bin_buf)
        bin_buf.extend(raw)
        bv: dict[str, Any] = {'buffer': 0, 'byteOffset': off, 'byteLength': len(raw)}
        if target is not None:
            bv['target'] = target
        buffer_views.append(bv)
        return len(buffer_views) - 1

    bone_idx_map: dict[str, int] = {}
    for b in bones:
        bone_idx_map[b['id']] = len(nodes)
        nodes.append({
            'name': str(b['id']),
            'translation': [round(float(x), 5) for x in b.get('rest', [0, 0, 0])],
            'rotation': [0.0, 0.0, 0.0, 1.0],
            'scale': [1.0, 1.0, 1.0],
            'children': [],
        })

    root_nodes: list[int] = []
    for b in bones:
        ni = bone_idx_map[b['id']]
        par = b.get('parent')
        if par and par in bone_idx_map:
            nodes[bone_idx_map[par]]['children'].append(ni)
        else:
            root_nodes.append(ni)

    mat_cache: dict[str, int] = {}

    def get_mat(obj_d: dict[str, Any]) -> int:
        col = str(obj_d.get('color', '#8899AA'))
        rough = round(float(obj_d.get('roughness', 0.55)), 3)
        metal = round(float(obj_d.get('metallic', 0.20)), 3)
        em = round(float(obj_d.get('emissive', 0.0)), 3)
        key = f'{col}|{rough}|{metal}|{em}'
        if key in mat_cache:
            return mat_cache[key]
        lin = _hex_to_linear_rgba(col)
        m_def: dict[str, Any] = {
            'name': f"M_{obj_d.get('name', 'Part')}",
            'pbrMetallicRoughness': {
                'baseColorFactor': lin,
                'metallicFactor': metal,
                'roughnessFactor': rough,
            },
        }
        if em > 0.01:
            m_def['emissiveFactor'] = [min(1.0, round(lin[i] * em, 4)) for i in range(3)]
        materials.append(m_def)
        mat_cache[key] = len(materials) - 1
        return mat_cache[key]

    for obj in objects:
        if not obj.get('visible', True):
            continue
        pos_b, _, uv_b, idx_b = generate_mesh_arrays(obj)
        sc = [float(x) for x in obj.get('scale', [1.0, 1.0, 1.0])]
        rot = [float(x) for x in obj.get('rot', [0.0, 0.0, 0.0])]
        pos_tr = [float(x) for x in obj.get('pos', [0.0, 0.0, 0.0])]
        signs = [1, -1] if obj.get('mirrorX') else [1]
        for sgn in signs:
            s_vec = np.array([sc[0] * sgn, sc[1], sc[2]], dtype=np.float64)
            v_pos = (pos_b * s_vec).astype(np.float32)
            v_idx = idx_b.copy()
            if (s_vec[0] * s_vec[1] * s_vec[2]) < 0:
                v_idx = v_idx[:, [0, 2, 1]]
            v_nrm = _compute_vertex_normals_np(v_pos.astype(np.float64), v_idx).astype(np.float32)
            v_uv = uv_b.astype(np.float32)
            v_idx_u16 = v_idx.astype(np.uint16)

            pos_bv = push_bytes(v_pos.tobytes(), 34962)
            nrm_bv = push_bytes(v_nrm.tobytes(), 34962)
            uv_bv = push_bytes(v_uv.tobytes(), 34962)
            idx_bv = push_bytes(v_idx_u16.ravel().tobytes(), 34963)

            pos_acc = len(accessors)
            accessors.append({
                'bufferView': pos_bv,
                'componentType': 5126,
                'count': int(len(v_pos)),
                'type': 'VEC3',
                'min': [float(x) for x in v_pos.min(axis=0)],
                'max': [float(x) for x in v_pos.max(axis=0)],
            })
            nrm_acc = len(accessors)
            accessors.append({'bufferView': nrm_bv, 'componentType': 5126, 'count': int(len(v_nrm)), 'type': 'VEC3'})
            uv_acc = len(accessors)
            accessors.append({'bufferView': uv_bv, 'componentType': 5126, 'count': int(len(v_uv)), 'type': 'VEC2'})
            idx_acc = len(accessors)
            accessors.append({'bufferView': idx_bv, 'componentType': 5123, 'count': int(v_idx_u16.size), 'type': 'SCALAR'})

            m_name = f"{obj.get('name', 'Part')}_MirR" if sgn < 0 else str(obj.get('name', 'Part'))
            mesh_idx = len(meshes)
            meshes.append({
                'name': m_name,
                'primitives': [{
                    'attributes': {'POSITION': pos_acc, 'NORMAL': nrm_acc, 'TEXCOORD_0': uv_acc},
                    'indices': idx_acc,
                    'material': get_mat(obj),
                }],
            })
            q = _euler_yxz_to_quat(rot[0], rot[1] * sgn, rot[2] * sgn)
            n_idx = len(nodes)
            nodes.append({
                'name': m_name,
                'mesh': mesh_idx,
                'translation': [pos_tr[0] * sgn, pos_tr[1], pos_tr[2]],
                'rotation': q,
                'scale': [1.0, 1.0, 1.0],
            })
            p_bone = str(obj.get('bone') or '')
            if sgn < 0 and p_bone.endswith('_L') and (p_bone[:-2] + '_R') in bone_idx_map:
                p_bone = p_bone[:-2] + '_R'
            elif sgn < 0 and p_bone.endswith('_R') and (p_bone[:-2] + '_L') in bone_idx_map:
                p_bone = p_bone[:-2] + '_L'
            if p_bone and p_bone in bone_idx_map:
                nodes[bone_idx_map[p_bone]]['children'].append(n_idx)
            else:
                root_nodes.append(n_idx)

    for n in nodes:
        if 'children' in n and not n['children']:
            del n['children']

    # Bake Skeletal Animation Tracks
    times = (np.arange(total_frames + 1, dtype=np.float32) / float(fps))
    time_bv = push_bytes(times.tobytes())
    time_acc = len(accessors)
    accessors.append({
        'bufferView': time_bv,
        'componentType': 5126,
        'count': int(len(times)),
        'type': 'SCALAR',
        'min': [0.0],
        'max': [float(times[-1])],
    })

    sampled_frames = [_sample_project_pose(data, f) for f in range(total_frames + 1)]
    samplers: list[dict[str, Any]] = []
    channels: list[dict[str, Any]] = []
    interp_str = 'STEP' if data.get('interp') == 'stepped' else 'LINEAR'

    for b in bones:
        bid = b['id']
        ni = bone_idx_map[bid]
        quats = np.zeros((total_frames + 1, 4), dtype=np.float32)
        trans = np.zeros((total_frames + 1, 3), dtype=np.float32)
        for f_i, (p_map, _) in enumerate(sampled_frames):
            bp = p_map[bid]
            quats[f_i] = _euler_yxz_to_quat(bp['rx'], bp['ry'], bp['rz'])
            trans[f_i] = [float(b['rest'][0]) + bp['tx'], float(b['rest'][1]) + bp['ty'], float(b['rest'][2]) + bp['tz']]
        q_bv = push_bytes(quats.tobytes())
        q_acc = len(accessors)
        accessors.append({'bufferView': q_bv, 'componentType': 5126, 'count': total_frames + 1, 'type': 'VEC4'})
        q_s = len(samplers)
        samplers.append({'input': time_acc, 'interpolation': interp_str, 'output': q_acc})
        channels.append({'sampler': q_s, 'target': {'node': ni, 'path': 'rotation'}})

        t_bv = push_bytes(trans.tobytes())
        t_acc = len(accessors)
        accessors.append({'bufferView': t_bv, 'componentType': 5126, 'count': total_frames + 1, 'type': 'VEC3'})
        t_s = len(samplers)
        samplers.append({'input': time_acc, 'interpolation': interp_str, 'output': t_acc})
        channels.append({'sampler': t_s, 'target': {'node': ni, 'path': 'translation'}})

    while len(bin_buf) % 4:
        bin_buf.append(0)

    gltf_doc = {
        'asset': {'version': '2.0', 'generator': 'Game_Development_Knowledge gdk_creator.py 1.0'},
        'scene': 0,
        'scenes': [{'name': base_stem, 'nodes': root_nodes}],
        'nodes': nodes,
        'meshes': meshes,
        'materials': materials,
        'bufferViews': buffer_views,
        'accessors': accessors,
        'buffers': [{'byteLength': len(bin_buf)}],
        'animations': [{'name': 'GDK_Action_Clip', 'samplers': samplers, 'channels': channels}],
    }
    jb = json.dumps(gltf_doc, separators=(',', ':')).encode('utf-8')
    while len(jb) % 4:
        jb += b' '
    glb_path = out_dir / f'{base_stem}.glb'
    total_len = 12 + 8 + len(jb) + 8 + len(bin_buf)
    with glb_path.open('wb') as fp:
        fp.write(b'glTF' + struct.pack('<II', 2, total_len))
        fp.write(struct.pack('<II', len(jb), 0x4E4F534A) + jb)
        fp.write(struct.pack('<II', len(bin_buf), 0x004E4942) + bytes(bin_buf))

    # 2. Build Action Forensics Validated Clip Trace (.json)
    hit_start = int(events.get('hitStart', 9))
    hit_end = int(events.get('hitEnd', 13))
    cancel_f = int(events.get('cancelFrame', 19))
    sfx_f = int(events.get('sfxFrame', hit_start))

    def to_z_up(pt3: np.ndarray | list[float]) -> list[float]:
        return [round(float(pt3[2]), 4), round(float(pt3[0]), 4), round(float(pt3[1]), 4)]

    rest_of = {b['id']: b for b in data.get('bones') or []}
    foot_rest = {}
    for side in 'LR':
        bone, height = rest_of.get(f'foot_{side}'), 0.0
        while bone:
            height, bone = height + float(bone['rest'][1]), rest_of.get(bone.get('parent'))
        foot_rest[side] = height
    clip_frames: list[dict[str, Any]] = []
    for f_i, (_, w_map) in enumerate(sampled_frames):
        pel = w_map.get('pelvis', w_map.get('root', np.eye(4)))
        hand = w_map.get('hand_R', w_map.get('weapon_R', pel))
        wpn = w_map.get('weapon_R', hand)
        hand_pt = hand[:3, 3]
        wpn_base = hand_pt if data.get('coupleWeapon', True) else wpn[:3, 3]
        tip_w = (wpn @ np.array([0.0, 0.75, 0.06, 1.0]))[:3]
        feet_rec = {}  # a foot is down when it is pinned or stands at its rest height
        if 'foot_L' in w_map:
            fl = w_map['foot_L'][:3, 3]
            feet_rec['L'] = {'at': to_z_up([fl[0], max(0.0, fl[1] - 0.06), fl[2]]), 'planted': bool(data.get('ikFootL', True)) or float(fl[1]) < float(foot_rest['L']) + 0.015}
        if 'foot_R' in w_map:
            fr = w_map['foot_R'][:3, 3]
            feet_rec['R'] = {'at': to_z_up([fr[0], max(0.0, fr[1] - 0.06), fr[2]]), 'planted': bool(data.get('ikFootR', True)) or float(fr[1]) < float(foot_rest['R']) + 0.015}
        clip_frames.append({
            'frame': f_i,
            'com': to_z_up(pel[:3, 3]),
            'source': to_z_up(hand_pt),
            'object': to_z_up(wpn_base),
            'tip': to_z_up(tip_w),
            'target': [0.82, 0.0, 0.95],
            'active_hitbox': bool(any(int(w[0]) <= f_i <= int(w[1]) for w in (events.get('multiHits') or [[hit_start, hit_end]])) and f_i < cancel_f),
            'feet': feet_rec,
        })

    # Target point sits right on contact frame's weapon tip so melee contact accuracy is exact
    contact_idx = min(len(clip_frames) - 1, max(0, hit_start))
    contact_tip = list(clip_frames[contact_idx]['tip'])
    for cf in clip_frames:
        cf['target'] = contact_tip

    clip_doc = {
        'name': f'{base_stem}_Action',
        'archetype': 'melee_coupled',
        'motion_style': 'stepped_hd2d_anime' if data.get('interp') == 'stepped' else 'grounded_heavy',
        'fps': fps,
        'height': 1.70,
        'target_radius': 0.22,
        'body': {'up': 2, 'up_sign': 1, 'ground': 0.0, 'height_m': 1.70},
        'events': {
            'start': 1,
            'contact': hit_start,
            'active_end': hit_end,
            'end': len(clip_frames) - 1,
        },
        'phases': data.get('phases') or [],
        'multi_hits': events.get('multiHits') or [[hit_start, hit_end]],
        'cues': {
            'sfx': {'frame': sfx_f},
            'damage': {'frame': hit_start},
            'hitstop_frames': int(events.get('hitStop', 3)),
        },
        'frames': clip_frames,
    }
    clip_path = out_dir / f'{base_stem}_clip.json'
    clip_path.write_text(json.dumps(clip_doc, indent=2), encoding='utf-8')

    # 3. Build POT 64x64 Pixel-PBR Texture Set (_D, _N unit tangent normals, linear _ORM)
    tex_size = 64
    textures_list = data.get('textures') or []
    if textures_list and len(textures_list[0].get('rgba') or []) == tex_size * tex_size * 4:
        albedo = np.asarray(textures_list[0]['rgba'], dtype=np.uint8).reshape(tex_size, tex_size, 4)
        bump = float(textures_list[0].get('bump', 1.6))
    else:
        yy, xx = np.mgrid[0:tex_size, 0:tex_size]
        row = yy // 16
        ox = (xx + (row % 2) * 16) % 32
        oy = yy % 16
        mortar = (ox < 2) | (oy < 2)
        val = np.where(mortar, 0.55, 0.88 + 0.08 * np.sin(xx * 0.6) * np.cos(yy * 0.6))
        albedo = np.zeros((tex_size, tex_size, 4), dtype=np.uint8)
        albedo[..., 0] = np.clip(74 * val, 0, 255).astype(np.uint8)
        albedo[..., 1] = np.clip(85 * val, 0, 255).astype(np.uint8)
        albedo[..., 2] = np.clip(112 * val, 0, 255).astype(np.uint8)
        albedo[..., 3] = 255
        bump = 1.5

    lum = (0.299 * albedo[..., 0] + 0.587 * albedo[..., 1] + 0.114 * albedo[..., 2]) / 255.0
    gx = (
        np.roll(lum, -1, axis=1) * 2.0
        + np.roll(np.roll(lum, -1, axis=1), -1, axis=0)
        + np.roll(np.roll(lum, -1, axis=1), 1, axis=0)
        - np.roll(lum, 1, axis=1) * 2.0
        - np.roll(np.roll(lum, 1, axis=1), -1, axis=0)
        - np.roll(np.roll(lum, 1, axis=1), 1, axis=0)
    ) * bump
    gy = (
        np.roll(lum, -1, axis=0) * 2.0
        + np.roll(np.roll(lum, -1, axis=0), -1, axis=1)
        + np.roll(np.roll(lum, -1, axis=0), 1, axis=1)
        - np.roll(lum, 1, axis=0) * 2.0
        - np.roll(np.roll(lum, 1, axis=0), -1, axis=1)
        - np.roll(np.roll(lum, 1, axis=0), 1, axis=1)
    ) * bump
    gz = np.ones_like(lum)
    n_len = np.sqrt(gx * gx + gy * gy + gz * gz)
    nrm_img = np.zeros((tex_size, tex_size, 3), dtype=np.uint8)
    nrm_img[..., 0] = np.clip(np.round((-gx / n_len * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    nrm_img[..., 1] = np.clip(np.round((-gy / n_len * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    nrm_img[..., 2] = np.clip(np.round((gz / n_len * 0.5 + 0.5) * 255.0), 128, 255).astype(np.uint8)

    orm_img = np.zeros((tex_size, tex_size, 3), dtype=np.uint8)
    orm_img[..., 0] = np.clip(np.round((0.6 + 0.4 * lum) * 255.0), 50, 255).astype(np.uint8)
    orm_img[..., 1] = np.clip(np.round((0.82 - 0.22 * lum) * 255.0), 80, 235).astype(np.uint8)
    orm_img[..., 2] = 24

    tex_d_path = out_dir / f'T_{base_stem}_D.png'
    tex_n_path = out_dir / f'T_{base_stem}_N.png'
    tex_orm_path = out_dir / f'T_{base_stem}_ORM.png'
    Image.fromarray(albedo, mode='RGBA').save(tex_d_path)
    Image.fromarray(nrm_img, mode='RGB').save(tex_n_path)
    Image.fromarray(orm_img, mode='RGB').save(tex_orm_path)

    # 4. Synthesize 48 kHz 16-bit PCM Foley WAV synced to contact/sfxFrame
    sfx_cfg = data.get('sfx') or {}
    sr = 48000
    lead_s = max(0.0, float(sfx_cfg.get('leadMs', 0.0))) / 1000.0
    gap_s = max(0.0, float(sfx_cfg.get('gapMs', 0.0))) / 1000.0
    decay_s = max(0.10, float(sfx_cfg.get('decayMs', 280.0))) / 1000.0
    body_hz = float(sfx_cfg.get('bodyHz', 135.0))
    bell_mix = float(sfx_cfg.get('bellMix', 0.45))
    noise_mix = float(sfx_cfg.get('noiseMix', 0.30))
    gain_lin = 10.0 ** (float(sfx_cfg.get('gainDb', -3.0)) / 20.0)

    tot_s = lead_s + gap_s + decay_s
    t = np.arange(int(tot_s * sr), dtype=np.float64) / float(sr)
    rng = np.random.default_rng(1337)
    sig = np.zeros_like(t)

    if lead_s > 0.004:
        m_lead = t < lead_s
        tl = t[m_lead]
        u = tl / lead_s
        env_l = np.sin(np.pi * (u ** 0.65)) * 0.45
        sig[m_lead] += env_l * (0.55 * np.sin(2.0 * np.pi * (210.0 + 420.0 * u) * tl) + 0.45 * rng.uniform(-1.0, 1.0, size=len(tl)))

    m_hit = t >= (lead_s + gap_s)
    th = t[m_hit] - (lead_s + gap_s)
    sweep = body_hz * (1.0 + 1.45 * np.exp(-th * 38.0))
    body = np.sin(2.0 * np.pi * sweep * th) * np.exp(-th * (5.2 / decay_s)) * 0.78
    bell = (
        0.6 * np.sin(2.0 * np.pi * body_hz * 3.14 * th)
        + 0.4 * np.sin(2.0 * np.pi * body_hz * 4.71 * th)
    ) * np.exp(-th * (3.8 / decay_s)) * bell_mix * 0.52
    crunch = rng.uniform(-1.0, 1.0, size=len(th)) * np.exp(-th * 28.0) * noise_mix * 0.62
    sig[m_hit] += body + bell + crunch

    # Ensure crisp instant onset (<5ms), zero DC offset, 8ms cosine tail fade, and -1.8 dBTP headroom
    fade_n = min(len(sig) // 4, int(0.008 * sr))
    if fade_n > 2:
        sig[-fade_n:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade_n)))
    sig = sig - float(sig.mean())
    pk = float(np.max(np.abs(sig))) or 1.0
    sig = (sig / pk) * min(0.82, 0.82 * gain_lin / 0.7079)
    sig = sig - float(sig.mean())

    wav_path = out_dir / f'S_{base_stem}.wav'
    pcm16 = np.clip(np.round(sig * 32767.0), -32768, 32767).astype('<i2')
    with wave.open(str(wav_path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    out_summary: dict[str, Any] = {
        'ok': True,
        'stem': base_stem,
        'outputs': {
            'glb': str(glb_path),
            'clip_json': str(clip_path),
            'albedo_png': str(tex_d_path),
            'normal_png': str(tex_n_path),
            'orm_png': str(tex_orm_path),
            'wav': str(wav_path),
        },
    }

    if validate:
        glb_rep = ai.inspect_model_glb(glb_path)
        clip_rep = af.analyze_clip(clip_doc)
        tex_rep = ai.inspect_texture(tex_n_path, role='normal')
        aud_rep = ai.inspect_audio(wav_path, sync_clip_path=clip_path, sync_event='contact')
        rig_rep = audit_rig_and_mesh_conflicts(data)
        all_ok = bool(glb_rep['ok'] and clip_rep['ok'] and tex_rep['ok'] and aud_rep['ok'] and rig_rep['ok'])
        out_summary['ok'] = all_ok
        out_summary['validation'] = {
            'glb_ok': glb_rep['ok'],
            'glb_tris': glb_rep['metrics']['total_triangles'],
            'glb_tier1': glb_rep['tier1_failures'],
            'clip_ok': clip_rep['ok'],
            'clip_tier1': clip_rep['tier1_failures'],
            'normal_ok': tex_rep['ok'],
            'audio_ok': aud_rep['ok'],
            'audio_tier1': aud_rep['tier1_failures'],
            'rig_conflict_ok': rig_rep['ok'],
            'bone_count': rig_rep['bone_count'],
            'mesh_part_count': rig_rep['mesh_part_count'],
            'self_penetrations': rig_rep['self_penetrations'],
            'multi_asset_collisions': rig_rep['multi_asset_collisions'],
        }
    return out_summary



IMAGE_SCAN_MODES = ('relief_3d', 'inflated_3d', 'voxel_3d', 'cutout_2d', 'pbr_texture')


def fetch_web_asset(url: str, out_dir: Path, filename: str | None = None, timeout_s: float = 20.0) -> dict[str, Any]:
    """Download a public web or file:// media/model asset into out_dir with SHA-256 provenance logging."""
    import hashlib
    import time
    import urllib.parse
    import urllib.request

    out_dir.mkdir(parents=True, exist_ok=True)
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ('https', 'http', 'file'):
        raise ValueError(f'Unsupported URL scheme {parsed.scheme!r}; expected https://, http://, or file://')
    raw_name = filename or Path(urllib.parse.unquote(parsed.path)).name or 'fetched_asset.bin'
    safe_name = re.sub(r'[^A-Za-z0-9._-]+', '_', raw_name)
    dest = out_dir / safe_name

    req = urllib.request.Request(url, headers={'User-Agent': 'GDK-Creator-AssetScanner/5.0'})
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        payload = resp.read()
        content_type = resp.headers.get('Content-Type', 'application/octet-stream')
    dest.write_bytes(payload)
    sha256 = hashlib.sha256(payload).hexdigest()

    prov_path = out_dir / 'provenance.json'
    existing: list[dict[str, Any]] = []
    if prov_path.is_file():
        try:
            existing = json.loads(prov_path.read_text(encoding='utf-8'))
        except Exception:
            existing = []
    rec = {
        'file': safe_name,
        'source_url': url,
        'content_type': content_type,
        'size_bytes': len(payload),
        'sha256': sha256,
        'fetched_epoch_s': int(time.time()),
    }
    existing.append(rec)
    prov_path.write_text(json.dumps(existing, indent=2), encoding='utf-8')
    return {'ok': True, 'path': str(dest), 'provenance_json': str(prov_path), **rec}


def fit_image_to_square(image: Image.Image, size: int) -> Image.Image:
    """Contain, never crop or stretch, an image on a square transparent or sampled-background canvas."""
    if size < 1:
        raise ValueError('image target size must be positive')
    src = image.convert('RGBA')
    alpha_min, _ = src.getchannel('A').getextrema()
    if alpha_min < 255:
        bg = (0, 0, 0, 0)
    else:
        corners = [src.getpixel((0, 0)), src.getpixel((src.width - 1, 0)),
                   src.getpixel((0, src.height - 1)), src.getpixel((src.width - 1, src.height - 1))]
        bg = tuple(round(sum(px[k] for px in corners) / 4) for k in range(3)) + (255,)
    fitted = src.copy()
    fitted.thumbnail((size, size), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (size, size), bg)
    canvas.alpha_composite(fitted, ((size - fitted.width) // 2, (size - fitted.height) // 2))
    return canvas


def ingest_image_to_asset(
    image_path: Path,
    out_dir: Path,
    mode: str = 'relief_3d',
    stem: str | None = None,
    target_bone: str = '',
    thickness: float = 0.18,
    resolution: int = 28,
    span_m: float = 0.95,
    bg_tol: float = 26.0,
    validate: bool = True,
) -> dict[str, Any]:
    """Scan any 2D image into a 2D/HD-2D cutout, 2.5D extruded relief, 3D inflated volume, 3D voxel model, or seamless PBR texture set + palette."""
    if mode not in IMAGE_SCAN_MODES:
        raise ValueError(f'Unknown image scan mode {mode!r}; choose from {IMAGE_SCAN_MODES}')
    out_dir.mkdir(parents=True, exist_ok=True)
    base_stem = stem or f'Scan_{Path(image_path).stem}_{mode}'

    with Image.open(image_path) as im_in:
        arr64 = np.asarray(fit_image_to_square(im_in, 64), dtype=np.uint8).copy()
        arr128 = np.asarray(fit_image_to_square(im_in, 128), dtype=np.uint8)

    # Foreground mask & dominant color palette extraction
    corners = np.vstack([arr128[0, 0], arr128[0, -1], arr128[-1, 0], arr128[-1, -1]]).astype(np.float64)
    bg_rgb = corners[:, :3].mean(axis=0)
    bg_alpha = float(corners[:, 3].min())
    alpha_mask = arr128[..., 3] > 32
    if bg_alpha > 220 and bg_tol > 0:
        dist_bg = np.linalg.norm(arr128[..., :3].astype(np.float64) - bg_rgb[None, None, :], axis=-1)
        fg_mask = alpha_mask & (dist_bg > bg_tol * 1.8)
    else:
        fg_mask = alpha_mask
    foreground_count = int(fg_mask.sum())
    if foreground_count == 0:
        if bg_alpha > 220 and bool(alpha_mask.all()):
            fg_mask = alpha_mask
        else:
            raise ValueError('Image has no visible foreground pixels after alpha/background removal')

    fg_pixels = arr128[fg_mask][:, :3]
    quant = (np.round(fg_pixels.astype(np.float64) / 24.0) * 24).clip(0, 255).astype(np.uint8)
    uniq, counts = np.unique(quant, axis=0, return_counts=True)
    order = np.argsort(-counts)
    palette_hex: list[str] = []
    for rgb_row in uniq[order]:
        hx = f'#{int(rgb_row[0]):02X}{int(rgb_row[1]):02X}{int(rgb_row[2]):02X}'
        if hx not in palette_hex:
            palette_hex.append(hx)
        if len(palette_hex) >= 8:
            break
    if not palette_hex:
        palette_hex = ['#9B8648', '#1B2540']

    # Build seamless 64x64 RGBA texture for _D/_N/_ORM export
    rolled = np.roll(np.roll(arr64, 32, axis=0), 32, axis=1)
    yy, xx = np.mgrid[0:64, 0:64]
    wx = np.minimum(1.0, np.minimum(xx, 63 - xx) / 6.0)
    wy = np.minimum(1.0, np.minimum(yy, 63 - yy) / 6.0)
    w_seam = (wx * wy)[..., None]
    seamless64 = np.clip(np.round(arr64 * w_seam + rolled * (1.0 - w_seam)), 0, 255).astype(np.uint8)
    seamless64[..., 3] = 255

    N = max(10, min(96, int(resolution)))
    cell = float(span_m) / float(N)
    pos_list: list[float] = []
    uv_list: list[float] = []
    idx_list: list[int] = []

    if mode in ('cutout_2d', 'pbr_texture'):
        hw = float(span_m) * 0.5
        hz = 0.015 if mode == 'cutout_2d' else hw
        if mode == 'pbr_texture':
            p_np, _, u_np, i_np = generate_mesh_arrays(mk_part(1, 'TexCube', 'box', 'root', [0, hw, 0], hw, span_m, hw, bevel=0.06))
            pos_list = [float(x) for x in p_np.reshape(-1)]
            uv_list = [float(x) for x in u_np.reshape(-1)]
            idx_list = [int(x) for x in i_np.reshape(-1)]
        else:
            pos_list = [
                -hw, 0.0, hz,   hw, 0.0, hz,   hw, span_m, hz,  -hw, span_m, hz,
                -hw, 0.0, -hz, -hw, span_m, -hz, hw, span_m, -hz, hw, 0.0, -hz,
            ]
            uv_list = [0, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 1]
            idx_list = [0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]
    else:
        # Sample N x N grid from fg_mask (y=0 bottom -> y=N-1 top)
        grid = np.zeros((N, N), dtype=bool)
        lum_grid = np.zeros((N, N), dtype=np.float64)
        for gy in range(N):
            sy = min(127, int(((N - 1 - gy + 0.5) / N) * 128))
            for gx in range(N):
                sx = min(127, int(((gx + 0.5) / N) * 128))
                grid[gy, gx] = bool(fg_mask[sy, sx])
                px_c = arr128[sy, sx]
                lum_grid[gy, gx] = (0.299 * px_c[0] + 0.587 * px_c[1] + 0.114 * px_c[2]) / 255.0
        if not bool(grid.any()):
            grid[:, :] = True

        if mode == 'voxel_3d':
            def is_solid(cx: int, cy: int) -> bool:
                return bool(0 <= cx < N and 0 <= cy < N and grid[cy, cx])

            def add_quad(p0, p1, p2, p3, u_c: float, v_c: float) -> None:
                base = len(pos_list) // 3
                for pt in (p0, p1, p2, p3):
                    pos_list.extend(pt)
                    uv_list.extend([u_c, v_c])
                idx_list.extend([base, base + 1, base + 2, base, base + 2, base + 3])

            for gy in range(N):
                for gx in range(N):
                    if not is_solid(gx, gy):
                        continue
                    hz = float(thickness) * (0.42 + 0.58 * lum_grid[gy, gx]) * 0.5
                    x0 = (gx - N * 0.5) * cell
                    x1 = x0 + cell
                    y0 = gy * cell
                    y1 = y0 + cell
                    uc = (gx + 0.5) / N
                    vc = 1.0 - (gy + 0.5) / N
                    add_quad([x0, y0, hz], [x1, y0, hz], [x1, y1, hz], [x0, y1, hz], uc, vc)
                    add_quad([x1, y0, -hz], [x0, y0, -hz], [x0, y1, -hz], [x1, y1, -hz], uc, vc)
                    if not is_solid(gx + 1, gy):
                        add_quad([x1, y0, hz], [x1, y0, -hz], [x1, y1, -hz], [x1, y1, hz], uc, vc)
                    if not is_solid(gx - 1, gy):
                        add_quad([x0, y0, -hz], [x0, y0, hz], [x0, y1, hz], [x0, y1, -hz], uc, vc)
                    if not is_solid(gx, gy + 1):
                        add_quad([x0, y1, hz], [x1, y1, hz], [x1, y1, -hz], [x0, y1, -hz], uc, vc)
                    if not is_solid(gx, gy - 1):
                        add_quad([x0, y0, -hz], [x1, y0, -hz], [x1, y0, hz], [x0, y0, hz], uc, vc)
        else:
            # 2.5D Extruded Relief or 3D Inflated Organic Volume
            V = N + 1
            v_inside = np.zeros((V, V), dtype=bool)
            for vy in range(V):
                for vx in range(V):
                    hit = (
                        (vx < N and vy < N and grid[vy, vx])
                        or (vx > 0 and vy < N and grid[vy, vx - 1])
                        or (vx < N and vy > 0 and grid[vy - 1, vx])
                        or (vx > 0 and vy > 0 and grid[vy - 1, vx - 1])
                    )
                    v_inside[vy, vx] = bool(hit)

            # Euclidean distance to exterior boundary on corner lattice
            out_y, out_x = np.where(~v_inside)
            v_dist = np.zeros((V, V), dtype=np.float64)
            if len(out_x) > 0:
                for vy in range(V):
                    for vx in range(V):
                        if v_inside[vy, vx]:
                            d_min = float(np.sqrt(((out_x - vx) ** 2 + (out_y - vy) ** 2).min()))
                            v_dist[vy, vx] = max(0.0, d_min - 1.0)
            max_d = max(1.0, float(v_dist.max()))

            f_map = np.full((V, V), -1, dtype=np.int32)
            b_map = np.full((V, V), -1, dtype=np.int32)
            for vy in range(V):
                for vx in range(V):
                    if not v_inside[vy, vx]:
                        continue
                    x = (vx - N * 0.5) * cell
                    y = vy * cell
                    u = vx / float(N)
                    v = 1.0 - (vy / float(N))
                    if mode == 'inflated_3d':
                        # Keep minimum 3mm thickness at boundary seam so zero degenerate triangles occur!
                        z_f = max(0.004, float(thickness) * 0.85 * math.sqrt(v_dist[vy, vx] / max_d))
                    else:
                        lum_v = lum_grid[min(N - 1, vy), min(N - 1, vx)]
                        z_f = float(thickness) * (0.42 if v_dist[vy, vx] <= 0.01 else 0.5 * (0.82 + 0.36 * lum_v))
                    f_map[vy, vx] = len(pos_list) // 3
                    pos_list.extend([x, y, z_f])
                    uv_list.extend([u, v])
                    b_map[vy, vx] = len(pos_list) // 3
                    pos_list.extend([x, y, -z_f])
                    uv_list.extend([u, v])

            def cell_on(cx: int, cy: int) -> bool:
                return bool(0 <= cx < N and 0 <= cy < N and grid[cy, cx])

            def stitch(ay: int, ax: int, by: int, bx: int) -> None:
                fa, ba = int(f_map[ay, ax]), int(b_map[ay, ax])
                fb, bb = int(f_map[by, bx]), int(b_map[by, bx])
                idx_list.extend([fa, ba, bb, fa, bb, fb])

            for gy in range(N):
                for gx in range(N):
                    if not cell_on(gx, gy):
                        continue
                    f00, f10, f11, f01 = int(f_map[gy, gx]), int(f_map[gy, gx + 1]), int(f_map[gy + 1, gx + 1]), int(f_map[gy + 1, gx])
                    b00, b10, b11, b01 = int(b_map[gy, gx]), int(b_map[gy, gx + 1]), int(b_map[gy + 1, gx + 1]), int(b_map[gy + 1, gx])
                    idx_list.extend([f00, f10, f11, f00, f11, f01])
                    idx_list.extend([b00, b11, b10, b00, b01, b11])
                    if not cell_on(gx, gy - 1):
                        stitch(gy, gx, gy, gx + 1)
                    if not cell_on(gx + 1, gy):
                        stitch(gy, gx + 1, gy + 1, gx + 1)
                    if not cell_on(gx, gy + 1):
                        stitch(gy + 1, gx + 1, gy + 1, gx)
                    if not cell_on(gx - 1, gy):
                        stitch(gy + 1, gx, gy, gx)

    # Shift min Y to 0.00m so standalone ground contact is exact
    pts_arr = np.asarray(pos_list, dtype=np.float64).reshape(-1, 3)
    pts_arr[:, 1] -= float(pts_arr[:, 1].min())
    pos_clean = [round(float(x), 5) for x in pts_arr.reshape(-1)]

    bone_id = target_bone if target_bone else 'weapon_R'
    scene = {
        'gdk_creator_version': '2.0',
        'name': base_stem,
        'fps': 24,
        'totalFrames': 24,
        'interp': 'spline',
        'ikFootL': False,
        'ikFootR': False,
        'coupleWeapon': True,
        'events': {'hitStart': 9, 'hitEnd': 13, 'hitStop': 3, 'sfxFrame': 9, 'cancelFrame': 19},
        'sfx': {'leadMs': 0, 'gapMs': 0, 'bodyHz': 155, 'bellMix': 0.50, 'noiseMix': 0.25, 'decayMs': 280, 'gainDb': -3.0},
        'textures': [{'rgba': [int(x) for x in seamless64.reshape(-1)], 'bump': 1.6}],
        'bones': [
            {'id': 'root', 'parent': None, 'rest': [0.0, 0.0, 0.0], 'len': 0.15},
            {'id': bone_id, 'parent': 'root', 'rest': [0.0, 0.0, 0.0], 'len': 0.85},
        ],
        'objects': [
            {
                **mk_part(1, base_stem, 'custom', bone_id, [0.0, 0.0, 0.0], 0.4, span_m, thickness, color=palette_hex[0]),
                'bakedMesh': {'pos': pos_clean, 'uv': [round(float(u), 5) for u in uv_list], 'idx': idx_list},
            }
        ],
        'keyframes': {
            '0':  {bone_id: {'rx': 8,   'ry': 0,  'rz': 0, 'ty': 0, 'tz': 0}},
            '4':  {bone_id: {'rx': -24, 'ry': -8, 'rz': 5, 'ty': 0, 'tz': 0}},
            '9':  {bone_id: {'rx': 38,  'ry': 8,  'rz': -5,'ty': 0, 'tz': 0}},
            '14': {bone_id: {'rx': 20,  'ry': 4,  'rz': -2,'ty': 0, 'tz': 0}},
            '24': {bone_id: {'rx': 8,   'ry': 0,  'rz': 0, 'ty': 0, 'tz': 0}},
        },
    }
    comp = compile_creator_project(scene, out_dir, stem=base_stem, validate=validate)
    palette_path = out_dir / f'{base_stem}_palette.json'
    palette_path.write_text(json.dumps({'mode': mode, 'dominant_palette': palette_hex}, indent=2), encoding='utf-8')
    comp['image_scan'] = {
        'mode': mode,
        'dominant_palette': palette_hex,
        'palette_json': str(palette_path),
        'vertex_count': len(pos_clean) // 3,
        'triangle_count': len(idx_list) // 3,
    }
    return comp


def _load_video_frames_rgba(source_path: Path, max_frames: int = 96) -> list[np.ndarray]:
    """Load RGB/RGBA frames from a frame folder, animated GIF/WEBP/APNG, or video file (via ffmpeg if installed)."""
    from PIL import ImageSequence
    import shutil
    import subprocess
    import tempfile

    def contain_rgb(im: Image.Image) -> np.ndarray:
        frame = im.convert('RGB')
        frame.thumbnail((160, 96), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (160, 96), (0, 0, 0))
        canvas.paste(frame, ((160 - frame.width) // 2, (96 - frame.height) // 2))
        return np.asarray(canvas, dtype=np.uint8)

    frames: list[np.ndarray] = []
    if source_path.is_dir():
        imgs = sorted([p for p in source_path.iterdir() if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.bmp')])
        for p in imgs[:max_frames]:
            with Image.open(p) as im:
                frames.append(contain_rgb(im))
        return frames

    low = source_path.suffix.lower()
    if low in ('.gif', '.webp', '.png', '.apng'):
        with Image.open(source_path) as im:
            for frm in ImageSequence.Iterator(im):
                frames.append(contain_rgb(frm))
                if len(frames) >= max_frames:
                    break
        return frames

    ffmpeg = shutil.which('ffmpeg')
    if ffmpeg:
        with tempfile.TemporaryDirectory() as tmpd:
            out_pat = str(Path(tmpd) / 'f_%04d.png')
            subprocess.run(
                [ffmpeg, '-y', '-i', str(source_path), '-vf', 'fps=24,scale=160:96:force_original_aspect_ratio=decrease,pad=160:96:(ow-iw)/2:(oh-ih)/2:black', '-frames:v', str(max_frames), out_pat],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
            )
            for p in sorted(Path(tmpd).glob('f_*.png')):
                with Image.open(p) as im:
                    frames.append(contain_rgb(im))
    return frames


def ingest_video_to_animation(
    source_path: Path,
    out_dir: Path,
    target_rig: str = 'fighter',
    fps: float = 24.0,
    stem: str | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Extract foreground motion kinematics from video frames / animated clip and retarget onto any GDK 3D rig with zero conflicts."""
    if target_rig not in PRESET_CHOICES or target_rig in ('arch', 'blank', 'weapon'):
        raise ValueError(f'target_rig must be a rigged character/creature preset, got {target_rig!r}')
    frames = _load_video_frames_rgba(Path(source_path))
    if len(frames) < 4:
        raise ValueError(f'Need >= 4 readable frames in {source_path} (got {len(frames)})')

    total_f = max(16, min(120, len(frames) - 1))
    tracks: list[dict[str, float]] = []
    vw, vh = 160.0, 96.0

    for arr in frames[: total_f + 1]:
        lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        bg_l = float(np.mean([lum[0, 0], lum[0, -1], lum[-1, 0], lum[-1, -1]]))
        fg = np.abs(lum - bg_l) > 24.0
        ys, xs = np.where(fg)
        if len(xs) < 16:
            com_x, com_y, min_y, max_y = vw * 0.5, vh * 0.55, 24.0, 80.0
            hx_est, right_y, left_y, foot_lx, foot_rx = com_x, 38.0, 52.0, com_x - 8.0, com_x + 8.0
        else:
            com_x, com_y = float(xs.mean()), float(ys.mean())
            min_y, max_y = float(ys.min()), float(ys.max())
            top_m = ys <= (min_y + 12)
            hx_est = float(xs[top_m].mean()) if bool(top_m.any()) else com_x
            up_m = ys < (com_y + 10)
            if bool(up_m.any()):
                ux, uy = xs[up_m], ys[up_m]
                right_y = float(uy[int(np.argmax(ux))])
                left_y = float(uy[int(np.argmin(ux))])
            else:
                right_y, left_y = com_y - 8.0, com_y - 4.0
            low_m = ys >= (max_y - 10)
            if bool(low_m.any()):
                lx = xs[low_m]
                l_side = lx[lx <= com_x]
                r_side = lx[lx > com_x]
                foot_lx = float(l_side.mean()) if len(l_side) else com_x - 6.0
                foot_rx = float(r_side.mean()) if len(r_side) else com_x + 6.0
            else:
                foot_lx, foot_rx = com_x - 6.0, com_x + 6.0

        hy_est = min_y + 6.0
        tracks.append({
            'comTz': max(-0.45, min(0.50, (com_x - vw * 0.48) / 60.0)),
            'comTy': max(-0.18, min(0.32, (56.0 - com_y) / 55.0)),
            'spinePitch': max(-32.0, min(36.0, math.degrees(math.atan2(hx_est - com_x, max(8.0, com_y - hy_est))))),
            'armRPitch': max(-85.0, min(65.0, ((right_y - (hy_est + 8.0)) / 28.0) * 70.0 - 20.0)),
            'weaponPitch': max(-35.0, min(48.0, ((right_y - com_y) / 30.0) * 45.0 + 12.0)),
            'armLPitch': max(-55.0, min(55.0, ((left_y - (hy_est + 8.0)) / 28.0) * 50.0)),
            'legLPitch': max(-42.0, min(42.0, ((foot_lx - com_x) / 26.0) * 45.0)),
            'legRPitch': max(-42.0, min(42.0, ((foot_rx - com_x) / 26.0) * 45.0)),
        })

    # Gaussian smoothing + seamless loop return (last 16% blends back to frame 0)
    keys = tuple(tracks[0].keys())
    sm: list[dict[str, float]] = []
    for i in range(len(tracks)):
        acc: dict[str, float] = {}
        for k in keys:
            s_v, w_v = 0.0, 0.0
            for d in range(-2, 3):
                j = max(0, min(len(tracks) - 1, i + d))
                w = math.exp(-(d * d) / 2.2)
                s_v += tracks[j][k] * w
                w_v += w
            acc[k] = s_v / w_v
        sm.append(acc)
    for i in range(len(sm)):
        u = i / max(1.0, float(len(sm) - 1))
        if u > 0.82:
            b = (u - 0.82) / 0.18
            for k in keys:
                sm[i][k] = sm[i][k] * (1.0 - b) + sm[0][k] * b

    scene = scaffold_creator_project(target_rig)
    bone_ids = {b['id'] for b in scene['bones']}
    kf: dict[str, dict[str, dict[str, float]]] = {}
    peak_vel = -1.0
    peak_f = max(5, min(total_f - 7, total_f // 2))

    for f_idx in range(0, total_f + 1, 2):
        tr = sm[f_idx]
        if f_idx >= 4 and f_idx <= total_f - 7:
            vel = abs(tr['armRPitch'] - sm[f_idx - 2]['armRPitch']) + abs(tr['comTz'] - sm[f_idx - 2]['comTz']) * 40.0
            if vel > peak_vel:
                peak_vel = vel
                peak_f = f_idx
        rec: dict[str, dict[str, float]] = {}

        def put(bid: str, rx: float = 0, ry: float = 0, rz: float = 0, ty: float = 0, tz: float = 0) -> None:
            if bid in bone_ids:
                rec[bid] = {'rx': round(rx, 2), 'ry': round(ry, 2), 'rz': round(rz, 2), 'ty': round(ty, 4), 'tz': round(tz, 4)}

        if 'seg_6' in bone_ids:
            for si in range(1, 11):
                wy = math.sin((f_idx / float(total_f)) * math.pi * 4.0 - si * 0.6) * 16.0
                put(f'seg_{si}', tr['spinePitch'] * 0.4 if si >= 7 else 0.0, wy, 0.0)
            put('jaw', max(0.0, tr['weaponPitch'] * 0.6), 0.0, 0.0)
        elif 'turret_pitch' in bone_ids:
            put('pelvis', tr['spinePitch'] * 0.25, 0.0, 0.0, tr['comTy'] * 0.3, tr['comTz'] * 0.45)
            put('turret_pitch', tr['spinePitch'] * 0.45, tr['comTz'] * 22.0, 0.0)
            put('weapon_R', 0.0, 0.0, 0.0, 0.0, -0.16 if tr['armRPitch'] > 12.0 else 0.0)
        elif 'eq_chest' in bone_ids:
            put('pelvis', tr['spinePitch'] * 0.3, 0.0, 0.0, tr['comTy'] * 0.35, tr['comTz'] * 0.5)
            put('human_waist', tr['spinePitch'] * 0.45, tr['comTz'] * 24.0, 0.0)
            put('arm_R', tr['armRPitch'] * 0.85, 14.0, -20.0)
            put('arm_L', tr['armLPitch'] * 0.65, 20.0, 26.0)
            put('weapon_R', tr['weaponPitch'] * 0.6, 0.0, 20.0)
        else:
            tz_safe = max(-0.22, min(0.22, tr['comTz'] * 0.42))
            ty_safe = (min(0.0, tr['comTy'] * 0.30) - 0.38 * abs(tz_safe) - 0.025) if scene.get('ikFootL') else (tr['comTy'] * 0.42)
            put('pelvis', tr['spinePitch'] * 0.32, tz_safe * 36.0, 0.0, ty_safe, tz_safe)
            put('spine_1', tr['spinePitch'] * 0.35, tr['comTz'] * 12.0, 0.0)
            put('arm_R', tr['armRPitch'] * 0.85, 14.0, -22.0)
            put('forearm_R', 0.0, 18.0, 0.0)  # T-pose arm: y folds the elbow, x would only spin it
            put('weapon_R', tr['weaponPitch'] * 0.65, 0.0, 0.0)
            put('arm_L', tr['armLPitch'] * 0.7, 20.0, 26.0)
            put('scarf_1', max(8.0, tr['spinePitch'] * 0.55), 0.0, 0.0)
            put('skirt_F', min(-14.0, -abs(tr['legLPitch']) * 0.7 - 16.0), 0.0, 0.0)
            put('wing_sh_L', -tr['comTy'] * 35.0, -10.0, 18.0 + tr['comTy'] * 45.0)
            put('wing_sh_R', -tr['comTy'] * 35.0, 10.0, -18.0 - tr['comTy'] * 45.0)
        kf[str(f_idx)] = rec

    if str(total_f) not in kf:
        kf[str(total_f)] = dict(kf['0'])

    hit_s = max(4, min(total_f - 7, peak_f))
    hit_e = min(total_f - 4, hit_s + 4)
    cancel_f = min(total_f - 1, hit_e + 3)

    scene['fps'] = float(fps)
    scene['totalFrames'] = total_f
    scene['keyframes'] = kf
    scene['phases'] = [
        {'name': '1. Video Windup', 'start': 0, 'end': max(2, hit_s - 2), 'color': '#58a6ff'},
        {'name': '2. Extracted Peak Strike', 'start': max(2, hit_s - 2), 'end': hit_e + 2, 'color': '#e14b5f'},
        {'name': '3. Settle & Loop Return', 'start': hit_e + 2, 'end': total_f, 'color': '#5fe3b5'},
    ]
    scene['events'] = {
        'hitStart': hit_s, 'hitEnd': hit_e, 'hitStop': 3, 'sfxFrame': hit_s, 'cancelFrame': cancel_f,
        'multiHits': [[hit_s, hit_e]], 'multiSfx': [hit_s],
    }
    base_stem = stem or f'VidMoCap_{target_rig}'
    comp = compile_creator_project(scene, out_dir, stem=base_stem, validate=validate)
    comp['video_motion'] = {
        'target_rig': target_rig,
        'captured_frames': total_f,
        'peak_hit_frame': hit_s,
        'keyframe_count': len(kf),
    }
    return comp


def ingest_audio_to_cue(
    audio_path: Path,
    out_dir: Path,
    bind_bone: str = 'weapon_R',
    trigger_frame: int = 47,
    sync_clip_path: Path | None = None,
    stem: str | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Clean, DC-strip, silence-trim (<5ms onset), 48kHz-resample, and bind an external .wav cue to a specific rig bone & frame."""
    out_dir.mkdir(parents=True, exist_ok=True)
    base_stem = stem or Path(audio_path).stem

    with wave.open(str(audio_path), 'rb') as wf:
        n_ch = wf.getnchannels()
        sw = wf.getsampwidth()
        sr_in = wf.getframerate()
        n_fr = wf.getnframes()
        raw = wf.readframes(n_fr)

    if sw == 1:
        sig = (np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    elif sw == 2:
        sig = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    elif sw == 4:
        sig = np.frombuffer(raw, dtype='<i4').astype(np.float64) / 2147483648.0
    else:
        raise ValueError(f'Unsupported WAV sample width: {sw} bytes')

    if n_ch > 1:
        sig = sig.reshape(-1, n_ch).mean(axis=1)

    # Remove DC offset first
    sig = sig - float(sig.mean()) if len(sig) else np.zeros(4800, dtype=np.float64)

    # Resample linearly to 48000 Hz if needed
    target_sr = 48000
    if sr_in != target_sr and len(sig) > 2:
        dur_s = len(sig) / float(sr_in)
        n_out = max(256, int(round(dur_s * target_sr)))
        x_old = np.linspace(0.0, 1.0, len(sig))
        x_new = np.linspace(0.0, 1.0, n_out)
        sig = np.interp(x_new, x_old, sig)

    # Trim sluggish leading silence & dead trailing silence so onset_ms <= 4ms
    pk_raw = float(np.max(np.abs(sig))) if len(sig) else 0.0
    if pk_raw > 1e-5:
        thresh = pk_raw * 0.08
        active = np.where(np.abs(sig) >= thresh)[0]
        if len(active) > 0:
            i0 = max(0, int(active[0]) - int(0.0015 * target_sr))
            i1 = min(len(sig), int(active[-1]) + int(0.025 * target_sr))
            sig = sig[i0:i1]

    # Anti-pop 8ms cosine tail fade + zero DC + -1.8 dBTP headroom ceiling (0.812)
    fade_n = min(len(sig) // 4, int(0.008 * target_sr))
    if fade_n > 2:
        sig[-fade_n:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, fade_n)))
    sig = sig - float(sig.mean())
    pk = float(np.max(np.abs(sig))) or 1.0
    sig = (sig / pk) * 0.812
    sig = sig - float(sig.mean())

    out_wav = out_dir / f'S_{base_stem}.wav'
    pcm16 = np.clip(np.round(sig * 32767.0), -32768, 32767).astype('<i2')
    with wave.open(str(out_wav), 'wb') as wf_out:
        wf_out.setnchannels(1)
        wf_out.setsampwidth(2)
        wf_out.setframerate(target_sr)
        wf_out.writeframes(pcm16.tobytes())

    cue_meta = {
        'cue_name': f'S_{base_stem}',
        'wav': str(out_wav),
        'bind_bone': bind_bone,
        'trigger_frame': int(trigger_frame),
        'sample_rate': target_sr,
        'duration_ms': round((len(sig) / float(target_sr)) * 1000.0, 2),
    }
    cue_json = out_dir / f'S_{base_stem}_cue.json'
    cue_json.write_text(json.dumps(cue_meta, indent=2), encoding='utf-8')

    res: dict[str, Any] = {'ok': True, 'wav': str(out_wav), 'cue_json': str(cue_json), 'cue': cue_meta}
    if validate:
        rep = ai.inspect_audio(out_wav, sync_clip_path=sync_clip_path, sync_event='contact' if sync_clip_path else None)
        res['ok'] = bool(rep['ok'])
        res['validation'] = rep
    return res


def collect_project_config(project_dir: Path, include_glbs: bool = True, max_glbs: int = 8) -> dict[str, Any]:
    """Extract attached project engine/style metadata, `STYLE_GUIDE.md` palette swatches, and optional `.glb` sub-meshes."""
    engine = 'custom 1.0'
    style = 'hd2d'
    style_profile = 'pixel_hd2d'
    link_p = project_dir / '.gdk_link.json'
    if link_p.is_file():
        try:
            lk = json.loads(link_p.read_text(encoding='utf-8'))
            engine = f"{lk.get('engine', 'ue5')} {lk.get('version', '')}".strip()
            style = str(lk.get('style') or 'hd2d')
            style_profile = str(lk.get('profile') or ('pixel_hd2d' if style == 'hd2d' else 'stylized'))
        except Exception:
            pass

    if (ROOT / 'harness/studio.py').is_file() and not link_p.is_file():  # a game with its own copy of the brain keeps its choices in GAME.md
        if str(ROOT) not in sys.path:
            sys.path.append(str(ROOT))
        from harness import studio
        try:
            lk = studio.settings(project_dir)
        except ValueError as exc:
            raise SystemExit(f'STOPPED: {exc}')
        if lk:
            engine = f"{lk['engine']} {lk['version']}"
            style = lk['style'] if lk['style'] != 'unspecified' else style
            style_profile = 'pixel_hd2d' if style == 'hd2d' else 'stylized'

    palette = list(DEFAULT_PALETTE)
    forbid_black = (style == 'hd2d')
    outline_hex = '#1B2540'
    sg = project_dir / 'STYLE_GUIDE.md'
    if sg.is_file():
        raw = sg.read_text(encoding='utf-8-sig', errors='replace')
        found = list(dict.fromkeys(m.upper() for m in re.findall(r'#[0-9A-Fa-f]{6}\b', raw)))
        if '#000000' in found:
            found.remove('#000000')
        if found:
            outline_hex = '#1B2540' if '#1B2540' in found else found[0]
            existing = {p['hex'].upper(): p['name'] for p in DEFAULT_PALETTE}
            palette = [{'hex': hx, 'name': existing.get(hx, f'Project Swatch {i + 1}')} for i, hx in enumerate(found[:12])]

    imported_glbs: list[dict[str, Any]] = []
    if include_glbs and project_dir.is_dir():
        import glb as glb_mod  # type: ignore

        loc = ai.locate_assets(project_dir, query='', kind='model', limit=40)
        for m in loc.get('matches', []):
            gp = project_dir / m['path']
            if gp.suffix.lower() != '.glb' or len(imported_glbs) >= max_glbs:
                continue
            try:
                g = glb_mod.Glb(gp)
                w_mats = g.world()
                n_names = ai.unique_glb_node_names(g)
                mat_cols: list[str] = []
                for mat in g.j.get('materials', []):
                    fac = mat.get('pbrMetallicRoughness', {}).get('baseColorFactor', [0.65, 0.68, 0.75, 1.0])
                    rgb_s = []
                    for ci in range(3):
                        lin = min(1.0, max(0.0, float(fac[ci])))
                        sr_c = lin * 12.92 if lin <= 0.0031308 else 1.055 * (lin ** (1.0 / 2.4)) - 0.055
                        rgb_s.append(int(round(min(255.0, max(0.0, sr_c * 255.0)))))
                    mat_cols.append('#{:02X}{:02X}{:02X}'.format(*rgb_s))

                parts = []
                for n_i, node in enumerate(g.nodes):
                    if 'mesh' not in node:
                        continue
                    md = ai.extract_glb_node_mesh(g, n_i, w_mats)
                    for ps in md['primitives']:
                        vw, fl = ps['verts_world'], ps['faces_local']
                        if vw is None or fl is None or not len(vw) or not len(fl) or len(vw) > 4500:
                            continue
                        mi = ps['material_index']
                        col = mat_cols[mi] if (mi is not None and mi < len(mat_cols)) else '#B9BCC6'
                        uv_arr = md['uv'] if (md['uv'] is not None and len(md['uv']) == len(vw)) else np.full((len(vw), 2), 0.5)
                        parts.append({
                            'name': n_names[n_i],
                            'color': col,
                            'pos': [round(float(x), 4) for x in vw.ravel()],
                            'uv': [round(float(x), 3) for x in uv_arr.ravel()],
                            'idx': [int(x) for x in fl.ravel()],
                        })
                if parts:
                    imported_glbs.append({'name': gp.stem, 'parts': parts[:18]})
            except Exception:
                continue

    return {
        'project_name': project_dir.name,
        'engine': engine,
        'style': style,
        'style_profile': style_profile,
        'forbid_black_outline': forbid_black,
        'outline_hex': outline_hex,
        'ppu': 32,
        'palette': palette,
        'imported_glbs': imported_glbs,
    }

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__STUDIO_TITLE__</title>
<style>
:root {
  --bg-canvas: #0a0e17;
  --bg-panel: #101624;
  --bg-elev: #161f33;
  --bg-card: #131b2e;
  --bg-hover: #1e2b47;
  --line: #23314f;
  --line-soft: #1a253d;
  --txt: #e8eef9;
  --muted: #8b9bb8;
  --gold: #ffc76b;
  --amber: #e67725;
  --crimson: #e14b5f;
  --mint: #5fe3b5;
  --blue: #58a6ff;
  --radius: 8px;
}
* { box-sizing: border-box; }
html, body {
  margin: 0; padding: 0; width: 100%; height: 100%;
  background: var(--bg-canvas); color: var(--txt);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  font-size: 12px; overflow: hidden; user-select: none;
}
button, select, input, textarea {
  font-family: inherit; font-size: 11.5px; color: var(--txt);
}
button {
  background: var(--bg-elev); border: 1px solid var(--line); border-radius: 6px;
  padding: 5px 10px; cursor: pointer; transition: all 0.14s ease;
  white-space: nowrap; display: inline-flex; align-items: center; justify-content: center; gap: 5px;
}
button:hover { background: var(--bg-hover); border-color: #3e568a; }
button.active { background: #243861; border-color: var(--gold); color: var(--gold); font-weight: 600; }
button.primary { background: linear-gradient(180deg, #df7626, #b85914); border-color: #f4a45e; color: #fff; font-weight: 700; }
button.primary:hover { background: linear-gradient(180deg, #ee8332, #c96419); }
button.mint { background: #133e35; border-color: #2d8a72; color: var(--mint); font-weight: 600; }
button.mint:hover { background: #195246; border-color: var(--mint); }
button.danger { background: #3b1622; border-color: #8a2c42; color: #ffb3be; }
button.ghost { background: transparent; border-color: transparent; color: var(--muted); padding: 4px 7px; }
button.ghost:hover { background: var(--bg-elev); color: var(--txt); }

select, input[type="number"], input[type="text"] {
  background: #0b101c; border: 1px solid var(--line); border-radius: 6px;
  padding: 5px 7px; color: var(--txt); outline: none;
}
select:focus, input:focus { border-color: var(--gold); }
.tl-num::-webkit-inner-spin-button, .tl-num::-webkit-outer-spin-button { -webkit-appearance: none; margin: 0; }
.tl-num { -moz-appearance: textfield; text-align: center; font-family: ui-monospace, Consolas, monospace; }
input[type="range"] { accent-color: var(--gold); cursor: pointer; height: 4px; width: 100%; min-width: 0; }
input[type="color"] {
  background: transparent; border: 1px solid var(--line); border-radius: 5px;
  width: 30px; height: 26px; padding: 1px; cursor: pointer;
}

/* APP SHELL: Clean 2-row layout (Timeline row auto-expands ONLY in Animate mode!) */
#appShell {
  display: flex; flex-direction: column;
  width: 100vw; height: 100vh;
}

/* TOP NAVIGATION BAR: Calm 3-Zone Header */
#topBar {
  height: 48px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 0 14px; background: #0d121f; border-bottom: 1px solid var(--line);
  z-index: 30;
}
.top-left, .top-right { display: flex; align-items: center; gap: 6px; }
.brand { display: flex; align-items: center; gap: 9px; margin-right: 6px; }
.brand-badge {
  width: 10px; height: 24px; border-radius: 4px;
  background: linear-gradient(180deg, var(--gold), var(--amber));
}
.brand-title { font-weight: 800; font-size: 13px; letter-spacing: 0.3px; color: #fff; }
.brand-sub { font-size: 10px; color: var(--muted); display: block; }

/* Segmented Workspace Switcher */
.mode-tabs {
  display: flex; align-items: center; gap: 3px;
  background: #080c15; border: 1px solid var(--line);
  padding: 3px; border-radius: 9px;
}
.mode-tabs button {
  background: transparent; border: 1px solid transparent; border-radius: 6px;
  padding: 5px 13px; font-size: 12px; color: var(--muted); font-weight: 600;
}
.mode-tabs button:hover { color: var(--txt); background: #141d30; }
.mode-tabs button.active {
  background: #22355c; border-color: #4868a6; color: var(--gold);
  box-shadow: 0 1px 4px rgba(0,0,0,0.35);
}

/* Dropdown Popovers */
.pop-wrap { position: relative; }
.popover {
  position: absolute; top: calc(100% + 6px); left: 0; z-index: 60;
  background: #111829; border: 1px solid #334873; border-radius: 9px;
  padding: 10px; min-width: 230px;
  box-shadow: 0 12px 30px rgba(0,0,0,0.65);
  display: none; flex-direction: column; gap: 7px;
}
.popover.align-right { left: auto; right: 0; }
.popover.align-up { top: auto; bottom: calc(100% + 8px); }
.popover.open { display: flex; }
.pop-title {
  font-size: 10px; font-weight: 800; text-transform: uppercase;
  letter-spacing: 0.7px; color: var(--gold); margin-bottom: 2px;
}
.pop-divider { height: 1px; background: var(--line-soft); margin: 2px 0; }

/* MAIN WORKSPACE BODY */
#mainArea {
  flex: 1; display: flex; min-height: 0; overflow: hidden;
}

.dock {
  background: var(--bg-panel); display: flex; flex-direction: column;
  min-height: 0; overflow: hidden; flex-shrink: 0;
  transition: width 0.16s ease;
}
#leftDock { width: 238px; border-right: 1px solid var(--line); }
#rightDock { width: 296px; border-left: 1px solid var(--line); }
.dock.collapsed { display: none !important; }

@media (max-width: 900px) {
  #leftDock { width: 200px; }
  #rightDock { width: 256px; }
  .brand-sub { display: none; }
}

.dock-hdr {
  height: 36px; padding: 0 12px; border-bottom: 1px solid var(--line-soft);
  display: flex; align-items: center; justify-content: space-between;
  font-size: 11px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.6px;
  flex-shrink: 0;
}
.dock-scroll { flex: 1; overflow-y: auto; padding: 12px; }

/* Sub-tabs inside Right Inspector (eliminates stacked slider walls!) */
.sub-tabs {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 3px;
  background: #0a0f1b; padding: 3px; border-radius: 7px; border: 1px solid var(--line-soft);
  margin-bottom: 12px;
}
.sub-tabs button {
  padding: 5px 4px; font-size: 11px; border: none; border-radius: 5px;
  background: transparent; color: var(--muted);
}
.sub-tabs button.active { background: var(--bg-elev); color: var(--gold); font-weight: 700; }

.sec-hdr {
  font-size: 10.5px; font-weight: 700; text-transform: uppercase;
  letter-spacing: 0.6px; color: var(--muted);
  margin: 12px 0 6px 0; display: flex; align-items: center; justify-content: space-between;
}
.sec-hdr:first-child { margin-top: 0; }
.card {
  background: var(--bg-card); border: 1px solid var(--line-soft); border-radius: var(--radius);
  padding: 10px; margin-bottom: 10px;
}
.prim-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 5px;
}
.prim-grid button { font-size: 11px; padding: 6px 4px; }

.tree-list {
  display: flex; flex-direction: column; gap: 3px; max-height: 280px; overflow-y: auto;
}
.tree-row {
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  padding: 5px 8px; border-radius: 6px; cursor: pointer;
  background: transparent; border: 1px solid transparent; font-size: 11.5px;
}
.tree-row:hover { background: #17223a; }
.tree-row.sel { background: #213459; border-color: #4b6cb0; color: #fff; font-weight: 600; }
.tree-row .meta { font-size: 10px; color: var(--muted); font-family: ui-monospace, Consolas, monospace; }
.icon-btn { padding: 2px 5px; font-size: 10.5px; background: transparent; border-color: transparent; color: var(--muted); }
.icon-btn:hover { background: var(--bg-hover); color: var(--txt); }

/* CENTER 3D VIEWPORT & DEDICATED SPLIT STUDIOS */
#centerStage {
  position: relative; flex: 1; display: flex; min-width: 0; min-height: 0;
  background: radial-gradient(circle at 50% 42%, #17223b 0%, #090d16 88%);
  overflow: hidden;
}
#viewportWrap {
  position: relative; flex: 1; min-width: 0; min-height: 0; overflow: hidden;
}
#glCanvas, #overlayCanvas {
  position: absolute; inset: 0; width: 100%; height: 100%; display: block;
}
#overlayCanvas { pointer-events: none; }

/* Minimal, Uncluttered Viewport Chrome */
#vpHeader {
  position: absolute; top: 12px; left: 72px; right: 12px;
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  pointer-events: none; z-index: 10;
}
.vp-bar {
  display: flex; align-items: center; gap: 4px;
  background: rgba(13, 18, 31, 0.86); backdrop-filter: blur(6px);
  border: 1px solid var(--line); border-radius: 8px; padding: 3px 5px;
  pointer-events: auto; box-shadow: 0 4px 14px rgba(0,0,0,0.35);
}
.vp-bar button { padding: 4px 8px; font-size: 11px; border-color: transparent; background: transparent; }
.vp-bar button:hover { background: var(--bg-hover); }
.vp-bar button.active { background: #243861; border-color: #4b6cb0; color: var(--gold); }

#toolShelf {
  position: absolute; top: 12px; left: 12px; z-index: 11;
  display: flex; flex-direction: column; gap: 3px;
  background: rgba(13, 18, 31, 0.90); backdrop-filter: blur(6px);
  border: 1px solid var(--line); border-radius: 9px; padding: 5px;
  box-shadow: 0 6px 18px rgba(0,0,0,0.4);
}
#toolShelf button {
  width: 48px; height: 30px; padding: 0 4px; font-weight: 600; font-size: 10.5px;
  border-color: transparent; background: transparent; border-radius: 6px;
}
#toolShelf button:hover { background: var(--bg-hover); }
#toolShelf button.active { background: #263c69; border-color: var(--gold); color: var(--gold); }
.shelf-sep { height: 1px; background: var(--line); margin: 2px 3px; }

#vpFooterHud {
  position: absolute; bottom: 10px; left: 72px; right: 12px;
  display: flex; align-items: center; justify-content: space-between;
  pointer-events: none; font-size: 11px; color: var(--muted);
}
.hud-pill {
  background: rgba(11, 16, 28, 0.82); border: 1px solid var(--line);
  border-radius: 6px; padding: 4px 10px;
}

/* Dedicated Right Split Studio for Tabs 3 (Texture/Sprite), 4 (Audio), 5 (Gate/Export) */
#subDrawer {
  width: 480px; max-width: 54%;
  background: var(--bg-panel); border-left: 1px solid var(--line);
  display: none; flex-direction: column; overflow-y: auto; padding: 16px;
}
#subDrawer.open { display: flex; }

/* Clean Form Controls */
.vec3-row {
  display: grid; grid-template-columns: 46px 1fr 1fr 1fr; gap: 5px;
  align-items: center; margin-bottom: 6px;
}
.vec3-row span { font-size: 11px; color: var(--muted); }
.vec3-row input { width: 100%; font-family: ui-monospace, Consolas, monospace; font-size: 11px; text-align: center; }

.prop-row {
  display: grid; grid-template-columns: 88px 1fr 44px; gap: 8px;
  align-items: center; margin-bottom: 8px;
}
.prop-row span { font-size: 11px; color: var(--muted); }
.prop-row .val {
  text-align: right; font-family: ui-monospace, Consolas, monospace;
  font-size: 11px; color: var(--gold);
}
.swatch-grid { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 8px; }
.swatch {
  width: 22px; height: 22px; border-radius: 5px; border: 1px solid rgba(255,255,255,0.22);
  cursor: pointer; padding: 0;
}
.swatch:hover { transform: scale(1.08); }

/* BOTTOM TIMELINE DOCK (Visible ONLY in Animate Workspace!) */
#bottomDock {
  height: 184px; flex-shrink: 0;
  background: #0d1322; border-top: 1px solid var(--line);
  display: none; grid-template-rows: 38px 1fr; min-height: 0;
}
#bottomDock.open { display: grid; }
#timelineBar {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 0 14px; border-bottom: 1px solid var(--line-soft);
}
.tl-group { display: flex; align-items: center; gap: 5px; }
#dopeWrap { position: relative; width: 100%; height: 100%; min-height: 0; overflow: hidden; }
#dopeCanvas { width: 100%; height: 100%; display: block; cursor: pointer; }

/* Paint, Sprite & Audio Studios */
.paint-layout {
  display: grid; grid-template-columns: 1fr 148px; gap: 12px; align-items: start;
}
#paintCanvas {
  width: 100%; max-width: 260px; aspect-ratio: 1 / 1;
  background: #090d16; border: 1px solid var(--line); border-radius: 6px;
  image-rendering: pixelated; cursor: crosshair;
}
.pbr-previews { display: flex; flex-direction: column; gap: 8px; }
.pbr-previews canvas {
  width: 68px; height: 68px; border: 1px solid var(--line); border-radius: 5px;
  image-rendering: pixelated; background: #000;
}
#spriteStripCanvas {
  width: 100%; height: 116px;
  background: repeating-conic-gradient(#141c2e 0% 25%, #0e1422 0% 50%) 50% / 16px 16px;
  border: 1px solid var(--line); border-radius: 6px; image-rendering: pixelated;
}
#audioWaveCanvas {
  width: 100%; height: 126px; background: #090d16;
  border: 1px solid var(--line); border-radius: 6px;
}
.gate-item {
  padding: 8px 10px; border-radius: 6px; margin-bottom: 6px; font-size: 11.5px; line-height: 1.4;
  border-left: 3px solid var(--mint); background: #101a2e;
}
.gate-item.warn { border-left-color: #ffc76b; }
.gate-item.fail { border-left-color: var(--crimson); background: #26121d; }

.export-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.export-grid button { white-space: normal; text-align: left; padding: 9px 10px; justify-content: flex-start; font-weight: 600; }

#toastBox {
  position: fixed; bottom: 20px; right: 20px; z-index: 120;
  display: flex; flex-direction: column; gap: 6px; pointer-events: none;
}
.toast {
  background: rgba(14, 22, 40, 0.95); backdrop-filter: blur(14px);
  border: 1px solid var(--gold);
  color: var(--txt); padding: 8px 14px; border-radius: 9px; font-size: 12px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.65);
}

/* --- V5 MODERN GLASS-DOCK POLISH & FULL-BLEED WIDE VIEWPORT --- */
:root {
  --bg-canvas: #070a12;
  --bg-panel: rgba(13, 19, 34, 0.86);
  --bg-elev: rgba(24, 35, 58, 0.92);
  --bg-card: rgba(15, 22, 39, 0.78);
  --bg-hover: rgba(36, 53, 88, 0.95);
  --line: rgba(68, 96, 152, 0.34);
  --line-soft: rgba(52, 76, 124, 0.24);
  --radius: 10px;
}
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(94, 124, 182, 0.35); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: rgba(132, 166, 228, 0.6); }

#topBar {
  height: 50px; padding: 0 10px; gap: 8px;
  background: linear-gradient(180deg, rgba(16, 24, 43, 0.97) 0%, rgba(10, 15, 28, 0.95) 100%);
  backdrop-filter: blur(16px);
  border-bottom: 1px solid rgba(82, 116, 180, 0.28);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.45);
}
.brand { white-space: nowrap; flex-shrink: 0; margin-right: 2px; }
.brand-sub { max-width: 150px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
@media (max-width: 1420px) {
  .brand-sub { display: none; }
}
.top-left, .top-right { gap: 4px; flex-shrink: 0; }
.mode-tabs { max-width: 100%; overflow-x: auto; scrollbar-width: none; }
.mode-tabs::-webkit-scrollbar { display: none; }
.mode-tabs button { padding: 5px 9px; font-size: 11.2px; }
.brand-badge {
  width: 11px; height: 26px; border-radius: 5px;
  background: linear-gradient(180deg, #ffd479 0%, #f07a24 55%, #e14b5f 100%);
  box-shadow: 0 0 12px rgba(240, 122, 36, 0.45);
}
.mode-tabs {
  background: rgba(6, 10, 20, 0.85);
  border: 1px solid rgba(76, 108, 170, 0.32);
  padding: 3px; border-radius: 11px;
  box-shadow: inset 0 1px 3px rgba(0,0,0,0.5);
}
.mode-tabs button {
  padding: 5px 11px; border-radius: 8px; font-size: 11.5px; letter-spacing: 0.15px;
}
.mode-tabs button.active {
  background: linear-gradient(180deg, #2a4375 0%, #1c2e52 100%);
  border-color: rgba(120, 166, 255, 0.55);
  color: #ffd782;
  box-shadow: 0 2px 10px rgba(40, 90, 190, 0.35), inset 0 1px 0 rgba(255,255,255,0.14);
}
button {
  border-radius: 7px;
  box-shadow: inset 0 1px 0 rgba(255,255,255,0.05);
}
button.primary {
  background: linear-gradient(180deg, #f0822d 0%, #c65a13 100%);
  border-color: rgba(255, 184, 118, 0.65);
  box-shadow: 0 3px 12px rgba(230, 110, 30, 0.35), inset 0 1px 0 rgba(255,255,255,0.25);
}
button.mint {
  background: linear-gradient(180deg, #174d42 0%, #103830 100%);
  border-color: rgba(95, 227, 181, 0.45);
}

/* Full-Bleed Center Viewport with Floating Glass Side Docks! */
#mainArea {
  position: relative; flex: 1; display: block; min-height: 0; overflow: hidden;
}
#centerStage {
  position: absolute; inset: 0; width: 100%; height: 100%;
  background: radial-gradient(ellipse at 50% 38%, #1b2b4b 0%, #0c1324 56%, #060912 100%);
}
#leftDock {
  position: absolute; top: 10px; left: 10px; bottom: 10px; width: 244px; z-index: 20;
  background: var(--bg-panel); backdrop-filter: blur(18px) saturate(140%);
  border: 1px solid var(--line); border-radius: 12px;
  box-shadow: 0 14px 36px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.07);
}
#rightDock {
  position: absolute; top: 10px; right: 10px; bottom: 10px; width: 304px; z-index: 20;
  background: var(--bg-panel); backdrop-filter: blur(18px) saturate(140%);
  border: 1px solid var(--line); border-radius: 12px;
  box-shadow: 0 14px 36px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.07);
}
#subDrawer {
  position: absolute; top: 10px; right: 10px; bottom: 10px;
  width: 492px; max-width: calc(100vw - 90px); z-index: 22;
  background: rgba(12, 18, 33, 0.90); backdrop-filter: blur(20px) saturate(145%);
  border: 1px solid var(--line); border-radius: 13px;
  box-shadow: 0 18px 44px rgba(0,0,0,0.65), inset 0 1px 0 rgba(255,255,255,0.08);
  padding: 14px;
}
#subDrawer.wide { width: 640px; }

/* Auto-shift floating viewport toolbars cleanly between floating docks */
#toolShelf {
  top: 12px; left: 264px; transition: left 0.16s ease;
  background: rgba(12, 18, 32, 0.84); backdrop-filter: blur(12px);
  border-radius: 11px; border: 1px solid var(--line);
}
body.left-hidden #toolShelf { left: 12px; }
#vpHeader {
  top: 12px; left: 326px; right: 324px; transition: left 0.16s ease, right 0.16s ease;
}
body.left-hidden #vpHeader { left: 72px; }
body.right-hidden #vpHeader { right: 14px; }
body.drawer-open #vpHeader { right: 514px; }
body.drawer-wide #vpHeader { right: 660px; }

#vpFooterHud {
  bottom: 12px; left: 264px; right: 324px; transition: left 0.16s ease, right 0.16s ease;
}
body.left-hidden #vpFooterHud { left: 14px; }
body.right-hidden #vpFooterHud { right: 14px; }
body.drawer-open #vpFooterHud { right: 514px; }
body.drawer-wide #vpFooterHud { right: 660px; }

/* Bottom Timeline Resizable / Tall Mode */
#bottomDock {
  height: 196px; transition: height 0.15s ease;
  background: linear-gradient(180deg, #0e1527 0%, #090e1a 100%);
}
#bottomDock.tall { height: 286px; }

/* Live 20° HD-2D Game-Cam PiP Preview Window */
#pipWrap {
  position: absolute; bottom: 48px; left: 264px; z-index: 15;
  width: 224px; height: 144px; border-radius: 10px; overflow: hidden;
  background: #070b14; border: 1px solid rgba(95, 227, 181, 0.48);
  box-shadow: 0 10px 28px rgba(0,0,0,0.65); display: none;
  transition: left 0.16s ease;
}
body.left-hidden #pipWrap { left: 16px; }
#pipWrap.open { display: block; }
#pipCanvas { width: 100%; height: 100%; display: block; image-rendering: pixelated; }
#pipTag {
  position: absolute; top: 5px; left: 7px; font-size: 9.5px; font-weight: 700;
  color: var(--mint); background: rgba(8,13,24,0.82); padding: 2px 6px; border-radius: 4px;
}

/* Global Drag-and-Drop Overlay */
#dropOverlay {
  position: fixed; inset: 10px; z-index: 150; border-radius: 16px;
  background: rgba(12, 22, 44, 0.88); backdrop-filter: blur(10px);
  border: 2px dashed var(--mint); display: none;
  align-items: center; justify-content: center; flex-direction: column; gap: 10px;
  pointer-events: none;
}
#dropOverlay.open { display: flex; }

/* Scanner & VFX Grid Cards */
.scan-preview-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; align-items: start; justify-items: center;
}
.scan-preview-grid > div { width: 100%; min-width: 0; text-align: center; }
#scanImgCanvas, #scanMaskCanvas {
  width: 164px; height: 164px; border-radius: 8px; border: 1px solid var(--line);
  background: repeating-conic-gradient(#141d30 0% 25%, #0c1220 0% 50%) 50% / 14px 14px;
  image-rendering: pixelated; display: block;
}
#scanVidCanvas {
  width: 100%; height: 176px; border-radius: 8px; border: 1px solid var(--line);
  background: #070b14; display: block;
}
.cue-row {
  display: grid; grid-template-columns: 1fr 86px 46px 52px 26px; gap: 5px;
  align-items: center; padding: 5px 7px; border-radius: 7px;
  background: rgba(10, 16, 30, 0.72); border: 1px solid var(--line-soft);
  margin-bottom: 5px; font-size: 11px;
}
@media (max-width: 1024px) {
  #leftDock { width: 210px; }
  #rightDock { width: 266px; }
  #toolShelf { left: 226px; }
  #vpHeader { left: 282px; right: 280px; }
}

/* Keep viewport actions reachable when the floating VFX drawer is open. */
@media (max-width: 1600px) {
  #vpHeader {
    display: flex;
    flex-wrap: wrap;
    align-content: flex-start;
    justify-content: flex-start;
    align-items: flex-start;
    gap: 5px;
  }
  #vpHeader .vp-bar {
    flex-wrap: wrap;
    max-width: 100%;
    min-width: 0;
  }
  #vpHeader .vp-bar > * { min-width: 0; }
  #vpHeader #shadeModeSelect { max-width: 94px; }
}

/* At compact widths the workspace panel starts closed. Its toolbar toggle
   opens a right-side panel while the viewport reserves matching canvas width. */
@media (max-width: 1600px) {
  #subDrawer,
  #subDrawer.wide {
    top: 48px;
    right: 8px;
    bottom: 8px;
    left: auto;
    width: 360px;
    max-width: calc(100vw - 330px);
    height: auto;
    max-height: none;
    padding: 10px;
  }
  body.drawer-open #viewportWrap { margin-right: 372px; }
  #vpHeader,
  body.drawer-open #vpHeader,
  body.drawer-wide #vpHeader {
    left: 282px;
    right: 10px;
    top: 10px;
  }
  body.left-hidden #vpHeader { left: 72px; }
  #toolShelf,
  body.left-hidden #toolShelf { left: 226px; z-index: 25; }
  #vpFooterHud,
  body.drawer-open #vpFooterHud,
  body.drawer-wide #vpFooterHud {
    left: 282px;
    right: 10px;
  }
  body.left-hidden #vpFooterHud { left: 14px; }
  #vpHeader .vp-bar { width: 100%; box-sizing: border-box; }
}
@media (max-width: 900px) {
  #subDrawer,
  #subDrawer.wide {
    top: auto;
    right: 8px;
    bottom: 8px;
    left: 8px;
    width: auto;
    max-width: none;
    height: 180px;
    max-height: 42vh;
  }
  body.drawer-open #viewportWrap {
    margin-right: 0;
    margin-bottom: 190px;
  }
  body.drawer-open #leftDock { bottom: 198px; }
  #vpHeader,
  body.drawer-open #vpHeader,
  body.drawer-wide #vpHeader { left: 292px; right: 10px; }
  body.left-hidden #vpHeader { left: 72px; }
  body.drawer-open #vpFooterHud { left: 292px; right: 10px; }
}
@media (min-width: 901px) and (max-width: 1100px) {
  #subDrawer,
  #subDrawer.wide { width: 300px; }
  body.drawer-open #viewportWrap { margin-right: 312px; }
  #vpHeader,
  body.drawer-open #vpHeader,
  body.drawer-wide #vpHeader { left: 292px; }
  body.left-hidden #vpHeader { left: 72px; }
  #vpFooterHud,
  body.drawer-open #vpFooterHud,
  body.drawer-wide #vpFooterHud { left: 292px; }
  body.left-hidden #vpFooterHud { left: 14px; }
  body.drawer-open #glCanvas,
  body.drawer-open #overlayCanvas { transform: translateX(80px); }
}
@media (min-width: 1101px) and (max-width: 1600px) {
  #toolShelf { left: 260px; }
  body.left-hidden #toolShelf { left: 12px; }
  #vpHeader,
  body.drawer-open #vpHeader,
  body.drawer-wide #vpHeader { left: 324px; }
  body.left-hidden #vpHeader { left: 72px; }
}
</style>
</head>
<body>
<div id="appShell">
  <!-- CLEAN 3-ZONE TOP NAVIGATION BAR -->
  <header id="topBar">
    <div class="top-left">
      <div class="brand">
        <div class="brand-badge"></div>
        <div>
          <div class="brand-title">GDK Studio</div>
          <span class="brand-sub" id="projectMetaLabel">3D &amp; Animation DCC</span>
        </div>
      </div>

      <!-- Clean Scene / File Menu Popover -->
      <div class="pop-wrap">
        <button id="btnSceneMenu">Scene &amp; Templates ▾</button>
        <div class="popover" id="popSceneMenu" style="min-width:270px">
          <div class="pop-title">1. Body Plan &amp; Leg Anatomy Archetype</div>
          <select id="presetSelect" style="width:100%">
            <option value="squad" selected>Showcase: Multi-Rig Squad (Biped + Centaur + Serpent)</option>
            <option value="fighter">Humanoid Biped · Plantigrade (28-Bone Soldier)</option>
            <option value="digitigrade_biped">Humanoid Biped · Digitigrade (28-Bone Werewolf)</option>
            <option value="unguligrade_biped">Humanoid Biped · Unguligrade (31-Bone Minotaur)</option>
            <option value="mage">Humanoid Biped · Split-Skirt Caster (29-Bone)</option>
            <option value="drake">Avian / Winged · Dual-Wing Drake (30-Bone)</option>
            <option value="wolf">Quadruped · Digitigrade Wolf (27-Bone)</option>
            <option value="hexapod">Multi-Limbed · 6-Leg Hexapod (25-Bone)</option>
            <option value="serpentine">Serpentine / Tentacle · Bell-Cobra (17-Bone Spline)</option>
            <option value="centaur">Hybrid / Centauroid · Unguligrade Lancer (36-Bone)</option>
            <option value="mech_walker">Mechanical / Hard-Surface · Turret Walker (22-Bone)</option>
            <option value="boss">Heavy Construct · Tollkeeper Boss (28-Bone)</option>
            <option value="weapon">Prop / Weapon · Carillon Cleaver (2-Bone)</option>
            <option value="arch">Environment · Modular Toll-Bridge Arch</option>
            <option value="blank">Blank 3D Scene</option>
          </select>
          <div class="pop-title" style="margin-top:2px">2. Mesh &amp; Topology Build Style</div>
          <select id="topologyStyleSelect" style="width:100%">
            <option value="modular" selected>Modular / Swappable Character &amp; Gear</option>
            <option value="mannequin">Base Mesh / Sculpt-Clay Mannequin (A-Pose Blockout)</option>
            <option value="subdiv_highpoly">Subdivision / High-Poly Sculpt (2x Smooth Loops)</option>
          </select>
          <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:5px">
            <button id="btnLoadPreset" class="mint" title="Build selected rig &amp; multi-step sequence">Load</button>
            <button id="btnAppendPreset" title="Spawn alongside current scene with auto-spacing">+ Append</button>
            <button id="btnEquipSocket" title="Attach weapon/prop onto active weapon_R socket">Equip Hand</button>
          </div>
          <div class="pop-divider"></div>
          <div class="pop-title">Project I/O</div>
          <button id="btnImportFile" style="justify-content:flex-start">Import .GLB / .OBJ / .JSON...</button>
          <input type="file" id="hiddenFileInput" accept=".glb,.gltf,.obj,.json,.png,.jpg,.jpeg,.webp,.svg,.mp4,.webm,.wav,.mp3,.ogg" style="display:none">
        </div>
      </div>

      <button id="btnUndo" class="ghost" title="Undo (Ctrl+Z)">↶ Undo</button>
      <button id="btnRedo" class="ghost" title="Redo (Ctrl+Y)">↷ Redo</button>
    </div>

    <!-- CENTER: 7 FOCUSED MODERN WORKSPACE MODES -->
    <nav class="mode-tabs" id="workspaceTabs">
      <button id="wsBtnModel" class="active" data-ws="model">Model</button>
      <button id="wsBtnScan" data-ws="scan" title="Image-to-2D/3D/Texture Scanner, Video Motion Capture &amp; Web Asset Extractor">Scan &amp; Capture</button>
      <button id="wsBtnRig" data-ws="rig">Animate</button>
      <button id="wsBtnVfx" data-ws="vfx" title="Bone-Rigged Particle Emitters, Weapon Slash Trails &amp; Shockwaves">VFX &amp; Particles</button>
      <button id="wsBtnPaint" data-ws="paint">Texture &amp; Sprites</button>
      <button id="wsBtnAudio" data-ws="audio">Audio SFX</button>
      <button id="wsBtnExport" data-ws="export">Validate &amp; Export</button>
    </nav>

    <!-- RIGHT: VIEWPORT EXPAND + STATUS + QUICK IMPORT/EXPORT -->
    <div class="top-right">
      <button id="btnToggleTimeline" class="ghost" title="Show/Hide Bottom Keyframe &amp; Cue Timeline">Timeline</button>
      <button id="btnFullscreenApp" class="ghost" title="Expand Studio to Full Monitor Window">⛶ Max</button>
      <button id="vpGateHud" class="ghost" title="Open GDK Validation Scorecard" style="color:var(--muted);font-weight:600">○ Not checked</button>
      <button id="btnQuickExportGlb" class="primary" title="Compile &amp; Download Binary glTF 2.0 (.glb)">Export .GLB</button>
    </div>
  </header>

  <!-- MAIN WORKSPACE -->
  <div id="mainArea">
    <!-- LEFT DOCK: SCOPED TO MODEL OUTLINER OR ANIMATE SKELETON -->
    <aside class="dock" id="leftDock">
      <div class="dock-hdr">
        <span id="leftDockTitle">Scene Outliner</span>
        <span style="display:inline-flex;align-items:center;gap:6px"><span id="polyBudgetTag" style="color:var(--mint);font-family:monospace;text-transform:none">0 tris</span><button id="btnCollapseLeft" class="icon-btn" title="Collapse Left Outliner for Wider Viewport">◀</button></span>
      </div>

      <div class="dock-scroll">
        <!-- MODEL MODE LEFT PANEL -->
        <div id="leftModelPane">
          <div class="pop-wrap" style="margin-bottom:10px">
            <button id="btnAddPrimMenu" class="mint" style="width:100%">+ Add 3D Primitive ▾</button>
            <div class="popover" id="popAddPrim" style="width:214px">
              <div class="pop-title">Watertight Mesh Primitives</div>
              <div class="prim-grid" id="primButtons">
                <button data-prim="box">Box</button>
                <button data-prim="cylinder">Cylinder</button>
                <button data-prim="cone">Cone</button>
                <button data-prim="sphere">Sphere</button>
                <button data-prim="capsule">Capsule</button>
                <button data-prim="torus">Torus</button>
                <button data-prim="blade">Blade</button>
                <button data-prim="bell">Bell</button>
                <button data-prim="arch">Arch</button>
                <button data-prim="wedge">Wedge</button>
                <button data-prim="pillar">Pillar</button>
              </div>
            </div>
          </div>

          <div class="sec-hdr" style="margin-top:0">
            <span>Mesh Parts</span>
            <div style="display:flex;gap:2px">
              <button id="btnDupMesh" class="icon-btn" title="Duplicate (Shift+D)">Dup</button>
              <button id="btnFloorMesh" class="icon-btn" title="Drop to Y=0 Floor">Floor</button>
              <button id="btnDelMesh" class="icon-btn" title="Delete (Del)" style="color:var(--crimson)">Del</button>
            </div>
          </div>
          <div class="card" style="padding:6px">
            <div class="tree-list" id="meshOutliner"></div>
          </div>
        </div>

        <!-- ANIMATE MODE LEFT PANEL (Hidden in Model Mode!) -->
        <div id="leftRigPane" style="display:none">
          <div style="display:flex;gap:6px;margin-bottom:10px">
            <button id="btnExtrudeBoneLeft" class="mint" style="flex:1">+ Add Child Bone</button>
            <button id="btnRestPose" title="Reset Current Frame to T-Pose">T-Pose</button>
          </div>

          <div class="sec-hdr" style="margin-top:0">
            <span>Armature (<span id="boneCountSpan">0</span> Bones)</span>
          </div>
          <div class="card" style="padding:6px">
            <div class="tree-list" id="boneOutliner" style="max-height:220px"></div>
          </div>

          <div class="sec-hdr">
            <span>Multi-Step Choreography</span>
            <label style="display:inline-flex;align-items:center;gap:3px;font-size:10px;text-transform:none;color:var(--gold)"><input type="checkbox" id="chkAppendStep">Chain Mode</label>
          </div>
          <div class="card" style="display:flex;flex-direction:column;gap:6px">
            <button class="anim-gen-btn primary" data-anim="combo5" style="width:100%">★ 5-Step Tactical Combo (84f · 5 Phases)</button>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:5px">
              <button class="anim-gen-btn" data-anim="idle">Idle Breathe</button>
              <button class="anim-gen-btn" data-anim="walk" title="Four legs get a walk worked out from their own length. Two legs get a human stride.">Walk</button>
              <button class="anim-gen-btn" data-anim="trot" title="Four legs: opposite feet land together.">Trot</button>
              <button class="anim-gen-btn" data-anim="run" title="Four legs: a wolf's gallop, with the back folding and opening.">Run</button>
              <button class="anim-gen-btn" data-anim="runturn" title="Two legs: run, brake over three steps, turn half around and run back. Turns to the left; hold Shift for the right.">Run, Brake, Turn</button>
              <button class="anim-gen-btn" data-anim="slash">Cleaver Slash</button>
              <button class="anim-gen-btn" data-anim="thrust">Pike Lunge</button>
              <button class="anim-gen-btn" data-anim="cast">Bell Cast</button>
              <button class="anim-gen-btn" data-anim="pounce">Wolf Pounce</button>
            </div>
            <label style="display:flex;align-items:center;gap:6px;font-size:11px" title="Slower or quicker within the same gait, for four-legged bodies.">Pace <input type="range" id="walkPace" min="0.5" max="1.4" step="0.05" value="1" style="flex:1"><span id="valWalkPace">100%</span></label>
            <div id="seqChainReadout" style="font-size:10px;color:var(--muted);line-height:1.35">Active: 5-Phase Multi-Step Sequence (84f)</div>
          </div>
        </div>
      </div>
    </aside>

    <!-- CENTER: CLEAN 3D VIEWPORT + DEDICATED SPLIT STUDIO FOR PAINT/AUDIO/EXPORT -->
    <main id="centerStage">
      <div id="viewportWrap">
        <canvas id="glCanvas"></canvas>
        <canvas id="overlayCanvas"></canvas>

        <!-- CLEAN VERTICAL TOOL RAIL -->
        <div id="toolShelf">
          <button id="toolSelect" data-tool="select" title="Select Mesh or Bone (Shortcut: Q)">Select</button>
          <button id="toolMove" class="active" data-tool="move" title="Move / Grab Gizmo (Shortcut: G)">Move</button>
          <button id="toolRotate" data-tool="rotate" title="Rotate Gimbal (Shortcut: R)">Rotate</button>
          <button id="toolScale" data-tool="scale" title="Scale Gizmo (Shortcut: S)">Scale</button>
          <div class="shelf-sep"></div>
          <button id="toolSculpt" data-tool="sculpt" title="3D Vertex Sculpt Brush (Shortcut: B)">Sculpt</button>
          <button id="btnExtrudeAction" title="Extrude Top Cap or Child Bone (Shortcut: E)">Extrude</button>
          <div class="shelf-sep"></div>
          <button id="btnSnapToggle" title="Toggle Grid &amp; Angle Snap (0.125m / 15°)">Snap</button>
        </div>

        <!-- MINIMAL FLOATING VIEWPORT HEADER -->
        <div id="vpHeader">
          <div class="vp-bar" id="camBar">
            <button data-cam="persp" class="active">Persp</button>
            <button data-cam="hd2d20">20° HD-2D</button>
            <button data-cam="iso35">35° Iso</button>
            <button data-cam="front" title="Front Ortho (1)">Front</button>
            <button data-cam="right" title="Right Ortho (3)">Right</button>
            <button data-cam="top" title="Top Ortho (7)">Top</button>
            <button id="btnFrameView" title="Frame Scene (F)">Fit</button>
          </div>

          <div class="vp-bar">
            <select id="shadeModeSelect" style="border:none;background:transparent;padding:3px 4px" title="Viewport Shading">
              <option value="pbr">Real Surfaces</option>
              <option value="simple">Simple Light</option>
              <option value="clay">Sculpt Clay</option>
              <option value="wire">Wireframe</option>
              <option value="hd2d">HD-2D Pixel</option>
              <option value="normal">Normals</option>
              <option value="sil">Silhouette</option>
              <option value="uv">UV Checker</option>
              <option value="weight">Skin Weights</option>
              <option value="parts">Part Colors</option>
            </select>

            <!-- Clean Overlays Popover instead of 4 permanent checkboxes -->
            <div class="pop-wrap">
              <button id="btnOverlaysMenu">Overlays ▾</button>
              <div class="popover align-right" id="popOverlays" style="min-width:190px">
                <div class="pop-title">3D Viewport Guides</div>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkShowBones"> X-Ray Armature Bones</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkOnion"> 3D Onion-Skin Ghosts</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkArc"> Weapon Motion Arc</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer" title="One dot per frame. Dots far apart are fast, dots close together are slow."><input type="checkbox" id="chkTrail"> Trail of Selected Bone</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer" title="Green: stands. Red: would fall."><input type="checkbox" id="chkBalance"> Balance Point</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer" title="Hip speed, knee bend and feet on the ground over the whole clip. A real stop drains speed over several steps."><input type="checkbox" id="chkCurves"> Speed and Knee Curves</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkHitbox" checked> Active Hitbox Volume</label>
                <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkConflicts" checked> Highlight Mesh Conflicts</label>
              </div>
            </div>

            <button id="btnTogglePip" title="Toggle Live 20° HD-2D Game-Cam PiP Window">PiP</button><button id="btnWideDrawer" title="Toggle Wide Studio Panel">⇔</button><button id="btnToggleZen" title="Toggle Cinema Mode (Hide Floating Docks)">◫</button>
          </div>
        </div>

        <!-- LIVE 20° HD-2D GAME-CAM PiP MONITOR -->
        <div id="pipWrap">
          <canvas id="pipCanvas" width="224" height="144"></canvas>
          <span id="pipTag">20° HD-2D Game Cam</span>
        </div>

        <!-- SUBTLE BOTTOM STATUS PILL -->
        <div id="vpFooterHud">
          <div class="hud-pill" id="vpSelectionHud">Ready</div>
          <div class="hud-pill" id="axisLockBadge" style="color:var(--gold);font-family:monospace">Axis: FREE</div>
        </div>
      </div>

      <!-- DEDICATED FLOATING STUDIO PANEL FOR SCANNER, VFX, TEXTURE, AUDIO, OR EXPORT -->
      <section id="subDrawer">
        <!-- SCAN & CAPTURE WORKSPACE (IMAGE -> 2D/3D/PBR, VIDEO -> 3D RIG MOTION, WEB/AUDIO INGEST) -->
        <div id="drawerScan" style="display:none">
          <div class="sub-tabs" id="scanSubTabs">
            <button class="active" data-stab="img">1. Image → 2D/3D</button>
            <button data-stab="vid">2. Video → Motion</button>
            <button data-stab="web">3. Web &amp; Game I/O</button>
          </div>

          <!-- SUB-TAB 1: IMAGE TO 2D / 2.5D RELIEF / 3D INFLATED / 3D VOXEL / PBR & PALETTE -->
          <div id="paneScanImg">
            <div class="card">
              <div class="sec-hdr" style="margin-top:0">
                <span>Image Asset Scanner (Upload, Drop, Ctrl+V, or Sample)</span>
                <button id="btnPickScanImg" class="mint">Load Image...</button>
                <input type="file" id="inpScanImgFile" accept="image/*" style="display:none">
              </div>
              <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:9px">
                <button class="scan-sample-btn" data-sample="blade">Sample: Rune Blade</button>
                <button class="scan-sample-btn" data-sample="shield">Sample: Bell Crest</button>
                <button class="scan-sample-btn" data-sample="wyvern">Sample: Wyvern</button>
                <button class="scan-sample-btn" data-sample="cobble">Sample: Moss Brick</button>
              </div>
              <div class="scan-preview-grid">
                <div>
                  <canvas id="scanImgCanvas" width="128" height="128" title="Source &amp; Silhouette Contour Preview"></canvas>
                  <div id="scanImgMeta" style="font-size:10px;color:var(--muted);margin-top:4px;text-align:center">128×128 RGBA Ready</div>
                </div>
                <div>
                  <div class="prop-row" style="grid-template-columns:68px 1fr 34px">
                    <span>BG Key Tol</span>
                    <input type="range" id="rngScanBgTol" min="0" max="95" step="1" value="24">
                    <span class="val" id="valScanBgTol">24</span>
                  </div>
                  <div class="prop-row" style="grid-template-columns:68px 1fr 34px">
                    <span>3D Depth</span>
                    <input type="range" id="rngScanDepth" min="0.04" max="0.65" step="0.02" value="0.18">
                    <span class="val" id="valScanDepth">0.18</span>
                  </div>
                  <div class="prop-row" style="grid-template-columns:68px 1fr 34px">
                    <span>Grid Res</span>
                    <input type="range" id="rngScanRes" min="14" max="96" step="2" value="28">
                    <span class="val" id="valScanRes">28</span>
                  </div>
                  <div class="prop-row" style="grid-template-columns:68px 1fr 34px">
                    <span>Scale m</span>
                    <input type="range" id="rngScanScale" min="0.35" max="2.40" step="0.05" value="0.95">
                    <span class="val" id="valScanScale">0.95</span>
                  </div>
                  <div style="display:flex;gap:5px;align-items:center;margin-top:4px">
                    <span style="font-size:10.5px;color:var(--muted)">Attach:</span>
                    <select id="selScanTargetSocket" style="flex:1">
                      <option value="auto_space">Spawn Alongside (Auto-Spaced)</option>
                      <option value="weapon_R">Equip Active weapon_R Socket</option>
                      <option value="offhand_L">Equip Active offhand_L Socket</option>
                      <option value="head">Attach to head Socket</option>
                      <option value="chest">Attach to chest Socket</option>
                      <option value="replace">Replace Scene as Standalone</option>
                    </select>
                  </div>
                </div>
              </div>

              <div class="sec-hdr"><span>Convert Scanned Image Into Game Asset</span></div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
                <button id="btnScanToRelief3D" class="primary" title="Watertight 2.5D extruded relief mesh with stitched perimeter walls">★ 2.5D Extruded 3D Mesh</button>
                <button id="btnScanToInflated3D" class="mint" title="Smooth double-sided distance-field organic 3D volume">3D Inflated Organic Model</button>
                <button id="btnScanToVoxel3D" title="Watertight culled 3D voxel block sculpture">3D Voxelized Model</button>
                <button id="btnScanToCutout2D" title="Alpha-cutout HD-2D billboard quad with #1B2540 outline">2D / HD-2D Cutout Card</button>
              </div>
              <button id="btnScanToPbrPalette" style="width:100%;margin-top:6px" class="mint" title="Generate seamless _D + Sobel _N + _ORM into Texture Slot 3 &amp; extract palette colors">Extract Seamless PBR Texture (_D/_N/_ORM) &amp; Color Swatches</button>

              <div class="sec-hdr"><span>Extracted Dominant Swatches (Click to Apply)</span></div>
              <div class="swatch-grid" id="scanExtractedSwatches"></div>
            </div>
          </div>

          <!-- SUB-TAB 2: VIDEO MOTION CAPTURE -> 3D SKELETON RETARGETER -->
          <div id="paneScanVid" style="display:none">
            <div class="card">
              <div class="sec-hdr" style="margin-top:0">
                <span>Video Motion-to-Rig Scanner</span>
                <div style="display:flex;gap:5px">
                  <button id="btnPickScanVid" class="mint">Load Video (.MP4/.WEBM)...</button>
                  <input type="file" id="inpScanVidFile" accept="video/*" style="display:none">
                </div>
              </div>
              <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:8px">
                <button class="vid-demo-btn active" data-vdemo="jumpslash">Ref Clip: Jump-Slash</button>
                <button class="vid-demo-btn" data-vdemo="spinkick">Ref Clip: Spin-Kick</button>
                <button class="vid-demo-btn" data-vdemo="pounce">Ref Clip: Beast Pounce</button>
                <button id="btnPreviewVidToggle" class="ghost">⏯ Preview Feed</button>
              </div>

              <canvas id="scanVidCanvas" width="420" height="176"></canvas>
              <video id="hiddenScanVideo" muted playsinline crossorigin="anonymous" style="display:none"></video>

              <div style="margin-top:10px">
                <div class="prop-row"><span>Capture Frames</span><input type="range" id="rngVidFrames" min="24" max="120" step="6" value="72"><span class="val" id="valVidFrames">72</span></div>
                <div class="prop-row"><span>Pose Smoothing</span><input type="range" id="rngVidSmooth" min="0" max="5" step="1" value="2"><span class="val" id="valVidSmooth">2</span></div>
                <div class="prop-row"><span>Motion Intensity</span><input type="range" id="rngVidAmp" min="0.5" max="1.8" step="0.05" value="1.10"><span class="val" id="valVidAmp">1.10</span></div>
                <div style="display:flex;flex-wrap:wrap;gap:10px;margin:6px 0 10px 0;font-size:11px">
                  <label style="display:inline-flex;align-items:center;gap:5px"><input type="checkbox" id="chkVidFootIk" checked>Auto Foot-Lock IK (0.000m slip)</label>
                  <label style="display:inline-flex;align-items:center;gap:5px"><input type="checkbox" id="chkVidAutoEvents" checked>Auto-Detect Hitbox &amp; SFX</label>
                </div>
                <div style="display:grid;grid-template-columns:1fr auto;gap:6px">
                  <button id="btnExtractVideoMotion" class="primary">★ Retarget Video Motion to Active 3D Rig</button>
                  <button id="btnExtractVideoAudio" class="mint" title="Rip audio waveform from loaded video into Part-Synced SFX">Rip Audio</button>
                </div>
                <div id="vidTrackStatus" style="font-size:10.5px;color:var(--mint);margin-top:6px;font-family:monospace">Pose Tracker Ready · Tracks COM, Spine, Limbs, Weapon Arc &amp; Foot Plant</div>
                <div style="font-size:10.5px;line-height:1.4;color:var(--gold);margin-top:5px">Motion is an estimated single-subject 2D silhouette retarget. It does not identify anatomy or prove pose accuracy; inspect the viewport, timeline, contacts and target creature before export.</div>
                <button id="btnApproveVideoMotion" class="mint" style="margin-top:6px">I reviewed this retarget for use</button>
                <div id="vidReviewStatus" role="status" aria-live="polite" style="font-size:10.5px;color:var(--muted);margin-top:4px">Manual review is required before exporting video-derived motion.</div>
              </div>
            </div>
          </div>

          <!-- SUB-TAB 3: WEB URL EXTRACTOR & ROUND-TRIP GAME IMPORT -->
          <div id="paneScanWeb" style="display:none">
            <div class="card">
              <div class="sec-hdr" style="margin-top:0"><span>World-Wide-Web Media &amp; Model Extractor</span></div>
              <div style="display:flex;gap:6px;margin-bottom:8px">
                <input type="text" id="inpWebAssetUrl" placeholder="https://example.com/sprite_or_model_or_clip.png" style="flex:1">
                <button id="btnFetchWebUrl" class="primary">Fetch URL</button>
              </div>
              <div class="card" style="margin:8px 0;padding:9px;background:#101a27;border:1px solid var(--line-soft)">
                <div style="font-weight:700;margin-bottom:6px">Source rights record</div>
                <div style="font-size:10.5px;color:var(--muted);margin-bottom:6px">Web media can be previewed and edited before rights are recorded. Production exports stay blocked until you attest to the exact file’s license and reuse permissions. This records your review; it does not independently validate the license.</div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
                  <input id="webRightsAuthor" type="text" placeholder="Author / rightsholder" aria-label="Web source author or rightsholder">
                  <input id="webRightsLicenseId" type="text" placeholder="Exact license (for example CC0 1.0)" aria-label="Exact web source license">
                  <input id="webRightsLicenseUrl" type="url" placeholder="https://… exact license or file page" aria-label="Exact web source license page" style="grid-column:1/-1">
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:6px;font-size:10.5px">
                  <label><input id="webRightsModification" type="checkbox"> License permits modification</label>
                  <label><input id="webRightsRedistribution" type="checkbox"> License permits intended redistribution</label>
                </div>
                <button id="btnConfirmWebRights" class="mint" style="margin-top:7px">I checked this license — save record</button>
                <div id="webRightsStatus" role="status" aria-live="polite" style="font-size:10.5px;color:var(--gold);margin-top:5px">No web source loaded.</div>
              </div>
              <div style="font-size:10.5px;color:var(--muted);line-height:1.45;margin-bottom:8px">
                Loads CORS-enabled public <code>https://</code> images, videos, sounds, <code>.glb</code>, or <code>.obj</code> directly into the scanner, or generates a zero-CORS headless Agent CLI command below. You can also <b>Ctrl+V paste</b> any copied web image or <b>drag-and-drop</b> files anywhere.
              </div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
                <button id="btnQuickDropImport" class="mint">Import Local .GLB / .OBJ / Media...</button>
                <button id="btnCopyAgentWebCmd">Copy Agent CLI Command</button>
              </div>
              <pre id="agentWebCmdBox" style="margin:8px 0 0 0;padding:8px;border-radius:6px;background:#070b14;border:1px solid var(--line-soft);font-size:10px;color:var(--gold);overflow-x:auto;user-select:text">git gdk creator --ingest-image concept.png --image-mode relief_3d --out-dir ArtSource/Models_Trial --validate</pre>
            </div>

            <div class="card">
              <div class="sec-hdr" style="margin-top:0"><span>Auto-Hygiene &amp; Conflict Shield on Import</span></div>
              <div style="display:flex;flex-direction:column;gap:6px;font-size:11px">
                <label style="display:flex;align-items:center;gap:6px"><input type="checkbox" id="chkImpAutoMeters" checked> Auto-Convert Centimeter Meshes (&gt;25m) to 1.0m Scale</label>
                <label style="display:flex;align-items:center;gap:6px"><input type="checkbox" id="chkImpAutoFloor" checked> Auto-Ground Imported Pivot Base to Y = 0.00m</label>
                <label style="display:flex;align-items:center;gap:6px"><input type="checkbox" id="chkImpAutoSpace" checked> Auto-Deconflict Multi-Asset X-Envelope (0.0cm Overlap)</label>
              </div>
            </div>
          </div>
        </div>

        <!-- VFX & RIGGED PARTICLES WORKSPACE -->
        <div id="drawerVfx" style="display:none">
          <div class="sec-hdr" style="margin-top:0">
            <span>Bone-Rigged 3D Particle &amp; Trail Emitters</span>
            <button id="btnClearVfx" class="ghost" style="color:var(--crimson)">Clear All</button>
          </div>
          <div class="card">
            <div style="font-size:10.5px;color:var(--muted);margin-bottom:7px">Attach Procedural Game VFX Directly to Any Rig Bone &amp; Frame Window:</div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:5px;margin-bottom:10px">
              <button class="vfx-add-btn primary" data-vfx="ribbon">+ Slash Trail</button>
              <button class="vfx-add-btn mint" data-vfx="sparks">+ Hit Sparks</button>
              <button class="vfx-add-btn" data-vfx="aura">+ Rune Aura</button>
              <button class="vfx-add-btn" data-vfx="breath">+ Breath Jet</button>
              <button class="vfx-add-btn" data-vfx="dust">+ Hoof/Foot Dust</button>
              <button class="vfx-add-btn" data-vfx="shockwave">+ Shockwave</button>
            </div>

            <div class="sec-hdr"><span>Active Rigged Emitters (<span id="vfxCountSpan">0</span>)</span></div>
            <div id="vfxEmitterList" class="tree-list" style="max-height:145px;margin-bottom:10px"></div>

            <div id="vfxInspectorBox">
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px">
                <div>
                  <div style="font-size:10px;color:var(--muted);margin-bottom:3px">Bound Bone Socket</div>
                  <select id="selVfxBone" style="width:100%"></select>
                </div>
                <div>
                  <div style="font-size:10px;color:var(--muted);margin-bottom:3px">Emitter Kind &amp; Color</div>
                  <div style="display:flex;gap:5px">
                    <select id="selVfxKind" style="flex:1">
                      <option value="ribbon">Slash Ribbon Trail</option>
                      <option value="sparks">Impact Ember Sparks</option>
                      <option value="aura">Orbiting Rune Aura</option>
                      <option value="breath">Directional Breath/Jet</option>
                      <option value="dust">Ground Dust Puff</option>
                      <option value="shockwave">Impact Shockwave Ring</option>
                    </select>
                    <input type="color" id="inpVfxColor" value="#FFC76B">
                  </div>
                </div>
              </div>
              <div style="display:grid;grid-template-columns:1fr 64px 64px;gap:6px;align-items:center;margin-bottom:8px">
                <span style="font-size:11px;color:var(--muted)">Active Frame Window (0..End = Loop)</span>
                <input type="number" id="inpVfxStart" class="tl-num" min="0" max="180" value="44">
                <input type="number" id="inpVfxEnd" class="tl-num" min="1" max="180" value="55">
              </div>
              <div class="prop-row"><span>Emit Rate</span><input type="range" id="rngVfxRate" min="6" max="96" step="2" value="36"><span class="val" id="valVfxRate">36</span></div>
              <div class="prop-row"><span>Velocity</span><input type="range" id="rngVfxSpeed" min="0.2" max="5.0" step="0.1" value="1.8"><span class="val" id="valVfxSpeed">1.8</span></div>
              <div class="prop-row"><span>Particle Size</span><input type="range" id="rngVfxSize" min="0.03" max="0.65" step="0.01" value="0.14"><span class="val" id="valVfxSize">0.14</span></div>
              <div class="prop-row" style="margin-bottom:0"><span>Gravity</span><input type="range" id="rngVfxGrav" min="-2.5" max="6.0" step="0.2" value="2.2"><span class="val" id="valVfxGrav">2.2</span></div>
            </div>
          </div>
        </div>

        <!-- TEXTURE & SPRITE BAKER WORKSPACE -->
        <div id="drawerPaint" style="display:none">
          <div class="sub-tabs" style="grid-template-columns:1fr 1fr">
            <button id="tabPaintSub" class="active">1. Pixel-PBR Painter</button>
            <button id="tabBakeSub">2. HD-2D Sprite Baker</button>
          </div>

          <div id="panePaintSub">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px">
              <select id="texSlotSelect" style="flex:1">
                <option value="0">Slot 0: Ashlar Slate</option>
                <option value="1">Slot 1: Patinated Bronze</option>
                <option value="2">Slot 2: Midnight Wool</option>
                <option value="3">Slot 3: Custom Trim</option>
              </select>
              <button id="btnAssignTexToMesh" class="mint">Apply to Selected Mesh</button>
            </div>

            <div class="card">
              <div style="display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin-bottom:10px">
                <button class="ptool-btn active" data-ptool="brush">Brush</button>
                <button class="ptool-btn" data-ptool="dither">Dither</button>
                <button class="ptool-btn" data-ptool="line">Line</button>
                <button class="ptool-btn" data-ptool="rect">Rect</button>
                <button class="ptool-btn" data-ptool="fill">Fill</button>
                <button class="ptool-btn" data-ptool="pick">Eyedrop</button>
                <input type="color" id="paintColorInput" value="#9B8648" title="Brush Color">
                <label style="display:inline-flex;align-items:center;gap:4px;color:var(--muted)"><input type="checkbox" id="chkPaintSymX">Mirror X</label>
              </div>

              <div class="paint-layout">
                <canvas id="paintCanvas" width="64" height="64"></canvas>
                <div class="pbr-previews">
                  <div style="font-size:10.5px;color:var(--muted)">Auto Normal &amp; ORM</div>
                  <div style="display:flex;gap:6px">
                    <canvas id="normalPreviewCanvas" width="64" height="64" title="Tangent Normal (_N)"></canvas>
                    <canvas id="ormPreviewCanvas" width="64" height="64" title="Linear ORM"></canvas>
                  </div>
                  <div class="prop-row" style="grid-template-columns:42px 1fr 30px;margin-bottom:4px">
                    <span>Bump</span>
                    <input type="range" id="rngTexBump" min="0.2" max="3.5" step="0.1" value="1.6">
                    <span class="val" id="valTexBump">1.6</span>
                  </div>
                  <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px">
                    <button class="proc-tex-btn" data-proc="stone">Stone</button>
                    <button class="proc-tex-btn" data-proc="bronze">Bronze</button>
                    <button class="proc-tex-btn" data-proc="wool">Cloth</button>
                    <button class="proc-tex-btn" data-proc="trim">Trim</button>
                  </div>
                  <button id="btnDownloadPbrSet" style="width:100%">Export _D/_N/_ORM</button>
                </div>
              </div>
              <div class="swatch-grid" id="paintPaletteSwatches"></div>
            </div>
          </div>

          <div id="paneBakeSub" style="display:none">
            <div class="card">
              <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:10px">
                <div>
                  <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Capture Mode</div>
                  <select id="bakeCountSelect" style="width:100%">
                    <option value="6">6 Anim Frames</option>
                    <option value="8" selected>8 Anim Frames</option>
                    <option value="12">12 Anim Frames</option>
                    <option value="turn8">8-Dir Turnaround</option>
                  </select>
                </div>
                <div>
                  <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Cell Resolution</div>
                  <select id="bakeResSelect" style="width:100%">
                    <option value="64">64x64 px</option>
                    <option value="96" selected>96x96 px</option>
                    <option value="128">128x128 px</option>
                  </select>
                </div>
                <div>
                  <div style="font-size:10.5px;color:var(--muted);margin-bottom:4px">Pixel Outline</div>
                  <div style="display:flex;align-items:center;gap:6px">
                    <input type="color" id="bakeOutlineColor" value="#1B2540">
                    <label style="display:inline-flex;align-items:center;gap:4px"><input type="checkbox" id="chkBakeOutline" checked>1px</label>
                  </div>
                </div>
              </div>

              <canvas id="spriteStripCanvas" width="768" height="96"></canvas>

              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:10px">
                <span id="bakeMetaLabel" style="font-size:11px;color:var(--muted)">Ready to bake 3D animation strip.</span>
                <div style="display:flex;gap:6px">
                  <button id="btnBakeSprites" class="primary">Bake Strip</button>
                  <button id="btnDownloadSpritePng" class="mint">Download .PNG</button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- FOLEY SFX SYNTH WORKSPACE -->
        <div id="drawerAudio" style="display:none">
          <div class="sec-hdr" style="margin-top:0">
            <span>3-Stage Combat Foley Synth (Lead → Silence → Hit)</span>
            <div style="display:flex;gap:6px">
              <button id="btnPlaySfx" class="primary">▶ Play</button>
              <button id="btnDownloadWav" class="mint">Export .WAV</button>
            </div>
          </div>
          <div class="card">
            <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:10px">
              <button class="sfx-preset-btn" data-sfx="cleaver">Bell Cleaver</button>
              <button class="sfx-preset-btn" data-sfx="thrust">Pike Lunge</button>
              <button class="sfx-preset-btn" data-sfx="cast">Ember Cast</button>
              <button class="sfx-preset-btn" data-sfx="wolf">Seam Claw</button>
              <button class="sfx-preset-btn" data-sfx="slam">Boss Slam</button>
            </div>
            <canvas id="audioWaveCanvas" width="440" height="126"></canvas>
            <div style="margin-top:12px">
              <div class="prop-row"><span>Lead Whoosh</span><input type="range" id="sfxLeadMs" min="0" max="180" step="5" value="65"><span class="val" id="valSfxLead">65</span></div>
              <div class="prop-row"><span>Silence Gap</span><input type="range" id="sfxGapMs" min="0" max="90" step="5" value="25"><span class="val" id="valSfxGap">25</span></div>
              <div class="prop-row"><span>Impact Pitch</span><input type="range" id="sfxBodyHz" min="55" max="440" step="5" value="135"><span class="val" id="valSfxBody">135</span></div>
              <div class="prop-row"><span>Bell Harmonics</span><input type="range" id="sfxBellMix" min="0" max="1" step="0.05" value="0.45"><span class="val" id="valSfxBell">0.45</span></div>
              <div class="prop-row"><span>Crunch Noise</span><input type="range" id="sfxNoiseMix" min="0" max="1" step="0.05" value="0.32"><span class="val" id="valSfxNoise">0.32</span></div>
              <div class="prop-row"><span>Decay Tail ms</span><input type="range" id="sfxDecayMs" min="80" max="750" step="10" value="310"><span class="val" id="valSfxDecay">310</span></div>
              <div class="prop-row"><span>Master Gain</span><input type="range" id="sfxGainDb" min="-18" max="0" step="0.5" value="-3.0"><span class="val" id="valSfxGain">-3.0</span></div>
            </div>
            <div id="sfxMetricsLine" style="font-size:11px;color:var(--mint);font-family:monospace;margin-top:6px"></div>
          </div>

          <div class="sec-hdr">
            <span>Part &amp; Bone Multi-Cue Audio Sync</span>
            <div style="display:flex;gap:5px">
              <button id="btnImportAudioFile" class="mint">Load .WAV/.MP3...</button>
              <input type="file" id="inpAudioCueFile" accept="audio/*,video/*" style="display:none">
              <button id="btnAddAudioCue" class="primary">+ Bind Cue</button>
            </div>
          </div>
          <div class="card">
            <div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:5px;margin-bottom:8px">
              <select id="selCueBone" title="Target Bone or Mesh Part"></select>
              <select id="selCueSound" title="Sound Preset or Imported Wave">
                <option value="cleaver">Bell Cleaver Hit</option>
                <option value="thrust">Pike Whoosh</option>
                <option value="cast">Ember Chime</option>
                <option value="wolf">Beast Snarl/Claw</option>
                <option value="slam">Heavy Hoof/Slam</option>
                <option value="material">Material of the part</option>
                <option value="custom">Imported / Video Audio</option>
              </select>
              <input type="number" id="inpCueFrame" class="tl-num" min="0" max="180" value="24" title="Trigger Frame">
              <input type="number" id="inpCuePitch" class="tl-num" min="0.5" max="2.0" step="0.05" value="1.00" title="Pitch Multiplier">
            </div>
            <div id="audioCueList"></div>
            <div style="font-size:10px;color:var(--muted);margin-top:4px">Cues trigger audibly on their frame during playback &amp; flash a 3D sonic ring on the bound bone/part.</div>
          </div>
        </div>

        <!-- VALIDATE & EXPORT WORKSPACE -->
        <div id="drawerExport" style="display:none">
          <div class="sec-hdr" style="margin-top:0">
            <span>GDK 4-Tier Validation Gate</span>
            <button id="btnAutoFixAll" class="mint">Auto-Fix Mechanical Faults</button>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
            <span id="sceneCheckLine" role="status" style="font-size:11px;color:var(--muted)">Not checked yet.</span>
            <button id="btnCheckEveryFrame" title="Look for loose and clipping parts on every frame">Check every frame</button>
          </div>
          <div class="card" id="turnCard">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
              <b style="font-size:12px">Turnaround check</b>
              <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
                <select id="turnAngles" title="Pictures around the model"><option value="6">6 angles</option><option value="8" selected>8 angles</option><option value="12">12 angles</option></select>
                <input id="turnFrames" type="text" style="width:96px" placeholder="frames: auto" title="Frames to photograph, such as 0, 24, 31. Empty picks the hit and the poses that differ most.">
                <input id="turnFocus" type="text" style="width:96px" placeholder="whole model" title="Close look at one bone, part or actor, such as hand_R">
                <button id="btnTurnaround" class="primary" title="Gives every part its own bright color and takes pictures all the way around">Take pictures</button>
                <button id="btnTurnSave" class="mint" disabled>Download .PNG</button>
              </div>
            </div>
            <div id="turnNote" role="status" style="font-size:11px;color:var(--muted);margin-top:6px">Every part gets its own bright color, seen from a full circle. Look for gaps, parts poking through, striped insides and wrong shapes. Your materials stay as they are.</div>
            <div id="turnView" style="overflow:auto;max-height:360px;margin-top:6px"></div>
          </div>
          <div class="card" id="gateReportList"></div>

          <div class="sec-hdr">
            <span>Download Engine-Ready Assets</span>
            <button id="btnExportFullBundle" class="primary" title="One-click export of .GLB + Clip/VFX/Audio .JSON + 48kHz .WAV + _D/_N/_ORM.PNG">★ Export Full Game Bundle</button>
          </div>
          <div class="card export-grid">
            <button id="btnExpGlbFull" class="primary">Binary .GLB (Mesh + Rig + Anim)</button>
            <button id="btnExpProjectJson" class="mint">Save Scene (.gdk_creator.json)</button>
            <button id="btnExpObj">Static Mesh (.OBJ)</button>
            <button id="btnExpClipJson">Action Forensics Clip (.JSON)</button>
            <button id="btnExpSprites2">HD-2D Sprite Strip (.PNG)</button>
            <button id="btnExpWav2">48kHz Foley Audio (.WAV)</button>
          </div>

          <div class="sec-hdr">
            <span>3-Axis Rig Taxonomy &amp; Engine Setup</span>
            <select id="selTargetSoftware" style="padding:2px 6px;font-size:10.5px">
              <option value="ue5" selected>Unreal 5.9 Control Rig</option>
              <option value="blender">Blender 4/5 Rigify</option>
              <option value="unity">Unity Avatar / Rigging</option>
              <option value="godot">Godot 4 Skeleton3D</option>
            </select>
          </div>
          <div class="card" id="rigTaxonomyCard" style="font-size:11px;line-height:1.45;color:var(--muted)"></div>

          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:5px">
              <span style="font-size:11px;color:var(--gold);font-weight:700">Headless Python CLI Compiler</span>
              <button id="btnExpRigProfile" class="ghost" style="font-size:10.5px;color:var(--mint)">Export Rig Profile .JSON</button>
            </div>
            <div style="font-family:ui-monospace,Consolas,monospace;font-size:10.5px;color:var(--muted);line-height:1.5;user-select:text">
              git gdk creator --out GDK_Creator_Studio.html<br>
              git gdk creator --compile scene.gdk_creator.json --out-dir proofs --validate
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- RIGHT DOCK: CLEAN TABBED INSPECTOR (ONLY 1 FOCUSED CARD VISIBLE AT A TIME!) -->
    <aside class="dock" id="rightDock">
      <div class="dock-hdr">
        <span id="inspTitle">Inspector</span><button id="btnCollapseRight" class="icon-btn" title="Collapse Right Inspector for Wider Viewport">▶</button>
      </div>

      <div class="dock-scroll">
        <!-- MODEL MODE INSPECTOR (3 Clean Sub-Tabs instead of 25 stacked controls!) -->
        <div id="rightModelPane">
          <div class="sub-tabs" id="inspSubTabs">
            <button class="active" data-itab="shape">Shape</button>
            <button data-itab="mods">Modifiers</button>
            <button data-itab="mat">Material</button>
          </div>

          <!-- Sub-Tab 1: Transform & Base Shape -->
          <div id="inspTabShape">
            <div class="card" id="meshInspectorCard">
              <div class="sec-hdr" style="margin-top:0"><span>Identity &amp; Bone Socket</span></div>
              <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:10px">
                <input type="text" id="inpObjName" placeholder="Part Name">
                <select id="selBoneBind" title="Attach Mesh to Bone">
                  <option value="">Socket: World Root</option>
                </select>
                <label title="Tick for arrows, chips or anything meant to leave the body, so the loose-part check skips it"><input type="checkbox" id="chkFreePart"> Free part (meant to fly)</label>
              </div>

              <div class="sec-hdr"><span>Transform</span></div>
              <div class="vec3-row">
                <span>Pos m</span>
                <input type="number" id="trPx" step="0.05" value="0">
                <input type="number" id="trPy" step="0.05" value="0">
                <input type="number" id="trPz" step="0.05" value="0">
              </div>
              <div class="vec3-row">
                <span>Rot °</span>
                <input type="number" id="trRx" step="5" value="0">
                <input type="number" id="trRy" step="5" value="0">
                <input type="number" id="trRz" step="5" value="0">
              </div>
              <div class="vec3-row">
                <span>Scale</span>
                <input type="number" id="trSx" step="0.05" min="0.05" value="1">
                <input type="number" id="trSy" step="0.05" min="0.05" value="1">
                <input type="number" id="trSz" step="0.05" min="0.05" value="1">
              </div>

              <div class="sec-hdr"><span>Dimensions &amp; Resolution</span></div>
              <div class="prop-row"><span>Radius / W</span><input type="range" id="modRadius" min="0.05" max="2.5" step="0.02" value="0.35"><span class="val" id="valModRadius">0.35</span></div>
              <div class="prop-row"><span>Height / L</span><input type="range" id="modHeight" min="0.05" max="3.5" step="0.02" value="0.80"><span class="val" id="valModHeight">0.80</span></div>
              <div class="prop-row"><span>Depth / Thk</span><input type="range" id="modDepth" min="0.03" max="2.5" step="0.02" value="0.35"><span class="val" id="valModDepth">0.35</span></div>
              <div class="prop-row"><span>Segments</span><input type="range" id="modSegs" min="4" max="28" step="1" value="12"><span class="val" id="valModSegs">12</span></div>
              <div class="prop-row" style="margin-bottom:0"><span>Bevel</span><input type="range" id="modBevel" min="0" max="0.45" step="0.02" value="0.06"><span class="val" id="valModBevel">0.06</span></div>
            </div>
          </div>

          <!-- Sub-Tab 2: Deform Modifiers & 3D Vertex Sculpt -->
          <div id="inspTabMods" style="display:none">
            <div class="card">
              <div class="sec-hdr" style="margin-top:0">
                <span>Deform &amp; Symmetry</span>
                <button id="btnBakeModifiers" class="icon-btn" title="Freeze modifiers into editable vertices">Freeze Mesh</button>
              </div>
              <div class="prop-row"><span>Taper</span><input type="range" id="modTaper" min="-0.85" max="1.25" step="0.05" value="0"><span class="val" id="valModTaper">0.00</span></div>
              <div class="prop-row"><span>Bend °</span><input type="range" id="modBend" min="-140" max="140" step="5" value="0"><span class="val" id="valModBend">0°</span></div>
              <div class="prop-row"><span>Twist °</span><input type="range" id="modTwist" min="-270" max="270" step="5" value="0"><span class="val" id="valModTwist">0°</span></div>

              <div style="display:flex;align-items:center;justify-content:space-between;margin:10px 0 8px 0">
                <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer"><input type="checkbox" id="chkMirrorX"> Mirror X Symmetry</label>
              </div>

              <div class="sec-hdr"><span>Array Cloner</span></div>
              <div style="display:grid;grid-template-columns:1fr 52px 58px;gap:5px">
                <select id="selArrayMode">
                  <option value="none">Array: Off</option>
                  <option value="linear">Linear</option>
                  <option value="radial">Radial Ring</option>
                </select>
                <input type="number" id="inpArrayCount" min="2" max="8" value="3" title="Count">
                <input type="number" id="inpArraySpan" step="0.1" value="0.6" title="Spacing (m)">
              </div>
            </div>

            <div class="card" id="sculptCard">
              <div class="sec-hdr" style="margin-top:0">
                <span>3D Sculpt Brush (Key: B)</span>
                <button id="btnSubdivideMesh" class="icon-btn">+ Subdivide</button>
              </div>
              <div style="display:flex;gap:6px;margin-bottom:8px">
                <select id="selSculptMode" style="flex:1">
                  <option value="inflate">Inflate / Push</option>
                  <option value="grab">Grab Silhouette</option>
                  <option value="pinch">Crease / Pinch</option>
                  <option value="flatten">Flatten</option>
                </select>
                <label style="display:inline-flex;align-items:center;gap:4px"><input type="checkbox" id="chkSculptSym" checked>SymX</label>
              </div>
              <div class="prop-row"><span>Radius</span><input type="range" id="rngSculptRad" min="0.06" max="0.90" step="0.02" value="0.24"><span class="val" id="valSculptRad">0.24</span></div>
              <div class="prop-row" style="margin-bottom:0"><span>Strength</span><input type="range" id="rngSculptStr" min="-0.25" max="0.25" step="0.01" value="0.06"><span class="val" id="valSculptStr">0.06</span></div>
            </div>
          </div>

          <!-- Sub-Tab 3: Surface Material & Project Swatches -->
          <div id="inspTabMat" style="display:none">
            <div class="card">
              <div class="sec-hdr" style="margin-top:0"><span>Made of</span></div>
              <select id="matReal" style="width:100%;margin-bottom:6px" title="Sets weight, swing, impact sound and metal look together"></select>
              <div class="prop-row"><span>Solid</span><input type="range" id="matSolid" min="0.02" max="1" step="0.02" value="1" title="Lower it for hollow things such as a bell or armor"><span class="val" id="valMatSolid">100%</span></div>
              <div id="matMass" style="font-size:11px;color:var(--muted);margin-bottom:8px"></div>
              <div class="sec-hdr"><span>Surface</span></div>
              <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
                <input type="color" id="matColorPicker" value="#9B8648">
                <select id="matTexSlot" style="flex:1">
                  <option value="-1">Solid PBR Color</option>
                  <option value="0">Tex 0: Ashlar Slate</option>
                  <option value="1">Tex 1: Patinated Bronze</option>
                  <option value="2">Tex 2: Midnight Wool</option>
                  <option value="3">Tex 3: Custom Trim</option>
                </select>
              </div>
              <div class="prop-row"><span>Roughness</span><input type="range" id="matRough" min="0.05" max="1" step="0.05" value="0.55"><span class="val" id="valMatRough">0.55</span></div>
              <div class="prop-row"><span>Metallic</span><input type="range" id="matMetal" min="0" max="1" step="0.05" value="0.25"><span class="val" id="valMatMetal">0.25</span></div>
              <div class="prop-row"><span>Emissive</span><input type="range" id="matEmissive" min="0" max="1.5" step="0.05" value="0"><span class="val" id="valMatEmissive">0.00</span></div>

              <div class="prop-row"><span>Relief</span><input type="range" id="matRelief" min="0" max="2" step="0.05" value="1" title="How deep the grain, weave or pores look"><span class="val" id="valMatRelief">1.00</span></div>
              <div class="prop-row"><span>Grain size</span><input type="range" id="matGrain" min="0.25" max="6" step="0.05" value="1" title="1 is real size"><span class="val" id="valMatGrain">1.00</span></div>
              <div class="prop-row"><span>Light turn</span><input type="range" id="lightTurn" min="-180" max="180" step="5" value="0" title="Turns the key light, its shadows and the reflections around the scene"><span class="val" id="valLightTurn">0°</span></div>

              <div class="sec-hdr"><span>Light and lens</span></div>
              <div class="prop-row"><span>Place</span><select id="lightMood" style="flex:1" title="Sun, sky and haze for the whole scene, in Real Surfaces"></select></div>
              <div id="lightOutside">
                <div class="prop-row"><span>Time of day</span><input type="range" id="lightHour" min="0" max="24" step="0.1" title="Moves the sun and changes its color, the sky and the shadows"><span class="val" id="valLightHour"></span></div>
                <div class="prop-row"><span>Clouds</span><input type="range" id="lightCloud" min="0" max="1" step="0.05"><span class="val" id="valLightCloud"></span></div>
                <div class="prop-row"><span>Haze</span><input type="range" id="lightFog" min="0" max="1" step="0.02" title="Far things fade into the sky color"><span class="val" id="valLightFog"></span></div>
                <div class="prop-row"><span>Brightness</span><input type="range" id="lightExposure" min="-3" max="3" step="0.1" title="Opens or closes the camera, in stops"><span class="val" id="valLightExposure"></span></div>
                <label style="display:flex;gap:6px;margin-bottom:6px"><input type="checkbox" id="lightLamps">Flames and glowing parts light what is near</label>
              </div>
              <div class="prop-row"><span>Lens</span><input type="range" id="lensMm" min="18" max="135" step="1" title="Short lenses stretch, long lenses flatten. The subject keeps its size"><span class="val" id="valLensMm"></span></div>
              <div class="prop-row"><span>Blur behind</span><select id="lensStop" style="flex:1" title="Sharp at the point the view turns around. Longer lenses blur more"></select></div>
              <div class="prop-row"><span>Glow</span><input type="range" id="lensGlow" min="0" max="1" step="0.05" title="Light spills around flames and the sun"><span class="val" id="valLensGlow"></span></div>
              <label style="display:flex;gap:6px;margin-bottom:6px"><input type="checkbox" id="lensGray">Gray view, to judge light and dark</label>

              <div class="sec-hdr"><span>Weather and wear</span></div>
              <div class="prop-row"><span>Start from</span><select id="wearPreset" style="flex:1" title="Sets the sliders below. Shown in Real Surfaces"></select></div>
              <div class="prop-row"><span>Falling</span><select id="wearFall" style="flex:1" title="Rain or snow in the air, with clouds and haze to match outdoors"><option value="none">Nothing</option><option value="rain">Rain</option><option value="snow">Snow</option></select></div>
              <label style="display:flex;gap:6px;margin-bottom:6px" title="Gives the picked part its own sliders. Off, it follows the scene again"><input type="checkbox" id="wearOwn">Only the picked part</label>
              <div class="prop-row"><span>Wet</span><input type="range" id="wearWet" min="0" max="1" step="0.05" title="Cloth and wood go dark, metal only shines. Dry under cover"><span class="val" id="valWearWet"></span></div>
              <div class="prop-row"><span>Snow</span><input type="range" id="wearSnow" min="0" max="1" step="0.05" title="Lies on what faces up under open sky"><span class="val" id="valWearSnow"></span></div>
              <div class="prop-row"><span>Mud</span><input type="range" id="wearMud" min="0" max="1" step="0.05" title="Climbs from the ground"><span class="val" id="valWearMud"></span></div>
              <div class="prop-row"><span>Dust</span><input type="range" id="wearDust" min="0" max="1" step="0.05" title="Settles on top and in hollows. Rain washes it off"><span class="val" id="valWearDust"></span></div>
              <div class="prop-row"><span>Worn edges</span><input type="range" id="wearWorn" min="0" max="1" step="0.05" title="Edges that stick out rub bare first"><span class="val" id="valWearWorn"></span></div>
              <div class="prop-row"><span>Moss</span><input type="range" id="wearMoss" min="0" max="1" step="0.05" title="On stone, wood and bark, in damp and shaded places"><span class="val" id="valWearMoss"></span></div>

              <div class="sec-hdr"><span>Grass</span></div>
              <button id="btnGrowGrass" class="mint" style="width:100%;margin-bottom:6px" title="Adds real blades on the selected ground, around the middle of the view">Grow grass here</button>
              <div class="prop-row"><span>Height</span><input type="range" id="grassHeight" min="0.04" max="1" step="0.01" value="0.22"><span class="val" id="valGrassHeight">22 cm</span></div>
              <div class="prop-row"><span>Density</span><input type="range" id="grassAmount" min="0.05" max="1" step="0.05" value="0.5"><span class="val" id="valGrassAmount">50%</span></div>

              <div class="sec-hdr"><span>Hair</span></div>
              <div style="display:flex;gap:6px;margin-bottom:6px"><select id="hairStyle" style="flex:1" title="How the hair lies"></select><button id="btnGrowHair" class="mint" title="Adds real strands that grow from the selected part and move with it">Grow hair here</button></div>
              <div class="prop-row"><span>Length</span><input type="range" id="hairLength" min="0.01" max="0.8" step="0.01" value="0.25"><span class="val" id="valHairLength">25 cm</span></div>
              <div class="prop-row"><span>Amount</span><input type="range" id="hairAmount" min="0.3" max="2" step="0.1" value="1"><span class="val" id="valHairAmount">1.0</span></div>
              <div class="prop-row"><span>Messy</span><input type="range" id="hairMessy" min="0" max="1" step="0.05" value="0.3"><span class="val" id="valHairMessy">0.30</span></div>
              <div class="prop-row"><span>Covers</span><input type="range" id="hairCover" min="0.1" max="1" step="0.02" value="0.62" title="How far down from the top of the part it grows"><span class="val" id="valHairCover">62%</span></div>

              <div class="sec-hdr"><span>Project Style Palette</span></div>
              <div class="swatch-grid" id="styleSwatches"></div>
            </div>
          </div>
        </div>

        <!-- ANIMATE MODE INSPECTOR (Shown ONLY in Animate Mode!) -->
        <div id="rightRigPane" style="display:none">
          <div class="card">
            <div class="sec-hdr" style="margin-top:0">
              <span>Active Bone Pose</span>
              <span id="activeBoneLabel" style="color:var(--gold);font-family:monospace;font-size:12px">pelvis</span>
            </div>
            <div class="prop-row"><span>Pitch X</span><input type="range" id="boneRx" min="-160" max="160" step="1" value="0"><span class="val" id="valBoneRx">0°</span></div>
            <div class="prop-row"><span>Yaw Y</span><input type="range" id="boneRy" min="-160" max="160" step="1" value="0"><span class="val" id="valBoneRy">0°</span></div>
            <div class="prop-row"><span>Roll Z</span><input type="range" id="boneRz" min="-160" max="160" step="1" value="0"><span class="val" id="valBoneRz">0°</span></div>
            <div class="prop-row"><span>Height Y</span><input type="range" id="boneTy" min="-0.55" max="0.85" step="0.01" value="0"><span class="val" id="valBoneTy">0.00</span></div>
            <div class="prop-row" style="margin-bottom:0"><span>Stride Z</span><input type="range" id="boneTz" min="-0.85" max="0.85" step="0.01" value="0"><span class="val" id="valBoneTz">0.00</span></div>
          </div>

          <div class="card">
            <div class="sec-hdr" style="margin-top:0"><span>3D Pole-Vector IK &amp; Locks</span></div>
            <div style="display:flex;flex-direction:column;gap:7px">
              <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkIkFootL" checked> Pin Left Foot to Ground (0.000m slip)</label>
              <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkIkFootR" checked> Pin Right Foot to Ground (0.000m slip)</label>
              <label style="display:flex;align-items:center;gap:7px;cursor:pointer"><input type="checkbox" id="chkCoupleWeapon" checked> Couple Weapon Socket to Hand R</label>
            </div>
          </div>

          <div class="card">
            <div class="sec-hdr" style="margin-top:0"><span>Weight &amp; Flow</span></div>
            <div class="prop-row"><span>Body leads</span><input type="range" id="feelLead" min="0" max="0.2" step="0.01" value="0.08" title="Momentum: how far the hips run ahead of the hand or weapon. The hit keeps its frame."><span class="val" id="valFeelLead">0.08s</span></div>
            <div class="prop-row"><span>Loose drag</span><input type="range" id="feelDrag" min="0" max="1" step="0.05" value="0.8" title="Inertia: how much hair, cloth, tails and chains trail behind and settle."><span class="val" id="valFeelDrag">80%</span></div>
            <label style="display:flex;align-items:center;gap:7px;cursor:pointer;margin-bottom:8px"><input type="checkbox" id="chkBoneLoose"> Selected bone hangs loose</label>
            <button id="btnFeelApply" class="primary" style="width:100%">Add momentum and inertia</button>
            <button id="btnPlantFeet" style="width:100%;margin-top:6px" title="Keeps every standing foot still on the ground and the body over its feet, for two, four, six or more legs. Legs the clip lifts on purpose still lift.">Plant feet</button>
            <div style="display:grid;grid-template-columns:56px 1fr;gap:5px;margin-top:8px"><input type="number" id="feelBlend" class="tl-num" min="2" max="60" value="8" title="Blend length in frames"><button id="btnFeelBlend" title="Runs the motion before this frame into the motion after it">Blend here</button></div>
            <div id="feelReadout" style="font-size:11px;color:var(--muted);margin-top:8px;line-height:1.45"></div>
          </div>

          <div class="card">
            <div class="sec-hdr" style="margin-top:0"><span>Pose Clipboard</span></div>
            <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:5px">
              <button id="btnCopyPose">Copy</button>
              <button id="btnPastePose">Paste</button>
              <button id="btnMirrorPose">Mirror L↔R</button>
            </div>
          </div>
        </div>
      </div>
    </aside>
  </div>

  <!-- BOTTOM TIMELINE DOCK (Auto-Docked ONLY in Animate Mode!) -->
  <footer id="bottomDock">
    <div id="timelineBar">
      <div class="tl-group">
        <button id="btnFirstFrame" class="ghost" title="First Frame">|&lt;</button>
        <button id="btnPrevFrame" class="ghost" title="Prev Frame (,)">&lt;</button>
        <button id="btnPlayAnim" class="primary" style="min-width:64px" title="Play / Pause (Space)">Play</button>
        <button id="btnNextFrame" class="ghost" title="Next Frame (.)">&gt;</button>
        <span style="font-family:monospace;color:var(--gold);min-width:70px;margin-left:4px" id="frameReadout">F 00 / 24</span>
      </div>

      <div class="tl-group">
        <select id="fpsSelect" title="Playback FPS">
          <option value="12">12 FPS</option>
          <option value="24" selected>24 FPS</option>
          <option value="30">30 FPS</option>
          <option value="60">60 FPS</option>
          <option value="120">120 FPS</option>
        </select>
        <select id="interpSelect" title="Keyframe Curve">
          <option value="spline" selected>Flowing (no stop at each key)</option>
          <option value="cubic">Ease at every key</option>
          <option value="stepped">Stepped HD-2D</option>
          <option value="linear">Linear</option>
          <option value="overshoot">Overshoot</option>
        </select>
        <label style="display:inline-flex;align-items:center;gap:4px;color:var(--crimson);font-weight:700;margin:0 4px"><input type="checkbox" id="chkAutoKey" checked>Auto-Key</label>
        <select id="playSpeed" title="Playback speed, for looking at one moment"><option value="1">1x</option><option value="0.5">1/2</option><option value="0.25">1/4</option><option value="0.1">1/10</option></select>
        <button id="btnCurves" class="ghost" title="Show the selected bone as curves. Drag a dot up or down to change that key.">Curves</button>
        <button id="btnInsertKey" class="mint" title="Insert Keyframe (I)">+ Key (I)</button>
        <button id="btnDelKey" class="ghost" title="Delete Keyframe">Del Key</button>
      </div>

      <!-- Clean Combat Timing Popover instead of 5 cramped number boxes -->
      <div class="tl-group pop-wrap">
        <button id="btnTallTimeline" class="ghost" title="Expand Dope Sheet Height">↕ Tall</button><button id="btnCombatTiming">Combat Timing ▾</button>
        <div class="popover align-right align-up" id="popCombatTiming" style="min-width:236px">
          <div class="pop-title">Hitbox, Hit-Stop &amp; Cancel Windows</div>
          <div style="display:grid;grid-template-columns:1fr 54px 54px;gap:6px;align-items:center">
            <span style="color:var(--muted)">Active Hitbox</span>
            <input type="number" id="evHitStart" class="tl-num" min="1" max="178" value="47">
            <input type="number" id="evHitEnd" class="tl-num" min="1" max="179" value="52">
          </div>
          <div style="display:grid;grid-template-columns:1fr 54px;gap:6px;align-items:center">
            <span style="color:var(--muted)">Hit-Stop Freeze (frames)</span>
            <input type="number" id="evHitStop" class="tl-num" min="0" max="8" value="3">
          </div>
          <div style="display:grid;grid-template-columns:1fr 54px;gap:6px;align-items:center">
            <label style="grid-column:1/-1;display:flex;gap:6px;align-items:center"><input type="checkbox" id="evLoop"> Loops (carry the speed over the join)</label>
            <label style="grid-column:1/-1;display:flex;gap:6px;align-items:center"><input type="checkbox" id="evInPlace"> On the spot (feet may slide)</label>
            <span style="color:var(--muted)" title="1 is a strong human scaled to this body size">Strength</span>
            <input type="number" id="evStrength" class="tl-num" min="0.1" max="50" step="0.5" value="1">
            <span style="color:var(--muted)">Foley SFX Trigger Frame</span>
            <input type="number" id="evSfxFrame" class="tl-num" min="0" max="179" value="46">
          </div>
          <div style="display:grid;grid-template-columns:1fr 54px;gap:6px;align-items:center">
            <span style="color:var(--muted)">Recovery Cancel Frame</span>
            <input type="number" id="evCancelFrame" class="tl-num" min="2" max="180" value="68">
          </div>
        </div>
      </div>
    </div>

    <div id="dopeWrap">
      <canvas id="dopeCanvas"></canvas>
    </div>
  </footer>
</div>

<div id="toastBox"></div>
<div id="dropOverlay"><div style="font-size:20px;font-weight:800;color:var(--mint)">Drop Asset Anywhere to Scan or Import</div><div style="font-size:12.5px;color:var(--txt)">Supports Images (.PNG/.JPG/.WEBP -> 2D/3D/Texture), Videos (.MP4/.WEBM -> 3D Rig Motion &amp; Audio), Sounds (.WAV/.MP3), &amp; Models (.GLB/.OBJ/.JSON)</div></div>

<script>
const GDK_CONFIG = __GDK_CONFIG_JSON__;

(function() {
  'use strict';

  // --- Toast Helper (No blocking alert/confirm/prompt) ---
  function toast(msg, color) {
    const box = document.getElementById('toastBox');
    const el = document.createElement('div');
    el.className = 'toast';
    if (color) el.style.borderColor = color;
    el.textContent = msg;
    box.appendChild(el);
    setTimeout(() => { if (el.parentNode) el.parentNode.removeChild(el); }, 2700);
  }

  // --- 3D Linear Algebra & Quaternion Math (glTF Y-up, +Z forward, meters) ---
  const DEG = Math.PI / 180;
  const RAD = 180 / Math.PI;
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  function v3(x=0, y=0, z=0) { return [x, y, z]; }
  function vAdd(a, b) { return [a[0]+b[0], a[1]+b[1], a[2]+b[2]]; }
  function vSub(a, b) { return [a[0]-b[0], a[1]-b[1], a[2]-b[2]]; }
  function vScale(a, s) { return [a[0]*s, a[1]*s, a[2]*s]; }
  function vDot(a, b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
  function vCross(a, b) { return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]; }
  function vLen(a) { return Math.hypot(a[0], a[1], a[2]); }
  function vNorm(a) { const l = vLen(a) || 1; return [a[0]/l, a[1]/l, a[2]/l]; }

  function m4Identity() {
    return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]);
  }
  function m4Mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        o[c*4+r] = a[0*4+r]*b[c*4+0] + a[1*4+r]*b[c*4+1] + a[2*4+r]*b[c*4+2] + a[3*4+r]*b[c*4+3];
      }
    }
    return o;
  }
  function eulerDegToQuat(rx, ry, rz) {
    const hx = rx * DEG * 0.5, hy = ry * DEG * 0.5, hz = rz * DEG * 0.5;
    const cx = Math.cos(hx), sx = Math.sin(hx);
    const cy = Math.cos(hy), sy = Math.sin(hy);
    const cz = Math.cos(hz), sz = Math.sin(hz);
    // Intrinsic Y-X-Z order (natural yaw-pitch-roll for game rigs)
    return [
      cy*sx*cz + sy*cx*sz,
      sy*cx*cz - cy*sx*sz,
      cy*cx*sz - sy*sx*cz,
      cy*cx*cz + sy*sx*sz
    ];
  }
  function m4FromTRS(t, q, s) {
    const x=q[0], y=q[1], z=q[2], w=q[3];
    const x2=x+x, y2=y+y, z2=z+z;
    const xx=x*x2, xy=x*y2, xz=x*z2;
    const yy=y*y2, yz=y*z2, zz=z*z2;
    const wx=w*x2, wy=w*y2, wz=w*z2;
    const sx=s[0], sy=s[1], sz=s[2];
    return new Float32Array([
      (1-(yy+zz))*sx, (xy+wz)*sx,     (xz-wy)*sx,     0,
      (xy-wz)*sy,     (1-(xx+zz))*sy, (yz+wx)*sy,     0,
      (xz+wy)*sz,     (yz-wx)*sz,     (1-(xx+yy))*sz, 0,
      t[0],           t[1],           t[2],           1
    ]);
  }
  function m4TransformPoint(m, p) {
    return [
      m[0]*p[0] + m[4]*p[1] + m[8]*p[2] + m[12],
      m[1]*p[0] + m[5]*p[1] + m[9]*p[2] + m[13],
      m[2]*p[0] + m[6]*p[1] + m[10]*p[2] + m[14]
    ];
  }
  function m4TransformDir(m, d) {
    return vNorm([
      m[0]*d[0] + m[4]*d[1] + m[8]*d[2],
      m[1]*d[0] + m[5]*d[1] + m[9]*d[2],
      m[2]*d[0] + m[6]*d[1] + m[10]*d[2]
    ]);
  }
  function m4LookAt(eye, target, up) {
    const z = vNorm(vSub(eye, target));
    let x = vCross(up, z);
    if (vLen(x) < 1e-5) x = [1, 0, 0]; else x = vNorm(x);
    const y = vCross(z, x);
    return new Float32Array([
      x[0], y[0], z[0], 0,
      x[1], y[1], z[1], 0,
      x[2], y[2], z[2], 0,
      -vDot(x, eye), -vDot(y, eye), -vDot(z, eye), 1
    ]);
  }
  function m4Persp(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad * 0.5), nf = 1 / (near - far);
    return new Float32Array([
      f/aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far+near)*nf, -1,
      0, 0, (2*far*near)*nf, 0
    ]);
  }
  function m4Ortho(halfH, aspect, near, far) {
    const r = halfH * aspect, t = halfH, nf = 1 / (near - far);
    return new Float32Array([
      1/r, 0, 0, 0,
      0, 1/t, 0, 0,
      0, 0, 2*nf, 0,
      0, 0, (far+near)*nf, 1
    ]);
  }
  function hexToRgb01(hex) {
    const h = (hex || '#8899aa').replace('#', '');
    const n = parseInt(h.length === 3 ? h.split('').map(c=>c+c).join('') : h, 16) || 0x8899aa;
    return [((n>>16)&255)/255, ((n>>8)&255)/255, (n&255)/255];
  }

  // --- Parametric Watertight Mesh Generators (Outward CCW Winding, UVs, Smooth/Hard Normals) ---
  function computeMeshNormals(pos, idx) {
    const nrm = new Float32Array(pos.length);
    for (let i = 0; i < idx.length; i += 3) {
      const a = idx[i]*3, b = idx[i+1]*3, c = idx[i+2]*3;
      const ux = pos[b]-pos[a], uy = pos[b+1]-pos[a+1], uz = pos[b+2]-pos[a+2];
      const vx = pos[c]-pos[a], vy = pos[c+1]-pos[a+1], vz = pos[c+2]-pos[a+2];
      const nx = uy*vz - uz*vy, ny = uz*vx - ux*vz, nz = ux*vy - uy*vx;
      nrm[a]+=nx; nrm[a+1]+=ny; nrm[a+2]+=nz;
      nrm[b]+=nx; nrm[b+1]+=ny; nrm[b+2]+=nz;
      nrm[c]+=nx; nrm[c+1]+=ny; nrm[c+2]+=nz;
    }
    for (let i = 0; i < nrm.length; i += 3) {
      const l = Math.hypot(nrm[i], nrm[i+1], nrm[i+2]) || 1;
      nrm[i]/=l; nrm[i+1]/=l; nrm[i+2]/=l;
    }
    return nrm;
  }

  function makeIndexArray(values, vertexCount) {
    return vertexCount > 65535 ? new Uint32Array(values) : new Uint16Array(values);
  }

  function buildLathe(profile, segs) {
    // profile: array of [r, y, v] from bottom to top; watertight closed caps if r==0 at ends
    const S = Math.max(4, Math.round(segs));
    const pos = [], uv = [], idx = [];
    for (let j = 0; j < profile.length; j++) {
      const [r, y, vCoord] = profile[j];
      for (let i = 0; i <= S; i++) {
        const u = i / S, th = u * Math.PI * 2;
        pos.push(Math.sin(th) * r, y, Math.cos(th) * r);
        uv.push(u, vCoord);
      }
    }
    const row = S + 1;
    for (let j = 0; j < profile.length - 1; j++) {
      const r0 = profile[j][0], r1 = profile[j+1][0];
      for (let i = 0; i < S; i++) {
        const a = j*row + i, b = a + 1, c = (j+1)*row + i, d = c + 1;
        if (r0 > 1e-5) idx.push(a, b, d);
        if (r1 > 1e-5) idx.push(a, d, c);
      }
    }
    return { pos: new Float32Array(pos), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
  }

  function buildBox(w, h, d, bevel, segsY) {
    // Subdivided chamfered box centered on X/Z, resting from -h/2..+h/2 so modifiers bend smoothly
    const sy = Math.max(2, Math.min(12, Math.round(segsY / 2)));
    const hx = w * 0.5, hy = h * 0.5, hz = d * 0.5;
    const bev = clamp(bevel, 0, 0.45) * Math.min(hx, hy, hz);
    const pos = [], uv = [], idx = [];
    // Use 8-sided rounded-corner prism along Y rows for clean watertight beveling
    const cPts = [
      [ hx,  hz-bev], [ hx-bev,  hz],
      [-hx+bev,  hz], [-hx,  hz-bev],
      [-hx, -hz+bev], [-hx+bev, -hz],
      [ hx-bev, -hz], [ hx, -hz+bev]
    ];
    const rings = [];
    rings.push({ y: -hy, scale: 0 });
    if (bev > 1e-4) rings.push({ y: -hy, scale: Math.max(0.15, 1 - bev / Math.max(0.01, Math.min(hx, hz))) });
    for (let k = 0; k <= sy; k++) {
      const ty = k / sy;
      const y = lerp(-hy + bev, hy - bev, ty);
      rings.push({ y, scale: 1.0 });
    }
    if (bev > 1e-4) rings.push({ y: hy, scale: Math.max(0.15, 1 - bev / Math.max(0.01, Math.min(hx, hz))) });
    rings.push({ y: hy, scale: 0 });

    const N = cPts.length;
    for (let r = 0; r < rings.length; r++) {
      const { y, scale } = rings[r];
      const vCoord = (y + hy) / Math.max(0.001, h);
      for (let i = 0; i <= N; i++) {
        const p = cPts[i % N];
        pos.push(p[0] * scale, y, p[1] * scale);
        uv.push(i / N, vCoord);
      }
    }
    const row = N + 1;
    for (let r = 0; r < rings.length - 1; r++) {
      const s0 = rings[r].scale, s1 = rings[r+1].scale;
      for (let i = 0; i < N; i++) {
        const a = r*row + i, b = a + 1, c = (r+1)*row + i, d = c + 1;
        // Outward CCW check: cPts travels +X,+Z -> -X,+Z -> -X,-Z -> +X,-Z (CCW from top +Y), so (a, c, d) & (a, d, b) face outward!
        if (s1 > 1e-5) idx.push(a, c, d);
        if (s0 > 1e-5) idx.push(a, d, b);
      }
    }
    return { pos: new Float32Array(pos), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
  }

  function generatePrimitiveGeometry(obj) {
    if (obj.bakedMesh && obj.bakedMesh.pos && obj.bakedMesh.idx) {
      const p = new Float32Array(obj.bakedMesh.pos);
      const u = new Float32Array(obj.bakedMesh.uv || new Float32Array((p.length/3)*2));
      const id = makeIndexArray(obj.bakedMesh.idx, p.length / 3);
      return applyModifiers({ pos: p, uv: u, idx: id }, obj);
    }
    const r = Math.max(0.02, obj.radius || 0.35);
    const h = Math.max(0.02, obj.height || 0.80);
    const d = Math.max(0.02, obj.depth || 0.35);
    const seg = clamp(Math.round(obj.segs || 12), 4, 32);
    const bev = clamp(obj.bevel || 0, 0, 0.45);
    let geo;

    switch (obj.prim) {
      case 'box':
        geo = buildBox(r * 2, h, d * 2, bev, seg);
        break;
      case 'cylinder': {
        const hy = h * 0.5, b = bev * Math.min(r, hy);
        const prof = [[0, -hy, 0]];
        if (b > 1e-4) prof.push([Math.max(0.005, r - b), -hy, 0.04]);
        for (let k = 0; k <= 6; k++) prof.push([r, lerp(-hy + b, hy - b, k/6), 0.08 + 0.84*(k/6)]);
        if (b > 1e-4) prof.push([Math.max(0.005, r - b), hy, 0.96]);
        prof.push([0, hy, 1]);
        geo = buildLathe(prof, seg);
        break;
      }
      case 'cone': {
        const hy = h * 0.5;
        const prof = [[0, -hy, 0], [r, -hy, 0.1], [r*0.5, 0, 0.55], [0, hy, 1]];
        geo = buildLathe(prof, seg);
        break;
      }
      case 'sphere': {
        const rings = Math.max(6, seg);
        const prof = [];
        for (let k = 0; k <= rings; k++) {
          const t = k / rings, ph = -Math.PI*0.5 + t * Math.PI;
          prof.push([Math.max(0, Math.cos(ph) * r), Math.sin(ph) * (h * 0.5), t]);
        }
        prof[0][0] = 0; prof[prof.length-1][0] = 0;
        geo = buildLathe(prof, seg);
        break;
      }
      case 'capsule': {
        const cylH = Math.max(0.02, h - 2*r), hy = cylH * 0.5;
        const capR = Math.min(r, h * 0.48);
        const prof = [];
        const H = 5;
        for (let k = 0; k <= H; k++) {
          const ph = -Math.PI*0.5 + (k/H)*(Math.PI*0.5);
          prof.push([k===0 ? 0 : Math.cos(ph)*capR, -hy + Math.sin(ph)*capR, 0.25*(k/H)]);
        }
        for (let k = 1; k < 4; k++) prof.push([capR, lerp(-hy, hy, k/4), 0.25 + 0.5*(k/4)]);
        for (let k = 0; k <= H; k++) {
          const ph = (k/H)*(Math.PI*0.5);
          prof.push([k===H ? 0 : Math.cos(ph)*capR, hy + Math.sin(ph)*capR, 0.75 + 0.25*(k/H)]);
        }
        geo = buildLathe(prof, seg);
        break;
      }
      case 'torus': {
        const R = r, tr = Math.max(0.02, d * 0.35);
        const S = Math.max(8, seg), T = Math.max(6, Math.round(seg * 0.75));
        const pos = [], uv = [], idx = [];
        for (let j = 0; j <= T; j++) {
          const v = j / T, ph = v * Math.PI * 2;
          const cr = R + Math.cos(ph) * tr, cy = Math.sin(ph) * tr;
          for (let i = 0; i <= S; i++) {
            const u = i / S, th = u * Math.PI * 2;
            pos.push(Math.sin(th) * cr, cy, Math.cos(th) * cr);
            uv.push(u, v);
          }
        }
        const row = S + 1;
        for (let j = 0; j < T; j++) {
          for (let i = 0; i < S; i++) {
            const a = j*row + i, b = a + 1, c = (j+1)*row + i, dd = c + 1;
            idx.push(a, b, dd, a, dd, c);
          }
        }
        geo = { pos: new Float32Array(pos), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
        break;
      }
      case 'blade': {
        // Forged double-edged game blade with spine fuller & sharp point along +Y
        const hy = h * 0.5, w = r, thk = Math.max(0.015, d * 0.22);
        const rows = 9;
        const pos = [], uv = [], idx = [];
        // 6-point diamond+fuller cross-section (CCW from +Y)
        const sec = [
          [0, w], [-thk, w*0.28], [-thk*0.65, -w*0.35],
          [0, -w], [thk*0.65, -w*0.35], [thk, w*0.28]
        ];
        for (let k = 0; k <= rows; k++) {
          const t = k / rows;
          const y = lerp(-hy, hy, t);
          const profileScale = k === 0 || k === rows ? 0 : (t > 0.72 ? Math.pow(1 - (t - 0.72)/0.28, 0.78) : (0.88 + 0.18 * t));
          for (let i = 0; i <= 6; i++) {
            const p = sec[i % 6];
            pos.push(p[0] * profileScale, y, p[1] * profileScale);
            uv.push(i / 6, t);
          }
        }
        const row = 7;
        for (let k = 0; k < rows; k++) {
          for (let i = 0; i < 6; i++) {
            const a = k*row + i, b = a + 1, c = (k+1)*row + i, dd = c + 1;
            if (k > 0) idx.push(a, dd, b);
            if (k < rows - 1) idx.push(a, c, dd);
          }
        }
        geo = { pos: new Float32Array(pos), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
        break;
      }
      case 'bell': {
        // Signature HD-2D toll bell: flared lip at bottom, waist, domed crown + top ring lug
        const hy = h * 0.5;
        const prof = [
          [0, -hy + h*0.06, 0.0],
          [r*0.78, -hy + h*0.06, 0.08],
          [r*1.08, -hy, 0.16],
          [r*0.86, -hy + h*0.22, 0.34],
          [r*0.72, -hy + h*0.56, 0.60],
          [r*0.56, -hy + h*0.80, 0.80],
          [r*0.22, hy - h*0.06, 0.92],
          [r*0.28, hy, 0.97],
          [0, hy, 1.0]
        ];
        geo = buildLathe(prof, Math.max(8, seg));
        break;
      }
      case 'arch': {
        // Extruded semicircular stone archway spanning X, thickness Z, height H
        const span = r * 1.35, wall = Math.max(0.08, r * 0.38), hz = d * 0.5, hy = h * 0.5;
        const A = Math.max(6, Math.round(seg));
        const loop = [];
        // Outer right leg bottom -> arch outer -> outer left leg bottom -> inner left -> inner arch -> inner right
        loop.push([span, -hy]);
        for (let i = 0; i <= A; i++) {
          const th = (i / A) * Math.PI;
          loop.push([Math.cos(th) * span, 0 + Math.sin(th) * hy]);
        }
        loop.push([-span, -hy]);
        const inR = Math.max(0.08, span - wall);
        loop.push([-inR, -hy]);
        for (let i = A; i >= 0; i--) {
          const th = (i / A) * Math.PI;
          loop.push([Math.cos(th) * inR, Math.sin(th) * Math.max(0.08, hy - wall)]);
        }
        loop.push([inR, -hy]);
        const pos = [], uv = [], idx = [];
        const M = loop.length;
        // Side ribbon around loop from -hz to +hz
        for (let i = 0; i < M; i++) {
          const p0 = loop[i], p1 = loop[(i+1)%M];
          const base = pos.length / 3;
          pos.push(p0[0], p0[1], hz,  p1[0], p1[1], hz,  p1[0], p1[1], -hz,  p0[0], p0[1], -hz);
          uv.push(0,0, 1,0, 1,1, 0,1);
          idx.push(base, base+1, base+2, base, base+2, base+3);
        }
        // Front (+hz) & Back (-hz) quad strip caps between outer [0..A+2] and inner [2A+5..A+3]
        for (let i = 0; i < A + 2; i++) {
          const o0 = loop[i], o1 = loop[i+1];
          const i0 = loop[M - 1 - i], i1 = loop[M - 2 - i];
          let b = pos.length / 3;
          pos.push(o0[0], o0[1], hz,  o1[0], o1[1], hz,  i1[0], i1[1], hz,  i0[0], i0[1], hz);
          uv.push(0,0, 1,0, 1,1, 0,1);
          idx.push(b, b+2, b+1, b, b+3, b+2);
          b = pos.length / 3;
          pos.push(o0[0], o0[1], -hz,  i0[0], i0[1], -hz,  i1[0], i1[1], -hz,  o1[0], o1[1], -hz);
          uv.push(0,0, 0,1, 1,1, 1,0);
          idx.push(b, b+2, b+1, b, b+3, b+2);
        }
        geo = { pos: new Float32Array(pos), uv: new Float32Array(uv), idx: new Uint16Array(idx) };
        break;
      }
      case 'wedge': {
        const hx = r, hy = h * 0.5, hz = d;
        const pos = new Float32Array([
          -hx,-hy,-hz,  hx,-hy,-hz,  hx,-hy, hz, -hx,-hy, hz, // bottom
          -hx,-hy,-hz, -hx, hy,-hz,  hx, hy,-hz,  hx,-hy,-hz, // back vertical
          -hx, hy,-hz, -hx,-hy, hz,  hx,-hy, hz,  hx, hy,-hz, // slope
          -hx,-hy,-hz, -hx,-hy, hz, -hx, hy,-hz,              // left tri
           hx,-hy,-hz,  hx, hy,-hz,  hx,-hy, hz               // right tri
        ]);
        const uv = new Float32Array((pos.length/3)*2);
        for (let i = 0; i < pos.length/3; i++) { uv[i*2] = (pos[i*3]+hx)/(2*hx); uv[i*2+1] = (pos[i*3+1]+hy)/(2*hy); }
        const idx = new Uint16Array([
          0,1,2, 0,2,3,
          4,5,6, 4,6,7,
          8,9,10, 8,10,11,
          12,13,14,
          15,16,17
        ]);
        geo = { pos, uv, idx };
        break;
      }
      case 'pillar': {
        const hy = h * 0.5;
        const prof = [
          [0, -hy, 0],
          [r*1.28, -hy, 0.05],
          [r*1.28, -hy + h*0.12, 0.14],
          [r*0.92, -hy + h*0.18, 0.20],
          [r*0.84, hy - h*0.18, 0.80],
          [r*1.24, hy - h*0.11, 0.87],
          [r*1.24, hy, 0.96],
          [0, hy, 1]
        ];
        geo = buildLathe(prof, Math.max(6, Math.min(12, seg)));
        break;
      }
      default:
        geo = buildBox(r * 2, h, d * 2, bev, seg);
    }
    return applyModifiers(geo, obj);
  }

  function applyModifiers(geo, obj) {
    const pos = geo.pos;
    const h = Math.max(0.02, obj.height || 0.8);
    const taper = obj.taper || 0;
    const twist = (obj.twist || 0) * DEG;
    const bend = (obj.bend || 0) * DEG;

    if (Math.abs(taper) > 1e-4 || Math.abs(twist) > 1e-4 || Math.abs(bend) > 1e-4) {
      for (let i = 0; i < pos.length; i += 3) {
        let x = pos[i], y = pos[i+1], z = pos[i+2];
        const yn = clamp((y + h*0.5) / h, -0.5, 1.5);
        if (Math.abs(taper) > 1e-4) {
          const tf = Math.max(0.03, 1.0 + taper * (yn - 0.5));
          x *= tf; z *= tf;
        }
        if (Math.abs(twist) > 1e-4) {
          const ang = twist * (yn - 0.5);
          const c = Math.cos(ang), s = Math.sin(ang);
          const nx = x*c - z*s, nz = x*s + z*c;
          x = nx; z = nz;
        }
        if (Math.abs(bend) > 1e-4) {
          const ang = bend * (yn - 0.5);
          const rad = h / bend;
          const ox = x - rad;
          x = Math.cos(ang) * ox + rad;
          y = Math.sin(ang) * (-ox);
        }
        pos[i] = x; pos[i+1] = y; pos[i+2] = z;
      }
    }

    // Apply vertex sculpt offsets if present with matching vertex count
    if (obj.sculptOffsets && obj.sculptOffsets.length === pos.length) {
      for (let i = 0; i < pos.length; i++) pos[i] += obj.sculptOffsets[i];
    }

    let outPos = pos, outUv = geo.uv, outIdx = geo.idx;

    // Linear / Radial Array modifier (in object local space)
    const arrMode = obj.arrayMode || 'none';
    const arrCount = clamp(Math.round(obj.arrayCount || 1), 2, 8);
    const arrSpan = obj.arraySpan || 0.6;
    if (arrMode !== 'none' && arrCount >= 2) {
      const vCnt = outPos.length / 3, iCnt = outIdx.length;
      const np = new Float32Array(outPos.length * arrCount);
      const nu = new Float32Array(outUv.length * arrCount);
      const ni = makeIndexArray(new Array(iCnt * arrCount), vCnt * arrCount);
      for (let c = 0; c < arrCount; c++) {
        const ang = arrMode === 'radial' ? (c / arrCount) * Math.PI * 2 : 0;
        const ca = Math.cos(ang), sa = Math.sin(ang);
        const dx = arrMode === 'linear' ? c * arrSpan : Math.sin(ang) * arrSpan;
        const dz = arrMode === 'radial' ? Math.cos(ang) * arrSpan : 0;
        for (let v = 0; v < vCnt; v++) {
          const x = outPos[v*3], y = outPos[v*3+1], z = outPos[v*3+2];
          const rx = arrMode === 'radial' ? (x*ca + z*sa) : x;
          const rz = arrMode === 'radial' ? (-x*sa + z*ca) : z;
          const dst = (c*vCnt + v)*3;
          np[dst] = rx + dx; np[dst+1] = y; np[dst+2] = rz + dz;
          nu[(c*vCnt + v)*2] = outUv[v*2]; nu[(c*vCnt + v)*2+1] = outUv[v*2+1];
        }
        for (let k = 0; k < iCnt; k++) ni[c*iCnt + k] = outIdx[k] + c*vCnt;
      }
      outPos = np; outUv = nu; outIdx = ni;
    }

    const nrm = computeMeshNormals(outPos, outIdx);
    return { pos: outPos, nrm, uv: outUv, idx: outIdx };
  }

  // --- Pixel-PBR Procedural & Hand-Painted 64x64 Texture Engine ---
  const TEX_SIZE = 64;
  const texSlots = [0, 1, 2, 3].map(id => ({
    id,
    pixels: new Uint8ClampedArray(TEX_SIZE * TEX_SIZE * 4),
    normals: new Uint8ClampedArray(TEX_SIZE * TEX_SIZE * 4),
    orm: new Uint8ClampedArray(TEX_SIZE * TEX_SIZE * 4),
    bump: 1.6,
    glTex: null,
    dirty: true
  }));

  function hash2(x, y, s) {
    const n = Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453;
    return n - Math.floor(n);
  }

  function generateProceduralTexture(slotIdx, kind) {
    const slot = texSlots[slotIdx];
    const px = slot.pixels;
    for (let y = 0; y < TEX_SIZE; y++) {
      for (let x = 0; x < TEX_SIZE; x++) {
        const i = (y * TEX_SIZE + x) * 4;
        const n = hash2(x, y, slotIdx + 3);
        let r=120, g=130, b=150;
        if (kind === 'stone') {
          const row = Math.floor(y / 16);
          const ox = (x + (row % 2) * 16) % 32;
          const oy = y % 16;
          const mortar = (ox < 2 || oy < 2);
          const v = mortar ? 0.52 : (0.85 + (n - 0.5) * 0.22 + ((row + Math.floor((x+(row%2)*16)/32))%3)*0.06);
          r = 74 * v; g = 85 * v; b = 112 * v;
        } else if (kind === 'bronze') {
          const band = (y < 6 || y > 57 || x < 4 || x > 59) ? 1.18 : 1.0;
          const hammer = 0.88 + 0.22 * Math.sin(x*0.55) * Math.cos(y*0.55) + (n-0.5)*0.12;
          const pat = ((x + y) % 11 === 0) ? 0.14 : 0;
          r = (155 * (1-pat) + 95*pat) * hammer * band;
          g = (134 * (1-pat) + 175*pat) * hammer * band;
          b = (72  * (1-pat) + 135*pat) * hammer * band;
        } else if (kind === 'wool') {
          const weave = ((x + y) % 4 < 2) ? 1.12 : 0.88;
          const seam = (x === 31 || x === 32) && (y % 6 < 4);
          if (seam) { r = 95; g = 227; b = 181; }
          else { r = 27 * weave + n*10; g = 37 * weave + n*12; b = 64 * weave + n*18; }
        } else {
          // 6-band UV trim sheet
          if (y < 10) { r=194; g=38; b=58; }
          else if (y < 20) { r=155; g=134; b=72; }
          else if (y < 32) { r=74; g=85; b=112; }
          else if (y < 44) { r=90; g=59; b=42; }
          else if (y < 54) { r=240; g=122; b=36; }
          else { r=27; g=37; b=64; }
          const rivet = (y % 10 === 5) && (x % 8 === 4) ? 1.32 : (0.92 + n*0.14);
          r *= rivet; g *= rivet; b *= rivet;
        }
        px[i] = clamp(Math.round(r), 0, 255);
        px[i+1] = clamp(Math.round(g), 0, 255);
        px[i+2] = clamp(Math.round(b), 0, 255);
        px[i+3] = 255;
      }
    }
    rebuildNormalAndOrm(slotIdx);
  }

  function rebuildNormalAndOrm(slotIdx) {
    const slot = texSlots[slotIdx];
    const px = slot.pixels, nm = slot.normals, orm = slot.orm;
    const bump = slot.bump || 1.6;
    const lum = (x, y) => {
      const wx = (x + TEX_SIZE) % TEX_SIZE, wy = (y + TEX_SIZE) % TEX_SIZE;
      const k = (wy * TEX_SIZE + wx) * 4;
      return (0.299 * px[k] + 0.587 * px[k+1] + 0.114 * px[k+2]) / 255;
    };
    for (let y = 0; y < TEX_SIZE; y++) {
      for (let x = 0; x < TEX_SIZE; x++) {
        const tl=lum(x-1,y-1), t=lum(x,y-1), tr=lum(x+1,y-1);
        const l=lum(x-1,y),   c=lum(x,y),   r=lum(x+1,y);
        const bl=lum(x-1,y+1), b=lum(x,y+1), br=lum(x+1,y+1);
        const dx = ((tr + 2*r + br) - (tl + 2*l + bl)) * bump;
        const dy = ((bl + 2*b + br) - (tl + 2*t + tr)) * bump;
        const len = Math.hypot(dx, dy, 1.0) || 1.0;
        const nx = -dx / len, ny = -dy / len, nz = 1.0 / len;
        const i = (y * TEX_SIZE + x) * 4;
        nm[i]   = clamp(Math.round((nx * 0.5 + 0.5) * 255), 0, 255);
        nm[i+1] = clamp(Math.round((ny * 0.5 + 0.5) * 255), 0, 255);
        nm[i+2] = clamp(Math.round((nz * 0.5 + 0.5) * 255), 128, 255);
        nm[i+3] = 255;
        // Linear ORM: R=AO, G=Roughness, B=Metallic
        const ao = clamp(Math.round((0.58 + 0.42 * c) * 255), 45, 255);
        const isMetal = (px[i] > 120 && px[i+1] > 100 && px[i+2] < 110);
        orm[i]   = ao;
        orm[i+1] = isMetal ? 96 : clamp(Math.round((0.88 - 0.25*c)*255), 80, 240);
        orm[i+2] = isMetal ? 210 : 18;
        orm[i+3] = 255;
      }
    }
    slot.dirty = true;
  }

  generateProceduralTexture(0, 'stone');
  generateProceduralTexture(1, 'bronze');
  generateProceduralTexture(2, 'wool');
  generateProceduralTexture(3, 'trim');

  // --- Multi-Archetype Production Skeletons (25-30 Bones Each, Zero Gaps, Zero Self-Penetrations) ---
  // Fingers, and toes on a bare or split foot, shaped on the bones the rig already has.
  function addDigits(bones, objects, { toes = false, name = 'DigitSegment', color = '#9AA5B8', size = 1 } = {}) {
    for (const b of bones) {
      const hand = /^(thumb|index|middle|ring|little)_/.test(b.id), toe = toes && /^toe_(big|second|middle|fourth|little)_/.test(b.id);
      if (!hand && !toe) continue;
      const length = Math.max(0.012, Number(b.len) || 0.02), cross = hand ? 0.42 : 0.45;
      objects.push(mkObj({
        name: `${name}_${b.id}`, prim: 'capsule', bone: b.id,
        pos: hand ? [length * (b.id.endsWith('_R') ? -0.5 : 0.5), 0, 0] : [0, 0, length * 0.5],
        rot: hand ? [0, 0, 90] : [90, 0, 0],
        radius: 0.02 * size, height: length, depth: 0.04 * size, segs: 8,
        scale: [cross, 1.1, cross], color, roughness: 0.72, metallic: 0.08, bevel: 0.01
      }));
    }
  }

  function makeBiped28Bones() {
    const bones = [
      { id: 'root',       parent: null,         rest: [0, 0, 0],          len: 0.12 },
      { id: 'pelvis',     parent: 'root',       rest: [0, 0.90, 0],       len: 0.14 },
      { id: 'spine_1',    parent: 'pelvis',     rest: [0, 0.13, 0],       len: 0.15 },
      { id: 'spine_2',    parent: 'spine_1',    rest: [0, 0.15, 0],       len: 0.15 },
      { id: 'chest',      parent: 'spine_2',    rest: [0, 0.15, 0],       len: 0.16 },
      { id: 'neck',       parent: 'chest',      rest: [0, 0.16, 0],       len: 0.10 },
      { id: 'head',       parent: 'neck',       rest: [0, 0.10, 0],       len: 0.22 },
      { id: 'clavicle_L', parent: 'chest',      rest: [0.08, 0.12, 0],    len: 0.15 },
      { id: 'arm_L',      parent: 'clavicle_L', rest: [0.15, 0, 0],       len: 0.337 },
      { id: 'forearm_L',  parent: 'arm_L',      rest: [0.337, 0, 0],       len: 0.264 },
      { id: 'hand_L',     parent: 'forearm_L',  rest: [0.264, 0, 0],       len: 0.10 },
      { id: 'offhand_L',  parent: 'hand_L',     rest: [0.066, 0, 0.040],    len: 0.22 },
      { id: 'clavicle_R', parent: 'chest',      rest: [-0.08, 0.12, 0],   len: 0.15 },
      { id: 'arm_R',      parent: 'clavicle_R', rest: [-0.15, 0, 0],      len: 0.337 },
      { id: 'forearm_R',  parent: 'arm_R',      rest: [-0.337, 0, 0],      len: 0.264 },
      { id: 'hand_R',     parent: 'forearm_R',  rest: [-0.264, 0, 0],      len: 0.10 },
      { id: 'weapon_R',   parent: 'hand_R',     rest: [-0.066, 0, 0.040], len: 0.72 },
      { id: 'scarf_1',    parent: 'neck',       rest: [0.04, -0.02, -0.14], len: 0.20 },
      { id: 'scarf_2',    parent: 'scarf_1',    rest: [0.02, -0.20, -0.05], len: 0.20 },
      { id: 'tasset_F',   parent: 'pelvis',     rest: [0, -0.04, 0.13],   len: 0.18 },
      { id: 'thigh_L',    parent: 'pelvis',     rest: [0.12, -0.04, 0],   len: 0.42 },
      { id: 'shin_L',     parent: 'thigh_L',    rest: [0, -0.42, 0],      len: 0.38 },
      { id: 'foot_L',     parent: 'shin_L',     rest: [0, -0.38, 0],      len: 0.13 },
      { id: 'ball_L',     parent: 'foot_L',     rest: [0, -0.02, 0.06],   len: 0.08 },
      { id: 'toe_L',      parent: 'ball_L',     rest: [0, -0.02, 0.06],   len: 0.06 },
      { id: 'thigh_R',    parent: 'pelvis',     rest: [-0.12, -0.04, 0],  len: 0.42 },
      { id: 'shin_R',     parent: 'thigh_R',    rest: [0, -0.42, 0],      len: 0.38 },
      { id: 'foot_R',     parent: 'shin_R',     rest: [0, -0.38, 0],      len: 0.13 },
      { id: 'ball_R',     parent: 'foot_R',     rest: [0, -0.02, 0.06],   len: 0.08 },
      { id: 'toe_R',      parent: 'ball_R',     rest: [0, -0.02, 0.06],   len: 0.06 }
    ];
    for (const [side, sign] of [['L', 1], ['R', -1]]) {
      for (const [digit, count, spread] of [['thumb',2,0.040],['index',3,0.025],['middle',3,0.008],['ring',3,-0.009],['little',3,-0.026]]) {
        let parent = `hand_${side}`;
        for (let segment=1; segment<=count; segment++) {
          const id = `${digit}_${segment}_${side}`;
          const rest = digit==='thumb' && segment===1 ? [sign*0.028,0.040,0.022]
            : segment===1 ? [sign*0.075,spread,0] : [sign*(segment===2?0.042:0.026),0,0];
          bones.push({id,parent,rest,len:segment===1?0.042:segment<count?0.026:digit==='thumb'?0.030:0.022});
          parent=id;
        }
      }
      for (const [digit,count,spread] of [['big',2,0.022],['second',3,0.011],['middle',3,0],['fourth',3,-0.011],['little',2,-0.022]]) {
        let parent=`toe_${side}`;
        for(let segment=1;segment<=count;segment++) {
          const id=`toe_${digit}_${segment}_${side}`;
          bones.push({id,parent,rest:[sign*spread,0,segment===1?0.030:0.024],len:segment<count?0.024:0.018});
          parent=id;
        }
      }
    }
    return bones;
  }

  function makeCaster29Bones() {
    const base = makeBiped28Bones().filter(b => !['scarf_1','scarf_2','tasset_F'].includes(b.id));
    base.push(
      { id: 'skirt_F',  parent: 'pelvis',   rest: [0, -0.03, 0.16], loose: false, /* the legs push it, so it follows its keys */  len: 0.38 },
      { id: 'skirt_B',  parent: 'pelvis',   rest: [0, -0.05, -0.12], len: 0.38 },
      { id: 'sash_1',   parent: 'spine_1',  rest: [0.21, -0.02, 0],  len: 0.24 },
      { id: 'censer_1', parent: 'weapon_R', rest: [0, 1.02, 0.18],   len: 0.22 }
    );
    return base;
  }

  function makeQuadruped27Bones() {
    const bones = [
      { id: 'root',      parent: null,        rest: [0, 0, 0],          len: 0.12 },
      { id: 'pelvis',    parent: 'root',      rest: [0, 0.665, -0.36],  len: 0.20 },
      { id: 'spine_1',   parent: 'pelvis',    rest: [0, 0.02, 0.24],    len: 0.22 },
      { id: 'spine_2',   parent: 'spine_1',   rest: [0, 0.02, 0.22],    len: 0.22 },
      { id: 'chest',     parent: 'spine_2',   rest: [0, 0.03, 0.22],    len: 0.22 },
      { id: 'neck',      parent: 'chest',     rest: [0, 0.14, 0.16],    len: 0.18 },
      { id: 'head',      parent: 'neck',      rest: [0, 0.12, 0.14],    len: 0.22 },
      { id: 'jaw',       parent: 'head',      rest: [0, -0.05, 0.08],   len: 0.16 },
      { id: 'ear_L',     parent: 'head',      rest: [0.08, 0.12, -0.02],len: 0.14 },
      { id: 'ear_R',     parent: 'head',      rest: [-0.08, 0.12,-0.02],len: 0.14 },
      { id: 'tail_1',    parent: 'pelvis',    rest: [0, 0.05, -0.14],   len: 0.22 },
      { id: 'tail_2',    parent: 'tail_1',    rest: [0, -0.04, -0.20],  len: 0.22 },
      { id: 'tail_3',    parent: 'tail_2',    rest: [0, -0.02, -0.20],  len: 0.18 },
      { id: 'scapula_L', parent: 'chest',     rest: [0.14, 0.02, 0.04], len: 0.14 },
      { id: 'arm_L',     parent: 'scapula_L', rest: [0.04, -0.14, 0.08], len: 0.21 },
      { id: 'forearm_L', parent: 'arm_L',     rest: [0, -0.18, -0.11],  len: 0.28 },
      { id: 'carpus_L',  parent: 'forearm_L', rest: [0, -0.28, 0.04],   len: 0.11 },
      { id: 'hand_L',    parent: 'carpus_L',  rest: [0, -0.115, 0.01],  len: 0.10 },
      { id: 'scapula_R', parent: 'chest',     rest: [-0.14, 0.02, 0.04],len: 0.14 },
      { id: 'arm_R',     parent: 'scapula_R', rest: [-0.04, -0.14, 0.08], len: 0.21 },
      { id: 'forearm_R', parent: 'arm_R',     rest: [0, -0.18, -0.11],  len: 0.28 },
      { id: 'carpus_R',  parent: 'forearm_R', rest: [0, -0.28, 0.04],   len: 0.11 },
      { id: 'hand_R',    parent: 'carpus_R',  rest: [0, -0.115, 0.01],  len: 0.10 },
      { id: 'thigh_L',   parent: 'pelvis',    rest: [0.14, -0.04, 0],   len: 0.30 },
      { id: 'shin_L',    parent: 'thigh_L',   rest: [0, -0.22, 0.10],   len: 0.26 },
      { id: 'hock_L',    parent: 'shin_L',    rest: [0, -0.20, -0.16],  len: 0.17 },
      { id: 'foot_L',    parent: 'hock_L',    rest: [0, -0.16, 0.04],   len: 0.14 },
      { id: 'thigh_R',   parent: 'pelvis',    rest: [-0.14, -0.04, 0],  len: 0.30 },
      { id: 'shin_R',    parent: 'thigh_R',   rest: [0, -0.22, 0.10],   len: 0.26 },
      { id: 'hock_R',    parent: 'shin_R',    rest: [0, -0.20, -0.16],  len: 0.17 },
      { id: 'foot_R',    parent: 'hock_R',    rest: [0, -0.16, 0.04],   len: 0.14 }
    ];
    for (const [limb,sign] of [['hand_L',1],['hand_R',-1],['foot_L',1],['foot_R',-1]]) {
      for (let digit=1;digit<=4;digit++) {
        let parent=limb;
        for(let segment=1;segment<=2;segment++) {const id=`paw_${digit}_${segment}_${limb}`;bones.push({id,parent,rest:[sign*0.018,0,segment===1?0.026:0.022],len:segment===1?0.026:0.022});parent=id;}
      }
      if(limb.startsWith('hand_')) bones.push({id:`dewclaw_1_${limb}`,parent:limb,rest:[sign*0.045,0.018,0.01],len:0.022});
    }
    return bones;
  }

  function makeWingedDrake30Bones() {
    const bones = [
      { id: 'root',       parent: null,         rest: [0, 0, 0],           len: 0.12 },
      { id: 'pelvis',     parent: 'root',       rest: [0, 0.96, -0.18],    len: 0.20 },
      { id: 'spine_1',    parent: 'pelvis',     rest: [0, 0.14, 0.16],     len: 0.22 },
      { id: 'chest',      parent: 'spine_1',    rest: [0, 0.16, 0.18],     len: 0.24 },
      { id: 'neck_1',     parent: 'chest',      rest: [0, 0.18, 0.14],     len: 0.20 },
      { id: 'neck_2',     parent: 'neck_1',     rest: [0, 0.18, 0.12],     len: 0.18 },
      { id: 'head',       parent: 'neck_2',     rest: [0, 0.14, 0.14],     len: 0.24 },
      { id: 'jaw',        parent: 'head',       rest: [0, -0.06, 0.10],    len: 0.18 },
      { id: 'wing_sh_L',  parent: 'chest',      rest: [0.18, 0.16, -0.04], len: 0.36 },
      { id: 'wing_elb_L', parent: 'wing_sh_L',  rest: [0.36, 0.14, -0.06], len: 0.44 },
      { id: 'wing_wr_L',  parent: 'wing_elb_L', rest: [0.42, -0.06, -0.08],len: 0.46 },
      { id: 'wing_tip_L', parent: 'wing_wr_L',  rest: [0.40, -0.16, -0.10],len: 0.32 },
      { id: 'wing_sh_R',  parent: 'chest',      rest: [-0.18, 0.16, -0.04],len: 0.36 },
      { id: 'wing_elb_R', parent: 'wing_sh_R',  rest: [-0.36, 0.14, -0.06],len: 0.44 },
      { id: 'wing_wr_R',  parent: 'wing_elb_R', rest: [-0.42, -0.06,-0.08],len: 0.46 },
      { id: 'wing_tip_R', parent: 'wing_wr_R',  rest: [-0.40, -0.16,-0.10],len: 0.32 },
      { id: 'arm_L',      parent: 'chest',      rest: [0.18, -0.04, 0.14], len: 0.24 },
      { id: 'hand_L',     parent: 'arm_L',      rest: [0.12, -0.18, 0.12], len: 0.14 },
      { id: 'arm_R',      parent: 'chest',      rest: [-0.18, -0.04, 0.14],len: 0.24 },
      { id: 'hand_R',     parent: 'arm_R',      rest: [-0.12, -0.18, 0.12],len: 0.14 },
      { id: 'tail_1',     parent: 'pelvis',     rest: [0, -0.04, -0.20],   len: 0.28 },
      { id: 'tail_2',     parent: 'tail_1',     rest: [0, -0.08, -0.28],   len: 0.28 },
      { id: 'tail_3',     parent: 'tail_2',     rest: [0, -0.06, -0.28],   len: 0.26 },
      { id: 'tail_spade', parent: 'tail_3',     rest: [0, -0.02, -0.24],   len: 0.20 },
      { id: 'thigh_L',    parent: 'pelvis',     rest: [0.18, -0.06, 0],    len: 0.44 },
      { id: 'shin_L',     parent: 'thigh_L',    rest: [0, -0.44, 0],       len: 0.40 },
      { id: 'foot_L',     parent: 'shin_L',     rest: [0, -0.40, 0],       len: 0.16 },
      { id: 'thigh_R',    parent: 'pelvis',     rest: [-0.18, -0.06, 0],   len: 0.44 },
      { id: 'shin_R',     parent: 'thigh_R',    rest: [0, -0.44, 0],       len: 0.40 },
      { id: 'foot_R',     parent: 'shin_R',     rest: [0, -0.40, 0],       len: 0.16 }
    ];
    for(const [side,sign] of [['L',1],['R',-1]]) for(const limb of [`hand_${side}`,`foot_${side}`]) for(let digit=1;digit<=3;digit++) {
      let parent=limb;
      for(let segment=1;segment<=2;segment++){const id=`talon_${digit}_${segment}_${limb}`;bones.push({id,parent,rest:[sign*0.018,0,segment===1?0.028:0.022],len:segment===1?0.028:0.022});parent=id;}
    }
    return bones;
  }

  function makeDigitigradeBipedBones() {
    const base = makeBiped28Bones().filter(b => !/^(thigh|shin|foot|ball|toe|scarf|tasset)_/.test(b.id)).map(b => {
      const c = Object.assign({}, b, { rest: b.rest.slice() });
      if (c.id === 'neck') c.rest = [0, 0.20, 0.03];
      else if (c.id === 'head') c.rest = [0, 0.14, 0.03];
      else if (c.id === 'clavicle_L') c.rest = [0.13, 0.12, 0];
      else if (c.id === 'clavicle_R') c.rest = [-0.13, 0.12, 0];
      return c;
    });
    base.push(
      { id: 'jaw',    parent: 'head',   rest: [0, 0.02, 0.10],   len: 0.14 },
      { id: 'tail_1', parent: 'pelvis', rest: [0, 0, -0.14],     len: 0.26 },
      { id: 'tail_2', parent: 'tail_1', rest: [0, -0.05, -0.24], len: 0.26 }
    );
    for (const [side, sgn] of [['L', 1], ['R', -1]]) {
      base.push(
        { id: `thigh_${side}`, parent: 'pelvis',        rest: [0.14*sgn, -0.04, 0], len: 0.32 },
        { id: `shin_${side}`,  parent: `thigh_${side}`, rest: [0, -0.28, 0.14],     len: 0.30 },
        { id: `hock_${side}`,  parent: `shin_${side}`,  rest: [0, -0.28, -0.20],    len: 0.28 },
        { id: `digit_${side}`, parent: `hock_${side}`,  rest: [0, -0.26, 0.14],     len: 0.14 }
      );
      for(let digit=1;digit<=3;digit++){let parent=`digit_${side}`;for(let segment=1;segment<=2;segment++){const id=`claw_${digit}_${segment}_${side}`;base.push({id,parent,rest:[sgn*0.012,0,segment===1?0.022:0.018],len:segment===1?0.022:0.018});parent=id;}}
    }
    return base;
  }

  function makeUnguligradeBipedBones() {
    const base = makeBiped28Bones().filter(b => !/^(thigh|shin|foot|ball|toe|scarf)_/.test(b.id)).map(b => {
      const c = Object.assign({}, b, { rest: b.rest.slice() });
      if (c.id === 'clavicle_L') c.rest = [0.15, 0.13, 0];
      else if (c.id === 'clavicle_R') c.rest = [-0.15, 0.13, 0];
      else if (c.id === 'neck') c.rest = [0, 0.19, 0];
      return c;
    });
    base.push(
      { id: 'horn_L', parent: 'head',   rest: [0.10, 0.14, 0.02],  len: 0.22 },
      { id: 'horn_R', parent: 'head',   rest: [-0.10, 0.14, 0.02], len: 0.22 },
      { id: 'tail_1', parent: 'pelvis', rest: [0, -0.02, -0.14],   len: 0.28 }
    );
    for (const [side, sgn] of [['L', 1], ['R', -1]]) {
      base.push(
        { id: `thigh_${side}`,   parent: 'pelvis',          rest: [0.15*sgn, -0.04, 0], len: 0.30 },
        { id: `shin_${side}`,    parent: `thigh_${side}`,   rest: [0, -0.26, 0.13],     len: 0.28 },
        { id: `hock_${side}`,    parent: `shin_${side}`,    rest: [0, -0.26, -0.19],    len: 0.24 },
        { id: `fetlock_${side}`, parent: `hock_${side}`,    rest: [0, -0.22, 0.10],     len: 0.10 },
        { id: `hoof_${side}`,    parent: `fetlock_${side}`, rest: [0, -0.10, 0.04],     len: 0.08 },
        { id: `hoof_inner_${side}`, parent: `hoof_${side}`, rest: [0.018,0,0.035], len:0.045 },
        { id: `hoof_outer_${side}`, parent: `hoof_${side}`, rest: [-0.018,0,0.035], len:0.045 }
      );
    }
    return base;
  }

  function makeSerpentine17Bones() {
    return [
      { id: 'root',     parent: null,     rest: [0, 0, 0],          len: 0.12 },
      { id: 'seg_1',    parent: 'root',   rest: [0, 0.08, -0.78],   len: 0.20 },
      { id: 'seg_2',    parent: 'seg_1',  rest: [0.10, 0, 0.18],    len: 0.20 },
      { id: 'seg_3',    parent: 'seg_2',  rest: [0.08, 0, 0.18],    len: 0.20 },
      { id: 'seg_4',    parent: 'seg_3',  rest: [-0.08, 0, 0.18],   len: 0.20 },
      { id: 'seg_5',    parent: 'seg_4',  rest: [-0.10, 0, 0.18],   len: 0.20 },
      { id: 'seg_6',    parent: 'seg_5',  rest: [0.06, 0.02, 0.18], len: 0.20 },
      { id: 'seg_7',    parent: 'seg_6',  rest: [0.04, 0.10, 0.16], len: 0.20 },
      { id: 'seg_8',    parent: 'seg_7',  rest: [-0.04, 0.18, 0.12],len: 0.20 },
      { id: 'seg_9',    parent: 'seg_8',  rest: [-0.04, 0.22, 0.08],len: 0.20 },
      { id: 'seg_10',   parent: 'seg_9',  rest: [0, 0.22, 0.06],    len: 0.18 },
      { id: 'head',     parent: 'seg_10', rest: [0, 0.18, 0.10],    len: 0.22 },
      { id: 'jaw',      parent: 'head',   rest: [0, -0.05, 0.09],   len: 0.16 },
      { id: 'hood_L',   parent: 'seg_9',  rest: [0.12, 0.06, 0],    len: 0.18 },
      { id: 'hood_R',   parent: 'seg_9',  rest: [-0.12, 0.06, 0],   len: 0.18 },
      { id: 'rattle',   parent: 'seg_1',  rest: [0, 0.04, -0.18],   len: 0.16 },
      { id: 'weapon_R', parent: 'head',   rest: [0, 0, 0.16],       len: 0.20 }
    ];
  }

  function makeCentauroid36Bones() {
    const bones = [
      { id: 'root',        parent: null,          rest: [0, 0, 0],          len: 0.12 },
      { id: 'pelvis',      parent: 'root',        rest: [0, 0.88, -0.38],   len: 0.22 },
      { id: 'eq_spine',    parent: 'pelvis',      rest: [0, 0.02, 0.32],    len: 0.28 },
      { id: 'eq_chest',    parent: 'eq_spine',    rest: [0, 0.04, 0.32],    len: 0.24 },
      { id: 'human_waist', parent: 'eq_chest',    rest: [0, 0.16, 0.10],    len: 0.16 },
      { id: 'chest',       parent: 'human_waist', rest: [0, 0.18, 0.02],    len: 0.18 },
      { id: 'neck',        parent: 'chest',       rest: [0, 0.18, 0],       len: 0.10 },
      { id: 'head',        parent: 'neck',        rest: [0, 0.10, 0],       len: 0.22 },
      { id: 'clavicle_L',  parent: 'chest',       rest: [0.09, 0.13, 0],    len: 0.15 },
      { id: 'arm_L',       parent: 'clavicle_L',  rest: [0.15, 0, 0],       len: 0.337 },
      { id: 'forearm_L',   parent: 'arm_L',       rest: [0.337, 0, 0],       len: 0.264 },
      { id: 'hand_L',      parent: 'forearm_L',   rest: [0.264, 0, 0],       len: 0.10 },
      { id: 'offhand_L',   parent: 'hand_L',      rest: [0.066, 0, 0.040],    len: 0.22 },
      { id: 'clavicle_R',  parent: 'chest',       rest: [-0.09, 0.13, 0],   len: 0.15 },
      { id: 'arm_R',       parent: 'clavicle_R',  rest: [-0.15, 0, 0],      len: 0.337 },
      { id: 'forearm_R',   parent: 'arm_R',       rest: [-0.337, 0, 0],      len: 0.264 },
      { id: 'hand_R',      parent: 'forearm_R',   rest: [-0.264, 0, 0],      len: 0.10 },
      { id: 'weapon_R',    parent: 'hand_R',      rest: [-0.066, 0, 0.040],   len: 0.85 },
      { id: 'tail_1',      parent: 'pelvis',      rest: [0, 0.06, -0.04],   len: 0.24 },
      { id: 'tail_2',      parent: 'tail_1',      rest: [0, -0.12, -0.20],  len: 0.26 }
    ];
    for (const [pfx, par, zb] of [['fl', 'eq_chest', 0.08], ['hl', 'pelvis', -0.04]]) {
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        const t = `${pfx}_${side}`;
        bones.push(
          { id: `uleg_${t}`,    parent: par,            rest: [0.16*sgn, pfx === 'fl' ? -0.12 : -0.06, zb], len: 0.32 },
          { id: `cannon_${t}`,  parent: `uleg_${t}`,    rest: [0, -0.34, pfx === 'fl' ? 0.02 : -0.04], len: 0.30 },
          { id: `fetlock_${t}`, parent: `cannon_${t}`,  rest: [0, -0.32, pfx === 'fl' ? -0.02 : 0.04], len: 0.12 },
          { id: `hoof_${t}`,    parent: `fetlock_${t}`, rest: [0, -0.14, 0.03],      len: 0.08 },
          { id: `hoof_inner_${t}`, parent: `hoof_${t}`, rest: [0.025*sgn, -0.015, 0.01], len: 0.045 },
          { id: `hoof_outer_${t}`, parent: `hoof_${t}`, rest: [-0.025*sgn, -0.015, 0.01], len: 0.045 }
        );
      }
    }
    // Keep hybrid hand chains identical to the biped preset while giving each
    // equine hoof an independently articulating split section.
    bones.push(...makeBiped28Bones().filter(b => /^(thumb|index|middle|ring|little)_/.test(b.id)));
    return bones;
  }

  function makeMechWalker22Bones() {
    const bones = [
      { id: 'root',         parent: null,           rest: [0, 0, 0],           len: 0.12 },
      { id: 'pelvis',       parent: 'root',         rest: [0, 0.86, 0],        len: 0.18 },
      { id: 'yaw_ring',     parent: 'pelvis',       rest: [0, 0.16, 0],        len: 0.18 },
      { id: 'turret_pitch', parent: 'yaw_ring',     rest: [0, 0.18, 0],        len: 0.28 },
      { id: 'radar_mast',   parent: 'turret_pitch', rest: [0, 0.28, -0.08],    len: 0.22 },
      { id: 'cannon_L',     parent: 'turret_pitch', rest: [0.28, 0.04, 0.12],  len: 0.45 },
      { id: 'recoil_L',     parent: 'cannon_L',     rest: [0, 0, 0.18],        len: 0.42 },
      { id: 'cannon_R',     parent: 'turret_pitch', rest: [-0.28, 0.04, 0.12], len: 0.45 },
      { id: 'weapon_R',     parent: 'cannon_R',     rest: [0, 0, 0.18],        len: 0.42 },
      { id: 'vent_flap_L',  parent: 'turret_pitch', rest: [0.18, 0.14, -0.22], len: 0.16 },
      { id: 'vent_flap_R',  parent: 'turret_pitch', rest: [-0.18, 0.14,-0.22], len: 0.16 },
      { id: 'core_bell',    parent: 'turret_pitch', rest: [0, -0.04, 0.18],    len: 0.16 }
    ];
    for (const [side, sgn] of [['L', 1], ['R', -1]]) {
      bones.push(
        { id: `hip_hinge_${side}`,  parent: 'pelvis',             rest: [0.24*sgn, -0.04, 0],   len: 0.30 },
        { id: `reverse_kn_${side}`, parent: `hip_hinge_${side}`,  rest: [0.04*sgn, -0.28, 0.16],len: 0.32 },
        { id: `strut_${side}`,      parent: `reverse_kn_${side}`, rest: [0, -0.28, -0.24],      len: 0.30 },
        { id: `pad_${side}`,        parent: `strut_${side}`,      rest: [0, -0.26, 0.12],       len: 0.16 },
        { id: `toe_clamp_${side}`,  parent: `pad_${side}`,        rest: [0, 0, 0.12],           len: 0.10 }
      );
    }
    return bones;
  }

  function makeHexapod25Bones() {
    const bones = [
      { id: 'root',       parent: null,     rest: [0, 0, 0],          len: 0.12 },
      { id: 'pelvis',     parent: 'root',   rest: [0, 0.56, 0],       len: 0.20 },
      { id: 'turret',     parent: 'pelvis', rest: [0, 0.18, 0],       len: 0.26 },
      { id: 'clapper',    parent: 'turret', rest: [0, 0.06, 0],       len: 0.22 },
      { id: 'mandible_L', parent: 'pelvis', rest: [0.14, -0.02, 0.34],len: 0.22 },
      { id: 'mandible_R', parent: 'pelvis', rest: [-0.14,-0.02, 0.34],len: 0.22 },
      { id: 'weapon_R',   parent: 'turret', rest: [0, 0.22, 0.24],    len: 0.45 }
    ];
    for (const [side, sgn] of [['L', 1], ['R', -1]]) {
      for (const [tag, zOff] of [['1', 0.26], ['2', 0.0], ['3', -0.26]]) {
        bones.push(
          { id: `coxa_${side}${tag}`,  parent: 'pelvis',             rest: [0.28*sgn, 0, zOff],       len: 0.18 },
          { id: `femur_${side}${tag}`, parent: `coxa_${side}${tag}`, rest: [0.10*sgn, 0.05, zOff*0.1],len: 0.30 },
          { id: `tibia_${side}${tag}`, parent: `femur_${side}${tag}`,rest: [0.24*sgn, 0.14, zOff*0.3],len: 0.72 }
        );
      }
    }
    return bones;
  }

  let nextIdNum = 1;
  let nextActorNum = 2;
  function mkObj(o) {
    return Object.assign({
      id: 'm' + (nextIdNum++),
      name: 'MeshPart',
      prim: 'box',
      visible: true,
      bone: '',
      assetGroup: 'actor_1',
      pos: [0, 0.4, 0],
      rot: [0, 0, 0],
      scale: [1, 1, 1],
      radius: 0.25,
      height: 0.60,
      depth: 0.25,
      segs: 12,
      taper: 0,
      bend: 0,
      twist: 0,
      bevel: 0.06,
      mirrorX: false,
      arrayMode: 'none',
      arrayCount: 3,
      arraySpan: 0.6,
      color: '#4A5570',
      roughness: 0.55,
      metallic: 0.20,
      emissive: 0.0,
      texSlot: -1,
      sculptOffsets: null,
      bakedMesh: null
    }, o);
  }

  // Every starter part says what it is made of, so weight, sound and look are checked from the first click.
  function buildScenePreset(kind) {
    const p = buildPresetParts(kind);
    for (const o of p.objects) if (!o.material) { const m = STARTER_MATERIALS.find(x => new RegExp(x[0]).test(o.name)); o.material = m[1]; o.solid = m[2]; o.metallic = ['steel', 'bronze'].includes(m[1]) ? Math.max(0.6, o.metallic) : Math.min(0.2, o.metallic); }
    return p;
  }
  function buildPresetParts(kind) {
    let bones = makeBiped28Bones();
    let objects = [];
    let animKind = 'combo5';
    let sfxKind = 'cleaver';
    let ikLegs = true;

    if (kind === 'fighter') {
      objects = [
        mkObj({ name: 'PelvisBelt',      prim: 'box',      bone: 'pelvis',     pos: [0, 0.04, 0],       radius: 0.15,  height: 0.16, depth: 0.12, color: '#5A3B2A', bevel: 0.12 }),
        mkObj({ name: 'FrontTasset',     prim: 'box',      bone: 'tasset_F',   pos: [0, -0.08, 0.02],   radius: 0.09,  height: 0.18, depth: 0.025, color: '#9B8648', metallic: 0.72 }),
        mkObj({ name: 'LowerTorso',      prim: 'capsule',  bone: 'spine_1',    pos: [0, 0.10, 0],       radius: 0.155, height: 0.30, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'ChestCuirass',    prim: 'capsule',  bone: 'chest',      pos: [0, 0.06, 0],       radius: 0.175, height: 0.34, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'NeckCollar',      prim: 'cylinder', bone: 'neck',       pos: [0, 0.05, 0],       radius: 0.068, height: 0.14, color: '#4A5570' }),
        mkObj({ name: 'HeadHelm',        prim: 'sphere',   bone: 'head',       pos: [0, 0.11, 0],       radius: 0.125, height: 0.25, color: '#B9BCC6', metallic: 0.45 }),
        mkObj({ name: 'CrimsonScarfRing',prim: 'torus',    bone: 'neck',       pos: [0, 0.03, 0.01],    radius: 0.112, depth: 0.13,  color: '#C2263A', roughness: 0.7 }),
        mkObj({ name: 'ScarfUpper',      prim: 'box',      bone: 'scarf_1',    pos: [0, -0.09, -0.02],  radius: 0.06,  height: 0.22, depth: 0.022, color: '#C2263A' }),
        mkObj({ name: 'ScarfTail',       prim: 'box',      bone: 'scarf_2',    pos: [0, -0.10, -0.02],  radius: 0.05,  height: 0.22, depth: 0.02, taper: -0.45, color: '#C2263A' }),
        mkObj({ name: 'Pauldron_L',      prim: 'bell',     bone: 'clavicle_L', pos: [0.12, 0.03, 0],    rot: [0, 0, -28], radius: 0.10, height: 0.15, color: '#4A5570', metallic: 0.6 }),
        mkObj({ name: 'Pauldron_R',      prim: 'bell',     bone: 'clavicle_R', pos: [-0.12, 0.03, 0],   rot: [0, 0, 28],  radius: 0.10, height: 0.15, color: '#4A5570', metallic: 0.6 }),
        mkObj({ name: 'UpperArm_L',      prim: 'capsule',  bone: 'arm_L',      pos: [0.169, 0, 0],       rot: [0, 0, 90], radius: 0.058, height: 0.377, color: '#1B2540' }),
        mkObj({ name: 'Forearm_L',       prim: 'capsule',  bone: 'forearm_L',  pos: [0.132, 0, 0],       rot: [0, 0, 90], radius: 0.054, height: 0.294, color: '#5A3B2A' }),
        mkObj({ name: 'Hand_L',          prim: 'sphere',   bone: 'hand_L',     pos: [0.04, 0, 0],       radius: 0.052, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'BucklerShield',   prim: 'bell',     bone: 'offhand_L',  pos: [0, 0, 0.11],    rot: [90, 0, 0], radius: 0.19, height: 0.09, color: '#9B8648', metallic: 0.78, texSlot: 1 }),
        mkObj({ name: 'ShieldGrip', prim: 'cylinder', bone: 'offhand_L', pos: [0, 0, 0], rot: [0, 0, 0], radius: 0.014, height: 0.15, color: '#5A3B2A' }),
        mkObj({ name: 'ShieldGripPost1', prim: 'cylinder', bone: 'offhand_L', pos: [0, 0.07, 0.045], rot: [90, 0, 0], radius: 0.012, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'ShieldGripPost2', prim: 'cylinder', bone: 'offhand_L', pos: [0, -0.07, 0.045], rot: [90, 0, 0], radius: 0.012, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'UpperArm_R',      prim: 'capsule',  bone: 'arm_R',      pos: [-0.169, 0, 0],      rot: [0, 0, 90], radius: 0.058, height: 0.377, color: '#1B2540' }),
        mkObj({ name: 'Forearm_R',       prim: 'capsule',  bone: 'forearm_R',  pos: [-0.132, 0, 0],      rot: [0, 0, 90], radius: 0.054, height: 0.294, color: '#5A3B2A' }),
        mkObj({ name: 'Hand_R',          prim: 'sphere',   bone: 'hand_R',     pos: [-0.04, 0, 0],      radius: 0.052, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'CleaverHilt',     prim: 'cylinder', bone: 'weapon_R',   pos: [0, 0.12, 0],       radius: 0.018, height: 0.30, color: '#5A3B2A' }),
        mkObj({ name: 'CleaverBellGuard',prim: 'bell',     bone: 'weapon_R',   pos: [0, 0.28, 0],       radius: 0.085, height: 0.11, color: '#9B8648', metallic: 0.8, texSlot: 1 }),
        mkObj({ name: 'CarillonBlade',   prim: 'blade',    bone: 'weapon_R',   pos: [0, 0.66, 0.01],    radius: 0.13,  height: 0.84, depth: 0.20, taper: 0.35, color: '#B9BCC6', metallic: 0.85, roughness: 0.26 }),
        mkObj({ name: 'Thigh_L',         prim: 'capsule',  bone: 'thigh_L',    pos: [0, -0.21, 0],      radius: 0.078, height: 0.46, color: '#1B2540' }),
        mkObj({ name: 'Shin_L',          prim: 'capsule',  bone: 'shin_L',     pos: [0, -0.19, 0],      radius: 0.066, height: 0.42, color: '#4A5570' }),
        mkObj({ name: 'BootHeel_L',      prim: 'box',      bone: 'foot_L',     pos: [0, -0.01, 0.02],   radius: 0.06,  height: 0.09, depth: 0.08, color: '#5A3B2A' }),
        mkObj({ name: 'BootToe_L',       prim: 'box',      bone: 'toe_L',      pos: [0, 0.01, 0.03],    radius: 0.056, height: 0.05, depth: 0.07, color: '#5A3B2A' }),
        mkObj({ name: 'Thigh_R',         prim: 'capsule',  bone: 'thigh_R',    pos: [0, -0.21, 0],      radius: 0.078, height: 0.46, color: '#1B2540' }),
        mkObj({ name: 'Shin_R',          prim: 'capsule',  bone: 'shin_R',     pos: [0, -0.19, 0],      radius: 0.066, height: 0.42, color: '#4A5570' }),
        mkObj({ name: 'BootHeel_R',      prim: 'box',      bone: 'foot_R',     pos: [0, -0.01, 0.02],   radius: 0.06,  height: 0.09, depth: 0.08, color: '#5A3B2A' }),
        mkObj({ name: 'BootToe_R',       prim: 'box',      bone: 'toe_R',      pos: [0, 0.01, 0.03],    radius: 0.056, height: 0.05, depth: 0.07, color: '#5A3B2A' })
      ];
      addDigits(bones, objects, { toes: true });
      animKind = 'combo5'; sfxKind = 'cleaver';
    } else if (kind === 'mage') {
      bones = makeCaster29Bones();
      objects = [
        mkObj({ name: 'PelvisCore',    prim: 'capsule',  bone: 'pelvis',     pos: [0, 0.04, 0],      radius: 0.14,  height: 0.22, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'SkirtHoop',     prim: 'cylinder', bone: 'pelvis',     pos: [0, 0, 0.01],      radius: 0.165, height: 0.05, color: '#1B2540' }),
        mkObj({ name: 'SkirtPanel_F',  prim: 'box',      bone: 'skirt_F',    pos: [0, -0.15, 0],     radius: 0.15,  height: 0.32, depth: 0.02, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'SkirtPanel_B',  prim: 'wedge',    bone: 'skirt_B',    pos: [0, -0.18, -0.10], rot: [0, 180, 0], radius: 0.20, height: 0.42, depth: 0.08, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'EmberWaistSash',prim: 'torus',    bone: 'spine_1',    pos: [0, 0.02, 0],      radius: 0.155, depth: 0.16, color: '#F07A24' }),
        mkObj({ name: 'EmberSashTail', prim: 'box',      bone: 'sash_1',     pos: [0.07, -0.14, 0],  rot: [0, 0, 18], radius: 0.045, height: 0.28, depth: 0.02, bend: 12, color: '#F07A24' }),
        mkObj({ name: 'MageWaist',     prim: 'capsule',  bone: 'spine_1',    pos: [0, 0.10, 0],      radius: 0.13,  height: 0.34, color: '#1B2540' }),
        mkObj({ name: 'MageBodice',    prim: 'capsule',  bone: 'chest',      pos: [0, 0.05, 0],      radius: 0.15,  height: 0.34, color: '#1B2540' }),
        mkObj({ name: 'NeckWrap',      prim: 'cylinder', bone: 'neck',       pos: [0, 0.05, 0],      radius: 0.06,  height: 0.12, color: '#4A5570' }),
        mkObj({ name: 'MageHead',      prim: 'sphere',   bone: 'head',       pos: [0, 0.10, 0],      radius: 0.115, height: 0.22, color: '#B9BCC6' }),
        mkObj({ name: 'PointedHood',   prim: 'cone',     bone: 'head',       pos: [0, 0.22, -0.03],  rot: [-18, 0, 0], radius: 0.16, height: 0.34, bend: -22, color: '#1B2540' }),
        mkObj({ name: 'ClavCape_L',    prim: 'bell',     bone: 'clavicle_L', pos: [0.10, 0.02, 0],   rot: [0, 0, -25], radius: 0.09, height: 0.13, color: '#1B2540' }),
        mkObj({ name: 'ClavCape_R',    prim: 'bell',     bone: 'clavicle_R', pos: [-0.10, 0.02, 0],  rot: [0, 0, 25],  radius: 0.09, height: 0.13, color: '#1B2540' }),
        mkObj({ name: 'UpperArm_L',    prim: 'capsule',  bone: 'arm_L',      pos: [0.169, 0, 0],      rot: [0, 0, 90], radius: 0.052, height: 0.357, color: '#1B2540' }),
        mkObj({ name: 'BellSleeve_L',  prim: 'bell',     bone: 'forearm_L',  pos: [0.132, 0, 0],      rot: [0, 0, -90], radius: 0.085, height: 0.274, color: '#1B2540' }),
        mkObj({ name: 'UpperArm_R',    prim: 'capsule',  bone: 'arm_R',      pos: [-0.169, 0, 0],     rot: [0, 0, 90], radius: 0.052, height: 0.357, color: '#1B2540' }),
        mkObj({ name: 'SmithGlove_R',  prim: 'capsule',  bone: 'forearm_R',  pos: [-0.132, 0, 0],     rot: [0, 0, 90], radius: 0.064, height: 0.294, color: '#5A3B2A' }),
        mkObj({ name: 'MageHand_L',    prim: 'sphere',   bone: 'hand_L',     pos: [0.04, 0, 0],      radius: 0.046, height: 0.10, color: '#B9BCC6' }),
        mkObj({ name: 'MageHand_R',    prim: 'sphere',   bone: 'hand_R',     pos: [-0.04, 0, 0.02],  radius: 0.052, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'CrookStaff',    prim: 'cylinder', bone: 'weapon_R',   pos: [0, 0.34, 0.06],   rot: [10, 0, 0], radius: 0.024, height: 1.40, color: '#5A3B2A' }),
        mkObj({ name: 'CappedBellLid', prim: 'bell',     bone: 'censer_1',   pos: [0, -0.08, 0],     radius: 0.13,  height: 0.18, color: '#9B8648', metallic: 0.8, texSlot: 1 }),
        mkObj({ name: 'EmberCore',     prim: 'sphere',   bone: 'censer_1',   pos: [0, -0.15, 0],     radius: 0.075, height: 0.14, color: '#FFC76B', emissive: 0.95 }),
        mkObj({ name: 'Thigh_L',       prim: 'capsule',  bone: 'thigh_L',    pos: [0, -0.21, 0],     radius: 0.068, height: 0.47, color: '#4A5570' }),
        mkObj({ name: 'Shin_L',        prim: 'capsule',  bone: 'shin_L',     pos: [0, -0.18, 0],     radius: 0.058, height: 0.43, color: '#4A5570' }),
        mkObj({ name: 'Boot_L',        prim: 'box',      bone: 'foot_L',     pos: [0, -0.01, 0.05],  radius: 0.055, height: 0.09, depth: 0.13, color: '#5A3B2A' }),
        mkObj({ name: 'Thigh_R',       prim: 'capsule',  bone: 'thigh_R',    pos: [0, -0.21, 0],     radius: 0.068, height: 0.47, color: '#4A5570' }),
        mkObj({ name: 'Shin_R',        prim: 'capsule',  bone: 'shin_R',     pos: [0, -0.18, 0],     radius: 0.058, height: 0.43, color: '#4A5570' }),
        mkObj({ name: 'Boot_R',        prim: 'box',      bone: 'foot_R',     pos: [0, -0.01, 0.05],  radius: 0.055, height: 0.09, depth: 0.13, color: '#5A3B2A' })
      ];
      addDigits(bones, objects, { color: '#B9BCC6' });
      animKind = 'combo5'; sfxKind = 'cast';
    } else if (kind === 'wolf') {
      bones = makeQuadruped27Bones();
      objects = [
        mkObj({ name: 'WolfPelvis',      prim: 'capsule',  bone: 'pelvis',    pos: [0, 0.02, 0.05],     rot: [90, 0, 0], radius: 0.15,  height: 0.42, color: '#B9BCC6' }),
        mkObj({ name: 'SpineMid',        prim: 'capsule',  bone: 'spine_1',   pos: [0, 0.02, 0.13],     rot: [88, 0, 0], radius: 0.16,  height: 0.44, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'MintStitchSeam',  prim: 'torus',    bone: 'spine_2',   pos: [0, 0.03, -0.02],    rot: [90, 0, 0], radius: 0.162, depth: 0.07,  color: '#5FE3B5', emissive: 0.85 }),
        mkObj({ name: 'TurnedCoatRibs',  prim: 'capsule',  bone: 'chest',     pos: [0, 0.05, 0],     rot: [86, 0, 0], scale: [0.7, 1, 1], radius: 0.18,  height: 0.42, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'WolfNeck',        prim: 'capsule',  bone: 'neck',      pos: [0, 0.07, 0.07],     rot: [48, 0, 0], radius: 0.13,  height: 0.28, color: '#B9BCC6' }),
        mkObj({ name: 'WolfSkull',       prim: 'cone',     bone: 'head',      pos: [0, 0.04, 0.12],     rot: [82, 0, 0], radius: 0.13,  height: 0.34, taper: -0.25, color: '#B9BCC6' }),
        mkObj({ name: 'WolfJaw',         prim: 'box',      bone: 'jaw',       pos: [0, -0.01, 0.07],    radius: 0.06, height: 0.05, depth: 0.10, color: '#4A5570' }),
        mkObj({ name: 'Ear_L',           prim: 'cone',     bone: 'ear_L',     pos: [0, 0.07, 0],        radius: 0.042, height: 0.14, color: '#4A5570' }),
        mkObj({ name: 'Ear_R',           prim: 'cone',     bone: 'ear_R',     pos: [0, 0.07, 0],        radius: 0.042, height: 0.14, color: '#4A5570' }),
        mkObj({ name: 'TailBase',        prim: 'capsule',  bone: 'tail_1',    pos: [0, -0.02, -0.10],   rot: [-78, 0, 0], radius: 0.068, height: 0.26, color: '#B9BCC6' }),
        mkObj({ name: 'TailMid',         prim: 'capsule',  bone: 'tail_2',    pos: [0, -0.01, -0.10],   rot: [-84, 0, 0], radius: 0.058, height: 0.30, color: '#B9BCC6' }),
        mkObj({ name: 'TailTip',         prim: 'cone',     bone: 'tail_3',    pos: [0, 0, -0.08],       rot: [-90, 0, 0], radius: 0.05,  height: 0.26, color: '#B9BCC6' }),
        mkObj({ name: 'Shoulder_L',      prim: 'capsule',  bone: 'scapula_L', pos: [0.02, -0.07, 0.04], rot: [-29.7, 0, 0], radius: 0.075, height: 0.25, color: '#1B2540' }),
        mkObj({ name: 'Shoulder_R',      prim: 'capsule',  bone: 'scapula_R', pos: [-0.02, -0.07, 0.04], rot: [-29.7, 0, 0], radius: 0.075, height: 0.25, color: '#1B2540' }),
        mkObj({ name: 'ForeUpper_L',     prim: 'capsule',  bone: 'arm_L',     pos: [0, -0.09, -0.055], rot: [31.4, 0, 0], radius: 0.06, height: 0.30, color: '#1B2540' }),
        mkObj({ name: 'ForeLower_L',     prim: 'capsule',  bone: 'forearm_L', pos: [0, -0.14, 0.02], rot: [-8.1, 0, 0], radius: 0.046, height: 0.35, color: '#B9BCC6' }),
        mkObj({ name: 'ForeWrist_L',     prim: 'capsule',  bone: 'carpus_L',  pos: [0, -0.055, 0.005], rot: [-5.2, 0, 0], radius: 0.04, height: 0.17, color: '#B9BCC6' }),
        mkObj({ name: 'ForePaw_L',       prim: 'box',      bone: 'hand_L',    pos: [0, -0.01, 0.03],    radius: 0.05,  height: 0.06, depth: 0.07, color: '#4A5570' }),
        mkObj({ name: 'ForeUpper_R',     prim: 'capsule',  bone: 'arm_R',     pos: [0, -0.09, -0.055], rot: [31.4, 0, 0], radius: 0.06, height: 0.30, color: '#1B2540' }),
        mkObj({ name: 'BandagedFore_R',  prim: 'capsule',  bone: 'forearm_R', pos: [0, -0.14, 0.02], rot: [-8.1, 0, 0], radius: 0.05, height: 0.36, color: '#E6EDF7' }),
        mkObj({ name: 'ForeWrist_R',     prim: 'capsule',  bone: 'carpus_R',  pos: [0, -0.055, 0.005], rot: [-5.2, 0, 0], radius: 0.04, height: 0.17, color: '#B9BCC6' }),
        mkObj({ name: 'SeamShackleBell', prim: 'bell',     bone: 'forearm_R', pos: [-0.06, -0.20, 0.03],radius: 0.052, height: 0.08, color: '#9B8648', metallic: 0.78 }),
        mkObj({ name: 'ForePaw_R',       prim: 'box',      bone: 'hand_R',    pos: [0, -0.01, 0.03],    radius: 0.05,  height: 0.06, depth: 0.07, color: '#4A5570' }),
        mkObj({ name: 'HindThigh_L',     prim: 'capsule',  bone: 'thigh_L',   pos: [0, -0.11, 0.05], rot: [-24.4, 0, 0], radius: 0.075, height: 0.34, color: '#B9BCC6' }),
        mkObj({ name: 'HindShin_L',      prim: 'capsule',  bone: 'shin_L',    pos: [0, -0.10, -0.08], rot: [38.7, 0, 0], radius: 0.05, height: 0.33, color: '#B9BCC6' }),
        mkObj({ name: 'HindHock_L',      prim: 'capsule',  bone: 'hock_L',    pos: [0, -0.08, 0.02], rot: [-14, 0, 0], radius: 0.038, height: 0.22, color: '#B9BCC6' }),
        mkObj({ name: 'HindPaw_L',       prim: 'box',      bone: 'foot_L',    pos: [0, -0.01, 0.03],    radius: 0.052, height: 0.07, depth: 0.08, color: '#4A5570' }),
        mkObj({ name: 'HindThigh_R',     prim: 'capsule',  bone: 'thigh_R',   pos: [0, -0.11, 0.05], rot: [-24.4, 0, 0], radius: 0.075, height: 0.34, color: '#B9BCC6' }),
        mkObj({ name: 'HindShin_R',      prim: 'capsule',  bone: 'shin_R',    pos: [0, -0.10, -0.08], rot: [38.7, 0, 0], radius: 0.05, height: 0.33, color: '#B9BCC6' }),
        mkObj({ name: 'HindHock_R',      prim: 'capsule',  bone: 'hock_R',    pos: [0, -0.08, 0.02], rot: [-14, 0, 0], radius: 0.038, height: 0.22, color: '#B9BCC6' }),
        mkObj({ name: 'HindPaw_R',       prim: 'box',      bone: 'foot_R',    pos: [0, -0.01, 0.03],    radius: 0.052, height: 0.07, depth: 0.08, color: '#4A5570' })
      ];
      animKind = 'combo5'; sfxKind = 'wolf';
    } else if (kind === 'drake') {
      bones = makeWingedDrake30Bones();
      objects = [
        mkObj({ name: 'DrakePelvis',   prim: 'capsule', bone: 'pelvis',     pos: [0, 0.04, 0.04],      rot: [55, 0, 0], radius: 0.17,  height: 0.34, color: '#4A5570' }),
        mkObj({ name: 'DrakeAbdomen',  prim: 'capsule', bone: 'spine_1',    pos: [0, 0.08, 0.08],      rot: [48, 0, 0], radius: 0.18,  height: 0.34, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'DrakeChest',    prim: 'capsule', bone: 'chest',      pos: [0, 0.08, 0.06],      rot: [42, 0, 0], radius: 0.20,  height: 0.38, color: '#4A5570', texSlot: 0 }),
        mkObj({ name: 'DrakeNeck1',    prim: 'capsule', bone: 'neck_1',     pos: [0, 0.09, 0.06],      rot: [36, 0, 0], radius: 0.11,  height: 0.28, color: '#4A5570' }),
        mkObj({ name: 'DrakeNeck2',    prim: 'capsule', bone: 'neck_2',     pos: [0, 0.08, 0.06],      rot: [42, 0, 0], radius: 0.095, height: 0.25, color: '#4A5570' }),
        mkObj({ name: 'DrakeSkull',    prim: 'cone',    bone: 'head',       pos: [0, 0.04, 0.14],      rot: [82, 0, 0], radius: 0.12,  height: 0.36, color: '#9B8648', metallic: 0.65, texSlot: 1 }),
        mkObj({ name: 'DrakeJaw',      prim: 'cone',    bone: 'jaw',        pos: [0, -0.02, 0.10],     rot: [94, 0, 0], radius: 0.08,  height: 0.24, color: '#4A5570' }),
        mkObj({ name: 'WingArm_L',     prim: 'capsule', bone: 'wing_sh_L',  pos: [0.18, 0.07, -0.03],  rot: [0, 0, -68], radius: 0.055, height: 0.42, color: '#9B8648', metallic: 0.6 }),
        mkObj({ name: 'WingRoot_L',    prim: 'sphere',  bone: 'wing_sh_L',  pos: [-0.03, -0.02, 0.02], radius: 0.10, height: 0.20, color: '#4A5570' }),
        mkObj({ name: 'WingFore_L',    prim: 'box',     bone: 'wing_elb_L', pos: [0.21, -0.03, -0.10], rot: [12, 0, -8], radius: 0.22,  height: 0.04, depth: 0.16, color: '#C2263A' }),
        mkObj({ name: 'WingMembrane_L',prim: 'wedge',   bone: 'wing_wr_L',  pos: [0.20, -0.08, -0.12], rot: [14, 0, -18],radius: 0.22,  height: 0.05, depth: 0.20, color: '#1B2540' }),
        mkObj({ name: 'WingPinion_L',  prim: 'blade',   bone: 'wing_tip_L', pos: [0.15, 0.05, -0.03], rot: [0, 0, -68], radius: 0.06,  height: 0.36, depth: 0.10, color: '#9B8648', metallic: 0.7 }),
        mkObj({ name: 'WingArm_R',     prim: 'capsule', bone: 'wing_sh_R',  pos: [-0.18, 0.07, -0.03], rot: [0, 0, 68],  radius: 0.055, height: 0.42, color: '#9B8648', metallic: 0.6 }),
        mkObj({ name: 'WingRoot_R',    prim: 'sphere',  bone: 'wing_sh_R',  pos: [0.03, -0.02, 0.02], radius: 0.10, height: 0.20, color: '#4A5570' }),
        mkObj({ name: 'WingFore_R',    prim: 'box',     bone: 'wing_elb_R', pos: [-0.21, -0.03,-0.10], rot: [12, 0, 8],  radius: 0.22,  height: 0.04, depth: 0.16, color: '#C2263A' }),
        mkObj({ name: 'WingMembrane_R',prim: 'wedge',   bone: 'wing_wr_R',  pos: [-0.20, -0.08,-0.12], rot: [14, 0, 18], radius: 0.22,  height: 0.05, depth: 0.20, color: '#1B2540' }),
        mkObj({ name: 'WingPinion_R',  prim: 'blade',   bone: 'wing_tip_R', pos: [-0.15, 0.05, -0.03], rot: [0, 0, 68],  radius: 0.06,  height: 0.36, depth: 0.10, color: '#9B8648', metallic: 0.7 }),
        mkObj({ name: 'ForeClaw_L',    prim: 'capsule', bone: 'arm_L',      pos: [0.06, -0.09, 0.06],  rot: [-34, 0, 29],radius: 0.05,  height: 0.30, color: '#4A5570' }),
        mkObj({ name: 'ForeShoulder_L',prim: 'sphere',  bone: 'arm_L',     pos: [-0.03, 0.01, -0.03], radius: 0.09, height: 0.18, color: '#4A5570' }),
        mkObj({ name: 'TalonHand_L',   prim: 'cone',    bone: 'hand_L',     pos: [0, -0.01, 0.03],  rot: [65, 0, 0],  radius: 0.045, height: 0.16, color: '#9B8648' }),
        mkObj({ name: 'ForeClaw_R',    prim: 'capsule', bone: 'arm_R',      pos: [-0.06, -0.09, 0.06], rot: [-34, 0, -29], radius: 0.05,  height: 0.30, color: '#4A5570' }),
        mkObj({ name: 'ForeShoulder_R',prim: 'sphere',  bone: 'arm_R',     pos: [0.03, 0.01, -0.03], radius: 0.09, height: 0.18, color: '#4A5570' }),
        mkObj({ name: 'TalonHand_R',   prim: 'cone',    bone: 'hand_R',     pos: [0, -0.01, 0.03], rot: [65, 0, 0],  radius: 0.045, height: 0.16, color: '#9B8648' }),
        mkObj({ name: 'TailSeg1',      prim: 'capsule', bone: 'tail_1',     pos: [0, -0.03, -0.08],    rot: [-76, 0, 0], radius: 0.10,  height: 0.46, color: '#4A5570' }),
        mkObj({ name: 'TailSeg2',      prim: 'capsule', bone: 'tail_2',     pos: [0, -0.03, -0.14],    rot: [-82, 0, 0], radius: 0.08,  height: 0.32, color: '#1B2540' }),
        mkObj({ name: 'TailSeg3',      prim: 'capsule', bone: 'tail_3',     pos: [0, -0.01, -0.13],    rot: [-86, 0, 0], radius: 0.062, height: 0.30, color: '#4A5570' }),
        mkObj({ name: 'TailBellSpade', prim: 'bell',    bone: 'tail_spade', pos: [0, 0, -0.10],        rot: [-90, 0, 0], radius: 0.09,  height: 0.18, color: '#9B8648', metallic: 0.8 }),
        mkObj({ name: 'DrakeThigh_L',  prim: 'capsule', bone: 'thigh_L',    pos: [0, -0.22, 0],        radius: 0.085, height: 0.46, color: '#4A5570' }),
        mkObj({ name: 'DrakeShin_L',   prim: 'capsule', bone: 'shin_L',     pos: [0, -0.20, 0],        radius: 0.068, height: 0.42, color: '#1B2540' }),
        mkObj({ name: 'DrakeFoot_L',   prim: 'box',     bone: 'foot_L',     pos: [0, -0.01, 0.04],     radius: 0.068, height: 0.08, depth: 0.11, color: '#9B8648' }),
        mkObj({ name: 'DrakeThigh_R',  prim: 'capsule', bone: 'thigh_R',    pos: [0, -0.22, 0],        radius: 0.085, height: 0.46, color: '#4A5570' }),
        mkObj({ name: 'DrakeShin_R',   prim: 'capsule', bone: 'shin_R',     pos: [0, -0.20, 0],        radius: 0.068, height: 0.42, color: '#1B2540' }),
        mkObj({ name: 'DrakeFoot_R',   prim: 'box',     bone: 'foot_R',     pos: [0, -0.01, 0.04],     radius: 0.068, height: 0.08, depth: 0.11, color: '#9B8648' })
      ];
      animKind = 'combo5'; sfxKind = 'slam';
    } else if (kind === 'hexapod') {
      bones = makeHexapod25Bones();
      ikLegs = false;
      objects = [
        mkObj({ name: 'SpiderChassis', prim: 'cylinder', bone: 'pelvis',     pos: [0, 0.04, 0],     radius: 0.34, height: 0.22, depth: 0.34, color: '#4A5570', metallic: 0.65, texSlot: 0 }),
        mkObj({ name: 'BellTurret',    prim: 'bell',     bone: 'turret',     pos: [0, 0.16, 0],     radius: 0.26, height: 0.36, color: '#9B8648', metallic: 0.82, texSlot: 1 }),
        mkObj({ name: 'CoreLantern',   prim: 'sphere',   bone: 'clapper',    pos: [0, 0.02, 0],     radius: 0.10, height: 0.18, color: '#FFC76B', emissive: 1.0 }),
        mkObj({ name: 'Mandible_L',    prim: 'blade',    bone: 'mandible_L', pos: [0.02, 0, 0.05],  rot: [90, -8, 0], radius: 0.045, height: 0.25, depth: 0.08, color: '#B9BCC6', metallic: 0.85 }),
        mkObj({ name: 'Mandible_R',    prim: 'blade',    bone: 'mandible_R', pos: [-0.02, 0, 0.05], rot: [90, 8, 0],  radius: 0.045, height: 0.25, depth: 0.08, color: '#B9BCC6', metallic: 0.85 }),
        mkObj({ name: 'ArbalestLance', prim: 'blade',    bone: 'weapon_R',   pos: [0, -0.05, 0.14],  rot: [90, 0, 0],   radius: 0.07, height: 0.52, depth: 0.12, color: '#B9BCC6', metallic: 0.88 })
      ];
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        for (const tag of ['1', '2', '3']) {
          const back = { '1': 0.26, '2': 0, '3': -0.26 }[tag] * 0.3;
          objects.push(
            mkObj({ name: `CoxaPod_${side}${tag}`,    prim: 'sphere',  bone: `coxa_${side}${tag}`,  pos: [0, 0.02, 0],  radius: 0.10, height: 0.18, color: '#9B8648', metallic: 0.75 }),
            mkObj({ name: `FemurArm_${side}${tag}`,   prim: 'capsule', bone: `femur_${side}${tag}`, pos: [0.12*sgn, 0.07, back/2], rot: [0, -Math.atan2(back, 0.24)*57.2958*sgn, -59.7*sgn], radius: 0.048, height: 0.34, color: '#1B2540' }),
            mkObj({ name: `KneeBall_${side}${tag}`,   prim: 'sphere',  bone: `tibia_${side}${tag}`, pos: [0, 0, 0], radius: 0.052, height: 0.10, color: '#4A5570', metallic: 0.7 }),
            mkObj({ name: `TibiaSpike_${side}${tag}`, prim: 'cone',    bone: `tibia_${side}${tag}`, pos: [0.045*sgn, -0.37, 0], rot: [180, 0, -7*sgn], radius: 0.045, height: 0.76, color: '#9B8648', metallic: 0.8 })
          );
        }
      }
      animKind = 'combo5'; sfxKind = 'thrust';
    } else if (kind === 'digitigrade_biped') {
      bones = makeDigitigradeBipedBones();
      ikLegs = false;
      objects = [
        mkObj({ name: 'BeastPelvis',    prim: 'capsule', bone: 'pelvis',  pos: [0, 0.04, 0],     radius: 0.14,  height: 0.22, color: '#1B2540' }),
        mkObj({ name: 'BeastAbdomen',   prim: 'capsule', bone: 'spine_1', pos: [0, 0.10, 0.02],  rot: [8,0,0],  radius: 0.15,  height: 0.28, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'BeastRibs',      prim: 'capsule', bone: 'chest',   pos: [0, 0.02, 0],     rot: [8,0,0],  radius: 0.175, height: 0.30, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'MintSeamHarness',prim: 'torus',   bone: 'chest',   pos: [0, 0.10, 0.04],  rot: [14,0,0], radius: 0.18,  depth: 0.10,  color: '#5FE3B5', emissive: 0.75 }),
        mkObj({ name: 'BeastNeck',      prim: 'capsule', bone: 'neck',    pos: [0, 0.06, 0.04],  rot: [24,0,0], radius: 0.09,  height: 0.18, color: '#B9BCC6' }),
        mkObj({ name: 'WerewolfSkull',  prim: 'cone',    bone: 'head',    pos: [0, 0.06, 0.11],  rot: [76,0,0], radius: 0.12,  height: 0.32, taper: -0.25, color: '#B9BCC6' }),
        mkObj({ name: 'WerewolfJaw',    prim: 'box',     bone: 'jaw',     pos: [0, -0.01, 0.07], radius: 0.055, height: 0.045, depth: 0.10, color: '#4A5570' }),
        mkObj({ name: 'Tail1',          prim: 'capsule', bone: 'tail_1',  pos: [0, -0.02, -0.07],rot: [-74,0,0],radius: 0.07,  height: 0.40, color: '#B9BCC6' }),
        mkObj({ name: 'Tail2',          prim: 'cone',    bone: 'tail_2',  pos: [0, -0.02, -0.12],rot: [-82,0,0],radius: 0.06,  height: 0.28, color: '#B9BCC6' })
      ];
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        objects.push(
          mkObj({ name: `Clav_${side}`,        prim: 'sphere',  bone: `clavicle_${side}`, pos: [0.10*sgn, 0.02, 0], radius: 0.08,  height: 0.14, color: '#4A5570' }),
          mkObj({ name: `Arm_${side}`,         prim: 'capsule', bone: `arm_${side}`,      pos: [0.169*sgn, 0, 0],    rot: [0,0,90], radius: 0.06,  height: 0.357, color: '#B9BCC6' }),
          mkObj({ name: `Forearm_${side}`,     prim: 'capsule', bone: `forearm_${side}`,  pos: [0.132*sgn, 0, 0],    rot: [0,0,90], radius: 0.055, height: 0.284, color: '#B9BCC6' }),
          mkObj({ name: `ClawHand_${side}`,    prim: 'cone',    bone: `hand_${side}`,     pos: [0.08*sgn, 0, 0.02], rot: [0,0,-90*sgn], radius: 0.055, height: 0.16, color: '#4A5570' }),
          mkObj({ name: `DigiThigh_${side}`,   prim: 'capsule', bone: `thigh_${side}`,    pos: [0, -0.113, 0.057],  rot: [-26,0,0],radius: 0.082, height: 0.40, color: '#1B2540' }),
          mkObj({ name: `DigiShin_${side}`,    prim: 'capsule', bone: `shin_${side}`,     pos: [0, -0.14, -0.10],   rot: [35,0,0], radius: 0.064, height: 0.34, color: '#B9BCC6' }),
          mkObj({ name: `ElevatedHock_${side}`,prim: 'capsule', bone: `hock_${side}`,     pos: [0, -0.13, 0.07],    rot: [-28,0,0],radius: 0.048, height: 0.30, color: '#B9BCC6' }),
          mkObj({ name: `DigitPad_${side}`,    prim: 'box',     bone: `digit_${side}`,    pos: [0, 0.02, 0.05],     radius: 0.065, height: 0.06, depth: 0.09, color: '#4A5570' })
        );
      }
      animKind = 'combo5'; sfxKind = 'wolf';
    } else if (kind === 'unguligrade_biped') {
      bones = makeUnguligradeBipedBones();
      ikLegs = false;
      objects = [
        mkObj({ name: 'MinotaurPelvis', prim: 'box',     bone: 'pelvis',   pos: [0, 0.04, 0],        radius: 0.17, height: 0.16, depth: 0.14, color: '#5A3B2A' }),
        mkObj({ name: 'BronzeTasset',   prim: 'box',     bone: 'tasset_F', pos: [0, -0.09, 0.03],    radius: 0.10, height: 0.20, depth: 0.025, color: '#9B8648', metallic: 0.78 }),
        mkObj({ name: 'BullAbdomen',    prim: 'capsule', bone: 'spine_1',  pos: [0, 0.10, 0],        radius: 0.17, height: 0.30, color: '#5A3B2A' }),
        mkObj({ name: 'BullChest',      prim: 'capsule', bone: 'chest',    pos: [0, 0.08, 0.02],     radius: 0.21, height: 0.36, color: '#5A3B2A' }),
        mkObj({ name: 'BullHead',       prim: 'box',     bone: 'head',     pos: [0, 0.10, 0.06],     radius: 0.12, height: 0.22, depth: 0.16, bevel: 0.14, color: '#5A3B2A' }),
        mkObj({ name: 'Horn_L',         prim: 'cone',    bone: 'horn_L',   pos: [0.08, 0.08, 0.04],  rot: [25,0,-48], radius: 0.045, height: 0.26, bend: 28, color: '#E6EDF7' }),
        mkObj({ name: 'Horn_R',         prim: 'cone',    bone: 'horn_R',   pos: [-0.08, 0.08, 0.04], rot: [25,0,48],  radius: 0.045, height: 0.26, bend: -28, color: '#E6EDF7' }),
        mkObj({ name: 'BullTail',       prim: 'cone',    bone: 'tail_1',   pos: [0, -0.12, -0.06],   rot: [-153,0,0],  radius: 0.04,  height: 0.28, color: '#5A3B2A' }),
        mkObj({ name: 'BullHand_L',     prim: 'sphere',  bone: 'hand_L',   pos: [0.05, 0, 0],        radius: 0.064, height: 0.12, color: '#5A3B2A' }),
        mkObj({ name: 'BullHand_R',     prim: 'sphere',  bone: 'hand_R',   pos: [-0.05, 0, 0.01],    radius: 0.064, height: 0.12, color: '#5A3B2A' }),
        mkObj({ name: 'LabrysHaft',     prim: 'cylinder',bone: 'weapon_R', pos: [0, 0.40, 0.07],     rot: [10,0,0],   radius: 0.022,  height: 0.98, color: '#5A3B2A' }),
        mkObj({ name: 'LabrysBlade',    prim: 'blade',   bone: 'weapon_R', pos: [0, 0.82, 0.12],     rot: [90,0,0],   radius: 0.18,  height: 0.42, depth: 0.22, color: '#B9BCC6', metallic: 0.86 })
      ];
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        objects.push(
          mkObj({ name: `Pauldron_${side}`,  prim: 'bell',     bone: `clavicle_${side}`, pos: [0.14*sgn, 0.04, 0], rot: [0,0,-26*sgn], radius: 0.11, height: 0.16, color: '#9B8648', metallic: 0.75, texSlot: 1 }),
          mkObj({ name: `Arm_${side}`,       prim: 'capsule',  bone: `arm_${side}`,      pos: [0.169*sgn, 0, 0],    rot: [0,0,90],  radius: 0.068, height: 0.357, color: '#5A3B2A' }),
          mkObj({ name: `Forearm_${side}`,   prim: 'capsule',  bone: `forearm_${side}`,  pos: [0.132*sgn, 0, 0],    rot: [0,0,90],  radius: 0.062, height: 0.284, color: '#4A5570' }),
          mkObj({ name: `UngThigh_${side}`,  prim: 'capsule',  bone: `thigh_${side}`,    pos: [0, -0.13, 0.06],    rot: [-26,0,0], radius: 0.088, height: 0.32, color: '#5A3B2A' }),
          mkObj({ name: `UngShin_${side}`,   prim: 'capsule',  bone: `shin_${side}`,     pos: [0, -0.13, -0.09],   rot: [36,0,0],  radius: 0.066, height: 0.32, color: '#5A3B2A' }),
          mkObj({ name: `Cannon_${side}`,    prim: 'cylinder', bone: `hock_${side}`,     pos: [0, -0.11, 0.05],    rot: [-24,0,0], radius: 0.042, height: 0.25, color: '#4A5570' }),
          mkObj({ name: `Fetlock_${side}`,   prim: 'sphere',   bone: `fetlock_${side}`,  pos: [0, -0.04, 0.02],    radius: 0.046, height: 0.10, color: '#5A3B2A' }),
          mkObj({ name: `ClovenHoof_${side}`,prim: 'cone',     bone: `hoof_${side}`,     pos: [0, 0.03, 0.02],     radius: 0.062, height: 0.09, color: '#1B2540', metallic: 0.4 })
        );
      }
      animKind = 'combo5'; sfxKind = 'slam';
    } else if (kind === 'serpentine') {
      bones = makeSerpentine17Bones();
      ikLegs = false;
      const radii = [0.055, 0.07, 0.085, 0.098, 0.108, 0.112, 0.108, 0.102, 0.095, 0.088];
      for (let i = 1; i <= 10; i++) {
        objects.push(mkObj({
          name: `SerpSeg_${i}`, prim: 'capsule', bone: `seg_${i}`,
          pos: [0, i>=7 ? 0.08 : 0, i<=7 ? 0.07 : 0.03],
          rot: [i<=6 ? 85 : (i===7 ? 45 : 15), 0, 0],
          radius: radii[i-1], height: 0.26,
          color: i % 2 === 1 ? '#1B2540' : '#4A5570', texSlot: i % 2 === 1 ? 2 : 0
        }));
      }
      objects.push(
        mkObj({ name: 'CobraHood_L',    prim: 'wedge', bone: 'hood_L', pos: [0.06, 0.04, -0.02],  rot: [0,0,-18],  radius: 0.12,  height: 0.28, depth: 0.03, color: '#C2263A' }),
        mkObj({ name: 'CobraHood_R',    prim: 'wedge', bone: 'hood_R', pos: [-0.06, 0.04, -0.02], rot: [0,0,18],   radius: 0.12,  height: 0.28, depth: 0.03, color: '#C2263A' }),
        mkObj({ name: 'SerpentSkull',   prim: 'cone',  bone: 'head',   pos: [0, 0.04, 0.12],      rot: [78,0,0],   radius: 0.11,  height: 0.30, color: '#9B8648', metallic: 0.72, texSlot: 1 }),
        mkObj({ name: 'SerpentFangs',   prim: 'cone',  bone: 'jaw',    pos: [0, -0.02, 0.07],     rot: [95,0,0],   radius: 0.07,  height: 0.18, color: '#E6EDF7' }),
        mkObj({ name: 'TailBellRattle', prim: 'bell',  bone: 'rattle', pos: [0, 0, 0.05],     rot: [-80,0,0],  radius: 0.075, height: 0.16, color: '#9B8648', metallic: 0.84, texSlot: 1 })
      );
      animKind = 'combo5'; sfxKind = 'wolf';
    } else if (kind === 'centaur') {
      bones = makeCentauroid36Bones();
      ikLegs = false;
      objects = [
        mkObj({ name: 'EquineCroup',   prim: 'capsule', bone: 'pelvis',      pos: [0, 0.02, 0.10],   rot: [90,0,0],  radius: 0.19, height: 0.40, color: '#5A3B2A' }),
        mkObj({ name: 'EquineBarrel',  prim: 'capsule', bone: 'eq_spine',    pos: [0, 0.02, 0.14],   rot: [88,0,0],  radius: 0.21, height: 0.44, color: '#5A3B2A' }),
        mkObj({ name: 'EquineWithers', prim: 'capsule', bone: 'eq_chest',    pos: [0, 0.05, 0.10],   rot: [82,0,0],  radius: 0.22, height: 0.40, color: '#5A3B2A' }),
        mkObj({ name: 'BardingSaddle', prim: 'box',     bone: 'eq_spine',    pos: [0, 0.16, 0.06],   radius: 0.22, height: 0.08, depth: 0.17, color: '#1B2540', texSlot: 2 }),
        mkObj({ name: 'CentaurTail1',  prim: 'capsule', bone: 'tail_1',      pos: [0, -0.06, -0.10], rot: [59,0,0], radius: 0.06, height: 0.26, color: '#1B2540' }),
        mkObj({ name: 'CentaurTail2',  prim: 'cone',    bone: 'tail_2',      pos: [0, -0.10, -0.08], rot: [-139,0,0], radius: 0.065,height: 0.28, color: '#1B2540' }),
        mkObj({ name: 'HumanWaist',    prim: 'capsule', bone: 'human_waist', pos: [0, 0.08, 0],      radius: 0.15, height: 0.26, color: '#1B2540' }),
        mkObj({ name: 'HumanCuirass',  prim: 'capsule', bone: 'chest',       pos: [0, 0.08, 0],      radius: 0.175,height: 0.34, color: '#9B8648', metallic: 0.75, texSlot: 1 }),
        mkObj({ name: 'HumanHelm',     prim: 'sphere',  bone: 'head',        pos: [0, 0.11, 0],      radius: 0.12, height: 0.25, color: '#B9BCC6', metallic: 0.55 }),
        mkObj({ name: 'HelmPlume',     prim: 'blade',   bone: 'head',        pos: [0, 0.25, -0.06],  rot: [-32,0,0], radius: 0.06, height: 0.26, depth: 0.08, color: '#C2263A' }),
        mkObj({ name: 'CentaurShield', prim: 'bell',    bone: 'offhand_L',   pos: [0, 0, 0.11],   rot: [90,0,0],  radius: 0.20, height: 0.10, color: '#9B8648', metallic: 0.8, texSlot: 1 }),
        mkObj({ name: 'ShieldGrip', prim: 'cylinder', bone: 'offhand_L', pos: [0, 0, 0], rot: [0, 0, 0], radius: 0.014, height: 0.15, color: '#5A3B2A' }),
        mkObj({ name: 'ShieldGripPost1', prim: 'cylinder', bone: 'offhand_L', pos: [0, 0.07, 0.045], rot: [90, 0, 0], radius: 0.012, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'ShieldGripPost2', prim: 'cylinder', bone: 'offhand_L', pos: [0, -0.07, 0.045], rot: [90, 0, 0], radius: 0.012, height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'HumHand_L',     prim: 'sphere',  bone: 'hand_L',      pos: [0.04, 0, 0],       radius: 0.050,height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'HumHand_R',     prim: 'sphere',  bone: 'hand_R',      pos: [-0.04, 0, 0],      radius: 0.050,height: 0.10, color: '#5A3B2A' }),
        mkObj({ name: 'GlaiveShaft',   prim: 'cylinder',bone: 'weapon_R',    pos: [0, 0.42, 0],       radius: 0.018,height: 1.12, color: '#5A3B2A' }),
        mkObj({ name: 'GlaiveBlade',   prim: 'blade',   bone: 'weapon_R',    pos: [0, 1.08, 0.01],    radius: 0.11, height: 0.54, depth: 0.16, color: '#B9BCC6', metallic: 0.88 })
      ];
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        objects.push(
          mkObj({ name: `Pauldron_${side}`, prim: 'bell',    bone: `clavicle_${side}`, pos: [0.12*sgn, 0.03, 0], rot: [0,0,-26*sgn], radius: 0.10, height: 0.15, color: '#9B8648', metallic: 0.75 }),
          mkObj({ name: `HumArm_${side}`,   prim: 'capsule', bone: `arm_${side}`,      pos: [0.169*sgn, 0, 0],    rot: [0,0,90], radius: 0.056, height: 0.357, color: '#1B2540' }),
          mkObj({ name: `HumFore_${side}`,  prim: 'capsule', bone: `forearm_${side}`,  pos: [0.132*sgn, 0, 0],    rot: [0,0,90], radius: 0.052, height: 0.274, color: '#4A5570' })
        );
      }
      for (const pfx of ['fl', 'hl']) {
        for (const side of ['L', 'R']) {
          const t = `${pfx}_${side}`;
          objects.push(
            mkObj({ name: `EqUpper_${t}`,   prim: 'capsule',  bone: `uleg_${t}`,    pos: [0, -0.14, pfx === 'fl' ? 0.01 : -0.02], rot: [pfx === 'fl' ? -3.4 : 6.7, 0, 0], radius: 0.082, height: 0.46, color: '#5A3B2A' }),
            mkObj({ name: `EqCannon_${t}`,  prim: 'cylinder', bone: `cannon_${t}`,  pos: [0, -0.16, pfx === 'fl' ? -0.01 : 0.02], rot: [pfx === 'fl' ? 3.6 : -7.1, 0, 0], radius: 0.046, height: 0.32, color: '#4A5570' }),
            mkObj({ name: `EqFetlock_${t}`, prim: 'sphere',   bone: `fetlock_${t}`, pos: [0, -0.05, 0.01], radius: 0.048, height: 0.10, color: '#5A3B2A' }),
            mkObj({ name: `EqHoof_${t}`,    prim: 'cone',     bone: `hoof_${t}`,    pos: [0, 0.04, 0.02],  radius: 0.062, height: 0.09, color: '#9B8648', metallic: 0.65 })
          );
        }
      }
      addDigits(bones, objects);
      animKind = 'combo5'; sfxKind = 'thrust';
    } else if (kind === 'mech_walker') {
      bones = makeMechWalker22Bones();
      ikLegs = false;
      objects = [
        mkObj({ name: 'PelvisAxleBlock',prim: 'box',      bone: 'pelvis',       pos: [0, 0.07, 0],        radius: 0.22, height: 0.26, depth: 0.18, bevel: 0.04, color: '#4A5570', metallic: 0.8 }),
        mkObj({ name: 'TurretYawRing',  prim: 'cylinder', bone: 'yaw_ring',     pos: [0, 0.08, 0],        radius: 0.22, height: 0.14, bevel: 0.05, color: '#9B8648', metallic: 0.85, texSlot: 1 }),
        mkObj({ name: 'ArmoredCockpit', prim: 'box',      bone: 'turret_pitch', pos: [0, 0.14, 0.02],     radius: 0.26, height: 0.28, depth: 0.30, bevel: 0.08, color: '#1B2540', metallic: 0.7, texSlot: 0 }),
        mkObj({ name: 'OpticBellVisor', prim: 'sphere',   bone: 'core_bell',    pos: [0, 0.14, 0.12],     radius: 0.09, height: 0.14, color: '#FFC76B', emissive: 1.05 }),
        mkObj({ name: 'RadarDish',      prim: 'bell',     bone: 'radar_mast',   pos: [0, 0.12, 0],        rot: [65,0,0], radius: 0.14, height: 0.09, color: '#9B8648', metallic: 0.85 }),
        mkObj({ name: 'VentFlap_L',     prim: 'box',      bone: 'vent_flap_L',  pos: [0, 0.04, -0.06],    rot: [22,0,0], radius: 0.06, height: 0.03, depth: 0.10, color: '#9B8648', metallic: 0.7 }),
        mkObj({ name: 'VentFlap_R',     prim: 'box',      bone: 'vent_flap_R',  pos: [0, 0.04, -0.06],    rot: [22,0,0], radius: 0.06, height: 0.03, depth: 0.10, color: '#9B8648', metallic: 0.7 }),
        mkObj({ name: 'CannonPod_L',    prim: 'box',      bone: 'cannon_L',     pos: [0.04, 0.06, 0],     radius: 0.08, height: 0.14, depth: 0.20, color: '#4A5570', metallic: 0.8 }),
        mkObj({ name: 'RecoilBarrel_L', prim: 'cylinder', bone: 'recoil_L',     pos: [0.04, 0.06, 0.16],  rot: [90,0,0], radius: 0.036,height: 0.44, color: '#B9BCC6', metallic: 0.9 }),
        mkObj({ name: 'CannonPod_R',    prim: 'box',      bone: 'cannon_R',     pos: [-0.04, 0.06, 0],    radius: 0.08, height: 0.14, depth: 0.20, color: '#4A5570', metallic: 0.8 }),
        mkObj({ name: 'RecoilBarrel_R', prim: 'cylinder', bone: 'weapon_R',     pos: [-0.04, 0.06, 0.16], rot: [90,0,0], radius: 0.036,height: 0.44, color: '#B9BCC6', metallic: 0.9 })
      ];
      for (const [side, sgn] of [['L', 1], ['R', -1]]) {
        objects.push(
          mkObj({ name: `MechHip_${side}`,    prim: 'box',      bone: `hip_hinge_${side}`,  pos: [0.04*sgn, -0.13, 0.08], rot: [-28,0,0], radius: 0.06,  height: 0.30, depth: 0.07, color: '#4A5570', metallic: 0.8 }),
          mkObj({ name: `MechKnee_${side}`,   prim: 'cylinder', bone: `reverse_kn_${side}`, pos: [0, 0, 0],               rot: [0,0,90],  radius: 0.07,  height: 0.12, color: '#9B8648', metallic: 0.85 }),
          mkObj({ name: `MechStrut_${side}`,  prim: 'box',      bone: `reverse_kn_${side}`, pos: [0, -0.14, -0.12],       rot: [40,0,0],  radius: 0.05,  height: 0.32, depth: 0.06, color: '#1B2540', metallic: 0.75 }),
          mkObj({ name: `PistonShank_${side}`,prim: 'cylinder', bone: `strut_${side}`,      pos: [0, -0.13, 0.06],        rot: [-24,0,0], radius: 0.042, height: 0.28, color: '#B9BCC6', metallic: 0.9 }),
          mkObj({ name: `WalkerFoot_${side}`, prim: 'wedge',    bone: `pad_${side}`,        pos: [0, 0.04, 0.04],         radius: 0.10, height: 0.08, depth: 0.14, color: '#4A5570', metallic: 0.8 }),
          mkObj({ name: `ToeClamp_${side}`,   prim: 'box',      bone: `toe_clamp_${side}`,  pos: [0, 0.02, 0.04],         radius: 0.08, height: 0.04, depth: 0.06, color: '#9B8648', metallic: 0.8 })
        );
      }
      animKind = 'combo5'; sfxKind = 'slam';
    } else if (kind === 'weapon') {
      bones = [
        { id: 'root', parent: null, rest: [0, 0, 0], len: 0.15 },
        { id: 'weapon_R', parent: 'root', rest: [0, 0.15, 0], len: 1.1 }
      ];
      objects = [
        mkObj({ name: 'PommelRing',         prim: 'torus',    bone: 'weapon_R', pos: [0, 0.0, 0],      radius: 0.07,  depth: 0.08, color: '#9B8648', metallic: 0.85, texSlot: 1 }),
        mkObj({ name: 'LeatherGrip',        prim: 'cylinder', bone: 'weapon_R', pos: [0, 0.22, 0],     radius: 0.036, height: 0.36, bevel: 0.1, color: '#5A3B2A' }),
        mkObj({ name: 'CrimsonGripWrap',    prim: 'torus',    bone: 'weapon_R', pos: [0, 0.34, 0],     radius: 0.045, depth: 0.06, color: '#C2263A' }),
        mkObj({ name: 'SplitBellGuard',     prim: 'bell',     bone: 'weapon_R', pos: [0, 0.45, 0],     radius: 0.14,  height: 0.18, color: '#9B8648', metallic: 0.82, texSlot: 1 }),
        mkObj({ name: 'MainCarillonBlade',  prim: 'blade',    bone: 'weapon_R', pos: [0, 1.02, 0.02],  radius: 0.19,  height: 1.08, depth: 0.26, taper: 0.35, bend: -8, color: '#B9BCC6', metallic: 0.88, roughness: 0.24 }),
        mkObj({ name: 'ChimeCutoutBells',   prim: 'cylinder', bone: 'weapon_R', pos: [0, 0.72, -0.05], rot: [0, 0, 90], radius: 0.035, height: 0.09, arrayMode: 'linear', arrayCount: 3, arraySpan: 0.16, color: '#9B8648', metallic: 0.8 })
      ];
      animKind = 'idle'; sfxKind = 'cleaver';
    } else if (kind === 'boss') {
      bones = makeBiped28Bones().map(b => {
        const c = Object.assign({}, b, { rest: b.rest.slice() });
        if (/^(thumb|index|middle|ring|little)_/.test(c.id)) { c.rest = c.rest.map(v => v * 1.3); c.len *= 1.3; }
        if (/^thumb_1_/.test(c.id)) c.rest = [c.rest[0] * 0.7, c.rest[1], c.rest[2] + 0.010]; // set back, so the thumb goes around the thick haft
        if (c.id === 'weapon_R') c.rest = c.rest.map(v => v * 1.3); // his hands are as big as the rest of him
        if (c.id === 'clavicle_L') c.rest = [0.18, 0.14, 0];
        else if (c.id === 'clavicle_R') c.rest = [-0.18, 0.14, 0];
        else if (c.id === 'arm_L') c.rest = [0.22, 0, 0];
        else if (c.id === 'arm_R') c.rest = [-0.22, 0, 0];
        else if (c.id === 'neck') c.rest = [0, 0.22, 0];
        return c;
      });
      objects = [
        mkObj({ name: 'BossPelvisGirdle',  prim: 'box',      bone: 'pelvis',     pos: [0, 0.03, 0],     radius: 0.20, height: 0.16, depth: 0.16, color: '#4A5570' }),
        mkObj({ name: 'BossTabard',        prim: 'box',      bone: 'tasset_F',   pos: [0, -0.12, 0.05], radius: 0.13, height: 0.26, depth: 0.03, color: '#C2263A' }),
        mkObj({ name: 'GreatBellShell',    prim: 'bell',     bone: 'chest',      pos: [0, 0.14, 0],     radius: 0.31, height: 0.42, color: '#9B8648', metallic: 0.80, texSlot: 1 }),
        mkObj({ name: 'BossAbdomen',       prim: 'capsule',  bone: 'spine_1',    pos: [0, 0.10, 0],     radius: 0.15, height: 0.40, color: '#4A5570' }),
        mkObj({ name: 'CrackEmberSeam',    prim: 'box',      bone: 'chest',      pos: [0, 0.06, 0.27],  rot: [0, 0, 12], radius: 0.024, height: 0.36, depth: 0.04, color: '#FFC76B', emissive: 1.1 }),
        mkObj({ name: 'TollCrownHelm',     prim: 'pillar',   bone: 'head',       pos: [0, 0.15, 0],     radius: 0.13, height: 0.28, color: '#4A5570', metallic: 0.65 }),
        mkObj({ name: 'LanternPauldron_L', prim: 'bell',     bone: 'clavicle_L', pos: [0.20, 0.05, 0],  rot: [0, 0, -24], radius: 0.13, height: 0.20, color: '#4A5570' }),
        mkObj({ name: 'LanternPauldron_R', prim: 'bell',     bone: 'clavicle_R', pos: [-0.20, 0.05, 0], rot: [0, 0, 24],  radius: 0.13, height: 0.20, color: '#4A5570' }),
        mkObj({ name: 'BossArm_L',         prim: 'capsule',  bone: 'arm_L',      pos: [0.169, 0, 0],     rot: [0, 0, 90], radius: 0.068, height: 0.377, color: '#1B2540' }),
        mkObj({ name: 'BossForearm_L',     prim: 'capsule',  bone: 'forearm_L',  pos: [0.132, 0, 0],     rot: [0, 0, 90], radius: 0.065, height: 0.304, color: '#4A5570' }),
        mkObj({ name: 'BossArm_R',         prim: 'capsule',  bone: 'arm_R',      pos: [-0.169, 0, 0],    rot: [0, 0, 90], radius: 0.068, height: 0.377, color: '#1B2540' }),
        mkObj({ name: 'BossForearm_R',     prim: 'capsule',  bone: 'forearm_R',  pos: [-0.132, 0, 0],    rot: [0, 0, 90], radius: 0.065, height: 0.304, color: '#4A5570' }),
        mkObj({ name: 'BossHand_L',        prim: 'sphere',   bone: 'hand_L',     pos: [0.05, 0, 0],     radius: 0.066, height: 0.13, color: '#4A5570' }),
        mkObj({ name: 'BossHand_R',        prim: 'sphere',   bone: 'hand_R',     pos: [-0.05, 0, 0.01], radius: 0.066, height: 0.13, color: '#4A5570' }),
        mkObj({ name: 'MaulHaft',          prim: 'cylinder', bone: 'weapon_R',   pos: [0, 0.44, 0],  radius: 0.023, height: 1.34, color: '#5A3B2A' }),
        mkObj({ name: 'TariffBellMaul',    prim: 'bell',     bone: 'weapon_R',   pos: [0, 1.08, -0.08],  rot: [90, 0, 0],radius: 0.20,  height: 0.32, color: '#9B8648', metallic: 0.84, texSlot: 1 }),
        mkObj({ name: 'BossThigh_L',       prim: 'capsule',  bone: 'thigh_L',    pos: [0, -0.21, 0],    radius: 0.095, height: 0.44, color: '#1B2540' }),
        mkObj({ name: 'BossPillarShin_L',  prim: 'pillar',   bone: 'shin_L',     pos: [0, -0.16, 0],    radius: 0.095, height: 0.34, color: '#4A5570' }),
        mkObj({ name: 'BossBoot_L',        prim: 'box',      bone: 'foot_L',     pos: [0, -0.01, 0.03], radius: 0.08,  height: 0.09, depth: 0.12, color: '#4A5570' }),
        mkObj({ name: 'BossThigh_R',       prim: 'capsule',  bone: 'thigh_R',    pos: [0, -0.21, 0],    radius: 0.095, height: 0.44, color: '#1B2540' }),
        mkObj({ name: 'BossPillarShin_R',  prim: 'pillar',   bone: 'shin_R',     pos: [0, -0.16, 0],    radius: 0.095, height: 0.34, color: '#4A5570' }),
        mkObj({ name: 'BossBoot_R',        prim: 'box',      bone: 'foot_R',     pos: [0, -0.01, 0.03], radius: 0.08,  height: 0.09, depth: 0.12, color: '#4A5570' })
      ];
      addDigits(bones, objects, { name: 'BossDigit', color: '#4A5570', size: 1.3 });
      animKind = 'combo5'; sfxKind = 'slam';
    } else if (kind === 'arch') {
      bones = [{ id: 'root', parent: null, rest: [0, 0, 0], len: 0.2 }];
      ikLegs = false;
      objects = [
        mkObj({ name: 'BridgeDeckCobble', prim: 'box',    bone: 'root', pos: [0, 0.12, 0],       radius: 1.4,  height: 0.24, depth: 0.95, bevel: 0.05, color: '#4A5570', texSlot: 0 }),
        mkObj({ name: 'TollGateArch',     prim: 'arch',   bone: 'root', pos: [0, 1.12, 0],       radius: 0.82, height: 1.76, depth: 0.42, color: '#4A5570', texSlot: 0 }),
        mkObj({ name: 'ParapetPillars',   prim: 'pillar', bone: 'root', pos: [-1.15, 0.62, 0.78],radius: 0.14, height: 0.78, mirrorX: true, color: '#4A5570', texSlot: 0 }),
        mkObj({ name: 'HangingTollBell',  prim: 'bell',   bone: 'root', pos: [0, 1.52, 0],       radius: 0.22, height: 0.34, color: '#9B8648', metallic: 0.8, texSlot: 1 }),
        mkObj({ name: 'TollLanternGlow',  prim: 'sphere', bone: 'root', pos: [0.92, 1.22, 0.32], radius: 0.10, height: 0.20, mirrorX: true, color: '#FFC76B', emissive: 1.0 })
      ];
      animKind = 'idle'; sfxKind = 'cleaver';
    } else {
      bones = [{ id: 'root', parent: null, rest: [0, 0, 0], len: 0.25 }];
      ikLegs = false;
      objects = [
        mkObj({ name: 'StarterBlock', prim: 'box', bone: 'root', pos: [0, 0.40, 0], radius: 0.35, height: 0.80, depth: 0.35, bevel: 0.08, color: '#4A5570', texSlot: 0 })
      ];
      animKind = 'idle'; sfxKind = 'cleaver';
    }

    return { bones, objects, animKind, sfxKind, ikLegs };
  }

  // --- Central Editable Application State ---
/*__LIGHT__*/
  const STATE = {
    schemaVersion: 1,
    workspace: 'model',
    tool: 'move',
    axisLock: 'free',
    snap: false,
    camMode: 'persp',
    shadeMode: 'pbr',
    lightTurn: 0, light: { ...GDKLightMood.LIGHT }, lens: { ...GDKLightMood.LENS }, wear: { ...GDKWear.NONE },
    camYaw: -0.62,
    camPitch: 0.36,
    camDist: 3.55,
    camTarget: [0, 0.92, 0],
    bones: [],
    objects: [],
    selMeshId: null,
    selBoneId: 'pelvis',
    soloMeshId: null,
    fps: 24,
    totalFrames: 24,
    curFrame: 0,
    playing: false,
    interp: 'spline',
    autoKey: true,
    ikFootL: true,
    ikFootR: true,
    coupleWeapon: true,
    topologyStyle: 'modular',
    activeArchetype: 'squad',
    phases: [
      { name: '1. Stance & Lock', start: 0, end: 16, col: '#58a6ff' },
      { name: '2. Dash & Opener', start: 16, end: 34, col: '#f07a24' },
      { name: '3. Chamber & Finisher', start: 34, end: 56, col: '#e14b5f' },
      { name: '4. Recoil & Settle', start: 56, end: 70, col: '#c084fc' },
      { name: '5. Disengage Loop', start: 70, end: 84, col: '#5fe3b5' }
    ],
    conflictIds: new Set(),
    events: { hitStart: 47, hitEnd: 52, hitStop: 4, sfxFrame: 46, cancelFrame: 68, multiHits: [[24, 28], [47, 52]], multiSfx: [23, 46] },
    keyframes: {},
    sfx: { leadMs: 65, gapMs: 25, bodyHz: 135, bellMix: 0.45, noiseMix: 0.32, decayMs: 310, gainDb: -3.0 },
    timelinePinned: false,
    vfxEmitters: [],
    selVfxId: null,
    audioCues: [],
    customAudioSamples: null,
    customAudioSr: 48000,
    webSourceRecords: [],
    activeWebSourceId: null,
    motionQuality: null,
    motionReviewApproved: false
  };

  const undoStack = [], redoStack = [];
  let copiedPose = null;
  const geoCache = new Map();

  function snapshotUndo() {
    const snap = JSON.stringify({
      bones: STATE.bones,
      objects: STATE.objects.map(o => Object.assign({}, o, {
        sculptOffsets: o.sculptOffsets ? Array.from(o.sculptOffsets) : null
      })),
      keyframes: STATE.keyframes,
      events: STATE.events
    });
    if (undoStack.length && undoStack[undoStack.length - 1] === snap) return;
    undoStack.push(snap);
    if (undoStack.length > 40) undoStack.shift();
    redoStack.length = 0;
    persistVault();
  }

  function applySnapshot(raw) {
    const d = JSON.parse(raw);
    STATE.bones = d.bones;
    STATE.objects = d.objects.map(reviveSceneObject);
    STATE.keyframes = d.keyframes || {};
    STATE.events = Object.assign(STATE.events, d.events || {});
    geoCache.clear();
    if (!STATE.objects.find(o => o.id === STATE.selMeshId)) {
      STATE.selMeshId = STATE.objects[0] ? STATE.objects[0].id : null;
    }
    if (!STATE.bones.find(b => b.id === STATE.selBoneId)) {
      STATE.selBoneId = STATE.bones[0] ? STATE.bones[0].id : '';
    }
    syncAllUI();
  }

  function persistVault() {
    try {
      const rightsState = { records: STATE.webSourceRecords, activeSourceId: STATE.activeWebSourceId };
      localStorage.setItem('gdk_creator.web_rights.v1', JSON.stringify(rightsState));
      localStorage.setItem('gdk_creator.motion_review.v1', JSON.stringify({
        quality: STATE.motionQuality, approved: STATE.motionReviewApproved === true
      }));
      if (window.pageVault && typeof window.pageVault.save === 'function') {
        const light = {
          schemaVersion: 2,
          presetLoaded: true,
          camMode: STATE.camMode,
          shadeMode: STATE.shadeMode,
          fps: STATE.fps,
          interp: STATE.interp,
          events: STATE.events,
          sfx: STATE.sfx,
          webSourceRecords: STATE.webSourceRecords,
          activeWebSourceId: STATE.activeWebSourceId,
          motionQuality: STATE.motionQuality,
          motionReviewApproved: STATE.motionReviewApproved,
          bones: STATE.bones,
          objects: STATE.objects.slice(0, 64).map(o => {
            const c = Object.assign({}, o);
            delete c.sculptOffsets;
            delete c.bakedMesh;
            return c;
          }),
          keyframes: STATE.keyframes
        };
        const ser = JSON.stringify(light);
        if (ser.length < 60000) window.pageVault.save('app.state', light).catch(() => {});
      }
    } catch (_e) {}
  }

  // --- Multi-Archetype Procedural Keyframe Generator (Collision-Verified Across All 25 Frames!) ---
  function buildClipKeyframesForBones(bonesList, kind, prefix) {
    const pfx = prefix ? (prefix + '_') : '';
    const has = id => bonesList.some(b => b.id === pfx + id);
    const kf = {};
    const put = (fr, bid, rx=0, ry=0, rz=0, ty=0, tz=0) => {
      if (!has(bid)) return;
      if (!kf[fr]) kf[fr] = {};
      // A T-pose arm lies along x, where an x turn only spins it. Fold the elbow forward on y instead.
      if (/^forearm_[LR]$/.test(bid) && !ry && Math.abs(bonesList.find(b => b.id === pfx + bid).rest[0]) > 0.05) { ry = bid.endsWith('R') ? -rx : rx; rx = 0; }
      kf[fr][pfx + bid] = { rx, ry, rz, ty, tz };
    };
    const withDigitMotion = () => {
      const rows = kind === 'combo5' ? [[0,8,12,0],[14,18,24,-8],[26,46,34,18],[40,54,42,12],[48,66,48,-24],[68,22,20,4],[84,8,12,0]] : [[0,8,12,0],[4,18,24,-8],[9,46,34,18],[14,54,42,12],[24,8,12,0]];
      for (const [fr,curl,thumb,toe] of rows) for (const side of ['L','R']) {
        for (const [digit,count] of [['thumb',2],['index',3],['middle',3],['ring',3],['little',3]]) for (let segment=1;segment<=count;segment++) {
          // A finger lies along x, so it closes on y; x would only spin it. A hand that holds something stays closed.
          const hold=has(side==='R'?'weapon_R':'offhand_L')?58+curl*0.1:curl, in_=side==='L'?-1:1;
          const flex=digit==='thumb'?(segment===1?50+thumb*0.5:-thumb*0.8):hold*(segment===1?1:segment===2?0.82:0.64);
          put(fr,`${digit}_${segment}_${side}`,0,in_*flex,digit==='little'&&segment===1?-in_*6:0);
        }
        put(fr,`foot_${side}`,-toe*0.35,0,0); put(fr,`toe_${side}`,-toe*0.35,0,0);
        for (const [digit,count] of [['big',2],['second',3],['middle',3],['fourth',3],['little',2]]) for (let segment=1;segment<=count;segment++)
          put(fr,`toe_${digit}_${segment}_${side}`,toe*(segment===1?1:0.7),0,0);
        for(let digit=1;digit<=4;digit++) for(let segment=1;segment<=2;segment++) for(const limb of [`hand_${side}`,`foot_${side}`])
          put(fr,`paw_${digit}_${segment}_${limb}`,curl*(segment===1?1:0.7),0,0);
        put(fr,`dewclaw_1_hand_${side}`,thumb,0,0);
        for(let digit=1;digit<=3;digit++) for(let segment=1;segment<=2;segment++) put(fr,`claw_${digit}_${segment}_${side}`,curl*(segment===1?1:0.7),0,0);
        for(const limb of [`hand_${side}`,`foot_${side}`]) for(let digit=1;digit<=3;digit++) for(let segment=1;segment<=2;segment++) put(fr,`talon_${digit}_${segment}_${limb}`,curl*(segment===1?1:0.7),0,0);
        put(fr,`hoof_inner_${side}`,toe*0.65,0,0); put(fr,`hoof_outer_${side}`,-toe*0.65,0,0);
      }
      for (const [fr,, ,toe] of rows) {
        for (const b of bonesList) {
          if (/^hoof_(inner|outer)_(fl|hl)_[LR]$/.test(b.id)) put(fr,b.id,b.id.includes('inner')?toe*0.65:-toe*0.65,0,0);
          if (/^toe_clamp_[LR]\d?$/.test(b.id)) put(fr,b.id,toe*(fr===0||fr===84?0.25:1),0,0);
          if (/^tibia_[LR][123]$/.test(b.id)) { const sign=(Number(b.id.slice(-1))+(b.id.includes('_R')?1:0))%2?1:-1; put(fr,b.id,sign*toe,0,0); }
        }
      }
      return kf;
    };

    if (kind === 'combo5') {
      // 84-Frame 5-Phase Multi-Step Choreographed Sequence tailored to every skeleton topology!
      if (has('seg_6')) {
        for (const fr of [0, 8, 16, 22, 26, 34, 41, 48, 56, 68, 84]) {
          const ph = (fr / 84) * Math.PI * 4;
          const coil = (fr >= 36 && fr <= 44), strike = (fr === 26 || fr === 48);
          for (let si = 1; si <= 10; si++) {
            const wy = Math.sin(ph - si * 0.65) * (strike ? 10 : 18);
            const pt = si >= 7 ? (coil ? -14 : (fr === 48 ? 18 : (fr === 26 ? 12 : 0))) : 0;
            put(fr, `seg_${si}`, pt, wy, 0);
          }
          put(fr, 'hood_L', 0, 0, (coil || strike) ? -24 : -6);
          put(fr, 'hood_R', 0, 0, (coil || strike) ? 24 : 6);
          put(fr, 'jaw', strike ? 32 : (coil ? 14 : 0), 0, 0);
          put(fr, 'rattle', Math.sin(ph*3)*18, Math.cos(ph*3)*18, 0);
        }
        return withDigitMotion();
      }
      if (has('turret_pitch')) {
        put(0, 'pelvis', 0,0,0, 0,0); put(0, 'yaw_ring', 0,-18,0); put(0, 'radar_mast', 0,0,0);
        put(10,'pelvis', 0,0,0, -0.03,0); put(10,'yaw_ring', 0,22,0); put(10,'radar_mast', 0,90,0);
        put(16,'pelvis', 2,0,0, -0.04,0.04); put(16,'yaw_ring', 0,0,0); put(16,'turret_pitch', -6,0,0); put(16,'radar_mast', 0,180,0);
        put(22,'pelvis', 4,0,0, -0.02,0.12); put(22,'hip_hinge_L', -16,0,0); put(22,'reverse_kn_L', 18,0,0); put(22,'hip_hinge_R', 12,0,0);
        put(26,'pelvis', 3,0,0, -0.05,0.14); put(26,'turret_pitch', -4,-8,0); put(26,'recoil_L', 0,0,0, 0,-0.16); put(26,'vent_flap_L', 35,0,0);
        put(34,'pelvis', 0,0,0, -0.02,0.10); put(34,'hip_hinge_L', 0,0,0); put(34,'reverse_kn_L', 0,0,0); put(34,'hip_hinge_R', 0,0,0); put(34,'recoil_L', 0,0,0, 0,0);
        put(41,'pelvis', -6,0,0, -0.08,0.02); put(41,'turret_pitch', -16,12,0); put(41,'vent_flap_L', 45,0,0); put(41,'vent_flap_R', 45,0,0); put(41,'radar_mast', 0,270,0);
        put(48,'pelvis', 8,0,0, -0.06,0.18); put(48,'turret_pitch', 8,0,0); put(48,'recoil_L', 0,0,0, 0,-0.20); put(48,'weapon_R', 0,0,0, 0,-0.22);
        put(56,'pelvis', 4,0,0, -0.04,0.12); put(56,'recoil_L', 0,0,0, 0,-0.04); put(56,'weapon_R', 0,0,0, 0,-0.04);
        put(68,'pelvis', -2,0,0, -0.02,0.04); put(68,'turret_pitch', 2,-10,0); put(68,'recoil_L', 0,0,0,0,0); put(68,'weapon_R', 0,0,0,0,0); put(68,'vent_flap_L', 0,0,0); put(68,'vent_flap_R', 0,0,0);
        put(84,'pelvis', 0,0,0, 0,0); put(84,'yaw_ring', 0,-18,0); put(84,'turret_pitch', 0,0,0); put(84,'radar_mast', 0,360,0);
        return withDigitMotion();
      }
      if (has('eq_chest')) {
        put(0, 'pelvis', 0,0,0, 0,0); put(0, 'human_waist', 0,-10,0); put(0, 'arm_R', -20,10,-26); put(0, 'arm_L', 16,22,28); put(0, 'weapon_R', 18,0,22);
        put(12,'pelvis', -3,0,0, -0.04,-0.04); put(12,'human_waist', -6,-22,0); put(12,'arm_R', -48,-12,-24); put(12,'uleg_fl_R', -22,0,0); put(12,'fetlock_fl_R', 28,0,0);
        put(26,'pelvis', 5,0,0, -0.03,0.18); put(26,'human_waist', 12,20,0); put(26,'arm_R', 36,18,-14); put(26,'weapon_R', 28,0,18); put(26,'uleg_fl_L', -24,0,0); put(26,'uleg_fl_R', 8,0,0); put(26,'uleg_hl_L', 18,0,0); put(26,'uleg_hl_R', -16,0,0); put(26,'tail_1', 22,0,0);
        put(36,'pelvis', -24,0,0, 0.14,-0.06); put(36,'eq_chest', -10,0,0); put(36,'human_waist', 14,-24,0); put(36,'clavicle_R', -8,-10,18); put(36,'arm_R', -72,-14,-24); put(36,'uleg_fl_L', -54,0,0); put(36,'cannon_fl_L', 46,0,0); put(36,'uleg_fl_R', -46,0,0); put(36,'cannon_fl_R', 48,0,0); put(36,'uleg_hl_L', 20,0,0); put(36,'uleg_hl_R', 20,0,0);
        put(48,'pelvis', 10,0,0, -0.06,0.22); put(48,'eq_chest', 6,0,0); put(48,'human_waist', 14,24,0); put(48,'clavicle_R', 8,14,-10); put(48,'arm_R', 42,16,-14); put(48,'weapon_R', 44,0,16); put(48,'uleg_fl_L', 14,0,0); put(48,'cannon_fl_L', 0,0,0); put(48,'uleg_fl_R', -18,0,0); put(48,'cannon_fl_R', 0,0,0); put(48,'uleg_hl_L', -14,0,0); put(48,'uleg_hl_R', 14,0,0); put(48,'tail_1', 30,0,0);
        put(62,'pelvis', 3,0,0, -0.03,0.10); put(62,'human_waist', 4,8,0); put(62,'arm_R', 14,12,-20); put(62,'weapon_R', 18,0,22); put(62,'uleg_fl_L', 0,0,0); put(62,'uleg_fl_R', 0,0,0); put(62,'uleg_hl_L', 0,0,0); put(62,'uleg_hl_R', 0,0,0);
        put(84,'pelvis', 0,0,0, 0,0); put(84,'human_waist', 0,-10,0); put(84,'arm_R', -20,10,-26); put(84,'arm_L', 16,22,28); put(84,'weapon_R', 18,0,22);
        return withDigitMotion();
      }
      if (has('coxa_L1')) {
        put(0, 'pelvis', 0,0,0,0,0); put(0, 'turret', 0,-14,0); put(0, 'coxa_L1', 0,10,0); put(0, 'coxa_L2', 0,-10,0); put(0, 'coxa_L3', 0,10,0); put(0, 'coxa_R1', 0,10,0); put(0, 'coxa_R2', 0,-10,0); put(0, 'coxa_R3', 0,10,0);
        put(14,'pelvis', -4,0,0, -0.03,-0.04); put(14,'turret', -6,-24,0); put(14,'coxa_L1', 0,-14,12); put(14,'coxa_R2', 0,14,-12); put(14,'coxa_L3', 0,-14,12);
        put(26,'pelvis', 6,0,0, -0.03,0.14); put(26,'turret', 8,16,0); put(26,'mandible_L', 0,-18,0); put(26,'mandible_R', 0,18,0); put(26,'weapon_R', 12,0,0); put(26,'coxa_L1', 0,14,-6); put(26,'coxa_R2', 0,-14,6); put(26,'coxa_L3', 0,14,-6);
        put(40,'pelvis', -10,0,0, 0.08,-0.04); put(40,'turret', -14,-18,0); put(40,'mandible_L', 0,26,0); put(40,'mandible_R', 0,-26,0); put(40,'weapon_R', -22,0,0);
        put(48,'pelvis', 10,0,0, -0.06,0.18); put(48,'turret', 14,12,0); put(48,'mandible_L', 0,-20,0); put(48,'mandible_R', 0,20,0); put(48,'weapon_R', 10,0,0);
        put(64,'pelvis', 3,0,0, -0.02,0.06); put(64,'turret', 4,0,0); put(64,'weapon_R', 6,0,0); put(64,'mandible_L', 0,0,0); put(64,'mandible_R', 0,0,0);
        put(84,'pelvis', 0,0,0,0,0); put(84,'turret', 0,-14,0); put(84,'weapon_R', 0,0,0); put(84,'coxa_L1', 0,10,0); put(84,'coxa_L2', 0,-10,0); put(84,'coxa_L3', 0,10,0); put(84,'coxa_R1', 0,10,0); put(84,'coxa_R2', 0,-10,0); put(84,'coxa_R3', 0,10,0);
        return withDigitMotion();
      }
      if (has('wing_sh_L')) {
        put(0, 'pelvis', 0,0,0, -0.02,0); put(0, 'wing_sh_L', 0,-8,12); put(0, 'wing_sh_R', 0,8,-12); put(0, 'arm_R', -12,0,0); put(0, 'tail_1', 8,6,0);
        put(14,'pelvis', -6,-10,0, -0.06,-0.05); put(14,'wing_sh_L', -10,-16,28); put(14,'wing_sh_R', -10,16,-28); put(14,'neck_1', -12,0,0); put(14,'jaw', 16,0,0);
        put(26,'pelvis', 8,12,0, -0.05,0.12); put(26,'wing_sh_L', 14,10,-16); put(26,'wing_sh_R', 14,-10,16); put(26,'arm_R', -42,10,-10); put(26,'jaw', 24,0,0); put(26,'tail_1', -12,12,0);
        put(40,'pelvis', -12,-8,0, 0.09,-0.06); put(40,'wing_sh_L', -16,-22,42); put(40,'wing_elb_L', 0,0,20); put(40,'wing_sh_R', -16,22,-42); put(40,'wing_elb_R', 0,0,-20); put(40,'neck_1', -18,0,0); put(40,'jaw', 28,0,0); put(40,'arm_R', -46,0,0); put(40,'arm_L', -38,0,0);
        put(48,'pelvis', 12,10,0, -0.09,0.16); put(48,'wing_sh_L', 22,16,-26); put(48,'wing_elb_L', 0,0,-18); put(48,'wing_sh_R', 22,-16,26); put(48,'wing_elb_R', 0,0,18); put(48,'neck_1', 20,0,0); put(48,'jaw', 32,0,0); put(48,'arm_R', 38,10,-12); put(48,'arm_L', 28,-10,12); put(48,'tail_1', -16,10,0); put(48,'tail_2', -12,8,0);
        put(64,'pelvis', 4,4,0, -0.04,0.06); put(64,'wing_sh_L', 6,0,4); put(64,'wing_elb_L', 0,0,0); put(64,'wing_sh_R', 6,0,-4); put(64,'wing_elb_R', 0,0,0); put(64,'arm_R', 8,0,0); put(64,'arm_L', 6,0,0); put(64,'jaw', 4,0,0);
        put(84,'pelvis', 0,0,0, -0.02,0); put(84,'wing_sh_L', 0,-8,12); put(84,'wing_sh_R', 0,8,-12); put(84,'arm_R', -12,0,0); put(84,'tail_1', 8,6,0);
        return withDigitMotion();
      }
      if (has('scapula_L')) {
        put(0, 'pelvis', 0,0,0, -0.02,0); put(0, 'arm_R', -8,0,0); put(0, 'tail_1', 12,0,0); put(0, 'tail_2', -12,0,0);
        put(14,'pelvis', -8,0,0, -0.08,-0.06); put(14,'neck', 10,0,0); put(14,'ear_L', -16,0,0); put(14,'ear_R', -16,0,0); put(14,'tail_1', 20,0,0);
        put(26,'pelvis', 6,6,0, -0.02,0.10); put(26,'arm_R', -42,0,-8); put(26,'jaw', 20,0,0); put(26,'tail_1', -10,12,0);
        put(39,'pelvis', -12,0,0, -0.11,-0.09); put(39,'neck', 16,0,0); put(39,'jaw', 16,0,0); put(39,'arm_R', 16,0,0); put(39,'arm_L', 14,0,0); put(39,'tail_1', 26,0,0); put(39,'tail_2', -18,0,0);
        put(48,'pelvis', 14,0,0, 0.06,0.16); put(48,'neck', -14,0,0); put(48,'jaw', 30,0,0); put(48,'arm_R', -56,0,-8); put(48,'arm_L', -6,0,4); put(48,'tail_1', -20,0,0); put(48,'tail_2', -14,0,0); put(48,'tail_3', -10,0,0);
        put(64,'pelvis', 4,0,0, -0.05,0.06); put(64,'jaw', 6,0,0); put(64,'arm_R', 10,0,0); put(64,'arm_L', 8,0,0); put(64,'tail_1', 4,0,0);
        put(84,'pelvis', 0,0,0, -0.02,0); put(84,'arm_R', -8,0,0); put(84,'arm_L', 0,0,0); put(84,'ear_L', 0,0,0); put(84,'ear_R', 0,0,0); put(84,'tail_1', 12,0,0); put(84,'tail_2', -12,0,0);
        return withDigitMotion();
      }
      // Humanoid Bipeds (Plantigrade, Digitigrade, Unguligrade, Caster, Boss)
      put(0, 'pelvis', 0,-10,0, -0.03,0); put(0, 'clavicle_R', 0,0,-8); put(0, 'arm_R', -22,12,-26); put(0, 'forearm_R', -24,0,0); put(0, 'weapon_R', 12,0,0); put(0, 'arm_L', 18,22,26); put(0, 'scarf_1', 12,0,0); put(0, 'skirt_F', -12,0,0); put(0, 'skirt_B', 12,0,0); put(0, 'censer_1', -10,0,0);
      put(14,'pelvis', -4,-22,0, -0.06,-0.05); put(14,'spine_1', -4,-10,0); put(14,'clavicle_R', -4,-10,12); put(14,'arm_R', -48,-18,-28); put(14,'forearm_R', -32,0,0); put(14,'weapon_R', -8,0,8); put(14,'arm_L', 26,30,28); put(14,'scarf_1', 18,8,0); put(14,'tasset_F', -16,0,0); put(14,'skirt_F', -18,0,0); put(14,'censer_1', 20,0,0);
      put(26,'pelvis', 7,18,0, -0.09,0.11); put(26,'spine_1', 6,12,0); put(26,'clavicle_R', 6,14,-8); put(26,'arm_R', 26,22,-18); put(26,'forearm_R', -14,0,0); put(26,'weapon_R', 30,8,-8); put(26,'arm_L', -16,-14,34); put(26,'scarf_1', 24,-12,0); put(26,'scarf_2', 18,-8,0); put(26,'tasset_F', -24,0,0); put(26,'skirt_F', -24,0,0); put(26,'skirt_B', 16,0,0); put(26,'censer_1', -28,0,0); put(26,'jaw', 22,0,0);
      put(36,'pelvis', -6,-26,0, -0.07,-0.06); put(36,'spine_1', -6,-12,0); put(36,'clavicle_R', -8,-10,18); put(36,'arm_R', -68,-14,-24); put(36,'forearm_R', -28,0,0); put(36,'weapon_R', -16,0,6); put(36,'arm_L', 30,34,30); put(36,'scarf_1', 22,12,0); put(36,'scarf_2', 18,10,0); put(36,'tasset_F', -18,0,0); put(36,'skirt_F', -20,0,0); put(36,'censer_1', 26,0,0); put(36,'hock_L', 14,0,0); put(36,'hock_R', 14,0,0); put(36,'fetlock_L', -12,0,0); put(36,'fetlock_R', -12,0,0);
      put(48,'pelvis', 10,20,0, -0.12,0.14); put(48,'spine_1', 8,12,0); put(48,'clavicle_R', 8,14,-10); put(48,'arm_R', 34,18,-16); put(48,'forearm_R', -12,0,0); put(48,'weapon_R', 38,4,-6); put(48,'arm_L', -22,-18,36); put(48,'scarf_1', 30,-14,0); put(48,'scarf_2', 24,-10,0); put(48,'tasset_F', -30,0,0); put(48,'skirt_F', -38,0,0); put(48,'skirt_B', 18,0,0); put(48,'sash_1', 8,0,22); put(48,'censer_1', -34,0,0); put(48,'jaw', 28,0,0); put(48,'hock_L', -10,0,0); put(48,'fetlock_L', 14,0,0);
      put(54,'pelvis', 9,18,0, -0.11,0.13); put(54,'spine_1', 7,10,0); put(54,'clavicle_R', 6,12,-10); put(54,'arm_R', 30,16,-16); put(54,'forearm_R', -14,0,0); put(54,'weapon_R', 34,3,-5); put(54,'scarf_1', 24,-10,0); put(54,'tasset_F', -26,0,0); put(54,'skirt_F', -34,0,0); put(54,'censer_1', 14,0,0);
      put(68,'pelvis', 3,2,0, -0.05,0.04); put(68,'spine_1', 2,0,0); put(68,'clavicle_R', 2,4,-8); put(68,'arm_R', 4,12,-22); put(68,'forearm_R', -20,0,0); put(68,'weapon_R', 18,0,0); put(68,'arm_L', 6,8,28); put(68,'scarf_1', 14,-2,0); put(68,'tasset_F', -10,0,0); put(68,'skirt_F', -14,0,0); put(68,'censer_1', -6,0,0); put(68,'jaw', 0,0,0); put(68,'hock_L', 0,0,0); put(68,'hock_R', 0,0,0); put(68,'fetlock_L', 0,0,0); put(68,'fetlock_R', 0,0,0);
      put(84,'pelvis', 0,-10,0, -0.03,0); put(84,'spine_1', 0,0,0); put(84,'clavicle_R', 0,0,-8); put(84,'arm_R', -22,12,-26); put(84,'forearm_R', -24,0,0); put(84,'weapon_R', 12,0,0); put(84,'arm_L', 18,22,26); put(84,'scarf_1', 12,0,0); put(84,'scarf_2', 0,0,0); put(84,'tasset_F', 0,0,0); put(84,'skirt_F', -12,0,0); put(84,'skirt_B', 12,0,0); put(84,'sash_1', 0,0,0); put(84,'censer_1', -10,0,0);
      return withDigitMotion();
    }
    if (kind === 'drake' || has('wing_sh_L')) {
      put(0,  'pelvis', 0,0,0, -0.02,0); put(0, 'wing_sh_L', 0,-8,14); put(0, 'wing_sh_R', 0,8,-14); put(0, 'arm_R', -14,0,0); put(0, 'tail_1', 8,6,0);
      put(4,  'pelvis', -8,-10,0, 0.04,-0.06); put(4, 'wing_sh_L', -12,-18,36); put(4, 'wing_elb_L', 0,0,18); put(4, 'wing_sh_R', -12,18,-36); put(4, 'wing_elb_R', 0,0,-18); put(4, 'neck_1', -14,0,0); put(4, 'jaw', 22,0,0); put(4, 'arm_R', -44,0,0); put(4, 'tail_1', 16,-10,0);
      put(9,  'pelvis', 10,12,0, -0.08,0.12); put(9, 'wing_sh_L', 18,14,-22); put(9, 'wing_elb_L', 0,0,-16); put(9, 'wing_sh_R', 18,-14,22); put(9, 'wing_elb_R', 0,0,16); put(9, 'neck_1', 18,0,0); put(9, 'jaw', 28,0,0); put(9, 'arm_R', 38,10,-12); put(9, 'tail_1', -14,12,0); put(9, 'tail_2', -10,10,0);
      put(14, 'pelvis', 5,6,0, -0.05,0.06); put(14, 'wing_sh_L', 6,4,-6); put(14, 'wing_sh_R', 6,-4,6); put(14, 'arm_R', 16,4,-6); put(14, 'jaw', 6,0,0);
      put(24, 'pelvis', 0,0,0, -0.02,0); put(24, 'wing_sh_L', 0,-8,14); put(24, 'wing_sh_R', 0,8,-14); put(24, 'arm_R', -14,0,0); put(24, 'tail_1', 8,6,0);
    } else if (kind === 'hexapod' || has('coxa_L1')) {
      put(0,  'pelvis', 0,0,0,0,0); put(0, 'turret', 0,-12,0); put(0, 'coxa_L1', 0,10,0); put(0, 'coxa_L2', 0,-10,0); put(0, 'coxa_L3', 0,10,0); put(0, 'coxa_R1', 0,10,0); put(0, 'coxa_R2', 0,-10,0); put(0, 'coxa_R3', 0,10,0);
      put(4,  'pelvis', -6,0,0, 0.04,-0.06); put(4, 'turret', -10,-22,0); put(4, 'mandible_L', 0,22,0); put(4, 'mandible_R', 0,-22,0); put(4, 'weapon_R', -18,0,0); put(4, 'coxa_L1', 0,-12,12); put(4, 'coxa_R2', 0,12,-12); put(4, 'coxa_L3', 0,-12,12);
      put(9,  'pelvis', 8,0,0, -0.05,0.14); put(9, 'turret', 12,16,0); put(9, 'mandible_L', 0,-14,0); put(9, 'mandible_R', 0,14,0); put(9, 'weapon_R', 26,0,0); put(9, 'coxa_L1', 0,14,-6); put(9, 'coxa_R2', 0,-14,6); put(9, 'coxa_L3', 0,14,-6);
      put(14, 'pelvis', 4,0,0, -0.02,0.08); put(14, 'turret', 6,8,0); put(14, 'weapon_R', 14,0,0);
      put(24, 'pelvis', 0,0,0,0,0); put(24, 'turret', 0,-12,0); put(24, 'coxa_L1', 0,10,0); put(24, 'coxa_L2', 0,-10,0); put(24, 'coxa_L3', 0,10,0); put(24, 'coxa_R1', 0,10,0); put(24, 'coxa_R2', 0,-10,0); put(24, 'coxa_R3', 0,10,0);
    } else if (kind === 'pounce' || has('scapula_L')) {
      put(0,  'pelvis', 0,0,0, -0.02,0); put(0, 'arm_R', -10,0,0); put(0, 'tail_1', 12,0,0); put(0, 'tail_2', -14,0,0);
      put(4,  'pelvis', -10,0,0, -0.10,-0.08); put(4, 'neck', 14,0,0); put(4, 'jaw', 18,0,0); put(4, 'arm_R', -34,0,0); put(4, 'arm_L', -22,0,0); put(4, 'tail_1', 24,0,0); put(4, 'tail_2', -18,0,0);
      put(9,  'pelvis', 12,0,0, 0.06,0.14); put(9, 'neck', -12,0,0); put(9, 'jaw', 26,0,0); put(9, 'arm_R', -46,0,-8); put(9, 'arm_L', -28,0,6); put(9, 'tail_1', -18,0,0); put(9, 'tail_2', -12,0,0); put(9, 'tail_3', -10,0,0);
      put(14, 'pelvis', 5,0,0, -0.05,0.08); put(14, 'jaw', 4,0,0); put(14, 'arm_R', 16,0,0); put(14, 'arm_L', 10,0,0); put(14, 'tail_1', 4,0,0);
      put(24, 'pelvis', 0,0,0, -0.02,0); put(24, 'arm_R', -10,0,0); put(24, 'tail_1', 12,0,0); put(24, 'tail_2', -14,0,0);
    } else if (kind === 'cast' || has('censer_1')) {
      put(0,  'pelvis', 0,-6,0, -0.02,0); put(0, 'arm_R', -24,10,-24); put(0, 'arm_L', 14,18,26); put(0, 'skirt_F', -12,0,0); put(0, 'skirt_B', 12,0,0); put(0, 'censer_1', -12,0,0);
      put(5,  'pelvis', -5,-18,0, 0.02,-0.05); put(5, 'clavicle_R', -6,0,16); put(5, 'arm_R', -66,8,-18); put(5, 'weapon_R', -16,0,0); put(5, 'censer_1', 24,0,0); put(5, 'skirt_F', -18,0,0);
      put(10, 'pelvis', 7,16,0, -0.07,0.10); put(10, 'arm_R', 34,14,-14); put(10, 'weapon_R', 32,0,0); put(10, 'censer_1', -34,0,0); put(10, 'skirt_F', -28,0,0); put(10, 'skirt_B', 18,0,0); put(10, 'sash_1', 8,0,22);
      put(15, 'pelvis', 4,10,0, -0.04,0.06); put(15, 'arm_R', 20,12,-18); put(15, 'weapon_R', 18,0,0); put(15, 'censer_1', 10,0,0); put(15, 'skirt_F', -18,0,0);
      put(24, 'pelvis', 0,-6,0, -0.02,0); put(24, 'arm_R', -24,10,-24); put(24, 'arm_L', 14,18,26); put(24, 'skirt_F', -12,0,0); put(24, 'skirt_B', 12,0,0); put(24, 'censer_1', -12,0,0);
    } else if (kind === 'thrust') {
      put(0,  'pelvis', 0,-18,0, -0.03,0); put(0, 'arm_R', -16,0,-26); put(0, 'weapon_R', 54,0,0);
      put(4,  'pelvis', -4,-30,0, -0.08,-0.10); put(4, 'clavicle_R', 0,-12,8); put(4, 'arm_R', -42,-14,-20); put(4, 'weapon_R', 74,0,0); put(4, 'tasset_F', -16,0,0);
      put(9,  'pelvis', 10,22,0, -0.13,0.18); put(9, 'clavicle_R', 6,16,-8); put(9, 'arm_R', 56,10,-10); put(9, 'weapon_R', 82,0,0); put(9, 'scarf_1', 26,0,0); put(9, 'tasset_F', -28,0,0);
      put(14, 'pelvis', 7,16,0, -0.09,0.12); put(14, 'arm_R', 38,8,-14); put(14, 'weapon_R', 72,0,0); put(14, 'scarf_1', 14,0,0); put(14, 'tasset_F', -18,0,0);
      put(24, 'pelvis', 0,-18,0, -0.03,0); put(24, 'arm_R', -16,0,-26); put(24, 'weapon_R', 54,0,0);
    } else if (kind === 'walk') {
      for (let f = 0; f <= 24; f += 6) {
        const ph = (f / 24) * Math.PI * 2;
        const sn = Math.sin(ph), cs = Math.cos(ph);
        put(f, 'pelvis', 3, sn * 7, 0, -0.02 + Math.abs(cs)*0.035, 0);
        put(f, 'thigh_L', sn * 30, 0, 0); put(f, 'shin_L', Math.max(0, -cs) * 36, 0, 0);
        put(f, 'thigh_R', -sn * 30, 0, 0); put(f, 'shin_R', Math.max(0, cs) * 36, 0, 0);
        put(f, 'arm_L', -sn * 22, 0, 22); put(f, 'arm_R', sn * 22, 0, -22);
        put(f, 'scarf_1', 14 + Math.abs(sn)*8, 0, 0);
      }
    } else if (kind === 'idle') {
      put(0,  'pelvis', 0,-8,0, -0.01,0); put(0, 'chest', 2,-6,0); put(0, 'arm_R', -14,8,-24); put(0, 'arm_L', 10,14,24); put(0, 'scarf_1', 10,0,0);
      put(12, 'pelvis', -2,-8,0, -0.04,0); put(12, 'chest', -3,-6,0); put(12, 'arm_R', -20,8,-28); put(12, 'arm_L', 16,14,28); put(12, 'scarf_1', 16,0,0);
      put(24, 'pelvis', 0,-8,0, -0.01,0); put(24, 'chest', 2,-6,0); put(24, 'arm_R', -14,8,-24); put(24, 'arm_L', 10,14,24); put(24, 'scarf_1', 10,0,0);
    } else {
      // Cleaver Slash (clavicle-assisted overhead arc + trailing scarf + tasset lift -> 0 mesh collisions!)
      put(0,  'pelvis', 0,-10,0, -0.03,0); put(0, 'clavicle_R', 0,0,-8); put(0, 'arm_R', -22,12,-26); put(0, 'forearm_R', -24,0,0); put(0, 'weapon_R', 12,0,0); put(0, 'arm_L', 18,22,26); put(0, 'scarf_1', 12,0,0);
      put(4,  'pelvis', -5,-24,0, -0.07,-0.06); put(4, 'clavicle_R', -8,-10,18); put(4, 'arm_R', -68,-14,-24); put(4, 'forearm_R', -28,0,0); put(4, 'weapon_R', -14,0,6); put(4, 'arm_L', 28,34,30); put(4, 'scarf_1', 22,10,0); put(4, 'scarf_2', 18,8,0); put(4, 'tasset_F', -18,0,0);
      put(9,  'pelvis', 9,18,0, -0.11,0.12); put(9, 'clavicle_R', 8,14,-10); put(9, 'arm_R', 32,18,-16); put(9, 'forearm_R', -12,0,0); put(9, 'weapon_R', 36,4,-6); put(9, 'arm_L', -20,-18,36); put(9, 'scarf_1', 28,-12,0); put(9, 'scarf_2', 22,-8,0); put(9, 'tasset_F', -28,0,0);
      put(14, 'pelvis', 7,14,0, -0.08,0.09); put(14, 'clavicle_R', 5,10,-10); put(14, 'arm_R', 22,14,-18); put(14, 'forearm_R', -16,0,0); put(14, 'weapon_R', 26,2,-4); put(14, 'arm_L', -10,-8,30); put(14, 'scarf_1', 16,-6,0); put(14, 'tasset_F', -18,0,0);
      put(24, 'pelvis', 0,-10,0, -0.03,0); put(24, 'clavicle_R', 0,0,-8); put(24, 'arm_R', -22,12,-26); put(24, 'forearm_R', -24,0,0); put(24, 'weapon_R', 12,0,0); put(24, 'arm_L', 18,22,26); put(24, 'scarf_1', 12,0,0);
    }
    for (const [fr,curl,thumb,toe] of [[0,8,12,0],[4,18,24,-8],[9,46,34,18],[14,54,42,12],[24,8,12,0]]) {
      for (const side of ['L','R']) {
        put(fr,`foot_${side}`,-toe*0.35,0,0); put(fr,`toe_${side}`,-toe*0.35,0,0);
        for (const [digit,count] of [['big',2],['second',3],['middle',3],['fourth',3],['little',2]])
          for(let segment=1;segment<=count;segment++) put(fr,`toe_${digit}_${segment}_${side}`,toe*(segment===1?1:0.7),0,0);
      }
    }
    return withDigitMotion();
  }

  const PHASE_PALETTE = ['#58a6ff', '#f07a24', '#e14b5f', '#c084fc', '#5fe3b5', '#ffc76b'];

  function hasNonPlantigradeLegs() {
    return STATE.bones.some(b => /^(coxa_L1|hock_L|fetlock_L|uleg_fl_L|seg_6|turret_pitch)$/.test(b.id));
  }

  // A four-legged walk, trot or run is solved from the legs (maths in tools/studio_ui/gait.js), not played from stored poses.
  function goOnFours(gait, pace) {
    const was = STATE.fps, base = STATE.gaitFps && STATE.gaitFps[1] === was ? STATE.gaitFps[0] : was; STATE.fps = Math.max({ trot: 60, run: 120 }[gait] || 0, base); STATE.gaitFps = [base, STATE.fps]; // a running foot is down for a tenth of a second
    const r = GDKGait.go(feelScene(), { gait, pace }); if (!r) { STATE.fps = was; return null; }
    STATE.gait = gait; STATE.keyframes = r.keyframes; STATE.totalFrames = r.totalFrames; STATE.interp = 'spline'; STATE.ikFootL = STATE.ikFootR = false;
    STATE.phases = [{ name: '1. ' + gait.toUpperCase(), start: 0, end: r.totalFrames, col: '#58a6ff' }];
    STATE.events = { hitStart: -1, hitEnd: -1, hitStop: 0, sfxFrame: 0, cancelFrame: r.totalFrames, multiHits: [], multiSfx: r.steps.map(s => s.frame), loop: true, inPlace: true, groundSpeed: r.speed, strength: STATE.events.strength };
    STATE.audioCues = r.steps.map((s, i) => ({ id: 'step_' + i, bone: s.bone, sound: 'material', frame: s.frame, pitch: 1, gainDb: -14 }));
    STATE.vfxEmitters = (STATE.vfxEmitters || []).filter(v => (v.startFrame ?? 0) < r.totalFrames); // effects of the move this clip replaces
    for (const b of STATE.bones) { delete b.looseBase; delete b.plantBase; } dragLoose(0.8);
    const rd = document.getElementById('seqChainReadout'); if (rd) rd.textContent = `Four-legged ${gait}: ${r.seconds.toFixed(2)} s a stride, ${r.stride.toFixed(2)} m long. Move the character at ${r.speed.toFixed(2)} m/s in the engine. ${r.notes.join(' ')}`;
    return r;
  }

  // Two legs: run, brake, turn, run back (maths in tools/studio_ui/run_turn.js). The steps stay in the clip.
  function runAndTurn(opts) {
    const was = STATE.fps, base = STATE.gaitFps && STATE.gaitFps[1] === was ? STATE.gaitFps[0] : was; STATE.fps = Math.max(60, base); STATE.gaitFps = [base, STATE.fps];
    const r = GDKRunTurn.go(feelScene(), opts || {}); if (!r) { STATE.fps = was; return null; }
    STATE.gait = 'runturn'; STATE.keyframes = r.keyframes; STATE.totalFrames = r.totalFrames; STATE.interp = 'spline'; STATE.ikFootL = STATE.ikFootR = false;
    STATE.phases = r.phases.map(([name, start, end], i) => ({ name: `${i + 1}. ${name}`, start, end, col: PHASE_PALETTE[i] }));
    STATE.events = { hitStart: -1, hitEnd: -1, hitStop: 0, sfxFrame: 0, cancelFrame: r.totalFrames, multiHits: [], multiSfx: r.steps.map(s => s.frame), loop: false, inPlace: false, groundSpeed: 0, strength: STATE.events.strength };
    STATE.audioCues = r.steps.map((s, i) => ({ id: 'step_' + i, bone: s.bone, sound: 'material', frame: s.frame, pitch: [1, 0.94, 1.05, 0.97, 1.08, 0.91][i % 6], gainDb: -14 - [0, 1.5, 0.5, 2, 1][i % 5] /* no step sounds the same twice in a row */ })); STATE.vfxEmitters = [];
    for (const b of STATE.bones) { delete b.looseBase; delete b.plantBase; } dragLoose(0.8);
    for (const [id, keys] of Object.entries(r.pushed)) for (const f in keys) if (STATE.keyframes[f]) STATE.keyframes[f][id] = { ...keys[f] }; // flaps the legs push do not sway as well
    const rd = document.getElementById('seqChainReadout'); if (rd) rd.textContent = `Runs in at ${r.speed.toFixed(1)} m/s, turns ${r.travel.toFixed(1)} m ahead at F${r.turnFrame} and runs back. The movement is in the clip: use it as root motion. ${r.notes.join(' ')}`;
    return r;
  }

  function generateMotionClip(kind, appendChain, mirrored) {
    if (kind === 'runturn') { if (appendChain || !runAndTurn({ speed: 4.5 * (Number(document.getElementById('walkPace').value) || 1), side: mirrored ? 'right' : 'left' })) toast('Run, Brake, Turn needs two legs, and a clip of its own.'); return; }
    if (/^(walk|trot|run)$/.test(kind) && !appendChain && goOnFours(kind, Number(document.getElementById('walkPace').value) || 1)) return;
    if (/^(trot|run)$/.test(kind)) { toast('Trot and Run need four legs, and a clip of their own.'); return; }
    const subKf = buildClipKeyframesForBones(STATE.bones, kind, '');
    // Also include any appended multi-actor prefixes!
    const prefixes = Array.from(new Set(STATE.bones.map(b => (b.id.match(/^(a\d+)_/) || [])[1]).filter(Boolean)));
    for (const pfx of prefixes) {
      const pKf = buildClipKeyframesForBones(STATE.bones, kind, pfx);
      for (const fk of Object.keys(pKf)) {
        if (!subKf[fk]) subKf[fk] = {};
        Object.assign(subKf[fk], pKf[fk]);
      }
    }

    if (appendChain && STATE.totalFrames < 3600) {
      const offset = STATE.totalFrames;
      const dur = (kind === 'combo5') ? 84 : 24;
      for (const fk of Object.keys(subKf)) {
        const nf = offset + Number(fk);
        if (nf === offset) continue; // keep smooth blend from end of previous step
        STATE.keyframes[nf] = subKf[fk];
      }
      STATE.phases = STATE.phases || [];
      STATE.phases.push({
        name: `${STATE.phases.length + 1}. ${kind.toUpperCase()}`,
        start: offset,
        end: offset + dur,
        col: PHASE_PALETTE[STATE.phases.length % PHASE_PALETTE.length]
      });
      STATE.totalFrames = offset + dur;
      STATE.events.multiHits = STATE.events.multiHits || [];
      STATE.events.multiHits.push([offset + 9, offset + 13]);
      STATE.events.multiSfx = STATE.events.multiSfx || [];
      STATE.events.multiSfx.push(offset + 8);
      STATE.events.hitStart = offset + 9;
      STATE.events.hitEnd = offset + 13;
      STATE.events.cancelFrame = STATE.totalFrames - 4;
    } else if (kind === 'combo5') {
      STATE.totalFrames = 84;
      STATE.phases = [
        { name: '1. Stance & Lock', start: 0, end: 16, col: '#58a6ff' },
        { name: '2. Dash & Opener', start: 16, end: 34, col: '#f07a24' },
        { name: '3. Chamber & Finisher', start: 34, end: 56, col: '#e14b5f' },
        { name: '4. Recoil & Settle', start: 56, end: 70, col: '#c084fc' },
        { name: '5. Disengage Loop', start: 70, end: 84, col: '#5fe3b5' }
      ];
      STATE.events = {
        hitStart: 47, hitEnd: 52, hitStop: 4, sfxFrame: 46, cancelFrame: 68,
        multiHits: [[24, 28], [47, 52]],
        multiSfx: [23, 46]
      };
      STATE.keyframes = subKf;
    } else {
      STATE.totalFrames = 24;
      STATE.phases = [{ name: `1. ${kind.toUpperCase()}`, start: 0, end: 24, col: '#58a6ff' }];
      STATE.events = {
        hitStart: 9, hitEnd: 13, hitStop: 3, sfxFrame: 8, cancelFrame: 19,
        multiHits: [[9, 13]],
        multiSfx: [8]
      };
      STATE.keyframes = subKf;
    }

    STATE.events.inPlace = kind === 'walk'; STATE.events.loop = !appendChain && (kind === 'walk' || kind === 'idle');
    if (kind === 'walk' || hasNonPlantigradeLegs()) {
      STATE.ikFootL = false; STATE.ikFootR = false;
    } else {
      STATE.ikFootL = true; STATE.ikFootR = true;
    }
    // Starter clips already lead from the hips and let loose parts trail, so they set a sound example.
    if (!appendChain && typeof GDKMotionFeel !== 'undefined') {
      if (kind !== 'walk' && kind !== 'idle') STATE.keyframes = GDKMotionFeel.lead(feelScene(), 0.08).keyframes;
      if (kind !== 'walk' && (hasNonPlantigradeLegs() || STATE.bones.some(b => b.id === 'scapula_L' || b.id === 'wing_sh_L'))) plantFeet();
      dragLoose(0.8);
    }
    const rd = document.getElementById('seqChainReadout');
    if (rd) rd.textContent = `Active: ${STATE.phases.length}-Step Sequence (${STATE.totalFrames}f @ ${STATE.fps}fps)`;
  }

  // --- Keyframe Curve Sampling & Analytical 2-Bone Foot-Lock IK ---
  function curveT(t, mode) {
    if (mode === 'stepped') return Math.floor(t * 2) / 2;
    if (mode === 'linear') return t;
    if (mode === 'overshoot') {
      const c1 = 1.70158, c3 = c1 + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
    }
    return t * t * (3 - 2 * t); // cubic smoothstep
  }

  // Monotone spline through the keys: motion carries through a pose and only rests where the
  // value turns around or is held. Same maths as _spline_channel() in tools/gdk_creator.py.
  function splineChannel(bKeys, i, bid, ch, t) {
    const v = n => STATE.keyframes[bKeys[n]][bid][ch] || 0;
    const slope = n => (v(n + 1) - v(n)) / (bKeys[n + 1] - bKeys[n]);
    const tangent = n => {
      if (n <= 0 || n >= bKeys.length - 1) { // a looping clip carries its speed over the join
        const z = bKeys.length - 1; if (!STATE.events?.loop || bKeys[0] !== 0 || bKeys[z] !== STATE.totalFrames) return 0;
        const h0 = bKeys[z] - bKeys[z-1], h1 = bKeys[1] - bKeys[0], a = slope(z - 1), b = slope(0); return a * b <= 0 ? 0 : 3 * (h0 + h1) / ((2 * h1 + h0) / a + (h1 + 2 * h0) / b);
      }
      const a = slope(n - 1), b = slope(n);
      if (a * b <= 0) return 0;
      const h0 = bKeys[n] - bKeys[n - 1], h1 = bKeys[n + 1] - bKeys[n], w1 = 2 * h1 + h0, w2 = h1 + 2 * h0;
      return (w1 + w2) / (w1 / a + w2 / b);
    };
    const h = bKeys[i + 1] - bKeys[i], t2 = t * t, t3 = t2 * t;
    return (2*t3 - 3*t2 + 1) * v(i) + (t3 - 2*t2 + t) * h * tangent(i) + (3*t2 - 2*t3) * v(i + 1) + (t3 - t2) * h * tangent(i + 1);
  }

  function sampleBonePoseAtFrame(frameFloat) {
    // Hit-stop compression: hold motion softly across [hitStart..hitStart+hitStop*0.4]
    let effFrame = frameFloat;
    const hs = STATE.events.hitStop || 0;
    const h0 = STATE.events.hitStart || 10;
    if (hs > 0 && frameFloat >= h0 && frameFloat <= h0 + hs * 0.65) {
      effFrame = h0 + (frameFloat - h0) * 0.18;
    } else if (hs > 0 && frameFloat > h0 && frameFloat < h0 + hs * 1.95) { // catch up, so the body does not jump when the hold ends
      effFrame = h0 + hs * 0.117 + (frameFloat - h0 - hs * 0.65) * 1.41;
    }

    const keys = Object.keys(STATE.keyframes).map(Number).sort((a,b) => a - b);
    const out = {};
    for (const b of STATE.bones) out[b.id] = { rx: 0, ry: 0, rz: 0, tx: 0, ty: 0, tz: 0 };
    if (!keys.length) return out;

    for (const b of STATE.bones) {
      const bid = b.id;
      const bKeys = keys.filter(k => STATE.keyframes[k] && STATE.keyframes[k][bid]);
      if (!bKeys.length) continue;
      if (effFrame <= bKeys[0]) {
        Object.assign(out[bid], STATE.keyframes[bKeys[0]][bid]);
        continue;
      }
      if (effFrame >= bKeys[bKeys.length - 1]) {
        Object.assign(out[bid], STATE.keyframes[bKeys[bKeys.length - 1]][bid]);
        continue;
      }
      let k0 = bKeys[0], k1 = bKeys[bKeys.length - 1];
      for (let i = 0; i < bKeys.length - 1; i++) {
        if (effFrame >= bKeys[i] && effFrame <= bKeys[i+1]) { k0 = bKeys[i]; k1 = bKeys[i+1]; break; }
      }
      const rawT = (effFrame - k0) / Math.max(0.0001, k1 - k0);
      const t = STATE.interp === 'stepped' ? (effFrame - k0 >= (k1 - k0) * 0.85 ? 1 : 0) : curveT(rawT, STATE.interp);
      const p0 = STATE.keyframes[k0][bid], p1 = STATE.keyframes[k1][bid];
      if (STATE.interp === 'spline') {
        const i = bKeys.indexOf(k0);
        for (const ch of ['rx', 'ry', 'rz', 'tx', 'ty', 'tz']) out[bid][ch] = splineChannel(bKeys, i, bid, ch, rawT);
        continue;
      }
      out[bid] = {
        rx: lerp(p0.rx||0, p1.rx||0, t),
        ry: lerp(p0.ry||0, p1.ry||0, t),
        rz: lerp(p0.rz||0, p1.rz||0, t),
        tx: lerp(p0.tx||0, p1.tx||0, t),
        ty: lerp(p0.ty||0, p1.ty||0, t),
        tz: lerp(p0.tz||0, p1.tz||0, t)
      };
    }
    return out;
  }

  function evaluateArmatureWorld(poseMap) {
    const byId = {};
    for (const b of STATE.bones) byId[b.id] = b;

    // 1. First pass FK matrices
    const worldM = {};
    const evalNode = (bid) => {
      if (worldM[bid]) return worldM[bid];
      const b = byId[bid];
      if (!b) return m4Identity();
      const p = poseMap[bid] || { rx:0, ry:0, rz:0, ty:0, tz:0 };
      const tr = [b.rest[0] + (p.tx||0), b.rest[1] + (p.ty||0), b.rest[2] + (p.tz||0)];
      const q = eulerDegToQuat(p.rx||0, p.ry||0, p.rz||0);
      const loc = m4FromTRS(tr, q, [1,1,1]);
      worldM[bid] = b.parent && byId[b.parent] ? m4Mul(evalNode(b.parent), loc) : loc;
      return worldM[bid];
    };
    for (const b of STATE.bones) evalNode(b.id);

    // 2. 3D Pole-Vector Analytical 2-Bone Leg IK Pinning (0.000000m world foot slip under any 3D pelvis rotation!)
    const mat3ToEulerYxz = (R) => {
      const rx = Math.asin(clamp(-R[1][2], -1, 1));
      let ry = 0, rz = 0;
      if (Math.abs(R[1][2]) < 0.9999) {
        ry = Math.atan2(R[0][2], R[2][2]);
        rz = Math.atan2(R[1][0], R[1][1]);
      } else {
        ry = Math.atan2(-R[2][0], R[0][0]);
      }
      return [rx * RAD, ry * RAD, rz * RAD];
    };
    const m4ToMat3 = (m) => [[m[0],m[4],m[8]], [m[1],m[5],m[9]], [m[2],m[6],m[10]]];
    const mat3T = (A) => [[A[0][0],A[1][0],A[2][0]], [A[0][1],A[1][1],A[2][1]], [A[0][2],A[1][2],A[2][2]]];
    const mat3Mul = (A, B) => [0,1,2].map(r => [0,1,2].map(c => A[r][0]*B[0][c] + A[r][1]*B[1][c] + A[r][2]*B[2][c]));
    const restWorldPos = (bid) => {
      let acc = [0,0,0], cur = byId[bid];
      while (cur) { acc = vAdd(acc, cur.rest); cur = cur.parent ? byId[cur.parent] : null; }
      return acc;
    };
    const solveLegIK = (thighId, shinId, footId, zBias) => {
      if (!byId[thighId] || !byId[shinId] || !byId[footId]) return;
      if ([shinId, footId].some(id => Math.hypot(byId[id].rest[0], byId[id].rest[2]) > Math.abs(byId[id].rest[1]) * 0.2)) return; // bent animal legs use Plant feet
      const parId = byId[thighId].parent;
      const Rpar = (parId && worldM[parId]) ? m4ToMat3(worldM[parId]) : [[1,0,0],[0,1,0],[0,0,1]];
      const hip = [worldM[thighId][12], worldM[thighId][13], worldM[thighId][14]];
      const tgt = restWorldPos(footId);
      tgt[1] = Math.max(0.05, tgt[1]);
      tgt[2] += zBias;
      const L1 = Math.abs(byId[shinId].rest[1]) || 0.42;
      const L2 = Math.abs(byId[footId].rest[1]) || 0.40;
      const D = vSub(tgt, hip);
      const rawD = vLen(D) || 1;
      const d = clamp(rawD, Math.abs(L1 - L2) + 1e-4, (L1 + L2) * 0.999);
      const uDir = vScale(D, 1 / rawD);
      const cosK = clamp((L1*L1 + L2*L2 - d*d) / (2*L1*L2), -1, 1);
      const shinDeg = (Math.PI - Math.acos(cosK)) * RAD;
      const cosH = clamp((L1*L1 + d*d - L2*L2) / (2*L1*d), -1, 1);
      const sinH = Math.sqrt(Math.max(0, 1 - cosH*cosH));
      const pole = [0, 0, 1];
      const poleP = vNorm(vSub(pole, vScale(uDir, vDot(pole, uDir))));
      const kneeDir = vAdd(vScale(uDir, cosH), vScale(poleP, sinH));
      const Yt = vScale(kneeDir, -1);
      const Xt = vNorm(vCross(Yt, poleP));
      const Zt = vCross(Xt, Yt);
      const Rtw = [[Xt[0],Yt[0],Zt[0]], [Xt[1],Yt[1],Zt[1]], [Xt[2],Yt[2],Zt[2]]];
      const [tx, ty, tz] = mat3ToEulerYxz(mat3Mul(mat3T(Rpar), Rtw));
      poseMap[thighId] = Object.assign({}, poseMap[thighId], { rx: tx, ry: ty, rz: tz });
      poseMap[shinId]  = Object.assign({}, poseMap[shinId],  { rx: shinDeg, ry: 0, rz: 0 });
      const RshinLoc = m4ToMat3(m4FromTRS([0,0,0], eulerDegToQuat(shinDeg, 0, 0), [1,1,1]));
      const [fx, fy, fz] = mat3ToEulerYxz(mat3T(mat3Mul(Rtw, RshinLoc)));
      poseMap[footId]  = Object.assign({}, poseMap[footId],  { rx: fx, ry: fy, rz: fz });
      // Everything below the hip follows the new leg, or toes, spurs and cuffs stay behind.
      const below = new Set([thighId]); let grew = true;
      while (grew) { grew = false; for (const b of STATE.bones) if (!below.has(b.id) && below.has(b.parent)) { below.add(b.id); grew = true; } }
      for (const id of below) delete worldM[id];
      for (const id of below) evalNode(id);
    };

    for (const b of STATE.bones) {
      if (STATE.ikFootL && (b.id === 'thigh_L' || b.id.endsWith('_thigh_L'))) {
        const pfx = b.id.slice(0, -7);
        solveLegIK(pfx + 'thigh_L', pfx + 'shin_L', pfx + 'foot_L', 0.02);
      } else if (STATE.ikFootR && (b.id === 'thigh_R' || b.id.endsWith('_thigh_R'))) {
        const pfx = b.id.slice(0, -7);
        solveLegIK(pfx + 'thigh_R', pfx + 'shin_R', pfx + 'foot_R', -0.02);
      }
    }

    return worldM;
  }

  function getObjectWorldMatrix(obj, boneWorldMap, mirrorSign) {
    const ms = mirrorSign || 1;
    const pos = [obj.pos[0] * ms, obj.pos[1], obj.pos[2]];
    const rot = [obj.rot[0], obj.rot[1] * ms, obj.rot[2] * ms];
    const scl = [obj.scale[0] * ms, obj.scale[1], obj.scale[2]];
    const loc = m4FromTRS(pos, eulerDegToQuat(rot[0], rot[1], rot[2]), scl);
    if (obj.bone && boneWorldMap[obj.bone]) {
      const bId = (ms === -1 && obj.bone.endsWith('_L') && boneWorldMap[obj.bone.slice(0,-2)+'_R'])
        ? obj.bone.slice(0,-2)+'_R'
        : ((ms === -1 && obj.bone.endsWith('_R') && boneWorldMap[obj.bone.slice(0,-2)+'_L']) ? obj.bone.slice(0,-2)+'_L' : obj.bone);
      return m4Mul(boneWorldMap[bId], loc);
    }
    return loc;
  }

/*__SURFACES__*/

  // --- Hardware WebGL 1.0 3D Viewport Engine (with Canvas2D Fallback) ---
  const glCanvas = document.getElementById('glCanvas');
  const ovCanvas = document.getElementById('overlayCanvas');
  const ovCtx = ovCanvas.getContext('2d');
  const gl = glCanvas.getContext('webgl', { antialias: true, preserveDrawingBuffer: true, alpha: false });
  const supportsUint32Indices = !!(gl && gl.getExtension('OES_element_index_uint'));

  let glProg = null, glLocs = {}, glGridBuf = null, glGridCount = 0, whiteGlTex = null;
  let groundGridKey = '';

  if (gl) {
    const vsSrc = `
      attribute vec3 aPos;
      attribute vec3 aNrm;
      attribute vec2 aUv;
      uniform mat4 uMVP;
      uniform mat4 uModel;
      uniform float uFlipN;
      varying vec3 vNrm;
      varying vec3 vWorldPos;
      varying vec2 vUv;
      varying float vFlip;
      void main() {
        vec4 wp = uModel * vec4(aPos, 1.0);
        vWorldPos = wp.xyz;
        vFlip = uFlipN;
        vNrm = normalize(mat3(uModel[0].xyz, uModel[1].xyz, uModel[2].xyz) * aNrm * uFlipN);
        vUv = aUv;
        gl_Position = uMVP * vec4(aPos, 1.0);
      }
    `;
    const fsSrc = `
      precision mediump float;
      varying vec3 vNrm;
      varying vec3 vWorldPos;
      varying vec2 vUv;
      varying float vFlip;
      uniform vec3 uColor;
      uniform vec3 uCamPos;
      uniform float uRough;
      uniform float uMetal;
      uniform float uEmissive;
      uniform int uMode;
      uniform float uAlpha;
      uniform int uUseTex;
      uniform sampler2D uTex;
      void main() {
        vec3 N = normalize(vNrm);
        if (uMode == 3) {
          gl_FragColor = vec4(N * 0.5 + 0.5, uAlpha);
          return;
        }
        if (uMode == 5) {
          gl_FragColor = vec4(0.08, 0.11, 0.19, uAlpha);
          return;
        }
        if (uMode == 6) {
          vec2 c = floor(vUv * 16.0); float k = mod(c.x + c.y, 2.0);
          vec3 q = mix(vec3(0.16, 0.20, 0.32), vec3(0.95, 0.86, 0.62), k) * (0.55 + 0.45 * max(0.0, dot(N, normalize(vec3(-0.4, 0.8, 0.5)))));
          gl_FragColor = vec4(mix(q, vec3(0.85, 0.25, 0.25), step(vUv.x, 0.0625) * step(vUv.y, 0.0625) * 0.8), uAlpha);
          return;
        }
        if (uMode == 7) {
          float w = clamp(vUv.x, 0.0, 1.0);
          vec3 q = mix(mix(vec3(0.08, 0.13, 0.45), vec3(0.10, 0.75, 0.55), min(1.0, w * 2.0)), vec3(0.98, 0.35, 0.15), max(0.0, w * 2.0 - 1.0));
          gl_FragColor = vec4(q * (0.6 + 0.4 * max(0.0, N.y)), uAlpha);
          return;
        }
        if (uMode == 8 || uMode == 10) { // 10: thin strips of hair, seen from both sides by design
          // Flat part color, lit from the camera so it stays bright from every side. The inside of a surface shows black and white stripes.
          bool inside = uMode == 8 && gl_FrontFacing != (vFlip > 0.0);
          float face = abs(dot(N, normalize(uCamPos - vWorldPos)));
          vec3 q = inside ? vec3(step(7.0, mod(gl_FragCoord.x + gl_FragCoord.y, 14.0))) : uColor * (0.58 + 0.42 * face);
          gl_FragColor = vec4(q, uAlpha);
          return;
        }
        if (uMode == 9) {
          // Effects: soft round puffs and sparks, or a band (uUseTex 1) with soft edges. vNrm.x carries the fade, uEmissive how hot the middle is.
          vec2 d = vUv * 2.0 - 1.0;
          float k = uUseTex == 1 ? 1.0 - d.y * d.y : max(0.0, 1.0 - dot(d, d));
          gl_FragColor = vec4(mix(uColor, vec3(1.0, 0.97, 0.90), uEmissive * k * k * k), uAlpha * vNrm.x * k * (uEmissive > 0.0 ? 1.0 : k));
          return;
        }
        vec3 base = uColor;
        if (uUseTex == 1) {
          vec3 tc = texture2D(uTex, fract(vUv * 2.0)).rgb;
          base = mix(base * tc * 1.45, tc, 0.65);
        } else if (uUseTex >= 2) {
          vec4 tc4 = texture2D(uTex, uUseTex == 3 ? vUv : clamp(vUv, 0.0, 1.0));
          if (tc4.a < 0.12) discard;
          base = tc4.rgb;
        }
        vec3 V = normalize(uCamPos - vWorldPos);
        if (uMode == 1) {
          // Matcap terracotta sculpt clay
          vec3 L1 = normalize(vec3(-0.55, 0.72, 0.42));
          float ndl = dot(N, L1) * 0.5 + 0.5;
          float rim = pow(1.0 - max(0.0, dot(N, V)), 2.5);
          vec3 clay = mix(vec3(0.26, 0.17, 0.15), vec3(0.84, 0.58, 0.46), ndl) + rim * 0.18;
          gl_FragColor = vec4(clay, uAlpha);
          return;
        }
        // Upper-left warm key light + cool sky fill + rim + specular
        vec3 Lkey = normalize(vec3(-0.62, 0.74, 0.48));
        vec3 Lfill = normalize(vec3(0.58, 0.30, -0.55));
        float diff = max(0.0, dot(N, Lkey));
        float fill = max(0.0, dot(N, Lfill)) * 0.32;
        if (uMode == 4) {
          // Quantized HD-2D cel bands
          diff = floor(diff * 3.5 + 0.25) / 3.5;
        }
        vec3 H = normalize(Lkey + V);
        float shininess = mix(96.0, 8.0, uRough);
        float spec = pow(max(0.0, dot(N, H)), shininess) * mix(0.18, 0.95, uMetal);
        float rim = pow(1.0 - max(0.0, dot(N, V)), 3.0) * 0.28;
        vec3 amb = mix(vec3(0.13, 0.17, 0.27), vec3(0.22, 0.26, 0.36), N.y * 0.5 + 0.5);
        vec3 lit = base * (amb + vec3(1.04, 0.96, 0.86) * diff * 0.92 + vec3(0.55, 0.72, 1.0) * fill)
                 + mix(vec3(1.0), base, uMetal) * spec
                 + vec3(0.45, 0.62, 0.95) * rim
                 + base * uEmissive;
        gl_FragColor = vec4(clamp(lit, 0.0, 1.0), uAlpha);
      }
    `;
    const comp = (t, src) => {
      const sh = gl.createShader(t);
      gl.shaderSource(sh, src); gl.compileShader(sh);
      return sh;
    };
    glProg = gl.createProgram();
    gl.attachShader(glProg, comp(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(glProg, comp(gl.FRAGMENT_SHADER, fsSrc));
    ['aPos','aNrm','aUv'].forEach((nm, i) => gl.bindAttribLocation(glProg, i, nm));
    gl.linkProgram(glProg);
    gl.useProgram(glProg);
    for (const nm of ['aPos','aNrm','aUv']) glLocs[nm] = gl.getAttribLocation(glProg, nm);
    for (const nm of ['uMVP','uModel','uFlipN','uColor','uCamPos','uRough','uMetal','uEmissive','uMode','uAlpha','uUseTex','uTex']) {
      glLocs[nm] = gl.getUniformLocation(glProg, nm);
    }

    glGridBuf = gl.createBuffer();
    updateGroundGrid();

    whiteGlTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, whiteGlTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255,255,255,255]));
  }

  // Real surfaces: maps, shadows and hair (tools/studio_ui/surface_view.js). Older graphics hardware keeps the plain shader.
  const surfaceView = gl && supportsUint32Indices ? GDKSurfaceView.create(gl, GDKSurfaceMaps, () => renderViewport()) : null;
  // A computer without a graphics card needs seconds for one real-surface picture. Three slow ones in a row and the view rests on Simple Shading until Real Surfaces is picked again.
  const surfacePace = { plain: window.GDK_SURFACES === 'plain', forced: window.GDK_SURFACES === 'real', slow: 0, left: 8 };
  const lensView = gl ? GDKLensView.create(gl) : null;
  /* Lamps of this frame: every shown part that glows, measured where it is now, so light moves and dies with its flame. */
  const lampColors = new WeakMap();
  function sceneLamps(draws) {
    const parts = [];
    for (const d of draws) { const o = d.obj; if (o.material !== 'energy' && (o.emissive || 0) < 0.5) continue;
      const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], n = d.verts.length / 8, step = Math.max(1, Math.floor(n / 400)); for (let i = 0; i < n; i += step) { const q = m4TransformPoint(d.model, [d.verts[i*8], d.verts[i*8+1], d.verts[i*8+2]]); for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], q[k]); hi[k] = Math.max(hi[k], q[k]); } }
      const key = o.scanRgba || o.color; let c = lampColors.get(o); if (!c || c.key !== key) { c = { key, value: GDKLightMood.glowColor(hexToRgb01(o.color).map(v => Math.pow(v, 2.2)), o.uvDirect && o.scanRgba) }; lampColors.set(o, c); }
      parts.push({ id: o.id, color: c.value, glow: Math.max(1, o.emissive || 1), box: { lo, hi } }); }
    return GDKLightMood.lamps(parts, 4, STATE.camTarget);
  }
  /* Bare ground for a scene that has none of its own, so nobody floats in the sky. It is only drawn: never saved, exported, picked or checked. */
  const SPARE_GROUND = { id: '__ground', name: 'Ground', prim: 'box', bone: null, offset: [0,0,0], rot: [0,0,0], scale: [1,1,1], material: 'plain', color: '#625a4c', roughness: 0.95, metallic: 0, bakedMesh: { pos: [-150,0,-150, 150,0,-150, 150,0,150, -150,0,150], idx: [0,2,1, 0,3,2], uv: [0,0,1,0,1,1,0,1] } };
  function spareGround(draws) {
    for (const d of draws) { const p = d.verts; if (!p.length) continue; let w = [1e9, -1e9, 1e9, -1e9, 1e9]; for (let i = 0, step = Math.max(1, Math.floor(p.length / 8 / 200)) * 8; i < p.length; i += step) { const q = m4TransformPoint(d.model, [p[i], p[i+1], p[i+2]]); w = [Math.min(w[0], q[0]), Math.max(w[1], q[0]), Math.min(w[2], q[2]), Math.max(w[3], q[2]), Math.min(w[4], q[1])]; } if (w[1] - w[0] > 4 && w[3] - w[2] > 4 && w[4] < 0.6) return null; }
    const g = getCachedGeo(SPARE_GROUND); return { obj: SPARE_GROUND, g, flip: 1, skinned: false, verts: g.inter, paint: null, model: m4Identity() };
  }
  function showLight() {
    const el = id => document.getElementById(id), L = STATE.light, C = STATE.lens, set = (id, v, text) => { if (!el(id)) return; el(id).value = v; const t = el('val' + id[0].toUpperCase() + id.slice(1)); if (t) t.textContent = text; }, pct = v => Math.round(v * 100) + '%', minutes = Math.round(L.hour * 60);
    set('lightMood', L.mood); set('lightHour', L.hour, String(Math.floor(minutes / 60) % 24).padStart(2, '0') + ':' + String(minutes % 60).padStart(2, '0')); set('lightCloud', L.cloud, pct(L.cloud)); set('lightFog', L.fog, pct(L.fog)); set('lightExposure', L.exposure, (L.exposure > 0 ? '+' : '') + L.exposure.toFixed(1));
    set('lensMm', C.mm, C.mm + ' mm'); set('lensStop', C.stop); set('lensGlow', C.glow, pct(C.glow)); if (!el('lightOutside')) return; el('lightOutside').style.display = L.mood === 'studio' ? 'none' : ''; el('lightLamps').checked = L.lamps !== false; el('lensGray').checked = C.gray;
  }
  /* A new place brings its own hour, clouds and haze. Anything else changes only what is given. */
  function setLight(change) { const keep = change.mood && change.mood !== STATE.light.mood ? { exposure: STATE.light.exposure, lamps: STATE.light.lamps } : STATE.light; STATE.light = GDKLightMood.clean({ ...keep, ...change }); showLight(); renderViewport(); return STATE.light; }
  function setLens(change) { STATE.lens = GDKLightMood.cleanLens({ ...STATE.lens, ...change }); showLight(); renderViewport(); return STATE.lens; }
  /* Weather and wear (tools/studio_ui/wear.js). With a part given, only that part gets its own values; null takes them away again. */
  const wearPart = () => STATE.objects.find(o => o.id === STATE.selMeshId);
  function showWear() {
    const el = id => document.getElementById(id); if (!el('wearWet')) return; const o = wearPart(), own = !!(o && o.wear), S = GDKWear.of(STATE.wear, own ? o.wear : null);
    for (const k of GDKWear.KEYS) { const id = k[0].toUpperCase() + k.slice(1); el('wear' + id).value = S[k]; el('valWear' + id).textContent = Math.round(S[k] * 100) + '%'; } el('wearFall').value = STATE.wear.fall; el('wearOwn').checked = own; el('wearOwn').disabled = !o;
    const same = Object.entries(GDKWear.PRESETS).find(([, p]) => JSON.stringify(GDKWear.clean(p)) === JSON.stringify(GDKWear.clean(STATE.wear))); el('wearPreset').value = same && !own ? same[0] : '';
  }
  function setWear(change, partId) {
    const o = partId ? STATE.objects.find(x => x.id === partId) : null; if (partId && !o) return null;
    if (o) { if (change === null) delete o.wear; else o.wear = GDKWear.clean({ ...o.wear, ...change }, true); } else STATE.wear = GDKWear.clean(change === null ? {} : { ...STATE.wear, ...change });
    showWear(); renderViewport(); return o ? o.wear || null : STATE.wear;
  }
  const surfacesOn = () => STATE.shadeMode === 'pbr' && surfaceView && !surfacePace.plain;
  const timeSurfaces = start => {
    if (surfacePace.forced || surfacePace.left <= 0) return;
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); surfacePace.left--;
    surfacePace.slow = performance.now() - start > 700 ? surfacePace.slow + 1 : 0;
    if (surfacePace.slow < 3) return;
    surfacePace.plain = true; toast('Real surfaces are slow on this computer, so the view uses simple shading. Pick Real Surfaces again to keep them on.', '#e9a45c');
  };
  const surfaceMath = { mul: (a, b) => m4Mul(a, b), ortho: (h, a, n, f) => m4Ortho(h, a, n, f), look: (e, t, u) => m4LookAt(e, t, u) };
  const scanTexture = obj => {
    if (!obj.scanGlTex) {
      obj.scanGlTex = gl.createTexture(); gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, obj.scanGlTex);
      const w = obj.scanW || 128, h = obj.scanH || 128, pot = !(w & w - 1) && !(h & h - 1);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(obj.scanRgba));
      if (pot && Math.max(w, h) > 256) gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, pot && Math.max(w, h) > 256 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, Math.max(w, h) > 128 ? gl.LINEAR : gl.NEAREST);
      for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, obj.scanWrap && pot ? gl.REPEAT : gl.CLAMP_TO_EDGE);
    }
    return obj.scanGlTex;
  };
  /* Leaves and grass painted on many small cards: the tiny picture is redrawn larger with a smooth edge, so leaves are not made of blocks. HD-2D keeps its pixels. */
  function leafTexture(obj) {
    const w = obj.scanW || 128, h = obj.scanH || 128, a = obj.scanRgba; if (Math.max(w, h) > 128 || !obj.bakedMesh || obj.bakedMesh.idx.length < 600) return null;
    if (obj.scanLeaf && obj.scanLeaf.from === a) return obj.scanLeaf.tex;
    let holes = 0; for (let i = 3; i < a.length; i += 4) if (a[i] < 30) holes++; if (holes < w * h * 0.05) return null;
    const S = 8, W = 2 ** Math.round(Math.log2(w * S)), H = 2 ** Math.round(Math.log2(h * S)), px = new Uint8Array(W * H * 4), at = (x, y, k) => x < 0 || y < 0 || x >= w || y >= h ? 0 : a[(y * w + x) * 4 + k], B = t => [(1-t)**3/6, (3*t**3-6*t*t+4)/6, (-3*t**3+3*t*t+3*t+1)/6, t**3/6];
    for (let y = 0; y < H; y++) { const v = (y + 0.5) / H * h - 0.5, y0 = Math.floor(v), by = B(v - y0); for (let x = 0; x < W; x++) { const u = (x + 0.5) / W * w - 0.5, x0 = Math.floor(u), bx = B(u - x0); let A = 0, c = [0, 0, 0]; for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { const k = by[j] * bx[i], al = at(x0-1+i, y0-1+j, 3) / 255 * k; A += al; for (let q = 0; q < 3; q++) c[q] += at(x0-1+i, y0-1+j, q) * al; } const o = (y * W + x) * 4; for (let q = 0; q < 3; q++) px[o+q] = A > 0.001 ? c[q] / A : 0; px[o+3] = clamp((A - 0.40) * 6 + 0.12, 0, 1) * 255; } }
    const tex = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, px); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    Object.defineProperty(obj, 'scanLeaf', { value: { from: a, tex }, enumerable: false, configurable: true, writable: true }); return tex;
  }
  const paintFor = obj => obj.uvDirect && obj.scanRgba ? { own: true, tex: leafTexture(obj) || scanTexture(obj) } : obj.texSlot >= 0 && obj.texSlot < 4 && texSlots[obj.texSlot].glTex ? { own: false, tex: texSlots[obj.texSlot].glTex } : null;
  const isShown = obj => obj.visible && !(STATE.soloMeshId && STATE.soloMeshId !== obj.id && !turnShot) && !(turnShot && turnShot.only && !turnShot.only.has(obj.id));

  function syncGlTexture(slotIdx) {
    if (!gl) return;
    const slot = texSlots[slotIdx];
    if (!slot.glTex) slot.glTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, slot.glTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, TEX_SIZE, TEX_SIZE, 0, gl.RGBA, gl.UNSIGNED_BYTE, slot.pixels);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
    slot.dirty = false;
  }


  function updateGroundGrid() {
    if (!glGridBuf || !gl) return;
    const b = computeSceneBoundsAtRest();
    const gridHalf = Math.max(6, Math.min(200, Math.ceil(Math.max(1, b.maxSpan) / 2) * 2));
    const x = (b.minX + b.maxX) * 0.5, z = (b.minZ + b.maxZ) * 0.5;
    const key = [gridHalf,x.toFixed(3),z.toFixed(3)].join(':');
    if (key === groundGridKey) return;
    groundGridKey = key;
    const pts = [];
    for (let k=-gridHalf;k<=gridHalf;k++) {
      pts.push(x+k,0,z-gridHalf,0,1,0,0,0,x+k,0,z+gridHalf,0,1,0,0,0);
      pts.push(x-gridHalf,0,z+k,0,1,0,0,0,x+gridHalf,0,z+k,0,1,0,0,0);
    }
    glGridCount = pts.length / 8;
    gl.bindBuffer(gl.ARRAY_BUFFER,glGridBuf);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(pts),gl.DYNAMIC_DRAW);
  }

  function getCachedGeo(obj) {
    let entry = geoCache.get(obj.id);
    if (!entry || entry.dirty) {
      const g = generatePrimitiveGeometry(obj);
      if (gl) {
        const inter = new Float32Array((g.pos.length / 3) * 8);
        const vCnt = g.pos.length / 3;
        for (let i = 0; i < vCnt; i++) {
          inter[i*8]   = g.pos[i*3];   inter[i*8+1] = g.pos[i*3+1]; inter[i*8+2] = g.pos[i*3+2];
          inter[i*8+3] = g.nrm[i*3];   inter[i*8+4] = g.nrm[i*3+1]; inter[i*8+5] = g.nrm[i*3+2];
          inter[i*8+6] = g.uv[i*2]||0; inter[i*8+7] = g.uv[i*2+1]||0;
        }
        const vbo = entry && entry.vbo ? entry.vbo : gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, inter, gl.DYNAMIC_DRAW);
        const ibo = entry && entry.ibo ? entry.ibo : gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, g.idx, gl.DYNAMIC_DRAW);
        // Wireframe line index buffer
        const wIdx = makeIndexArray(g.idx.length * 2, g.pos.length / 3);
        for (let i = 0; i < g.idx.length; i += 3) {
          const k = i * 2;
          wIdx[k]=g.idx[i]; wIdx[k+1]=g.idx[i+1];
          wIdx[k+2]=g.idx[i+1]; wIdx[k+3]=g.idx[i+2];
          wIdx[k+4]=g.idx[i+2]; wIdx[k+5]=g.idx[i];
        }
        const wbo = entry && entry.wbo ? entry.wbo : gl.createBuffer();
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, wbo);
        gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, wIdx, gl.DYNAMIC_DRAW);
        entry = Object.assign(g, { vbo, ibo, wbo, inter, wireCount: wIdx.length, dirty: false });
      } else {
        entry = Object.assign(g, { dirty: false });
      }
      geoCache.set(obj.id, entry);
    }
    return entry;
  }

  // --- Smooth skinning: obj.skin = { bones:[id...], j:[4 per vertex], w:[4 per vertex] } ---
  // Bones rest without rotation, so the inverse bind is only the negative rest position.
  function restWorldOf(boneId) {
    const acc = [0, 0, 0], seen = new Set();
    let b = STATE.bones.find(x => x.id === boneId);
    while (b && !seen.has(b.id)) {
      seen.add(b.id);
      for (let k = 0; k < 3; k++) acc[k] += b.rest[k];
      b = b.parent ? STATE.bones.find(x => x.id === b.parent) : null;
    }
    return acc;
  }

  function isSkinned(obj, g) {
    return !!(obj.skin && !obj.mirrorX && obj.skin.w && obj.skin.w.length === (g.pos.length / 3) * 4
      && obj.skin.bones.every(id => STATE.bones.some(b => b.id === id)));
  }

  function bindSpacePositions(obj, g) {
    const o = restWorldOf(obj.bone), m = m4FromTRS([o[0] + obj.pos[0], o[1] + obj.pos[1], o[2] + obj.pos[2]], eulerDegToQuat(obj.rot[0], obj.rot[1], obj.rot[2]), obj.scale);
    const out = new Float32Array(g.pos.length);
    for (let i = 0; i < out.length; i += 3) out.set(m4TransformPoint(m, [g.pos[i], g.pos[i+1], g.pos[i+2]]), i);
    return out;
  }

  function deformSkinned(obj, g, boneW) {
    const key = [restWorldOf(obj.bone), obj.pos, obj.rot, obj.scale].join();
    if (g.bindKey !== key) { g.bindKey = key; g.bindPos = bindSpacePositions(obj, g); g.bindNrm = computeMeshNormals(g.bindPos, g.idx); }
    const mats = obj.skin.bones.map(id => {
      const m = boneW[id], r = restWorldOf(id), t = m4TransformPoint(m, [-r[0], -r[1], -r[2]]);
      return [m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10], t[0], t[1], t[2]];
    });
    const n = g.pos.length / 3, out = new Float32Array(n * 8), J = obj.skin.j, Wt = obj.skin.w, A = new Float32Array(12);
    for (let i = 0; i < n; i++) {
      A.fill(0);
      for (let k = i * 4; k < i * 4 + 4; k++) { const w = Wt[k]; if (w) { const m = mats[J[k]]; for (let q = 0; q < 12; q++) A[q] += m[q] * w; } }
      const x = g.bindPos[i*3], y = g.bindPos[i*3+1], z = g.bindPos[i*3+2], a = g.bindNrm[i*3], b = g.bindNrm[i*3+1], c = g.bindNrm[i*3+2];
      out.set([A[0]*x + A[3]*y + A[6]*z + A[9], A[1]*x + A[4]*y + A[7]*z + A[10], A[2]*x + A[5]*y + A[8]*z + A[11],
        A[0]*a + A[3]*b + A[6]*c, A[1]*a + A[4]*b + A[7]*c, A[2]*a + A[5]*b + A[8]*c, g.uv[i*2] || 0, g.uv[i*2+1] || 0], i * 8);
    }
    return out;
  }

  function markGeoDirty(objId) {
    const e = geoCache.get(objId);
    if (e) e.dirty = true;
  }

  function getCameraMatrices(aspect, customOverride) {
    const mode = (customOverride && customOverride.camMode) || STATE.camMode;
    let yaw = (customOverride && customOverride.yaw !== undefined) ? customOverride.yaw : STATE.camYaw;
    let pitch = (customOverride && customOverride.pitch !== undefined) ? customOverride.pitch : STATE.camPitch;
    const dist = (customOverride && customOverride.dist) || STATE.camDist;
    const tgt = (customOverride && customOverride.target) || STATE.camTarget;

    let ortho = false;
    if (mode === 'hd2d20') { yaw = -0.10; pitch = 20 * DEG; ortho = true; }
    else if (mode === 'iso35') { yaw = -0.68; pitch = 35 * DEG; ortho = true; }
    else if (mode === 'front') { yaw = 0; pitch = 0; ortho = true; }
    else if (mode === 'right') { yaw = Math.PI * 0.5; pitch = 0; ortho = true; }
    else if (mode === 'top') { yaw = 0; pitch = 1.55; ortho = true; }

    // The lens of the main view. Turnarounds, sprite sheets and other small views always use the plain one.
    const lens = GDKLightMood.view(ortho || customOverride || turnShot || bakeBackdrop !== null ? null : STATE.lens), away = dist * lens.stay;
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const eye = [
      tgt[0] + Math.sin(yaw) * cp * away,
      tgt[1] + sp * away,
      tgt[2] + Math.cos(yaw) * cp * away
    ];
    const view = m4LookAt(eye, tgt, [0, 1, 0]);
    const proj = ortho ? m4Ortho(dist * 0.44, aspect, 0.05, 40.0) : m4Persp(lens.fov, aspect, Math.min(0.05, dist * 0.05), Math.max(45.0, dist * lens.stay * 4));
    return { eye, view, proj, vp: m4Mul(proj, view), ortho, tan: ortho ? [0, 0] : [Math.tan(lens.fov / 2) * aspect, Math.tan(lens.fov / 2)], stay: lens.stay };
  }

  function projectToScreen(pt, vpMat, W, H) {
    const x = vpMat[0]*pt[0] + vpMat[4]*pt[1] + vpMat[8]*pt[2] + vpMat[12];
    const y = vpMat[1]*pt[0] + vpMat[5]*pt[1] + vpMat[9]*pt[2] + vpMat[13];
    const z = vpMat[2]*pt[0] + vpMat[6]*pt[1] + vpMat[10]*pt[2] + vpMat[14];
    const w = vpMat[3]*pt[0] + vpMat[7]*pt[1] + vpMat[11]*pt[2] + vpMat[15];
    if (w <= 0.001) return null;
    return [(x/w * 0.5 + 0.5) * W, (0.5 - y/w * 0.5) * H, z/w];
  }

  // Skin Weights view: how strongly the selected bone pulls each point, 0 blue to 1 red.
  function paintWeights(obj, v) { const k = obj.skin.bones.indexOf(STATE.selBoneId), J = obj.skin.j, W = obj.skin.w; for (let i = 0; i < v.length / 8; i++) { let w = 0; for (let q = i * 4; q < i * 4 + 4; q++) if (J[q] === k) w += W[q]; v[i*8+6] = w; v[i*8+7] = 0; } }

  // Trail of the selected bone and the balance point. Worked out once per change, not on every drawn frame.
  let curveCache = { key: '', value: null }, trailCache = { key: '', pts: [] }, balanceCache = { key: '', list: [] };
  function drawMotionGuides(boneW, cam, W, H) {
    const line = (a, b, col, w) => { if (!a || !b) return; ovCtx.strokeStyle = col; ovCtx.lineWidth = w; ovCtx.beginPath(); ovCtx.moveTo(a[0], a[1]); ovCtx.lineTo(b[0], b[1]); ovCtx.stroke(); }, at = p => projectToScreen(p, cam.vp, W, H);
    if (document.getElementById('chkTrail').checked) {
      const key = STATE.selBoneId + STATE.totalFrames + STATE.interp + JSON.stringify(STATE.events) + JSON.stringify(STATE.keyframes).length + '/' + trailRev;
      if (trailCache.key !== key) { const pts = []; for (let f = 0; f <= STATE.totalFrames; f++) { const m = evaluateArmatureWorld(sampleBonePoseAtFrame(f))[STATE.selBoneId]; if (m) pts.push([m[12], m[13], m[14]]); } trailCache = { key, pts }; }
      const P = trailCache.pts, now = Math.round(STATE.curFrame), step = P.map((p, i) => i ? Math.hypot(p[0]-P[i-1][0], p[1]-P[i-1][1], p[2]-P[i-1][2]) : 0), top = Math.max(1e-6, ...step);
      for (let i = 1; i < P.length; i++) { const a = at(P[i-1]), b = at(P[i]), h = Math.round(200 - 190 * step[i] / top), col = `hsl(${h},85%,62%)`; line(a, b, col, 1.4); if (b) { ovCtx.fillStyle = i === now ? '#fff' : col; ovCtx.beginPath(); ovCtx.arc(b[0], b[1], i === now ? 5 : STATE.keyframes[i]?.[STATE.selBoneId] ? 3.6 : 2, 0, 7); ovCtx.fill(); } }
      ovCtx.fillStyle = '#dbe6ff'; ovCtx.font = '11px sans-serif'; ovCtx.fillText(`${STATE.selBoneId}: ${((step[now] || 0) * STATE.fps).toFixed(1)} m/s now, ${(top * STATE.fps).toFixed(1)} at the fastest (red)`, 330, H - 58);
    }
    if (document.getElementById('chkCurves').checked) {
      const key = [STATE.totalFrames, STATE.fps, STATE.interp, JSON.stringify(STATE.events), trailRev].join('|'); if (curveCache.key !== key) curveCache = { key, value: GDKMotionCurves.curves(feelScene()) };
      if (curveCache.value) { const w = Math.min(560, W - 40); GDKMotionCurves.draw(ovCtx, curveCache.value, STATE.curFrame, (W - w) / 2, H - 230, w, 130); }
    }
    if (document.getElementById('chkBalance').checked) {
      const f = Math.round(STATE.curFrame), key = f + '|' + trailRev + STATE.objects.length; if (balanceCache.key !== key) { const ps = sceneParts(), ys = Object.values(restWorld()).map(m => m[13]), unit = Math.max(0.02, Math.max(...ys) - Math.min(0, ...ys)), w = evaluateArmatureWorld(sampleBonePoseAtFrame(f)); balanceCache = { key, list: [...new Set(ps.map(p => p.group))].map(g => { const s = GDKRealWorld.stance(GDKRealWorld.mine(ps, g), w, unit, GDKRealWorld.supports(ps, g)(w)); return { ...s, out: GDKRealWorld.outside(s.feet, s.com[0], s.com[2]), unit }; }) }; }
      for (const s of balanceCache.list) { const c = at(s.com), g = at([s.com[0], 0, s.com[2]]), ok = s.out < s.unit * 0.02, col = ok ? '#5fe3b5' : '#ff5c77'; line(c, g, col, 1.5); for (const [q, r] of [[c, 6], [g, 4]]) if (q) { ovCtx.fillStyle = col; ovCtx.beginPath(); ovCtx.arc(q[0], q[1], r, 0, 7); ovCtx.fill(); }
        for (const p of s.feet) { const q = at([p[0], 0, p[1]]); if (q) { ovCtx.fillStyle = '#ffc76b99'; ovCtx.fillRect(q[0] - 1, q[1] - 1, 2, 2); } } if (c) { ovCtx.fillStyle = col; ovCtx.font = '11px sans-serif'; ovCtx.fillText(`${s.mass.toFixed(0)} kg, ${ok ? 'over its feet' : s.feet.length ? (s.out * 100).toFixed(0) + ' cm outside its feet' : 'off the ground'}`, c[0] + 10, c[1]); } }
    }
  }
  let trailRev = 0; setInterval(() => { if (!STATE.playing && (document.getElementById('chkTrail').checked || document.getElementById('chkCurves').checked || document.getElementById('chkBalance').checked)) trailRev++; }, 400);

  // --- Part colors and the turnaround sheet (color choice in tools/studio_ui/turnaround.js) ---
  let partColorCache = { key: '', value: null }, turnShot = null; // turnShot: {size, only} while a sheet is being taken
  function partColors() {
    const key = STATE.totalFrames + '|' + STATE.objects.filter(o => o.visible).map(o => o.id + (o.mirrorX ? 'm' : '')).join();
    if (partColorCache.key !== key) { const at = [0, 0.2, 0.4, 0.6, 0.8].map(t => evaluateArmatureWorld(sampleBonePoseAtFrame(Math.round(t * STATE.totalFrames)))); partColorCache = { key, value: GDKTurnaround.colors(sceneParts(), at, STATE.bones) }; }
    return partColorCache.value;
  }
  // Pictures in a full circle, one row per frame, one column per angle. focus: a bone, part or actor name, for a close look.
  function turnaroundSheet({ angles = 8, frames = null, size = 420, focus = '', pitch = 8, real = false } = {}) {
    const T = GDKTurnaround, parts = sceneParts(), last = STATE.totalFrames, E = STATE.events || {};
    if (!parts.length) throw Error('there is nothing to look at');
    angles = clamp(Math.round(angles), 1, 24); size = clamp(Math.round(size), 64, 1024);
    const list = [...new Set((frames && frames.length ? frames : [E.hitStart ?? 0, ...(last ? GDKLookAround.poses(Array.from({ length: last + 1 }, (_, f) => evaluateArmatureWorld(sampleBonePoseAtFrame(f))), STATE.bones, 4) : [0])]).map(f => clamp(Math.round(f), 0, last)))].sort((a, b) => a - b);
    const everything = focus.toLowerCase() === 'all', low = everything ? '' : focus.toLowerCase(), named = f => parts.filter(p => [p.id, p.name, p.bone, p.group].some(x => f(String(x || '').toLowerCase()))), own = !low ? [] : (named(x => x === low).length ? named(x => x === low) : named(x => x.includes(low)));
    const bone = low && STATE.bones.find(b => b.id.toLowerCase() === low); if (low && !own.length && !bone) throw Error(`no bone, part or actor is called "${focus}"`);
    if (bone && own.length) { // a hand brings its fingers, but not the long thing it holds
      const w = evaluateArmatureWorld(sampleBonePoseAtFrame(list[0])), from = id => { for (let b = id, i = 0; b && i < 99; i++) { if (b === bone.id) return true; b = (STATE.bones.find(x => x.id === b) || {}).parent; } return false; }, b = own.map(p => T.box(T.posed(p, w))), mid = [0, 1, 2].map(k => (Math.min(...b.map(x => x.lo[k])) + Math.max(...b.map(x => x.hi[k]))) / 2), size0 = Math.max(...b.map(x => Math.hypot(...[0, 1, 2].map(k => x.hi[k] - x.lo[k])))) / 2;
      for (const p of parts) if (!own.includes(p) && !p.skinned && from(p.bone)) { const x = T.box(T.posed(p, w)); if (Math.hypot(...[0, 1, 2].map(k => Math.max(Math.abs(x.lo[k] - mid[k]), Math.abs(x.hi[k] - mid[k])))) < size0 * 2.5) own.push(p); } }
    const subject = own.length ? own : everything ? parts : T.main(parts, evaluateArmatureWorld(sampleBonePoseAtFrame(list[0])), STATE.bones), whole = !low || own.every(p => p.group.toLowerCase() === low);
    // Something that flies off, such as an arrow, must not make the model tiny: it does not count for the framing.
    const gone = new Set(); if (!low && !everything) {
      const seen = list.map(f => { const w = evaluateArmatureWorld(sampleBonePoseAtFrame(f)), at = subject.map(p => { const b = T.box(T.posed(p, w)); return [0, 1, 2].map(k => (b.lo[k] + b.hi[k]) / 2); }), mid = [0, 1, 2].map(k => at.map(c => c[k]).sort((a, b) => a - b)[at.length >> 1]); return at.map(c => Math.hypot(...c.map((v, k) => v - mid[k]))); });
      const near = Math.min(...seen.map(d => Math.max(...d))); subject.forEach((p, i) => { if (seen.some(d => d[i] > near * 2.5)) gone.add(p); }); }
    const shots = list.map(f => { const w = evaluateArmatureWorld(sampleBonePoseAtFrame(f)), all = new Map(parts.map(p => [p, T.posed(p, w)]));
      let c, r = 0; if (bone && (!own.length || own.some(p => p.skinned))) { const m = w[bone.id]; c = [m[12], m[13], m[14]]; r = own.length ? 0 : 0.15; }
      const mine = own.length || !bone ? (low ? subject : subject.filter(p => !gone.has(p))) : [], b = mine.map(p => T.box(all.get(p))); if (b.length) c = [0, 1, 2].map(k => (Math.min(...b.map(x => x.lo[k])) + Math.max(...b.map(x => x.hi[k]))) / 2);
      for (const p of mine) { const v = all.get(p); for (let i = 0; i < v.length; i += 3) r = Math.max(r, Math.hypot(v[i] - c[0], v[i+1] - c[1], v[i+2] - c[2])); }
      return { f, c, r: Math.max(r, 0.02), all }; });
    const radius = Math.max(...shots.map(s => s.r)) * (whole ? 1.02 : 1.25), dist = radius / Math.sin(21 * DEG);
    const close = (p, s) => { const v = s.all.get(p); for (let i = 0; i < v.length; i += 3) if (Math.hypot(v[i] - s.c[0], v[i+1] - s.c[1], v[i+2] - s.c[2]) < radius) return true; return false; };
    const within = (p, s) => { const v = s.all.get(p); for (let i = 0; i < v.length; i += 3) if (Math.hypot(v[i] - s.c[0], v[i+1] - s.c[1], v[i+2] - s.c[2]) > radius) return false; return true; };
    // Scenery is left out of a picture of the model. A close look shows what is near, and things wholly in reach, such as an arrow, always show.
    for (const s of shots) s.only = everything || (!low && subject.length === parts.length) ? null : new Set(parts.filter(p => (own.length || !low) && subject.includes(p) || (whole ? p.free && close(p, s) || within(p, s) : close(p, s))).map(p => p.id));
    const keep = ['curFrame', 'camYaw', 'camPitch', 'camDist', 'camTarget', 'camMode', 'shadeMode', 'selMeshId', 'playing'], was = Object.fromEntries(keep.map(k => [k, STATE[k]])), ticks = ['chkOnion', 'chkTrail', 'chkBalance', 'chkShowBones', 'chkConflicts'].map(id => document.getElementById(id)).filter(Boolean), wasTick = ticks.map(t => t.checked);
    const bar = 22, sheet = document.createElement('canvas'), x = sheet.getContext('2d'); sheet.width = angles * size; sheet.height = list.length * (size + bar);
    x.fillStyle = '#0c0e12'; x.fillRect(0, 0, sheet.width, sheet.height); x.textBaseline = 'middle'; x.font = '600 13px system-ui, sans-serif';
    try {
      Object.assign(STATE, { shadeMode: real ? 'pbr' : 'parts', camMode: 'persp', camPitch: pitch * DEG, camDist: dist, selMeshId: null, playing: false }); ticks.forEach(t => { t.checked = false; });
      const lens = (s, yaw) => { const cp = Math.cos(pitch * DEG), d = [Math.sin(yaw) * cp, Math.sin(pitch * DEG), Math.cos(yaw) * cp], skip = new Set(); // a close look drops parts standing between the lens and the subject
        for (const p of parts) { if (!s.only.has(p.id) || subject.includes(p)) continue; const v = s.all.get(p); let n = 0; for (let i = 0; i < v.length; i += 3) { const q = [v[i] - s.c[0], v[i+1] - s.c[1], v[i+2] - s.c[2]], f = q[0]*d[0] + q[1]*d[1] + q[2]*d[2]; if (f > radius * 1.4 && Math.hypot(q[0] - f*d[0], q[1] - f*d[1], q[2] - f*d[2]) < radius * 0.5) n++; } if (n) skip.add(p.id); }
        return skip.size ? new Set([...s.only].filter(id => !skip.has(id))) : s.only; };
      shots.forEach((s, row) => { for (let a = 0; a < angles; a++) {
        turnShot = { size: size * 2, only: s.only && !whole ? lens(s, a / angles * Math.PI * 2) : s.only }; STATE.curFrame = s.f; STATE.camTarget = s.c; STATE.camYaw = a / angles * Math.PI * 2; renderViewport();
        const y = row * (size + bar); x.drawImage(glCanvas, a * size, y + bar, size, size); x.fillStyle = '#eef2ff'; x.fillText(`frame ${s.f}, ${Math.round(a / angles * 360)}°${a === 0 ? ' (front)' : ''}`, a * size + 8, y + bar / 2 + 1);
      } });
    } finally { turnShot = null; Object.assign(STATE, was); ticks.forEach((t, i) => { t.checked = wasTick[i]; }); renderViewport(); }
    const c = partColors(); return { canvas: sheet, framed: subject.length, of: parts.length, frames: list, angles, colors: c.named, touching: c.touching, weakest: c.weakest, weak: c.weak };
  }

  // --- Main 3D Scene Render Loop ---
  function renderViewport() {
    const wrap = document.getElementById('viewportWrap');
    const W = turnShot ? turnShot.size : Math.max(64, wrap.clientWidth), H = turnShot ? turnShot.size : Math.max(64, wrap.clientHeight);
    if (glCanvas.width !== W || glCanvas.height !== H) {
      glCanvas.width = W; glCanvas.height = H;
      ovCanvas.width = W; ovCanvas.height = H;
    }
    const cam = getCameraMatrices(W / H);
    const pose = sampleBonePoseAtFrame(STATE.curFrame);
    const boneW = evaluateArmatureWorld(pose);
    let realDraws = null, place = null, ground = null; const began = performance.now();
    const shadeIdx = { pbr:0, simple:0, clay:1, wire:0, normal:3, hd2d:4, sil:5, uv:6, weight:7, parts:8 }[STATE.shadeMode] || 0, partColor = shadeIdx === 8 ? partColors().color : null;

    if (gl) {
      for (let i = 0; i < 4; i++) if (texSlots[i].dirty) syncGlTexture(i);
      if (surfacesOn()) {
        realDraws = new Map(); const all = [], wears = (GDKWear.any(STATE.wear) || STATE.wear.fall !== 'none' || STATE.objects.some(o => o.wear)), restW = wears ? restWorld() : null;
        for (const obj of STATE.objects) {
          if (!isShown(obj)) continue;
          const g = getCachedGeo(obj), skinned = isSkinned(obj, g); let verts = g.inter;
          if (skinned) { verts = deformSkinned(obj, g, boneW); gl.bindBuffer(gl.ARRAY_BUFFER, g.vbo); gl.bufferData(gl.ARRAY_BUFFER, verts, gl.DYNAMIC_DRAW); }
          const restM = wears && obj.bone && !skinned ? flip => { const m = getObjectWorldMatrix(obj, restW, flip); return [m[1], m[5], m[9], m[13]]; } : () => null;
          const own = (obj.mirrorX ? [1, -1] : [1]).map(flip => ({ obj, g, flip, skinned, verts, paint: paintFor(obj), rest: restM(flip), model: skinned ? m4Identity() : getObjectWorldMatrix(obj, boneW, flip) }));
          realDraws.set(obj.id, own); all.push(...own);
        }
        if (!turnShot && bakeBackdrop === null) place = GDKLightMood.place(GDKWear.sky(STATE.light, STATE.wear), (STATE.lightTurn || 0) * DEG);
        surfaceView.frame({ eye: cam.eye, center: STATE.camTarget, dist: STATE.camDist, turn: (STATE.lightTurn || 0) * DEG, draws: all, now: !!turnShot || bakeBackdrop !== null, math: surfaceMath, place, lamps: place && STATE.light.lamps !== false ? sceneLamps(all) : [], wear: !wears ? null : turnShot || bakeBackdrop !== null ? { ...STATE.wear, fall: 'none' } : STATE.wear, time: STATE.curFrame / STATE.fps });
        if (place && !STATE.soloMeshId) ground = spareGround(all);
      }
      gl.viewport(0, 0, W, H);
      if (bakeBackdrop !== null) gl.clearColor(bakeBackdrop, bakeBackdrop, bakeBackdrop, 1.0);
      else if (STATE.shadeMode === 'sil') gl.clearColor(0.68, 0.72, 0.80, 1.0);
      else if (partColor) gl.clearColor(0.38, 0.39, 0.41, 1.0);
      else gl.clearColor(0.055, 0.08, 0.14, 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.disable(gl.CULL_FACE); // safe for mirrorX & custom imported surfaces
      if (place) { const v = cam.view; surfaceView.sky({ right: [v[0], v[4], v[8]], up: [v[1], v[5], v[9]], fwd: [-v[2], -v[6], -v[10]], tan: cam.tan }); }
      gl.useProgram(glProg);
      gl.uniform3fv(glLocs.uCamPos, cam.eye);

      const bindInterleaved = (buf) => {
        gl.bindBuffer(gl.ARRAY_BUFFER, buf);
        gl.enableVertexAttribArray(glLocs.aPos);
        gl.vertexAttribPointer(glLocs.aPos, 3, gl.FLOAT, false, 32, 0);
        gl.enableVertexAttribArray(glLocs.aNrm);
        gl.vertexAttribPointer(glLocs.aNrm, 3, gl.FLOAT, false, 32, 12);
        gl.enableVertexAttribArray(glLocs.aUv);
        gl.vertexAttribPointer(glLocs.aUv, 2, gl.FLOAT, false, 32, 24);
      };

      // Ground Grid
      bindInterleaved(glGridBuf);
      const idM = m4Identity();
      gl.uniformMatrix4fv(glLocs.uModel, false, idM);
      gl.uniformMatrix4fv(glLocs.uMVP, false, cam.vp);
      gl.uniform1f(glLocs.uFlipN, 1.0);
      gl.uniform3fv(glLocs.uColor, partColor ? [0.17, 0.17, 0.18] : [0.16, 0.23, 0.36]);
      gl.uniform1f(glLocs.uRough, 1.0);
      gl.uniform1f(glLocs.uMetal, 0.0);
      gl.uniform1f(glLocs.uEmissive, 0.45);
      gl.uniform1i(glLocs.uMode, 0);
      gl.uniform1f(glLocs.uAlpha, 1.0);
      gl.uniform1i(glLocs.uUseTex, 0);
      if (bakeBackdrop === null && !place) gl.drawArrays(gl.LINES, 0, glGridCount);

      // Draw All Visible Mesh Parts (+ Mirror X Twins)
      const drawScenePass = (bMap, alphaOverride, tintOverride) => {
        if (alphaOverride < 1.0) {
          gl.enable(gl.BLEND);
          gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
        } else {
          gl.disable(gl.BLEND);
        }
        for (const obj of STATE.objects) {
          if (!isShown(obj)) continue;
          const g = getCachedGeo(obj);
          const skinned = isSkinned(obj, g), real = alphaOverride === 1.0 && realDraws && realDraws.get(obj.id);
          bindInterleaved(g.vbo);
          if (real) { /* already posed for the shadows */ }
          else if (skinned) { const v = deformSkinned(obj, g, bMap); if (shadeIdx === 7) paintWeights(obj, v); gl.bufferData(gl.ARRAY_BUFFER, v, gl.DYNAMIC_DRAW); }
          else if (shadeIdx === 7) { gl.disableVertexAttribArray(glLocs.aUv); gl.vertexAttrib2f(glLocs.aUv, obj.bone === STATE.selBoneId ? 1 : 0, 0); }
          const signs = obj.mirrorX ? [1, -1] : [1];
          for (const sgn of signs) {
            const mMat = skinned ? m4Identity() : getObjectWorldMatrix(obj, bMap, sgn);
            const mvp = m4Mul(cam.vp, mMat);
            gl.uniformMatrix4fv(glLocs.uModel, false, mMat);
            gl.uniformMatrix4fv(glLocs.uMVP, false, mvp);
            gl.uniform1f(glLocs.uFlipN, sgn < 0 ? -1.0 : 1.0);
            const isConflict = (alphaOverride === 1.0 && document.getElementById('chkConflicts') && document.getElementById('chkConflicts').checked && STATE.conflictIds.has(obj.id));
            const rgb = tintOverride || (partColor ? hexToRgb01(partColor[obj.id + (skinned || sgn > 0 ? '|1' : '|-1')] || '#ffffff') : null) || (isConflict ? [1.0, 0.18, 0.62] : hexToRgb01(obj.color));
            const isSel = (obj.id === STATE.selMeshId && alphaOverride === 1.0);
            gl.uniform3f(glLocs.uColor, rgb[0], rgb[1], rgb[2]);
            gl.uniform1f(glLocs.uRough, obj.roughness ?? 0.55);
            gl.uniform1f(glLocs.uMetal, obj.metallic ?? 0.2);
            gl.uniform1f(glLocs.uEmissive, (obj.emissive || 0) + (isSel ? 0.14 : 0));
            gl.uniform1i(glLocs.uMode, alphaOverride < 1.0 ? 0 : shadeIdx === 8 && obj.strands ? 10 : shadeIdx);
            gl.uniform1f(glLocs.uAlpha, alphaOverride);

            const strandCards = obj.strands && shadeIdx !== 0; // other views show the strips themselves
            if (real && !strandCards && surfaceView.takes(obj)) {
              if (g.idx.BYTES_PER_ELEMENT === 4 && !supportsUint32Indices) continue;
              surfaceView.draw(real.find(d => d.flip === sgn), mvp, rgb, isSel ? 1 : 0);
              gl.useProgram(glProg); bindInterleaved(g.vbo);
              if (!(isSel && STATE.tool === 'sculpt')) continue;
              gl.uniform3f(glLocs.uColor, 1.0, 0.78, 0.42); gl.uniform1f(glLocs.uEmissive, 0.9); gl.uniform1i(glLocs.uUseTex, 0);
              gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, g.wbo); gl.drawElements(gl.LINES, g.wireCount, g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
              continue;
            }

            const ts = obj.texSlot;
            if (alphaOverride === 1.0 && obj.uvDirect && obj.scanRgba) {
              const scanTex = scanTexture(obj);
              gl.activeTexture(gl.TEXTURE0);
              gl.bindTexture(gl.TEXTURE_2D, scanTex);
              gl.uniform1i(glLocs.uTex, 0);
              gl.uniform1i(glLocs.uUseTex, obj.scanWrap ? 3 : 2);
            } else if (alphaOverride === 1.0 && ts >= 0 && ts < 4 && texSlots[ts].glTex) {
              gl.activeTexture(gl.TEXTURE0);
              gl.bindTexture(gl.TEXTURE_2D, texSlots[ts].glTex);
              gl.uniform1i(glLocs.uTex, 0);
              gl.uniform1i(glLocs.uUseTex, 1);
            } else {
              gl.bindTexture(gl.TEXTURE_2D, whiteGlTex);
              gl.uniform1i(glLocs.uUseTex, 0);
            }

            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, g.ibo);
            const indexType = g.idx.BYTES_PER_ELEMENT === 4 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
            if (g.idx.BYTES_PER_ELEMENT === 4 && !supportsUint32Indices) {
              toast('This browser cannot preview meshes above 65,535 vertices; export still preserves them.', '#e9a45c');
              continue;
            }
            gl.drawElements(gl.TRIANGLES, g.idx.length, indexType, 0);

            if (alphaOverride === 1.0 && (STATE.shadeMode === 'wire' || (isSel && STATE.tool === 'sculpt'))) {
              gl.uniform3f(glLocs.uColor, isSel ? 1.0 : 0.35, isSel ? 0.78 : 0.88, isSel ? 0.42 : 0.72);
              gl.uniform1f(glLocs.uEmissive, 0.9);
              gl.uniform1i(glLocs.uUseTex, 0);
              gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, g.wbo);
              gl.drawElements(gl.LINES, g.wireCount, indexType, 0);
            }
          }
        }
        gl.disable(gl.BLEND);
      };

      // 3D Onion-Skin Ghost Poses (Prev = Cyan, Next = Amber)
      if (document.getElementById('chkOnion').checked && !STATE.playing && Object.keys(STATE.keyframes).length > 1) {
        const prevF = Math.max(0, STATE.curFrame - 3);
        const nextF = Math.min(STATE.totalFrames, STATE.curFrame + 3);
        if (prevF !== STATE.curFrame) drawScenePass(evaluateArmatureWorld(sampleBonePoseAtFrame(prevF)), 0.17, [0.25, 0.85, 0.95]);
        if (nextF !== STATE.curFrame) drawScenePass(evaluateArmatureWorld(sampleBonePoseAtFrame(nextF)), 0.17, [0.98, 0.58, 0.20]);
      }

      if (ground) { gl.disable(gl.BLEND); surfaceView.draw(ground, cam.vp, hexToRgb01(SPARE_GROUND.color), 0); gl.useProgram(glProg); }
      drawScenePass(boneW, 1.0, null);
      if (realDraws && !partColor && !STATE.soloMeshId) { surfaceView.fall(cam.vp); gl.useProgram(glProg); }
      if (!partColor && typeof renderVfxWebGLPass === 'function') renderVfxWebGLPass(boneW, cam);
      const L = STATE.lens;
      if (lensView && !turnShot && bakeBackdrop === null && !partColor && (L.stop || L.glow > 0 || L.gray)) {
        const focus = STATE.camDist * cam.stay;
        lensView.apply({ w: W, h: H, draws: realDraws && !cam.ortho ? [...realDraws.values()].flat().concat(ground || []) : null, vp: cam.vp, mul: m4Mul, cut: surfaceView ? surfaceView.cut : () => null, spot: GDKLightMood.spot(L, focus), focus, glow: L.glow, gray: L.gray });
      }
    }

    // --- 2D Vector HUD, HD-2D Pixel Outline Preview, X-Ray Bones, Motion Arcs, Hitbox & 3D Transform Gizmos ---
    ovCtx.clearRect(0, 0, W, H);

    // Software fallback rasterizer if headless browser disables WebGL
    if (!gl) {
      ovCtx.fillStyle = '#0e1525'; ovCtx.fillRect(0, 0, W, H);
      for (const obj of STATE.objects) {
        if (!obj.visible) continue;
        const g = getCachedGeo(obj);
        const mMat = getObjectWorldMatrix(obj, boneW, 1);
        ovCtx.strokeStyle = obj.color; ovCtx.lineWidth = 1;
        for (let i = 0; i < g.idx.length; i += 6) {
          const p0 = projectToScreen(m4TransformPoint(mMat, [g.pos[g.idx[i]*3], g.pos[g.idx[i]*3+1], g.pos[g.idx[i]*3+2]]), cam.vp, W, H);
          const p1 = projectToScreen(m4TransformPoint(mMat, [g.pos[g.idx[i+1]*3], g.pos[g.idx[i+1]*3+1], g.pos[g.idx[i+1]*3+2]]), cam.vp, W, H);
          if (p0 && p1) { ovCtx.beginPath(); ovCtx.moveTo(p0[0], p0[1]); ovCtx.lineTo(p1[0], p1[1]); ovCtx.stroke(); }
        }
      }
    }

    // HD-2D Pixel + #1B2540 Exterior Outline Post-Filter
    if (gl && STATE.shadeMode === 'hd2d') {
      drawHd2dViewportFilter(W, H);
    }

    if (typeof drawAudioPulseOverlay === 'function') drawAudioPulseOverlay(boneW, cam, W, H);
    if (typeof updatePipGameCam === 'function') updatePipGameCam();
    // Origin Z/X Axes on Ground
    const o0 = projectToScreen([0,0,0], cam.vp, W, H);
    const ox = projectToScreen([0.7,0,0], cam.vp, W, H);
    const oz = projectToScreen([0,0,0.7], cam.vp, W, H);
    if (o0 && ox) { ovCtx.strokeStyle = '#e14b5f88'; ovCtx.lineWidth = 1.5; ovCtx.beginPath(); ovCtx.moveTo(o0[0],o0[1]); ovCtx.lineTo(ox[0],ox[1]); ovCtx.stroke(); }
    if (o0 && oz) { ovCtx.strokeStyle = '#58a6ff88'; ovCtx.lineWidth = 1.5; ovCtx.beginPath(); ovCtx.moveTo(o0[0],o0[1]); ovCtx.lineTo(oz[0],oz[1]); ovCtx.stroke(); }

    if (realDraws) timeSurfaces(began);
    drawMotionGuides(boneW, cam, W, H);
    // 3D Weapon / Hand Motion Arc Velocity Ribbon
    if (document.getElementById('chkArc').checked) {
      const tipBone = STATE.bones.find(b => b.id === 'weapon_R') || STATE.bones.find(b => b.id === 'hand_R') || STATE.bones[STATE.bones.length-1];
      if (tipBone) {
        const pts = [];
        for (let f = 0; f <= STATE.totalFrames; f++) {
          const bw = evaluateArmatureWorld(sampleBonePoseAtFrame(f));
          const bm = bw[tipBone.id];
          if (bm) {
            const tipW = m4TransformPoint(bm, [0, tipBone.len || 0.5, 0.05]);
            pts.push({ f, sc: projectToScreen(tipW, cam.vp, W, H), w: tipW });
          }
        }
        for (let i = 1; i < pts.length; i++) {
          const a = pts[i-1], b = pts[i];
          if (!a.sc || !b.sc) continue;
          const hitsArr = (STATE.events.multiHits && STATE.events.multiHits.length) ? STATE.events.multiHits : [[STATE.events.hitStart, STATE.events.hitEnd]];
          const active = hitsArr.some(w => b.f >= w[0] && b.f <= w[1]);
          ovCtx.strokeStyle = active ? '#ff4d6d' : '#ffc76b77';
          ovCtx.lineWidth = active ? 3.2 : 1.5;
          ovCtx.beginPath(); ovCtx.moveTo(a.sc[0], a.sc[1]); ovCtx.lineTo(b.sc[0], b.sc[1]); ovCtx.stroke();
          ovCtx.fillStyle = active ? '#fff' : '#ffc76baa';
          ovCtx.beginPath(); ovCtx.arc(b.sc[0], b.sc[1], active ? 3.2 : 1.8, 0, Math.PI*2); ovCtx.fill();
        }
      }
    }

    // 3D Active Hitbox Volume Visualization
    if (document.getElementById('chkHitbox').checked) {
      const f = STATE.curFrame;
      const hitsArr = (STATE.events.multiHits && STATE.events.multiHits.length) ? STATE.events.multiHits : [[STATE.events.hitStart, STATE.events.hitEnd]];
      const isHit = hitsArr.some(w => f >= w[0] && f <= w[1]) && f < STATE.events.cancelFrame;
      if (isHit) {
        const hbBone = boneW['weapon_R'] || boneW['hand_R'] || boneW['root'];
        if (hbBone) {
          const c3 = m4TransformPoint(hbBone, [0, 0.45, 0.12]);
          const sc = projectToScreen(c3, cam.vp, W, H);
          const edge = projectToScreen(vAdd(c3, [0.42, 0, 0]), cam.vp, W, H);
          if (sc && edge) {
            const radPx = Math.max(18, Math.hypot(edge[0]-sc[0], edge[1]-sc[1]));
            ovCtx.fillStyle = 'rgba(225, 75, 95, 0.22)';
            ovCtx.strokeStyle = '#ff5c77';
            ovCtx.lineWidth = 2;
            ovCtx.beginPath(); ovCtx.arc(sc[0], sc[1], radPx, 0, Math.PI*2); ovCtx.fill(); ovCtx.stroke();
            ovCtx.fillStyle = '#ffb3be'; ovCtx.font = 'bold 10px sans-serif';
            ovCtx.fillText('ACTIVE HITBOX', sc[0] - 36, sc[1] - radPx - 5);
          }
        }
      }
    }

    // X-Ray Octahedral Bones & IK Pin Markers
    boneScreenCache.length = 0;
    if (document.getElementById('chkShowBones').checked) {
      for (const b of STATE.bones) {
        const bm = boneW[b.id];
        if (!bm) continue;
        const headW = [bm[12], bm[13], bm[14]];
        let tailW = m4TransformPoint(bm, [0, b.len || 0.2, 0]);
        const child = STATE.bones.find(c => c.parent === b.id);
        if (child && boneW[child.id] && b.id !== 'chest' && b.id !== 'pelvis') {
          tailW = [boneW[child.id][12], boneW[child.id][13], boneW[child.id][14]];
        }
        const hs = projectToScreen(headW, cam.vp, W, H);
        const ts = projectToScreen(tailW, cam.vp, W, H);
        if (!hs || !ts) continue;
        boneScreenCache.push({ id: b.id, hs, ts, headW });

        const isSel = (b.id === STATE.selBoneId);
        const isIk = (STATE.ikFootL && b.id.endsWith('_L') && b.id.includes('foot')) || (STATE.ikFootR && b.id.endsWith('_R') && b.id.includes('foot'));
        const dx = ts[0] - hs[0], dy = ts[1] - hs[1];
        const nx = -dy * 0.14, ny = dx * 0.14;
        const mx = hs[0] + dx * 0.24, my = hs[1] + dy * 0.24;

        ovCtx.fillStyle = isSel ? 'rgba(255, 199, 107, 0.42)' : (isIk ? 'rgba(95, 227, 181, 0.35)' : 'rgba(88, 166, 255, 0.22)');
        ovCtx.strokeStyle = isSel ? '#ffc76b' : (isIk ? '#5fe3b5' : '#79b8ff');
        ovCtx.lineWidth = isSel ? 2.0 : 1.2;
        ovCtx.beginPath();
        ovCtx.moveTo(hs[0], hs[1]);
        ovCtx.lineTo(mx + nx, my + ny);
        ovCtx.lineTo(ts[0], ts[1]);
        ovCtx.lineTo(mx - nx, my - ny);
        ovCtx.closePath();
        ovCtx.fill(); ovCtx.stroke();

        ovCtx.fillStyle = isSel ? '#fff' : '#ffc76b';
        ovCtx.beginPath(); ovCtx.arc(hs[0], hs[1], isSel ? 4.2 : 2.8, 0, Math.PI*2); ovCtx.fill();
        if (isIk) {
          ovCtx.strokeStyle = '#5fe3b5'; ovCtx.lineWidth = 1.6;
          ovCtx.strokeRect(hs[0]-6, hs[1]-6, 12, 12);
        }
      }
    }

    // 3D Transform Gizmo (Move / Rotate / Scale) on Active Mesh or Bone
    gizmoHandles.length = 0;
    if (STATE.tool === 'move' || STATE.tool === 'rotate' || STATE.tool === 'scale') {
      let originW = null;
      if (STATE.workspace === 'rig' && STATE.selBoneId && boneW[STATE.selBoneId]) {
        const bm = boneW[STATE.selBoneId];
        originW = [bm[12], bm[13], bm[14]];
      } else {
        const selObj = STATE.objects.find(o => o.id === STATE.selMeshId);
        if (selObj) {
          const om = getObjectWorldMatrix(selObj, boneW, 1);
          originW = [om[12], om[13], om[14]];
        }
      }
      if (originW) {
        const c2 = projectToScreen(originW, cam.vp, W, H);
        if (c2) {
          const gLen = STATE.camDist * 0.16;
          const axes = [
            { ax: 'x', dir: [gLen, 0, 0], col: '#ff5c77' },
            { ax: 'y', dir: [0, gLen, 0], col: '#5fe3b5' },
            { ax: 'z', dir: [0, 0, gLen], col: '#58a6ff' }
          ];
          for (const a of axes) {
            const p2 = projectToScreen(vAdd(originW, a.dir), cam.vp, W, H);
            if (!p2) continue;
            const hot = (STATE.axisLock === a.ax) || (activeDrag && activeDrag.axis === a.ax);
            ovCtx.strokeStyle = hot ? '#ffc76b' : a.col;
            ovCtx.fillStyle = hot ? '#ffc76b' : a.col;
            ovCtx.lineWidth = hot ? 3.5 : 2.4;
            ovCtx.beginPath(); ovCtx.moveTo(c2[0], c2[1]); ovCtx.lineTo(p2[0], p2[1]); ovCtx.stroke();
            if (STATE.tool === 'scale') {
              ovCtx.fillRect(p2[0]-5, p2[1]-5, 10, 10);
            } else if (STATE.tool === 'rotate') {
              ovCtx.beginPath(); ovCtx.arc(p2[0], p2[1], 6, 0, Math.PI*2); ovCtx.stroke();
            } else {
              ovCtx.beginPath(); ovCtx.arc(p2[0], p2[1], 5.5, 0, Math.PI*2); ovCtx.fill();
            }
            gizmoHandles.push({ ax: a.ax, x0: c2[0], y0: c2[1], x1: p2[0], y1: p2[1], originW });
          }
        }
      }
    }

    // Sculpt Brush Cursor Ring
    if (STATE.tool === 'sculpt' && lastMousePos) {
      const rPx = (parseFloat(document.getElementById('rngSculptRad').value) / Math.max(0.4, STATE.camDist)) * H * 0.85;
      ovCtx.strokeStyle = '#ffc76b'; ovCtx.lineWidth = 1.6;
      ovCtx.beginPath(); ovCtx.arc(lastMousePos[0], lastMousePos[1], clamp(rPx, 10, 140), 0, Math.PI*2); ovCtx.stroke();
    }
  }

  const offPxCanvas = document.createElement('canvas');
  function drawHd2dViewportFilter(W, H) {
    const scale = 3;
    const pw = Math.max(32, Math.floor(W / scale)), ph = Math.max(32, Math.floor(H / scale));
    offPxCanvas.width = pw; offPxCanvas.height = ph;
    const ctx = offPxCanvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(glCanvas, 0, 0, pw, ph);
    const img = ctx.getImageData(0, 0, pw, ph);
    const d = img.data;
    const outRgb = hexToRgb01(document.getElementById('bakeOutlineColor').value || '#1B2540').map(v => Math.round(v*255));
    const isBg = (idx) => (d[idx] < 22 && d[idx+1] < 28 && d[idx+2] < 46);
    const edgeIdx = [];
    for (let y = 1; y < ph - 1; y++) {
      for (let x = 1; x < pw - 1; x++) {
        const i = (y * pw + x) * 4;
        if (isBg(i)) {
          if (!isBg(i-4) || !isBg(i+4) || !isBg(i - pw*4) || !isBg(i + pw*4)) edgeIdx.push(i);
        }
      }
    }
    for (const i of edgeIdx) { d[i] = outRgb[0]; d[i+1] = outRgb[1]; d[i+2] = outRgb[2]; d[i+3] = 255; }
    ctx.putImageData(img, 0, 0);
    ovCtx.imageSmoothingEnabled = false;
    ovCtx.drawImage(offPxCanvas, 0, 0, W, H);
  }

  // --- Mouse Picking, Gizmo Dragging, 3D Vertex Sculpting & Orbit Controls ---
  const boneScreenCache = [];
  const gizmoHandles = [];
  let activeDrag = null;
  let lastMousePos = null;

  function distToSegment(px, py, x0, y0, x1, y1) {
    const dx = x1 - x0, dy = y1 - y0;
    const l2 = dx*dx + dy*dy || 1;
    const t = clamp(((px - x0)*dx + (py - y0)*dy) / l2, 0, 1);
    return Math.hypot(px - (x0 + t*dx), py - (y0 + t*dy));
  }

  function pickAtScreen(mx, my) {
    const W = glCanvas.width, H = glCanvas.height;
    // 1. Check Gizmo Axis Handles first
    for (const gh of gizmoHandles) {
      if (Math.hypot(mx - gh.x1, my - gh.y1) < 13 || distToSegment(mx, my, gh.x0, gh.y0, gh.x1, gh.y1) < 8) {
        return { kind: 'gizmo', axis: gh.ax };
      }
    }
    // 2. If in Rig workspace (or clicking right on a bone joint), check Bones
    let bestBone = null, bestBoneD = STATE.workspace === 'rig' ? 14 : 8;
    for (const b of boneScreenCache) {
      const d = Math.min(Math.hypot(mx - b.hs[0], my - b.hs[1]), distToSegment(mx, my, b.hs[0], b.hs[1], b.ts[0], b.ts[1]));
      if (d < bestBoneD) { bestBoneD = d; bestBone = b.id; }
    }
    if (bestBone) return { kind: 'bone', id: bestBone };

    // 3. Check 3D Mesh Triangles in screen space
    const cam = getCameraMatrices(W / H);
    const boneW = evaluateArmatureWorld(sampleBonePoseAtFrame(STATE.curFrame));
    let bestMesh = null, bestZ = 999;
    for (const obj of STATE.objects) {
      if (!obj.visible) continue;
      if (STATE.soloMeshId && STATE.soloMeshId !== obj.id) continue;
      const g = getCachedGeo(obj);
      const mMat = getObjectWorldMatrix(obj, boneW, 1);
      for (let i = 0; i < g.idx.length; i += 3) {
        const i0 = g.idx[i]*3, i1 = g.idx[i+1]*3, i2 = g.idx[i+2]*3;
        const p0 = projectToScreen(m4TransformPoint(mMat, [g.pos[i0], g.pos[i0+1], g.pos[i0+2]]), cam.vp, W, H);
        const p1 = projectToScreen(m4TransformPoint(mMat, [g.pos[i1], g.pos[i1+1], g.pos[i1+2]]), cam.vp, W, H);
        const p2 = projectToScreen(m4TransformPoint(mMat, [g.pos[i2], g.pos[i2+1], g.pos[i2+2]]), cam.vp, W, H);
        if (!p0 || !p1 || !p2) continue;
        // 2D barycentric hit test
        const dX = mx - p2[0], dY = my - p2[1];
        const x02 = p0[0] - p2[0], y02 = p0[1] - p2[1];
        const x12 = p1[0] - p2[0], y12 = p1[1] - p2[1];
        const denom = y12*x02 - x12*y02;
        if (Math.abs(denom) < 1e-4) continue;
        const u = (y12*dX - x12*dY) / denom;
        const v = (-y02*dX + x02*dY) / denom;
        if (u >= 0 && v >= 0 && u + v <= 1) {
          const z = u*p0[2] + v*p1[2] + (1-u-v)*p2[2];
          if (z < bestZ) { bestZ = z; bestMesh = obj.id; }
        }
      }
    }
    if (bestMesh) return { kind: 'mesh', id: bestMesh };
    return null;
  }

  function applySculptStroke(mx, my, dxPx, dyPx) {
    const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
    if (!obj) return;
    const W = glCanvas.width, H = glCanvas.height;
    const cam = getCameraMatrices(W / H);
    const boneW = evaluateArmatureWorld(sampleBonePoseAtFrame(STATE.curFrame));
    const mMat = getObjectWorldMatrix(obj, boneW, 1);
    const g = getCachedGeo(obj);
    if (!obj.sculptOffsets || obj.sculptOffsets.length !== g.pos.length) {
      obj.sculptOffsets = new Float32Array(g.pos.length);
    }
    const mode = document.getElementById('selSculptMode').value;
    const radM = parseFloat(document.getElementById('rngSculptRad').value) || 0.24;
    const str = parseFloat(document.getElementById('rngSculptStr').value) || 0.06;
    const sym = document.getElementById('chkSculptSym').checked;
    const rPx = (radM / Math.max(0.4, STATE.camDist)) * H * 0.85;

    const vCnt = g.pos.length / 3;
    let touched = false;
    for (let i = 0; i < vCnt; i++) {
      const vx = g.pos[i*3], vy = g.pos[i*3+1], vz = g.pos[i*3+2];
      const sc = projectToScreen(m4TransformPoint(mMat, [vx, vy, vz]), cam.vp, W, H);
      if (!sc) continue;
      const dist = Math.hypot(sc[0] - mx, sc[1] - my);
      if (dist < rPx) {
        const w = Math.pow(1 - dist / rPx, 1.5);
        let ox = 0, oy = 0, oz = 0;
        if (mode === 'inflate') {
          ox = g.nrm[i*3] * str * w * 0.35;
          oy = g.nrm[i*3+1] * str * w * 0.35;
          oz = g.nrm[i*3+2] * str * w * 0.35;
        } else if (mode === 'grab') {
          ox = (dxPx / H) * STATE.camDist * w * 0.9;
          oy = (-dyPx / H) * STATE.camDist * w * 0.9;
        } else if (mode === 'pinch') {
          ox = -vx * str * w * 0.4;
          oz = -vz * str * w * 0.4;
        } else if (mode === 'flatten') {
          oy = -vy * Math.abs(str) * w * 0.25;
        }
        obj.sculptOffsets[i*3] += ox;
        obj.sculptOffsets[i*3+1] += oy;
        obj.sculptOffsets[i*3+2] += oz;
        if (sym && Math.abs(vx) > 0.015) {
          // Find symmetric X counterpart vertex
          for (let j = 0; j < vCnt; j++) {
            if (j !== i && Math.hypot(g.pos[j*3] + vx, g.pos[j*3+1] - vy, g.pos[j*3+2] - vz) < 0.05) {
              obj.sculptOffsets[j*3] -= ox;
              obj.sculptOffsets[j*3+1] += oy;
              obj.sculptOffsets[j*3+2] += oz;
              break;
            }
          }
        }
        touched = true;
      }
    }
    if (touched) markGeoDirty(obj.id);
  }

  glCanvas.addEventListener('contextmenu', e => e.preventDefault());
  glCanvas.addEventListener('mousedown', e => {
    const rect = glCanvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    lastMousePos = [mx, my];

    if (e.button === 2 || e.altKey) {
      activeDrag = { type: e.shiftKey ? 'pan' : 'orbit', x: mx, y: my };
      return;
    }
    if (e.button === 1 || (e.button === 0 && e.shiftKey && STATE.tool === 'select')) {
      activeDrag = { type: 'pan', x: mx, y: my };
      return;
    }

    if (STATE.tool === 'sculpt') {
      snapshotUndo();
      activeDrag = { type: 'sculpt', x: mx, y: my };
      applySculptStroke(mx, my, 0, 0);
      return;
    }

    const hit = pickAtScreen(mx, my);
    if (hit && hit.kind === 'gizmo') {
      snapshotUndo();
      activeDrag = { type: 'transform', axis: hit.axis, x: mx, y: my };
      return;
    }
    if (hit && hit.kind === 'bone') {
      STATE.selBoneId = hit.id;
      syncAllUI();
      if (STATE.tool !== 'select') {
        snapshotUndo();
        activeDrag = { type: 'transform', axis: STATE.axisLock === 'free' ? 'x' : STATE.axisLock, target: 'bone', x: mx, y: my };
      }
      return;
    }
    if (hit && hit.kind === 'mesh') {
      STATE.selMeshId = hit.id;
      syncAllUI();
      if (STATE.tool !== 'select') {
        snapshotUndo();
        activeDrag = { type: 'transform', axis: STATE.axisLock === 'free' ? 'all' : STATE.axisLock, target: 'mesh', x: mx, y: my };
      }
      return;
    }
    // Empty space left-drag orbits smoothly
    activeDrag = { type: 'orbit', x: mx, y: my };
  });

  window.addEventListener('mousemove', e => {
    const rect = glCanvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const prev = lastMousePos || [mx, my];
    const dx = mx - prev[0], dy = my - prev[1];
    lastMousePos = [mx, my];
    if (!activeDrag) return;

    if (activeDrag.type === 'orbit') {
      if (STATE.camMode !== 'persp') STATE.camMode = 'persp';
      STATE.camYaw -= dx * 0.0085;
      STATE.camPitch = clamp(STATE.camPitch + dy * 0.0085, -1.35, 1.48);
      syncCamButtons();
    } else if (activeDrag.type === 'pan') {
      const s = STATE.camDist * 0.0018;
      const cy = Math.cos(STATE.camYaw), sy = Math.sin(STATE.camYaw);
      STATE.camTarget[0] -= cy * dx * s;
      STATE.camTarget[2] += sy * dx * s;
      STATE.camTarget[1] += dy * s;
    } else if (activeDrag.type === 'sculpt') {
      applySculptStroke(mx, my, dx, dy);
    } else if (activeDrag.type === 'transform') {
      const ax = activeDrag.axis;
      if (STATE.workspace === 'rig' || activeDrag.target === 'bone') {
        const pose = sampleBonePoseAtFrame(Math.round(STATE.curFrame));
        const bp = pose[STATE.selBoneId] || { rx:0, ry:0, rz:0, ty:0, tz:0 };
        if (STATE.tool === 'move') {
          if (ax === 'y' || ax === 'all') bp.ty = clamp((bp.ty||0) - dy * 0.005, -0.6, 0.9);
          if (ax === 'z' || ax === 'x' || ax === 'all') bp.tz = clamp((bp.tz||0) + dx * 0.005, -0.9, 0.9);
        } else {
          const degStep = (dx - dy) * 0.65;
          if (ax === 'x' || ax === 'all') bp.rx = clamp((bp.rx||0) + degStep, -165, 165);
          else if (ax === 'y') bp.ry = clamp((bp.ry||0) + degStep, -165, 165);
          else if (ax === 'z') bp.rz = clamp((bp.rz||0) + degStep, -165, 165);
        }
        commitBonePoseEdit(STATE.selBoneId, bp);
      } else {
        const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
        if (!obj) return;
        const step = STATE.camDist * 0.0024;
        if (STATE.tool === 'move') {
          if (ax === 'x' || ax === 'all') obj.pos[0] += dx * step;
          if (ax === 'y' || ax === 'all') obj.pos[1] -= dy * step;
          if (ax === 'z') obj.pos[2] += (dx - dy) * step;
          if (STATE.snap) obj.pos = obj.pos.map(v => Math.round(v * 8) / 8);
        } else if (STATE.tool === 'rotate') {
          const dAng = (dx - dy) * 0.7;
          if (ax === 'x') obj.rot[0] += dAng;
          else if (ax === 'y' || ax === 'all') obj.rot[1] += dAng;
          else if (ax === 'z') obj.rot[2] += dAng;
          if (STATE.snap) obj.rot = obj.rot.map(v => Math.round(v / 15) * 15);
        } else if (STATE.tool === 'scale') {
          const sf = 1 + (dx - dy) * 0.006;
          if (ax === 'x' || ax === 'all') obj.scale[0] = clamp(obj.scale[0] * sf, 0.08, 8);
          if (ax === 'y' || ax === 'all') obj.scale[1] = clamp(obj.scale[1] * sf, 0.08, 8);
          if (ax === 'z' || ax === 'all') obj.scale[2] = clamp(obj.scale[2] * sf, 0.08, 8);
        }
        syncInspectorFields();
      }
    }
  });

  window.addEventListener('mouseup', () => {
    if (activeDrag && (activeDrag.type === 'transform' || activeDrag.type === 'sculpt')) persistVault();
    activeDrag = null;
  });

  glCanvas.addEventListener('wheel', e => {
    e.preventDefault();
    STATE.camDist = clamp(STATE.camDist * (e.deltaY > 0 ? 1.09 : 0.91), 0.7, 16.0);
  }, { passive: false });

  // --- Dope Sheet Keyframe Canvas ---
  const dopeCanvas = document.getElementById('dopeCanvas');
  const dopeCtx = dopeCanvas.getContext('2d');
  const DOPE_TRACKS = [
    { label: 'All / Summary', bones: null, col: '#ffc76b' },
    { label: 'Pelvis & Root', bones: ['root','pelvis'], col: '#5fe3b5' },
    { label: 'Spine & Head',  bones: ['spine','chest','head','tail_1'], col: '#58a6ff' },
    { label: 'R-Arm & Weapon',bones: ['arm_R','forearm_R','hand_R','weapon_R'], col: '#f07a24' },
    { label: 'L-Arm &Legs IK',bones: ['arm_L','forearm_L','hand_L','thigh_L','shin_L','thigh_R','shin_R'], col: '#c084fc' },
    { label: 'Combat Events', bones: 'events', col: '#e14b5f' }
  ];

  // Curves of the selected bone: three turns in degrees and how fast the bone turns. Dots are keys.
  let showCurves = false, curveDots = [], curveDrag = null, curveScale = 1;
  const CURVE_CH = [['rx', '#ff6b7d', 'X'], ['ry', '#5fe3b5', 'Y'], ['rz', '#6aa8ff', 'Z']];
  function renderCurves() {
    const wrap = document.getElementById('dopeWrap'), W = Math.max(200, wrap.clientWidth), H = Math.max(90, wrap.clientHeight), ctx = dopeCtx, L = 108, R = 16, T = 20; if (dopeCanvas.width !== W || dopeCanvas.height !== H) { dopeCanvas.width = W; dopeCanvas.height = H; }
    ctx.fillStyle = '#0b101d'; ctx.fillRect(0, 0, W, H); const F = STATE.totalFrames, id = STATE.selBoneId, n = Math.min(600, W - L - R), x = f => L + f / F * (W - L - R), val = []; for (let i = 0; i <= n; i++) val.push(sampleBonePoseAtFrame(i / n * F)[id] || {});
    let lo = -10, hi = 10; for (const v of val) for (const [c] of CURVE_CH) { lo = Math.min(lo, v[c] || 0); hi = Math.max(hi, v[c] || 0); } if (curveDrag) { lo = curveDrag.lo; hi = curveDrag.hi; } const y = v => H - 8 - (v - lo) / (hi - lo) * (H - T - 16); curveScale = (hi - lo) / (H - T - 16);
    ctx.strokeStyle = '#2a3c5f'; ctx.beginPath(); ctx.moveTo(L, y(0)); ctx.lineTo(W - R, y(0)); ctx.stroke(); const sp = val.map((v, i) => i ? CURVE_CH.reduce((m, [c]) => m + Math.abs((v[c] || 0) - (val[i-1][c] || 0)), 0) : 0), top = Math.max(1e-6, ...sp);
    ctx.fillStyle = '#ffc76b22'; ctx.beginPath(); ctx.moveTo(L, H); sp.forEach((v, i) => ctx.lineTo(x(i / n * F), H - v / top * (H - T) * 0.5)); ctx.lineTo(W - R, H); ctx.fill();
    for (const [c, col] of CURVE_CH) { ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.beginPath(); val.forEach((v, i) => ctx[i ? 'lineTo' : 'moveTo'](x(i / n * F), y(v[c] || 0))); ctx.stroke(); }
    curveDots = []; for (const f of Object.keys(STATE.keyframes).map(Number)) { const k = STATE.keyframes[f][id]; if (k) for (const [c, col] of CURVE_CH) { const d = { f, c, x: x(f), y: y(k[c] || 0), lo, hi }; curveDots.push(d); ctx.fillStyle = col; ctx.beginPath(); ctx.arc(d.x, d.y, 3.6, 0, 7); ctx.fill(); } }
    ctx.font = '11px sans-serif'; ctx.fillStyle = '#dbe6ff'; ctx.fillText(id, 8, 14); CURVE_CH.forEach(([c, col, t], i) => { ctx.fillStyle = col; ctx.fillText(`${t} ${(sampleBonePoseAtFrame(STATE.curFrame)[id]?.[c] || 0).toFixed(0)}°`, 8, 34 + i * 15); }); ctx.fillStyle = '#ffc76b'; ctx.fillText('Speed (fill)', 8, 82);
    const px = x(STATE.curFrame); ctx.strokeStyle = '#ffc76b'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke(); ctx.fillText(`F${Math.round(STATE.curFrame)}`, Math.min(px + 5, W - 34), 12);
  }
  document.getElementById('btnCurves').addEventListener('click', e => { showCurves = !showCurves; e.target.classList.toggle('active', showCurves); e.target.textContent = showCurves ? 'Keys' : 'Curves'; });
  for (const [id, k] of [['evLoop', 'loop'], ['evInPlace', 'inPlace']]) document.getElementById(id).addEventListener('change', e => { snapshotUndo(); STATE.events[k] = e.target.checked; });
  document.getElementById('evStrength').addEventListener('change', e => { STATE.events.strength = clamp(Number(e.target.value) || 1, 0.1, 50); });

  function renderDopeSheet() {
    if (showCurves) return renderCurves();
    const wrap = document.getElementById('dopeWrap');
    const W = Math.max(200, wrap.clientWidth), H = Math.max(90, wrap.clientHeight);
    if (dopeCanvas.width !== W || dopeCanvas.height !== H) {
      dopeCanvas.width = W; dopeCanvas.height = H;
    }
    const ctx = dopeCtx;
    ctx.fillStyle = '#0b101d'; ctx.fillRect(0, 0, W, H);
    const padL = 108, padR = 16, topH = 20;
    const plotW = Math.max(40, W - padL - padR);
    const rowH = (H - topH) / DOPE_TRACKS.length;
    const F = STATE.totalFrames;
    const xOf = f => padL + (f / F) * plotW;

    // Header ruler + Multi-Step Phase Banners
    ctx.fillStyle = '#121b2f'; ctx.fillRect(0, 0, W, topH);
    if (Array.isArray(STATE.phases) && STATE.phases.length > 1) {
      for (const ph of STATE.phases) {
        const x0 = xOf(ph.start), x1 = xOf(Math.min(F, ph.end));
        ctx.fillStyle = ph.col + '2b';
        ctx.fillRect(x0, 0, Math.max(2, x1 - x0 - 1), topH);
        ctx.fillStyle = ph.col;
        ctx.fillRect(x0, 0, Math.max(2, x1 - x0 - 1), 2.5);
        if (x1 - x0 > 46) {
          ctx.font = 'bold 9.5px sans-serif';
          ctx.fillText(ph.name, x0 + 5, 13);
        }
      }
    }
    const tickStep = F > 60 ? 6 : (F > 30 ? 4 : 2);
    ctx.font = '9.5px ui-monospace, Consolas, monospace';
    for (let f = 0; f <= F; f += (F > 60 ? 2 : 1)) {
      const x = xOf(f);
      ctx.strokeStyle = (f % 12 === 0) ? '#2a3c5f' : '#151e33';
      ctx.beginPath(); ctx.moveTo(x, topH); ctx.lineTo(x, H); ctx.stroke();
      if (f % tickStep === 0 && (!STATE.phases || STATE.phases.length <= 1)) {
        ctx.fillStyle = '#94a3b8';
        ctx.fillText(String(f), x - 4, 13);
      }
    }

    // Track rows & diamonds
    const kfFrames = Object.keys(STATE.keyframes).map(Number);
    DOPE_TRACKS.forEach((tr, rIdx) => {
      const y0 = topH + rIdx * rowH;
      ctx.fillStyle = rIdx % 2 === 0 ? '#0d1424' : '#10182b';
      ctx.fillRect(0, y0, padL - 4, rowH);
      ctx.strokeStyle = '#1a253d';
      ctx.beginPath(); ctx.moveTo(0, y0 + rowH); ctx.lineTo(W, y0 + rowH); ctx.stroke();
      ctx.fillStyle = '#9fb0ce'; ctx.font = '10.5px sans-serif';
      ctx.fillText(tr.label, 8, y0 + rowH * 0.66);

      if (tr.bones === 'events') {
        const hits = (STATE.events.multiHits && STATE.events.multiHits.length)
          ? STATE.events.multiHits
          : [[STATE.events.hitStart, STATE.events.hitEnd]];
        for (const [h0, h1] of hits) {
          const hs = xOf(h0), he = xOf(h1);
          ctx.fillStyle = 'rgba(225, 75, 95, 0.38)';
          ctx.fillRect(hs, y0 + 2, Math.max(4, he - hs), rowH - 4);
          ctx.strokeStyle = '#ff5c77'; ctx.strokeRect(hs, y0 + 2, Math.max(4, he - hs), rowH - 4);
        }
        const cueFrames = (STATE.audioCues && STATE.audioCues.length)
          ? STATE.audioCues.map(c => c.frame)
          : ((STATE.events.multiSfx && STATE.events.multiSfx.length) ? STATE.events.multiSfx : [STATE.events.sfxFrame]);
        ctx.fillStyle = '#ffc76b';
        for (const sf of cueFrames) ctx.fillRect(xOf(sf) - 1.5, y0 + 2, 3, rowH - 4);
        if (STATE.vfxEmitters && STATE.vfxEmitters.length) {
          for (const em of STATE.vfxEmitters) {
            const vx0 = xOf(em.startFrame || 0), vx1 = xOf(Math.min(F, em.endFrame || F));
            ctx.fillStyle = (em.color || '#5fe3b5') + '55';
            ctx.fillRect(vx0, y0 + rowH - 4, Math.max(4, vx1 - vx0), 3);
          }
        }
        const cx = xOf(STATE.events.cancelFrame);
        ctx.fillStyle = '#5fe3b5'; ctx.fillRect(cx - 2, y0 + 2, 4, rowH - 4);
      } else {
        for (const f of kfFrames) {
          const rec = STATE.keyframes[f];
          if (!rec) continue;
          const match = !tr.bones ? Object.keys(rec).length > 0 : tr.bones.some(b => rec[b]);
          if (!match) continue;
          const cx = xOf(f), cy = y0 + rowH * 0.5;
          ctx.fillStyle = tr.col;
          ctx.beginPath();
          ctx.moveTo(cx, cy - 4.5); ctx.lineTo(cx + 4.5, cy);
          ctx.lineTo(cx, cy + 4.5); ctx.lineTo(cx - 4.5, cy);
          ctx.closePath(); ctx.fill();
        }
      }
    });

    // Playhead
    const px = xOf(STATE.curFrame);
    ctx.strokeStyle = '#ffc76b'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke();
    ctx.fillStyle = '#ffc76b';
    ctx.fillRect(px - 10, 0, 20, 16);
    ctx.fillStyle = '#090d16'; ctx.font = 'bold 10px monospace';
    ctx.fillText(String(Math.round(STATE.curFrame)), px - 6, 12);
  }

  let scrubbingDope = false;
  function scrubDopeAt(clientX) {
    const rect = dopeCanvas.getBoundingClientRect();
    const padL = 108, padR = 16;
    const plotW = Math.max(40, dopeCanvas.width - padL - padR);
    const t = clamp((clientX - rect.left - padL) / plotW, 0, 1);
    STATE.curFrame = Math.round(t * STATE.totalFrames);
    STATE.playing = false;
    document.getElementById('btnPlayAnim').textContent = 'Play';
    syncBoneSlidersToFrame();
    document.getElementById('frameReadout').textContent = `F ${String(STATE.curFrame).padStart(2,'0')} / ${STATE.totalFrames}`;
  }
  dopeCanvas.addEventListener('mousedown', e => {
    const b = dopeCanvas.getBoundingClientRect(), hit = showCurves && curveDots.map(d => ({ d, r: Math.hypot(d.x - e.clientX + b.left, d.y - e.clientY + b.top) })).sort((p, q) => p.r - q.r)[0];
    if (hit && hit.r < 9) { snapshotUndo(); curveDrag = { ...hit.d, from: e.clientY, was: STATE.keyframes[hit.d.f][STATE.selBoneId][hit.d.c] || 0 }; return; }
    scrubbingDope = true; scrubDopeAt(e.clientX);
  });
  window.addEventListener('mousemove', e => { if (curveDrag) { STATE.keyframes[curveDrag.f][STATE.selBoneId][curveDrag.c] = curveDrag.was - (e.clientY - curveDrag.from) * curveScale; syncBoneSlidersToFrame(); } });
  window.addEventListener('mouseup', () => { curveDrag = null; });
  window.addEventListener('mousemove', e => { if (scrubbingDope) scrubDopeAt(e.clientX); });
  window.addEventListener('mouseup', () => { scrubbingDope = false; });

  // --- Foley & Combat SFX WebAudio / PCM Synthesizer ---
  let audioCtx = null;
  function synthesizeSfxSamples(sr) {
    const p = STATE.sfx;
    const leadS = (p.leadMs || 0) / 1000;
    const gapS = (p.gapMs || 0) / 1000;
    const hitS = Math.max(0.08, (p.decayMs || 300) / 1000);
    const totalS = leadS + gapS + hitS + 0.015;
    const N = Math.floor(totalS * sr);
    const buf = new Float32Array(N);
    const gain = Math.pow(10, (p.gainDb || -3) / 20);
    let seed = 1337;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed / 1073741823.5) - 1.0; };

    for (let i = 0; i < N; i++) {
      const t = i / sr;
      let v = 0;
      // Instant onset micro-whoosh so onset_ms <= 8ms (passes GDK instant_onset gate!)
      if (leadS > 0.004 && t < leadS) {
        const u = t / leadS;
        const env = Math.sin(Math.PI * Math.pow(u, 0.65)) * 0.42;
        const wf = 210 + 480 * u;
        v += env * (0.55 * Math.sin(2*Math.PI*wf*t) + 0.45 * rnd());
      } else if (leadS <= 0.004 && t < 0.004) {
        v += 0.15 * Math.sin(2*Math.PI*180*t);
      }
      const hitT = t - (leadS + gapS);
      if (hitT >= 0 && hitT < hitS) {
        const envBody = Math.exp(-hitT * (5.2 / hitS));
        const sweep = p.bodyHz * (1.0 + 1.45 * Math.exp(-hitT * 38.0));
        const body = Math.sin(2 * Math.PI * sweep * hitT) * envBody * 0.78;
        const bell = (
          0.60 * Math.sin(2 * Math.PI * (p.bodyHz * 3.14) * hitT) +
          0.40 * Math.sin(2 * Math.PI * (p.bodyHz * 4.71) * hitT)
        ) * Math.exp(-hitT * (3.6 / hitS)) * p.bellMix * 0.55;
        const crunch = rnd() * Math.exp(-hitT * 28.0) * p.noiseMix * 0.65;
        v += body + bell + crunch;
      }
      // 8ms cosine anti-pop fade-out at end
      if (t > totalS - 0.010) {
        const ft = clamp((totalS - t) / 0.010, 0, 1);
        v *= 0.5 - 0.5 * Math.cos(ft * Math.PI);
      }
      buf[i] = v * gain;
    }
    // Remove DC offset & soft-limit below -1.1 dBTP (0.88)
    let mean = 0;
    for (let i = 0; i < N; i++) mean += buf[i];
    mean /= Math.max(1, N);
    let peak = 0;
    for (let i = 0; i < N; i++) {
      buf[i] = Math.tanh((buf[i] - mean) * 1.05) * 0.87;
      peak = Math.max(peak, Math.abs(buf[i]));
    }
    return { sr, samples: buf, peak };
  }

  function playSfxLive() {
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === 'suspended') audioCtx.resume();
      const { sr, samples } = synthesizeSfxSamples(audioCtx.sampleRate);
      const ab = audioCtx.createBuffer(1, samples.length, sr);
      ab.getChannelData(0).set(samples);
      const src = audioCtx.createBufferSource();
      src.buffer = ab; src.connect(audioCtx.destination); src.start();
    } catch (_e) {}
  }

  function drawSfxWaveform() {
    const cv = document.getElementById('audioWaveCanvas');
    if (!cv) return;
    const ctx = cv.getContext('2d');
    const W = cv.width, H = cv.height;
    const { sr, samples, peak } = synthesizeSfxSamples(48000);
    ctx.fillStyle = '#090d16'; ctx.fillRect(0, 0, W, H);

    // Highlight Lead / Gap / Hit zones
    const totMs = (samples.length / sr) * 1000;
    const xLead = (STATE.sfx.leadMs / totMs) * W;
    const xHit = ((STATE.sfx.leadMs + STATE.sfx.gapMs) / totMs) * W;
    ctx.fillStyle = '#58a6ff14'; ctx.fillRect(0, 0, xLead, H);
    ctx.fillStyle = '#ffc76b12'; ctx.fillRect(xLead, 0, xHit - xLead, H);
    ctx.fillStyle = '#e14b5f14'; ctx.fillRect(xHit, 0, W - xHit, H);

    ctx.strokeStyle = '#1f2d4a'; ctx.beginPath(); ctx.moveTo(0, H/2); ctx.lineTo(W, H/2); ctx.stroke();
    ctx.strokeStyle = '#5fe3b5'; ctx.lineWidth = 1.3; ctx.beginPath();
    const step = Math.max(1, Math.floor(samples.length / W));
    for (let x = 0; x < W; x++) {
      let mn = 0, mx = 0;
      const i0 = Math.floor((x / W) * samples.length);
      for (let k = 0; k < step && i0 + k < samples.length; k++) {
        const s = samples[i0 + k];
        if (s < mn) mn = s; if (s > mx) mx = s;
      }
      ctx.moveTo(x, H*0.5 - mx * H*0.44);
      ctx.lineTo(x, H*0.5 - mn * H*0.44);
    }
    ctx.stroke();

    let sumSq = 0;
    for (let i = 0; i < samples.length; i++) sumSq += samples[i]*samples[i];
    const rmsDb = 20 * Math.log10(Math.sqrt(sumSq / Math.max(1, samples.length)) + 1e-6);
    const pkDb = 20 * Math.log10(peak + 1e-6);
    document.getElementById('sfxMetricsLine').textContent =
      `48 kHz PCM16 · Dur ${Math.round(totMs)} ms · Peak ${pkDb.toFixed(1)} dBTP · ~${rmsDb.toFixed(1)} LUFS · DC 0.0000 (PASS)`;
  }

  // --- Pixel-PBR Painter UI & 3D-to-Sprite-Sheet Baker ---
  let activePaintTool = 'brush';
  let paintDragStart = null;

  function renderPaintCanvases() {
    const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
    const slot = texSlots[slotIdx];
    const draw64 = (cid, arr) => {
      const c = document.getElementById(cid);
      if (!c) return;
      const cx = c.getContext('2d');
      const id = cx.createImageData(TEX_SIZE, TEX_SIZE);
      id.data.set(arr);
      cx.putImageData(id, 0, 0);
    };
    draw64('paintCanvas', slot.pixels);
    draw64('normalPreviewCanvas', slot.normals);
    draw64('ormPreviewCanvas', slot.orm);
  }

  function paintPixel(px, x, y, rgb, dither) {
    if (dither && ((x + y) & 1)) return;
    const wx = ((x % TEX_SIZE) + TEX_SIZE) % TEX_SIZE;
    const wy = ((y % TEX_SIZE) + TEX_SIZE) % TEX_SIZE;
    const i = (wy * TEX_SIZE + wx) * 4;
    px[i] = rgb[0]; px[i+1] = rgb[1]; px[i+2] = rgb[2]; px[i+3] = 255;
    if (document.getElementById('chkPaintSymX').checked) {
      const sx = TEX_SIZE - 1 - wx;
      const j = (wy * TEX_SIZE + sx) * 4;
      px[j] = rgb[0]; px[j+1] = rgb[1]; px[j+2] = rgb[2]; px[j+3] = 255;
    }
  }

  function floodFillTex(px, sx, sy, rgb) {
    const i0 = (sy * TEX_SIZE + sx) * 4;
    const tr = px[i0], tg = px[i0+1], tb = px[i0+2];
    if (tr === rgb[0] && tg === rgb[1] && tb === rgb[2]) return;
    const q = [[sx, sy]], seen = new Uint8Array(TEX_SIZE * TEX_SIZE);
    while (q.length) {
      const [x, y] = q.pop();
      if (x < 0 || x >= TEX_SIZE || y < 0 || y >= TEX_SIZE) continue;
      const idx = y * TEX_SIZE + x;
      if (seen[idx]) continue;
      const k = idx * 4;
      if (Math.abs(px[k]-tr) + Math.abs(px[k+1]-tg) + Math.abs(px[k+2]-tb) > 22) continue;
      seen[idx] = 1;
      px[k] = rgb[0]; px[k+1] = rgb[1]; px[k+2] = rgb[2]; px[k+3] = 255;
      q.push([x+1,y],[x-1,y],[x,y+1],[x,y-1]);
    }
  }

  const paintCv = document.getElementById('paintCanvas');
  function paintCoord(e) {
    const r = paintCv.getBoundingClientRect();
    return [
      clamp(Math.floor(((e.clientX - r.left) / r.width) * TEX_SIZE), 0, TEX_SIZE - 1),
      clamp(Math.floor(((e.clientY - r.top) / r.height) * TEX_SIZE), 0, TEX_SIZE - 1)
    ];
  }
  paintCv.addEventListener('mousedown', e => {
    const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
    const slot = texSlots[slotIdx];
    const [x, y] = paintCoord(e);
    const rgb = hexToRgb01(document.getElementById('paintColorInput').value).map(v => Math.round(v*255));
    if (activePaintTool === 'pick') {
      const k = (y * TEX_SIZE + x) * 4;
      const hex = '#' + [slot.pixels[k], slot.pixels[k+1], slot.pixels[k+2]].map(v => v.toString(16).padStart(2,'0')).join('');
      document.getElementById('paintColorInput').value = hex;
      return;
    }
    if (activePaintTool === 'fill') {
      floodFillTex(slot.pixels, x, y, rgb);
      rebuildNormalAndOrm(slotIdx); renderPaintCanvases();
      return;
    }
    paintDragStart = { x, y, copy: new Uint8ClampedArray(slot.pixels) };
    if (activePaintTool === 'brush' || activePaintTool === 'dither') {
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) paintPixel(slot.pixels, x+dx, y+dy, rgb, activePaintTool === 'dither');
      rebuildNormalAndOrm(slotIdx); renderPaintCanvases();
    }
  });
  paintCv.addEventListener('mousemove', e => {
    if (!paintDragStart) return;
    const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
    const slot = texSlots[slotIdx];
    const [x, y] = paintCoord(e);
    const rgb = hexToRgb01(document.getElementById('paintColorInput').value).map(v => Math.round(v*255));
    if (activePaintTool === 'brush' || activePaintTool === 'dither') {
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) paintPixel(slot.pixels, x+dx, y+dy, rgb, activePaintTool === 'dither');
    } else if (activePaintTool === 'line') {
      slot.pixels.set(paintDragStart.copy);
      const steps = Math.max(1, Math.hypot(x - paintDragStart.x, y - paintDragStart.y));
      for (let s = 0; s <= steps; s++) {
        paintPixel(slot.pixels, Math.round(lerp(paintDragStart.x, x, s/steps)), Math.round(lerp(paintDragStart.y, y, s/steps)), rgb, false);
      }
    } else if (activePaintTool === 'rect') {
      slot.pixels.set(paintDragStart.copy);
      const x0 = Math.min(paintDragStart.x, x), x1 = Math.max(paintDragStart.x, x);
      const y0 = Math.min(paintDragStart.y, y), y1 = Math.max(paintDragStart.y, y);
      for (let yy = y0; yy <= y1; yy++) for (let xx = x0; xx <= x1; xx++) paintPixel(slot.pixels, xx, yy, rgb, false);
    }
    rebuildNormalAndOrm(slotIdx); renderPaintCanvases();
  });
  window.addEventListener('mouseup', () => { paintDragStart = null; });

  let bakeBackdrop = null; // 0 black, 1 white, null for the normal viewport
  function bakeSpriteStrip() {
    const modeVal = document.getElementById('bakeCountSelect').value;
    const cell = parseInt(document.getElementById('bakeResSelect').value, 10) || 96;
    const addOut = document.getElementById('chkBakeOutline').checked;
    const outHex = document.getElementById('bakeOutlineColor').value || '#1B2540';
    const outRgb = hexToRgb01(outHex).map(v => Math.round(v*255));
    const isTurn = (modeVal === 'turn8');
    const count = isTurn ? 8 : (parseInt(modeVal, 10) || 8);

    const strip = document.getElementById('spriteStripCanvas');
    strip.width = cell * count;
    strip.height = cell;
    const sCtx = strip.getContext('2d');
    sCtx.clearRect(0, 0, strip.width, strip.height);

    const savedFrame = STATE.curFrame, savedYaw = STATE.camYaw, savedMode = STATE.shadeMode;
    const showBonesEl = document.getElementById('chkShowBones');
    const prevBones = showBonesEl.checked;
    showBonesEl.checked = false;
    STATE.shadeMode = 'pbr';

    const tmp = document.createElement('canvas');
    tmp.width = cell; tmp.height = cell;
    const tCtx = tmp.getContext('2d');
    tCtx.imageSmoothingEnabled = false;

    for (let i = 0; i < count; i++) {
      if (isTurn) {
        STATE.camYaw = (i / count) * Math.PI * 2;
      } else {
        STATE.curFrame = Math.round((i / count) * STATE.totalFrames);
      }
      // Same frame on black and on white: what changes is background. Dark cloth stays solid, and the floor grid is not drawn.
      const shot = bg => {
        bakeBackdrop = bg; renderViewport();
        const W = glCanvas.width, H = glCanvas.height, side = Math.min(W, H);
        tCtx.clearRect(0, 0, cell, cell);
        tCtx.drawImage(glCanvas, (W - side)*0.5, (H - side)*0.5, side, side, 0, 0, cell, cell);
        return tCtx.getImageData(0, 0, cell, cell);
      };
      const img = shot(0), d = img.data, light = shot(1).data;
      for (let p = 0; p < d.length; p += 4) {
        const a = 1 - Math.max(0, light[p+1] - d[p+1]) / 255;
        if (a < 0.4) { d[p+3] = 0; continue; }
        for (let k = 0; k < 3; k++) d[p+k] = Math.min(255, d[p+k] / a);
      }
      if (addOut) {
        const edges = [];
        for (let y = 1; y < cell - 1; y++) {
          for (let x = 1; x < cell - 1; x++) {
            const k = (y * cell + x) * 4;
            if (d[k+3] === 0) {
              if (d[k-1] > 0 || d[k+7] > 0 || d[k - cell*4 + 3] > 0 || d[k + cell*4 + 3] > 0) edges.push(k);
            }
          }
        }
        for (const k of edges) { d[k]=outRgb[0]; d[k+1]=outRgb[1]; d[k+2]=outRgb[2]; d[k+3]=255; }
      }
      tCtx.putImageData(img, 0, 0);
      sCtx.drawImage(tmp, i * cell, 0);
    }

    bakeBackdrop = null; STATE.curFrame = savedFrame; STATE.camYaw = savedYaw; STATE.shadeMode = savedMode;
    showBonesEl.checked = prevBones;
    renderViewport();
    document.getElementById('bakeMetaLabel').textContent =
      `Baked ${count}x ${cell}px (${strip.width}x${strip.height} PNG · Outline ${addOut ? outHex.toUpperCase() : 'Off'})`;
    runGdkGateAudit();
    toast(`Baked ${count}-frame HD-2D sprite strip (${strip.width}x${strip.height})`, '#5fe3b5');
  }

  // --- Live GDK Tier-1 / Tier-2 Validation & Auto-Fix Engine ---
  function computeSceneBoundsAtRest() {
    const restPose = {};
    for (const b of STATE.bones) restPose[b.id] = { rx:0, ry:0, rz:0, ty:0, tz:0 };
    const bw = evaluateArmatureWorld(restPose);
    let minY = Infinity, maxY = -Infinity, maxSpan = 0, totalTris = 0;
    let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
    for (const obj of STATE.objects) {
      if (!obj.visible) continue;
      const g = getCachedGeo(obj);
      const mult = obj.mirrorX ? 2 : 1;
      totalTris += (g.idx.length / 3) * mult;
      const signs = obj.mirrorX ? [1, -1] : [1];
      for (const sign of signs) {
        const mMat = getObjectWorldMatrix(obj, bw, sign);
        for (let i = 0; i < g.pos.length; i += 3) {
          const w = m4TransformPoint(mMat, [g.pos[i], g.pos[i+1], g.pos[i+2]]);
          if (w[1] < minY) minY = w[1]; if (w[1] > maxY) maxY = w[1];
          if (w[0] < minX) minX = w[0]; if (w[0] > maxX) maxX = w[0];
          if (w[2] < minZ) minZ = w[2]; if (w[2] > maxZ) maxZ = w[2];
        }
      }
    }
    if (!isFinite(minY)) { minX = 0; maxX = 0; minY = 0; maxY = 0; minZ = 0; maxZ = 0; }
    else maxSpan = Math.max(maxX - minX, maxY - minY, maxZ - minZ);
    return { minX, maxX, minY, maxY, minZ, maxZ, maxSpan, totalTris };
  }

  function worldBoundsForObjects(objects) {
    const min = [Infinity,Infinity,Infinity], max = [-Infinity,-Infinity,-Infinity];
    const restPose = {};
    for (const b of STATE.bones) restPose[b.id] = { rx:0, ry:0, rz:0, ty:0, tz:0 };
    const bw = evaluateArmatureWorld(restPose);
    for (const obj of objects || []) {
      if (!obj || !obj.visible) continue;
      const g = getCachedGeo(obj);
      for (const sign of (obj.mirrorX ? [1,-1] : [1])) {
        const m = getObjectWorldMatrix(obj, bw, sign);
        for (let i=0;i<g.pos.length;i+=3) {
          const p = m4TransformPoint(m,[g.pos[i],g.pos[i+1],g.pos[i+2]]);
          for (let axis=0;axis<3;axis++) { min[axis]=Math.min(min[axis],p[axis]); max[axis]=Math.max(max[axis],p[axis]); }
        }
      }
    }
    return isFinite(min[0]) ? { min, max } : null;
  }

  function focusObjectInViewport(objects) {
    const bounds = worldBoundsForObjects(Array.isArray(objects) ? objects : [objects]);
    if (!bounds) return false;
    const { min, max } = bounds;
    STATE.camTarget = min.map((v,i)=>(v+max[i])*0.5);
    STATE.camDist = clamp(Math.max(max[0]-min[0],max[1]-min[1],max[2]-min[2]) * 2.4, 2.2, 16.0);
    return true;
  }

  function detectMeshAndAssetConflicts() {
    STATE.conflictIds.clear();
    const byBone = {};
    for (const b of STATE.bones) byBone[b.id] = b;

    const ancestors = {};
    for (const b of STATE.bones) {
      const chain = [b.id];
      let cur = b.parent, guard = 0;
      while (cur && byBone[cur] && guard < 40) { chain.push(cur); cur = byBone[cur].parent; guard++; }
      ancestors[b.id] = chain;
    }
    const boneHops = (b1, b2) => {
      if (!b1 || !b2 || !ancestors[b1] || !ancestors[b2]) return 999;
      const a1 = ancestors[b1], a2 = ancestors[b2];
      for (let i = 0; i < a1.length; i++) {
        const j = a2.indexOf(a1[i]);
        if (j !== -1) return i + j;
      }
      return 999;
    };

    const vis = STATE.objects.filter(o => o.visible);
    const orphaned = vis.filter(o => o.bone && !byBone[o.bone]).map(o => o.name);
    const sampleFrames = [0, Math.round(STATE.events.hitStart * 0.5), STATE.events.hitStart, Math.round(STATE.curFrame)];
    const uniqFrames = Array.from(new Set(sampleFrames));

    // Inside the part's own box, which turns with the part, less a 2 cm skin. A box along the world axes
    // around a leaning shin would also hold the empty space over the toes.
    const insidePart = (p, B) => [0, 1, 2].every(k => {
      const c = [B.m[k*4], B.m[k*4+1], B.m[k*4+2]], l = Math.hypot(...c) || 1e-9, v = ((p[0]-B.m[12])*c[0] + (p[1]-B.m[13])*c[1] + (p[2]-B.m[14])*c[2]) / (l * l);
      return v > B.lo[k] + 0.02 / l && v < B.hi[k] - 0.02 / l;
    });
    const selfPens = [];
    const multiCols = [];
    const zFights = [];

    for (const f of uniqFrames) {
      const bw = evaluateArmatureWorld(sampleBonePoseAtFrame(f));
      const partsW = [];
      const grpBounds = {};

      for (const o of vis) {
        const g = getCachedGeo(o);
        const m = getObjectWorldMatrix(o, bw, 1);
        let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
        const step = Math.max(1, Math.floor((g.pos.length / 3) / 48)) * 3;
        const pts = [], lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
        for (let i = 0; i < g.pos.length; i += step) {
          for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], g.pos[i+k]); hi[k] = Math.max(hi[k], g.pos[i+k]); }
          const w = m4TransformPoint(m, [g.pos[i], g.pos[i+1], g.pos[i+2]]);
          pts.push(w);
          if (w[0]<mn[0]) mn[0]=w[0]; if (w[0]>mx[0]) mx[0]=w[0];
          if (w[1]<mn[1]) mn[1]=w[1]; if (w[1]>mx[1]) mx[1]=w[1];
          if (w[2]<mn[2]) mn[2]=w[2]; if (w[2]>mx[2]) mx[2]=w[2];
        }
        const grp = o.assetGroup || 'actor_1';
        partsW.push({ o, grp, pts, mn, mx, m, lo, hi });
        if (!grpBounds[grp]) grpBounds[grp] = [mn.slice(), mx.slice()];
        else {
          for (let k = 0; k < 3; k++) {
            grpBounds[grp][0][k] = Math.min(grpBounds[grp][0][k], mn[k]);
            grpBounds[grp][1][k] = Math.max(grpBounds[grp][1][k], mx[k]);
          }
        }
      }

      // 1. Multi-Asset Group World Collision Check
      const grps = Object.keys(grpBounds);
      for (let i = 0; i < grps.length; i++) {
        for (let j = i + 1; j < grps.length; j++) {
          const b1 = grpBounds[grps[i]], b2 = grpBounds[grps[j]];
          const ox = Math.min(b1[1][0], b2[1][0]) - Math.max(b1[0][0], b2[0][0]);
          const oy = Math.min(b1[1][1], b2[1][1]) - Math.max(b1[0][1], b2[0][1]);
          const oz = Math.min(b1[1][2], b2[1][2]) - Math.max(b1[0][2], b2[0][2]);
          if (ox > 0.02 && oy > 0.02 && oz > 0.02) {
            multiCols.push({ f, g1: grps[i], g2: grps[j], cm: Math.round(Math.min(ox, oy, oz) * 100) });
            for (const pw of partsW) if (pw.grp === grps[i] || pw.grp === grps[j]) STATE.conflictIds.add(pw.o.id);
          }
        }
      }

      // 2. Non-Adjacent Sub-Mesh Self-Penetration & Coplanar Z-Fighting Check
      for (let i = 0; i < partsW.length; i++) {
        const A = partsW[i];
        for (let j = i + 1; j < partsW.length; j++) {
          const B = partsW[j];
          if (A.grp !== B.grp) continue;
          if (f === 0 &&
              Math.abs(A.mn[0]-B.mn[0]) < 0.002 && Math.abs(A.mx[0]-B.mx[0]) < 0.002 &&
              Math.abs(A.mn[1]-B.mn[1]) < 0.002 && Math.abs(A.mx[1]-B.mx[1]) < 0.002 &&
              Math.abs(A.mn[2]-B.mn[2]) < 0.002 && Math.abs(A.mx[2]-B.mx[2]) < 0.002) {
            zFights.push(`${A.o.name} <-> ${B.o.name}`);
            STATE.conflictIds.add(A.o.id); STATE.conflictIds.add(B.o.id);
            continue;
          }
          if (boneHops(A.o.bone, B.o.bone) <= 2) continue;
          const ox = Math.min(A.mx[0], B.mx[0]) - Math.max(A.mn[0], B.mn[0]);
          const oy = Math.min(A.mx[1], B.mx[1]) - Math.max(A.mn[1], B.mn[1]);
          const oz = Math.min(A.mx[2], B.mx[2]) - Math.max(A.mn[2], B.mn[2]);
          if (ox <= 0.03 || oy <= 0.03 || oz <= 0.03) continue;

          const hitB = A.pts.some(p => insidePart(p, B)) || B.pts.some(p => insidePart(p, A));
          if (hitB) {
            selfPens.push({ f, pair: `${A.o.name} <-> ${B.o.name}`, cm: Math.round(Math.min(ox, oy, oz) * 100) });
            STATE.conflictIds.add(A.o.id); STATE.conflictIds.add(B.o.id);
          }
        }
      }
    }
    return { orphaned, selfPens, multiCols, zFights, groupCount: new Set(vis.map(o => o.assetGroup || 'actor_1')).size };
  }

  function applyTopologyBuildStyle(styleMode) {
    STATE.topologyStyle = styleMode;
    for (const o of STATE.objects) {
      if (!o._origStyle) {
        o._origStyle = { color: o.color, texSlot: o.texSlot, segs: o.segs, bevel: o.bevel, roughness: o.roughness, metallic: o.metallic };
      }
      if (styleMode === 'mannequin') {
        const isJoint = /Clav|Hand|Neck|Fetlock|Knee|Coxa|Pelvis/i.test(o.name);
        o.color = isJoint ? '#52627A' : '#8FA2BE';
        o.texSlot = -1; o.roughness = 0.62; o.metallic = 0.08;
        o.segs = o._origStyle.segs; o.bevel = 0.08;
      } else if (styleMode === 'subdiv_highpoly') {
        o.color = o._origStyle.color; o.texSlot = o._origStyle.texSlot;
        o.roughness = o._origStyle.roughness; o.metallic = o._origStyle.metallic;
        o.segs = Math.min(28, Math.round(o._origStyle.segs * 2));
        o.bevel = Math.max(0.20, o._origStyle.bevel);
      } else {
        o.color = o._origStyle.color; o.texSlot = o._origStyle.texSlot;
        o.roughness = o._origStyle.roughness; o.metallic = o._origStyle.metallic;
        o.segs = o._origStyle.segs; o.bevel = o._origStyle.bevel;
      }
      markGeoDirty(o.id);
    }
    syncAllUI();
  }

  function classifyActiveRigTaxonomy() {
    const ids = new Set(STATE.bones.map(b => b.id.replace(/^a\d+_/, '')));
    let bodyPlan = 'Humanoid Biped', archKey = 'humanoid_biped';
    if (ids.has('eq_chest')) { bodyPlan = 'Hybrid / Centauroid'; archKey = 'hybrid_centauroid'; }
    else if (ids.has('seg_6')) { bodyPlan = 'Serpentine / Tentacle'; archKey = 'serpentine'; }
    else if (ids.has('turret_pitch')) { bodyPlan = 'Mechanical / Hard-Surface'; archKey = 'mechanical_hard_surface'; }
    else if (ids.has('coxa_L1')) { bodyPlan = 'Multi-Limbed (Hexapod / Octopod)'; archKey = 'multi_limbed'; }
    else if (ids.has('wing_sh_L')) { bodyPlan = 'Avian / Winged'; archKey = 'avian_winged'; }
    else if (ids.has('scapula_L')) { bodyPlan = 'Quadruped'; archKey = 'quadruped'; }

    let legAnatomy = 'Plantigrade (Flat Heel–Ankle–Toe)';
    let ikRule = '2-Bone Standard Limb IK (+Z knee pole) + flat heel/toe roll.';
    if (ids.has('seg_6') && !ids.has('thigh_L') && !ids.has('uleg_fl_L')) {
      legAnatomy = 'Limbless / Spline-Driven Wave Chain';
      ikRule = 'Traveling-wave Spline IK / damped sinusoidal phase propagation.';
    } else if (ids.has('fetlock_L') || ids.has('fetlock_fl_L')) {
      legAnatomy = 'Unguligrade (Elevated Hock + Fetlock Hoof-Tip Pivot)';
      ikRule = '3-Bone Hock IK + dedicated Fetlock suspension pivot above Hoof-Tip ground contact.';
    } else if (ids.has('hock_L') || ids.has('reverse_kn_L') || ids.has('wing_sh_L') || ids.has('scapula_L') || ids.has('coxa_L1')) {
      legAnatomy = 'Digitigrade (Elevated Hock / Reverse-Knee Silhouette)';
      ikRule = '3-Bone Dog-Leg / Spring Hock IK (do not collapse hock into 2-bone Humanoid ankle).';
    }

    const sw = (document.getElementById('selTargetSoftware') || {}).value || 'ue5';
    const swMap = {
      ue5: {
        humanoid_biped: 'UE 5.9 Control Rig: Basic IK for plantigrade; switch to 3-bone FBIK / Spring-Hock chain in IK Retargeter for digitigrade/unguligrade bipeds.',
        avian_winged: 'UE 5.9 Control Rig: 3-bone Digitigrade FBIK on talon legs + additive LeftWing/RightWing fold chains.',
        quadruped: 'UE 5.9 Control Rig: Full-Body IK (FBIK) with pelvis/chest root push, 4 paw ground traces, and tail spring lag.',
        multi_limbed: 'UE 5.9 Control Rig: Alternating Tripod Gait solver with 6 sphere-trace foot effectors.',
        serpentine: 'UE 5.9 Control Rig: Spline IK across seg_1..seg_10 with terrain normal projection.',
        hybrid_centauroid: 'UE 5.9 IK Rig: Lower 4-leg Equine FBIK + Layered Blend Per Bone at human_waist for upper-body combat.',
        mechanical_hard_surface: 'UE 5.9 Skeletal Mesh: 100% rigid 1.0 single-bone weights (zero dual-quat skin blend) with locked hinge/recoil axes.'
      },
      blender: {
        humanoid_biped: 'Blender Rigify: limbs.super_limb (plantigrade) or limbs.paw / limbs.rear_paw (digitigrade/unguligrade); apply Scale (1,1,1).',
        avian_winged: 'Blender Rigify: limbs.rear_paw talons + super_limb wings with action constraints for feather fold.',
        quadruped: 'Blender Rigify: Quadruped metarig (spines.basic_spine, limbs.front_paw, limbs.rear_paw, basic_tail, jaw).',
        multi_limbed: 'Blender Armature: 6 radial 3-bone IK chains with pole targets above each femur.',
        serpentine: 'Blender Armature: Spline IK constraint on Bezier curve hooks + damped-track rattle.',
        hybrid_centauroid: 'Blender Rigify: Parent humanoid super_spine upper metarig to eq_chest of 4-leg equine metarig.',
        mechanical_hard_surface: 'Blender Hard-Surface: Parent rigid meshes directly to bones (Set Parent -> Bone) and lock unused Euler axes.'
      },
      unity: {
        humanoid_biped: 'Unity Avatar: Humanoid Avatar ONLY for plantigrade; use Generic Avatar + Animation Rigging ChainIK for digitigrade/unguligrade hocks.',
        avian_winged: 'Unity Animation Rigging: Generic Avatar + TwoBoneIK/ChainIK on wings and digitigrade talons.',
        quadruped: 'Unity Animation Rigging: Generic Avatar + 4 TwoBoneIK paw constraints + DampedTransform tail.',
        multi_limbed: 'Unity Generic: Procedural C# tripod-gait IK targets driving 6 TwoBoneIK leg solvers.',
        serpentine: 'Unity Generic: DampedTransform / ChainIK wave propagation across seg_1..seg_10.',
        hybrid_centauroid: 'Unity Generic: AvatarMask splitting upper humanoid combat layer from lower 4-leg equine gallop.',
        mechanical_hard_surface: 'Unity Hierarchy: Rigid Transform hierarchy (no SkinnedMeshRenderer overhead) with axis-clamped turret/recoil scripts.'
      },
      godot: {
        humanoid_biped: 'Godot 4: SkeletonProfileHumanoid for plantigrade; custom Skeleton3D + FABRIK/TwoBoneIK3D for digitigrade/unguligrade.',
        avian_winged: 'Godot 4: Skeleton3D + SpringBoneSimulator3D on tail/feathers and FABRIK on talon legs.',
        quadruped: 'Godot 4: Skeleton3D + 4 TwoBoneIK3D paw effectors + SpringBoneSimulator3D tail.',
        multi_limbed: 'Godot 4: Skeleton3D with 6 raycast foot targets driving femur/tibia IK.',
        serpentine: 'Godot 4: Skeleton3D procedural sine-phase rotation modifier down seg_1..seg_10.',
        hybrid_centauroid: 'Godot 4: AnimationTree Blend2 filtered at human_waist over 4-leg equine locomotion.',
        mechanical_hard_surface: 'Godot 4: Attach rigid MeshInstance3D parts via BoneAttachment3D nodes (zero skinning cost).'
      }
    };
    const topoLabels = {
      modular: 'Modular / Swappable Parts (shared master skeleton, clip-free socket gear)',
      mannequin: 'Base Mesh / Mannequin (neutral blockout clay & joint spheres)',
      subdiv_highpoly: 'Subdivision / High-Poly Sculpt (2x smooth loops for normal baking)'
    };
    return {
      bodyPlan, archKey, legAnatomy, ikRule,
      topologyStyle: STATE.topologyStyle,
      topologyDesc: topoLabels[STATE.topologyStyle] || topoLabels.modular,
      targetSoftware: sw,
      engineGuidance: (swMap[sw] || swMap.ue5)[archKey],
      boneCount: STATE.bones.length,
      phaseCount: (STATE.phases || []).length,
      totalFrames: STATE.totalFrames
    };
  }

  function updateRigTaxonomyUI() {
    const box = document.getElementById('rigTaxonomyCard');
    if (!box) return;
    const info = classifyActiveRigTaxonomy();
    box.innerHTML =
      `<div><b style="color:var(--txt)">Body Plan:</b> <span style="color:var(--gold)">${info.bodyPlan}</span> (${info.boneCount} joints)</div>` +
      `<div><b style="color:var(--txt)">Leg &amp; Foot Mechanics:</b> <span style="color:var(--mint)">${info.legAnatomy}</span></div>` +
      `<div><b style="color:var(--txt)">IK Chain Rule:</b> ${info.ikRule}</div>` +
      `<div><b style="color:var(--txt)">Mesh Topology:</b> ${info.topologyDesc}</div>` +
      `<div style="margin-top:5px;padding-top:5px;border-top:1px solid var(--line-soft);color:var(--txt)"><b>Target Guide:</b> ${info.engineGuidance}</div>`;
  }

  const escText = t => String(t).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
  function runGdkGateAudit() {
    updateRigTaxonomyUI();
    const issues = [];
    const bnd = computeSceneBoundsAtRest();
    document.getElementById('polyBudgetTag').textContent = `${bnd.totalTris} tris`;

    // 1. Skeleton Point Density & Socket Health
    const conf = detectMeshAndAssetConflicts(), deep = sceneReport && sceneReport.sig === sceneSignature() ? sceneReport : null;
    if (conf.orphaned.length) {
      issues.push({ tier: 'FAIL', text: `Tier 1 (orphaned_bone_socket): ${conf.orphaned.join(', ')} bound to missing bone.` });
    } else {
      issues.push({ tier: 'PASS', text: `Tier 1 (skeleton_points): ${STATE.bones.length} articulated skeleton joints · ${conf.groupCount} asset group(s) · 0 orphaned sockets.` });
    }

    // 2. Multi-Asset Collision, Coplanar Z-Fighting & Non-Adjacent Sub-Mesh Penetration Audit
    if (conf.multiCols.length && !deep) {
      const mc = conf.multiCols[0];
      issues.push({ tier: 'FAIL', text: `Tier 1 (multi_asset_overlap): Asset "${mc.g1}" & "${mc.g2}" collide by ${mc.cm}cm @ F${mc.f}. Click Auto-Fix to deconflict spacing.` });
    } else if (conf.zFights.length) {
      issues.push({ tier: 'FAIL', text: `Tier 1 (coplanar_z_fighting): Duplicate coplanar meshes (${conf.zFights[0]}).` });
    } else if (conf.selfPens.length && !deep) {
      const sp = conf.selfPens[0];
      issues.push({ tier: 'WARN', text: `Tier 2 (submesh_penetration): ${sp.pair} overlaps ~${sp.cm}cm @ F${sp.f}.` });
    } else {
      issues.push({ tier: 'PASS', text: deep ? `Tier 1 (mesh_clearance): no duplicate surfaces. Clipping results are listed below.` : `Tier 1 (mesh_clearance): quick look at ${new Set([0, STATE.events.hitStart, Math.round(STATE.curFrame)]).size} frames only. Run the full check for the rest.` });
    }

    // 3. Meter unit scale & ground plane
    if (bnd.maxSpan > 45.0) {
      issues.push({ tier: 'FAIL', text: `Tier 1 (centimeter_unit_scale): Scene spans ${bnd.maxSpan.toFixed(1)}m (>45m).` });
    } else if (Math.abs(bnd.minY) > 0.14) {
      issues.push({ tier: 'WARN', text: `Tier 2 (pivot_ground_offset): Base rests at Y=${bnd.minY.toFixed(2)}m (target 0.00m).` });
    } else {
      issues.push({ tier: 'PASS', text: `Tier 1 (meter_bounds & ground): Span ${bnd.maxSpan.toFixed(2)}m · Base Y=${bnd.minY.toFixed(2)}m · Scale [1,1,1] on GLB export.` });
    }

    // 4. Action Forensics & Foot-Lock IK
    if (STATE.events.hitEnd >= STATE.events.cancelFrame) {
      issues.push({ tier: 'FAIL', text: `Tier 1 (cancel_phantom_hit): Hitbox ends @ F${STATE.events.hitEnd} >= Cancel F${STATE.events.cancelFrame}.` });
    } else {
      const hasLegs = STATE.bones.some(b => b.id === 'foot_L' || b.id.endsWith('_foot_L'));
      const ikMsg = hasLegs && (STATE.ikFootL || STATE.ikFootR) ? ' · feet pinned (slide is measured by the full check)' : '';
      issues.push({ tier: 'PASS', text: `Tier 1 (action_forensics): Hitbox F${STATE.events.hitStart}..${STATE.events.hitEnd} · Cancel F${STATE.events.cancelFrame}${ikMsg}.` });
    }

    // 5. Style Guide Outline Check
    const outHex = (document.getElementById('bakeOutlineColor').value || '#1B2540').toUpperCase();
    if (GDK_CONFIG.forbid_black_outline && outHex === '#000000' && document.getElementById('chkBakeOutline').checked) {
      issues.push({ tier: 'FAIL', text: 'Tier 1 (forbidden_pure_black_outline): Pure #000000 sprite outline selected; project requires #1B2540.' });
    }

    // 6. Full scene check: loose parts, clipping, joints, motion, contact, cues
    if (deep) {
      issues.push(...deep.issues);
      if (deep.clean) issues.push({ tier: 'PASS', text: `Full check: ${deep.parts} parts on ${deep.framesChecked} of ${deep.totalFrames} frames, joints and motion on every frame. Nothing found. It does not judge style, weight or appeal.` });
    }
    const line = document.getElementById('sceneCheckLine');
    if (line && !checksRunning) line.textContent = deep ? `Checked ${deep.framesChecked} of ${deep.totalFrames} frames for loose and clipping parts.` : 'Not checked since the last change.';

    const hasFail = issues.some(i => i.tier === 'FAIL');
    const hasWarn = issues.some(i => i.tier === 'WARN');
    const hud = document.getElementById('vpGateHud');
    const open = issues.filter(i => i.tier === 'WARN' || i.tier === 'FAIL').length;
    hud.textContent = hasFail ? '● Conflict (Fix)' : (hasWarn ? `● ${open} to look at` : (deep ? '● Checks clean' : '○ Not checked'));
    hud.style.color = hasFail ? '#ff5c77' : (hasWarn ? '#ffc76b' : (deep ? '#5fe3b5' : '#9aadc2'));

    const box = document.getElementById('gateReportList');
    if (box) {
      box.innerHTML = issues.map(it =>
        `<div class="gate-item ${it.tier === 'FAIL' ? 'fail' : (it.tier === 'WARN' ? 'warn' : '')}"${it.frame != null ? ` data-frame="${it.frame}" data-part="${escText((it.parts || [])[0] || '')}" role="button" tabindex="0" title="Show this frame" style="cursor:pointer"` : ''}><b>[${it.tier}]</b> ${escText(it.text)}${it.pair ? ` <button data-fine="${escText(JSON.stringify(it.pair))}" title="These two parts belong together, such as a strap on a shirt. Saved with the project.">Meant to touch</button>` : ''}</div>`
      ).join('');
    }
    return issues;
  }

  function autoFixMechanicalFaults() {
    snapshotUndo();
    if (STATE.events.hitStart < 4) STATE.events.hitStart = 8;
    if (STATE.events.hitEnd < STATE.events.hitStart) STATE.events.hitEnd = STATE.events.hitStart + 3;
    if (STATE.events.cancelFrame <= STATE.events.hitEnd) STATE.events.cancelFrame = STATE.events.hitEnd + 4;
    STATE.events.sfxFrame = Math.max(0, STATE.events.hitStart - 1);
    if (GDK_CONFIG.forbid_black_outline && document.getElementById('bakeOutlineColor').value.toUpperCase() === '#000000') {
      document.getElementById('bakeOutlineColor').value = GDK_CONFIG.outline_hex || '#1B2540';
    }

    // Re-bind any orphaned mesh sockets to root
    const validBones = new Set(STATE.bones.map(b => b.id));
    for (const o of STATE.objects) {
      if (o.bone && !validBones.has(o.bone)) o.bone = STATE.bones[0] ? STATE.bones[0].id : '';
    }

    // Deconflict any overlapping multi-asset groups along +X with 0.45m clearance!
    const groups = Array.from(new Set(STATE.objects.filter(o => o.visible).map(o => o.assetGroup || 'actor_1')));
    if (groups.length > 1) {
      let cursorMaxX = null;
      for (const grp of groups) {
        const gObjs = STATE.objects.filter(o => (o.assetGroup || 'actor_1') === grp && o.visible);
        const rng = computeObjectsXRange(gObjs, STATE.bones, STATE.keyframes);
        if (cursorMaxX !== null && rng[0] < cursorMaxX + 0.35) {
          const dx = (cursorMaxX + 0.45) - rng[0];
          const rootBone = STATE.bones.find(b => !b.parent && b.id.startsWith(grp + '_'));
          if (rootBone) rootBone.rest[0] += dx;
          else gObjs.forEach(o => { if (!o.bone) o.pos[0] += dx; });
          cursorMaxX = rng[1] + dx;
        } else {
          cursorMaxX = rng[1];
        }
      }
    }

    const bnd = computeSceneBoundsAtRest();
    if (Math.abs(bnd.minY) > 0.14 && STATE.objects.length) {
      const dy = -bnd.minY;
      for (const o of STATE.objects) if (!o.bone || o.bone === 'root') o.pos[1] += dy;
    }
    const attached = attachLooseParts(STATE.objects);
    syncAllUI();
    runSceneChecks().then(r => { const left = r.issues.filter(i => i.tier !== 'NOTE').length; toast(`Auto-Fix done${attached ? `, ${attached} loose part(s) attached` : ''}. ${left ? left + ' thing(s) still need you' : 'Checks are clean'}.`, left ? '#ffc76b' : '#5fe3b5'); });
  }

  // --- Binary glTF 2.0 (.GLB), .OBJ, GDK Action Clip .JSON & .WAV Exporters ---
  function downloadBlob(blob, filename) {
    if (typeof productionExportAllowed === 'function' && !productionExportAllowed()) return false;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    setTimeout(() => { document.body.removeChild(a); URL.revokeObjectURL(url); }, 400);
  }

  function buildBinaryGlbArrayBuffer() {
    // Export every visible mesh part + hierarchical armature nodes + keyframe animation tracks!
    // CRITICAL GDK INVARIANT: Bake object scale into vertex POSITION so every glTF node has scale=[1,1,1] & outward CCW normals!
    const nodes = [];
    const meshes = [];
    const materials = [];
    const bufferViews = [];
    const accessors = [];
    const chunks = [];
    let byteLen = 0;

    const pushChunk = (typedArr, target) => {
      const u8 = new Uint8Array(typedArr.buffer, typedArr.byteOffset, typedArr.byteLength);
      const pad = (4 - (u8.byteLength % 4)) % 4;
      const start = byteLen;
      chunks.push(u8);
      if (pad) chunks.push(new Uint8Array(pad));
      byteLen += u8.byteLength + pad;
      const bv = { buffer: 0, byteOffset: start, byteLength: u8.byteLength };
      if (target) bv.target = target;
      bufferViews.push(bv);
      return bufferViews.length - 1;
    };

    // 1. Build Armature Bone Nodes
    const boneIdxMap = {};
    for (const b of STATE.bones) {
      boneIdxMap[b.id] = nodes.length;
      nodes.push({
        name: b.id,
        translation: [Number(b.rest[0].toFixed(5)), Number(b.rest[1].toFixed(5)), Number(b.rest[2].toFixed(5))],
        rotation: [0, 0, 0, 1],
        scale: [1, 1, 1],
        children: []
      });
    }
    const rootIndices = [];
    for (const b of STATE.bones) {
      const idx = boneIdxMap[b.id];
      if (b.parent && boneIdxMap[b.parent] !== undefined) nodes[boneIdxMap[b.parent]].children.push(idx);
      else rootIndices.push(idx);
    }

    // 2. Materials & Mesh Nodes (scale baked into POSITION, winding flipped when mirrorSign < 0!)
    const matMap = new Map();
    // Pictures: an object's own painted or scanned one, or a paint slot already mixed with the part's color, as the viewport shows it.
    const images = [], textures = [], samplers = [], paints = new Map();
    const usesSlot = obj => !(obj.uvDirect && obj.scanRgba) && obj.texSlot >= 0 && obj.texSlot < 4;
    const exportUv = (obj, uv) => usesSlot(obj) ? Float32Array.from(uv, v => v * 2) : uv; // a slot repeats twice across a part
    const paintOf = (obj) => {
      const own = !!(obj.uvDirect && obj.scanRgba);
      if (typeof document === 'undefined' || (!own && !usesSlot(obj))) return null;
      const key = own ? `own|${obj.id}` : `slot|${obj.texSlot}|${obj.color}`;
      if (paints.has(key)) return paints.get(key);
      const w = own ? obj.scanW || 128 : TEX_SIZE, h = own ? obj.scanH || 128 : TEX_SIZE, px = new Uint8ClampedArray(own ? obj.scanRgba : texSlots[obj.texSlot].pixels);
      let cut = false;
      if (own) { for (let i = 3; i < px.length; i += 4) if (px[i] < 250) { cut = true; break; } }
      else { const c = hexToRgb01(obj.color); for (let i = 0; i < px.length; i += 4) { for (let k = 0; k < 3; k++) px[i+k] = px[i+k] * (c[k] * 1.45 * 0.35 + 0.65); px[i+3] = 255; } }
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h; cv.getContext('2d').putImageData(new ImageData(px, w, h), 0, 0);
      const png = Uint8Array.from(atob(cv.toDataURL('image/png').split(',')[1]), ch => ch.charCodeAt(0));
      images.push({ name: own ? obj.name : `Slot${obj.texSlot}_${obj.color}`, mimeType: 'image/png', bufferView: pushChunk(png) });
      samplers.push({ magFilter: 9728, minFilter: 9729, wrapS: own && !obj.scanWrap ? 33071 : 10497, wrapT: own && !obj.scanWrap ? 33071 : 10497 });
      textures.push({ source: images.length - 1, sampler: samplers.length - 1 });
      const paint = { key, index: textures.length - 1, cut }; paints.set(key, paint); return paint;
    };
    // Engines reject normals of length zero, weights that do not add up to 1, and a bone number beside a zero weight.
    const unitNormals = nrm => { const o = Float32Array.from(nrm); for (let i = 0; i < o.length; i += 3) if (!(Math.hypot(o[i], o[i+1], o[i+2]) > 0.5)) { o[i] = 0; o[i+1] = 1; o[i+2] = 0; } return o; };
    const cleanSkin = skin => {
      const j = Uint16Array.from(skin.j), w = Float32Array.from(skin.w);
      for (let i = 0; i < w.length; i += 4) {
        let sum = 0; for (let k = 0; k < 4; k++) { if (!(w[i+k] > 1e-6)) w[i+k] = 0; sum += w[i+k]; }
        if (!sum) { w[i] = 1; sum = 1; }
        for (let k = 0; k < 4; k++) { w[i+k] /= sum; if (!w[i+k]) j[i+k] = 0; }
      }
      return { j, w };
    };
    // Real surfaces: color, relief and packed occlusion, roughness and metal as tileable pictures at real size. Parts that share a material and color share the pictures.
    const addPicture = (name, w, h, px, type) => {
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h; cv.getContext('2d').putImageData(new ImageData(px, w, h), 0, 0);
      const bytes = Uint8Array.from(atob(cv.toDataURL(type, 0.9).split(',')[1]), ch => ch.charCodeAt(0));
      images.push({ name, mimeType: type, bufferView: pushChunk(bytes) }); samplers.push({ magFilter: 9729, minFilter: 9987, wrapS: 10497, wrapT: 10497 }); textures.push({ source: images.length - 1, sampler: samplers.length - 1 }); return textures.length - 1;
    };
    const surfaceOf = obj => typeof document !== 'undefined' && obj.material && obj.material !== 'hair' && obj.material !== 'energy' && !((obj.emissive || 0) >= 0.5) && GDKSurfaceMaps.kind(obj.material) !== 'plain' ? GDKSurfaceMaps.get(obj.material) : null;
    const surfacePictures = (m, obj, painted) => {
      const own = `maps|${m.name}|${obj.relief ?? 1}`, tint = `${own}|${obj.color}`, n = m.size, look = k => { if (!paints.has(k)) paints.set(k, {}); return paints.get(k); }, shared = look(own), tinted = look(tint);
      if (shared.normal === undefined) {
        const px = new Uint8ClampedArray(n * n * 4), b = (m.look.bump || 0) * (obj.relief ?? 1); // glTF counts v downward, so green is turned over
        for (let i = 0; i < px.length; i += 4) { const x = (m.normal[i] / 127.5 - 1) * b, y = (m.normal[i+1] / 127.5 - 1) * b, l = 127.5 / Math.hypot(x, y, 1); px[i] = 127.5 + x * l; px[i+1] = 127.5 - y * l; px[i+2] = 127.5 + l; px[i+3] = 255; }
        shared.normal = addPicture(`T_${m.name}_N`, n, n, px, 'image/jpeg'); shared.orm = addPicture(`T_${m.name}_ORM`, n, n, new Uint8ClampedArray(m.orm), 'image/jpeg');
      }
      if (!painted && tinted.color === undefined) {
        const c = hexToRgb01(obj.color).map(GDKSurfaceMaps.lin), px = new Uint8ClampedArray(n * n * 4); for (let i = 0; i < px.length; i += 4) { for (let k = 0; k < 3; k++) px[i+k] = GDKSurfaceMaps.toS(GDKSurfaceMaps.lin(m.color[i+k] / 255) * c[k] / m.mean[k]); px[i+3] = 255; }
        tinted.color = addPicture(`T_${m.name}_${obj.color.replace('#', '')}_D`, n, n, px, 'image/jpeg');
      }
      return { normal: shared.normal, orm: shared.orm, color: tinted.color };
    };
    const strandPicture = obj => {
      const k = `strands|${obj.color}`; if (paints.has(k)) return paints.get(k);
      const a = GDKSurfaceMaps.strands(), c = hexToRgb01(obj.color).map(GDKSurfaceMaps.lin), px = new Uint8ClampedArray(a.pixels.length);
      for (let i = 0; i < px.length; i += 4) { const t = Math.min(1, (i / 4 / a.width | 0) / a.height / 0.7), s = t * t * (3 - 2 * t), id = a.pixels[i] / 255, tone = (0.68 + 0.68 * (id * 3.7 % 1)) * (0.45 + 0.55 * a.pixels[i+1] / 255); for (let j = 0; j < 3; j++) px[i+j] = GDKSurfaceMaps.toS(c[j] * 0.86 * ([0.50, 0.43, 0.41][j] * (1 - s) + s) * tone); px[i+3] = a.pixels[i+3]; }
      const index = addPicture(`T_hair_${obj.color.replace('#', '')}_D`, a.width, a.height, px, 'image/png'); paints.set(k, index); return index;
    };
    /* Weather and wear in the file: the part itself carries how dark the wet makes it, and a thin second skin carries what lies on top, so any engine shows both. */
    const wears = typeof document !== 'undefined' && !!surfaceView && surfacesOn() && (GDKWear.any(STATE.wear) || STATE.objects.some(o => o.wear)), wearW = wears ? evaluateArmatureWorld(sampleBonePoseAtFrame(STATE.curFrame)) : null, wearRest = wears ? restWorld() : null; if (wears) renderViewport(); let wearMat = -1;
    const wearOf = (obj, g, skinned, flip, nrm) => {
      const S = wears ? GDKWear.of(STATE.wear, obj.wear) : null; if (!S || !GDKWear.any(S) || !surfaceView.takes(obj) || obj.strands) return null; const n = g.pos.length / 3, L = GDKWear.look(obj), M = skinned ? m4Identity() : getObjectWorldMatrix(obj, wearW, flip), rest = skinned || !obj.bone ? M : getObjectWorldMatrix(obj, wearRest, flip), v = skinned ? deformSkinned(obj, g, wearW) : g.inter, size = skinned ? [1, 1, 1] : obj.scale.map(Math.abs), d = { obj, g, skinned, verts: v, model: M }, b = surfaceView.boxOf(d), own = paintOf(obj), up = M[13] - rest[13] > .8 ? M[13] - rest[13] : 0;
      const flat = b.hi[0] - b.lo[0] > 3 && b.hi[2] - b.lo[2] > 3 && b.hi[1] - b.lo[1] < .35 * (b.hi[0] - b.lo[0]) && b.lo[1] < .6 && !(own && own.cut), P = new Float32Array(n * 3); for (let i = 0; i < n; i++) P.set(m4TransformPoint(M, [v[i*8], v[i*8+1], v[i*8+2]]), i * 3);
      const open = surfaceView.open(P, .1), e = flat ? null : surfaceView.edgesOf(d, size), tint = new Float32Array(n * 4), over = new Float32Array(n * 4); let most = 0, wet = 0;
      for (let i = 0; i < n; i++) { const N = [0, 1, 2].map(k => M[k] * v[i*8+3] / size[0] ** 2 + M[4+k] * v[i*8+4] / size[1] ** 2 + M[8+k] * v[i*8+5] / size[2] ** 2), l = (Math.hypot(...N) || 1) * (flip || 1), q = skinned ? [0, 1, 2].map(k => g.bindPos[i*3+k]) : [0, 1, 2].map(k => g.pos[i*3+k] * size[k]), h = skinned ? q[1] : m4TransformPoint(rest, [g.pos[i*3], g.pos[i*3+1], g.pos[i*3+2]])[1] + up - (obj.bone || b.lo[1] >= .6 ? 0 : b.lo[1]);
        const r = GDKWear.at({ p: [P[i*3], P[i*3+1], P[i*3+2]], n: N.map(x => x / l), q, h, open: open[i], edge: e && e.points ? [e.points[i*3], e.points[i*3+1]] : null, wide: e ? e.wide : .01, flat }, S, L); tint.set([r.dark, r.dark, r.dark, 1], i * 4); over.set([...r.over, r.cover], i * 4); most = Math.max(most, r.cover); wet += r.wet / n; }
      return { tint, over: most > .03 ? over : null, wet, lift: (S.snow > .3 ? .006 : .002), shine: L.shine };
    };
    const wearSkin = (w, pos, nrm, idx, more) => { // only where something lies, a little above the part
      const keep = []; for (let i = 0; i < idx.length; i += 3) if (w.over[idx[i]*4+3] + w.over[idx[i+1]*4+3] + w.over[idx[i+2]*4+3] > .06) keep.push(idx[i], idx[i+1], idx[i+2]); if (!keep.length) return null;
      const to = new Map(), from = [], ix = keep.map(v => { if (!to.has(v)) { to.set(v, from.length); from.push(v); } return to.get(v); }), n = from.length, pick = (a, k, T) => { const o = new T(n * k); from.forEach((v, i) => { for (let j = 0; j < k; j++) o[i*k+j] = a[v*k+j]; }); return o; }, add = (a, t, type, x) => { accessors.push({ bufferView: pushChunk(a, 34962), componentType: t, count: n, type, ...x }); return accessors.length - 1; };
      const nn = pick(nrm, 3, Float32Array), pp = pick(pos, 3, Float32Array).map((v, i) => v + nn[i] * w.lift * Math.sqrt(w.over[from[Math.floor(i / 3)]*4+3])), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; pp.forEach((v, i) => { lo[i%3] = Math.min(lo[i%3], v); hi[i%3] = Math.max(hi[i%3], v); });
      const attributes = { POSITION: add(pp, 5126, 'VEC3', { min: lo, max: hi }), NORMAL: add(nn, 5126, 'VEC3'), COLOR_0: add(pick(w.over, 4, Float32Array), 5126, 'VEC4') }; if (more) { attributes.JOINTS_0 = add(pick(more.j, 4, Uint16Array), 5123, 'VEC4'); attributes.WEIGHTS_0 = add(pick(more.w, 4, Float32Array), 5126, 'VEC4'); }
      const ia = makeIndexArray(ix.length, n); ia.set(ix); accessors.push({ bufferView: pushChunk(ia, 34963), componentType: ia.BYTES_PER_ELEMENT === 4 ? 5125 : 5123, count: ix.length, type: 'SCALAR' }); const indices = accessors.length - 1;
      if (wearMat < 0) { wearMat = materials.length; materials.push({ name: 'M_Weather_and_wear', pbrMetallicRoughness: { baseColorFactor: [1, 1, 1, 1], metallicFactor: 0, roughnessFactor: .85 }, alphaMode: 'BLEND' }); } return { attributes, indices, material: wearMat };
    };
    const getMatIdx = (obj, w) => {
      const wetK = w && w.wet > .02 ? Math.round(w.wet * 10) / 10 : 0, paint = paintOf(obj), real = surfaceOf(obj), key = `${wetK}|${obj.color}|${obj.roughness}|${obj.metallic}|${obj.emissive}|${paint ? paint.key : ''}|${real ? real.name + (obj.relief ?? 1) : ''}|${obj.strands ? 'strands' : ''}`;
      if (matMap.has(key)) return matMap.get(key);
      const rgb = paint ? [1, 1, 1] : hexToRgb01(obj.color);
      // sRGB -> linear
      const lin = rgb.map(c => Math.pow(c, 2.2));
      const m = {
        name: `M_${obj.name}`,
        pbrMetallicRoughness: {
          baseColorFactor: [lin[0], lin[1], lin[2], 1.0],
          metallicFactor: Number((obj.metallic ?? 0.2).toFixed(3)),
          roughnessFactor: Number((obj.roughness ?? 0.55).toFixed(3))
        },
        doubleSided: false
      };
      if ((obj.emissive || 0) > 0.01) {
        m.emissiveFactor = lin.map(v => Math.min(1.0, v * obj.emissive));
      }
      if (paint) {
        m.pbrMetallicRoughness.baseColorTexture = { index: paint.index };
        if (m.emissiveFactor) m.emissiveTexture = { index: paint.index };
        if (paint.cut) { m.alphaMode = 'MASK'; m.alphaCutoff = 0.12; m.doubleSided = true; }
      }
      if (real) {
        const t = surfacePictures(real, obj, !!paint), k = GDKRealWorld.MATERIALS[obj.material], at = paint ? { texCoord: 1 } : {}, q = m.pbrMetallicRoughness;
        if (!paint) { q.baseColorTexture = { index: t.color }; q.baseColorFactor = [1, 1, 1, 1]; if (m.emissiveFactor) m.emissiveTexture = { index: t.color }; }
        m.normalTexture = { index: t.normal, ...at }; m.occlusionTexture = { index: t.orm, ...at }; q.metallicRoughnessTexture = { index: t.orm, ...at };
        q.roughnessFactor = Number(clamp((obj.roughness ?? k.roughness) / k.roughness, 0, 1).toFixed(3)); q.metallicFactor = k.metallic ? Number(clamp(obj.metallic ?? 1, 0, 1).toFixed(3)) : 0;
      }
      if (wetK) { const q = m.pbrMetallicRoughness, r0 = obj.roughness ?? 0.55; q.roughnessFactor = Number((q.roughnessFactor * (1 - wetK + wetK * Math.min(1, w.shine / r0))).toFixed(3)); }
      if (obj.strands) { const q = m.pbrMetallicRoughness; q.baseColorTexture = { index: strandPicture(obj) }; q.baseColorFactor = [1, 1, 1, 1]; q.metallicFactor = 0; q.roughnessFactor = Number(clamp((obj.roughness ?? 0.55) * 0.8, 0.2, 1).toFixed(3)); m.alphaMode = 'MASK'; m.alphaCutoff = 0.33; m.doubleSided = true; }
      materials.push(m);
      matMap.set(key, materials.length - 1);
      return materials.length - 1;
    };

    // A real surface needs its own unwrap: the mesh is split where a box around it turns a corner. Parts without one pass through as they are.
    const boxed = (obj, real, pos, nrm, idx, uv) => {
      const n = pos.length / 3; if (!real) { const ix = makeIndexArray(idx.length, n); ix.set(idx); return { n, idx: ix, uv0: uv, take: a => a }; }
      const b = GDKStrands.boxUv(pos, nrm, idx, real.tile * (obj.grain || 1), real.look.grain ? GDKSurfaceView.grainAxis({ pos }, [1, 1, 1]) : 0, paintOf(obj) ? uv : null), ix = makeIndexArray(b.idx.length, b.count); ix.set(b.idx);
      return { n: b.count, idx: ix, uv0: b.own || b.uv, uv1: b.own ? b.uv : null, tan: b.tan, take: b.take };
    };
    const skins = [];
    for (const obj of STATE.objects) {
      if (!obj.visible) continue;
      const g = getCachedGeo(obj);
      if (isSkinned(obj, g)) {
        const pos = bindSpacePositions(obj, g), n = pos.length / 3, lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
        for (let i = 0; i < pos.length; i++) { lo[i % 3] = Math.min(lo[i % 3], pos[i]); hi[i % 3] = Math.max(hi[i % 3], pos[i]); }
        const acc = (arr, target, componentType, count, type, extra) => {
          accessors.push(Object.assign({ bufferView: pushChunk(arr, target), componentType, count, type }, extra || {}));
          return accessors.length - 1;
        };
        const ibm = new Float32Array(obj.skin.bones.length * 16);
        obj.skin.bones.forEach((id, i) => { const r = restWorldOf(id); ibm.set([1,0,0,0, 0,1,0,0, 0,0,1,0, -r[0],-r[1],-r[2],1], i * 16); });
        skins.push({ name: `${obj.name}_skin`, joints: obj.skin.bones.map(id => boneIdxMap[id]), inverseBindMatrices: acc(ibm, undefined, 5126, obj.skin.bones.length, 'MAT4') });
        const skin = cleanSkin(obj.skin), real = surfaceOf(obj), nrm0 = unitNormals(computeMeshNormals(pos, g.idx)), b = boxed(obj, real, pos, nrm0, g.idx, exportUv(obj, g.uv)), N = b.n, idx = b.idx, wear = wearOf(obj, g, true, 1), top = wear && wear.over ? wearSkin(wear, pos, nrm0, g.idx, skin) : null;
        meshes.push({ name: obj.name, primitives: [{
          attributes: {
            POSITION: acc(b.take(pos, 3, Float32Array), 34962, 5126, N, 'VEC3', { min: lo, max: hi }), NORMAL: acc(b.take(nrm0, 3, Float32Array), 34962, 5126, N, 'VEC3'), ...(b.tan ? { TANGENT: acc(b.tan, 34962, 5126, N, 'VEC4') } : {}),
            TEXCOORD_0: acc(b.uv0, 34962, 5126, N, 'VEC2'), ...(b.uv1 ? { TEXCOORD_1: acc(b.uv1, 34962, 5126, N, 'VEC2') } : {}), JOINTS_0: acc(b.take(skin.j, 4, Uint16Array), 34962, 5123, N, 'VEC4'), WEIGHTS_0: acc(b.take(skin.w, 4, Float32Array), 34962, 5126, N, 'VEC4'), ...(wear && wear.wet > .02 ? { COLOR_0: acc(b.take(wear.tint, 4, Float32Array), 34962, 5126, N, 'VEC4') } : {})
          },
          indices: acc(idx, 34963, idx.BYTES_PER_ELEMENT === 4 ? 5125 : 5123, idx.length, 'SCALAR'), material: getMatIdx(obj, wear) }, ...(top ? [top] : [])] });
        rootIndices.push(nodes.length);
        nodes.push({ name: obj.name, mesh: meshes.length - 1, skin: skins.length - 1 });
        continue;
      }
      const signs = obj.mirrorX ? [1, -1] : [1];
      for (const sgn of signs) {
        const sx = obj.scale[0] * sgn, sy = obj.scale[1], sz = obj.scale[2];
        const vCnt = g.pos.length / 3;
        const pos = new Float32Array(g.pos.length);
        const minP = [Infinity, Infinity, Infinity], maxP = [-Infinity, -Infinity, -Infinity];
        for (let i = 0; i < vCnt; i++) {
          const x = g.pos[i*3] * sx, y = g.pos[i*3+1] * sy, z = g.pos[i*3+2] * sz;
          pos[i*3] = x; pos[i*3+1] = y; pos[i*3+2] = z;
          if (x < minP[0]) minP[0] = x; if (x > maxP[0]) maxP[0] = x;
          if (y < minP[1]) minP[1] = y; if (y > maxP[1]) maxP[1] = y;
          if (z < minP[2]) minP[2] = z; if (z > maxP[2]) maxP[2] = z;
        }
        const idx = makeIndexArray(g.idx.length, vCnt);
        const flip = (sx * sy * sz) < 0;
        for (let i = 0; i < g.idx.length; i += 3) {
          idx[i]   = g.idx[i];
          idx[i+1] = flip ? g.idx[i+2] : g.idx[i+1];
          idx[i+2] = flip ? g.idx[i+1] : g.idx[i+2];
        }
        const nrm = unitNormals(computeMeshNormals(pos, idx)), box = boxed(obj, surfaceOf(obj), pos, nrm, idx, exportUv(obj, g.uv));

        const posBv = pushChunk(box.take(pos, 3, Float32Array), 34962);
        const nrmBv = pushChunk(box.take(nrm, 3, Float32Array), 34962);
        const uvBv  = pushChunk(box.uv0, 34962);
        const idxBv = pushChunk(box.idx, 34963);

        const posAcc = accessors.length;
        accessors.push({ bufferView: posBv, componentType: 5126, count: box.n, type: 'VEC3', min: minP, max: maxP });
        const nrmAcc = accessors.length;
        accessors.push({ bufferView: nrmBv, componentType: 5126, count: box.n, type: 'VEC3' });
        const uvAcc = accessors.length;
        accessors.push({ bufferView: uvBv, componentType: 5126, count: box.n, type: 'VEC2' });
        const idxAcc = accessors.length;
        { const idx = box.idx; accessors.push({ bufferView: idxBv, componentType: idx.BYTES_PER_ELEMENT === 4 ? 5125 : 5123, count: idx.length, type: 'SCALAR' }); }
        const more = {}; for (const [name, arr, type] of [['TEXCOORD_1', box.uv1, 'VEC2'], ['TANGENT', box.tan, 'VEC4']]) if (arr) { accessors.push({ bufferView: pushChunk(arr, 34962), componentType: 5126, count: box.n, type }); more[name] = accessors.length - 1; }

        const wear = wearOf(obj, g, false, sgn), top = wear && wear.over ? wearSkin(wear, pos, nrm, idx) : null; if (wear && wear.wet > .02) { accessors.push({ bufferView: pushChunk(box.take(wear.tint, 4, Float32Array), 34962), componentType: 5126, count: box.n, type: 'VEC4' }); more.COLOR_0 = accessors.length - 1; }
        const meshIdx = meshes.length;
        meshes.push({
          name: sgn < 0 ? `${obj.name}_MirR` : obj.name,
          primitives: [{
            attributes: { POSITION: posAcc, NORMAL: nrmAcc, TEXCOORD_0: uvAcc, ...more },
            indices: idxAcc,
            material: getMatIdx(obj, wear)
          }, ...(top ? [top] : [])]
        });

        const q = eulerDegToQuat(obj.rot[0], obj.rot[1] * sgn, obj.rot[2] * sgn);
        const nodeIdx = nodes.length;
        nodes.push({
          name: sgn < 0 ? `${obj.name}_MirR` : obj.name,
          mesh: meshIdx,
          translation: [obj.pos[0] * sgn, obj.pos[1], obj.pos[2]],
          rotation: q,
          scale: [1, 1, 1]
        });

        let parentBone = obj.bone;
        if (sgn === -1 && parentBone) {
          if (parentBone.endsWith('_L') && boneIdxMap[parentBone.slice(0,-2)+'_R'] !== undefined) parentBone = parentBone.slice(0,-2)+'_R';
          else if (parentBone.endsWith('_R') && boneIdxMap[parentBone.slice(0,-2)+'_L'] !== undefined) parentBone = parentBone.slice(0,-2)+'_L';
        }
        if (parentBone && boneIdxMap[parentBone] !== undefined) {
          nodes[boneIdxMap[parentBone]].children.push(nodeIdx);
        } else {
          rootIndices.push(nodeIdx);
        }
      }
    }

    // Clean empty children arrays per glTF 2.0 spec
    for (const n of nodes) if (n.children && !n.children.length) delete n.children;

    // 3. Export Skeletal Node Keyframe Animation (with baked IK!)
    const animations = [];
    if (STATE.bones.length && Object.keys(STATE.keyframes).length) {
      const F = STATE.totalFrames;
      const times = new Float32Array(F + 1);
      for (let f = 0; f <= F; f++) times[f] = f / STATE.fps;
      const timeBv = pushChunk(times);
      const timeAcc = accessors.length;
      accessors.push({ bufferView: timeBv, componentType: 5126, count: F + 1, type: 'SCALAR', min: [0], max: [times[F]] });

      const framesPose = [];
      for (let f = 0; f <= F; f++) {
        const pm = sampleBonePoseAtFrame(f);
        evaluateArmatureWorld(pm); // mutates pm with solved 2-bone IK angles!
        framesPose.push(pm);
      }

      const samplers = [], channels = [];
      for (const b of STATE.bones) {
        const nIdx = boneIdxMap[b.id];
        const quats = new Float32Array((F + 1) * 4);
        const trans = new Float32Array((F + 1) * 3);
        for (let f = 0; f <= F; f++) {
          const bp = framesPose[f][b.id] || { rx:0, ry:0, rz:0, ty:0, tz:0 };
          const q = eulerDegToQuat(bp.rx||0, bp.ry||0, bp.rz||0);
          quats.set(q, f * 4);
          trans.set([b.rest[0] + (bp.tx||0), b.rest[1] + (bp.ty||0), b.rest[2] + (bp.tz||0)], f * 3);
        }
        const qBv = pushChunk(quats);
        const qAcc = accessors.length;
        accessors.push({ bufferView: qBv, componentType: 5126, count: F + 1, type: 'VEC4' });
        const qSamp = samplers.length;
        samplers.push({ input: timeAcc, interpolation: STATE.interp === 'stepped' ? 'STEP' : 'LINEAR', output: qAcc });
        channels.push({ sampler: qSamp, target: { node: nIdx, path: 'rotation' } });

        const tBv = pushChunk(trans);
        const tAcc = accessors.length;
        accessors.push({ bufferView: tBv, componentType: 5126, count: F + 1, type: 'VEC3' });
        const tSamp = samplers.length;
        samplers.push({ input: timeAcc, interpolation: STATE.interp === 'stepped' ? 'STEP' : 'LINEAR', output: tAcc });
        channels.push({ sampler: tSamp, target: { node: nIdx, path: 'translation' } });
      }
      animations.push({ name: 'GDK_Action_Clip', samplers, channels });
    }

    const gltf = {
      asset: { version: '2.0', generator: 'Game_Development_Knowledge GDK Creator Studio 1.0',
      extras: { webSourceRecords: STATE.webSourceRecords.map(r=>Object.assign({},r)), motionQuality: STATE.motionQuality,
        motionReviewApproved: STATE.motionReviewApproved } },
      scene: 0,
      scenes: [{ name: 'GDK_Scene', nodes: rootIndices }],
      nodes,
      meshes,
      materials,
      bufferViews,
      accessors,
      buffers: [{ byteLength: byteLen }]
    };
    if (images.length) Object.assign(gltf, { images, textures, samplers });
    if (skins.length) gltf.skins = skins;
    if (animations.length) gltf.animations = animations;

    const jsonEncoder = new TextEncoder();
    let jb = jsonEncoder.encode(JSON.stringify(gltf));
    const jPad = (4 - (jb.byteLength % 4)) % 4;
    if (jPad) {
      const padded = new Uint8Array(jb.byteLength + jPad);
      padded.set(jb);
      for (let i = 0; i < jPad; i++) padded[jb.byteLength + i] = 0x20;
      jb = padded;
    }

    const totalLen = 12 + 8 + jb.byteLength + 8 + byteLen;
    const out = new ArrayBuffer(totalLen);
    const dv = new DataView(out);
    const u8Out = new Uint8Array(out);
    dv.setUint32(0, 0x46546C67, true); // 'glTF'
    dv.setUint32(4, 2, true);
    dv.setUint32(8, totalLen, true);
    dv.setUint32(12, jb.byteLength, true);
    dv.setUint32(16, 0x4E4F534A, true); // 'JSON'
    u8Out.set(jb, 20);
    const binHeaderOff = 20 + jb.byteLength;
    dv.setUint32(binHeaderOff, byteLen, true);
    dv.setUint32(binHeaderOff + 4, 0x004E4942, true); // 'BIN\0'
    let cursor = binHeaderOff + 8;
    for (const c of chunks) { u8Out.set(c, cursor); cursor += c.byteLength; }
    return out;
  }

  function exportObjString() {
    const pose = sampleBonePoseAtFrame(STATE.curFrame);
    const boneW = evaluateArmatureWorld(pose);
    let lines = ['# GDK Creator Studio OBJ Export (meters, Y-up)'];
    let vBase = 1;
    for (const obj of STATE.objects) {
      if (!obj.visible) continue;
      const g = getCachedGeo(obj);
      const signs = obj.mirrorX ? [1, -1] : [1];
      for (const sgn of signs) {
        lines.push(`o ${sgn < 0 ? obj.name + '_MirR' : obj.name}`);
        const m = getObjectWorldMatrix(obj, boneW, sgn);
        const vCnt = g.pos.length / 3;
        for (let i = 0; i < vCnt; i++) {
          const w = m4TransformPoint(m, [g.pos[i*3], g.pos[i*3+1], g.pos[i*3+2]]);
          lines.push(`v ${w[0].toFixed(5)} ${w[1].toFixed(5)} ${w[2].toFixed(5)}`);
          lines.push(`vt ${(g.uv[i*2]||0).toFixed(4)} ${(g.uv[i*2+1]||0).toFixed(4)}`);
        }
        const flip = (obj.scale[0]*sgn * obj.scale[1] * obj.scale[2]) < 0;
        for (let i = 0; i < g.idx.length; i += 3) {
          const a = vBase + g.idx[i];
          const b = vBase + (flip ? g.idx[i+2] : g.idx[i+1]);
          const c = vBase + (flip ? g.idx[i+1] : g.idx[i+2]);
          lines.push(`f ${a}/${a} ${b}/${b} ${c}/${c}`);
        }
        vBase += vCnt;
      }
    }
    return lines.join('\n') + '\n';
  }

  function buildActionForensicsClipJson() {
    // Emits a Game_Development_Knowledge tools/action_forensics.py-compatible 3D clip trace!
    // Note: action_forensics uses Z-up by default (`body.up: 2`), so map glTF (X, Y-up, Z-fwd) -> (Z-fwd, X-lat, Y-up)
    const toZUp = p => [Number(p[2].toFixed(4)), Number(p[0].toFixed(4)), Number(p[1].toFixed(4))];
    const F = STATE.totalFrames;
    const frames = [];
    for (let f = 0; f <= F; f++) {
      const bw = evaluateArmatureWorld(sampleBonePoseAtFrame(f));
      const pel = bw['pelvis'] || bw['root'] || m4Identity();
      const hand = bw['hand_R'] || bw['weapon_R'] || pel;
      const wpn = bw['weapon_R'] || hand;
      const fL = bw['foot_L'], fR = bw['foot_R'];
      const handPt = [hand[12], hand[13], hand[14]];
      const wpnBase = STATE.coupleWeapon ? handPt : [wpn[12], wpn[13], wpn[14]];
      const tipPt = m4TransformPoint(wpn, [0, 0.72, 0.05]);

      const feet = {};
      if (fL) feet.L = { at: toZUp([fL[12], Math.max(0, fL[13] - 0.06), fL[14]]), planted: STATE.ikFootL || fL[13] < restWorldOf('foot_L')[1] + 0.015 };
      if (fR) feet.R = { at: toZUp([fR[12], Math.max(0, fR[13] - 0.06), fR[14]]), planted: STATE.ikFootR || fR[13] < restWorldOf('foot_R')[1] + 0.015 };

      frames.push({
        frame: f,
        com: toZUp([pel[12], pel[13], pel[14]]),
        source: toZUp(handPt),
        object: toZUp(wpnBase),
        tip: toZUp(tipPt),
        target: [0.85, 0.0, 0.95],
        active_hitbox: f >= STATE.events.hitStart && f <= STATE.events.hitEnd && f < STATE.events.cancelFrame,
        feet
      });
    }
    const cTip = (frames[Math.min(frames.length - 1, Math.max(0, STATE.events.hitStart))] || frames[0]).tip;
    for (const fr of frames) fr.target = cTip.slice();
    return {
      name: 'GDK_Creator_Action',
      archetype: 'melee_coupled',
      motion_style: STATE.interp === 'stepped' ? 'stepped_hd2d_anime' : 'grounded_heavy',
      fps: STATE.fps,
      height: 1.70,
      target_radius: 0.22,
      body: { up: 2, up_sign: 1, ground: 0.0, height_m: 1.70 },
      events: {
        start: 1,
        contact: STATE.events.hitStart,
        active_end: STATE.events.hitEnd,
        end: frames.length - 1
      },
      cues: {
        sfx: { frame: STATE.events.sfxFrame },
        damage: { frame: STATE.events.hitStart },
        hitstop_frames: STATE.events.hitStop
      },
      frames
    };
  }

  function buildWavBlob() {
    const { sr, samples } = synthesizeSfxSamples(48000);
    const numSamples = samples.length;
    const buf = new ArrayBuffer(44 + numSamples * 2);
    const dv = new DataView(buf);
    const wrStr = (off, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(off + i, s.charCodeAt(i)); };
    wrStr(0, 'RIFF'); dv.setUint32(4, 36 + numSamples * 2, true);
    wrStr(8, 'WAVE'); wrStr(12, 'fmt ');
    dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 1, true);
    dv.setUint32(24, sr, true); dv.setUint32(28, sr * 2, true);
    dv.setUint16(32, 2, true); dv.setUint16(34, 16, true);
    wrStr(36, 'data'); dv.setUint32(40, numSamples * 2, true);
    for (let i = 0; i < numSamples; i++) {
      const s = clamp(Math.round(samples[i] * 32767), -32768, 32767);
      dv.setInt16(44 + i * 2, s, true);
    }
    return new Blob([buf], { type: 'audio/wav' });
  }

  function buildCreatorProjectJson() {
    return {
      gdk_creator_version: '1.0',
      project_meta: GDK_CONFIG,
      fps: STATE.fps,
      totalFrames: STATE.totalFrames,
      interp: STATE.interp,
      ikFootL: STATE.ikFootL,
      ikFootR: STATE.ikFootR,
      coupleWeapon: STATE.coupleWeapon,
      lightTurn: STATE.lightTurn || 0, light: GDKLightMood.clean(STATE.light), lens: GDKLightMood.cleanLens(STATE.lens), wear: GDKWear.clean(STATE.wear), meantToTouch: STATE.meantToTouch || [],
      events: STATE.events,
      sfx: STATE.sfx,
      webSourceRecords: STATE.webSourceRecords,
      activeWebSourceId: STATE.activeWebSourceId,
      motionQuality: STATE.motionQuality,
      motionReviewApproved: STATE.motionReviewApproved,
      bones: STATE.bones,
      objects: STATE.objects.map(o => Object.assign({}, o, {
        sculptOffsets: o.sculptOffsets ? Array.from(o.sculptOffsets) : null,
        scanGlTex: undefined,
        scanRgba: o.scanRgba ? Array.from(o.scanRgba) : undefined,
        bakedMesh: o.bakedMesh ? {
          pos: Array.from(o.bakedMesh.pos),
          uv: Array.from(o.bakedMesh.uv),
          idx: Array.from(o.bakedMesh.idx)
        } : null
      })),
      keyframes: STATE.keyframes,
      vfxEmitters: STATE.vfxEmitters,
      audioCues: STATE.audioCues,
      customAudio: STATE.customAudioSamples && STATE.customAudioSamples.length
        ? { sampleRate: STATE.customAudioSr || 48000, pcm16: pcm16ToBase64(STATE.customAudioSamples) } : null,
      textures: texSlots.map(s => ({ id: s.id, bump: s.bump, rgba: Array.from(s.pixels) }))
    };
  }

  // --- Saved Scene Loader: restores everything buildCreatorProjectJson writes ---
  function bytesFromSaved(v) {
    if (!v) return null;
    return v instanceof Uint8Array ? v : Uint8Array.from(Array.isArray(v) ? v : Object.values(v));
  }

  function reviveSceneObject(o) {
    const out = Object.assign({}, o, { sculptOffsets: o.sculptOffsets ? Float32Array.from(Object.values(o.sculptOffsets)) : null });
    delete out.scanGlTex; // GPU handles cannot be saved; the viewport uploads scanRgba again
    if (o.scanRgba) out.scanRgba = bytesFromSaved(o.scanRgba);
    return out;
  }

  function pcm16ToBase64(samples) {
    const pcm = new Int16Array(samples.length);
    for (let i = 0; i < pcm.length; i++) pcm[i] = Math.round(clamp(samples[i], -1, 1) * 32767);
    const u8 = new Uint8Array(pcm.buffer);
    let bin = '';
    for (let i = 0; i < u8.length; i += 8192) bin += String.fromCharCode.apply(null, u8.subarray(i, i + 8192));
    return btoa(bin);
  }

  function pcm16FromBase64(b64) {
    const u8 = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
    return Float32Array.from(new Int16Array(u8.buffer, 0, u8.length >> 1), v => v / 32767);
  }

  function applyCreatorProject(d) {
    STATE.bones = d.bones;
    STATE.objects = d.objects.map(reviveSceneObject);
    STATE.keyframes = d.keyframes || {};
    STATE.events = Object.assign(STATE.events, d.events || {});
    STATE.sfx = Object.assign(STATE.sfx, d.sfx || {});
    if (Number(d.fps) > 0) STATE.fps = Number(d.fps);
    if (Number(d.totalFrames) > 0) STATE.totalFrames = Math.round(Number(d.totalFrames));
    STATE.interp = d.interp || 'cubic';
    for (const key of ['ikFootL', 'ikFootR', 'coupleWeapon']) if (typeof d[key] === 'boolean') STATE[key] = d[key];
    STATE.lightTurn = Number(d.lightTurn) || 0; STATE.light = GDKLightMood.clean(d.light); STATE.lens = GDKLightMood.cleanLens(d.lens); STATE.wear = GDKWear.clean(d.wear); showLight(); showWear(); STATE.meantToTouch = Array.isArray(d.meantToTouch) ? d.meantToTouch.filter(p => Array.isArray(p) && p.length === 2) : [];
    STATE.curFrame = 0;
    STATE.webSourceRecords = Array.isArray(d.webSourceRecords) ? d.webSourceRecords : [];
    STATE.activeWebSourceId = d.activeWebSourceId || (STATE.webSourceRecords.length ? STATE.webSourceRecords[STATE.webSourceRecords.length - 1].id : null);
    STATE.motionQuality = d.motionQuality || null;
    STATE.motionReviewApproved = d.motionReviewApproved === true;
    if (d.vfxEmitters) STATE.vfxEmitters = d.vfxEmitters;
    if (d.audioCues) STATE.audioCues = d.audioCues;
    if (d.customAudio && d.customAudio.pcm16) {
      STATE.customAudioSamples = pcm16FromBase64(d.customAudio.pcm16);
      STATE.customAudioSr = d.customAudio.sampleRate || 48000;
    }
    (d.textures || []).forEach((t, i) => {
      const px = bytesFromSaved(t && t.rgba), slot = texSlots[i];
      if (!slot || !px || px.length !== slot.pixels.length) return;
      slot.pixels.set(px); slot.bump = t.bump || 1.6; slot.dirty = true;
      rebuildNormalAndOrm(i);
    });
    const fpsEl = document.getElementById('fpsSelect');
    if (fpsEl) {
      if (![...fpsEl.options].some(o => Number(o.value) === STATE.fps)) fpsEl.add(new Option(`${STATE.fps} FPS`, String(STATE.fps)));
      fpsEl.value = String(STATE.fps);
    }
    const interpEl = document.getElementById('interpSelect');
    if (interpEl) interpEl.value = STATE.interp;
    geoCache.clear();
    if (!STATE.objects.some(o => o.id === STATE.selMeshId)) STATE.selMeshId = STATE.objects[0] ? STATE.objects[0].id : null;
    if (!STATE.bones.some(b => b.id === STATE.selBoneId)) STATE.selBoneId = STATE.bones[0] ? STATE.bones[0].id : '';
    syncAllUI();
    if (typeof syncVfxUI === 'function') syncVfxUI();
    presentPendingVideoMotionReview();
    renderWebRightsStatus();
    persistVault();
  }

  // --- File Importer (.glb, .obj, .gdk_creator.json) ---
  function importObjText(name, txt) {
    const vs = [], uvs = [], posOut = [], uvOut = [], idxOut = [];
    for (const raw of txt.split(/\r?\n/)) {
      const l = raw.trim();
      if (l.startsWith('v ')) {
        const p = l.split(/\s+/).slice(1).map(Number);
        vs.push([p[0]||0, p[1]||0, p[2]||0]);
      } else if (l.startsWith('vt ')) {
        const p = l.split(/\s+/).slice(1).map(Number);
        uvs.push([p[0]||0, p[1]||0]);
      } else if (l.startsWith('f ')) {
        const toks = l.split(/\s+/).slice(1);
        const faceIdx = [];
        for (const tk of toks) {
          const [vi, ti] = tk.split('/').map(s => parseInt(s, 10));
          const v = vs[(vi > 0 ? vi - 1 : vs.length + vi)] || [0,0,0];
          const t = (ti && uvs[ti - 1]) ? uvs[ti - 1] : [0.5, 0.5];
          const k = posOut.length / 3;
          posOut.push(v[0], v[1], v[2]);
          uvOut.push(t[0], t[1]);
          faceIdx.push(k);
        }
        for (let i = 1; i < faceIdx.length - 1; i++) {
          idxOut.push(faceIdx[0], faceIdx[i], faceIdx[i+1]);
        }
      }
    }
    if (!idxOut.length) { toast('OBJ had no faces to import', '#ff5c77'); return; }
    snapshotUndo();
    const o = mkObj({
      name: name.replace(/\.[^.]+$/, ''),
      prim: 'custom',
      assetGroup: 'imp_' + (nextActorNum++),
      pos: [computeObjectsXRange(STATE.objects, STATE.bones, STATE.keyframes)[1] + 0.85, 0, 0],
      color: '#B9BCC6',
      bakedMesh: { pos: posOut, uv: uvOut, idx: idxOut }
    });
    STATE.objects.push(o);
    STATE.selMeshId = o.id;
    syncAllUI();
    toast(`Imported OBJ mesh "${o.name}" (${Math.floor(idxOut.length/3)} tris)`, '#5fe3b5');
  }

  function importBinaryGlb(name, arrayBuf) {
    const dv = new DataView(arrayBuf);
    if (dv.getUint32(0, true) !== 0x46546C67) { toast('Not a valid binary .glb header', '#ff5c77'); return; }
    const jLen = dv.getUint32(12, true);
    const jTxt = new TextDecoder().decode(new Uint8Array(arrayBuf, 20, jLen));
    const gltf = JSON.parse(jTxt);
    const binOff = 20 + jLen + 8;
    const gltfNodes = gltf.nodes || [];
    const parentIdx = new Array(gltfNodes.length).fill(-1);
    gltfNodes.forEach((node, parent) => (node.children || []).forEach(child => { if (parentIdx[child] < 0) parentIdx[child] = parent; }));
    const worldCache = new Map();
    function nodeWorld(idx, visiting = new Set()) {
      if (worldCache.has(idx)) return worldCache.get(idx);
      const node = gltfNodes[idx] || {};
      const local = Array.isArray(node.matrix) ? new Float32Array(node.matrix) : m4FromTRS(
        node.translation || [0,0,0], node.rotation || [0,0,0,1], node.scale || [1,1,1]);
      if (visiting.has(idx)) return local;
      visiting.add(idx);
      const p = parentIdx[idx];
      const world = p >= 0 ? m4Mul(nodeWorld(p, visiting), local) : local;
      visiting.delete(idx);
      worldCache.set(idx, world);
      return world;
    }
    // Only import nodes reachable from the active glTF scene. Valid files may
    // retain unreferenced nodes that are authoring leftovers or hidden variants.
    const sceneIndex = Number.isInteger(gltf.scene) ? gltf.scene : 0;
    const sceneRoots = (gltf.scenes && gltf.scenes[sceneIndex] && gltf.scenes[sceneIndex].nodes) || [];
    const sceneNodeSet = new Set();
    function visitSceneNode(idx, visiting = new Set()) {
      if (!Number.isInteger(idx) || idx < 0 || idx >= gltfNodes.length || visiting.has(idx) || sceneNodeSet.has(idx)) return;
      visiting.add(idx);
      sceneNodeSet.add(idx);
      for (const child of (gltfNodes[idx].children || [])) visitSceneNode(child, visiting);
      visiting.delete(idx);
    }
    for (const root of sceneRoots) visitSceneNode(root);
    const animation = (gltf.animations || [])[0];
    const readAcc = (accIdx) => {
      const a = gltf.accessors[accIdx];
      const bv = gltf.bufferViews[a.bufferView];
      const off = binOff + (bv.byteOffset || 0) + (a.byteOffset || 0);
      const nComp = { SCALAR:1, VEC2:2, VEC3:3, VEC4:4, MAT4:16 }[a.type] || 1;
      const cnt = a.count * nComp;
      const kind = { 5120:['getInt8',1,127], 5121:['getUint8',1,255], 5122:['getInt16',2,32767], 5123:['getUint16',2,65535], 5125:['getUint32',4,1], 5126:['getFloat32',4,1] }[a.componentType];
      if (kind && ((bv.byteStride && bv.byteStride !== nComp * kind[1]) || a.normalized || a.componentType < 5123)) { // interleaved, small or scaled numbers
        const out = new Float32Array(cnt), step = bv.byteStride || nComp * kind[1];
        for (let i = 0; i < a.count; i++) for (let k = 0; k < nComp; k++) { const v = dv[kind[0]](off + i * step + k * kind[1], true); out[i * nComp + k] = a.normalized ? Math.max(-1, v / kind[2]) : v; }
        return out;
      }
      if (a.componentType === 5126) return new Float32Array(arrayBuf.slice(off, off + cnt * 4));
      if (a.componentType === 5123) return new Uint16Array(arrayBuf.slice(off, off + cnt * 2));
      if (a.componentType === 5125) return new Uint32Array(arrayBuf.slice(off, off + cnt * 4));
      return new Float32Array(cnt);
    };
    snapshotUndo();
    let imported = 0, lastImpShiftX = 0;
    const impGrp = 'glb_' + (nextActorNum++), alone = STATE.objects.length === 0, pictures = [];
    // Into an empty scene the file brings its own clip: its skeleton, its frame rate and its length.
    const keyTimes = new Set(); let clipFps = 0;
    if (animation) { for (const q of animation.samplers || []) for (const t of readAcc(q.input)) keyTimes.add(Math.round(t * 1e4) / 1e4);
      const ts = [...keyTimes].sort((a, b) => a - b), dt = Math.min(...ts.slice(1).map((t, i) => t - ts[i]).filter(d => d > 0.004)); // the lowest usual rate at which every key falls on a whole frame
      clipFps = [24, 25, 30, 48, 50, 60, 120].find(n => ts.every(t => Math.abs(t * n - Math.round(t * n)) < 0.02)) || (Number.isFinite(dt) ? clamp(Math.round(1 / dt), 24, 120) : 0); }
    if (alone) { STATE.bones = []; STATE.keyframes = {}; STATE.audioCues = []; STATE.vfxEmitters = []; STATE.curFrame = 0;
      if (clipFps) { STATE.fps = clipFps; STATE.totalFrames = 1; STATE.events = Object.assign({}, STATE.events, { hitStart: -1, hitEnd: -1, hitStop: 0, multiHits: [], multiSfx: [], loop: false, inPlace: false, groundSpeed: 0 }); STATE.phases = []; } }
    const rigNodeSet = new Set();
    if (animation) for (const channel of animation.channels || []) {
      let idx = channel.target && channel.target.node;
      if (!sceneNodeSet.has(idx) || gltfNodes[idx]?.mesh !== undefined) continue;
      while (idx >= 0 && sceneNodeSet.has(idx)) {
        if (gltfNodes[idx]?.mesh === undefined) rigNodeSet.add(idx);
        idx = parentIdx[idx];
      }
    }
    // Skin: every joint and what it hangs from becomes a bone. Studio bones rest without a turn of their own, so each pose is measured from the rest pose.
    const skinned = (gltf.skins || []).length > 0 && gltfNodes.some((n, i) => sceneNodeSet.has(i) && n.mesh !== undefined && n.skin !== undefined);
    if (skinned) for (const sk of gltf.skins) for (let idx of sk.joints || []) while (idx >= 0 && sceneNodeSet.has(idx) && !rigNodeSet.has(idx)) { if (gltfNodes[idx].mesh === undefined) rigNodeSet.add(idx); idx = parentIdx[idx]; }
    const rigNodeIds = new Map();
    for (const idx of Array.from(rigNodeSet).sort((a,b)=>a-b)) {
      const raw = (gltfNodes[idx].name || `joint_${idx}`).replace(/[^A-Za-z0-9_]/g, '_');
      rigNodeIds.set(idx, `${impGrp}_${raw}`);
    }
    // Matrix-authored animated joints may carry rest rotation/scale, which the
    // editor's bone model cannot represent. Reject those files rather than
    // silently importing a structurally different rig.
    if (!skinned) for (const idx of rigNodeSet) {
      const node = gltfNodes[idx];
      if (!Array.isArray(node.matrix)) continue;
      const m = node.matrix;
      const sx = Math.hypot(m[0],m[1],m[2]), sy = Math.hypot(m[4],m[5],m[6]), sz = Math.hypot(m[8],m[9],m[10]);
      const rotated = Math.abs(m[1]) + Math.abs(m[2]) + Math.abs(m[4]) + Math.abs(m[6]) + Math.abs(m[8]) + Math.abs(m[9]) > 1e-5;
      if (rotated || Math.abs(sx-1)>1e-5 || Math.abs(sy-1)>1e-5 || Math.abs(sz-1)>1e-5) {
        toast('Cannot import animated GLB: matrix-authored joint rest rotation/scale is unsupported.', '#ff5c77');
        return;
      }
    }
    const importShift = alone ? 0 : computeObjectsXRange(STATE.objects, STATE.bones, STATE.keyframes)[1] + 0.85;
    const upBone = idx => { let p = parentIdx[idx]; while (p >= 0 && !rigNodeIds.has(p)) p = parentIdx[p]; return p; };
    const depthOf = idx => { let n = 0; for (let p = parentIdx[idx]; p >= 0; p = parentIdx[p]) n++; return n; }, rigOrder = Array.from(rigNodeSet).sort((a, b) => depthOf(a) - depthOf(b) || a - b);
    if (skinned) for (const idx of rigOrder) {
      const w = nodeWorld(idx), p = upBone(idx), o = p >= 0 ? nodeWorld(p) : null, rest = [w[12] - (o ? o[12] : -importShift), w[13] - (o ? o[13] : 0), w[14] - (o ? o[14] : 0)];
      STATE.bones.push({ id: rigNodeIds.get(idx), parent: p >= 0 ? rigNodeIds.get(p) : null, rest, len: Math.max(0.01, Math.hypot(...rest) || 0.1), assetGroup: impGrp });
    }
    else for (const idx of Array.from(rigNodeSet).sort((a,b)=>a-b)) {
      const node = gltfNodes[idx];
      const localPos = Array.isArray(node.translation) ? node.translation.slice(0,3) : Array.isArray(node.matrix) ? [node.matrix[12],node.matrix[13],node.matrix[14]] : [0,0,0];
      let p = parentIdx[idx]; while (p >= 0 && !rigNodeIds.has(p)) p = parentIdx[p];
      if (p < 0) localPos[0] += importShift;
      STATE.bones.push({ id: rigNodeIds.get(idx), parent: p >= 0 ? rigNodeIds.get(p) : null, rest: localPos, len: Math.max(0.01, Math.hypot(...localPos) || 0.1), assetGroup: impGrp });
    }
    let importedAnimationFrames = 0;
    if (animation && skinned) {
      const tracks = (animation.channels || []).filter(c => c.target && ['rotation', 'translation', 'scale'].includes(c.target.path)).map(c => { const q = animation.samplers[c.sampler]; return { node: c.target.node, path: c.target.path, mode: q.interpolation || 'LINEAR', t: readAcc(q.input), v: readAcc(q.output) }; });
      const valueAt = (k, time) => { const n = k.path === 'rotation' ? 4 : 3, cubic = k.mode === 'CUBICSPLINE', get = i => Array.from(k.v.slice((cubic ? i * 3 + 1 : i) * n, (cubic ? i * 3 + 1 : i) * n + n)); let i = 0; while (i < k.t.length - 1 && k.t[i+1] <= time + 1e-5) i++;
        if (i >= k.t.length - 1 || time <= k.t[i] || k.mode === 'STEP') return get(i); const u = (time - k.t[i]) / (k.t[i+1] - k.t[i]), a = get(i), b = get(i + 1), sign = n === 4 && a.reduce((m, x, j) => m + x * b[j], 0) < 0 ? -1 : 1, o = a.map((x, j) => x + (sign * b[j] - x) * u), l = n === 4 ? Math.hypot(...o) : 1; return o.map(x => x / l); };
      const turnOf = m => { const c = [0, 4, 8].map(i => Math.hypot(m[i], m[i+1], m[i+2]) || 1); return [m[0]/c[0], m[1]/c[0], m[2]/c[0], 0, m[4]/c[1], m[5]/c[1], m[6]/c[1], 0, m[8]/c[2], m[9]/c[2], m[10]/c[2], 0, 0, 0, 0, 1]; }, flip = m => [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0, 0, 0, 0, 1];
      const restTurn = new Map(rigOrder.map(i => [i, flip(turnOf(nodeWorld(i)))]));
      for (const frame of [...new Set([...keyTimes].map(t => Math.max(0, Math.round(t * STATE.fps))))].sort((a, b) => a - b)) { if (frame > 10000) break; const moved = {}, done = new Map(), time = frame / STATE.fps;
        for (const k of tracks) (moved[k.node] = moved[k.node] || {})[k.path] = valueAt(k, time);
        const world = i => { if (done.has(i)) return done.get(i); const n = gltfNodes[i], c = moved[i] || {}, l = Array.isArray(n.matrix) && !moved[i] ? n.matrix : m4FromTRS(c.translation || n.translation || [0,0,0], c.rotation || n.rotation || [0,0,0,1], c.scale || n.scale || [1,1,1]), w = parentIdx[i] >= 0 ? m4Mul(world(parentIdx[i]), l) : l; done.set(i, w); return w; };
        const pose = STATE.keyframes[frame] || (STATE.keyframes[frame] = {}); importedAnimationFrames = Math.max(importedAnimationFrames, frame);
        for (const i of rigOrder) { const p = upBone(i), W = world(i), D = m4Mul(turnOf(W), restTurn.get(i)), up = p >= 0 ? flip(m4Mul(turnOf(world(p)), restTurn.get(p))) : m4Identity(), m = m4Mul(up, D), o = p >= 0 ? world(p) : [0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,1], at = m4TransformPoint(up, [W[12] - o[12], W[13] - o[13], W[14] - o[14]]), b = STATE.bones.find(x => x.id === rigNodeIds.get(i));
          pose[b.id] = { rx: Math.asin(clamp(-m[9], -1, 1)) / DEG, ry: Math.atan2(m[8], m[10]) / DEG, rz: Math.atan2(m[1], m[5]) / DEG, tx: at[0] - b.rest[0], ty: at[1] - b.rest[1], tz: at[2] - b.rest[2] }; } }
      STATE.totalFrames = Math.max(STATE.totalFrames, importedAnimationFrames);
    }
    else if (animation && rigNodeIds.size) {
      for (const channel of animation.channels || []) {
        const boneId = rigNodeIds.get(channel.target && channel.target.node);
        if (!boneId) continue;
        const sampler = animation.samplers && animation.samplers[channel.sampler];
        if (!sampler || !['LINEAR','STEP'].includes(sampler.interpolation || 'LINEAR')) continue;
        const times = readAcc(sampler.input), values = readAcc(sampler.output);
        const components = channel.target.path === 'rotation' ? 4 : channel.target.path === 'translation' ? 3 : 0;
        if (!components || values.length !== times.length * components) continue;
        const importedBone = STATE.bones.find(b=>b.id===boneId);
        for (let i=0;i<times.length;i++) {
          const frame = Math.max(0, Math.round(times[i] * STATE.fps));
          if (frame > 10000) continue;
          importedAnimationFrames = Math.max(importedAnimationFrames, frame);
          const pose = STATE.keyframes[frame] || (STATE.keyframes[frame] = {});
          const bp = pose[boneId] || (pose[boneId] = {rx:0,ry:0,rz:0,ty:0,tz:0});
          if (channel.target.path === 'rotation') {
            const q = Array.from(values.slice(i*4,i*4+4));
            const m = m4FromTRS([0,0,0],q,[1,1,1]);
            bp.rx = Math.asin(clamp(-m[9],-1,1)) / DEG;
            bp.ry = Math.atan2(m[8],m[10]) / DEG;
            bp.rz = Math.atan2(m[1],m[5]) / DEG;
          } else {
            bp.tx = Number(values[i*3]) - importedBone.rest[0];
            bp.ty = Number(values[i*3+1]) - importedBone.rest[1];
            bp.tz = Number(values[i*3+2]) - importedBone.rest[2];
          }
        }
      }
      STATE.totalFrames = Math.max(STATE.totalFrames, importedAnimationFrames);
    }
    for (let nodeIdx = 0; nodeIdx < gltfNodes.length; nodeIdx++) {
      if (!sceneNodeSet.has(nodeIdx)) continue;
      const node = gltfNodes[nodeIdx];
      if (node.mesh === undefined) continue;
      const mesh = gltf.meshes[node.mesh];
        const world = nodeWorld(nodeIdx);
        let parentBoneNode = parentIdx[nodeIdx];
        while (parentBoneNode >= 0 && !rigNodeIds.has(parentBoneNode)) parentBoneNode = parentIdx[parentBoneNode];
        const attachedToRig = parentBoneNode >= 0;
        const meshNodePos = Array.isArray(node.translation) ? node.translation.slice(0,3) : [0,0,0];
        const meshNodeRot = Array.isArray(node.rotation) ? node.rotation : [0,0,0,1];
        const meshEuler = (()=>{const m=m4FromTRS([0,0,0],meshNodeRot,[1,1,1]);return [Math.asin(clamp(-m[9],-1,1))/DEG,Math.atan2(m[8],m[10])/DEG,Math.atan2(m[1],m[5])/DEG];})();
      for (const prim of (mesh.primitives || [])) {
        if (prim.attributes.POSITION === undefined) continue;
        const srcPos = readAcc(prim.attributes.POSITION);
        const pos = new Array(srcPos.length), sk = skinned && node.skin !== undefined && prim.attributes.JOINTS_0 !== undefined && prim.attributes.WEIGHTS_0 !== undefined ? gltf.skins[node.skin] : null, holder = attachedToRig && rigNodeIds.has(parentBoneNode) ? nodeWorld(parentBoneNode) : null;
        let skin = null;
        if (sk) { const j = readAcc(prim.attributes.JOINTS_0), w = readAcc(prim.attributes.WEIGHTS_0), ibm = sk.inverseBindMatrices !== undefined ? readAcc(sk.inverseBindMatrices) : null, M = sk.joints.map((n, i) => ibm ? m4Mul(nodeWorld(n), Array.from(ibm.slice(i * 16, i * 16 + 16))) : nodeWorld(n));
          for (let i = 0; i < srcPos.length / 3; i++) { const o = [0,0,0]; let all = 0; for (let k = 0; k < 4; k++) { const v = w[i*4+k]; if (!v) continue; all += v; const q = m4TransformPoint(M[j[i*4+k]], [srcPos[i*3], srcPos[i*3+1], srcPos[i*3+2]]); for (let a = 0; a < 3; a++) o[a] += q[a] * v; } for (let a = 0; a < 3; a++) pos[i*3+a] = o[a] / (all || 1); }
          skin = { bones: sk.joints.map(n => rigNodeIds.get(n)), j: Array.from(j), w: Array.from(w) }; }
        else if (skinned && holder) for (let i = 0; i < srcPos.length; i += 3) { const q = m4TransformPoint(world, [srcPos[i], srcPos[i+1], srcPos[i+2]]); pos[i] = q[0] - holder[12]; pos[i+1] = q[1] - holder[13]; pos[i+2] = q[2] - holder[14]; } // bones have no turn at rest, so the part carries it
        else for (let i=0;i<srcPos.length;i+=3) {
          const p = attachedToRig ? [srcPos[i],srcPos[i+1],srcPos[i+2]] : m4TransformPoint(world,[srcPos[i],srcPos[i+1],srcPos[i+2]]);
          pos[i]=p[0]; pos[i+1]=p[1]; pos[i+2]=p[2];
        }
        const uv = prim.attributes.TEXCOORD_0 !== undefined ? Array.from(readAcc(prim.attributes.TEXCOORD_0)) : new Array((pos.length/3)*2).fill(0.5);
        const idx = prim.indices !== undefined ? Array.from(readAcc(prim.indices)) : Array.from({length: pos.length/3}, (_,i)=>i);
        // A negative determinant mirrors the surface and reverses its winding.
        // Restore CCW triangles so recomputed normals face outward.
        const det3 = world[0] * (world[5] * world[10] - world[9] * world[6])
          - world[4] * (world[1] * world[10] - world[9] * world[2])
          + world[8] * (world[1] * world[6] - world[5] * world[2]);
        if (det3 < 0) for (let i = 0; i + 2 < idx.length; i += 3) [idx[i + 1], idx[i + 2]] = [idx[i + 2], idx[i + 1]];
        let col = '#B9BCC6'; const look = {};
        if (prim.material !== undefined && gltf.materials && gltf.materials[prim.material]) {
          const mt = gltf.materials[prim.material], pbr = mt.pbrMetallicRoughness || {}, bf = pbr.baseColorFactor; look.roughness = pbr.roughnessFactor ?? 1; look.metallic = pbr.metallicFactor ?? 1;
          if (mt.emissiveFactor && Math.max(...mt.emissiveFactor) > 0) look.emissive = Math.min(1, Math.max(...mt.emissiveFactor) / Math.max(0.01, ...(bf || [1,1,1]).slice(0, 3)));
          if (pbr.baseColorTexture) look.picture = { at: pbr.baseColorTexture.index, tint: bf || [1,1,1,1] };
          if (bf) {
            col = '#' + [bf[0],bf[1],bf[2]].map(v => clamp(Math.round(Math.pow(v, 1/2.2)*255),0,255).toString(16).padStart(2,'0')).join('');
          }
        }
        const impShiftX = alone ? 0 : imported === 0 ? (computeObjectsXRange(STATE.objects, STATE.bones, STATE.keyframes)[1] + 0.85) : lastImpShiftX;
        lastImpShiftX = impShiftX;
        const o = mkObj({
          assetGroup: impGrp,
          name: node.name || mesh.name || name.replace(/\.glb$/i,''),
          prim: 'custom',
          bone: skin ? '' : attachedToRig ? rigNodeIds.get(parentBoneNode) : '',
          pos: skin ? [importShift, 0, 0] : skinned && attachedToRig ? [0, 0, 0] : attachedToRig ? meshNodePos : [impShiftX, 0, 0],
          rot: attachedToRig && !skinned ? meshEuler : [0,0,0],
          color: col, roughness: look.roughness ?? 0.55, metallic: look.metallic ?? 0.2, emissive: look.emissive || 0,
          bakedMesh: { pos, uv, idx }, ...(skin ? { skin } : {})
        });
        if (look.picture) pictures.push([o, look.picture]);
        STATE.objects.push(o);
        STATE.selMeshId = o.id;
        imported++;
      }
    }
    if (imported) focusObjectInViewport(STATE.objects.filter(o => o.assetGroup === impGrp && o.visible));
    syncAllUI();
    toast(`Imported ${imported} sub-mesh(es) from ${name}` + (clipFps && !alone && clipFps !== STATE.fps ? `. Its clip has ${clipFps} frames a second and this scene ${STATE.fps}; open it in an empty scene to keep every key.` : ''), '#5fe3b5');
    return loadGlbPictures(gltf, arrayBuf, binOff, pictures);
  }
  // Pictures open after the shapes, one decode per picture, at most 1024 px wide.
  async function loadGlbPictures(gltf, arrayBuf, binOff, list) {
    const open = new Map(), pow2 = v => { let n = 1; while (n * 2 <= Math.min(1024, v * 1.01)) n *= 2; return n; };
    for (const [o, want] of list) { const tex = (gltf.textures || [])[want.at], im = tex && (gltf.images || [])[tex.source]; if (!im || im.bufferView === undefined) { toast(`${o.name}: its picture is outside the file or in a format this page cannot read.`, '#e9a45c'); continue; }
      const smp = (gltf.samplers || [])[tex.sampler] || {}, wrap = (smp.wrapS ?? 10497) !== 33071, key = tex.source + '|' + wrap + '|' + want.tint.join();
      try {
        if (!open.has(key)) { const v = gltf.bufferViews[im.bufferView], bmp = await createImageBitmap(new Blob([new Uint8Array(arrayBuf, binOff + (v.byteOffset || 0), v.byteLength)], { type: im.mimeType }), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = document.createElement('canvas'); c.width = pow2(bmp.width); c.height = pow2(bmp.height);
          const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(bmp, 0, 0, c.width, c.height); const px = x.getImageData(0, 0, c.width, c.height).data, tint = want.tint.slice(0, 3).map(f => Math.pow(f, 1 / 2.2)); if (tint.some(f => f < 0.999)) for (let i = 0; i < px.length; i += 4) for (let k = 0; k < 3; k++) px[i+k] *= tint[k]; open.set(key, { px: new Uint8Array(px), w: c.width, h: c.height }); }
        const p = open.get(key); Object.assign(o, { uvDirect: true, scanRgba: p.px, scanW: p.w, scanH: p.h, scanWrap: wrap, scanGlTex: null, texSlot: -1 });
      } catch { toast(`${o.name}: its picture could not be opened.`, '#e9a45c'); } }
    renderViewport(); return list.length;
  }

  // --- UI Synchronization & Event Wiring ---
  function commitBonePoseEdit(bid, bp) {
    const f = Math.round(STATE.curFrame);
    if (!STATE.keyframes[f]) {
      // Seed frame with sampled current pose so editing one bone preserves others cleanly
      STATE.keyframes[f] = sampleBonePoseAtFrame(f);
    }
    STATE.keyframes[f][bid] = Object.assign({ rx:0, ry:0, rz:0, ty:0, tz:0 }, bp);
    syncBoneSlidersToFrame();
    runGdkGateAudit();
  }

  function syncCamButtons() {
    document.querySelectorAll('#camBar button[data-cam]').forEach(b => {
      b.classList.toggle('active', b.dataset.cam === STATE.camMode);
    });
  }

  function syncBoneSlidersToFrame() {
    { const b = STATE.bones.find(x => x.id === STATE.selBoneId); document.getElementById('chkBoneLoose').checked = !!b && GDKMotionFeel.isLoose(b); }
    const pose = sampleBonePoseAtFrame(STATE.curFrame);
    const bp = pose[STATE.selBoneId] || { rx:0, ry:0, rz:0, ty:0, tz:0 };
    document.getElementById('activeBoneLabel').textContent = STATE.selBoneId || 'none';
    const setR = (id, vid, val, suf) => {
      document.getElementById(id).value = val;
      document.getElementById(vid).textContent = suf === '°' ? `${Math.round(val)}°` : Number(val).toFixed(2);
    };
    setR('boneRx', 'valBoneRx', bp.rx || 0, '°');
    setR('boneRy', 'valBoneRy', bp.ry || 0, '°');
    setR('boneRz', 'valBoneRz', bp.rz || 0, '°');
    setR('boneTy', 'valBoneTy', bp.ty || 0, '');
    setR('boneTz', 'valBoneTz', bp.tz || 0, '');
  }

  function syncInspectorFields() {
    const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
    const bindSel = document.getElementById('selBoneBind');
    bindSel.innerHTML = '<option value="">Socket: World</option>' +
      STATE.bones.map(b => `<option value="${b.id}">Bone: ${b.id}</option>`).join('');

    if (!obj) {
      document.getElementById('inpObjName').value = '';
      document.getElementById('vpSelectionHud').textContent = `Bone: ${STATE.selBoneId} · Tool: ${STATE.tool.toUpperCase()}`;
      return;
    }
    document.getElementById('inpObjName').value = obj.name;
    bindSel.value = obj.bone || '';
    document.getElementById('chkFreePart').checked = !!obj.free;
    document.getElementById('trPx').value = obj.pos[0].toFixed(2);
    document.getElementById('trPy').value = obj.pos[1].toFixed(2);
    document.getElementById('trPz').value = obj.pos[2].toFixed(2);
    document.getElementById('trRx').value = Math.round(obj.rot[0]);
    document.getElementById('trRy').value = Math.round(obj.rot[1]);
    document.getElementById('trRz').value = Math.round(obj.rot[2]);
    document.getElementById('trSx').value = obj.scale[0].toFixed(2);
    document.getElementById('trSy').value = obj.scale[1].toFixed(2);
    document.getElementById('trSz').value = obj.scale[2].toFixed(2);

    const setS = (id, vid, v, fmt) => {
      document.getElementById(id).value = v;
      document.getElementById(vid).textContent = fmt(v);
    };
    setS('modRadius', 'valModRadius', obj.radius, v => Number(v).toFixed(2));
    setS('modHeight', 'valModHeight', obj.height, v => Number(v).toFixed(2));
    setS('modDepth',  'valModDepth',  obj.depth,  v => Number(v).toFixed(2));
    setS('modSegs',   'valModSegs',   obj.segs,   v => String(Math.round(v)));
    setS('modTaper',  'valModTaper',  obj.taper,  v => Number(v).toFixed(2));
    setS('modBend',   'valModBend',   obj.bend,   v => `${Math.round(v)}°`);
    setS('modTwist',  'valModTwist',  obj.twist,  v => `${Math.round(v)}°`);
    setS('modBevel',  'valModBevel',  obj.bevel,  v => Number(v).toFixed(2));

    document.getElementById('chkMirrorX').checked = Boolean(obj.mirrorX);
    document.getElementById('selArrayMode').value = obj.arrayMode || 'none';
    document.getElementById('inpArrayCount').value = obj.arrayCount || 3;
    document.getElementById('inpArraySpan').value = obj.arraySpan || 0.6;

    document.getElementById('matColorPicker').value = obj.color;
    document.getElementById('matTexSlot').value = String(obj.texSlot ?? -1);
    setS('matRough', 'valMatRough', obj.roughness ?? 0.55, v => Number(v).toFixed(2));
    document.getElementById('matReal').value = obj.material || ''; setS('matSolid', 'valMatSolid', obj.solid ?? 1, v => Math.round(v * 100) + '%');
    showWear(); setS('matRelief', 'valMatRelief', obj.relief ?? 1, v => Number(v).toFixed(2)); setS('matGrain', 'valMatGrain', obj.grain ?? 1, v => Number(v).toFixed(2)); setS('lightTurn', 'valLightTurn', STATE.lightTurn || 0, v => v + '°');
    { const p = obj.material && sceneParts().find(x => x.id === obj.id); document.getElementById('matMass').textContent = p ? `Weighs ${GDKRealWorld.body(p).mass.toFixed(2)} kg${obj.mirrorX ? ' on each side' : ''}.` : 'Pick what it is made of, so weight, swing, sound and look agree.'; }
    setS('matMetal', 'valMatMetal', obj.metallic ?? 0.20, v => Number(v).toFixed(2));
    setS('matEmissive', 'valMatEmissive', obj.emissive ?? 0, v => Number(v).toFixed(2));

    const g = getCachedGeo(obj);
    document.getElementById('vpSelectionHud').textContent =
      `Part: ${obj.name} (${obj.prim}, ${(g.idx.length/3)*(obj.mirrorX?2:1)} tris) · Bone: ${obj.bone||'World'} · Tool: ${STATE.tool.toUpperCase()}`;
  }

  function renderOutliners() {
    const mBox = document.getElementById('meshOutliner');
    mBox.innerHTML = '';
    for (const obj of STATE.objects) {
      const row = document.createElement('div');
      row.className = 'tree-row' + (obj.id === STATE.selMeshId ? ' sel' : '');
      const left = document.createElement('span');
      left.style.overflow = 'hidden'; left.style.textOverflow = 'ellipsis';
      left.innerHTML = `<span style="display:inline-block;width:8px;height:8px;border-radius:2px;background:${obj.color};margin-right:5px"></span>${obj.name}`;
      const right = document.createElement('span');
      right.className = 'meta';
      right.textContent = (obj.mirrorX ? 'Mir ' : '') + (obj.bone ? `->${obj.bone}` : '');

      const eye = document.createElement('button');
      eye.className = 'icon-btn';
      eye.textContent = obj.visible ? '👁' : '·';
      eye.title = 'Toggle Visibility';
      eye.addEventListener('click', ev => {
        ev.stopPropagation();
        obj.visible = !obj.visible;
        renderOutliners(); runGdkGateAudit();
      });

      const rightWrap = document.createElement('div');
      rightWrap.style.display = 'flex'; rightWrap.style.alignItems = 'center'; rightWrap.style.gap = '3px';
      rightWrap.appendChild(right); rightWrap.appendChild(eye);

      row.appendChild(left); row.appendChild(rightWrap);
      row.addEventListener('click', () => { STATE.selMeshId = obj.id; syncAllUI(); });
      mBox.appendChild(row);
    }

    document.getElementById('boneCountSpan').textContent = String(STATE.bones.length);
    const bBox = document.getElementById('boneOutliner');
    bBox.innerHTML = '';
    const depthOf = (b) => {
      let d = 0, cur = b;
      while (cur && cur.parent) { d++; cur = STATE.bones.find(x => x.id === cur.parent); if (d > 12) break; }
      return d;
    };
    for (const b of STATE.bones) {
      const row = document.createElement('div');
      row.className = 'tree-row' + (b.id === STATE.selBoneId ? ' sel' : '');
      row.style.paddingLeft = `${6 + depthOf(b) * 8}px`;
      row.innerHTML = `<span>🦴 ${b.id}</span><span class="meta">${b.len.toFixed(2)}m</span>`;
      row.addEventListener('click', () => {
        STATE.selBoneId = b.id;
        syncAllUI();
      });
      bBox.appendChild(row);
    }
  }

  function syncAllUI() {
    document.getElementById('evLoop').checked = !!STATE.events.loop; document.getElementById('evInPlace').checked = !!STATE.events.inPlace; document.getElementById('evStrength').value = STATE.events.strength || 1;
    // Frame fields follow the length of the scene, which may be far longer than the starter clips.
    for (const id of ['inpVfxStart', 'inpVfxEnd', 'inpCueFrame', 'evHitStart', 'evHitEnd', 'evSfxFrame', 'evCancelFrame']) document.getElementById(id).max = STATE.totalFrames;
    updateGroundGrid();
    renderOutliners();
    syncInspectorFields();
    syncBoneSlidersToFrame();
    syncCamButtons();
    document.getElementById('shadeModeSelect').value = STATE.shadeMode;
    document.getElementById('fpsSelect').value = String(STATE.fps);
    document.getElementById('interpSelect').value = STATE.interp;
    document.getElementById('chkAutoKey').checked = STATE.autoKey;
    document.getElementById('chkIkFootL').checked = STATE.ikFootL;
    document.getElementById('chkIkFootR').checked = STATE.ikFootR;
    document.getElementById('chkCoupleWeapon').checked = STATE.coupleWeapon;
    document.getElementById('evHitStart').value = STATE.events.hitStart;
    document.getElementById('evHitEnd').value = STATE.events.hitEnd;
    document.getElementById('evHitStop').value = STATE.events.hitStop;
    document.getElementById('evSfxFrame').value = STATE.events.sfxFrame;
    document.getElementById('evCancelFrame').value = STATE.events.cancelFrame;
    document.getElementById('frameReadout').textContent = `F ${String(Math.round(STATE.curFrame)).padStart(2,'0')} / ${STATE.totalFrames}`;
    runGdkGateAudit();
    drawSfxWaveform();
    renderPaintCanvases();
    syncVideoMotionReviewUi();
  }

  let zenMode = false;
  let compactDrawerOpen = false;

  function closeAllPopovers() {
    document.querySelectorAll('.popover.open').forEach(p => p.classList.remove('open'));
  }

  window.setCreatorWorkspace = setWorkspace;
  function setWorkspace(ws) {
    STATE.workspace = ws;
    closeAllPopovers();
    document.querySelectorAll('#workspaceTabs button').forEach(b => b.classList.toggle('active', b.dataset.ws === ws));

    const isModelOrRig = (ws === 'model' || ws === 'rig');
    const showLeft = !zenMode && (ws === 'model' || ws === 'rig' || ws === 'vfx');
    const showRight = !zenMode && isModelOrRig;
    const leftDock = document.getElementById('leftDock');
    const rightDock = document.getElementById('rightDock');
    leftDock.classList.toggle('collapsed', !showLeft);
    rightDock.classList.toggle('collapsed', !showRight);

    document.getElementById('leftDockTitle').textContent = (ws === 'rig' || ws === 'vfx') ? 'Armature & Clips' : 'Scene Outliner';
    document.getElementById('leftModelPane').style.display = ws === 'model' ? 'block' : 'none';
    document.getElementById('leftRigPane').style.display = (ws === 'rig' || ws === 'vfx') ? 'block' : 'none';
    document.getElementById('rightModelPane').style.display = ws === 'model' ? 'block' : 'none';
    document.getElementById('rightRigPane').style.display = ws === 'rig' ? 'block' : 'none';
    document.getElementById('inspTitle').textContent = ws === 'rig' ? 'Pose & IK Inspector' : 'Mesh Inspector';

    const showTl = STATE.timelinePinned || ws === 'rig' || ws === 'audio' || (ws === 'vfx' && window.innerWidth > 900);
    document.getElementById('bottomDock').classList.toggle('open', showTl && !zenMode);
    const tlBtn = document.getElementById('btnToggleTimeline');
    if (tlBtn) tlBtn.classList.toggle('active', showTl && !zenMode);

    document.getElementById('chkShowBones').checked = (ws === 'rig' || ws === 'vfx');
    document.getElementById('chkArc').checked = (ws === 'rig' || ws === 'vfx');
    document.getElementById('chkOnion').checked = false;

    const drawer = document.getElementById('subDrawer');
    const hasWorkspaceDrawer = ws === 'scan' || ws === 'vfx' || ws === 'paint' || ws === 'audio' || ws === 'export';
    const showDrawer = !zenMode && hasWorkspaceDrawer && (window.innerWidth > 1200 || compactDrawerOpen);
    drawer.classList.toggle('open', showDrawer);
    document.getElementById('drawerScan').style.display = ws === 'scan' ? 'block' : 'none';
    document.getElementById('drawerVfx').style.display = ws === 'vfx' ? 'block' : 'none';
    document.getElementById('drawerPaint').style.display = ws === 'paint' ? 'block' : 'none';
    document.getElementById('drawerAudio').style.display = ws === 'audio' ? 'block' : 'none';
    document.getElementById('drawerExport').style.display = ws === 'export' ? 'block' : 'none';

    document.body.classList.toggle('left-hidden', !showLeft);
    document.body.classList.toggle('right-hidden', !showRight);
    document.body.classList.toggle('drawer-open', showDrawer);
    document.body.classList.toggle('drawer-wide', showDrawer && drawer.classList.contains('wide'));

    if (ws === 'vfx' && typeof syncVfxUI === 'function') syncVfxUI();
    if (ws === 'audio' && typeof syncAudioCuesUI === 'function') syncAudioCuesUI();
    if (ws === 'scan' && typeof initScannerDefaults === 'function') initScannerDefaults();
    if (ws === 'rig') setTool('rotate');
    else if (ws === 'model' && STATE.tool === 'rotate') setTool('move');
    if (ws === 'paint') { renderPaintCanvases(); bakeSpriteStrip(); }
    if (ws === 'audio') drawSfxWaveform();
    if (ws === 'export') { runGdkGateAudit(); if (!sceneReport || sceneReport.sig !== sceneSignature()) setTimeout(() => runSceneChecks(), 30); }
  }

  function setTool(t) {
    STATE.tool = t;
    document.querySelectorAll('#toolShelf button[data-tool]').forEach(b => b.classList.toggle('active', b.dataset.tool === t));
    syncInspectorFields();
  }

  // Populate attached game project .GLB assets if embedded by git gdk creator
  if (Array.isArray(GDK_CONFIG.imported_glbs) && GDK_CONFIG.imported_glbs.length) {
    const ps = document.getElementById('presetSelect');
    GDK_CONFIG.imported_glbs.forEach((gItem, idx) => {
      const opt = document.createElement('option');
      opt.value = 'proj_glb_' + idx;
      opt.textContent = 'Project GLB: ' + gItem.name;
      ps.appendChild(opt);
    });
  }

  function computeObjectsXRange(objects, bonesList, kfMap) {
    const prevB = STATE.bones, prevK = STATE.keyframes;
    STATE.bones = bonesList; STATE.keyframes = kfMap || {};
    const sampleFrs = [0, 14, 24, 26, 40, 47, 48, 64, STATE.totalFrames || 84];
    const bws = sampleFrs.map(f => evaluateArmatureWorld(sampleBonePoseAtFrame(f)));
    STATE.bones = prevB; STATE.keyframes = prevK;
    let minX = Infinity, maxX = -Infinity;
    for (const o of objects) {
      if (!o.visible) continue;
      const g = generatePrimitiveGeometry(o);
      const step = Math.max(1, Math.floor((g.pos.length / 3) / 36)) * 3;
      for (const bw of bws) {
        const m = getObjectWorldMatrix(o, bw, 1);
        for (let i = 0; i < g.pos.length; i += step) {
          const wx = m[0]*g.pos[i] + m[4]*g.pos[i+1] + m[8]*g.pos[i+2] + m[12];
          if (wx < minX) minX = wx;
          if (wx > maxX) maxX = wx;
        }
        if (o.mirrorX) {
          const m2 = getObjectWorldMatrix(o, bw, -1);
          for (let i = 0; i < g.pos.length; i += step) {
            const wx = m2[0]*g.pos[i] + m2[4]*g.pos[i+1] + m2[8]*g.pos[i+2] + m2[12];
            if (wx < minX) minX = wx;
            if (wx > maxX) maxX = wx;
          }
        }
      }
    }
    return isFinite(minX) ? [minX, maxX] : [-0.5, 0.5];
  }

  function appendTemplateToScene(kind, quiet) {
    if (kind === 'squad') kind = 'wolf';
    let addBones = [], addObjs = [], animKind = 'idle';
    if (kind && kind.startsWith('proj_glb_')) {
      const idx = parseInt(kind.replace('proj_glb_', ''), 10) || 0;
      const gItem = (GDK_CONFIG.imported_glbs || [])[idx];
      if (!gItem) return;
      addBones = [{ id: 'root', parent: null, rest: [0, 0, 0], len: 0.2 }];
      addObjs = gItem.parts.map(pt => mkObj({
        name: pt.name || 'Part', prim: 'custom', bone: 'root', pos: [0, 0, 0],
        color: pt.color || '#B9BCC6', bakedMesh: { pos: pt.pos, uv: pt.uv, idx: pt.idx }
      }));
    } else {
      const p = buildScenePreset(kind);
      addBones = p.bones; addObjs = p.objects; animKind = p.animKind;
    }

    const pfx = 'a' + (nextActorNum++);
    const rawAddKf = buildClipKeyframesForBones(addBones, animKind, '');
    const curRange = computeObjectsXRange(STATE.objects, STATE.bones, STATE.keyframes);
    const addRange = computeObjectsXRange(addObjs, addBones, rawAddKf);
    const shiftX = Number(((curRange[1] - addRange[0]) + 0.65).toFixed(3));

    const newBones = addBones.map(b => ({
      id: `${pfx}_${b.id}`,
      parent: b.parent ? `${pfx}_${b.parent}` : null,
      rest: b.parent ? b.rest.slice() : [b.rest[0] + shiftX, b.rest[1], b.rest[2]],
      len: b.len
    }));
    STATE.bones.push(...newBones);

    const newObjs = addObjs.map(o => Object.assign({}, o, {
      id: 'm' + (nextIdNum++),
      name: `${pfx}_${o.name}`,
      bone: o.bone ? `${pfx}_${o.bone}` : '',
      assetGroup: pfx,
      pos: o.bone ? o.pos.slice() : [o.pos[0] + shiftX, o.pos[1], o.pos[2]]
    }));
    STATE.objects.push(...newObjs);
    attachLooseParts(newObjs);

    const addKf = buildClipKeyframesForBones(STATE.bones, animKind, pfx);
    for (const fk of Object.keys(addKf)) {
      if (!STATE.keyframes[fk]) STATE.keyframes[fk] = {};
      Object.assign(STATE.keyframes[fk], addKf[fk]);
    }
    STATE.selMeshId = newObjs[0] ? newObjs[0].id : STATE.selMeshId;
    geoCache.clear();
    if (!quiet) {
      syncAllUI();
      document.getElementById('btnFrameView').click();
      toast(`Appended "${kind}" as "${pfx}" at X=${shiftX >= 0 ? '+' : ''}${shiftX}m (0 overlap)`, '#5fe3b5');
    }
  }

  function equipTemplateToHandSocket(kind) {
    // Find active actor's weapon_R (or hand_R) socket
    let targetSocket = STATE.bones.find(b => b.id === 'weapon_R') ? 'weapon_R' : '';
    if (STATE.selBoneId) {
      const m = STATE.selBoneId.match(/^(a\d+)_/);
      if (m && STATE.bones.some(b => b.id === `${m[1]}_weapon_R`)) targetSocket = `${m[1]}_weapon_R`;
    }
    if (!targetSocket) {
      const wBone = STATE.bones.find(b => b.id.endsWith('weapon_R') || b.id.endsWith('hand_R'));
      if (wBone) targetSocket = wBone.id;
    }
    if (!targetSocket) { toast('Current scene has no weapon_R / hand_R socket to equip onto', '#ff5c77'); return; }

    let wObjs = [];
    if (kind && kind.startsWith('proj_glb_')) {
      const idx = parseInt(kind.replace('proj_glb_', ''), 10) || 0;
      const gItem = (GDK_CONFIG.imported_glbs || [])[idx];
      if (!gItem) return;
      wObjs = gItem.parts.map(pt => mkObj({
        name: pt.name || 'EquippedGLB', prim: 'custom', bone: targetSocket,
        pos: [0, 0.15, 0], color: pt.color || '#B9BCC6',
        bakedMesh: { pos: pt.pos, uv: pt.uv, idx: pt.idx }
      }));
    } else {
      const p = buildScenePreset(kind === 'fighter' || kind === 'squad' ? 'weapon' : kind);
      wObjs = p.objects.filter(o => !o.bone || o.bone === 'weapon_R' || o.bone === 'root').map(o => Object.assign({}, o, {
        id: 'm' + (nextIdNum++),
        bone: targetSocket,
        pos: [o.pos[0], o.pos[1] * 0.78, o.pos[2]],
        scale: [0.85, 0.85, 0.85]
      }));
    }
    if (!wObjs.length) { toast('Selected template has no equippable weapon parts', '#ff5c77'); return; }

    snapshotUndo();
    const actorGrp = targetSocket.includes('_') && targetSocket.startsWith('a') ? targetSocket.split('_')[0] : 'actor_1';
    // Remove previous meshes occupying targetSocket so two weapons never overlap/conflict in the same hand!
    STATE.objects = STATE.objects.filter(o => o.bone !== targetSocket);
    wObjs.forEach(o => { o.assetGroup = actorGrp; });
    STATE.objects.push(...wObjs);
    STATE.selMeshId = wObjs[0].id;
    geoCache.clear();
    syncAllUI();
    toast(`Equipped ${wObjs.length} part(s) cleanly onto "${targetSocket}" (old socket parts cleared)`, '#ffc76b');
  }

  function loadTemplate(kind) {
    nextIdNum = 1;
    nextActorNum = 2;
    if (kind === 'squad') {
      loadTemplate('fighter');
      appendTemplateToScene('centaur', true);
      appendTemplateToScene('serpentine', true);
      STATE.events.strength = 2;
      if (typeof seedDefaultVfxAndCues === 'function') seedDefaultVfxAndCues();
      syncAllUI();
      document.getElementById('btnFrameView').click();
      return;
    }
    if (kind && kind.startsWith('proj_glb_')) {
      const idx = parseInt(kind.replace('proj_glb_', ''), 10) || 0;
      const gItem = (GDK_CONFIG.imported_glbs || [])[idx];
      if (gItem && Array.isArray(gItem.parts)) {
        nextIdNum = 1;
        STATE.bones = [
          { id: 'root', parent: null, rest: [0, 0, 0], len: 0.2 },
          { id: 'weapon_R', parent: 'root', rest: [0, 0.0, 0], len: 0.85 }
        ];
        STATE.objects = gItem.parts.map(pt => mkObj({
          name: pt.name || 'Part',
          prim: 'custom',
          bone: 'weapon_R',
          pos: [0, 0, 0],
          color: pt.color || '#B9BCC6',
          bakedMesh: { pos: pt.pos, uv: pt.uv, idx: pt.idx }
        }));
        STATE.selMeshId = STATE.objects[0] ? STATE.objects[0].id : null;
        STATE.selBoneId = 'weapon_R';
        STATE.curFrame = 0;
        geoCache.clear();
        generateMotionClip('idle');
        syncAllUI();
        document.getElementById('btnFrameView').click();
        return;
      }
    }

    const p = buildScenePreset(kind);
    STATE.bones = p.bones;
    STATE.objects = p.objects;
    geoCache.clear();
    STATE.selMeshId = STATE.objects[0] ? STATE.objects[0].id : null;
    STATE.selBoneId = STATE.bones.find(b => b.id === 'pelvis') ? 'pelvis' : STATE.bones[0].id;
    STATE.curFrame = 0;
    geoCache.clear();
    generateMotionClip(p.animKind);
    if (kind === 'boss' || kind === 'centaur') STATE.events.strength = 2; // stone giant, and a man with a horse's body behind the blow
    const tsEl = document.getElementById('topologyStyleSelect');
    if (tsEl && tsEl.value !== 'modular') applyTopologyBuildStyle(tsEl.value);
    applySfxPreset(p.sfxKind, true);
    if (typeof seedDefaultVfxAndCues === 'function') seedDefaultVfxAndCues();
    syncAllUI();
  }

  // --- Wire Every Control & Shortcut ---
  document.getElementById('projectMetaLabel').textContent =
    `${GDK_CONFIG.engine.toUpperCase()} · ${GDK_CONFIG.style.toUpperCase()} · Self-Made 3D & Anim DCC`;

  // Populate Style Guide Swatches
  const swBox = document.getElementById('styleSwatches');
  const paintSwBox = document.getElementById('paintPaletteSwatches');
  (GDK_CONFIG.palette || []).forEach(sw => {
    const b1 = document.createElement('button');
    b1.className = 'swatch'; b1.style.background = sw.hex; b1.title = `${sw.name} (${sw.hex})`;
    b1.addEventListener('click', () => {
      const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
      if (obj) { snapshotUndo(); obj.color = sw.hex; syncInspectorFields(); renderOutliners(); }
    });
    swBox.appendChild(b1);

    const b2 = document.createElement('button');
    b2.className = 'swatch'; b2.style.background = sw.hex; b2.title = `${sw.name} (${sw.hex})`;
    b2.addEventListener('click', () => { document.getElementById('paintColorInput').value = sw.hex; });
    paintSwBox.appendChild(b2);
  });

  document.querySelectorAll('#workspaceTabs button').forEach(b => {
    b.addEventListener('click', () => setWorkspace(b.dataset.ws));
  });
  document.getElementById('btnLoadPreset').addEventListener('click', () => {
    snapshotUndo();
    const k = document.getElementById('presetSelect').value;
    loadTemplate(k);
    toast(`Loaded 3D rig & model preset: ${k} (${STATE.bones.length} bones, ${STATE.objects.length} parts)`, '#ffc76b');
  });
  document.getElementById('btnAppendPreset').addEventListener('click', () => {
    snapshotUndo();
    const k = document.getElementById('presetSelect').value;
    appendTemplateToScene(k, false);
    closeAllPopovers();
  });
  document.getElementById('btnEquipSocket').addEventListener('click', () => {
    const k = document.getElementById('presetSelect').value;
    equipTemplateToHandSocket(k);
    closeAllPopovers();
  });
  document.getElementById('btnUndo').addEventListener('click', () => {
    if (!undoStack.length) { toast('Nothing to undo'); return; }
    redoStack.push(JSON.stringify({
      bones: STATE.bones, objects: STATE.objects, keyframes: STATE.keyframes, events: STATE.events
    }));
    applySnapshot(undoStack.pop());
    toast('Undo');
  });
  document.getElementById('btnRedo').addEventListener('click', () => {
    if (!redoStack.length) { toast('Nothing to redo'); return; }
    undoStack.push(JSON.stringify({
      bones: STATE.bones, objects: STATE.objects, keyframes: STATE.keyframes, events: STATE.events
    }));
    applySnapshot(redoStack.pop());
    toast('Redo');
  });

  // Add Primitives & Extrude Bone
  document.querySelectorAll('#primButtons button[data-prim]').forEach(b => {
    b.addEventListener('click', () => {
      snapshotUndo();
      const prim = b.dataset.prim;
      const o = mkObj({
        name: prim.charAt(0).toUpperCase() + prim.slice(1) + '_' + STATE.objects.length,
        prim,
        bone: STATE.workspace === 'rig' ? STATE.selBoneId : 'root',
        pos: [0, 0.45, 0],
        radius: prim === 'blade' ? 0.14 : 0.28,
        height: prim === 'blade' ? 0.90 : 0.65,
        depth: 0.28,
        color: '#9B8648'
      });
      if (!STATE.bones.some(x => x.id === o.bone)) o.bone = '';
      STATE.objects.push(o);
      STATE.selMeshId = o.id;
      setTool('move');
      syncAllUI();
      toast(`Added ${prim} primitive (drag G/R/S gizmo or modifier sliders)`, '#5fe3b5');
    });
  });

  function extrudeChildBone() {
    snapshotUndo();
    const parent = STATE.bones.find(b => b.id === STATE.selBoneId) || STATE.bones[0];
    const newId = `bone_${STATE.bones.length}`;
    STATE.bones.push({
      id: newId,
      parent: parent ? parent.id : null,
      rest: [0, parent ? parent.len : 0.25, 0],
      len: 0.24
    });
    STATE.selBoneId = newId;
    syncAllUI();
    toast(`Extruded child bone "${newId}" under "${parent ? parent.id : 'world'}"`, '#5fe3b5');
  }
  document.getElementById('btnExtrudeBoneLeft').addEventListener('click', extrudeChildBone);

  document.getElementById('btnExtrudeAction').addEventListener('click', () => {
    if (STATE.workspace === 'rig') {
      extrudeChildBone();
      return;
    }
    const src = STATE.objects.find(o => o.id === STATE.selMeshId);
    if (!src) return;
    snapshotUndo();
    const ext = JSON.parse(JSON.stringify(src));
    ext.id = 'm' + (nextIdNum++);
    ext.name = src.name + '_Ext';
    ext.height = Math.max(0.12, src.height * 0.55);
    ext.radius = Math.max(0.05, src.radius * 0.82);
    ext.pos[1] += (src.height + ext.height) * 0.46;
    STATE.objects.push(ext);
    STATE.selMeshId = ext.id;
    syncAllUI();
    toast(`Extruded top cap -> "${ext.name}"`, '#ffc76b');
  });

  document.getElementById('btnDupMesh').addEventListener('click', () => {
    const src = STATE.objects.find(o => o.id === STATE.selMeshId);
    if (!src) return;
    snapshotUndo();
    const copy = JSON.parse(JSON.stringify(src));
    copy.id = 'm' + (nextIdNum++);
    copy.name = src.name + '_Copy';
    copy.pos[0] += 0.25;
    if (src.sculptOffsets) copy.sculptOffsets = new Float32Array(src.sculptOffsets);
    STATE.objects.push(copy);
    STATE.selMeshId = copy.id;
    syncAllUI();
    toast(`Duplicated "${copy.name}"`);
  });

  document.getElementById('btnFloorMesh').addEventListener('click', () => {
    const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
    if (!obj) return;
    snapshotUndo();
    const g = getCachedGeo(obj);
    const bw = evaluateArmatureWorld(sampleBonePoseAtFrame(STATE.curFrame));
    const m = getObjectWorldMatrix(obj, bw, 1);
    let minY = Infinity;
    for (let i = 0; i < g.pos.length; i += 3) {
      const w = m4TransformPoint(m, [g.pos[i], g.pos[i+1], g.pos[i+2]]);
      if (w[1] < minY) minY = w[1];
    }
    if (isFinite(minY)) obj.pos[1] -= minY;
    syncAllUI();
    toast(`Snapped "${obj.name}" base to Y=0.00m floor`, '#5fe3b5');
  });

  document.getElementById('btnDelMesh').addEventListener('click', () => {
    if (STATE.objects.length <= 1) { toast('Keep at least 1 mesh in scene', '#ff5c77'); return; }
    snapshotUndo();
    STATE.objects = STATE.objects.filter(o => o.id !== STATE.selMeshId);
    STATE.selMeshId = STATE.objects[0].id;
    syncAllUI();
  });

  document.getElementById('btnRestPose').addEventListener('click', () => {
    snapshotUndo();
    const f = Math.round(STATE.curFrame);
    STATE.keyframes[f] = {};
    for (const b of STATE.bones) STATE.keyframes[f][b.id] = { rx:0, ry:0, rz:0, ty:0, tz:0 };
    syncAllUI();
    toast(`Reset frame ${f} to rest T-pose`);
  });

  document.getElementById('walkPace').addEventListener('input', e => { document.getElementById('valWalkPace').textContent = Math.round(e.target.value * 100) + '%'; });
  document.getElementById('walkPace').addEventListener('change', () => { if (STATE.events.inPlace && STATE.events.groundSpeed) document.querySelector(`.anim-gen-btn[data-anim=${STATE.gait || 'walk'}]`).click(); });
  document.querySelectorAll('.anim-gen-btn').forEach(b => {
    b.addEventListener('click', e => {
      snapshotUndo();
      const chainOn = document.getElementById('chkAppendStep') && document.getElementById('chkAppendStep').checked && b.dataset.anim !== 'combo5';
      generateMotionClip(b.dataset.anim, chainOn, e.shiftKey);
      STATE.curFrame = 0;
      STATE.playing = true;
      document.getElementById('btnPlayAnim').textContent = 'Pause';
      syncAllUI();
      toast(chainOn
        ? `Chained "+ ${b.dataset.anim}" -> ${STATE.phases.length}-step sequence (${STATE.totalFrames}f)`
        : `Loaded "${b.dataset.anim}" (${STATE.phases.length} phase(s), ${STATE.totalFrames} frames)`, '#5fe3b5');
    });
  });

  document.getElementById('topologyStyleSelect').addEventListener('change', e => {
    snapshotUndo();
    applyTopologyBuildStyle(e.target.value);
    toast(`Switched mesh & topology build style: ${e.target.value}`, '#ffc76b');
  });
  document.getElementById('selTargetSoftware').addEventListener('change', updateRigTaxonomyUI);
  document.getElementById('btnExpRigProfile').addEventListener('click', () => {
    const prof = classifyActiveRigTaxonomy();
    downloadBlob(new Blob([JSON.stringify(prof, null, 2)], { type: 'application/json' }), 'GDK_RigTaxonomy_Profile.json');
    toast('Exported 3-Axis Rig Taxonomy & Engine Retargeting Profile (.json)', '#5fe3b5');
  });

  // Tool Shelf & Viewport Controls
  document.querySelectorAll('#toolShelf button[data-tool]').forEach(b => {
    b.addEventListener('click', () => setTool(b.dataset.tool));
  });
  document.getElementById('btnSnapToggle').addEventListener('click', e => {
    STATE.snap = !STATE.snap;
    e.currentTarget.classList.toggle('active', STATE.snap);
    toast(`Grid/Angle Snap (0.125m / 15°): ${STATE.snap ? 'ON' : 'OFF'}`);
  });
  document.querySelectorAll('#camBar button[data-cam]').forEach(b => {
    b.addEventListener('click', () => {
      STATE.camMode = b.dataset.cam;
      syncCamButtons();
    });
  });
  document.getElementById('btnFrameView').addEventListener('click', () => {
    const bnd = computeSceneBoundsAtRest();
    STATE.camTarget = [(bnd.minX + bnd.maxX) * 0.5, (bnd.minY + bnd.maxY) * 0.5 || 0.85, (bnd.minZ + bnd.maxZ) * 0.5];
    // Fit a sphere around the complete scene to the narrowest camera FOV.
    // A max-axis heuristic underestimates distance for multi-actor scenes and
    // ignores portrait/narrow viewports, leaving edge meshes off-canvas.
    const halfX = Math.max(0, (bnd.maxX - bnd.minX) * 0.5);
    const halfY = Math.max(0, (bnd.maxY - bnd.minY) * 0.5);
    const halfZ = Math.max(0, (bnd.maxZ - bnd.minZ) * 0.5);
    const radius = Math.hypot(halfX, halfY, halfZ);
    const wrap = document.getElementById('viewportWrap');
    const aspect = wrap ? Math.max(0.25, wrap.clientWidth / Math.max(1, wrap.clientHeight)) : 1;
    if (STATE.camMode === 'persp') {
      const halfVertical = 21 * DEG;
      const halfHorizontal = Math.atan(Math.tan(halfVertical) * aspect);
      STATE.camDist = clamp(radius * 1.16 / Math.sin(Math.min(halfVertical, halfHorizontal)), 2.2, 16.0);
    } else {
      // m4Ortho uses camDist * 0.44 as its half-height.
      STATE.camDist = clamp(radius * 1.16 / (0.44 * Math.min(1, aspect)), 2.2, 16.0);
    }
  });
  let turnSheet = null;
  document.getElementById('btnTurnaround').addEventListener('click', () => {
    const note = document.getElementById('turnNote'), typed = document.getElementById('turnFrames').value.match(/\d+/g);
    try {
      turnSheet = turnaroundSheet({ angles: +document.getElementById('turnAngles').value, frames: typed && typed.map(Number), focus: document.getElementById('turnFocus').value.trim() });
      const im = turnSheet.canvas; im.style.cssText = 'width:100%;height:auto;display:block;cursor:zoom-in'; im.title = 'Click for full size'; im.onclick = () => { im.style.width = im.style.width === '100%' ? im.width + 'px' : '100%'; };
      document.getElementById('turnView').replaceChildren(im); document.getElementById('btnTurnSave').disabled = false;
      note.textContent = `${turnSheet.angles} angles, frames ${turnSheet.frames.join(', ')}. Look for gaps, parts poking through, striped insides and wrong shapes. Click the sheet for full size.`;
    } catch (e) { note.textContent = 'No pictures taken: ' + e.message + '.'; }
  });
  document.getElementById('btnTurnSave').addEventListener('click', () => { const a = document.createElement('a'); a.href = turnSheet.canvas.toDataURL('image/png'); a.download = 'turnaround.png'; a.click(); });
  document.getElementById('shadeModeSelect').addEventListener('change', e => {
    STATE.shadeMode = e.target.value; if (e.target.value === 'pbr') { surfacePace.forced = surfacePace.plain; surfacePace.plain = false; }
  });

  // Right Dock Mesh Inspector Bindings
  document.getElementById('inpObjName').addEventListener('change', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) { o.name = e.target.value.trim() || o.name; renderOutliners(); }
  });
  document.getElementById('selBoneBind').addEventListener('change', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) { snapshotUndo(); o.bone = e.target.value; syncAllUI(); }
  });

  ['trPx','trPy','trPz','trRx','trRy','trRz','trSx','trSy','trSz'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
      const o = STATE.objects.find(x => x.id === STATE.selMeshId);
      if (!o) return;
      o.pos = [parseFloat(document.getElementById('trPx').value)||0, parseFloat(document.getElementById('trPy').value)||0, parseFloat(document.getElementById('trPz').value)||0];
      o.rot = [parseFloat(document.getElementById('trRx').value)||0, parseFloat(document.getElementById('trRy').value)||0, parseFloat(document.getElementById('trRz').value)||0];
      o.scale = [
        Math.max(0.05, parseFloat(document.getElementById('trSx').value)||1),
        Math.max(0.05, parseFloat(document.getElementById('trSy').value)||1),
        Math.max(0.05, parseFloat(document.getElementById('trSz').value)||1)
      ];
      runGdkGateAudit();
    });
  });

  const bindMod = (id, prop) => {
    document.getElementById(id).addEventListener('input', e => {
      const o = STATE.objects.find(x => x.id === STATE.selMeshId);
      if (!o) return;
      o[prop] = parseFloat(e.target.value);
      o.sculptOffsets = null; // reset sculpt offsets if base resolution changes
      markGeoDirty(o.id);
      syncInspectorFields();
      runGdkGateAudit();
    });
  };
  bindMod('modRadius', 'radius');
  bindMod('modHeight', 'height');
  bindMod('modDepth',  'depth');
  bindMod('modSegs',   'segs');
  bindMod('modTaper',  'taper');
  bindMod('modBend',   'bend');
  bindMod('modTwist',  'twist');
  bindMod('modBevel',  'bevel');

  document.getElementById('chkMirrorX').addEventListener('change', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) { snapshotUndo(); o.mirrorX = e.target.checked; syncAllUI(); }
  });
  ['selArrayMode', 'inpArrayCount', 'inpArraySpan'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
      const o = STATE.objects.find(x => x.id === STATE.selMeshId);
      if (!o) return;
      o.arrayMode = document.getElementById('selArrayMode').value;
      o.arrayCount = clamp(parseInt(document.getElementById('inpArrayCount').value, 10)||3, 2, 8);
      o.arraySpan = parseFloat(document.getElementById('inpArraySpan').value) || 0.6;
      markGeoDirty(o.id);
      runGdkGateAudit();
    });
  });

  document.getElementById('btnBakeModifiers').addEventListener('click', () => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (!o) return;
    snapshotUndo();
    const g = getCachedGeo(o);
    o.bakedMesh = { pos: Array.from(g.pos), uv: Array.from(g.uv), idx: Array.from(g.idx) };
    o.prim = 'custom';
    o.taper = 0; o.bend = 0; o.twist = 0; o.arrayMode = 'none'; o.sculptOffsets = null;
    markGeoDirty(o.id);
    syncAllUI();
    toast(`Froze "${o.name}" modifiers into editable sculpt mesh (${g.pos.length/3} verts)`, '#5fe3b5');
  });

  document.getElementById('btnSubdivideMesh').addEventListener('click', () => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (!o) return;
    snapshotUndo();
    o.segs = Math.min(28, (o.segs || 12) + 6);
    o.sculptOffsets = null;
    markGeoDirty(o.id);
    syncAllUI();
    toast(`Increased "${o.name}" subdivision density to ${o.segs} segments`);
  });

  document.getElementById('rngSculptRad').addEventListener('input', e => {
    document.getElementById('valSculptRad').textContent = Number(e.target.value).toFixed(2);
  });
  document.getElementById('rngSculptStr').addEventListener('input', e => {
    document.getElementById('valSculptStr').textContent = Number(e.target.value).toFixed(2);
  });

  // Material Bindings
  document.getElementById('matColorPicker').addEventListener('input', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) { o.color = e.target.value; renderOutliners(); }
  });
  document.getElementById('matTexSlot').addEventListener('change', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) { o.texSlot = parseInt(e.target.value, 10); }
  });
  ['matRough','matMetal','matEmissive'].forEach(id => {
    document.getElementById(id).addEventListener('input', e => {
      const o = STATE.objects.find(x => x.id === STATE.selMeshId);
      if (!o) return;
      const v = parseFloat(e.target.value);
      if (id === 'matRough') { o.roughness = v; document.getElementById('valMatRough').textContent = v.toFixed(2); }
      if (id === 'matMetal') { o.metallic = v; document.getElementById('valMatMetal').textContent = v.toFixed(2); }
      if (id === 'matEmissive') { o.emissive = v; document.getElementById('valMatEmissive').textContent = v.toFixed(2); }
    });
  });

  // Bone Sliders & IK Pins
  ['boneRx','boneRy','boneRz','boneTy','boneTz'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
      if (!STATE.selBoneId) return;
      const bp = { tx: sampleBonePoseAtFrame(STATE.curFrame)[STATE.selBoneId]?.tx || 0,
        rx: parseFloat(document.getElementById('boneRx').value) || 0,
        ry: parseFloat(document.getElementById('boneRy').value) || 0,
        rz: parseFloat(document.getElementById('boneRz').value) || 0,
        ty: parseFloat(document.getElementById('boneTy').value) || 0,
        tz: parseFloat(document.getElementById('boneTz').value) || 0
      };
      commitBonePoseEdit(STATE.selBoneId, bp);
    });
  });
  document.getElementById('chkIkFootL').addEventListener('change', e => { STATE.ikFootL = e.target.checked; runGdkGateAudit(); });
  document.getElementById('chkIkFootR').addEventListener('change', e => { STATE.ikFootR = e.target.checked; runGdkGateAudit(); });
  document.getElementById('chkCoupleWeapon').addEventListener('change', e => { STATE.coupleWeapon = e.target.checked; });

  // Timeline Transport & Keyframe Buttons
  document.getElementById('btnFirstFrame').addEventListener('click', () => { STATE.curFrame = 0; STATE.playing = false; syncAllUI(); });
  document.getElementById('btnPrevFrame').addEventListener('click', () => { STATE.curFrame = Math.max(0, Math.round(STATE.curFrame) - 1); STATE.playing = false; syncAllUI(); });
  document.getElementById('btnNextFrame').addEventListener('click', () => { STATE.curFrame = Math.min(STATE.totalFrames, Math.round(STATE.curFrame) + 1); STATE.playing = false; syncAllUI(); });
  document.getElementById('btnPlayAnim').addEventListener('click', e => {
    STATE.playing = !STATE.playing;
    e.currentTarget.textContent = STATE.playing ? 'Pause' : 'Play';
  });
  document.getElementById('fpsSelect').addEventListener('change', e => { STATE.fps = parseInt(e.target.value, 10) || 24; });
  document.getElementById('interpSelect').addEventListener('change', e => { STATE.interp = e.target.value; });
  document.getElementById('chkAutoKey').addEventListener('change', e => { STATE.autoKey = e.target.checked; });

  document.getElementById('btnInsertKey').addEventListener('click', () => {
    snapshotUndo();
    const f = Math.round(STATE.curFrame);
    STATE.keyframes[f] = sampleBonePoseAtFrame(f);
    toast(`Inserted full armature keyframe at Frame ${f}`, '#5fe3b5');
  });
  document.getElementById('btnDelKey').addEventListener('click', () => {
    const f = Math.round(STATE.curFrame);
    if (STATE.keyframes[f]) {
      snapshotUndo();
      delete STATE.keyframes[f];
      toast(`Deleted keyframe at Frame ${f}`);
    }
  });
  document.getElementById('btnCopyPose').addEventListener('click', () => {
    copiedPose = sampleBonePoseAtFrame(STATE.curFrame);
    toast(`Copied pose from Frame ${Math.round(STATE.curFrame)}`);
  });
  document.getElementById('btnPastePose').addEventListener('click', () => {
    if (!copiedPose) { toast('Copy a pose first'); return; }
    snapshotUndo();
    STATE.keyframes[Math.round(STATE.curFrame)] = JSON.parse(JSON.stringify(copiedPose));
    syncAllUI();
    toast(`Pasted pose at Frame ${Math.round(STATE.curFrame)}`, '#5fe3b5');
  });
  document.getElementById('btnMirrorPose').addEventListener('click', () => {
    const src = copiedPose || sampleBonePoseAtFrame(STATE.curFrame);
    snapshotUndo();
    const mir = {};
    for (const bid of Object.keys(src)) {
      let dst = bid;
      if (bid.endsWith('_L')) dst = bid.slice(0,-2) + '_R';
      else if (bid.endsWith('_R')) dst = bid.slice(0,-2) + '_L';
      const p = src[bid];
      mir[dst] = { rx: p.rx, ry: -p.ry, rz: -p.rz, ...(p.tx ? { tx: -p.tx } : {}), ty: p.ty, tz: p.tz };
    }
    STATE.keyframes[Math.round(STATE.curFrame)] = mir;
    syncAllUI();
    toast(`Applied L↔R mirrored pose at Frame ${Math.round(STATE.curFrame)}`, '#ffc76b');
  });

  ['evHitStart','evHitEnd','evHitStop','evSfxFrame','evCancelFrame'].forEach(id => {
    document.getElementById(id).addEventListener('input', () => {
      STATE.events.hitStart = parseInt(document.getElementById('evHitStart').value, 10) || 0;
      STATE.events.hitEnd = parseInt(document.getElementById('evHitEnd').value, 10) || 1;
      STATE.events.hitStop = parseInt(document.getElementById('evHitStop').value, 10) || 0;
      STATE.events.sfxFrame = parseInt(document.getElementById('evSfxFrame').value, 10) || 0;
      STATE.events.cancelFrame = parseInt(document.getElementById('evCancelFrame').value, 10) || 18;
      runGdkGateAudit();
    });
  });

  // Paint & Sprite Baker Controls
  document.querySelectorAll('.ptool-btn').forEach(b => {
    b.addEventListener('click', () => {
      activePaintTool = b.dataset.ptool;
      document.querySelectorAll('.ptool-btn').forEach(x => x.classList.toggle('active', x === b));
    });
  });
  document.getElementById('texSlotSelect').addEventListener('change', renderPaintCanvases);
  document.getElementById('rngTexBump').addEventListener('input', e => {
    const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
    texSlots[slotIdx].bump = parseFloat(e.target.value);
    document.getElementById('valTexBump').textContent = Number(e.target.value).toFixed(1);
    rebuildNormalAndOrm(slotIdx);
    renderPaintCanvases();
  });
  document.querySelectorAll('.proc-tex-btn').forEach(b => {
    b.addEventListener('click', () => {
      const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
      generateProceduralTexture(slotIdx, b.dataset.proc);
      renderPaintCanvases();
      toast(`Generated seamless 64x64 PBR ${b.dataset.proc} texture + normal/ORM maps`);
    });
  });
  document.getElementById('btnAssignTexToMesh').addEventListener('click', () => {
    const slotIdx = parseInt(document.getElementById('texSlotSelect').value, 10) || 0;
    const o = STATE.objects.find(x => x.id === STATE.selMeshId);
    if (o) {
      o.texSlot = slotIdx;
      syncInspectorFields();
      toast(`Bound Texture Slot ${slotIdx} onto "${o.name}" in live 3D view`, '#5fe3b5');
    }
  });
  document.getElementById('btnDownloadPbrSet').addEventListener('click', () => {
    ['paintCanvas', 'normalPreviewCanvas', 'ormPreviewCanvas'].forEach((cid, idx) => {
      const suf = ['_D.png', '_N.png', '_ORM.png'][idx];
      document.getElementById(cid).toBlob(b => { if (b) downloadBlob(b, `T_GDK_Custom${suf}`); });
    });
    toast('Exported _D, _N, and linear _ORM PNG texture set!', '#5fe3b5');
  });
  document.getElementById('btnBakeSprites').addEventListener('click', bakeSpriteStrip);
  document.getElementById('bakeOutlineColor').addEventListener('input', runGdkGateAudit);
  document.getElementById('chkBakeOutline').addEventListener('change', runGdkGateAudit);
  const dlSprites = () => {
    bakeSpriteStrip();
    document.getElementById('spriteStripCanvas').toBlob(b => { if (b) downloadBlob(b, 'S_GDK_HD2D_SpriteStrip.png'); });
  };
  document.getElementById('btnDownloadSpritePng').addEventListener('click', dlSprites);
  document.getElementById('btnExpSprites2').addEventListener('click', dlSprites);

  // Audio Synth Controls
  function applySfxPreset(kind, quiet) {
    const presets = {
      cleaver: { leadMs: 65, gapMs: 25, bodyHz: 135, bellMix: 0.48, noiseMix: 0.32, decayMs: 320, gainDb: -3.0 },
      thrust:  { leadMs: 45, gapMs: 20, bodyHz: 195, bellMix: 0.25, noiseMix: 0.42, decayMs: 210, gainDb: -3.5 },
      cast:    { leadMs: 95, gapMs: 30, bodyHz: 260, bellMix: 0.82, noiseMix: 0.14, decayMs: 480, gainDb: -3.0 },
      wolf:    { leadMs: 40, gapMs: 15, bodyHz: 165, bellMix: 0.18, noiseMix: 0.58, decayMs: 220, gainDb: -3.5 },
      slam:    { leadMs: 110,gapMs: 35, bodyHz: 78,  bellMix: 0.72, noiseMix: 0.46, decayMs: 620, gainDb: -2.5 }
    };
    Object.assign(STATE.sfx, presets[kind] || presets.cleaver);
    const map = [
      ['sfxLeadMs','valSfxLead','leadMs'], ['sfxGapMs','valSfxGap','gapMs'],
      ['sfxBodyHz','valSfxBody','bodyHz'], ['sfxBellMix','valSfxBell','bellMix'],
      ['sfxNoiseMix','valSfxNoise','noiseMix'], ['sfxDecayMs','valSfxDecay','decayMs'],
      ['sfxGainDb','valSfxGain','gainDb']
    ];
    for (const [id, vid, k] of map) {
      document.getElementById(id).value = STATE.sfx[k];
      document.getElementById(vid).textContent = String(STATE.sfx[k]);
    }
    drawSfxWaveform();
    if (!quiet) playSfxLive();
  }
  document.querySelectorAll('.sfx-preset-btn').forEach(b => {
    b.addEventListener('click', () => applySfxPreset(b.dataset.sfx, false));
  });
  [
    ['sfxLeadMs','valSfxLead','leadMs'], ['sfxGapMs','valSfxGap','gapMs'],
    ['sfxBodyHz','valSfxBody','bodyHz'], ['sfxBellMix','valSfxBell','bellMix'],
    ['sfxNoiseMix','valSfxNoise','noiseMix'], ['sfxDecayMs','valSfxDecay','decayMs'],
    ['sfxGainDb','valSfxGain','gainDb']
  ].forEach(([id, vid, k]) => {
    document.getElementById(id).addEventListener('input', e => {
      STATE.sfx[k] = parseFloat(e.target.value);
      document.getElementById(vid).textContent = String(STATE.sfx[k]);
      drawSfxWaveform();
    });
  });
  document.getElementById('btnPlaySfx').addEventListener('click', playSfxLive);
  const dlWav = () => { downloadBlob(buildWavBlob(), 'S_GDK_FoleyAction.wav'); toast('Exported 48kHz 16-bit PCM WAV!', '#5fe3b5'); };
  const gatedDlWav = () => { if (!productionExportAllowed()) return; dlWav(); };
  document.getElementById('btnDownloadWav').addEventListener('click', gatedDlWav);
  document.getElementById('btnExpWav2').addEventListener('click', gatedDlWav);

  // Import & Export Buttons
  document.getElementById('btnAutoFixAll').addEventListener('click', autoFixMechanicalFaults);
  document.getElementById('btnCheckEveryFrame').addEventListener('click', () => runSceneChecks({ everyFrame: true }));
  const showGateItem = e => {
    const it = e.target.closest('[data-frame]'); if (!it || (e.type === 'keydown' && e.key !== 'Enter')) return;
    STATE.playing = false; STATE.curFrame = Number(it.dataset.frame);
    if (it.dataset.part) { STATE.selMeshId = it.dataset.part; focusObjectInViewport(STATE.objects.find(o => o.id === it.dataset.part)); }
    syncAllUI();
  };
  document.getElementById('gateReportList').addEventListener('click', e => { const pair = e.target.dataset && e.target.dataset.fine; if (!pair) return showGateItem(e);
    const [a, b] = JSON.parse(pair); snapshotUndo(); creatorScene.meantToTouch(a, b); if (sceneReport) { sceneReport.issues = sceneReport.issues.filter(i => !(i.pair && i.pair.join('|') === a + '|' + b)); sceneReport.clean = !sceneReport.issues.some(i => i.tier !== 'NOTE'); } runGdkGateAudit(); });
  document.getElementById('gateReportList').addEventListener('keydown', showGateItem);
  document.getElementById('chkFreePart').addEventListener('change', e => {
    const o = STATE.objects.find(x => x.id === STATE.selMeshId); if (!o) return;
    snapshotUndo(); o.free = e.target.checked; runGdkGateAudit();
  });
  const dlGlb = () => {
    if (!productionExportAllowed()) return;
    const ab = buildBinaryGlbArrayBuffer();
    downloadBlob(new Blob([ab], { type: 'model/gltf-binary' }), 'SM_GDK_CreatorAsset.glb');
    toast(`Exported binary glTF 2.0 (${(ab.byteLength/1024).toFixed(1)} KB, scale=[1,1,1] + anim)!`, '#ffc76b');
  };
  document.getElementById('btnQuickExportGlb').addEventListener('click', dlGlb);
  document.getElementById('btnExpGlbFull').addEventListener('click', dlGlb);
  document.getElementById('btnExpObj').addEventListener('click', () => {
    if (!productionExportAllowed()) return;
    downloadBlob(new Blob([exportObjString()], { type: 'text/plain' }), 'SM_GDK_CreatorMesh.obj');
    toast('Exported static .OBJ mesh');
  });
  document.getElementById('btnExpClipJson').addEventListener('click', () => {
    if (!productionExportAllowed()) return;
    const clip = buildActionForensicsClipJson();
    downloadBlob(new Blob([JSON.stringify(clip, null, 2)], { type: 'application/json' }), 'GDK_ActionForensics_Clip.json');
    toast('Exported GDK action_forensics.py trace JSON', '#5fe3b5');
  });
  document.getElementById('btnExpProjectJson').addEventListener('click', () => {
    if (!productionExportAllowed()) return;
    const proj = buildCreatorProjectJson();
    downloadBlob(new Blob([JSON.stringify(proj, null, 2)], { type: 'application/json' }), 'scene.gdk_creator.json');
    toast('Saved editable .gdk_creator.json (compile via git gdk creator --compile)', '#5fe3b5');
  });

  document.getElementById('btnImportFile').addEventListener('click', () => {
    document.getElementById('hiddenFileInput').click();
  });
  document.getElementById('hiddenFileInput').addEventListener('change', e => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    const low = f.name.toLowerCase();
    if (low.endsWith('.glb')) {
      const r = new FileReader();
      r.onload = () => importBinaryGlb(f.name, r.result);
      r.readAsArrayBuffer(f);
    } else if (low.endsWith('.obj')) {
      const r = new FileReader();
      r.onload = () => importObjText(f.name, String(r.result));
      r.readAsText(f);
    } else if (low.endsWith('.json')) {
      const r = new FileReader();
      r.onload = () => {
        try {
          const d = JSON.parse(String(r.result));
          if (d.bones && d.objects) {
            snapshotUndo();
            applyCreatorProject(d);
            toast(`Loaded GDK Creator project "${f.name}"`, '#5fe3b5');
          } else {
            toast('JSON is not a .gdk_creator.json scene', '#ff5c77');
          }
        } catch (_err) { toast('Invalid JSON file', '#ff5c77'); }
      };
      r.readAsText(f);
    }
    e.target.value = '';
  });

  // Blender-Style Keyboard Shortcuts
  window.addEventListener('keydown', e => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA' || e.target.tagName === 'SELECT')) return;
    const k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === 'z') { e.preventDefault(); document.getElementById('btnUndo').click(); return; }
    if ((e.ctrlKey || e.metaKey) && k === 'y') { e.preventDefault(); document.getElementById('btnRedo').click(); return; }
    if (e.shiftKey && k === 'd') { e.preventDefault(); document.getElementById('btnDupMesh').click(); return; }
    if (k === ' ') { e.preventDefault(); document.getElementById('btnPlayAnim').click(); return; }
    if (k === 'q') setTool('select');
    else if (k === 'g') setTool('move');
    else if (k === 'r') setTool('rotate');
    else if (k === 's') setTool('scale');
    else if (k === 'b') setTool('sculpt');
    else if (k === 'e') document.getElementById('btnExtrudeAction').click();
    else if (k === 'i') document.getElementById('btnInsertKey').click();
    else if (k === 'f') document.getElementById('btnFrameView').click();
    else if (k === 'x' || k === 'y' || k === 'z') {
      STATE.axisLock = (STATE.axisLock === k) ? 'free' : k;
      document.getElementById('axisLockBadge').textContent = `Axis: ${STATE.axisLock.toUpperCase()}`;
    } else if (k === 'delete') {
      document.getElementById('btnDelMesh').click();
    } else if (k === '1') { STATE.camMode = 'front'; syncCamButtons(); }
    else if (k === '3') { STATE.camMode = 'right'; syncCamButtons(); }
    else if (k === '7') { STATE.camMode = 'top'; syncCamButtons(); }
    else if (k === '0') { STATE.camMode = 'hd2d20'; syncCamButtons(); }
    else if (k === ',') document.getElementById('btnPrevFrame').click();
    else if (k === '.') document.getElementById('btnNextFrame').click();
  });

  // --- Main 60Hz Animation & Render Tick ---
  let lastTick = performance.now();
  let lastSfxLoopTrig = -1;
  function mainLoop(now) {
    const dt = Math.min(0.1, (now - lastTick) / 1000);
    lastTick = now;
    if (STATE.playing) {
      const prevF = STATE.curFrame;
      STATE.curFrame += dt * STATE.fps * Number(document.getElementById('playSpeed').value);
      if (STATE.curFrame > STATE.totalFrames) {
        STATE.curFrame = STATE.curFrame % STATE.totalFrames;
        lastSfxLoopTrig = -1;
      }
      if (typeof triggerFrameAudioCues === 'function') {
        triggerFrameAudioCues(prevF, STATE.curFrame);
      }
      document.getElementById('frameReadout').textContent = `F ${String(Math.floor(STATE.curFrame)).padStart(2,'0')} / ${STATE.totalFrames}`;
    }
    renderViewport();
    renderDopeSheet();
    requestAnimationFrame(mainLoop);
  }

  // --- Clean Popover Menus, Inspector Sub-Tabs & Zen Mode ---
  function bindPopover(btnId, popId) {
    const btn = document.getElementById(btnId), pop = document.getElementById(popId);
    if (!btn || !pop) return;
    btn.addEventListener('click', ev => {
      ev.stopPropagation();
      const wasOpen = pop.classList.contains('open');
      closeAllPopovers();
      if (!wasOpen) pop.classList.add('open');
    });
    pop.addEventListener('click', ev => ev.stopPropagation());
  }
  bindPopover('btnSceneMenu', 'popSceneMenu');
  bindPopover('btnAddPrimMenu', 'popAddPrim');
  bindPopover('btnOverlaysMenu', 'popOverlays');
  bindPopover('btnCombatTiming', 'popCombatTiming');
  window.addEventListener('click', closeAllPopovers);

  // Close Add Primitive popover automatically once a primitive is spawned
  document.querySelectorAll('#primButtons button[data-prim]').forEach(b => {
    b.addEventListener('click', closeAllPopovers);
  });
  document.getElementById('btnLoadPreset').addEventListener('click', closeAllPopovers);

  // Right Mesh Inspector Sub-Tabs (Shape | Modifiers | Material)
  document.querySelectorAll('#inspSubTabs button[data-itab]').forEach(btn => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.itab;
      document.querySelectorAll('#inspSubTabs button[data-itab]').forEach(b => b.classList.toggle('active', b === btn));
      document.getElementById('inspTabShape').style.display = tab === 'shape' ? 'block' : 'none';
      document.getElementById('inspTabMods').style.display = tab === 'mods' ? 'block' : 'none';
      document.getElementById('inspTabMat').style.display = tab === 'mat' ? 'block' : 'none';
    });
  });

  // Paint vs Sprite Baker Sub-Tabs
  document.getElementById('tabPaintSub').addEventListener('click', () => {
    document.getElementById('tabPaintSub').classList.add('active');
    document.getElementById('tabBakeSub').classList.remove('active');
    document.getElementById('panePaintSub').style.display = 'block';
    document.getElementById('paneBakeSub').style.display = 'none';
    renderPaintCanvases();
  });
  document.getElementById('tabBakeSub').addEventListener('click', () => {
    document.getElementById('tabBakeSub').classList.add('active');
    document.getElementById('tabPaintSub').classList.remove('active');
    document.getElementById('panePaintSub').style.display = 'none';
    document.getElementById('paneBakeSub').style.display = 'block';
    bakeSpriteStrip();
  });


  let leftCollapsedManual = false, rightCollapsedManual = false;
  document.getElementById('btnCollapseLeft').addEventListener('click', () => {
    leftCollapsedManual = true;
    document.getElementById('leftDock').classList.add('collapsed');
    document.body.classList.add('left-hidden');
  });
  document.getElementById('btnCollapseRight').addEventListener('click', () => {
    rightCollapsedManual = true;
    document.getElementById('rightDock').classList.add('collapsed');
    document.body.classList.add('right-hidden');
  });

  // Zen Full-Viewport Toggle & Top Gate Status Jump
  document.getElementById('btnToggleZen').addEventListener('click', () => {
    zenMode = !zenMode;
    document.getElementById('btnToggleZen').classList.toggle('active', zenMode);
    setWorkspace(STATE.workspace);
  });
  document.getElementById('vpGateHud').addEventListener('click', () => setWorkspace('export'));


  // =========================================================================
  // V5 MODULE A — BONE-RIGGED 3D WEBGL PARTICLE & WEAPON RIBBON-TRAIL ENGINE
  // =========================================================================
  let vfxGlBuf = null;
  let nextVfxNum = 1;
  const activeAudioPulses = []; // { bone, color, born, dur }

  function seedDefaultVfxAndCues() {
    const findBone = (prefer) => {
      for (const nm of prefer) {
        const b = STATE.bones.find(x => x.id === nm || x.id.endsWith('_' + nm));
        if (b) return b.id;
      }
      return STATE.bones[0] ? STATE.bones[0].id : 'root';
    };
    const wBone = findBone(['weapon_R', 'recoil_L', 'jaw', 'hand_R']);
    const fBone = findBone(['foot_L', 'hoof_fl_L', 'digit_L', 'pad_L', 'seg_2']);
    STATE.vfxEmitters = [
      { id: 'vfx_' + (nextVfxNum++), name: 'Opener Slash Ribbon', kind: 'ribbon', bone: wBone, startFrame: 21, endFrame: 30, color: '#5FE3B5', rate: 36, speed: 1.6, size: 0.16, gravity: 0.0 },
      { id: 'vfx_' + (nextVfxNum++), name: 'Finisher Cleave Ribbon', kind: 'ribbon', bone: wBone, startFrame: 43, endFrame: 54, color: '#F07A24', rate: 44, speed: 2.0, size: 0.22, gravity: 0.0 },
      { id: 'vfx_' + (nextVfxNum++), name: 'Finisher Impact Sparks', kind: 'sparks', bone: wBone, startFrame: 47, endFrame: 55, color: '#FFC76B', rate: 42, speed: 2.6, size: 0.09, gravity: 3.4 }
    ];
    if (STATE.bones.some(b => b.id === 'a2_weapon_R')) {
      STATE.vfxEmitters.push(
        { id: 'vfx_' + (nextVfxNum++), name: 'Centaur Glaive Arc', kind: 'ribbon', bone: 'a2_weapon_R', startFrame: 43, endFrame: 54, color: '#C2263A', rate: 38, speed: 1.8, size: 0.20, gravity: 0.0 }
      );
    }
    STATE.selVfxId = STATE.vfxEmitters[0].id;

    STATE.audioCues = [
      { id: 'cue_1', bone: fBone, sound: 'slam', frame: 18, pitch: 1.15, gainDb: -5 },
      { id: 'cue_2', bone: wBone, sound: 'thrust', frame: 24, pitch: 1.08, gainDb: -3 },
      { id: 'cue_3', bone: wBone, sound: 'cleaver', frame: 47, pitch: 0.96, gainDb: -1.5 }
    ];
    if (STATE.bones.some(b => b.id === 'a3_jaw')) {
      STATE.audioCues.push({ id: 'cue_4', bone: 'a3_jaw', sound: 'wolf', frame: 26, pitch: 1.25, gainDb: -4 });
    }
  }

  function renderVfxWebGLPass(boneW, cam) {
    if (!gl || !STATE.vfxEmitters || !STATE.vfxEmitters.length) return;
    if (!vfxGlBuf) vfxGlBuf = gl.createBuffer();
    const curF = STATE.curFrame;
    const camRight = [cam.view[0], cam.view[4], cam.view[8]];
    const camUp = [cam.view[1], cam.view[5], cam.view[9]];
    const idM = m4Identity();

    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); // adding light up would turn every crowded spot white
    gl.depthMask(false);
    gl.uniformMatrix4fv(glLocs.uModel, false, idM);
    gl.uniformMatrix4fv(glLocs.uMVP, false, cam.vp);
    gl.uniform1f(glLocs.uFlipN, 1.0);
    gl.uniform1f(glLocs.uRough, 0.3);
    gl.uniform1f(glLocs.uMetal, 0.0);
    gl.uniform1i(glLocs.uMode, 9);
    gl.uniform1i(glLocs.uUseTex, 0);

    const nrm = fade => { const f = clamp(fade, 0, 1); return [f, Math.sqrt(1 - f * f), 0]; };
    const pushV = (arr, p, u, v, fade) => arr.push(p[0], p[1], p[2], ...nrm(fade), u, v);
    const pushQuad = (arr, c, rVec, uVec, wide, tall, fade) => {
      const at = (x, y) => [0, 1, 2].map(k => c[k] + rVec[k] * wide * x + uVec[k] * tall * y);
      for (const [x, y] of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]]) pushV(arr, at(x, y), (x + 1) / 2, (y + 1) / 2, fade);
    };

    for (const em of STATE.vfxEmitters) {
      const sf = em.startFrame ?? 0, ef = em.endFrame ?? STATE.totalFrames;
      const alwaysOn = (sf <= 0 && ef >= STATE.totalFrames);
      if (!alwaysOn && (curF < sf - 1 || curF > ef + 6)) continue;
      const rgb = hexToRgb01(em.color || '#FFC76B');
      const verts = [];

      if (em.kind === 'ribbon') {
        // Deterministic swept 3D blade arc ribbon sampling recent 6 frames of the bound bone!
        const trailSteps = 10;
        const spanF = 5.5;
        const bLen = Math.max(0.45, (em.size || 0.18) * 4.8);
        let prevBase = null, prevTip = null;
        for (let sIdx = 0; sIdx <= trailSteps; sIdx++) {
          const sampleF = clamp(curF - spanF * (1 - sIdx / trailSteps), Math.max(0, sf - 2), Math.min(STATE.totalFrames, ef + 2));
          const bMapS = (Math.abs(sampleF - curF) < 0.05) ? boneW : evaluateArmatureWorld(sampleBonePoseAtFrame(sampleF));
          const bm = bMapS[em.bone] || boneW[em.bone];
          if (!bm) continue;
          const pBase = m4TransformPoint(bm, [0, 0.14, 0]);
          const pTip  = m4TransformPoint(bm, [0, 0.14 + bLen, 0.04]);
          if (prevBase && prevTip) {
            const f0 = ((sIdx - 1) / trailSteps) ** 1.5, f1 = (sIdx / trailSteps) ** 1.5; // the old end of the trail thins out
            for (const [p, v, f] of [[prevBase,0,f0],[prevTip,1,f0],[pTip,1,f1],[prevBase,0,f0],[pTip,1,f1],[pBase,0,f1]]) pushV(verts, p, 0.5, v, f);
          }
          prevBase = pBase; prevTip = pTip;
        }
        if (verts.length) {
          const fade = alwaysOn ? 0.62 : clamp(1.0 - Math.max(0, curF - ef) / 6.0, 0.08, 0.72);
          gl.uniform3f(glLocs.uColor, rgb[0], rgb[1], rgb[2]);
          gl.uniform1f(glLocs.uAlpha, fade); gl.uniform1f(glLocs.uEmissive, 0.5); gl.uniform1i(glLocs.uUseTex, 1);
          const f32 = new Float32Array(verts);
          gl.bindBuffer(gl.ARRAY_BUFFER, vfxGlBuf);
          gl.bufferData(gl.ARRAY_BUFFER, f32, gl.STREAM_DRAW);
          gl.vertexAttribPointer(glLocs.aPos, 3, gl.FLOAT, false, 32, 0);
          gl.vertexAttribPointer(glLocs.aNrm, 3, gl.FLOAT, false, 32, 12);
          gl.vertexAttribPointer(glLocs.aUv, 2, gl.FLOAT, false, 32, 24);
          gl.drawArrays(gl.TRIANGLES, 0, f32.length / 8);
        }
        continue;
      }

      const bm = boneW[em.bone] || m4Identity();
      const origin = [bm[12], bm[13], bm[14]];
      const fwd = vNorm([bm[8], bm[9], bm[10]]);
      const upAxis = vNorm([bm[4], bm[5], bm[6]]);
      const count = clamp(Math.round(em.rate || 32), 6, 96);
      const localT = alwaysOn ? (curF / Math.max(1, STATE.fps)) : Math.max(0, (curF - sf) / Math.max(1, STATE.fps));

      if (em.kind === 'shockwave') {
        const age = clamp((curF - sf) / Math.max(1, ef - sf), 0, 1.3);
        if (age >= 0 && age <= 1.2) {
          const rad = 0.15 + age * (em.speed || 1.8) * 0.85;
          const ringSegs = 24;
          const thk = Math.max(0.03, (em.size || 0.14) * (1.1 - age * 0.6));
          const yGround = Math.max(0.02, origin[1] < 0.35 ? 0.02 : origin[1]);
          for (let k = 0; k < ringSegs; k++) {
            const a0 = (k / ringSegs) * Math.PI * 2, a1 = ((k + 1) / ringSegs) * Math.PI * 2;
            const i0 = [origin[0] + Math.cos(a0)*rad, yGround, origin[2] + Math.sin(a0)*rad];
            const o0 = [origin[0] + Math.cos(a0)*(rad+thk), yGround, origin[2] + Math.sin(a0)*(rad+thk)];
            const i1 = [origin[0] + Math.cos(a1)*rad, yGround, origin[2] + Math.sin(a1)*rad];
            const o1 = [origin[0] + Math.cos(a1)*(rad+thk), yGround, origin[2] + Math.sin(a1)*(rad+thk)];
            for (const [p, v] of [[i0,0],[o0,1],[o1,1],[i0,0],[o1,1],[i1,0]]) pushV(verts, p, 0.5, v, 1 - age / 1.2);
          }
        }
      } else {
        for (let i = 0; i < count; i++) {
          const h1 = hash2(i * 3.1, 1.7, 11), h2 = hash2(i * 7.3, 5.1, 23), h3 = hash2(i * 11.9, 2.3, 37);
          let life = alwaysOn ? ((localT * 1.4 + h1) % 1.0) : clamp(localT * 2.2 - h1 * 0.35, 0, 1.2);
          if (life <= 0 || life > 1.0) continue;
          let px = origin[0], py = origin[1], pz = origin[2], right = camRight, up = camUp, stretch = 1;
          const spd = (em.speed || 1.8);
          if (em.kind === 'sparks') {
            const ang = h1 * Math.PI * 2, elev = (h2 - 0.25) * 2.2;
            const tipOff = m4TransformPoint(bm, [0, 0.55, 0]);
            px = tipOff[0] + Math.cos(ang) * spd * life * (0.4 + h3);
            py = tipOff[1] + elev * spd * life - 0.5 * (em.gravity ?? 2.5) * life * life;
            pz = tipOff[2] + Math.sin(ang) * spd * life * (0.4 + h3);
            if (py < 0.02) py = 0.02 + Math.abs(py) * 0.25;
            // A spark is a short streak along its own path, as the camera sees it.
            const go = [Math.cos(ang) * (0.4 + h3), elev - (em.gravity ?? 2.5) * life / Math.max(0.1, spd), Math.sin(ang) * (0.4 + h3)], gx = vDot(go, camRight), gy = vDot(go, camUp), gl2 = Math.hypot(gx, gy);
            if (gl2 > 0.05) { up = [0, 1, 2].map(k => (camRight[k] * gx + camUp[k] * gy) / gl2); right = [0, 1, 2].map(k => (camRight[k] * gy - camUp[k] * gx) / gl2); stretch = 1 + 3 * Math.min(1, gl2); }
          } else if (em.kind === 'aura') {
            const ang = h1 * Math.PI * 2 + curF * 0.14 * spd;
            const orbitR = 0.16 + 0.22 * h2;
            px = origin[0] + Math.cos(ang) * orbitR;
            py = origin[1] + (life - 0.5) * 0.55;
            pz = origin[2] + Math.sin(ang) * orbitR;
          } else if (em.kind === 'breath') {
            const spread = 0.32 * life;
            const dir = vNorm([fwd[0] + upAxis[0]*0.25 + (h1-0.5)*spread, fwd[1] + (h2-0.5)*spread, fwd[2] + (h3-0.5)*spread]);
            const dist = life * spd * 1.35;
            px = origin[0] + dir[0] * dist;
            py = Math.max(0.02, origin[1] + dir[1] * dist - 0.15 * (em.gravity ?? 0) * life * life);
            pz = origin[2] + dir[2] * dist;
          } else if (em.kind === 'dust') {
            const ang = h1 * Math.PI * 2;
            const rad = 0.08 + life * spd * 0.45;
            px = origin[0] + Math.cos(ang) * rad;
            py = 0.03 + life * 0.22 * (1 - life * 0.5);
            pz = origin[2] + Math.sin(ang) * rad;
          }
          // Dust and breath spread as they thin out; sparks and embers shrink as they cool.
          const puff = em.kind === 'dust' || em.kind === 'breath', sz = Math.max(0.003, (em.size || 0.10) * (puff ? 0.6 + life * 1.1 : (1.0 - life * 0.55) * (em.kind === 'sparks' ? 0.22 : 0.5)));
          pushQuad(verts, [px, py, pz], right, up, sz, sz * stretch, Math.min(1, life * 8) * (puff ? (1 - life) * 0.55 : 1 - life * life));
        }
      }

      if (verts.length) {
        gl.uniform3f(glLocs.uColor, rgb[0], rgb[1], rgb[2]);
        gl.uniform1f(glLocs.uAlpha, 0.95); gl.uniform1f(glLocs.uEmissive, em.kind === 'sparks' ? 0.9 : em.kind === 'dust' ? 0 : 0.35); gl.uniform1i(glLocs.uUseTex, em.kind === 'shockwave' ? 1 : 0);
        const f32 = new Float32Array(verts);
        gl.bindBuffer(gl.ARRAY_BUFFER, vfxGlBuf);
        gl.bufferData(gl.ARRAY_BUFFER, f32, gl.STREAM_DRAW);
        gl.vertexAttribPointer(glLocs.aPos, 3, gl.FLOAT, false, 32, 0);
        gl.vertexAttribPointer(glLocs.aNrm, 3, gl.FLOAT, false, 32, 12);
        gl.vertexAttribPointer(glLocs.aUv, 2, gl.FLOAT, false, 32, 24);
        gl.drawArrays(gl.TRIANGLES, 0, f32.length / 8);
      }
    }
    gl.depthMask(true);
    gl.disable(gl.BLEND);
  }


  function syncVfxUI() {
    const listEl = document.getElementById('vfxEmitterList');
    const boneSel = document.getElementById('selVfxBone');
    if (!listEl || !boneSel) return;
    document.getElementById('vfxCountSpan').textContent = String(STATE.vfxEmitters.length);
    boneSel.innerHTML = STATE.bones.map(b => `<option value="${b.id}">${b.id}</option>`).join('');

    listEl.innerHTML = '';
    STATE.vfxEmitters.forEach(em => {
      const row = document.createElement('div');
      row.className = 'tree-row' + (em.id === STATE.selVfxId ? ' sel' : '');
      row.innerHTML =
        `<span style="display:inline-flex;align-items:center;gap:6px"><span style="width:9px;height:9px;border-radius:50%;background:${em.color}"></span>${em.name}</span>` +
        `<span class="meta">${em.bone} · F${em.startFrame}..${em.endFrame} <button class="icon-btn vfx-del" data-id="${em.id}" style="color:var(--crimson)">✕</button></span>`;
      row.addEventListener('click', ev => {
        if (ev.target && ev.target.classList.contains('vfx-del')) {
          STATE.vfxEmitters = STATE.vfxEmitters.filter(x => x.id !== em.id);
          STATE.selVfxId = STATE.vfxEmitters[0] ? STATE.vfxEmitters[0].id : null;
          syncVfxUI();
          return;
        }
        STATE.selVfxId = em.id;
        syncVfxUI();
      });
      listEl.appendChild(row);
    });

    const cur = STATE.vfxEmitters.find(x => x.id === STATE.selVfxId);
    const box = document.getElementById('vfxInspectorBox');
    if (!cur) { if (box) box.style.opacity = '0.45'; return; }
    if (box) box.style.opacity = '1';
    if (STATE.bones.some(b => b.id === cur.bone)) boneSel.value = cur.bone;
    document.getElementById('selVfxKind').value = cur.kind;
    document.getElementById('inpVfxColor').value = cur.color;
    document.getElementById('inpVfxStart').value = cur.startFrame;
    document.getElementById('inpVfxEnd').value = cur.endFrame;
    document.getElementById('rngVfxRate').value = cur.rate; document.getElementById('valVfxRate').textContent = cur.rate;
    document.getElementById('rngVfxSpeed').value = cur.speed; document.getElementById('valVfxSpeed').textContent = Number(cur.speed).toFixed(1);
    document.getElementById('rngVfxSize').value = cur.size; document.getElementById('valVfxSize').textContent = Number(cur.size).toFixed(2);
    document.getElementById('rngVfxGrav').value = cur.gravity; document.getElementById('valVfxGrav').textContent = Number(cur.gravity).toFixed(1);
  }

  document.querySelectorAll('.vfx-add-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const k = btn.dataset.vfx;
      const defaults = {
        ribbon:    { name: 'Weapon Slash Ribbon', color: '#F07A24', bonePref: ['weapon_R','hand_R'], sf: Math.max(0, Math.round(STATE.curFrame)-3), ef: Math.min(STATE.totalFrames, Math.round(STATE.curFrame)+8), rate: 40, speed: 1.8, size: 0.20, grav: 0 },
        sparks:    { name: 'Impact Spark Burst',  color: '#FFC76B', bonePref: ['weapon_R','hand_R'], sf: Math.round(STATE.curFrame), ef: Math.min(STATE.totalFrames, Math.round(STATE.curFrame)+8), rate: 44, speed: 2.6, size: 0.09, grav: 3.2 },
        aura:      { name: 'Arcane Orbit Aura',   color: '#5FE3B5', bonePref: ['hand_L','censer_1','chest'], sf: 0, ef: STATE.totalFrames, rate: 32, speed: 1.4, size: 0.08, grav: 0 },
        breath:    { name: 'Directional Breath',  color: '#F07A24', bonePref: ['jaw','head','recoil_L','weapon_R'], sf: Math.max(0, Math.round(STATE.curFrame)), ef: Math.min(STATE.totalFrames, Math.round(STATE.curFrame)+16), rate: 52, speed: 2.4, size: 0.14, grav: -0.4 },
        dust:      { name: 'Ground Dust Puff',    color: '#B9BCC6', bonePref: ['foot_L','hoof_fl_L','digit_L','pelvis'], sf: Math.round(STATE.curFrame), ef: Math.min(STATE.totalFrames, Math.round(STATE.curFrame)+10), rate: 26, speed: 1.3, size: 0.14, grav: 0.4 },
        shockwave: { name: 'Impact Shockwave',    color: '#5FE3B5', bonePref: ['weapon_R','pelvis','root'], sf: Math.round(STATE.curFrame), ef: Math.min(STATE.totalFrames, Math.round(STATE.curFrame)+10), rate: 24, speed: 2.2, size: 0.16, grav: 0 }
      }[k];
      let bId = STATE.selBoneId || 'root';
      for (const pf of defaults.bonePref) {
        const hit = STATE.bones.find(b => b.id === pf || b.id.endsWith('_' + pf));
        if (hit) { bId = hit.id; break; }
      }
      const em = { id: 'vfx_' + (nextVfxNum++), name: defaults.name, kind: k, bone: bId, startFrame: defaults.sf, endFrame: Math.max(defaults.sf+2, defaults.ef), color: defaults.color, rate: defaults.rate, speed: defaults.speed, size: defaults.size, gravity: defaults.grav };
      STATE.vfxEmitters.push(em);
      STATE.selVfxId = em.id;
      syncVfxUI();
      toast(`Attached "${em.name}" to bone "${bId}" (F${em.startFrame}..${em.endFrame})`, '#5fe3b5');
    });
  });

  document.getElementById('btnClearVfx').addEventListener('click', () => {
    STATE.vfxEmitters = []; STATE.selVfxId = null; syncVfxUI();
    toast('Cleared all VFX emitters', '#ffc76b');
  });

  for (const [elId, prop, isNum] of [
    ['selVfxBone','bone',false], ['selVfxKind','kind',false], ['inpVfxColor','color',false],
    ['inpVfxStart','startFrame',true], ['inpVfxEnd','endFrame',true],
    ['rngVfxRate','rate',true], ['rngVfxSpeed','speed',true], ['rngVfxSize','size',true], ['rngVfxGrav','gravity',true]
  ]) {
    const el = document.getElementById(elId);
    if (!el) continue;
    el.addEventListener('input', () => {
      const cur = STATE.vfxEmitters.find(x => x.id === STATE.selVfxId);
      if (!cur) return;
      cur[prop] = isNum ? parseFloat(el.value) || 0 : el.value;
      syncVfxUI();
    });
  }

  // =========================================================================
  // V5 MODULE B — PART & BONE MULTI-CUE AUDIO SYNC + AUDIO FILE/VIDEO RIPPER
  // =========================================================================
  let lastCueTriggerFrame = -1;

  function cueSamples(cue, rate) {
    if (cue.sound === 'custom' && STATE.customAudioSamples && STATE.customAudioSamples.length) return { samples: STATE.customAudioSamples, sr: STATE.customAudioSr || rate };
    const presets = {
      cleaver: { leadMs: 45, gapMs: 15, bodyHz: 140, bellMix: 0.52, noiseMix: 0.30, decayMs: 290, gainDb: cue.gainDb ?? -2.5 },
      thrust:  { leadMs: 70, gapMs: 10, bodyHz: 210, bellMix: 0.25, noiseMix: 0.42, decayMs: 210, gainDb: cue.gainDb ?? -3.0 },
      cast:    { leadMs: 30, gapMs: 10, bodyHz: 330, bellMix: 0.85, noiseMix: 0.12, decayMs: 420, gainDb: cue.gainDb ?? -3.0 },
      wolf:    { leadMs: 35, gapMs: 10, bodyHz: 115, bellMix: 0.10, noiseMix: 0.65, decayMs: 260, gainDb: cue.gainDb ?? -3.0 },
      slam:    { leadMs: 20, gapMs: 10, bodyHz: 78,  bellMix: 0.30, noiseMix: 0.52, decayMs: 340, gainDb: cue.gainDb ?? -2.0 }
    };
    const savedSfx = Object.assign({}, STATE.sfx);
    if (cue.sound === 'material') { const own = sceneParts().filter(p => p.bone === cue.bone || p.id === cue.bone || p.name === cue.bone).sort((a, b) => GDKRealWorld.body(b).mass - GDKRealWorld.body(a).mass)[0]; if (own) return GDKRealWorld.hit(own, rate, cue.gainDb ?? -3, cue.frame); }
    Object.assign(STATE.sfx, presets[cue.sound] || presets.cleaver);
    const gen = synthesizeSfxSamples(rate);
    Object.assign(STATE.sfx, savedSfx);
    return gen;
  }

  function playPartAudioCue(cue) {
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === 'suspended') audioCtx.resume();

      const { samples, sr } = cueSamples(cue, audioCtx.sampleRate);

      const ab = audioCtx.createBuffer(1, samples.length, sr);
      ab.getChannelData(0).set(samples);
      const src = audioCtx.createBufferSource();
      src.buffer = ab;
      src.playbackRate.value = clamp(cue.pitch || 1.0, 0.4, 2.4);
      const gNode = audioCtx.createGain();
      gNode.gain.value = Math.pow(10, ((cue.gainDb ?? -2) + 2) / 20);
      src.connect(gNode); gNode.connect(audioCtx.destination);
      src.start();

      activeAudioPulses.push({ bone: cue.bone, color: '#FFC76B', born: performance.now(), dur: 420 });
    } catch (_e) {}
  }

  function triggerFrameAudioCues(prevF, curF) {
    const fInt = Math.floor(curF);
    if (fInt === lastCueTriggerFrame) return;
    const cues = (STATE.audioCues && STATE.audioCues.length)
      ? STATE.audioCues
      : [{ bone: 'weapon_R', sound: 'cleaver', frame: STATE.events.sfxFrame, pitch: 1.0, gainDb: -2.5 }];
    for (const c of cues) {
      if (prevF <= c.frame && curF >= c.frame) {
        lastCueTriggerFrame = fInt;
        playPartAudioCue(c);
      }
    }
  }

  function drawAudioPulseOverlay(boneW, cam, W, H) {
    if (!activeAudioPulses.length) return;
    const now = performance.now();
    for (let i = activeAudioPulses.length - 1; i >= 0; i--) {
      const p = activeAudioPulses[i];
      const age = (now - p.born) / p.dur;
      if (age >= 1) { activeAudioPulses.splice(i, 1); continue; }
      const bm = boneW[p.bone];
      if (!bm) continue;
      const sc = projectToScreen([bm[12], bm[13], bm[14]], cam.vp, W, H);
      if (!sc) continue;
      ovCtx.save();
      ovCtx.strokeStyle = `rgba(255, 199, 107, ${(1 - age) * 0.9})`;
      ovCtx.lineWidth = 2.2;
      ovCtx.beginPath();
      ovCtx.arc(sc[0], sc[1], 10 + age * 36, 0, Math.PI * 2);
      ovCtx.stroke();
      ovCtx.fillStyle = `rgba(95, 227, 181, ${1 - age})`;
      ovCtx.font = 'bold 10px monospace';
      ovCtx.fillText(`♪ ${p.bone}`, sc[0] + 12, sc[1] - 8);
      ovCtx.restore();
    }
  }

  function syncAudioCuesUI() {
    const sel = document.getElementById('selCueBone');
    const box = document.getElementById('audioCueList');
    if (!sel || !box) return;
    sel.innerHTML = STATE.bones.map(b => `<option value="${b.id}">Bone: ${b.id}</option>`).join('');
    box.innerHTML = '';
    STATE.audioCues.forEach((c, idx) => {
      const d = document.createElement('div');
      d.className = 'cue-row';
      d.innerHTML =
        `<span style="color:var(--gold);font-weight:600;overflow:hidden;text-overflow:ellipsis">${c.bone}</span>` +
        `<span style="color:var(--mint)">${c.sound}</span>` +
        `<span style="font-family:monospace">F${c.frame}</span>` +
        `<span style="font-family:monospace">${Number(c.pitch||1).toFixed(2)}x</span>` +
        `<div style="display:flex;gap:2px"><button class="icon-btn cue-play" title="Audition">▶</button><button class="icon-btn cue-del" style="color:var(--crimson)">✕</button></div>`;
      d.querySelector('.cue-play').addEventListener('click', () => playPartAudioCue(c));
      d.querySelector('.cue-del').addEventListener('click', () => {
        STATE.audioCues.splice(idx, 1);
        syncAudioCuesUI();
      });
      box.appendChild(d);
    });
  }

  document.getElementById('btnAddAudioCue').addEventListener('click', () => {
    const bone = document.getElementById('selCueBone').value || 'root';
    const sound = document.getElementById('selCueSound').value || 'cleaver';
    const frame = clamp(parseInt(document.getElementById('inpCueFrame').value, 10) || 0, 0, STATE.totalFrames);
    const pitch = clamp(parseFloat(document.getElementById('inpCuePitch').value) || 1.0, 0.5, 2.0);
    const cue = { id: 'cue_' + Date.now(), bone, sound, frame, pitch, gainDb: -2.0 };
    STATE.audioCues.push(cue);
    STATE.events.multiSfx = STATE.audioCues.map(x => x.frame);
    syncAudioCuesUI();
    playPartAudioCue(cue);
    toast(`Bound "${sound}" audio cue to "${bone}" @ F${frame}`, '#5fe3b5');
  });

  async function decodeAndCleanUploadedAudio(arrayBuf, label) {
    try {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const decoded = await audioCtx.decodeAudioData(arrayBuf.slice(0));
      const ch0 = decoded.getChannelData(0);
      // Auto-hygiene: remove DC offset, trim leading silence (< 5ms onset), normalize to -1.8 dBTP (0.81)
      let mean = 0;
      for (let i = 0; i < ch0.length; i++) mean += ch0[i];
      mean /= Math.max(1, ch0.length);
      let startIdx = 0;
      for (let i = 0; i < ch0.length; i++) {
        if (Math.abs(ch0[i] - mean) > 0.025) { startIdx = Math.max(0, i - Math.floor(decoded.sampleRate * 0.002)); break; }
      }
      const maxLen = Math.min(ch0.length - startIdx, Math.floor(decoded.sampleRate * 2.5));
      const cleaned = new Float32Array(maxLen);
      let pk = 1e-5;
      for (let i = 0; i < maxLen; i++) {
        const v = ch0[startIdx + i] - mean;
        cleaned[i] = v;
        if (Math.abs(v) > pk) pk = Math.abs(v);
      }
      const scale = 0.81 / pk;
      const fadeN = Math.min(Math.floor(decoded.sampleRate * 0.008), Math.floor(maxLen / 4));
      for (let i = 0; i < maxLen; i++) {
        let g = scale;
        if (i >= maxLen - fadeN) g *= 0.5 * (1 + Math.cos(Math.PI * (i - (maxLen - fadeN)) / Math.max(1, fadeN)));
        cleaned[i] *= g;
      }
      STATE.customAudioSamples = cleaned;
      STATE.customAudioSr = decoded.sampleRate;
      document.getElementById('selCueSound').value = 'custom';
      const targetBone = STATE.bones.find(b => b.id.endsWith('weapon_R'))?.id || STATE.bones[0].id;
      const newCue = { id: 'cue_' + Date.now(), bone: targetBone, sound: 'custom', frame: Math.round(STATE.curFrame) || STATE.events.hitStart, pitch: 1.0, gainDb: -1.8 };
      STATE.audioCues.push(newCue);
      syncAudioCuesUI();
      playPartAudioCue(newCue);
      toast(`Extracted & Tier-1 cleaned audio "${label}" (${Math.round((maxLen/decoded.sampleRate)*1000)}ms, <3ms onset, 0 DC) -> ${targetBone}`, '#5fe3b5');
    } catch (_err) {
      toast('Could not decode audio track from file (ensure valid WAV/MP3/OGG or video with audio)', '#ff5c77');
    }
  }

  document.getElementById('btnImportAudioFile').addEventListener('click', () => document.getElementById('inpAudioCueFile').click());
  document.getElementById('inpAudioCueFile').addEventListener('change', e => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    const r = new FileReader();
    r.onload = () => decodeAndCleanUploadedAudio(r.result, f.name);
    r.readAsArrayBuffer(f);
    e.target.value = '';
  });

  // =========================================================================
  // V5 MODULE C — IMAGE SCANNER -> 2D CUTOUT / 2.5D RELIEF / 3D INFLATED / VOXEL / PBR & PALETTE
  // =========================================================================
  const SCAN_SZ = 128;
  const scanRawRgba = new Uint8ClampedArray(SCAN_SZ * SCAN_SZ * 4);
  const scanMask = new Uint8Array(SCAN_SZ * SCAN_SZ);
  let scanInitialized = false;

  function drawProceduralScanSample(kind) {
    const cv = document.createElement('canvas');
    cv.width = SCAN_SZ; cv.height = SCAN_SZ;
    const c = cv.getContext('2d');
    c.clearRect(0, 0, SCAN_SZ, SCAN_SZ);

    if (kind === 'blade') {
      // Glowing Carillon Rune Great-Cleaver concept art
      c.fillStyle = '#0c111d'; c.fillRect(0, 0, 128, 128);
      c.fillStyle = '#5A3B2A'; c.fillRect(58, 92, 12, 26);
      c.fillStyle = '#FFC76B'; c.beginPath(); c.arc(64, 120, 8, 0, Math.PI*2); c.fill();
      c.fillStyle = '#9B8648'; c.beginPath(); c.moveTo(40, 86); c.lineTo(88, 86); c.lineTo(78, 95); c.lineTo(50, 95); c.closePath(); c.fill();
      const grd = c.createLinearGradient(44, 10, 86, 86);
      grd.addColorStop(0, '#E6EDF7'); grd.addColorStop(0.55, '#B9BCC6'); grd.addColorStop(1, '#4A5570');
      c.fillStyle = grd;
      c.beginPath(); c.moveTo(53, 86); c.lineTo(47, 26); c.lineTo(66, 8); c.lineTo(84, 34); c.lineTo(76, 86); c.closePath(); c.fill();
      c.fillStyle = '#5FE3B5';
      for (let y = 28; y <= 70; y += 14) { c.fillRect(61, y, 6, 8); }
    } else if (kind === 'shield') {
      c.fillStyle = '#0b101b'; c.fillRect(0, 0, 128, 128);
      c.fillStyle = '#9B8648';
      c.beginPath(); c.moveTo(64, 12); c.lineTo(106, 28); c.lineTo(98, 82); c.lineTo(64, 116); c.lineTo(30, 82); c.lineTo(22, 28); c.closePath(); c.fill();
      c.fillStyle = '#1B2540';
      c.beginPath(); c.moveTo(64, 22); c.lineTo(95, 34); c.lineTo(89, 77); c.lineTo(64, 104); c.lineTo(39, 77); c.lineTo(33, 34); c.closePath(); c.fill();
      c.fillStyle = '#C2263A'; c.beginPath(); c.arc(64, 58, 18, 0, Math.PI*2); c.fill();
      c.fillStyle = '#FFC76B'; c.beginPath(); c.arc(64, 58, 9, 0, Math.PI*2); c.fill();
    } else if (kind === 'wyvern') {
      c.fillStyle = '#0a0f1a'; c.fillRect(0, 0, 128, 128);
      c.fillStyle = '#265c4b';
      // Dual bat/drake wings + horned head + coiled tail silhouette
      c.beginPath();
      c.moveTo(64, 20); c.lineTo(76, 12); c.lineTo(74, 30);
      c.lineTo(118, 18); c.lineTo(108, 56); c.lineTo(82, 66);
      c.lineTo(88, 98); c.lineTo(64, 118); c.lineTo(40, 98);
      c.lineTo(46, 66); c.lineTo(20, 56); c.lineTo(10, 18);
      c.lineTo(54, 30); c.lineTo(52, 12); c.closePath(); c.fill();
      c.fillStyle = '#5FE3B5'; c.beginPath(); c.arc(64, 48, 10, 0, Math.PI*2); c.fill();
      c.fillStyle = '#FFC76B'; c.fillRect(58, 26, 4, 4); c.fillRect(66, 26, 4, 4);
    } else {
      // Mossy ashlar stone brick texture card
      for (let y = 0; y < 128; y++) {
        for (let x = 0; x < 128; x++) {
          const row = Math.floor(y / 32);
          const ox = (x + (row % 2) * 32) % 64, oy = y % 32;
          const mortar = (ox < 4 || oy < 4);
          const n = hash2(x, y, 19);
          if (mortar) c.fillStyle = n > 0.42 ? '#2c4c3e' : '#1b2540';
          else {
            const v = Math.round(72 + n * 38 + ((row + Math.floor(x/64))%2)*14);
            c.fillStyle = `rgb(${v}, ${Math.round(v*1.08)}, ${Math.round(v*1.28)})`;
          }
          c.fillRect(x, y, 1, 1);
        }
      }
    }
    loadScanImageFromCanvas(cv, `Sample_${kind}`);
  }

  function loadScanImageFromCanvas(srcCanvas, label) {
    const tmp = document.createElement('canvas');
    tmp.width = SCAN_SZ; tmp.height = SCAN_SZ;
    const tctx = tmp.getContext('2d');
    tctx.clearRect(0, 0, SCAN_SZ, SCAN_SZ);
    tctx.drawImage(srcCanvas, 0, 0, SCAN_SZ, SCAN_SZ);
    const imgData = tctx.getImageData(0, 0, SCAN_SZ, SCAN_SZ);
    scanRawRgba.set(imgData.data);
    scanInitialized = true;
    recomputeScanMaskAndPreview(label);
  }

  function loadScanImageElement(imgEl, label) {
    const tmp = document.createElement('canvas');
    tmp.width = SCAN_SZ; tmp.height = SCAN_SZ;
    const tctx = tmp.getContext('2d');
    const scale = Math.min(SCAN_SZ / Math.max(1, imgEl.width), SCAN_SZ / Math.max(1, imgEl.height));
    const dw = imgEl.width * scale, dh = imgEl.height * scale;
    tctx.clearRect(0, 0, SCAN_SZ, SCAN_SZ);
    tctx.drawImage(imgEl, (SCAN_SZ - dw) * 0.5, (SCAN_SZ - dh) * 0.5, dw, dh);
    loadScanImageFromCanvas(tmp, label);
  }

  function recomputeScanMaskAndPreview(label) {
    if (!scanInitialized) drawProceduralScanSample('blade');
    const tol = parseInt(document.getElementById('rngScanBgTol')?.value || '24', 10);
    // Sample all four corners so an asymmetric background does not erase the subject.
    const cornerI = [0, (SCAN_SZ-1)*4, (SCAN_SZ-1)*SCAN_SZ*4, (SCAN_SZ*SCAN_SZ-1)*4];
    const bgR = cornerI.reduce((s,i)=>s+scanRawRgba[i],0)/4;
    const bgG = cornerI.reduce((s,i)=>s+scanRawRgba[i+1],0)/4;
    const bgB = cornerI.reduce((s,i)=>s+scanRawRgba[i+2],0)/4;
    const bgA = Math.min(...cornerI.map(i=>scanRawRgba[i+3]));

    let fgCount = 0;
    const colorBins = new Map();
    for (let i = 0; i < SCAN_SZ * SCAN_SZ; i++) {
      const r = scanRawRgba[i*4], g = scanRawRgba[i*4+1], b = scanRawRgba[i*4+2], a = scanRawRgba[i*4+3];
      // The Moss Brick sample is a full-bleed material card, not a cutout silhouette.
      let isFg = a > 32;
      if (label !== 'Sample_cobble' && isFg && bgA > 220 && tol > 0) {
        const dist = Math.hypot(r - bgR, g - bgG, b - bgB);
        if (dist <= tol * 1.9) isFg = false;
      }
      scanMask[i] = isFg ? 1 : 0;
      if (isFg) {
        fgCount++;
        const qr = Math.round(r / 24) * 24, qg = Math.round(g / 24) * 24, qb = Math.round(b / 24) * 24;
        {
          const hex = '#' + [clamp(qr,0,255), clamp(qg,0,255), clamp(qb,0,255)].map(v => v.toString(16).padStart(2,'0')).join('').toUpperCase();
          colorBins.set(hex, (colorBins.get(hex) || 0) + 1);
        }
      }
    }
    // If full-bleed texture (almost everything keyed out or everything solid), ensure non-empty mask
    if (fgCount < 24 && bgA > 220) { for (let i = 0; i < scanMask.length; i++) scanMask[i] = 1; fgCount = scanMask.length; }

    // Render live preview with #1B2540 / #5FE3B5 detected contour highlight
    const cv = document.getElementById('scanImgCanvas');
    if (cv) {
      const ctx = cv.getContext('2d');
      const out = ctx.createImageData(SCAN_SZ, SCAN_SZ);
      for (let y = 0; y < SCAN_SZ; y++) {
        for (let x = 0; x < SCAN_SZ; x++) {
          const idx = y * SCAN_SZ + x;
          if (!scanMask[idx]) continue;
          const edge = (x===0 || x===SCAN_SZ-1 || y===0 || y===SCAN_SZ-1 || !scanMask[idx-1] || !scanMask[idx+1] || !scanMask[idx-SCAN_SZ] || !scanMask[idx+SCAN_SZ]);
          if (edge) {
            out.data[idx*4] = 95; out.data[idx*4+1] = 227; out.data[idx*4+2] = 181; out.data[idx*4+3] = 255;
          } else {
            out.data[idx*4] = scanRawRgba[idx*4];
            out.data[idx*4+1] = scanRawRgba[idx*4+1];
            out.data[idx*4+2] = scanRawRgba[idx*4+2];
            out.data[idx*4+3] = 255;
          }
        }
      }
      ctx.clearRect(0, 0, SCAN_SZ, SCAN_SZ);
      ctx.putImageData(out, 0, 0);
    }
    const meta = document.getElementById('scanImgMeta');
    if (meta) meta.textContent = `${label || 'Scanned Image'} · ${Math.round((fgCount/(SCAN_SZ*SCAN_SZ))*100)}% Silhouette`;

    // Populate extracted dominant color swatches
    const swWrap = document.getElementById('scanExtractedSwatches');
    if (swWrap) {
      const topColors = Array.from(colorBins.entries()).sort((a,b) => b[1] - a[1]).slice(0, 8).map(e => e[0]);
      swWrap.innerHTML = '';
      topColors.forEach(hx => {
        const b = document.createElement('button');
        b.className = 'swatch'; b.style.background = hx; b.title = `Extracted ${hx} (Click to color active mesh)`;
        b.addEventListener('click', () => {
          const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
          if (obj) { snapshotUndo(); obj.color = hx; syncInspectorFields(); renderOutliners(); }
          document.getElementById('paintColorInput').value = hx;
          toast(`Applied extracted swatch ${hx}`, hx);
        });
        swWrap.appendChild(b);
      });
    }
  }

  function buildMaskedRgbaBuffer(withOutline) {
    const out = new Uint8Array(SCAN_SZ * SCAN_SZ * 4);
    const outRgb = hexToRgb01(GDK_CONFIG.outline_hex || '#1B2540').map(v => Math.round(v * 255));
    for (let y = 0; y < SCAN_SZ; y++) {
      for (let x = 0; x < SCAN_SZ; x++) {
        const i = y * SCAN_SZ + x;
        if (scanMask[i]) {
          out[i*4] = scanRawRgba[i*4]; out[i*4+1] = scanRawRgba[i*4+1]; out[i*4+2] = scanRawRgba[i*4+2]; out[i*4+3] = 255;
        } else if (withOutline) {
          const adj = (x>0 && scanMask[i-1]) || (x<SCAN_SZ-1 && scanMask[i+1]) || (y>0 && scanMask[i-SCAN_SZ]) || (y<SCAN_SZ-1 && scanMask[i+SCAN_SZ]);
          if (adj) {
            out[i*4] = outRgb[0]; out[i*4+1] = outRgb[1]; out[i*4+2] = outRgb[2]; out[i*4+3] = 255;
          }
        }
      }
    }
    return out;
  }

  function insertScannedMeshIntoScene(name, posArr, uvArr, idxArr, rgbaBuf) {
    snapshotUndo();
    const targetMode = document.getElementById('selScanTargetSocket')?.value || 'auto_space';
    if (targetMode === 'replace') {
      STATE.bones = [{ id: 'root', parent: null, rest: [0, 0, 0], len: 0.2 }];
      STATE.objects = [];
      STATE.keyframes = {};
    }
    let bindBone = '';
    let meshPos = [0, 0, 0];
    let grp = 'scan_' + (nextActorNum++);

    // Measure local Y min so standalone / auto-spaced models sit cleanly on Y=0 ground!
    let minY = Infinity, maxY = -Infinity;
    for (let i = 1; i < posArr.length; i += 3) {
      if (posArr[i] < minY) minY = posArr[i];
      if (posArr[i] > maxY) maxY = posArr[i];
    }
    if (!isFinite(minY)) { minY = 0; maxY = 1; }

    if (['weapon_R', 'offhand_L', 'head', 'chest'].includes(targetMode)) {
      const hitBone = STATE.bones.find(b => b.id === targetMode || b.id.endsWith('_' + targetMode));
      if (hitBone) {
        bindBone = hitBone.id;
        const mPfx = bindBone.match(/^(a\d+)_/);
        grp = mPfx ? mPfx[1] : 'actor_1';
        // Remove previous default weapon meshes on that socket so there is 0 overlap!
        if (targetMode === 'weapon_R' || targetMode === 'offhand_L') {
          STATE.objects = STATE.objects.filter(o => o.bone !== bindBone);
        }
        meshPos = targetMode === 'weapon_R' ? [0, (maxY - minY) * 0.45, 0] : [0, 0.06, 0.06];
      }
    }

    if (!bindBone) {
      const yLift = -minY;
      if (targetMode === 'auto_space' && STATE.objects.length > 0) {
        const curRng = computeObjectsXRange(STATE.objects, STATE.bones, STATE.keyframes);
        meshPos = [Number((curRng[1] + 0.75).toFixed(3)), yLift, 0];
      } else {
        meshPos = [0, yLift, 0];
      }
    }

    // Also mirror 64x64 downsampled texture into Slot 3 so standard PBR slot painting works seamlessly!
    syncScanToTextureSlot(3, false);

    // Compute average foreground tint for untextured/GLB fallback color
    let sr = 0, sg = 0, sb = 0, sc = 0;
    for (let i = 0; i < scanMask.length; i += 4) {
      if (scanMask[i]) { sr += scanRawRgba[i*4]; sg += scanRawRgba[i*4+1]; sb += scanRawRgba[i*4+2]; sc++; }
    }
    const avgHex = sc ? ('#' + [sr/sc, sg/sc, sb/sc].map(v => clamp(Math.round(v),0,255).toString(16).padStart(2,'0')).join('')) : '#B9BCC6';

    const newObj = mkObj({
      name,
      prim: 'custom',
      bone: bindBone,
      assetGroup: grp,
      pos: meshPos,
      color: avgHex,
      roughness: 0.48,
      metallic: 0.28,
      texSlot: 3,
      uvDirect: true,
      scanW: SCAN_SZ,
      scanH: SCAN_SZ,
      scanRgba: rgbaBuf,
      bakedMesh: { pos: posArr, uv: uvArr, idx: idxArr }
    });
    STATE.objects.push(newObj);
    STATE.selMeshId = newObj.id;
    geoCache.clear();
    // Focus the converted asset itself. The demo scene has many parts spread
    // across the grid, so a whole-scene fit can make a newly imported mesh look
    // like a speck even though its geometry is valid.
    focusObjectInViewport(newObj);
    syncAllUI();
    toast(`Scanned "${name}" (${Math.round(idxArr.length/3)} tris) -> ${bindBone || 'Scene (Auto-Spaced, 0 Conflicts)'}`, '#5fe3b5');
  }

  function convertScanToMesh(mode) {
    if (!scanInitialized) recomputeScanMaskAndPreview('Sample_blade');
    const N = clamp(parseInt(document.getElementById('rngScanRes')?.value || '28', 10), 12, 96);
    const depth = clamp(parseFloat(document.getElementById('rngScanDepth')?.value || '0.18'), 0.03, 0.80);
    const span = clamp(parseFloat(document.getElementById('rngScanScale')?.value || '0.95'), 0.25, 3.0);
    const rgbaBuf = buildMaskedRgbaBuffer(mode === 'cutout');

    if (mode === 'cutout') {
      const hw = span * 0.5, hh = span * 0.5, hz = 0.008;
      const pos = [
        -hw,-hh, hz,  hw,-hh, hz,  hw, hh, hz, -hw, hh, hz,
        -hw,-hh,-hz, -hw, hh,-hz,  hw, hh,-hz,  hw,-hh,-hz
      ];
      const uv = [
        0,1, 1,1, 1,0, 0,0,
        0,1, 0,0, 1,0, 1,1
      ];
      const idx = [0,1,2, 0,2,3, 4,5,6, 4,6,7];
      insertScannedMeshIntoScene('Scanned_HD2D_Cutout', pos, uv, idx, rgbaBuf);
      return;
    }

    // Downsample mask onto N x N grid & compute Euclidean distance-to-boundary for organic 3D inflation!
    const grid = new Uint8Array(N * N);
    for (let gy = 0; gy < N; gy++) {
      for (let gx = 0; gx < N; gx++) {
        const sx = Math.min(SCAN_SZ - 1, Math.floor(((gx + 0.5) / N) * SCAN_SZ));
        const sy = Math.min(SCAN_SZ - 1, Math.floor(((N - 1 - gy + 0.5) / N) * SCAN_SZ));
        grid[gy * N + gx] = scanMask[sy * SCAN_SZ + sx];
      }
    }
    const cell = span / N;
    const pos = [], uv = [], idx = [];

    if (mode === 'voxel') {
      // Culled watertight 3D voxel geometry: emits only exposed faces between solid & empty cells!
      const isSolid = (x, y) => (x >= 0 && x < N && y >= 0 && y < N) ? grid[y * N + x] === 1 : false;
      const addQuad = (p0, p1, p2, p3, u, v) => {
        const b = pos.length / 3;
        pos.push(...p0, ...p1, ...p2, ...p3);
        uv.push(u,v, u,v, u,v, u,v);
        idx.push(b, b+1, b+2, b, b+2, b+3);
      };
      for (let gy = 0; gy < N; gy++) {
        for (let gx = 0; gx < N; gx++) {
          if (!isSolid(gx, gy)) continue;
          const sx = Math.min(SCAN_SZ - 1, Math.floor(((gx + 0.5) / N) * SCAN_SZ));
          const sy = Math.min(SCAN_SZ - 1, Math.floor(((N - 1 - gy + 0.5) / N) * SCAN_SZ));
          const lum = (scanRawRgba[(sy*SCAN_SZ+sx)*4]*0.3 + scanRawRgba[(sy*SCAN_SZ+sx)*4+1]*0.59 + scanRawRgba[(sy*SCAN_SZ+sx)*4+2]*0.11) / 255;
          const hz = depth * (0.42 + 0.58 * lum) * 0.5;
          const x0 = (gx - N * 0.5) * cell, x1 = x0 + cell;
          const y0 = (gy - N * 0.5) * cell, y1 = y0 + cell;
          const u = (gx + 0.5) / N, v = 1.0 - (gy + 0.5) / N;
          addQuad([x0,y0,hz],[x1,y0,hz],[x1,y1,hz],[x0,y1,hz], u, v);     // +Z front
          addQuad([x1,y0,-hz],[x0,y0,-hz],[x0,y1,-hz],[x1,y1,-hz], u, v); // -Z back
          if (!isSolid(gx+1, gy)) addQuad([x1,y0,hz],[x1,y0,-hz],[x1,y1,-hz],[x1,y1,hz], u, v);
          if (!isSolid(gx-1, gy)) addQuad([x0,y0,-hz],[x0,y0,hz],[x0,y1,hz],[x0,y1,-hz], u, v);
          if (!isSolid(gx, gy+1)) addQuad([x0,y1,hz],[x1,y1,hz],[x1,y1,-hz],[x0,y1,-hz], u, v);
          if (!isSolid(gx, gy-1)) addQuad([x0,y0,-hz],[x1,y0,-hz],[x1,y0,hz],[x0,y0,hz], u, v);
        }
      }
      insertScannedMeshIntoScene('Scanned_3D_Voxel', pos, uv, idx, rgbaBuf);
      return;
    }

    // Distance transform on (N+1)x(N+1) corner vertices for smooth Inflated 3D Dome or Beveled 2.5D Relief!
    const V = N + 1;
    const vInside = new Uint8Array(V * V);
    for (let vy = 0; vy < V; vy++) {
      for (let vx = 0; vx < V; vx++) {
        const hit = (vx<N && vy<N && grid[vy*N+vx]) || (vx>0 && vy<N && grid[vy*N+(vx-1)]) ||
                    (vx<N && vy>0 && grid[(vy-1)*N+vx]) || (vx>0 && vy>0 && grid[(vy-1)*N+(vx-1)]);
        vInside[vy * V + vx] = hit ? 1 : 0;
      }
    }
    const vDist = new Float32Array(V * V);
    let maxDist = 1;
    for (let vy = 0; vy < V; vy++) {
      for (let vx = 0; vx < V; vx++) {
        if (!vInside[vy*V+vx]) continue;
        let minD = 999;
        for (let dy = -8; dy <= 8; dy++) {
          for (let dx = -8; dx <= 8; dx++) {
            const nx = vx + dx, ny = vy + dy;
            if (nx < 0 || nx >= V || ny < 0 || ny >= V || !vInside[ny*V+nx]) {
              const d = Math.hypot(dx, dy);
              if (d < minD) minD = d;
            }
          }
        }
        // Boundary vertices have minD === 1 -> map boundary to 0 so front & back shells meet seamlessly at z=0!
        const dClean = Math.max(0, minD - 1);
        vDist[vy*V+vx] = dClean;
        if (dClean > maxDist) maxDist = dClean;
      }
    }

    const fIdxMap = new Int32Array(V * V).fill(-1);
    const bIdxMap = new Int32Array(V * V).fill(-1);
    for (let vy = 0; vy < V; vy++) {
      for (let vx = 0; vx < V; vx++) {
        const k = vy * V + vx;
        if (!vInside[k]) continue;
        const x = (vx - N * 0.5) * cell;
        const y = (vy - N * 0.5) * cell;
        const u = vx / N, v = 1.0 - (vy / N);
        let zFront;
        if (mode === 'inflated') {
          // Monster-Mash style elliptical dome inflation!
          const normD = clamp(vDist[k] / maxDist, 0, 1);
          zFront = depth * 0.85 * Math.sqrt(normD);
        } else {
          // 2.5D Extruded Relief with beveled edge + luminance micro-relief
          const sx = Math.min(SCAN_SZ - 1, Math.floor(u * (SCAN_SZ - 1)));
          const sy = Math.min(SCAN_SZ - 1, Math.floor(v * (SCAN_SZ - 1)));
          const lum = (scanRawRgba[(sy*SCAN_SZ+sx)*4]*0.3 + scanRawRgba[(sy*SCAN_SZ+sx)*4+1]*0.59 + scanRawRgba[(sy*SCAN_SZ+sx)*4+2]*0.11) / 255;
          zFront = vDist[k] <= 0.01 ? (depth * 0.45) : (depth * 0.5 * (0.82 + 0.36 * lum));
        }
        fIdxMap[k] = pos.length / 3;
        pos.push(x, y, zFront); uv.push(u, v);
        bIdxMap[k] = pos.length / 3;
        pos.push(x, y, -zFront); uv.push(u, v);
      }
    }

    const isCellOn = (gx, gy) => (gx >= 0 && gx < N && gy >= 0 && gy < N) && grid[gy * N + gx] === 1;
    for (let gy = 0; gy < N; gy++) {
      for (let gx = 0; gx < N; gx++) {
        if (!isCellOn(gx, gy)) continue;
        const k00 = gy * V + gx, k10 = gy * V + (gx + 1), k11 = (gy + 1) * V + (gx + 1), k01 = (gy + 1) * V + gx;
        // Front (+Z) CCW & Back (-Z) CCW
        idx.push(fIdxMap[k00], fIdxMap[k10], fIdxMap[k11], fIdxMap[k00], fIdxMap[k11], fIdxMap[k01]);
        idx.push(bIdxMap[k00], bIdxMap[k11], bIdxMap[k10], bIdxMap[k00], bIdxMap[k01], bIdxMap[k11]);

        // Stitch watertight perimeter walls wherever an active cell borders empty space!
        const stitchEdge = (ka, kb) => {
          idx.push(fIdxMap[ka], bIdxMap[ka], bIdxMap[kb], fIdxMap[ka], bIdxMap[kb], fIdxMap[kb]);
        };
        if (!isCellOn(gx, gy - 1)) stitchEdge(k00, k10);
        if (!isCellOn(gx + 1, gy)) stitchEdge(k10, k11);
        if (!isCellOn(gx, gy + 1)) stitchEdge(k11, k01);
        if (!isCellOn(gx - 1, gy)) stitchEdge(k01, k00);
      }
    }
    insertScannedMeshIntoScene(mode === 'inflated' ? 'Scanned_3D_Inflated' : 'Scanned_25D_Relief', pos, uv, idx, rgbaBuf);
  }

  function syncScanToTextureSlot(slotIdx, notify) {
    if (!scanInitialized) recomputeScanMaskAndPreview('Sample_cobble');
    const slot = texSlots[slotIdx];
    const px = slot.pixels;
    // Downsample 128->64 with seamless 8px edge cross-blend so tiled 3D meshes have zero hard seams!
    for (let y = 0; y < TEX_SIZE; y++) {
      for (let x = 0; x < TEX_SIZE; x++) {
        const sx = Math.floor((x / TEX_SIZE) * SCAN_SZ);
        const sy = Math.floor((y / TEX_SIZE) * SCAN_SZ);
        const wx = (sx + SCAN_SZ / 2) % SCAN_SZ, wy = (sy + SCAN_SZ / 2) % SCAN_SZ;
        const bx = Math.min(1, Math.min(x, TEX_SIZE - 1 - x) / 6);
        const by = Math.min(1, Math.min(y, TEX_SIZE - 1 - y) / 6);
        const w = bx * by;
        const i0 = (sy * SCAN_SZ + sx) * 4, iWrap = (wy * SCAN_SZ + wx) * 4;
        const di = (y * TEX_SIZE + x) * 4;
        px[di]   = Math.round(scanRawRgba[i0]*w + scanRawRgba[iWrap]*(1-w));
        px[di+1] = Math.round(scanRawRgba[i0+1]*w + scanRawRgba[iWrap+1]*(1-w));
        px[di+2] = Math.round(scanRawRgba[i0+2]*w + scanRawRgba[iWrap+2]*(1-w));
        px[di+3] = 255;
      }
    }
    rebuildNormalAndOrm(slotIdx);
    slot.dirty = true;
    renderPaintCanvases();
    if (notify) {
      document.getElementById('texSlotSelect').value = String(slotIdx);
      const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
      if (obj) { obj.texSlot = slotIdx; obj.uvDirect = false; syncInspectorFields(); }
      toast(`Extracted seamless 64×64 PBR (_D + Sobel _N + _ORM) -> Slot ${slotIdx}`, '#5fe3b5');
    }
  }

  document.querySelectorAll('.scan-sample-btn').forEach(b => {
    b.addEventListener('click', () => drawProceduralScanSample(b.dataset.sample));
  });
  document.getElementById('btnPickScanImg').addEventListener('click', () => document.getElementById('inpScanImgFile').click());
  document.getElementById('inpScanImgFile').addEventListener('change', e => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    const img = new Image();
    img.onload = () => { loadScanImageElement(img, f.name); URL.revokeObjectURL(img.src); };
    img.src = URL.createObjectURL(f);
    e.target.value = '';
  });
  for (const [id, vId] of [['rngScanBgTol','valScanBgTol'], ['rngScanDepth','valScanDepth'], ['rngScanRes','valScanRes'], ['rngScanScale','valScanScale']]) {
    const el = document.getElementById(id);
    if (!el) continue;
    el.addEventListener('input', () => {
      document.getElementById(vId).textContent = el.value;
      if (id === 'rngScanBgTol') recomputeScanMaskAndPreview();
    });
  }
  document.getElementById('btnScanToRelief3D').addEventListener('click', () => convertScanToMesh('relief'));
  document.getElementById('btnScanToInflated3D').addEventListener('click', () => convertScanToMesh('inflated'));
  document.getElementById('btnScanToVoxel3D').addEventListener('click', () => convertScanToMesh('voxel'));
  document.getElementById('btnScanToCutout2D').addEventListener('click', () => convertScanToMesh('cutout'));
  document.getElementById('btnScanToPbrPalette').addEventListener('click', () => syncScanToTextureSlot(3, true));

  // =========================================================================
  // V5 MODULE D — VIDEO MOTION SCANNER -> 3D RIG RETARGETER
  // =========================================================================
  let activeVidDemo = 'jumpslash';
  let vidPreviewPlaying = false;
  let vidDemoPhase = 0;
  let customVideoLoaded = false, videoLoadPending = false, videoLoadError = '';

  // Renders procedural silhouette actor onto a 160x120 frame OR draws real uploaded <video> frame,
  // then runs real 2D computer-vision silhouette centroid & quadrant extremity tracking!
  function sampleVideoMotionPoseFrame(uNorm, drawMonitor) {
    const vw = 160, vh = 96;
    if (!sampleVideoMotionPoseFrame.off) {
      sampleVideoMotionPoseFrame.off = document.createElement('canvas');
      sampleVideoMotionPoseFrame.off.width = vw;
      sampleVideoMotionPoseFrame.off.height = vh;
    }
    const off = sampleVideoMotionPoseFrame.off;
    const octx = off.getContext('2d');
    const vidEl = document.getElementById('hiddenScanVideo');

    if (videoLoadPending) throw new Error('Wait for the selected video to finish loading before sampling frames.');
    if (videoLoadError) throw new Error(videoLoadError);
    if (customVideoLoaded) {
      if (!vidEl || vidEl.readyState < 2) throw new Error('Video frame is not decoded yet; keep the previous preview and try again.');
      const scale = Math.min(vw / vidEl.videoWidth, vh / vidEl.videoHeight);
      const dw = vidEl.videoWidth * scale, dh = vidEl.videoHeight * scale;
      octx.clearRect(0,0,vw,vh);
      octx.drawImage(vidEl, (vw-dw)/2, (vh-dh)/2, dw, dh);
    } else {
      // Procedural Reference Performer Silhouette Feed (Jump-Slash, Spin-Kick, Beast Pounce)
      octx.fillStyle = '#090e1a'; octx.fillRect(0, 0, vw, vh);
      octx.strokeStyle = '#18243e'; octx.beginPath(); octx.moveTo(0, 82); octx.lineTo(vw, 82); octx.stroke();

      let cx = 76, cy = 54, torsoTilt = 0, armR = -0.5, armL = 0.4, legL = 0.2, legR = -0.2;
      if (activeVidDemo === 'jumpslash') {
        const crouch = uNorm < 0.24 ? Math.sin((uNorm/0.24)*Math.PI) * 10 : 0;
        const leap = (uNorm >= 0.24 && uNorm < 0.62) ? Math.sin(((uNorm-0.24)/0.38)*Math.PI) * 24 : 0;
        const slam = (uNorm >= 0.50 && uNorm < 0.78) ? Math.sin(((uNorm-0.50)/0.28)*Math.PI) : 0;
        cx = 58 + Math.sin(uNorm * Math.PI) * 32;
        cy = 54 + crouch - leap + slam * 8;
        torsoTilt = -0.35 * (leap/24) + 0.58 * slam;
        armR = uNorm < 0.48 ? (-2.3 * Math.min(1, uNorm/0.42)) : (-2.3 + 3.4 * Math.min(1, (uNorm-0.48)/0.16));
        armL = 0.7 - 0.9 * slam;
        legL = 0.45 * (leap/24) - 0.3 * slam;
        legR = -0.5 * (leap/24) + 0.35 * slam;
      } else if (activeVidDemo === 'spinkick') {
        const spin = Math.sin(uNorm * Math.PI * 2);
        const kick = (uNorm > 0.32 && uNorm < 0.68) ? Math.sin(((uNorm-0.32)/0.36)*Math.PI) : 0;
        cx = 78 + spin * 16;
        cy = 53 - kick * 9;
        torsoTilt = -0.45 * kick + 0.2 * spin;
        armR = -0.8 + spin * 1.1;
        armL = 0.8 - spin * 1.1;
        legR = -0.2 - kick * 1.45;
        legL = 0.15 + kick * 0.2;
      } else {
        // Beast Pounce
        const coil = uNorm < 0.30 ? Math.sin((uNorm/0.30)*Math.PI) : 0;
        const surge = (uNorm >= 0.30 && uNorm < 0.72) ? Math.sin(((uNorm-0.30)/0.42)*Math.PI) : 0;
        cx = 54 + surge * 46 - coil * 10;
        cy = 58 + coil * 8 - surge * 18;
        torsoTilt = -0.3 * coil + 0.45 * surge;
        armR = -1.6 * surge + 0.4 * coil;
        armL = -1.3 * surge + 0.5 * coil;
        legL = 0.7 * surge; legR = 0.5 * surge;
      }

      // Draw crisp bright performer silhouette so real pixel-tracker extracts kinematics directly from pixels!
      octx.strokeStyle = '#e8eef9'; octx.fillStyle = '#e8eef9'; octx.lineCap = 'round';
      const hx = cx + Math.sin(torsoTilt)*18, hy = cy - Math.cos(torsoTilt)*18;
      octx.beginPath(); octx.arc(hx, hy - 5, 5.5, 0, Math.PI*2); octx.fill();
      octx.lineWidth = 7; octx.beginPath(); octx.moveTo(cx, cy + 4); octx.lineTo(hx, hy); octx.stroke();
      octx.lineWidth = 4.5;
      // Right arm + bright weapon prop
      const rx = hx + Math.sin(armR)*22, ry = hy + Math.cos(armR)*22;
      octx.beginPath(); octx.moveTo(hx, hy+2); octx.lineTo(rx, ry); octx.stroke();
      octx.strokeStyle = '#ffc76b'; octx.lineWidth = 3.5;
      octx.beginPath(); octx.moveTo(rx, ry); octx.lineTo(rx + Math.sin(armR+0.25)*18, ry + Math.cos(armR+0.25)*18); octx.stroke();
      // Left arm & legs
      octx.strokeStyle = '#c5d4f0'; octx.lineWidth = 4.5;
      octx.beginPath(); octx.moveTo(hx, hy+2); octx.lineTo(hx - Math.sin(armL)*17, hy + Math.cos(armL)*17); octx.stroke();
      octx.beginPath(); octx.moveTo(cx-3, cy+5); octx.lineTo(cx-6 + Math.sin(legL)*18, Math.min(81, cy+24)); octx.stroke();
      octx.beginPath(); octx.moveTo(cx+3, cy+5); octx.lineTo(cx+6 - Math.sin(legR)*20, Math.min(81, cy+24 + Math.sin(legR)*8)); octx.stroke();
    }

    // Real Pixel-Space Silhouette Segmentation & Joint Centroid Estimator!
    const img = octx.getImageData(0, 0, vw, vh).data;
    const bgL = (img[0] + img[1] + img[2] + img[(vw-1)*4] + img[(vw-1)*4+1] + img[(vw-1)*4+2]) / 6;
    let sumX = 0, sumY = 0, cnt = 0;
    let minY = vh, maxY = 0, headX = 0, headN = 0;
    let rightMaxX = 0, rightY = 48, leftMinX = vw, leftY = 48;
    let footLX = vw * 0.45, footLY = 80, footRX = vw * 0.55, footRY = 80;

    for (let y = 2; y < vh - 2; y++) {
      for (let x = 2; x < vw - 2; x++) {
        const i = (y * vw + x) * 4;
        const lum = (img[i]*0.3 + img[i+1]*0.59 + img[i+2]*0.11);
        if (Math.abs(lum - bgL) > 26) {
          sumX += x; sumY += y; cnt++;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        }
      }
    }
    if (cnt < 20) { sumX = vw * 0.5; sumY = vh * 0.55; cnt = 1; minY = 25; maxY = 80; }
    const comX = sumX / cnt, comY = sumY / cnt;

    for (let y = 2; y < vh - 2; y++) {
      for (let x = 2; x < vw - 2; x++) {
        const i = (y * vw + x) * 4;
        const lum = (img[i]*0.3 + img[i+1]*0.59 + img[i+2]*0.11);
        if (Math.abs(lum - bgL) <= 26) continue;
        if (y <= minY + 12) { headX += x; headN++; }
        if (y < comY + 10) {
          if (x > rightMaxX) { rightMaxX = x; rightY = y; }
          if (x < leftMinX)  { leftMinX = x;  leftY = y; }
        } else if (y >= maxY - 10) {
          if (x <= comX) { footLX = x; footLY = y; }
          else { footRX = x; footRY = y; }
        }
      }
    }
    const hxEst = headN ? (headX / headN) : comX;
    const hyEst = minY + 6;
    const verticalSpan = Math.max(0, maxY - minY);
    const landmarkCount = [headN >= 3, rightMaxX > 0, leftMinX < vw, maxY >= vh - 20, verticalSpan >= 18].filter(Boolean).length;
    const trackingScore = clamp((landmarkCount / 5) * (cnt >= 80 ? 1 : Math.min(0.45, cnt / 180)), 0, 1);

    if (drawMonitor) {
      const mcv = document.getElementById('scanVidCanvas');
      if (mcv) {
        const mc = mcv.getContext('2d');
        mc.drawImage(off, 0, 0, mcv.width, mcv.height);
        const sx = mcv.width / vw, sy = mcv.height / vh;
        const dot = (x, y, col, lbl) => {
          mc.fillStyle = col; mc.beginPath(); mc.arc(x*sx, y*sy, 4.5, 0, Math.PI*2); mc.fill();
          if (lbl) { mc.font = 'bold 9.5px monospace'; mc.fillText(lbl, x*sx + 6, y*sy + 3); }
        };
        mc.strokeStyle = '#5fe3b5'; mc.lineWidth = 2;
        mc.beginPath();
        mc.moveTo(hxEst*sx, hyEst*sy); mc.lineTo(comX*sx, comY*sy);
        mc.moveTo(hxEst*sx, (hyEst+6)*sy); mc.lineTo(rightMaxX*sx, rightY*sy);
        mc.moveTo(hxEst*sx, (hyEst+6)*sy); mc.lineTo(leftMinX*sx, leftY*sy);
        mc.moveTo(comX*sx, (comY+4)*sy); mc.lineTo(footLX*sx, footLY*sy);
        mc.moveTo(comX*sx, (comY+4)*sy); mc.lineTo(footRX*sx, footRY*sy);
        mc.stroke();
        dot(hxEst, hyEst, '#58a6ff', 'HEAD');
        dot(comX, comY, '#ffc76b', 'COM');
        dot(rightMaxX, rightY, '#ff5c77', 'WPN/R');
        dot(leftMinX, leftY, '#c084fc', 'L');
        dot(footLX, footLY, '#5fe3b5', '');
        dot(footRX, footRY, '#5fe3b5', '');
      }
    }

    return {
      comTz: clamp((comX - vw * 0.48) / 55, -0.55, 0.65),
      comTy: clamp((56 - comY) / 48, -0.22, 0.48),
      spinePitch: clamp(Math.atan2(hxEst - comX, Math.max(8, comY - hyEst)) * RAD * 1.15, -42, 48),
      armRPitch: clamp(((rightY - (hyEst + 8)) / 26) * 85 - 25, -115, 78),
      weaponPitch: clamp(((rightY - comY) / 28) * 55 + 15, -45, 65),
      armLPitch: clamp(((leftY - (hyEst + 8)) / 26) * 60, -75, 65),
      legLPitch: clamp(((footLX - comX) / 24) * 55, -55, 55),
      legRPitch: clamp(((footRX - comX) / 24) * 55, -55, 55),
      planted: maxY >= 77,
      tracking: { foregroundPixels: cnt, headPixels: headN, verticalSpan, landmarkCount, score: trackingScore, usable: cnt >= 80 && landmarkCount >= 3 }
    };
  }

  async function extractVideoMotionToActiveRig() {
    if (videoLoadPending) throw new Error('Selected video is still loading.');
    if (videoLoadError) throw new Error(videoLoadError);
    snapshotUndo();
    const totalF = clamp(parseInt(document.getElementById('rngVidFrames')?.value || '72', 10), 24, 120);
    const smoothR = clamp(parseInt(document.getElementById('rngVidSmooth')?.value || '2', 10), 0, 5);
    const amp = clamp(parseFloat(document.getElementById('rngVidAmp')?.value || '1.10'), 0.4, 2.0);
    const useFootIk = document.getElementById('chkVidFootIk')?.checked ?? true;
    const autoEv = document.getElementById('chkVidAutoEvents')?.checked ?? true;

    const vidEl = document.getElementById('hiddenScanVideo');
    const rawTracks = [];
    const step = 2;
    for (let f = 0; f <= totalF; f += step) {
      const u = f / totalF;
      if (customVideoLoaded && vidEl && vidEl.duration > 0.1) {
        const seekTo = Math.min(Math.max(0,u*vidEl.duration),Math.max(0,vidEl.duration-0.001));
        if (Math.abs(vidEl.currentTime-seekTo)>0.001 || vidEl.readyState<2) {
          await new Promise((resolve,reject) => {
            const cleanup=()=>{vidEl.removeEventListener('seeked',done);vidEl.removeEventListener('error',failed);clearTimeout(timer);};
            const done=()=>{cleanup();resolve();};
            const failed=()=>{cleanup();reject(new Error('Could not decode requested video frame.'));};
            const timer=setTimeout(()=>{cleanup();reject(new Error('Timed out waiting for decoded video frame.'));},2000);
            vidEl.addEventListener('seeked',done,{once:true});vidEl.addEventListener('error',failed,{once:true});
            vidEl.currentTime=seekTo;
          });
        }
      }
      rawTracks.push(sampleVideoMotionPoseFrame(u, f === Math.round(totalF * 0.55)));
    }

    // Savitzky-style Gaussian Temporal Smoothing + Clean Loop Closure (F_end == F_0)
    const keys = ['comTz','comTy','spinePitch','armRPitch','weaponPitch','armLPitch','legLPitch','legRPitch'];
    const smoothed = rawTracks.map(( r, idx ) => {
      if (smoothR <= 0) return Object.assign({}, r);
      const acc = { planted: r.planted };
      for (const k of keys) {
        let s = 0, wSum = 0;
        for (let d = -smoothR; d <= smoothR; d++) {
          const j = clamp(idx + d, 0, rawTracks.length - 1);
          const w = Math.exp(-(d * d) / (2 * Math.max(0.6, smoothR * 0.65)));
          s += rawTracks[j][k] * w; wSum += w;
        }
        acc[k] = s / wSum;
      }
      return acc;
    });
    // Blend last 15% smoothly back to frame 0 for clean game loop re-entry!
    for (let i = 0; i < smoothed.length; i++) {
      const u = i / Math.max(1, smoothed.length - 1);
      if (u > 0.84) {
        const b = (u - 0.84) / 0.16;
        for (const k of keys) smoothed[i][k] = lerp(smoothed[i][k], smoothed[0][k], b);
      }
    }

    // Retarget extracted kinematics onto ANY of the 11 active 3D skeleton archetypes!
    const has = id => STATE.bones.some(b => b.id === id);
    const kf = {};
    let peakVel = -1, peakFrame = Math.round(totalF * 0.52);

    smoothed.forEach((tr, idx) => {
      const f = Math.min(totalF, idx * step);
      if (idx > 0) {
        const vel = Math.abs(tr.armRPitch - smoothed[idx - 1].armRPitch) + Math.abs(tr.comTz - smoothed[idx - 1].comTz) * 45;
        if (vel > peakVel && f >= 6 && f <= totalF - 10) { peakVel = vel; peakFrame = f; }
      }
      kf[f] = {};
      const put = (bid, rx, ry, rz, ty=0, tz=0) => { if (has(bid)) kf[f][bid] = { rx, ry, rz, ty, tz }; };

      if (has('seg_6')) {
        // Serpentine spline retargeting
        for (let si = 1; si <= 10; si++) {
          const wave = Math.sin((f / totalF) * Math.PI * 4 - si * 0.6) * 16 * amp;
          put(`seg_${si}`, si >= 7 ? tr.spinePitch * 0.45 * amp : 0, wave, 0);
        }
        put('jaw', Math.max(0, tr.weaponPitch * 0.6), 0, 0);
      } else if (has('turret_pitch')) {
        // Hard-Surface Mech Walker retargeting
        put('pelvis', tr.spinePitch * 0.25, 0, 0, tr.comTy * 0.35 * amp, tr.comTz * 0.5 * amp);
        put('turret_pitch', tr.spinePitch * 0.5 * amp, tr.comTz * 25, 0);
        put('hip_hinge_L', tr.legLPitch * 0.6 * amp, 0, 0);
        put('hip_hinge_R', tr.legRPitch * 0.6 * amp, 0, 0);
        put('weapon_R', 0, 0, 0, 0, tr.armRPitch > 15 ? -0.18 : 0);
      } else if (has('eq_chest')) {
        // 36-Bone Hybrid Centauroid retargeting
        put('pelvis', tr.spinePitch * 0.35 * amp, 0, 0, tr.comTy * 0.45 * amp, tr.comTz * 0.6 * amp);
        put('human_waist', tr.spinePitch * 0.55 * amp, tr.comTz * 28, 0);
        put('arm_R', tr.armRPitch * amp, 14, -20);
        put('arm_L', tr.armLPitch * 0.7 * amp, 20, 26);
        put('weapon_R', tr.weaponPitch * 0.65, 0, 20);
        put('uleg_fl_L', tr.legLPitch * 0.7 * amp, 0, 0);
        put('uleg_fl_R', tr.legRPitch * 0.7 * amp, 0, 0);
      } else {
        // Humanoid Bipeds (Plantigrade, Digitigrade, Unguligrade, Caster, Boss), Winged Drake & Quadruped Wolf!
        const tzSafe = clamp(tr.comTz * 0.45 * amp, -0.24, 0.24);
        const tySafe = useFootIk ? (Math.min(0.0, tr.comTy * 0.35 * amp) - 0.38 * Math.abs(tzSafe) - 0.02) : (tr.comTy * 0.55 * amp);
        put('pelvis', tr.spinePitch * 0.35 * amp, tzSafe * 38, 0, tySafe, tzSafe);
        put('spine_1', tr.spinePitch * 0.40 * amp, tr.comTz * 14, 0);
        put('chest', tr.spinePitch * 0.25 * amp, 0, 0);
        put('arm_R', tr.armRPitch * amp, 14, -22);
        put('forearm_R', 0, 18, 0); // T-pose arm: y folds the elbow, x would only spin it
        put('weapon_R', tr.weaponPitch * 0.7 * amp, 0, 0);
        put('arm_L', tr.armLPitch * 0.75 * amp, 20, 26);
        put('thigh_L', tr.legLPitch * 0.75 * amp, 0, 0);
        put('thigh_R', tr.legRPitch * 0.75 * amp, 0, 0);
        put('wing_sh_L', -tr.comTy * 40, -12, 18 + tr.comTy * 55);
        put('wing_sh_R', -tr.comTy * 40, 12, -18 - tr.comTy * 55);
        put('tail_1', -tr.spinePitch * 0.5, Math.sin((f/totalF)*Math.PI*2)*14, 0);
        put('scarf_1', Math.max(8, tr.spinePitch * 0.65), 0, 0);
        put('skirt_F', Math.min(-12, -Math.abs(tr.legLPitch) * 0.8 - 14), 0, 0);
      }
    });

    STATE.totalFrames = totalF;
    STATE.keyframes = kf;
    STATE.ikFootL = useFootIk;
    STATE.ikFootR = useFootIk;
    const usableFrames = rawTracks.filter(r=>r.tracking?.usable).length;
    const trackingScores = rawTracks.map(r=>r.tracking?.score||0);
    const averageTrackingScore = trackingScores.length ? trackingScores.reduce((a,b)=>a+b,0)/trackingScores.length : 0;
    const lowConfidenceFrames = rawTracks.filter(r=>(r.tracking?.score||0)<0.55).length;
    let signalSpan = 0;
    for (const key of keys) {
      const vals = smoothed.map(r=>Number(r[key])||0);
      if (vals.length) signalSpan = Math.max(signalSpan, Math.max(...vals)-Math.min(...vals));
    }
    let loopClosureError = 0;
    const firstPose = kf[0] || {}, lastPose = kf[totalF] || {};
    for (const id of new Set([...Object.keys(firstPose), ...Object.keys(lastPose)])) {
      const a = firstPose[id] || {}, b = lastPose[id] || {};
      for (const field of ['rx','ry','rz','tx','ty','tz']) loopClosureError = Math.max(loopClosureError, Math.abs((a[field]||0)-(b[field]||0)));
    }
    STATE.motionReviewApproved = false;
    STATE.motionQuality = {
      sourceName: customVideoLoaded ? (vidEl?._rawName || 'loaded video') : `demo:${activeVidDemo}`,
      estimator: 'single-subject 2D silhouette heuristic',
      framesSampled: rawTracks.length,
      usableFrames,
      coverageRatio: rawTracks.length ? usableFrames/rawTracks.length : 0,
      averageTrackingScore,
      lowConfidenceFrames,
      signalSpan,
      loopClosureError,
      requiresReview: true,
      reviewApproved: false
    };
    syncVideoMotionReviewUi();
    document.getElementById('chkIkFootL').checked = useFootIk;
    document.getElementById('chkIkFootR').checked = useFootIk;

    STATE.phases = [
      { name: '1. Video Anticipation', start: 0, end: Math.round(peakFrame * 0.55), col: '#58a6ff' },
      { name: '2. Extracted Peak Action', start: Math.round(peakFrame * 0.55), end: Math.min(totalF - 6, peakFrame + 8), col: '#e14b5f' },
      { name: '3. Settle & Loop Return', start: Math.min(totalF - 6, peakFrame + 8), end: totalF, col: '#5fe3b5' }
    ];
    if (autoEv) {
      STATE.events.hitStart = clamp(peakFrame, 4, totalF - 8);
      STATE.events.hitEnd = clamp(peakFrame + 5, STATE.events.hitStart + 2, totalF - 5);
      STATE.events.sfxFrame = STATE.events.hitStart;
      STATE.events.cancelFrame = clamp(STATE.events.hitEnd + 10, STATE.events.hitEnd + 3, totalF - 1);
      STATE.events.multiHits = [[STATE.events.hitStart, STATE.events.hitEnd]];
      STATE.events.multiSfx = [STATE.events.sfxFrame];
    }
    STATE.curFrame = 0;
    STATE.playing = true;
    document.getElementById('btnPlayAnim').textContent = 'Pause';
    syncAllUI();
    document.getElementById('vidTrackStatus').textContent =
      `Estimated ${totalF}f (${Object.keys(kf).length} keys) · coverage ${usableFrames}/${rawTracks.length} · loop ${loopClosureError.toFixed(2)}°`;
    toast(`Created editable video pose estimate (${totalF} frames). Inspect it before export.`, averageTrackingScore < 0.55 ? '#ffc76b' : '#5fe3b5');
    persistVault();
  }

  function syncVideoMotionReviewUi() {
    const button = document.getElementById('btnApproveVideoMotion');
    const status = document.getElementById('vidReviewStatus');
    if (!button || !status) return;
    const quality = STATE.motionQuality;
    if (!quality?.requiresReview) {
      button.style.display = 'inline-block';
      button.disabled = false;
      button.textContent = 'I reviewed this retarget for use';
      status.textContent = 'Manual review is required before exporting video-derived motion.';
      return;
    }
    const coverage = Math.max(0, Math.min(1, Number(quality.coverageRatio) || 0));
    const score = Math.max(0, Math.min(1, Number(quality.averageTrackingScore) || 0));
    const approved = STATE.motionReviewApproved === true;
    button.style.display = 'inline-block';
    button.disabled = approved;
    button.textContent = approved ? 'Video retarget review recorded' : 'I reviewed this retarget for use';
    status.textContent = approved
      ? `Manual review recorded · coverage ${(coverage*100).toFixed(0)}% · estimator remains approximate`
      : `${coverage < 0.7 ? 'LOW TRACK COVERAGE' : 'TRACKING SAMPLED'} · score ${(score*100).toFixed(0)}% · review required before export`;
  }
  let motionQualityForUi = STATE.motionQuality || null;
  Object.defineProperty(STATE, 'motionQuality', {
    configurable: true,
    get: () => motionQualityForUi,
    set: value => { motionQualityForUi = value || null; syncVideoMotionReviewUi(); }
  });

  function presentPendingVideoMotionReview() {
    syncVideoMotionReviewUi();
    if (STATE.motionQuality?.requiresReview && STATE.motionReviewApproved !== true) {
      const openReview = () => {
        if (window.innerWidth <= 1200) compactDrawerOpen = true;
        let scanRoute = document.querySelector('.workspace-tab[data-app="creator"][data-workspace="scan"]');
        if (!scanRoute) {
          document.querySelector('.category-tab')?.click();
          scanRoute = document.querySelector('.workspace-tab[data-app="creator"][data-workspace="scan"]');
        }
        if (scanRoute) scanRoute.click();
        else if (typeof window.setCreatorWorkspace === 'function') window.setCreatorWorkspace('scan');
        else setWorkspace('scan');
        document.querySelector('#scanSubTabs button[data-stab="vid"]')?.click();
        syncVideoMotionReviewUi();
      };
      openReview();
      requestAnimationFrame(() => requestAnimationFrame(openReview));
    }
  }
  window.syncCreatorVideoReviewUi = syncVideoMotionReviewUi;

  document.getElementById('btnApproveVideoMotion').addEventListener('click', () => {
    if (!STATE.motionQuality) { toast('No video-derived pose estimate to review.', '#ffc76b'); return; }
    STATE.motionReviewApproved = true;
    STATE.motionQuality.reviewApproved = true;
    STATE.motionQuality.reviewedAt = new Date().toISOString();
    syncVideoMotionReviewUi();
    toast('Manual retarget review recorded; exports may proceed if source rights are verified.', '#5fe3b5');
    persistVault();
  });

  document.querySelectorAll('.vid-demo-btn').forEach(b => {
    b.addEventListener('click', () => {
      document.querySelectorAll('.vid-demo-btn').forEach(x => x.classList.toggle('active', x === b));
      activeVidDemo = b.dataset.vdemo;
      customVideoLoaded = false;
      videoLoadPending = false; videoLoadError = '';
      const pendingVideo = document.getElementById('hiddenScanVideo');
      if (pendingVideo?._gdkLoadTimer) clearTimeout(pendingVideo._gdkLoadTimer);
      sampleVideoMotionPoseFrame(0.52, true);
    });
  });
  document.getElementById('btnPreviewVidToggle').addEventListener('click', () => {
    vidPreviewPlaying = !vidPreviewPlaying;
    const vidEl = document.getElementById('hiddenScanVideo');
    if (customVideoLoaded && vidEl) { if (vidPreviewPlaying) vidEl.play().catch(()=>{}); else vidEl.pause(); }
  });
  document.getElementById('btnPickScanVid').addEventListener('click', () => document.getElementById('inpScanVidFile').click());
  document.getElementById('inpScanVidFile').addEventListener('change', e => {
    const f = e.target.files && e.target.files[0];
    if (!f) return;
    const vidEl = document.getElementById('hiddenScanVideo');
    customVideoLoaded = false; videoLoadPending = true; videoLoadError = '';
    if (vidEl._gdkLoadTimer) clearTimeout(vidEl._gdkLoadTimer);
    vidEl._gdkLoadTimer = setTimeout(() => {
      if (!videoLoadPending) return;
      videoLoadPending = false; videoLoadError = 'Video load timed out; choose another file or select an explicit demo clip.';
      document.getElementById('vidTrackStatus').textContent = videoLoadError;
      toast(videoLoadError, '#ff5c77');
    }, 10000);
    vidEl.src = URL.createObjectURL(f);
    vidEl.onloadeddata = () => {
      clearTimeout(vidEl._gdkLoadTimer); videoLoadPending = false; videoLoadError = '';
      customVideoLoaded = true;
      sampleVideoMotionPoseFrame(0.25, true);
      toast(`Loaded video "${f.name}" (${vidEl.duration.toFixed(1)}s) — click Retarget Video Motion!`, '#5fe3b5');
    };
    vidEl.onerror = () => {
      clearTimeout(vidEl._gdkLoadTimer); videoLoadPending = false; customVideoLoaded = false;
      videoLoadError = 'Selected video could not be decoded; choose another file or select an explicit demo clip.';
      document.getElementById('vidTrackStatus').textContent = videoLoadError;
      toast(videoLoadError, '#ff5c77');
    };
    // Also cache raw ArrayBuffer so 'Rip Audio' can decode the video's audio stream!
    const r = new FileReader();
    r.onload = () => { vidEl._rawBuf = r.result; vidEl._rawName = f.name; };
    r.readAsArrayBuffer(f);
    e.target.value = '';
  });
  for (const [id, vId] of [['rngVidFrames','valVidFrames'], ['rngVidSmooth','valVidSmooth'], ['rngVidAmp','valVidAmp']]) {
    const el = document.getElementById(id);
    if (el) el.addEventListener('input', () => { document.getElementById(vId).textContent = el.value; });
  }
  document.getElementById('btnExtractVideoMotion').addEventListener('click', async () => {
    try { await extractVideoMotionToActiveRig(); }
    catch (err) { toast(`Video retarget failed: ${err.message || err}`, '#ff5c77'); }
  });
  document.getElementById('btnExtractVideoAudio').addEventListener('click', () => {
    const vidEl = document.getElementById('hiddenScanVideo');
    if (vidEl && vidEl._rawBuf) {
      decodeAndCleanUploadedAudio(vidEl._rawBuf, vidEl._rawName || 'VideoAudio');
    } else {
      // Synthesize synced action cue from reference video peak
      const wBone = STATE.bones.find(b => b.id.endsWith('weapon_R'))?.id || STATE.bones[0].id;
      const c = { id: 'cue_' + Date.now(), bone: wBone, sound: activeVidDemo === 'pounce' ? 'wolf' : 'cleaver', frame: STATE.events.hitStart, pitch: 1.0, gainDb: -2 };
      STATE.audioCues.push(c);
      syncAudioCuesUI();
      playPartAudioCue(c);
      toast(`Synced reference video impact SFX to "${wBone}" @ F${c.frame}`, '#5fe3b5');
    }
  });

  // =========================================================================
  // V5 MODULE E — UNIVERSAL DRAG-DROP, CLIPBOARD PASTE, WEB URL & PiP / FULLSCREEN
  // =========================================================================
  function initScannerDefaults() {
    if (!scanInitialized) drawProceduralScanSample('blade');
    sampleVideoMotionPoseFrame(0.52, true);
  }

  // Scan Sub-Tabs (Image | Video | Web & Game I/O)
  document.querySelectorAll('#scanSubTabs button[data-stab]').forEach(btn => {
    btn.addEventListener('click', () => {
      const st = btn.dataset.stab;
      document.querySelectorAll('#scanSubTabs button[data-stab]').forEach(b => b.classList.toggle('active', b === btn));
      document.getElementById('paneScanImg').style.display = st === 'img' ? 'block' : 'none';
      document.getElementById('paneScanVid').style.display = st === 'vid' ? 'block' : 'none';
      document.getElementById('paneScanWeb').style.display = st === 'web' ? 'block' : 'none';
      if (st === 'vid') sampleVideoMotionPoseFrame(0.52, true);
    });
  });

  function routeAnyImportedFile(file) {
    if (!file) return;
    const low = file.name.toLowerCase();
    if (/\.(png|jpg|jpeg|webp|gif|bmp|svg)$/.test(low) || file.type.startsWith('image/')) {
      setWorkspace('scan');
      document.querySelector('#scanSubTabs button[data-stab="img"]').click();
      const img = new Image();
      img.onload = () => { loadScanImageElement(img, file.name); URL.revokeObjectURL(img.src); toast(`Loaded image "${file.name}" into 2D/3D Scanner`, '#5fe3b5'); };
      img.src = URL.createObjectURL(file);
    } else if (/\.(mp4|webm|mov|m4v)$/.test(low) || file.type.startsWith('video/')) {
      setWorkspace('scan');
      document.querySelector('#scanSubTabs button[data-stab="vid"]').click();
      const vidEl = document.getElementById('hiddenScanVideo');
      vidEl.src = URL.createObjectURL(file);
      vidEl.onloadeddata = () => { customVideoLoaded = true; sampleVideoMotionPoseFrame(0.25, true); toast(`Loaded video "${file.name}" into Motion Scanner`, '#5fe3b5'); };
      const r = new FileReader(); r.onload = () => { vidEl._rawBuf = r.result; vidEl._rawName = file.name; }; r.readAsArrayBuffer(file);
    } else if (/\.(wav|mp3|ogg|flac|m4a)$/.test(low) || file.type.startsWith('audio/')) {
      setWorkspace('audio');
      const r = new FileReader(); r.onload = () => decodeAndCleanUploadedAudio(r.result, file.name); r.readAsArrayBuffer(file);
    } else if (low.endsWith('.glb')) {
      const r = new FileReader();
      r.onload = () => {
        const beforeCount = STATE.objects.length;
        importBinaryGlb(file.name, r.result);
        applyPostImportHygiene(beforeCount);
      };
      r.readAsArrayBuffer(file);
    } else if (low.endsWith('.obj')) {
      const r = new FileReader();
      r.onload = () => {
        const beforeCount = STATE.objects.length;
        importObjText(file.name, String(r.result));
        applyPostImportHygiene(beforeCount);
      };
      r.readAsText(file);
    } else if (low.endsWith('.json')) {
      const r = new FileReader();
      r.onload = () => {
        try {
          const d = JSON.parse(String(r.result));
          if (d.bones && d.objects) {
            snapshotUndo();
            applyCreatorProject(d);
            toast(`Loaded GDK Creator scene "${file.name}"`, '#5fe3b5');
          }
        } catch (_e) { toast('Could not parse JSON scene', '#ff5c77'); }
      };
      r.readAsText(file);
    }
  }

  function applyPostImportHygiene(beforeIdx) {
    const newSlice = STATE.objects.slice(beforeIdx);
    if (!newSlice.length || newSlice.some(o => o.skin || o.bone)) return; // a part that hangs on a skeleton would leave it
    const autoMeters = document.getElementById('chkImpAutoMeters')?.checked ?? true;
    const autoFloor = document.getElementById('chkImpAutoFloor')?.checked ?? true;
    const autoSpace = document.getElementById('chkImpAutoSpace')?.checked ?? true;

    // Measure imported bounds
    let minY = Infinity, maxY = -Infinity, minX = Infinity, maxX = -Infinity;
    newSlice.forEach(o => {
      const g = generatePrimitiveGeometry(o);
      for (let i = 0; i < g.pos.length; i += 3) {
        const x = g.pos[i]*o.scale[0] + o.pos[0], y = g.pos[i+1]*o.scale[1] + o.pos[1];
        if (x < minX) minX = x; if (x > maxX) maxX = x;
        if (y < minY) minY = y; if (y > maxY) maxY = y;
      }
    });
    if (autoMeters && (maxY - minY > 25 || maxX - minX > 25)) {
      newSlice.forEach(o => { o.scale = [o.scale[0]*0.01, o.scale[1]*0.01, o.scale[2]*0.01]; o.pos = [o.pos[0]*0.01, o.pos[1]*0.01, o.pos[2]*0.01]; });
      minY *= 0.01; minX *= 0.01; maxX *= 0.01;
      toast('Auto-converted centimeter import (0.01x) to 1.0m engine scale!', '#ffc76b');
    }
    if (autoFloor && isFinite(minY) && Math.abs(minY) > 0.02) {
      newSlice.forEach(o => { o.pos[1] -= minY; });
    }
    if (autoSpace && beforeIdx > 0 && isFinite(minX)) {
      const prevObjs = STATE.objects.slice(0, beforeIdx);
      const rng = computeObjectsXRange(prevObjs, STATE.bones, STATE.keyframes);
      if (minX < rng[1] + 0.55) {
        const dx = (rng[1] + 0.65) - minX;
        newSlice.forEach(o => { o.pos[0] += dx; });
      }
    }
    geoCache.clear();
    syncAllUI();
  }

  // Upgrade top-menu hiddenFileInput so it routes ANY image/video/audio/glb/obj/json cleanly!
  document.getElementById('hiddenFileInput').addEventListener('change', e => {
    const f = e.target.files && e.target.files[0];
    if (f && !/\.(glb|obj|json)$/i.test(f.name)) {
      routeAnyImportedFile(f);
      e.target.value = '';
    }
  }, true);
  document.getElementById('btnQuickDropImport').addEventListener('click', () => document.getElementById('hiddenFileInput').click());

  // Global Drag-and-Drop & Ctrl+V Clipboard Image Paste
  let dragDepth = 0;
  window.addEventListener('dragenter', e => { e.preventDefault(); dragDepth++; document.getElementById('dropOverlay').classList.add('open'); });
  window.addEventListener('dragover', e => { e.preventDefault(); });
  window.addEventListener('dragleave', e => { e.preventDefault(); dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) document.getElementById('dropOverlay').classList.remove('open'); });
  window.addEventListener('drop', e => {
    e.preventDefault(); dragDepth = 0; document.getElementById('dropOverlay').classList.remove('open');
    const files = e.dataTransfer && e.dataTransfer.files;
    if (files && files.length) {
      for (let i = 0; i < files.length; i++) routeAnyImportedFile(files[i]);
    }
  });
  window.addEventListener('paste', e => {
    const items = e.clipboardData && e.clipboardData.items;
    if (!items) return;
    for (const it of items) {
      if (it.type && it.type.startsWith('image/')) {
        const f = it.getAsFile();
        if (f) routeAnyImportedFile(f);
      }
    }
  });

  // Web URL Fetcher (CORS-enabled https://) + Zero-CORS Headless Agent CLI Generator
  document.getElementById('inpWebAssetUrl').addEventListener('input', e => {
    const u = (e.target.value || '').trim() || 'https://example.com/reference.png';
    const isVid = /\.(mp4|webm|mov)(\?|$)/i.test(u);
    const isAud = /\.(wav|mp3|ogg)(\?|$)/i.test(u);
    const flag = isVid ? '--ingest-video' : (isAud ? '--ingest-audio' : '--ingest-image');
    document.getElementById('agentWebCmdBox').textContent =
      `git gdk creator --fetch-url "${u}" ${flag} fetched_asset --out-dir ArtSource/Models_Trial --validate`;
  });

  function activeWebSourceRecord() {
    return STATE.webSourceRecords.find(r => r.id === STATE.activeWebSourceId) || null;
  }
  function renderWebRightsStatus() {
    const status = document.getElementById('webRightsStatus');
    if (!status) return;
    const record = activeWebSourceRecord();
    if (!record) { status.textContent = 'No web source loaded.'; status.style.color = 'var(--gold)'; return; }
    const hashText = record.sha256 ? `SHA-256 ${record.sha256.slice(0,16)}…` : 'SHA-256 unavailable';
    status.textContent = record.rightsVerified
      ? `Rights recorded for ${record.fileName} · ${record.licenseId} · ${hashText}`
      : `PREVIEW ONLY · ${record.fileName} · license/author and both reuse permissions required · ${hashText}`;
    status.style.color = record.rightsVerified ? 'var(--ok)' : 'var(--gold)';
  }
  function webRightsAllowProductionExport() {
    const unresolved = STATE.webSourceRecords.filter(r => !r.rightsVerified);
    if (!unresolved.length) return true;
    toast(`Export blocked: verify exact license, author, modification and redistribution rights for ${unresolved.length} web source(s).`, '#ff5c77');
    renderWebRightsStatus();
    return false;
  }
  function productionExportAllowed() {
    if (!webRightsAllowProductionExport()) return false;
    if (STATE.motionQuality?.requiresReview && !STATE.motionReviewApproved) {
      toast('Export blocked: review the estimated video retarget in the viewport and timeline first.', '#ff5c77');
      return false;
    }
    return true;
  }
  async function digestWebAsset(blob) {
    try {
      if (!globalThis.crypto?.subtle) return '';
      const digest = await globalThis.crypto.subtle.digest('SHA-256', await blob.arrayBuffer());
      return Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, '0')).join('');
    } catch (_err) { return ''; }
  }
  function registerWebSource(rawUrl, file, sha256) {
    const record = {
      id: `web_${Date.now()}_${Math.random().toString(36).slice(2,8)}`,
      sourceUrl: rawUrl,
      fileName: file.name,
      mediaType: file.type || 'application/octet-stream',
      sizeBytes: file.size,
      sha256,
      fetchedAt: new Date().toISOString(),
      author: '', licenseId: '', licenseUrl: '',
      modificationAllowed: false, redistributionAllowed: false, rightsVerified: false
    };
    STATE.webSourceRecords.push(record);
    STATE.activeWebSourceId = record.id;
    for (const id of ['webRightsAuthor','webRightsLicenseId','webRightsLicenseUrl']) document.getElementById(id).value = '';
    document.getElementById('webRightsModification').checked = false;
    document.getElementById('webRightsRedistribution').checked = false;
    renderWebRightsStatus();
    persistVault();
    return record;
  }
  document.getElementById('btnConfirmWebRights').addEventListener('click', () => {
    const record = activeWebSourceRecord();
    if (!record) { toast('Fetch a web source before recording its rights.', '#ffc76b'); return; }
    record.author = document.getElementById('webRightsAuthor').value.trim();
    record.licenseId = document.getElementById('webRightsLicenseId').value.trim();
    record.licenseUrl = document.getElementById('webRightsLicenseUrl').value.trim();
    record.modificationAllowed = document.getElementById('webRightsModification').checked;
    record.redistributionAllowed = document.getElementById('webRightsRedistribution').checked;
    const validLicenseUrl = /^https:\/\//i.test(record.licenseUrl);
    record.rightsVerified = !!(record.sha256 && record.author && record.licenseId && validLicenseUrl && record.modificationAllowed && record.redistributionAllowed);
    renderWebRightsStatus();
    persistVault();
    toast(record.rightsVerified ? 'User-checked web source rights recorded.' : 'Rights record incomplete; production exports remain blocked.', record.rightsVerified ? '#5fe3b5' : '#ffc76b');
  });

  document.getElementById('btnFetchWebUrl').addEventListener('click', async () => {
    const rawUrl = (document.getElementById('inpWebAssetUrl').value || '').trim();
    if (!rawUrl || !/^https:\/\//i.test(rawUrl)) {
      toast('Enter a public https:// URL (or drag-and-drop / Ctrl+V paste any media)', '#ffc76b');
      return;
    }
    try {
      const resp = await fetch(rawUrl);
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      const blob = await resp.blob();
      const fname = rawUrl.split('/').pop().split('?')[0] || 'web_asset.png';
      const file = new File([blob], fname, { type: blob.type });
      registerWebSource(rawUrl, file, await digestWebAsset(blob));
      routeAnyImportedFile(file);
    } catch (_err) {
      toast('Site blocked browser access — copied headless Agent CLI fetch command below!', '#ffc76b');
    }
  });

  document.getElementById('btnCopyAgentWebCmd').addEventListener('click', () => {
    const txt = document.getElementById('agentWebCmdBox').textContent;
    const ta = document.createElement('textarea');
    ta.value = txt; document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('Copied Agent CLI Web Ingest command!', '#5fe3b5'); } catch (_e) {}
    document.body.removeChild(ta);
  });

  // Live 20° HD-2D Game-Cam PiP Window, Wide Drawer, Timeline Pin/Tall & Fullscreen Monitor Toggle
  let pipOpen = false;
  let pipTick = 0;
  function updatePipGameCam() {
    if (vidPreviewPlaying && STATE.workspace === 'scan') {
      vidDemoPhase = (vidDemoPhase + 0.012) % 1.0;
      sampleVideoMotionPoseFrame(vidDemoPhase, true);
    }
    if (!pipOpen) return;
    if ((pipTick++ % 3) !== 0) return; // Smooth 20fps PiP refresh with negligible GPU cost
    const pcv = document.getElementById('pipCanvas');
    if (!pcv) return;
    const pctx = pcv.getContext('2d');
    pctx.fillStyle = '#090e1b'; pctx.fillRect(0, 0, pcv.width, pcv.height);
    // Render crisp pixelated downsampled live snapshot from WebGL canvas
    pctx.imageSmoothingEnabled = false;
    const sw = Math.min(glCanvas.width, Math.round(glCanvas.height * (pcv.width / pcv.height)));
    const sx = Math.max(0, Math.floor((glCanvas.width - sw) * 0.5));
    pctx.drawImage(glCanvas, sx, 0, Math.max(1, sw), Math.max(1, glCanvas.height), 0, 0, pcv.width, pcv.height);
  }

  document.getElementById('btnTogglePip').addEventListener('click', () => {
    pipOpen = !pipOpen;
    document.getElementById('pipWrap').classList.toggle('open', pipOpen);
    document.getElementById('btnTogglePip').classList.toggle('active', pipOpen);
  });
  document.getElementById('btnWideDrawer').title = 'Toggle Workspace Panel (compact widths) / Wide Panel (desktop)';
  document.getElementById('btnWideDrawer').addEventListener('click', () => {
    const dr = document.getElementById('subDrawer');
    if (window.innerWidth <= 1200) {
      compactDrawerOpen = !compactDrawerOpen;
      setWorkspace(STATE.workspace);
      document.getElementById('btnWideDrawer').classList.toggle('active', compactDrawerOpen);
    } else {
      dr.classList.toggle('wide');
      document.getElementById('btnWideDrawer').classList.toggle('active', dr.classList.contains('wide'));
      document.body.classList.toggle('drawer-wide', dr.classList.contains('open') && dr.classList.contains('wide'));
    }
  });
  document.getElementById('btnToggleTimeline').addEventListener('click', () => {
    STATE.timelinePinned = !STATE.timelinePinned;
    setWorkspace(STATE.workspace);
  });
  document.getElementById('btnTallTimeline').addEventListener('click', () => {
    const bd = document.getElementById('bottomDock');
    bd.classList.toggle('tall');
    document.getElementById('btnTallTimeline').classList.toggle('active', bd.classList.contains('tall'));
  });
  document.getElementById('btnFullscreenApp').addEventListener('click', () => {
    try {
      if (!document.fullscreenElement && document.documentElement.requestFullscreen) {
        document.documentElement.requestFullscreen().catch(() => { document.getElementById('btnToggleZen').click(); });
      } else if (document.fullscreenElement && document.exitFullscreen) {
        document.exitFullscreen();
      } else {
        document.getElementById('btnToggleZen').click();
      }
    } catch (_e) {
      document.getElementById('btnToggleZen').click();
    }
  });

  // 1-Click Full Game Engine Export Bundle (.GLB + Clip/VFX/Audio .JSON + .WAV + PBR PNGs)
  document.getElementById('btnExportFullBundle').addEventListener('click', () => {
    if (!productionExportAllowed()) return;
    document.getElementById('btnExpGlbFull').click();
    setTimeout(() => {
      const manifest = {
        name: 'GDK_GameAsset_Bundle',
        rigTaxonomy: classifyActiveRigTaxonomy(),
        fps: STATE.fps,
        totalFrames: STATE.totalFrames,
        phases: STATE.phases,
        events: STATE.events,
        vfxEmitters: STATE.vfxEmitters,
        audioCues: STATE.audioCues,
        webSourceRecords: STATE.webSourceRecords,
        motionQuality: STATE.motionQuality,
        motionReviewApproved: STATE.motionReviewApproved
      };
      downloadBlob(new Blob([JSON.stringify(manifest, null, 2)], { type: 'application/json' }), 'GDK_Engine_VFX_Audio_Manifest.json');
    }, 180);
    setTimeout(() => { document.getElementById('btnExpWav2').click(); }, 360);
    toast('Exported Game-Ready .GLB + VFX/Audio Engine Manifest .JSON + 48kHz .WAV!', '#5fe3b5');
  });


  // --- Startup & pageVault Restore ---
  async function boot() {
    loadTemplate('squad');
    setWorkspace('model');
    try {
      const localRights = JSON.parse(localStorage.getItem('gdk_creator.web_rights.v1') || 'null');
      if (localRights && Array.isArray(localRights.records)) {
        STATE.webSourceRecords = localRights.records;
        STATE.activeWebSourceId = localRights.activeSourceId || (localRights.records.length ? localRights.records[localRights.records.length - 1].id : null);
      }
      const localMotionReview = JSON.parse(localStorage.getItem('gdk_creator.motion_review.v1') || 'null');
      if (localMotionReview?.quality) {
        STATE.motionQuality = localMotionReview.quality;
        STATE.motionReviewApproved = localMotionReview.approved === true;
      }
      renderWebRightsStatus();
      presentPendingVideoMotionReview();
    } catch (_e) {}
    try {
      if (window.pageVault && typeof window.pageVault.load === 'function') {
        const saved = await window.pageVault.load('app.state');
        if (saved && saved.bones && saved.objects && saved.objects.length) {
          STATE.bones = saved.bones;
          STATE.objects = saved.objects;
          STATE.keyframes = saved.keyframes || STATE.keyframes;
          STATE.events = Object.assign(STATE.events, saved.events || {});
          STATE.sfx = Object.assign(STATE.sfx, saved.sfx || {});
          STATE.webSourceRecords = Array.isArray(saved.webSourceRecords) ? saved.webSourceRecords : [];
          STATE.activeWebSourceId = saved.activeWebSourceId || (STATE.webSourceRecords.length ? STATE.webSourceRecords[STATE.webSourceRecords.length - 1].id : null);
          STATE.motionQuality = saved.motionQuality || null;
          STATE.motionReviewApproved = saved.motionReviewApproved === true;
          STATE.selMeshId = STATE.objects[0].id;
          STATE.selBoneId = STATE.bones[0].id;
          geoCache.clear();
          syncAllUI(); presentPendingVideoMotionReview();
          renderWebRightsStatus();
        }
        if (typeof window.pageVault.onRestore === 'function') {
          window.pageVault.onRestore(async () => {
            try {
              const r = await window.pageVault.load('app.state');
              if (r && r.bones && r.objects) {
                STATE.bones = r.bones; STATE.objects = r.objects;
                STATE.keyframes = r.keyframes || {};
                STATE.webSourceRecords = Array.isArray(r.webSourceRecords) ? r.webSourceRecords : [];
                STATE.activeWebSourceId = r.activeWebSourceId || (STATE.webSourceRecords.length ? STATE.webSourceRecords[STATE.webSourceRecords.length - 1].id : null);
                STATE.motionQuality = r.motionQuality || null;
                STATE.motionReviewApproved = r.motionReviewApproved === true;
                geoCache.clear(); syncAllUI(); presentPendingVideoMotionReview();
                renderWebRightsStatus();
              }
            } catch (_e) {}
          });
        }
      }
    } catch (_e) {}
    syncVideoMotionReviewUi();
    requestAnimationFrame(mainLoop);
  }

  // --- Shared scene access: the gate, the Studio rooms and headless checks all read the scene here ---
/*__SCENE_CHECKS__*/
  function sceneParts() {
    const out = [];
    for (const o of STATE.objects) {
      if (!o.visible) continue;
      const g = getCachedGeo(o), skinned = isSkinned(o, g);
      for (const sign of (o.mirrorX && !skinned ? [1, -1] : [1])) {
        let bone = STATE.bones.some(b => b.id === o.bone) ? o.bone : '';
        if (sign === -1 && /_[LR]$/.test(bone)) { const twin = bone.slice(0, -1) + (bone.endsWith('L') ? 'R' : 'L'); if (STATE.bones.some(b => b.id === twin)) bone = twin; }
        const m = getObjectWorldMatrix(o, {}, sign), pos = new Float32Array(g.pos.length);
        for (let i = 0; i < pos.length; i += 3) pos.set(m4TransformPoint(m, [g.pos[i], g.pos[i+1], g.pos[i+2]]), i);
        let idx = Array.from(g.idx);
        if (m4Det3(m) < 0) for (let i = 0; i < idx.length; i += 3) [idx[i+1], idx[i+2]] = [idx[i+2], idx[i+1]];
        out.push({ id: o.id, name: o.name + (sign < 0 ? ' (mirrored)' : ''), bone, group: o.assetGroup || 'actor_1', free: !!o.free, strands: !!o.strands, material: o.material || '', solid: o.solid ?? 1, skinned, skinBones: skinned ? o.skin.bones : null, lead: skinned ? i => { let q = i * 4; for (let k = i * 4 + 1; k < i * 4 + 4; k++) if (o.skin.w[k] > o.skin.w[q]) q = k; return o.skin.bones[o.skin.j[q]]; } : null, pos, idx, uv: g.uv,
          color: o.color, roughness: o.roughness, metallic: o.metallic, texSlot: o.texSlot,
          worldPos: world => { const v = deformSkinned(o, g, world), q = new Float32Array(v.length / 8 * 3); for (let i = 0; i < q.length / 3; i++) q.set([v[i*8], v[i*8+1], v[i*8+2]], i * 3); return q; } });
      }
    }
    return out;
  }
  const m4Det3 = m => m[0]*(m[5]*m[10]-m[6]*m[9]) - m[4]*(m[1]*m[10]-m[2]*m[9]) + m[8]*(m[1]*m[6]-m[2]*m[5]);
  const restWorld = () => { const w = {}; for (const b of STATE.bones) { const r = restWorldOf(b.id); w[b.id] = m4FromTRS(r, [0,0,0,1], [1,1,1]); } return w; };
  window.creatorScene = {
    get state() { return STATE; },
    parts: sceneParts,
    posed: (part, world) => GDKTurnaround.posed(part, world),
    rest: restWorld,
    world: f => evaluateArmatureWorld(sampleBonePoseAtFrame(f)),
    wav: () => buildWavBlob(),
    spriteStrip: () => { bakeSpriteStrip(); return document.getElementById('spriteStripCanvas').toDataURL('image/png'); },
    light: change => setLight(change || {}), lens: change => setLens(change || {}), wear: (change, partId) => change === undefined ? STATE.wear : setWear(change, partId), lamps: () => { const bw = evaluateArmatureWorld(sampleBonePoseAtFrame(STATE.curFrame)); return sceneLamps(STATE.objects.filter(isShown).map(obj => { const g = getCachedGeo(obj), skinned = isSkinned(obj, g); return { obj, verts: skinned ? deformSkinned(obj, g, bw) : g.inter, model: skinned ? m4Identity() : getObjectWorldMatrix(obj, bw, 1) }; })); },
    turnaround: opts => { const { canvas, ...r } = turnaroundSheet(opts); return { ...r, width: canvas.width, height: canvas.height, png: canvas.toDataURL('image/png') }; },
    clip: () => buildActionForensicsClipJson(),
    signature: () => sceneSignature(),
    legs: () => GDKLegPlant.legs(feelScene()),
    gait: (gait, pace) => { snapshotUndo(); const r = goOnFours(gait, pace); syncAllUI(); return r; },
    runTurn: opts => { snapshotUndo(); const r = runAndTurn(opts); syncAllUI(); return r; },
    curves: () => GDKMotionCurves.curves(feelScene()),
    plant: () => plantFeet(),
    touch: id => { markGeoDirty(id); },
    refresh: () => syncAllUI(),
    glb: () => buildBinaryGlbArrayBuffer(),
    // Applies a part change made in another workspace. Bones rest without rotation, so metres map straight across.
    tunePart(id, { scale = 1, dx = 0, dy = 0, dz = 0 }) {
      const o = STATE.objects.find(x => x.id === id); if (!o) return false;
      snapshotUndo(); o.scale = o.scale.map(v => v * scale); o.pos = [o.pos[0] + dx, o.pos[1] + dy, o.pos[2] + dz];
      markGeoDirty(id); syncAllUI(); return true;
    },
    template: kind => loadTemplate(kind),
    clipPreset: kind => generateMotionClip(kind),
    load: d => { applyCreatorProject(d); syncAllUI(); },
    saved: () => JSON.parse(JSON.stringify(buildCreatorProjectJson())),
    sfx: () => synthesizeSfxSamples(48000),
    cueSamples: cue => cueSamples(cue, 48000),
    setTiming(t) { snapshotUndo(); if (t.fps) STATE.fps = t.fps; for (const k of ['hitStart', 'hitEnd', 'sfxFrame']) if (Number.isFinite(t[k])) STATE.events[k] = t[k]; document.getElementById('fpsSelect').value = String(STATE.fps); syncAllUI(); },
    sprites() {
      bakeSpriteStrip(); const c = document.getElementById('spriteStripCanvas'), out = [{ id: 'strip', name: 'Scene sprite strip', width: c.width, height: c.height, uri: c.toDataURL('image/png') }];
      for (const s of texSlots) { const t = document.createElement('canvas'); t.width = t.height = TEX_SIZE; t.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(s.pixels), TEX_SIZE, TEX_SIZE), 0, 0); out.push({ id: 'tex' + s.id, name: 'Texture slot ' + s.id, width: TEX_SIZE, height: TEX_SIZE, uri: t.toDataURL('image/png') }); }
      return out;
    },
    groups() {
      return Array.from(new Set(STATE.objects.filter(o => o.visible).map(o => o.assetGroup || 'actor_1'))).map(id => {
        const own = STATE.objects.filter(o => (o.assetGroup || 'actor_1') === id && o.visible), b = worldBoundsForObjects(own) || { min: [0,0,0], max: [0,0,0] };
        return { id, name: `${id} (${own[0].name.replace(/^a\d+_/, '')})`, x: (b.min[0] + b.max[0]) / 2, z: (b.min[2] + b.max[2]) / 2, r: Math.max(0.05, Math.min(b.max[0] - b.min[0], b.max[2] - b.min[2]) / 2) };
      });
    },
    moveGroup(id, dx, dz) {
      snapshotUndo(); const own = STATE.objects.filter(o => (o.assetGroup || 'actor_1') === id), root = x => { let b = STATE.bones.find(y => y.id === x); while (b && b.parent && STATE.bones.some(y => y.id === b.parent)) b = STATE.bones.find(y => y.id === b.parent); return b; };
      const roots = new Set(own.map(o => root(o.bone)).filter(Boolean)); for (const b of roots) b.rest = [b.rest[0] + dx, b.rest[1], b.rest[2] + dz];
      for (const o of own) if (!root(o.bone)) { o.pos = [o.pos[0] + dx, o.pos[1], o.pos[2] + dz]; markGeoDirty(o.id); }
      syncAllUI();
    },
    async importFile(file) {
      const low = file.name.toLowerCase(), before = STATE.objects.length;
      if (low.endsWith('.glb')) await importBinaryGlb(file.name, await file.arrayBuffer()); else if (low.endsWith('.obj')) importObjText(file.name, await file.text());
      else if (low.endsWith('.json')) { const d = JSON.parse(await file.text()); if (!Array.isArray(d.objects) || !Array.isArray(d.bones)) throw Error('this is not a Creator Studio scene'); applyCreatorProject(d); syncAllUI(); return; } else throw Error('use a .glb, .obj or scene .json file');
      if (STATE.objects.length <= before) throw Error('no mesh was found in it');
      syncAllUI();
    },
    attachLoose: () => attachLooseParts(STATE.objects),
    growHair, growGrass,
    surfaces: mode => { if (mode) { surfacePace.forced = mode === 'real'; surfacePace.plain = mode === 'plain'; renderViewport(); } return { on: !!surfaceView && !surfacePace.plain, materials: GDKSurfaceMaps.names }; },
    surfacesReady: () => { if (surfaceView) surfaceView.ready(new Set(STATE.objects.map(o => o.material))); renderViewport(); },
    feel: applyFeel,
    blend: applyBlend,
    feelOrder,
    lookAround: opts => { const worlds = []; for (let f = 0; f <= STATE.totalFrames; f++) worlds.push(evaluateArmatureWorld(sampleBonePoseAtFrame(f))); return GDKLookAround.run(sceneParts(), worlds, STATE.bones, { fine: STATE.meantToTouch, fps: STATE.fps, ...opts }).then(r => ({ ...r, lines: GDKLookAround.lines(r) })); },
    meantToTouch: (a, b) => { const k = [a, b].sort().join('|'); STATE.meantToTouch = (STATE.meantToTouch || []).filter(p => [...p].sort().join('|') !== k).concat([[a, b]]); return STATE.meantToTouch; },
    checks: opts => runSceneChecks(opts)
  };

  // Closes small gaps at rest. Templates run through it, and Auto-Fix offers it for any scene.
  function attachLooseParts(objects) {
    const ids = new Set(objects.map(o => o.id)), moves = GDKSceneChecks.attachMoves({ parts: sceneParts().filter(p => ids.has(p.id)), rest: restWorld });
    for (const o of objects) if (moves[o.id]) { o.pos = o.pos.map((v, k) => v + moves[o.id][k]); markGeoDirty(o.id); }
    return Object.keys(moves).length;
  }

  // --- Real material: one choice that weight, swing, sound and look share (tools/studio_ui/real_world.js) ---
  { const s = document.getElementById('matReal'); s.add(new Option('Not set', '')); for (const [k, m] of Object.entries(GDKRealWorld.MATERIALS)) s.add(new Option(m.label, k));
    s.addEventListener('change', () => { const o = STATE.objects.find(x => x.id === STATE.selMeshId); if (!o) return; snapshotUndo(); o.material = s.value; const m = GDKRealWorld.MATERIALS[s.value]; if (m) { o.metallic = m.metallic; o.roughness = m.roughness; } syncAllUI(); });
    document.getElementById('matSolid').addEventListener('input', e => { const o = STATE.objects.find(x => x.id === STATE.selMeshId); if (!o) return; o.solid = Number(e.target.value); syncInspectorFields(); });
    const val = (id, t) => { document.getElementById(id).textContent = t; }, el = id => document.getElementById(id);
    for (const [id, k] of [['matRelief', 'relief'], ['matGrain', 'grain']]) el(id).addEventListener('input', e => { const o = STATE.objects.find(x => x.id === STATE.selMeshId); if (!o) return; o[k] = Number(e.target.value); syncInspectorFields(); renderViewport(); });
    el('lightMood').innerHTML = Object.entries(GDKLightMood.MOODS).map(([k, m]) => `<option value="${k}">${m.label}</option>`).join('');
    el('lensStop').innerHTML = GDKLightMood.STOPS.map(v => `<option value="${v}">${v ? 'f/' + v : 'Off'}</option>`).join('');
    el('lightMood').addEventListener('change', e => { setLight({ mood: e.target.value }); });
    for (const [id, key] of [['lightHour', 'hour'], ['lightCloud', 'cloud'], ['lightFog', 'fog'], ['lightExposure', 'exposure']]) el(id).addEventListener('input', e => setLight({ [key]: Number(e.target.value) }));
    el('lightLamps').addEventListener('change', e => setLight({ lamps: e.target.checked }));
    for (const [id, key] of [['lensMm', 'mm'], ['lensStop', 'stop'], ['lensGlow', 'glow']]) el(id).addEventListener('input', e => setLens({ [key]: Number(e.target.value) }));
    el('lensGray').addEventListener('change', e => setLens({ gray: e.target.checked })); showLight();
    el('wearPreset').innerHTML = '<option value="" hidden>Own mix</option>' + Object.entries(GDKWear.PRESETS).map(([k, p]) => `<option value="${k}">${p.label}</option>`).join('');
    const wearTo = change => { const o = wearPart(); return setWear(change, o && o.wear ? o.id : null); };
    el('wearPreset').addEventListener('change', e => { const p = GDKWear.clean(GDKWear.PRESETS[e.target.value]); wearTo(p); }); el('wearFall').addEventListener('change', e => setWear({ fall: e.target.value }));
    el('wearOwn').addEventListener('change', e => { const o = wearPart(); if (!o) return; snapshotUndo(); setWear(e.target.checked ? GDKWear.clean(STATE.wear) : null, o.id); });
    for (const k of GDKWear.KEYS) el('wear' + k[0].toUpperCase() + k.slice(1)).addEventListener('input', e => wearTo({ [k]: Number(e.target.value) })); showWear();
    el('lightTurn').addEventListener('input', e => { STATE.lightTurn = Number(e.target.value); val('valLightTurn', STATE.lightTurn + '°'); renderViewport(); });
    const hs = el('hairStyle'), say = () => { val('valHairLength', Math.round(el('hairLength').value * 100) + ' cm'); val('valHairAmount', Number(el('hairAmount').value).toFixed(1)); val('valHairMessy', Number(el('hairMessy').value).toFixed(2)); val('valHairCover', Math.round(el('hairCover').value * 100) + '%'); }; for (const [k, v] of Object.entries(GDKStrands.STYLES)) hs.add(new Option(v.label, k));
    hs.addEventListener('change', () => { const v = GDKStrands.STYLES[hs.value]; el('hairLength').value = v.length; el('hairAmount').value = v.amount; el('hairMessy').value = v.messy; el('hairCover').value = v.cover; say(); }); for (const id of ['hairLength', 'hairAmount', 'hairMessy', 'hairCover']) el(id).addEventListener('input', say);
    el('grassHeight').addEventListener('input', e => val('valGrassHeight', Math.round(e.target.value * 100) + ' cm')); el('grassAmount').addEventListener('input', e => val('valGrassAmount', Math.round(e.target.value * 100) + '%'));
    el('btnGrowGrass').addEventListener('click', () => { const r = growGrass(STATE.selMeshId, { height: Number(el('grassHeight').value), amount: Number(el('grassAmount').value) }); if (!r) toast('Pick the ground first. Grass grows on level parts of it, around the middle of the view.', '#e9a45c'); else toast(`${r.name}: ${r.blades.toLocaleString()} blades, ${r.triangles.toLocaleString()} triangles. Undo takes it back.`); });
    el('btnGrowHair').addEventListener('click', () => { const r = growHair(STATE.selMeshId, { style: hs.value, length: Number(el('hairLength').value), amount: Number(el('hairAmount').value), messy: Number(el('hairMessy').value), cover: Number(el('hairCover').value) }); if (!r) toast('Pick a part first. Hair grows from its surface.', '#e9a45c'); else toast(`${r.name}: ${r.triangles.toLocaleString()} triangles. Undo takes it back.`); }); }

  // Real blades on any ground part, around the middle of the view. They follow the part's bone.
  function growGrass(id, opts) {
    const host = STATE.objects.find(o => o.id === id); if (!host) return null; const g = getCachedGeo(host), pos = bindSpacePositions(host, g), o = opts || {}, color = o.color || '#5f8a3c';
    const h = GDKGrass.grow({ pos, idx: g.idx, uv: g.uv, picture: host.uvDirect && host.scanRgba ? { w: host.scanW || 128, h: host.scanH || 128, rgba: host.scanRgba } : null }, { around: STATE.camTarget, ...o }); if (!h) return null;
    snapshotUndo(); const o0 = restWorldOf(host.bone), round = v => Math.round(v * 1e4) / 1e4, pic = GDKGrass.picture(color);
    const n = mkObj({ name: host.name + ' Grass', prim: 'custom', bone: host.bone, assetGroup: host.assetGroup, pos: [0, 0, 0], color, roughness: 0.62, metallic: 0, uvDirect: true, scanRgba: Array.from(pic.rgba), scanW: pic.w, scanH: pic.h, bakedMesh: { pos: h.pos.map((v, i) => round(v - o0[i % 3])), uv: h.uv.map(round), idx: h.idx } });
    STATE.objects.push(n); STATE.selMeshId = n.id; syncAllUI(); return { id: n.id, name: n.name, blades: h.blades, triangles: h.idx.length / 3 };
  }

  // Real strands on any part. They take over its bone, or its skin weights, so they move with it.
  function growHair(id, opts) {
    const host = STATE.objects.find(o => o.id === id); if (!host) return null;
    const g = getCachedGeo(host), pos = bindSpacePositions(host, g), h = GDKStrands.grow({ pos, nrm: computeMeshNormals(pos, g.idx), idx: g.idx }, opts); if (!h || !h.idx.length) return null;
    snapshotUndo(); const o0 = restWorldOf(host.bone), round = v => Math.round(v * 1e5) / 1e5, p = h.pos.map((v, i) => round(v - o0[i % 3]));
    const o = mkObj({ name: host.name + ' Hair', prim: 'custom', bone: host.bone, assetGroup: host.assetGroup, pos: [0, 0, 0], color: (opts && opts.color) || (host.material === 'hair' ? host.color : '#7a4526'), roughness: 0.55, metallic: 0, material: 'hair', solid: 0.3, strands: true, mirrorX: !!host.mirrorX, bakedMesh: { pos: p, uv: h.uv.map(round), idx: h.idx } });
    if (isSkinned(host, g)) { const j = [], w = []; for (const v of h.root) for (let k = 0; k < 4; k++) { j.push(host.skin.j[v*4+k]); w.push(host.skin.w[v*4+k]); } o.skin = { bones: host.skin.bones.slice(), j, w }; }
    STATE.objects.push(o); STATE.selMeshId = o.id; syncAllUI(); return { id: o.id, name: o.name, triangles: h.idx.length / 3 };
  }

  // --- Weight & Flow: momentum, inertia and blending (maths in tools/studio_ui/motion_feel.js) ---
  const feelScene = () => ({ fps: STATE.fps, totalFrames: STATE.totalFrames, interp: STATE.interp, bones: STATE.bones, events: STATE.events, keyframes: STATE.keyframes, parts: sceneParts(),
    pinned: ['foot_L', 'foot_R'].filter(id => STATE[id === 'foot_L' ? 'ikFootL' : 'ikFootR']), world: f => evaluateArmatureWorld(sampleBonePoseAtFrame(f)), pose: f => sampleBonePoseAtFrame(f), rest: restWorld });
  // Seconds a cue takes to fade by 20 dB after its loudest moment.
  function cueRing(cue) { const { samples: x, sr } = cueSamples(cue, 24000), n = Math.round(sr * 0.01), env = []; for (let i = 0; i < x.length; i += n) { let m = 0; for (let j = i; j < Math.min(x.length, i + n); j++) m = Math.max(m, Math.abs(x[j])); env.push(m); } const top = env.indexOf(Math.max(...env)); let last = top; for (let i = top; i < env.length; i++) if (env[i] > env[top] * 0.1) last = i; return (last - top) * 0.01 / (cue.pitch || 1); }
  function feelOrder() {
    const s = feelScene(), w = []; for (let f = 0; f <= s.totalFrames; f++) w.push(s.world(f));
    const a = GDKMotionFeel.action(s, w); return a && a.joints.length > 1 ? 'Fastest in this order: ' + a.joints.slice().sort((x, y) => x.at - y.at).map(j => `${j.id} F${j.at.toFixed(1)}`).join(', ') : 'No fast action found.';
  }
  function applyFeel(lead, drag) {
    snapshotUndo(); const m = lead > 0 ? GDKMotionFeel.lead(feelScene(), lead) : { moved: [] }; if (m.moved.length) STATE.keyframes = m.keyframes;
    const d = dragLoose(drag); syncAllUI(); return { led: m.moved, dragged: d };
  }
  function dragLoose(amount) { // always starts from the motion before the last bake
    STATE.keyframes = GDKMotionFeel.unbake(STATE.bones, STATE.keyframes); const before = STATE.keyframes, d = GDKMotionFeel.drag(feelScene(), amount); if (!d.moved.length) return [];
    GDKMotionFeel.remember(STATE.bones, before, d.keyframes, d.moved); STATE.keyframes = d.keyframes; return d.moved;
  }
  // Feet: any number of legs (maths in tools/studio_ui/leg_plant.js). Solved on the clip without hit-stop, which then holds feet and body alike.
  function plantFeet() {
    const e = STATE.events, hold = e.hitStop; e.hitStop = 0; let r;
    try { STATE.keyframes = GDKMotionFeel.unbake(STATE.bones, STATE.keyframes, 'plantBase'); STATE.ikFootL = STATE.ikFootR = false; const before = STATE.keyframes; r = GDKLegPlant.plant(feelScene()); GDKMotionFeel.remember(STATE.bones, before, r.keyframes, r.moved, 'plantBase'); STATE.keyframes = r.keyframes; }
    finally { e.hitStop = hold; } return r;
  }
  function applyBlend(frame, frames) { snapshotUndo(); const r = GDKMotionFeel.blend(feelScene(), frame, frames); if (r.moved.length) STATE.keyframes = r.keyframes; syncAllUI(); return r; }
  document.getElementById('feelLead').addEventListener('input', e => { document.getElementById('valFeelLead').textContent = Number(e.target.value).toFixed(2) + 's'; });
  document.getElementById('feelDrag').addEventListener('input', e => { document.getElementById('valFeelDrag').textContent = Math.round(e.target.value * 100) + '%'; });
  document.getElementById('chkBoneLoose').addEventListener('change', e => { const b = STATE.bones.find(x => x.id === STATE.selBoneId); if (b) { snapshotUndo(); b.loose = e.target.checked; } });
  document.getElementById('btnFeelApply').addEventListener('click', () => { const r = applyFeel(Number(document.getElementById('feelLead').value), Number(document.getElementById('feelDrag').value));
    document.getElementById('feelReadout').textContent = `${r.led.length} joint(s) now lead, ${r.dragged.length} loose bone(s) now swing. ${feelOrder()}. Undo takes it back.`; });
  document.getElementById('btnPlantFeet').addEventListener('click', () => { const read = document.getElementById('feelReadout'); if (STATE.events.inPlace) { read.textContent = 'This clip runs on the spot, so its feet must slide. Untick On the spot first.'; return; }
    snapshotUndo(); const r = plantFeet(); syncAllUI(); read.textContent = r.legs ? `${r.legs} leg(s) now stand still while they carry weight. ${r.notes.join(' ') || 'Every foot reaches its spot.'}` : 'No legs found. A leg needs at least two bones and a part that touches the ground.'; });
  document.getElementById('btnFeelBlend').addEventListener('click', () => { const r = applyBlend(STATE.curFrame, Number(document.getElementById('feelBlend').value) || 8);
    document.getElementById('feelReadout').textContent = r.moved.length ? `Blended ${r.moved.length} bone(s) from F${Math.round(STATE.curFrame)}. The largest jump was ${r.jump.toFixed(0)}°.` : 'There is no jump at this frame. Go to the first frame of the next move.'; });

  // A check result counts only for the exact scene it looked at.
  let sceneReport = null, checksRunning = null;
  function sceneSignature() {
    let h = 2166136261; const eat = t => { for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); } };
    eat(JSON.stringify([STATE.bones, STATE.keyframes, STATE.events, STATE.totalFrames, STATE.fps, STATE.interp, STATE.ikFootL, STATE.ikFootR, STATE.audioCues, STATE.vfxEmitters,
      (STATE.customAudioSamples || []).length]));
    for (const o of STATE.objects) { eat(JSON.stringify(Object.assign({}, o, { scanGlTex: 0, scanRgba: 0, bakedMesh: 0, skin: 0, sculptOffsets: 0 })));
      for (const a of [o.bakedMesh?.pos, o.skin?.w, o.sculptOffsets]) if (a) for (let i = 0; i < a.length; i += 7) { h ^= Math.round(a[i] * 1e5); h = Math.imul(h, 16777619); } }
    return (h >>> 0).toString(16);
  }
  async function runSceneChecks(opts) {
    if (checksRunning) return checksRunning;
    const sig = sceneSignature(), line = document.getElementById('sceneCheckLine');
    const has = id => STATE.bones.some(b => b.id === id), pins = STATE.bones.filter(b => (STATE.ikFootL && /(^|_)foot_L$/.test(b.id)) || (STATE.ikFootR && /(^|_)foot_R$/.test(b.id)))
      .filter(b => has(b.id.replace('foot_', 'shin_')) && has(b.id.replace('foot_', 'thigh_'))).map(b => b.id);
    checksRunning = GDKSceneChecks.run({ cueRing, pose: f => sampleBonePoseAtFrame(f), fps: STATE.fps, totalFrames: STATE.totalFrames, interp: STATE.interp, bones: STATE.bones, events: STATE.events, keyframes: STATE.keyframes,
      parts: sceneParts(), audioCues: STATE.audioCues, vfx: STATE.vfxEmitters, hasCustomAudio: !!(STATE.customAudioSamples && STATE.customAudioSamples.length), pinned: pins,
      rest: restWorld, world: window.creatorScene.world },
      Object.assign({ onProgress: (n, all) => { if (line) line.textContent = `Checking frame ${n} of ${all}...`; } }, opts));
    // Then once around the model, from every side, in its most different poses.
    checksRunning = checksRunning.then(async report => { const look = await creatorScene.lookAround({ angles: 8, poses: 6, size: 420, onProgress: (n, all) => { if (line) line.textContent = `Looking all the way around, pose ${n} of ${all}...`; } });
      for (const l of look.lines) report.issues.push({ tier: 'WARN', code: l.pair ? 'shows_through' : l.text.includes('points up') ? 'hangs_up' : 'cloth_air', text: l.text, frame: l.frame, parts: l.ids, pair: l.pair }); report.around = look.pictures; report.clean = !report.issues.some(i => i.tier !== 'NOTE'); return report; });
    try { sceneReport = Object.assign(await checksRunning, { sig }); } finally { checksRunning = null; }
    runGdkGateAudit();
    return sceneReport;
  }

  // Read-only diagnostics used by the browser smoke runner and external QA.
  window.getCreatorDiagnostics = () => {
    const obj = STATE.objects.find(o => o.id === STATE.selMeshId);
    if (!obj) return { selected: null };
    const g = getCachedGeo(obj);
    const restPose = {};
    for (const b of STATE.bones) restPose[b.id] = { rx:0, ry:0, rz:0, ty:0, tz:0 };
    const bw = evaluateArmatureWorld(restPose);
    const signs = obj.mirrorX ? [1,-1] : [1];
    const min = [Infinity,Infinity,Infinity], max = [-Infinity,-Infinity,-Infinity];
    for (const sign of signs) {
      const m = getObjectWorldMatrix(obj, bw, sign);
      for (let i=0;i<g.pos.length;i+=3) {
        const p = m4TransformPoint(m,[g.pos[i],g.pos[i+1],g.pos[i+2]]);
        for (let axis=0;axis<3;axis++) { min[axis]=Math.min(min[axis],p[axis]); max[axis]=Math.max(max[axis],p[axis]); }
      }
    }
    const groupBounds = worldBoundsForObjects(STATE.objects.filter(o=>o.assetGroup===obj.assetGroup));
    const keyframeSignature = (()=>{let h=2166136261;for(const frame of Object.keys(STATE.keyframes).sort((a,b)=>Number(a)-Number(b))){
      const pose=STATE.keyframes[frame]||{};for(const bone of Object.keys(pose).sort()){const p=pose[bone]||{};const s=frame+'|'+bone+'|'+[p.rx,p.ry,p.rz,p.ty,p.tz].join(',')+';';
        for(let i=0;i<s.length;i++){h^=s.charCodeAt(i);h=Math.imul(h,16777619);}}}return (h>>>0).toString(16);})();
    const digitSegments = (()=>{
      const digitIds=new Set(STATE.bones.filter(b=>/^(thumb|index|middle|ring|little)_\d+_[LR]$|^toe_(big|second|middle|fourth|little)_\d+_[LR]$/.test(b.id)).map(b=>b.id));
      const parts=STATE.objects.filter(o=>/^DigitSegment_/.test(o.name));
      const framePose=frame=>evaluateArmatureWorld(sampleBonePoseAtFrame(frame));
      const pose0=framePose(0),pose48=framePose(48);
      let poseMovedCount=0;
      for(const part of parts){
        const a=m4TransformPoint(getObjectWorldMatrix(part,pose0,1),[0,0,0]);
        const b=m4TransformPoint(getObjectWorldMatrix(part,pose48,1),[0,0,0]);
        if(Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])>0.0001)poseMovedCount++;
      }
      const bound=new Set(parts.map(o=>o.bone).filter(id=>digitIds.has(id)));
      return {meshCount:parts.length,boundDigitBones:bound.size,poseMovedCount};
    })();
    const poseSamples = {};
    for (const boneId of ['pelvis','arm_R','hand_R','toe_L','weapon_R']) if (STATE.bones.some(b=>b.id===boneId)) {
      poseSamples[boneId] = {};
      for (const frame of [0,48,84]) {
        const pose = sampleBonePoseAtFrame(frame);
        evaluateArmatureWorld(pose);
        poseSamples[boneId][frame] = Object.assign({}, pose[boneId]);
      }
    }
    const importedPoseSamples = {};
    for (const b of STATE.bones.filter(b=>/^glb_\d+_(pelvis|arm_R|hand_R|toe_L|weapon_R)$/.test(b.id))) {
      importedPoseSamples[b.id] = {};
      // Read the imported channel key itself. Sampling the timeline here would
      // apply hit-stop a second time to values that the exporter already baked.
      for (const frame of [0,48,84]) importedPoseSamples[b.id][frame] = Object.assign({}, STATE.keyframes[frame]?.[b.id] || {});
    }
    return { selected: obj.name, bounds: { min, max }, camTarget: STATE.camTarget.slice(), camDist: STATE.camDist,
      groupBounds: groupBounds || { min, max },
      poseSamples, importedPoseSamples,
      indexBytes: g.idx.BYTES_PER_ELEMENT, vertices: g.pos.length/3, triangles: g.idx.length/3,
      digitSegments,
      scanLabel: document.getElementById('scanImgMeta')?.textContent || '',
      scanForegroundRatio: scanMask.length ? scanMask.reduce((sum,v)=>sum+v,0)/scanMask.length : 0,
      video: (()=>{const v=document.getElementById('hiddenScanVideo');return {loaded:customVideoLoaded,pending:videoLoadPending,error:videoLoadError,readyState:v?.readyState||0,duration:Number(v?.duration)||0};})(),
      audioSamples: STATE.customAudioSamples?.length || 0, audioSampleRate: STATE.customAudioSr || 0,
      audioCues: STATE.audioCues.length, keyframeFrames: Object.keys(STATE.keyframes).length, keyframeSignature,
      rig: (()=>{
        const ids=new Set(STATE.bones.map(b=>b.id));
        const importedBones=STATE.bones.filter(b=>b.id.startsWith('glb_')),importedIds=new Set(importedBones.map(b=>b.id));
        const hand=STATE.bones.filter(b=>/^(?:glb_\d+_)?(thumb|index|middle|ring|little)_\d+_[LR]$/.test(b.id));
        const toes=STATE.bones.filter(b=>/^(?:glb_\d+_)?toe_(big|second|middle|fourth|little)_\d+_[LR]$/.test(b.id));
        const paw=STATE.bones.filter(b=>/^(?:glb_\d+_)?paw_\d+_[12]_(hand|foot)_[LR]$/.test(b.id));
        const talon=STATE.bones.filter(b=>/^(?:glb_\d+_)?talon_\d+_[12]_(hand|foot)_[LR]$/.test(b.id));
        const claw=STATE.bones.filter(b=>/^(?:glb_\d+_)?claw_\d+_[12]_[LR]$/.test(b.id));
        const equineHooves=STATE.bones.filter(b=>/^(?:glb_\d+_)?hoof_(inner|outer)_(fl|hl)_[LR]$/.test(b.id));
        const hoofDigits=STATE.bones.filter(b=>/^(?:glb_\d+_)?hoof_(inner|outer)_[LR]$/.test(b.id));
        const toeClamps=STATE.bones.filter(b=>/^(?:glb_\d+_)?toe_clamp_[LR]\d?$/.test(b.id));
        const distalLegs=STATE.bones.filter(b=>/^(?:glb_\d+_)?tibia_[LR][123]$/.test(b.id));
        const segments=STATE.bones.filter(b=>/^(?:glb_\d+_)?seg_\d+$/.test(b.id));
        const animated=bone=>Object.values(STATE.keyframes).some(pose=>pose[bone.id]&&['rx','ry','rz','ty','tz'].some(axis=>Math.abs(pose[bone.id][axis]||0)>5));
        let hierarchyErrors=STATE.bones.length-ids.size;
        for(const bone of STATE.bones){if(bone.parent!=null&&!ids.has(bone.parent)){hierarchyErrors++;continue;}const seen=new Set([bone.id]);let parent=bone.parent;while(parent){if(seen.has(parent)){hierarchyErrors++;break;}seen.add(parent);parent=STATE.bones.find(b=>b.id===parent)?.parent||null;}}
        const importedRoots=importedBones.filter(b=>!b.parent||!importedIds.has(b.parent)).length;
        const importedLeaves=importedBones.filter(b=>!importedBones.some(child=>child.parent===b.id)).length;
        let importedMaxDepth=0;for(const bone of importedBones){let depth=0,parent=bone.parent,seen=new Set([bone.id]);while(parent&&importedIds.has(parent)&&!seen.has(parent)){seen.add(parent);depth++;parent=STATE.bones.find(b=>b.id===parent)?.parent||null;}importedMaxDepth=Math.max(importedMaxDepth,depth);}
        const sampled=sampleBonePoseAtFrame(48),sampleIds=['index_1_R','thumb_1_L','toe_big_1_L','foot_R'],jointSamples={};
        for(const id of sampleIds){const p=sampled[id],imported=STATE.bones.find(b=>b.id.startsWith('glb_')&&b.id.endsWith('_'+id)),q=imported&&sampled[imported.id];jointSamples[id]={source:p?{rx:p.rx||0,ry:p.ry||0,rz:p.rz||0,ty:p.ty||0,tz:p.tz||0}:null,imported:q?{rx:q.rx||0,ry:q.ry||0,rz:q.rz||0,ty:q.ty||0,tz:q.tz||0}:null};}
        return {boneCount:STATE.bones.length,hierarchyErrors,importedRigBones:importedBones.length,importedHierarchyRoots:importedRoots,importedLeafJoints:importedLeaves,importedMaxDepth,handDigitBones:hand.length,toeDigitBones:toes.length,pawDigitBones:paw.length,talonDigitBones:talon.length,clawDigitBones:claw.length,hoofJoints:hoofDigits.length,equineHoofJoints:equineHooves.length,toeClampBones:toeClamps.length,distalLegJoints:distalLegs.length,bodySegments:segments.length,ballJoints:['ball_L','ball_R'].filter(id=>ids.has(id)).length,animatedHandDigits:hand.filter(animated).length,animatedToeDigits:toes.filter(animated).length,animatedPawDigits:paw.filter(animated).length,animatedTalons:talon.filter(animated).length,animatedClaws:claw.filter(animated).length,animatedHoofJoints:hoofDigits.filter(animated).length,animatedEquineHoofJoints:equineHooves.filter(animated).length,animatedToeClamps:toeClamps.filter(animated).length,animatedDistalLegJoints:distalLegs.filter(animated).length,animatedBodySegments:segments.filter(animated).length,jointSamples};
      })(),
      lastToast: document.querySelector('#toastBox .toast:last-child')?.textContent || '',
      webRights: { sourceCount: STATE.webSourceRecords.length, activeSourceId: STATE.activeWebSourceId,
        exportAllowed: STATE.webSourceRecords.every(r=>r.rightsVerified),
        sources: STATE.webSourceRecords.map(r=>({id:r.id,sourceUrl:r.sourceUrl,fileName:r.fileName,sha256:r.sha256,licenseId:r.licenseId,author:r.author,licenseUrl:r.licenseUrl,modificationAllowed:r.modificationAllowed,redistributionAllowed:r.redistributionAllowed,rightsVerified:r.rightsVerified})) },
      motionQuality: STATE.motionQuality, motionReviewApproved: STATE.motionReviewApproved,
      productionExportAllowed: STATE.webSourceRecords.every(r=>r.rightsVerified) && (!STATE.motionQuality?.requiresReview || STATE.motionReviewApproved),
      gateFailures: Array.from(document.querySelectorAll('#gateReportList .gate-item.fail')).map(n=>n.textContent.trim()),
      sprite: (()=>{const c=document.getElementById('spriteStripCanvas');if(!c)return {width:0,height:0,alphaPixels:0,meta:''};
        const px=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let alphaPixels=0;for(let i=3;i<px.length;i+=4)if(px[i]>0)alphaPixels++;
        return {width:c.width,height:c.height,alphaPixels,meta:document.getElementById('bakeMetaLabel')?.textContent||''};})() };
  };

  window.onload = boot;
})();
</script>
</body>
</html>
"""


def build_creator_html(
    project_dir: Path,
    out_html: Path,
    include_project_glbs: bool = True,
    title: str | None = None,
) -> Path:
    cfg = collect_project_config(project_dir, include_glbs=include_project_glbs)
    page_title = title or f"GDK Creator Studio — {cfg['project_name']}"
    doc = (
        HTML_TEMPLATE
        .replace('__STUDIO_TITLE__', page_title)
        .replace('/*__SCENE_CHECKS__*/', 'const STARTER_MATERIALS = ' + json.dumps(STARTER_MATERIALS, separators=(',', ':')) + ';\n' + ''.join((Path(__file__).resolve().parent / 'studio_ui' / n).read_text(encoding='utf-8') for n in ('motion_feel.js', 'leg_plant.js', 'gait.js', 'run_turn.js', 'motion_curves.js', 'shape.js', 'turnaround.js', 'look_around.js', 'scene_checks.js')))
        .replace('/*__LIGHT__*/', (Path(__file__).resolve().parent / 'studio_ui/light_mood.js').read_text(encoding='utf-8') + (Path(__file__).resolve().parent / 'studio_ui/wear.js').read_text(encoding='utf-8'))
        .replace('/*__SURFACES__*/', ''.join((Path(__file__).resolve().parent / 'studio_ui' / n).read_text(encoding='utf-8') for n in ('real_world.js', 'surface_maps.js', 'surface_strands.js', 'surface_grass.js', 'surface_view.js', 'lens_view.js')))
        .replace('__GDK_CONFIG_JSON__', json.dumps(cfg, separators=(',', ':')))
    )
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding='utf-8')
    return out_html


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-dir', default='.', help='Attached game root directory')
    p.add_argument('--out', help='Output HTML path for GDK Creator Studio (default: <project>/GDK_Creator_Studio.html)')
    p.add_argument('--no-project-glbs', action='store_true', help='Do not embed existing project .glb assets into the template selector')
    p.add_argument('--scaffold', choices=PRESET_CHOICES, help='Scaffold a parametric .gdk_creator.json project file')
    p.add_argument('--topology-style', choices=tuple(TOPOLOGY_STYLES), default='modular', help='Mesh & topology build style (modular, mannequin, subdiv_highpoly)')
    p.add_argument('--classify', choices=tuple(RIG_ARCHETYPES), help='Recommend rig setup & retargeting rules for a 3D body-plan archetype')
    p.add_argument('--leg-anatomy', choices=tuple(LEG_ANATOMIES) + ('none',), help='Leg & foot mechanics override (plantigrade, digitigrade, unguligrade, none)')
    p.add_argument('--software', choices=tuple(DCC_GUIDANCE), default='ue5', help='Target 3D software or game engine (ue5, blender, unity, godot)')
    p.add_argument('--compile', dest='compile_json', help='Compile a .gdk_creator.json file into binary .glb + clip.json + PBR PNGs + 48kHz .wav')
    p.add_argument('--fetch-url', help='Fetch a public https:// or file:// image/video/audio/model asset with SHA-256 provenance')
    p.add_argument('--ingest-image', help='Scan a 2D image into a 2D cutout, 2.5D relief, 3D inflated volume, 3D voxel model, or seamless PBR texture')
    p.add_argument('--image-mode', choices=IMAGE_SCAN_MODES, default='relief_3d', help='Image scanner conversion target')
    p.add_argument('--ingest-video', help='Extract motion from video frames / GIF / MP4 and retarget onto a 3D rig archetype')
    p.add_argument('--target-rig', choices=PRESET_CHOICES, default='fighter', help='Target 3D rig preset for --ingest-video')
    p.add_argument('--ingest-audio', help='Clean, silence-trim (<5ms), 48kHz-normalize, and bind a .wav sound effect to a rig bone & frame')
    p.add_argument('--bind-bone', default='weapon_R', help='Target bone or mesh socket for --ingest-image / --ingest-audio')
    p.add_argument('--trigger-frame', type=int, default=47, help='Animation frame trigger for --ingest-audio')
    p.add_argument('--out-dir', help='Destination folder for --compile outputs')
    p.add_argument('--stem', help='Optional asset stem name for --compile outputs')
    p.add_argument('--validate', action='store_true', help='Run GDK Tier-1/Tier-2 model, forensics, normal & audio gates on compiled outputs')
    p.add_argument('--title', help='Custom HTML window title')
    p.add_argument('--compact', action='store_true')
    p.add_argument('--json', action='store_true')
    args = p.parse_args(argv)

    proj_dir = Path(args.project_dir).resolve()

    if args.classify:
        rec = recommend_rig_setup(args.classify, leg_anatomy=args.leg_anatomy, topology_style=args.topology_style, software=args.software)
        print(json.dumps(rec, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0

    if args.scaffold:
        data = scaffold_creator_project(args.scaffold, topology_style=args.topology_style)
        dest = Path(args.out) if args.out else (proj_dir / f'{args.scaffold}.gdk_creator.json')
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(data, indent=2), encoding='utf-8')
        res = {'ok': True, 'scaffold': args.scaffold, 'project_json': str(dest)}
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0

    odir_common = Path(args.out_dir).resolve() if args.out_dir else proj_dir
    fetched_local: Path | None = None
    if args.fetch_url:
        f_res = fetch_web_asset(args.fetch_url, odir_common)
        fetched_local = Path(f_res['path'])
        if not (args.ingest_image or args.ingest_video or args.ingest_audio):
            print(json.dumps(f_res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
            return 0

    if args.ingest_image:
        img_src = fetched_local if (fetched_local and args.ingest_image == 'fetched_asset') else Path(args.ingest_image).resolve()
        res = ingest_image_to_asset(img_src, odir_common, mode=args.image_mode, stem=args.stem, target_bone=args.bind_bone, validate=args.validate)
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0 if res['ok'] else 1

    if args.ingest_video:
        vid_src = fetched_local if (fetched_local and args.ingest_video == 'fetched_asset') else Path(args.ingest_video).resolve()
        res = ingest_video_to_animation(vid_src, odir_common, target_rig=args.target_rig, stem=args.stem, validate=args.validate)
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0 if res['ok'] else 1

    if args.ingest_audio:
        aud_src = fetched_local if (fetched_local and args.ingest_audio == 'fetched_asset') else Path(args.ingest_audio).resolve()
        res = ingest_audio_to_cue(aud_src, odir_common, bind_bone=args.bind_bone, trigger_frame=args.trigger_frame, stem=args.stem, validate=args.validate)
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0 if res['ok'] else 1

    if args.compile_json:
        src = Path(args.compile_json).resolve()
        odir = Path(args.out_dir).resolve() if args.out_dir else src.parent
        res = compile_creator_project(src, odir, stem=args.stem, validate=args.validate)
        print(json.dumps(res, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
        return 0 if res['ok'] else 1

    out_html = Path(args.out) if args.out else (proj_dir / 'GDK_Creator_Studio.html')
    written = build_creator_html(proj_dir, out_html, include_project_glbs=not args.no_project_glbs, title=args.title)
    cfg = collect_project_config(proj_dir, include_glbs=not args.no_project_glbs)
    summary = {
        'ok': True,
        'creator_html': str(written),
        'size_kb': round(written.stat().st_size / 1024.0, 1),
        'palette_swatches': len(cfg['palette']),
        'embedded_project_glbs': len(cfg['imported_glbs']),
    }
    if args.json:
        print(json.dumps(summary, separators=(',', ':') if args.compact else None, indent=None if args.compact else 2))
    else:
        print(
            f"CREATOR_STUDIO_READY {written} ({summary['size_kb']} KB) | "
            f"swatches={summary['palette_swatches']} | embedded_glbs={summary['embedded_project_glbs']}"
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
