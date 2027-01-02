# Agent knowledge index

Specialty extension: [Multimodal modeling](MULTIMODAL_MODELING.md), including direct geometry, picture and video reconstruction, sound and audio. For stronger shapes and detail: [Blender craft and free sources](BLENDER_MODELING_SOURCES.md). **Need premade assets to build on or learn from?** See [asset sources](ASSET_SOURCES.md): free-license URLs for models, textures, HDRIs, animations, sprites, icons, fonts, audio and shaders.

**Making or changing anything?** Read its one-page cards first: [Creator Studio basics](../skills/creator-studio/SKILL.md). Sixteen cards cover real-world properties, models, bodies, rigs, motion, creatures, props, weapons, abilities, loose parts, look, sound, camera, worlds and export.

**Building something new?** [Research first](../skills/research-first/SKILL.md): real pictures, film, games and known problems become checks. Finished sheets are in `research/sheets/`.

**Want a way that already worked?** [Saved workflows](SAVED_WORKFLOWS.md): steps, settings and proof.

**Anything with bones?** [Skeletal rigging](../skills/skeletal-rigging/SKILL.md): control, motion source, runtime blending, skinning and rig cleanup, one short sheet each. Body plans and leg types are in the [rig taxonomy](RIG_TAXONOMY.md).

**Handing over or judging a part?** [Contracts](../skills/gamedev-contracts/SKILL.md): one sheet each for inspection, motion, materials, physics, HD-2D, effects and sound. Checks for online play, translation, platform approval and 12 genres are parked in its `later` sheets.

**Met a term, or wondering what is missing?** [Game terms](terms/README.md): 345 terms for light, surfaces, world, picture, motion and speed, each with its use, its usual fault and a check. [What Creator Studio should learn next](terms/studio-gaps.md).

**Writing a skill?** Use the [skill template](SKILL_TEMPLATE.md).

**Designing a place?** Fill in the [environment brief](ENVIRONMENT_BRIEF.md) first; [world, level and battle area design](WORLD_LEVEL_BATTLE_DESIGN.md) gives the reasons and [large terrain](LARGE_TERRAIN.md) the methods for far ground.

**Making an asset from a short request?** Run `python3 tools/resolve_spec.py REQUEST.json` first: it fills in every number (budgets, materials, clips, sound) and names the rule behind each. The numbers live in `harness/profiles/` and `harness/ontologies/`. Add `"reality": "real"`, `"toy"` or `"stylized"` to set materials, wear, motion, sound, effects, light, interface, level and dialogue together, and `"reference_brief"` for real dimensions and must-have traits (`harness/schemas/reference_brief.schema.json`; the file is public, so relative paths only).

Entry point: [integration contract](INTEGRATION_CONTRACT.md) · [10-discipline AAA pipelines](AAA_DISCIPLINE_PIPELINES.md) · [MetaHuman & CC0 digital humans](METAHUMAN_AND_DIGITAL_HUMANS.md) · [research/training](RESEARCH_AND_TRAINING.md) · [maintenance](MAINTENANCE.md). All domain specifications below are engineering design guidance unless a linked evidence record demonstrates implementation.

| Category | Scope |
|---|---|
| [Stunt animation](domains/cinematic-stunts.md) | Intent, preparation, support transitions, impact, recovery; key whole-body constraints before secondary motion. |
| [Fictional fighting choreography](domains/fictional-fighting-choreography.md) | Stage performance, readable intent, anticipation, contact-free choreography and recovery; distinguish character pose from real-world fighting technique. |
| [Locomotion and traversal](domains/locomotion-traversal.md) | Walk, run, stop, change direction, stairs, slopes and climb/crawl with appropriately scheduled support. |
| [Expressive emotes](domains/expressive-emotes.md) | Attention, anticipation, natural asymmetry, timing, gesture beats, gaze, body and facial secondary motion. |
| [Fictional game combat animation](domains/fictional-game-combat-animation.md) | Readability, fictional equipment equip/holster, virtual effects, animation state, reactions, recovery and input timing. |
| [Everyday movement](domains/everyday-human-motion.md) | Reach, carry, sit, stand, look, open, manipulate and social timing. |
| [Vehicle simulation](domains/vehicles.md) | Arcade or physical control, wheel/surface contact, damping, inertia, steering, water or air game abstractions, entry/exit. |
| [Fictional equipment](domains/fictional-weapons-equipment.md) | Original nonfunctional fantasy props and cosmetic equip/holster, fictional cooldown and visual effect triggers. |
| [Environment systems](domains/environments-architecture-terrain.md) | Terrain topology, modular architecture, occlusion, traversal, collision, navigation, environmental storytelling and streaming. |
| [Interactive world objects](domains/interactive-props.md) | Affordance, interaction precondition, animation alignment, state persistence, ownership and feedback. |
| [Creatures and character rigs](domains/creatures-character-rigs.md) | Original morphology, skeletal hierarchy, skin weights, scale, DOFs, gait and contact. |
| [Anti-clipping pipeline](domains/anti-clipping-pipeline.md) | Additive fixes for mesh intersection: layered clothing, Mutable hidden-skin culling, weapon sockets and two-handed IK, bone-mask blending, cloth collision, foot IK and camera pullback. |
| [Character pipeline](domains/character-pipeline.md) | The whole character process in order: mesh, uniform skeleton, weights, clothing bound to the skeleton, motion and engine import, plus [MetaHuman & CC0 digital humans](METAHUMAN_AND_DIGITAL_HUMANS.md). |
| [VFX and particles](domains/vfx-particles.md) | Readable effects, lifetime, emissions, spatial triggers, transparency and resource budgets. |
| [Materials and shaders](domains/materials-shaders.md) | PBR channels, color space, texture maps, surface response, UVs, normal basis and variants. |
| [Sound and spatial audio](domains/sound-design-spatial-audio.md) | Event effects, footsteps, environmental layers, distance attenuation, occlusion, voice and original adaptive music. |
| [Lighting, camera, cinematics](domains/lighting-camera-cinematics.md) | Light readability, exposure, camera framing, obstacle avoidance, cuts and player control. |
| [NPC AI and navigation](domains/npc-ai-navigation.md) | Goal selection, sensing, navigation, reservations, path following, interaction failure. |
| [Physics and destruction](domains/physics-destruction.md) | Fixed timestep, rigid body constraints, contact event semantics, stable game-only breakage and resource budgets. |
| [Procedural generation](domains/procedural-generation.md) | Seeded geometry/level generation, constraints, adjacency, connectivity, reproducibility and novelty. |
| [Multiplayer and networking](domains/multiplayer-networking.md) | Authoritative game state, prediction/reconciliation, interpolation, replication relevancy, latency and session lifecycle. |
| [Narrative and quests](domains/single-player-narrative.md) | Quest state graphs, conditions, branching outcomes, pacing, quest failure/recovery, persistence. |
| [Suspense and pacing](domains/suspense-pacing-engine.md) | Therefore/But causality, ticking clocks, value dilemmas, the suspense triangle, breather/spike pacing and the adversarial tension audit. |
| [Gameplay progression/inventory](domains/gameplay-progression-inventory.md) | Game-only resources, inventory ownership, ability cooldowns, progression, economy balance and transactions. |
| [UI, UX, accessibility](domains/ui-ux-accessibility.md) | Navigation, input alternatives, information hierarchy, captions, readable feedback, reduced motion and scalable layouts. |
| [Level design and puzzles](domains/level-design-puzzles.md) | Objective clarity, topology, gating, pacing, sightlines, alternate routes, accessible traversal. |
| [Optimization and streaming](domains/performance-streaming-lod.md) | CPU/GPU/memory/bandwidth budgets, frame pacing, asset LOD, visibility, pooling, streaming and profiling. |
| [Tools, builds and QA](domains/tooling-build-qa.md) | Deterministic build, source versioning, asset import validation, reproducible tests, regression tracking and rollout. |
| [World simulation and persistence](domains/world-simulation-persistence.md) | Time, weather, ecosystems, persistent objects, unload/reload, state migration and event scheduling. |

Application extension: [Game creation toolchain](GAME_CREATION_TOOLCHAIN.md). Free premade assets for every part of a game: [asset sources](ASSET_SOURCES.md).

Master taxonomy: [full skill tree](FULL_SKILL_TREE.md), [three-stage retraining suite](../training/suite/README.md).
