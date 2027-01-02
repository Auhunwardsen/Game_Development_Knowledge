# Game development pipeline with full-body IK/FK

Choosing FK, IK, capture, ragdoll or a skinning method: [Skeletal rigging](../skills/skeletal-rigging/SKILL.md).

Use this page to set up the harness, assign responsibility and check a character change. The [technical guide](../skills/human-animation/references/pull-push-ik.md) contains the equations, tuning table, native graph choices and five stress tests. The repository includes a numerical example. No character skeleton, engine asset or production graph is bundled as a finished integration.

## What the harness offers

| Stage | Owner | Result |
|---|---|---|
| Attach | Project maintainer | Engine version, local agent definitions, four skill packages, 14 specialties and private game inbox |
| Plan | Gameplay specialist | Contact events, root motion, independent target transforms and priorities |
| Map and solve | Human-animation acting as Principal Technical Animator and Rigging Architect | Rig mapping, reversible procedural branch and additive corrections |
| Integrate | Asset toolchain | One native execution order, tool versions, space conversions and export checks |
| Inspect | Technical artist | Twist volume, joint limits, mesh clearance, cloth and grip review |
| Verify | Independent QA grader and human reviewer | Repeatable checks, motion evidence and approval bound to the current revision |
| Learn | Curator, separately | Sanitized skill gaps reviewed with positive and negative fixtures before promotion |

These are responsibilities. The harness selects up to two active specialties per task. Your client determines which agents can run. Ask for the other reviews when their stage arrives.

## Start or upgrade

Extract the ZIP outside the game. Keep the hidden Git metadata. Use Git and Python 3.11+. From the game root, adjust the sibling path if needed.

```sh
python "../Game_Development_Knowledge/gdk.py" setup
git gdk catalog
git gdk hardware
```

Repeat setup from the new checkout to redirect an existing game. Original game instructions are preserved. Review any preserved agent pointers against the latest skill descriptions. Confirm the game's actual engine version, style and budgets. For a 3D game with a confirmed 8 GiB VRAM target the commands would be

```sh
git gdk setup --style 3d
git gdk hardware --vram-mib 8192
```

These values are examples. See [project setup](../COMMANDS.md#use-the-harness-in-a-game) for custom projects, other budgets and complete review commands.

## Supply character context

Create `gdk-rig.json` at the game root for the active rig. Replace every example with observed values. Use one short line per value. Omit `tool` when the linked engine and version are the actual solve host. Specify it for custom engines or a separate DCC. Keep private data out of shared files.

```json
{
  "tool": "Godot 4.4, SkeletonModifier3D",
  "skeleton": "Custom biped, pelvis, three spine joints, clavicles and two forearm twist helpers per side",
  "use_cases": "Keep both feet planted during crouch, then reach with the right hand",
  "existing_setup": "Locomotion AnimationTree with root motion, no existing procedural limb solve"
}
```

Inspect the actual rig with the owner before changing it. Missing fields are listed at task start and block independent sign-off. The harness cannot verify a written bone map against an absent model. If the project has multiple rigs, identify the active one explicitly and start a separate task for each mapping.

```sh
git gdk task "Full-body IK/FK pull and push chains with foot locking" --maker animator
```

The task prints the specialist, guide, private audit path and task ID. Default routing selects animation and adds FK/IK, contact detection, twist volume and the production standard to the audit. Use `--roles animation gameplay` for a gameplay handoff, or `--roles animation technical-art` for deformation review.

## Evaluate each frame

1. Cache the unmodified FK pose and independent controls. Capture contact transforms before body offsets.
2. Push the core within feasible plant limits. Compute all pull demands from the same cache and requested push.
3. Solve pelvis, spine and clavicles together. Resolve the final limb error with nonstretch two-bone IK and stable local poles.
4. Blend rotations once. Apply twist, then secondary motion. Keep outputs out of the next frame's FK inputs.
5. Measure contact error, clipping, stretch and solve time. Compare the bypass pose against the original.

## Close the task

The animator delivers the five sections in the technical guide. A reviewer runs extreme reach, crouch to sprint, half-turn, moving support and dual-grip impact tests on the actual character. Include worst frames, checks, timing and unresolved constraints. Never substitute the synthetic crouch example for a character test.

From the harness root, check the reference math with `python skills/human-animation/scripts/pull_push_ik.py` and `python -m unittest tests.test_pull_push`. From the game root, inspect `git gdk show ID`. Use the [independent QA workflow](../COMMANDS.md#independent-qa-and-completion) for skill verdicts, delivery telemetry, human approval, review and `git gdk finish ID`. A changed rig context requires fresh review. Report untested engine work as UNCHECKED.
