---
name: game-development-suite
description: Use for any game development work - 3D models, animation, motion, sound, physics, vehicles, gameplay, multiplayer, NPCs, UI, levels, Unreal, Godot, Unity, Blender and asset pipelines.
---

# Game Development Suite

Four skills in one. Read only what the task needs.

| Task | Read first |
|---|---|
| Game systems, architecture, physics, multiplayer, research and training rules | `modules/game-development-systems/GUIDE.md` |
| Human movement, mocap, retargeting, BVH | `modules/human-animation/GUIDE.md` |
| 3D models, photo or video reconstruction, sound and audio | `modules/multimodal-modeling/GUIDE.md` |
| Blender, engines, audio tools, export and build pipelines | `modules/game-creation-toolchain/GUIDE.md` |
| One specific area, such as vehicles or level design | the matching file in `docs/domains/` |
| Making parts work together | `docs/INTEGRATION_CONTRACT.md` |

Each guide's `references/`, `scripts/` and `assets/` paths are relative to that guide's own folder. Where a guide names another of the four skills, open that module here.

## Working rules
1. Follow the user's existing engine, project and conventions. Prefer free tools unless they say otherwise.
2. Build original, editable assets or runnable code, not only descriptions. Do not copy protected game assets.
3. Test what you build. Say plainly what is finished, what is a prototype and what is untested.
4. Reference and training targets are goals. Never report them as completed work, and never claim this skill retrains the assistant.
5. Large JSON, JSONL and CSV files are data for scripts. Search them; do not load them whole.
