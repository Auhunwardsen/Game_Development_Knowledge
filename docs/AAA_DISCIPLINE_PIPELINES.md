# 10-Discipline AAA Baseline Pipelines & Free Toolchain Alignment

Authoritative end-to-end production baselines across the 10 core game development disciplines for **Unreal Engine 5.9** (reference target), **Godot 4.8**, **Unity (URP/HDRP)**, and **Blender 5.x**.

All coordinate frames, unit scales, normal-map green-channel conventions (`-Y` DirectX vs `+Y` OpenGL), ORM/Mask-Map channel layouts, and collision naming prefixes live exclusively in [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md) (Single Source of Truth). Digital human authoring, `Mutable` anti-clipping, and no-AI-training rules live in [METAHUMAN_AND_DIGITAL_HUMANS.md](METAHUMAN_AND_DIGITAL_HUMANS.md). All runnable binaries, engine plugins, addons, and sample kits resolve from `harness/toolbox.json` (`harness/tool_registry.py`), and agents query task-specific availability and optional recommendations via `python3 harness/doctor.py --recommend "<task>"` without auto-installing anything.

Evidence tags: **[T]** tested by automated repository graders/suites, **[D]** documented in official engine/tool manuals, **[S]** production starting point (non-blocking Tier 2 advisory; tune per project `style_profile`).

## Creative Freedom & Non-Restrictive Gate Contract

Every discipline separates **Tier 1 Hard Engine Invariants** (`engine_gate` — blocks only data corruption, crashes, unit mix-ups `>= 50x`, sRGB on linear data maps, digital audio clipping, photosensitivity strobing, save loss, client authority exploits, and frame-rate drift) from **Tier 2 Craft Advisories** (`craft_advisory` — non-blocking telemetry scoped to `style_profile`: `photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, or `arcade_custom`). Stylized shaders, flat/cel normals, custom moon/arcade gravity, retro low-poly silhouettes, and dynamic audio envelopes never fail Tier 1 gates. [T]

## Free & Free-Tier Licensing Guardrails (Commercial vs Non-Commercial vs AI Training)

| Tool / Asset Library | Free Tier Scope | Commercial Shipping Allowed? | AI / ML Model Training Allowed? |
| :--- | :--- | :--- | :--- |
| **Quixel Megascans & Megaplants (Fab, Nov 2026+)** | Full library free on Fab under Fab Standard License (re-claim legacy Quixel Bridge downloads on Fab for cross-engine rights) | **Yes** (any engine; no raw asset redistribution) | **Yes** on Megascans & Megaplants claimed under Nov 2026 updated Quixel/Fab terms [D] |
| **MetaHuman (UE 5.6–5.9 `UE-EULA`)** | In-engine `MetaHuman Character`, `MetaHuman Animator`, `Live Link Face` | **Yes** across any engine (standard UE royalty free up to \$1M gross revenue; legacy 5.0–5.5 & `City Sample` sub-packs remain `UE-Only`) | **No — strictly prohibited** (`harness/training_guard.py` blocks dataset ingestion) [D][T] |
| **MPFB2 / CharMorph Vitruvian / Godot Addons / Blender Addons / gltfpack / Compressonator / Steam Audio** | Open-source (`CC0`, `MIT`, `Apache-2.0`, `GPL` editor tools) | **Yes** (100% royalty-free) | **Yes** (`CC0` / permissive outputs; respect `GPL` addon code terms) [D][T] |
| **articy:draft X Free** | Up to 700 project objects | **Yes** (commercial shipping permitted within 700-object cap) | Author-owned narrative text only [D] |
| **Perforce Helix Core (`PerforceP4`) / Diversion** | `PerforceP4`: `<= 5` users, `20` workspaces; `Diversion`: `<= 5` users, `100 GB` | **Yes** | N/A (VCS infrastructure) [D] |
| **FMOD Studio / Wwise** | `FMOD`: `< \$200k` revenue & `< \$500k` budget (`1`/yr); `Wwise`: `< \$250k` budget | **Yes** within indie budget/revenue thresholds (register project license) | No middleware redistribution [D] |
| **Cascadeur Free / Gaea 3 Community** | `Cascadeur Free`: `<= 300` frames, `<= 120` joints; `Gaea Community`: `<= 1K` export | **No — non-commercial R&D/prototyping only** (upgrade to `Cascadeur Indie` \$96/yr `< \$100k` or commercial Gaea/Blender/Terrain3D before shipping) | No [D] |

## 1. Concept, Reference Curation & Art Direction (`style_profile`)

1. **Authoring Baseline**: Declare `style_profile` (`photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, or `arcade_custom`) in `tools/resolve_spec.py` at milestone kickoff, assemble pure-provenance reference boards (`tools/curate_references.py`, `Krita`), and lock key/fill lighting ratios plus focal palette swatches in `STYLE_GUIDE.md` before asset production. [T]
2. **Tier 1 Hard Gate (`engine_gate`)**: Validated provenance licenses (`harness/training_guard.py`), readable linear/sRGB color tags, and neutral exposure test scenes without NaN/Inf emissive blowouts. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: PBR dielectric albedo luminance (`30–240 sRGB`) and metal binary checks apply to `photoreal` and auto-waive (`OVERRIDE`) for `stylized`, `npr_cel`, `retro_lowpoly`, and `pixel_hd2d`. [T]

## 2. Hard-Surface, Organic & Stylized 3D Asset Modeling

1. **Authoring Baseline**:
   - **High/Mid/Low Modeling**: `Blender` 5.x (weighted normals, non-destructive bevels), `GeometryScripting` (`GeometryScripting.uplugin`) for UE5 parametric/boolean props, and `Blockbench` for pixel-grid low-poly / retro glTF props.
   - **UV & Baking**: `TexTools` for texel-density equalization and UV rectification; `tools/bake_high_to_low.py` or `xNormal` for cage-controlled MikkTSpace high-to-low normal, AO, curvature, and thickness maps.
   - **Mesh Compaction**: `gltf-transform` and `gltfpack` (meshoptimizer vertex-cache optimization, overdraw reduction, quantization) plus `gltf-validator` and `usdchecker`.
2. **Tier 1 Hard Gate (`engine_gate`)**: Applied transforms (`scale = 1, 1, 1`), watertight/consistent winding normals (no accidental inside-out hulls), zero NaN/degenerate triangles, unit scale matching `docs/INTEGRATION_CONTRACT.md` (catches `100x` cm/m mix-ups), and valid convex/primitive collision prefixes. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Silhouette breakup (`shape_craft`), bevel segment counts, UV packing utilization, and LOD triangle step-down ratios. [T]

## 3. Materials, Texturing, Shaders & VRAM Compression

1. **Authoring Baseline**:
   - **Procedural & Layered Authoring**: `MaterialMaker` (MIT node-based PBR/procedural generator), `Ucupaint` (layered PBR and NPR/cel smart-mask painting inside Blender with direct ORM export), `Krita`, and newly claimed free `QuixelMegascans` surfaces/decals on Fab (re-claim legacy Bridge files on Fab before non-UE use).
   - **Engine Shader Architectures**: Master material + instance hierarchies (UE5 Substrate / Material Instances, Godot `ShaderMaterial` uniforms, Unity Shader Graph) so runtime tweaks avoid PSO shader permutation explosions.
   - **Offline GPU Compression & Compilation**: `CompressonatorCLI` (BC1–BC7, ASTC, ETC2, PSNR validation), `gltfpack` / KTX2 BasisU UASTC/ETC1S, and headless shader verification via `glslangValidator`, `spirv-val`, `dxc`, and `naga`.
2. **Tier 1 Hard Gate (`engine_gate`)**: Non-Color / linear transfer function on Normal, ORM, and HDRP Mask Maps (never sRGB on data maps), normal green-channel sign matching target engine per `docs/INTEGRATION_CONTRACT.md`, power-of-two/block-aligned dimensions for BCn/ASTC mipchains, and zero offline shader compiler errors. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Micro-roughness variance, baked-shadow detection in base color (waived for `npr_cel` / hand-painted `stylized`), and texel-density uniformity. [T]

## 4. Digital Humans, Rigging & Runtime Animation

1. **Authoring Baseline**:
   - **Digital Humans & Wardrobe**: UE 5.6–5.9 in-engine `MetaHumanCharacter`, `MetaHumanAnimator`, `MetaHumanLiveLink`, `DNACalib` / `CharacterDNAAddon`, and `Mutable` (`CustomizableObject`) mesh-removal anti-clipping; `MPFB2` and `CharMorph` (Vitruvian CC0) for open-source or zero-royalty Godot/Unity/UE pipelines (`docs/METAHUMAN_AND_DIGITAL_HUMANS.md`).
   - **Locomotion & Combat Reference**: `GASP` (UE Game Animation Sample Project: Pose Search motion matching + traversal), `PaperZD` for 2D/HD-2D state machines, `skills/human-animation/scripts/pull_push_ik.py` for procedural two-bone/clavicle/pelvis IK, and `CascadeurFree` strictly for non-commercial ballistic timing study (upgrade to Indie/commercial before shipping).
2. **Tier 1 Hard Gate (`engine_gate`)**: Identical skeleton bind pose between mesh and rig, normalized skin weights (`sum == 1.0`, `<= 4` influences, up to 8 only where the engine is shown to keep them), armature scale `(1, 1, 1)` with leaf bones stripped on FBX/glTF export, `LODSync` curve pruning thresholds, and `harness/training_guard.py` MetaHuman license enforcement. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Anticipation/follow-through overlap, foot-sliding velocity thresholds (tunable for snappy `arcade_custom` cancels), and attack-chain wind-up/recovery cadence. [T]

## 5. World Building, Level Blockout, Terrain & Procedural Scattering

1. **Authoring Baseline**:
   - **Architectural Greybox**: `TrenchBroom` 2026.x `.map` brush blockout -> `FuncGodot` (Godot) or OBJ/glTF bridge, `CyclopsLevelBuilder` (in-Godot convex CSG), `GeometryScripting` (UE5), and `LDtk` / `Tiled` for 2D/HD-2D worlds.
   - **Terrain & Biomes**: UE5 `PCG` (`PCG.uplugin`) + `ElectricDreamsEnv` reference assemblies; Godot `Terrain3D` (C++ GDExtension clipmap terrain) + `ProtonScatter`; `COLMAP` for real-world photogrammetry reconstruction; `GaeaCommunity` strictly for non-commercial `<= 1K` erosion R&D; and Fab `QuixelMegascans` / Megaplants foliage.
2. **Tier 1 Hard Gate (`engine_gate`)**: Watertight player containment, navmesh connectivity across traversal links, streaming cell memory caps (`grade_scene_budget`), and collision hull parity with visual floors/walls. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Sightline framing, landmark readability, prop clustering ratios, and lighting contrast ratios. [T]

## 6. Gameplay Systems, Camera, Input & Server Authority

1. **Authoring Baseline**:
   - **Unreal Engine 5.9**: `LyraStarterGame` & `CropoutSample` patterns — `EnhancedInput` (Mapping Contexts), `GameplayAbilities` (GAS attributes, tags, predicted cues), `Mover` (`Mover.uplugin` rollback-ready locomotion), and `CommonUI` cross-input widget stacks.
   - **Godot 4.8**: `InputMap` actions, `PhantomCamera` virtual camera priority/framing/deadzones, and modular composition nodes.
2. **Tier 1 Hard Gate (`engine_gate`)**: Frame-rate-independent fixed-timestep integration (`fixed_step_independent` across 30/60/120 Hz), continuous collision / `no_tunneling` on high-speed projectiles, rebindable action maps, and `server_owns_state` / deterministic rollback authority in multiplayer (`grade_netcode_contracts`). [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Coyote time, jump-buffer windows, earth-like gravity curves (`jump_follows_gravity` — auto-waived under `arcade_custom`), hitstop duration, and camera damping feel (`grade_game_feel`). [T]

## 7. NPC AI, Crowds & World Simulation

1. **Authoring Baseline**:
   - **Unreal Engine 5.9**: `StateTree` (`StateTree.uplugin`) hierarchical evaluators/tasks paired with `SmartObjects` (`SmartObjects.uplugin`) world interaction reservations and `MassGameplay` (`MassGameplay.uplugin`) ECS crowd LOD processors.
   - **Godot 4.8**: `LimboAI` (C++ GDExtension Behavior Trees + Hierarchical State Machines with visual debugger) + `NavigationServer3D` avoidance.
2. **Tier 1 Hard Gate (`engine_gate`)**: Zero infinite zero-delay transition loops, deterministic reservation release when an NPC despawns or is interrupted, bounded per-frame AI tick budgets, and valid fallback states on unreachable nav targets (`grade_ai_contracts`). [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Reaction telegraph lead times, flanking diversity, and barks/callout cooldowns. [T]

## 8. Narrative, Dialogue, Economy & Save Integrity

1. **Authoring Baseline**:
   - **Narrative Compilers & Editors**: `Inklecate` (`Ink` + UE `Inkpot`), `YarnSpinner` (`ysc` CLI), `Dialogic2` and `GodotDialogueManager` (Godot 4.x), and `ArticyDraftXFree` (commercial-ready up to 700 objects).
   - **Economy & Persistence**: Versioned schema migrations, atomic write-temp-then-rename save commits, and explicit currency/inventory sink-source ledgers.
2. **Tier 1 Hard Gate (`engine_gate`)**: Zero unreachable dead-end blockers on critical quest paths, missing-localization-key refusal, save/load `round_trip` schema migration integrity, and no negative/overflow duplication exploits (`grade_story_ops`, `grade_economy_save`). [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Line word-count pacing, choice branching breadth, and reward curve smoothness. [T]

## 9. Audio Synthesis, Spatialization & Adaptive Mixing

1. **Authoring Baseline**:
   - **Synthesis & Editing**: `SurgeXT` (GPL-3.0 synth), `PureData`, `FluidSynth`, `SoX`, `FFmpeg` / `ffprobe`, and `Audacity`.
   - **Runtime Mixing & Spatialization**: UE5 `MetaSounds` + `AudioModulation` (`AudioModulation.uplugin`); `SteamAudio` (Apache-2.0 HRTF binaural + occlusion/reflection physics); and `FMODStudio` (`< \$200k` rev & `< \$500k` budget) or `WwiseCLI` (`< \$250k` budget) when full cross-engine middleware is justified.
2. **Tier 1 Hard Gate (`engine_gate`)**: True-peak ceiling free of digital clipping (`clipped_then_turned_down`), click-free zero-crossing loop points, target engine sample rate (`48 kHz`), bounded voice-stealing / concurrency pools, and streaming thresholds for long stems (`grade_audiotech`, `grade_audio_systems`). [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: Integrated LUFS targets, round-robin footstep variation count (`/non-repeating-footsteps`), and transient envelope shaping (`grade_audio_realism`). [T]

## 10. UI/UX Accessibility, Profiling, Automated QA & Release Operations

1. **Authoring Baseline**:
   - **UI & Accessibility**: UE5 `CommonUI` action-routed stacks, controller/keyboard focus rings, remappable inputs, photosensitivity flash guards, and subtitle/HUD safe-zone scaling (`grade_2d_ui`).
   - **GPU/CPU Profiling**: `RenderDoc` (frame draw-call/shader inspection), `UnrealInsights` (`.utrace` CPU/GPU/loading/network timelines), and `PIX` (`pixtool` Windows DX12 PSO hitching & VRAM occupancy).
   - **Automated Testing & VCS**: Tier 0–3 `tools/run_test_group.py`, UE5 `Gauntlet` (`Gauntlet.uplugin`), Godot `GdUnit4` & `GUT`, `GodotSteam` for Steamworks release plumbing, and `PerforceP4` (`<= 5` users) or `Diversion` (`<= 5` users, `100 GB`) for binary locking alongside Git code review.
2. **Tier 1 Hard Gate (`engine_gate`)**: `no_strobing` photosensitivity compliance, WCAG text contrast/minimum legible pixel height at target resolution, PSO cache warmup manifest coverage (`grade_runtime_budgets`), VRAM texture/mesh pool compliance, and `0` Tier 1 failures in `tools/run_test_group.py tier1`. [T]
3. **Tier 2 Craft Lens (`craft_advisory`)**: HUD visual clutter density, button animation micro-tweens, and menu traversal depth. [T]
