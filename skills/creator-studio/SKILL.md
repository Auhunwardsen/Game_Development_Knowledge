---
name: creator-studio
description: Basic steps for every part of Creator Studio, in order, with the check that catches each common fault. Use before building or changing a model, rig, animation, held prop, material, effect, light, sound, level, interface or export.
---

# Creator Studio basics

One short card per area. Read only the cards your task needs.

| Workspace | Card |
|---|---|
| Anything new | [real world](references/real-world.md), before the others |
| Scene Builder, Model & Part Inspector, Image & Capture | [model](references/model.md); for people add [body](references/body.md) |
| Skeleton Rig | [rig](references/rig.md) |
| Clip Animator, Motion Capture | [animate](references/animate.md); then [human motion](references/human-motion.md) or [creatures](references/creatures.md) |
| Anything held or moved | [props](references/props.md); to fight with it add [weapons](references/weapons.md) |
| Magic, powers, shape changes | [abilities](references/abilities.md) |
| Chains, cloth, hair, anything that hangs | [loose parts](references/loose-parts.md) |
| Any game or fight camera | [camera](references/camera.md) |
| Effects, Lighting, Texture Painter, Sprite & Palette | [look](references/look.md) |
| SFX Builder, Audio Mixer | [audio](references/audio.md) |
| Level & Arena, Narrative Studio | [world](references/world.md) |
| Asset Exchange, GUI Designer, Validate & Export | [ship](references/ship.md) |

## Every time
1. **Reference.** Find real pictures or film and measure them. Write down size, proportion, material, weight and timing.
2. **Order.** Shape, rig, body motion, props, look, sound. Never cover a fault with a later step.
3. **Gate.** Run the card's checks before the next step. One fail sends you back.
4. **Look.** View front, side and game camera, still and at full speed. Passing checks have hidden bad motion.
5. **Show** a rough version and wait for approval before polishing.

Tags: **[D]** documented in a linked source, **[T]** measured in this repository, **[S]** starting value, not proven.

## Changing a card
Cards are stable. Fixing one asset is not a reason to edit them. Change one only when all three hold:
1. The discovery prevents a fault people can see, on any project.
2. It was seen on two different assets, or the user said it.
3. No line already covers it.

Then **replace** or sharpen a line, stay under the word limit, and run `python3 skills/creator-studio/scripts/cards.py record` (`--help` lists what it needs). Tests fail on any unrecorded change. The user approves it by merging.

Everything smaller goes elsewhere: a new technical aspect is a row in `docs/TECHNICAL_STANDARD_ADDITIONS.md`, a game's own finding goes in its `GDK_INBOX.md`.
