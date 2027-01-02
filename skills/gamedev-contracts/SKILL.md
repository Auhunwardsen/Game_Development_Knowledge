---
name: gamedev-contracts
description: Micro-checks and handoff rules for finished game parts, one short sheet per area. Use before handing over or judging a model, motion, material, outfit, collision, sprite, effect or sound.
---

# Game development contracts
Finds the small faults the basic cards leave out, and keeps one change from breaking another craft's work. Use at handoff and when judging.
Not for learning how to make a thing: start with `skills/creator-studio/SKILL.md`.

## Inputs
- The part, and what uses it
- Engine, game camera and style profile

## Steps
1. Before building, write down importance (hero, middle, background), budgets, sockets and collision channels. Test size and feel with a grey rough version.
2. Open only the sheet for the part:

| Part | Sheet |
|---|---|
| Any model, seen all around | [inspection](references/inspection.md) |
| Rig test, clips, transitions | [motion](references/motion.md) |
| Materials, textures | [materials](references/materials.md) |
| Collision, ragdoll, cloth, navigation | [physics](references/physics.md) |
| Sprites, HD-2D | [hd2d](references/hd2d.md) |
| Effects | [effects](references/effects.md) |
| Sounds, mix | [sound](references/sound.md) |

3. Run its steps on the exported file, then in the real level under the heaviest fight.
4. Anything else, such as online play, translation or another genre: search [later](references/later.md) or [genres](references/later-genres.md) for its heading. Off unless the task names it.

## Output
One line per fault: `asset | sheet and step | expected | actual`. Unconfirmed names or numbers: `[UNVERIFIED]`.

## Constraints
- Never rename a bone, socket, channel, sound ID or save field without changing every user of it in the same change.
- Never swap a person's asset or visual graph for generated code unless asked.
- These are craft checks. `docs/INTEGRATION_CONTRACT.md` and the standards win, and `exams/modes.py` decides what blocks.
