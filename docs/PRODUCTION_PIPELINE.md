# Game Knowledge production pipeline

The Production Coordinator plans a task from the linked game's settings. It selects relevant departments and specialist checks while keeping one or two active studio specialties. A single coding agent can follow the plan. Clients with native delegation can use the same handoffs when the user requests delegation. Planning does not launch workers, change permissions or certify the game.

## Install or update

1. Keep the hub checkout in its own folder outside your game repositories. Keep the hidden Git metadata, and preserve previous checkouts and any local changes until you have verified an upgrade.
2. In your game's Git root, use Git and Python 3.11+ to run the setup command below (adjust the path to your hub checkout; on Unix use `python3` if needed). For a brand-new folder without Git, add `--init-git --scaffold` to initialize Git, engine `.gitignore` rules (plus Unreal `Content/` and `Config/` when `--engine ue5`), and a starter `STYLE_GUIDE.md`. Custom Unreal source/launcher GUIDs resolve automatically from `harness/local-private/engine_versions.json`.
3. Inspect generated files before committing. Setup preserves existing custom `AGENTS.md` / `STYLE_GUIDE.md` files (use `--refresh-agents` only if you want managed instruction headers refreshed) and updates all `gdk-*` agent/skill pointers. Whenever you pull new hub updates later, run `git gdk sync` inside the game or `python gdk.py sync-all --prune-missing` from the hub. Reload your coding client.

```sh
python "../Game_Development_Knowledge/gdk.py" setup
git gdk catalog
git gdk recommend "Create a two-handed sword attack"
git gdk doctor
git gdk hardware
git gdk plan "Create a two-handed sword attack"
```

Both `plan` and `recommend` are strictly read-only (`recommend` never downloads or installs tools). No local or global install is needed to preview from the hub itself with `python gdk.py plan "Create a two-handed sword attack"`.

## How work moves between departments

| Stage | Responsibility | Output |
|---|---|---|
| Intent | Game Director | Player goal, approval, scope, constraints and success criteria |
| Planning | Production Coordinator | Departments, selected profiles, shared event order, primary skill and handoffs |
| Implementation | Assigned directors and worker roles | Changes scoped to the game and repeatable checks |
| Integration | Technical Director and relevant specialists | Replay against agreed events, units, ownership and budgets |
| Verification | QA Director and independent reviewer | Skill verdicts, success and cancellation evidence, revision-bound sign-off |
| Learning | Knowledge Curator in the hub | Sanitized candidates reviewed with tests before promotion |

The [department catalog](../agents/DEPARTMENTS.md) defines ten departments and 64 specialist profiles. Nine game-facing director definitions and the coordinator are generated for supported clients. The Knowledge Curator stays in the hub. Profiles describe specific work and evidence, and reuse the four skill packages. They are not 64 concurrent agents. The original [worker roles](../agents/ROUTING.md) retain their permissions. Native discovery depends on the client and its settings.

## Example handoff

For the two-handed attack, agree on a stable action ID, start time and authoritative state owner before editing. Use the [integration contract](INTEGRATION_CONTRACT.md) throughout. No fixed engine, personal path or animation duration is assumed.

| Phase | Hand-off and verification |
|---|---|
| Intent and anticipation | Gameplay accepts or rejects input and stamina use. Animation starts the authored pose. AI reads the same telegraph. |
| Active | Rigging maintains hand contacts. Physics sweeps the active interval. VFX follows the actual animated motion. |
| Contact or miss | Resolve the outcome once per eligible target. Preserve a miss without phantom damage or contact cues. |
| Feedback | Sound, camera and effects consume the same outcome ID. Respect accessibility settings and surface data. |
| Recovery or cancellation | Close hit windows, release locks as authored and clear transient effects. Replaying a cancelled action must never award a late hit. |
| Independent replay | Compare event order, disagreement between peers, worst frame cost, grip drift and clipping. Keep evidence for normal, missed and interrupted runs. |

Follow the [IK/FK pipeline](RIG_PIPELINE.md) for skeleton mapping and motion evidence, [MetaHuman and digital humans](METAHUMAN_AND_DIGITAL_HUMANS.md) for UE 5.6–5.9 characters, Mutable wardrobe anti-clipping and CC0 `MPFB2`/`CharMorph` rigs, and the [10-discipline AAA baseline pipelines](AAA_DISCIPLINE_PIPELINES.md) for Tier 1 `engine_gate` vs Tier 2 `craft_advisory` checks. Attack tasks include gameplay combat, attack coherence and body mechanics checks. A two-handed attack also includes FK/IK, contact and twist checks. Configure the target budget and character context before production.

## Task and review

```sh
git gdk task "Create a two-handed sword attack" --maker gameplay-builder
git gdk show ID
```

Replace ID with the returned task ID. The plan is saved with the private task record. Review keyword-based selections before starting. Use `--roles` to override primary specialties and `--only` to declare the full relevant audit scope. Required rig and attack checks still apply. Use `--milestone` for all skills. Follow [the commands guide](../COMMANDS.md) for grading, budget evidence, human approval and clean checkout requirements.

For multi-department work, the independent reviewer supplies `--integration` alongside the normal review fields. Replace the example text with actual observations and a reproducible check. Existing tasks without plans retain their previous workflow.

```sh
git gdk review ID --reviewer qa-reviewer --check "Replay the recorded attack fixtures" --evidence "Report actual measured outcomes here" --integration "Describe observed event order on success and cancellation"
git gdk finish ID
```

Only report completion when the finish check succeeds. Local records verify that evidence was supplied. They cannot verify the reviewer's identity or the truth of the observation. Changed commits, audits or task metadata require fresh review. Report missing expertise using `--gap` and review sanitized lessons separately from game work.

## How learning reaches the next game

1. The coordinator selects people or profiles. Actual knowledge retrieval happens in `git gdk task`, not the read-only plan. All participating specialists should use that same task context.
2. A missing match opens a private gap. If a match misses the requirement, start the task with `--gap`. Inspect it with `git gdk gap ID`, then use `git gdk gap ID --rule "Sanitized reusable observation"` to queue an engine-scoped candidate. For a different scope use the documented inbox format. Keep raw requests, source files and private names in the game.
3. The curator explicitly collects private inboxes at a milestone. A candidate stays out of production until its scope and wording are reviewed and a matching positive test and broken case both pass. See [curator commands](../COMMANDS.md) and the [studio charter](STUDIO_CHARTER.md#attachment-and-review).
4. After promotion the next task using that hub inherits the verified rule if its scope matches. Universal rules reach all linked games. Other rules match engine, style or optional profile. A changed proof blocks retrieval until reverified. Start a new task after coverage changes. Old tasks remain snapshots.
5. Multiple games can share one local Git checkout. Their private queues never need to become public. Keep using the same checkout for updates. If moving to another checkout, preserve the old one, transfer reviewed commits through Git and re-run setup for each game so the new private registry can find its inbox. A ZIP is a snapshot. It cannot sync across devices, run a schedule, or change model weights.
