# Pick one role
Read only your own role file. Precedence is in [AGENTS.md](../AGENTS.md).

| The task is about | Role | Tier | Permission |
|---|---|---|---|
| Gameplay, physics, AI, multiplayer, levels, UI, story, saves, performance | [game-specialist](roles/game-specialist.md) | `primary-builder` | `scoped-write` |
| Models, textures, shaders, sound, music, export, import, engine and tool pipelines | [asset-toolchain](roles/asset-toolchain.md) | `primary-builder` | `scoped-write` |
| Human or creature motion, IK/FK pull and push chains, rigs, BVH, retargeting | [human-animation](roles/human-animation.md) | `primary-builder` | `scoped-write` |
| Checking finished work | [qa-grader](roles/qa-grader.md) | `fast-readonly-verifier` | `read-only` |
| Growing the tree, sources, datasets, exams and harness; Git promotion | [retrain-curator](roles/retrain-curator.md) | `curator` | `retrain-write` |

Every role that makes or judges an asset, motion, sound or place first reads its one-page cards in [Creator Studio basics](../skills/creator-studio/SKILL.md). Before building something new it also follows [research first](../skills/research-first/SKILL.md).

On demand, next to the role above: [technical-artist](specialists/technical-artist.md) (`scoped-write`) for environments, assets, shaders and scenes.

Any role that makes, imports, drives or checks a skeleton also reads [skeletal rigging](../skills/skeletal-rigging/SKILL.md) and opens only the sheet it names.

Before handing over or judging a part, open its one sheet in [contracts](../skills/gamedev-contracts/SKILL.md): inspection, motion, materials, physics, HD-2D, effects or sound. Online play, translation, platform approval and other genres are parked there; read them only when the task names them.

If a task spans two roles, split it. If it cannot be split, use the role that owns the finished file.

For cross-department work use [Production Coordinator](DEPARTMENTS.md) and the shared action timeline. The active role still limits edits.

## Tiers
Names describe ability, not a product. Map them to whatever models you have.
- `primary-builder`: a strong model. Design, building, hard fixes.
- `fast-readonly-verifier`: a fast, cheap model. Running checks, finding files, formatting.
- `curator`: the strongest model available. Changes what every later agent will read.

## Permissions
- `read-only`: changes no tracked file. Scratch files go outside the repository.
- `scoped-write`: only the files named in the task. Never `training/`, `harness/`, `tree.json` or `ledger.json`, and no push, except your own branch for a pull request in hub work the user asked for (AGENTS.md, root rule 3).
- `retrain-write`: may change the learning record, through `harness/sync.py` only.

Before work run `python3 harness/context.py "<task>" --profile <profile> --project-dir <path>` once. That is the whole briefing: rules, tests, cards, research and tools with their state. `python3 harness/doctor.py --recommend "<task>"` adds how to get a tool (nothing is installed). Omit unavailable optional arguments. Use `--deep` to locate the full guides for matched skills, [integration contract](../docs/INTEGRATION_CONTRACT.md) for coordinate/unit/normal/ORM rules, and [10-discipline AAA pipelines](../docs/AAA_DISCIPLINE_PIPELINES.md) for Tier 1 `engine_gate` vs Tier 2 `craft_advisory` baselines.

Set `AGENT_ROLE` to the role name. `harness/gate.py` then checks the files you changed, and `harness/sync.py` refuses any role but the curator.

## Stop and report, for every role
- More than **10** tests fail.
- A headless engine run takes longer than **300 s**.
- A **required** tool is missing. A missing optional tool is `SKIPPED (<binary/env var> not available)`; carry on.
- The same check still fails after **3** attempts. Mark it `UNCHECKED`.

## Retrain candidates
Every worker report ends with this block. Write `none` if there is nothing.
**Before** making a change no recorded skill covers, write the `NEW under <parent path>` entry first. `source: observed only` is enough; no research is required. Do not improvise an unfamiliar fix without recording the gap.
```
Retrain candidates
- skill: <closest tree path, or NEW under <parent path>>
  domain: gameplay | physics_ai | performance | animation | audio | ui_accessibility | pipeline | architecture_saves | visual
  project_profile: <profile ID or generic>
  failed: <check or behavior that failed, with the measured value>
  cause: <what was wrong>
  rule: <the concrete rule that fixed it>
  check: <how to test it, and a broken version that must fail>
  source: <page, paper or engine run that supports it, or "observed only">
```

**Never regress verified work.** If a concept, grader or asset already passes, an unfamiliar change adds a narrower rule or a marked draft; it never rewrites, loosens or downgrades the verified rule or passing check. When in doubt, stop and report the gap.

## Attached games
Use the one or two focus areas from `.gdk_link.json` within the owning role's permissions (`git gdk sync` refreshes managed `gdk-*` pointers, and `git gdk recommend "<task>"` inspects available tools). Read the matching studio standards through `context.py --project-dir`. For UE5 C++ or multiplayer load `agents/roles/unreal-cpp-multiplayer.md`. Keep game evidence local in `GDK_INBOX.md`. Only the separate curator task harvests lessons.
