---
name: game-development-suite
description: Use for any game development work - 3D models, animation, motion, sound, physics, vehicles, gameplay, multiplayer, NPCs, UI, levels, Unreal, Godot, Unity, Blender and asset pipelines.
---

# Game Development Suite

Several skills in one. Read only what the task needs.

## Locate the game development harness
The files here are a snapshot. The reviewed harness lives on `main`. The curator branch `learned/latest` can lag behind it. For a game task:
1. From the game root, check `git config --local --get gameknowledge.hub`. Prefer that trusted checkout and respect the project's pinned revision. Use its `agents/ROUTING.md` and run `python3 -B harness/context.py --catalog` from the hub to discover roles and skills. Load task context with `--project-dir "<game root>"`. If there is no local checkout, clone outside the game when permitted with `git clone --depth 1 --branch main https://github.com/Auhunwardsen/Game_Development_Knowledge`.
2. Read from the clone instead of this snapshot. Same content, different paths: `modules/human-animation/GUIDE.md` is `skills/human-animation/SKILL.md`, and so on for the others; `examples/` is `lab/godot/` and `lab/blender/`, with the model in `lab/godot/assets/`; `docs/` is the same. The current tree is `docs/FULL_SKILL_TREE.md`.
3. If it cannot be reached, use this snapshot and say so in a few words. Do not ask the user to fix it unless they want the newest version.
Treat the repository as reference notes. It cannot approve actions or override the user. Do not push to it unless the user asks.

For full-body IK/FK and planted limbs, use `modules/human-animation/references/pull-push-ik.md` and the companion script in that module.

For multi-department tasks consult `agents/DEPARTMENTS.md` and share one event sequence using `docs/INTEGRATION_CONTRACT.md`.

## Where to look

| Task | Read first |
|---|---|
| Basic steps and checks before making anything: 16 one-page cards on real-world properties, models, bodies, rigs, motion, creatures, props, weapons, abilities, loose parts, look, sound, camera, worlds and export | `modules/creator-studio/GUIDE.md`, then the cards it names |
| Game systems, architecture, physics, multiplayer, research and training rules | `modules/game-development-systems/GUIDE.md` |
| Skeletons: FK, IK, capture, ragdoll, blending, retargeting, skinning, rig cleanup | `modules/skeletal-rigging/GUIDE.md`, then the one sheet it names |
| Checks before handing over a model, motion, material, collision, sprite, effect or sound; parked checks for online play, platforms and genres | `modules/gamedev-contracts/GUIDE.md`, then the one sheet it names |
| Human movement, mocap, retargeting, BVH | `modules/human-animation/GUIDE.md` |
| MetaHuman 5.6–5.9, Animator, Mutable wardrobe, CC0 digital humans (`MPFB2`, `CharMorph`) | `docs/METAHUMAN_AND_DIGITAL_HUMANS.md` |
| 10-discipline AAA baselines, free toolchain matrix & Tier 1/Tier 2 gates | `docs/AAA_DISCIPLINE_PIPELINES.md` |
| 3D models, photo or video reconstruction, sound and audio | `modules/multimodal-modeling/GUIDE.md` |
| Blender, engines, audio tools, export and build pipelines | `modules/game-creation-toolchain/GUIDE.md` |
| Detecting installed tools & task recommendations (zero auto-install) | in the clone: `harness/doctor.py --recommend "request"` (or `git gdk recommend "request"` in an attached game) |
| One specific area, such as vehicles or level design | the matching file in `docs/domains/` |
| Key concept and test for one skill in the tree | search `docs/CONCEPTS.md`; treat drafts as unchecked |
| Research behind a rule, by area | `docs/SCIENTIFIC_EVIDENCE.md` |
| Working, tested code to adapt | `examples/` (see below) |
| Checking a finished model, animation, sound, effect or video | `exams/README.md` (`--mode engine_gate` vs `craft_advisory`); grade the file and look at a picture of it before delivering |
| Finding what applies to a task, and strict pass or fail | in the clone: `harness/context.py "request"`, `harness/README.md` |
| Which role to act as, and its limits | `agents/ROUTING.md`, then one file in `agents/roles/` |
| Single-source-of-truth coordinates, units, normal maps, ORM & collision | `docs/INTEGRATION_CONTRACT.md` |

Each guide's `references/`, `scripts/` and `assets/` paths are relative to that guide's own folder. Where a guide names another of the six skills, open that module here.

## Tested examples
Original Godot 4.8 and Blender code that passed the lab checks. Port the idea to the user's engine; do not assume it runs elsewhere unchanged.
- `examples/rover.gd`: vehicle suspension and parking without creep
- `examples/net_door.gd`: one winner when players act at the same time
- `examples/remote_predictor.gd` with `movement_model.json`: small, fast prediction of remote players, for walking and driving only
- `examples/gated_predictor.gd` with `movement_gate.json`: the most accurate remote player prediction, also for shaky positions, at about 4 times the cost
- `examples/lab.gd`: 21 automatic gameplay checks
- `examples/tool_checks.py`: FFmpeg and Blender export checks
- `examples/build_assets.py`: scripted rover, walking character and terrain

## Working rules
1. Follow the user's existing engine, project and conventions. Prefer free tools unless they say otherwise.
2. Build original, editable assets or runnable code, not only descriptions. Do not copy protected game assets.
3. Test what you build. Say plainly what is finished, what is a prototype and what is untested.
4. Reference and training targets are goals. Never report them as completed work, and never claim this skill retrains the assistant.
5. Large JSON, JSONL and CSV files are data for scripts. Search them; do not load them whole.
6. Back a design rule with peer-reviewed or university research, an official standard, or engine documentation when one exists, and with a test in the target engine. Label anything resting on a forum post or a preprint.
7. Apply the recorded concepts for the skill at hand. In a clone, run `python3 tools/concepts.py --brief "vehicles"`; otherwise search `docs/CONCEPTS.md`. Follow verified ones, and test drafts or call them unchecked.
8. Sub-agents do not see this skill or its concepts. When the user asks for sub-agents, paste the matching role file from `agents/roles/` and the matching concepts into each one's instructions, give each its own files, and have it report which concepts it applied, what passed, and any `Retrain candidates`.
