# Game Development Knowledge Hub • Master Blueprint

This is the operating guide for the portable game development knowledge hub. Start with the [command reference](../COMMANDS.md) for setup, verification and curator intake. Read [AGENTS.md](../AGENTS.md) for repository rules and the [studio charter](STUDIO_CHARTER.md) for production standards.

For character and pipeline baselines, see the [updated IK/FK pipeline](RIG_PIPELINE.md), [MetaHuman and digital humans](METAHUMAN_AND_DIGITAL_HUMANS.md), the [10-discipline AAA baseline pipelines](AAA_DISCIPLINE_PIPELINES.md), and the single-source-of-truth [integration contract](INTEGRATION_CONTRACT.md).

Use the [production pipeline](PRODUCTION_PIPELINE.md) to coordinate departments and keep QA independent.

## 1. North Star

1. **Structured craft.** Select the relevant roles, engine overlay and `style_profile` (`photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, or `arcade_custom`) for each task. Keep universal rules independent of any single game. Put reusable project settings in `harness/profiles/<project>.json` and private creative decisions in the game.
2. **Deterministic, non-restrictive verification.** Pair golden examples with broken twins across 16 domain suites and four validation tiers (`tier0`..`tier3`). Separate Tier 1 `engine_gate` hard invariants (engine correctness, unit parity, linear data maps, license safety, save integrity, determinism) from non-blocking Tier 2 `craft_advisory` telemetry so stylized art, custom gravity and arcade feel are never blocked. Require build evidence, applicable exams and a moving viewport review. Report unavailable checks as skipped or blocked.
3. **Free, local tools (zero auto-install).** Prefer local MCP connections, native visual tools and verified free human-made assets from the 88-entry `harness/toolbox.json` registry (`git gdk recommend "<task>"` / `harness/doctor.py --recommend "<task>"`, strictly read-only with `auto_install: false`). Preserve licenses, commercial/non-commercial boundaries and AI-training guardrails (`harness/training_guard.py`). Keep paid dependencies and code-generated production art out of the workflow. Isolate synthetic QA fixtures.
4. **Independent repositories.** Keep assets, levels, gameplay code, style guides, trial logs and caches out of the hub. Each game has its own Git history. Use Git LFS for game binaries.
5. **Reviewed learning.** A lesson starts in a private game inbox. A curator collects it, checks scope and rights, tests a sanitized rule and submits it for review. Games receive matching verified rules on their next context lookup after the hub update reaches their machine.
6. **Close gaps.** Reproduce failures, diagnose the cause, test the repair and keep a regression. Record unresolved gaps explicitly. A worker who hits a task no recorded skill covers writes a new-skill candidate first (`NEW under <parent path>`, `source: observed only` is enough); no research is required. A game worker leaves observations in the game. A separate curator task changes the hub. An unfamiliar change never loosens or downgrades a concept, grader or asset that already passes.

## 2. Agent instructions

### Establish the task

Identify the game, branch, exact engine version, style, genre, perspective, implementation, one or two roles and one focused milestone. Read the game's `.gdk_link.json` and generate a scoped context pack. [Studio settings](../harness/studio.json) define supported identifiers. Follow [routing](../agents/ROUTING.md). UE5 C++, netcode or multiplayer work also uses the [Unreal overlay](../agents/roles/unreal-cpp-multiplayer.md).

### Work in small phases

1. Check Git and inspect the live project and level through one read-only MCP request before changing the engine. If disconnected, report the missing evidence. Preserve the actual EngineAssociation, project files and existing editor session.
2. Plan a low-load step. Rank risks as critical, high or medium. Check input, save integrity, navigation, collision, lighting, rendering cost and network authority where applicable. Obtain approval for the plan and cheap mockup before production.
3. Inventory the Content Browser or asset catalog. Decompose the reference into silhouette, scale, component IDs, materials, lighting and gaps. Assemble reusable prefabs or actors without overwriting sources. Compare the same camera angle and field of view.
4. Apply the [production cycle](STUDIO_CHARTER.md) for transforms, pivots, physics, mesh and UV quality, pixel density, sorting, masking and texture packing. Prefer 1K–2K textures, respect the target platform VRAM budget and limit compile threads. For C++ deliveries verify a clean build against the observed engine version.
5. Check movement, contacts, shadows and clipping under camera and light changes. Record the engine telemetry separately from the delivery manifest. Run the applicable graders and have an independent human compare the full sequence with the reference. A matching hash binds the evidence to a review. It cannot establish who created the evidence.
6. Log approved game results locally. Add one sanitized observation per line to ignored `GDK_INBOX.md`. For example, `- [engine:ue5] Import changed scale -> Check units before accepting the mesh`. Use universal, engine, style or profile scope matching the link. If no recorded concept covers a step, write that line or the report's `NEW under <parent path>` candidate before changing the step. Run the milestone hook and report pending harvest and blocked checks. Use final mode for release.

## 3. Workspace discovery

The hub is the checkout containing [gdk.py](../gdk.py) and [attach_game.py](../attach_game.py). The game is a separate Git root (typically outside the hub folder, such as `G:\Projects\<Game>`). Run `python "<hub>/gdk.py" setup` inside an existing game repo (or add `--init-git --scaffold` for a brand-new folder) to configure `.gdk_link.json`, local Git key `gameknowledge.hub`, permanent `git gdk` aliases (`sync`, `doctor`, `recommend`, `plan`, `task`, `review`, `finish`), and managed `gdk-*` agent/skill pointers. Re-run `git gdk sync` in a game or `python gdk.py sync-all --prune-missing` from the hub whenever the hub updates. Preserve both the pointer and external Git directory of legacy games. Check actual paths before moving a game or initiating an engine conversion.

Keep drive letters, monitor placement, editor locations (`harness/local-private/tool_paths.json`), custom Unreal GUIDs (`harness/local-private/engine_versions.json`), private project names and version-specific launch preferences in local untracked workstation files. Never assume a particular machine or automatically convert a project. Direct graders at the active game root. Lab fixtures are for harness tests only.

## 4. Commands and learning

Use [COMMANDS.md](../COMMANDS.md) as the single command reference. It covers turnkey project onboarding (`setup --init-git --scaffold`), `git gdk sync` / `doctor` / `recommend`, reattachment, inbox migration, Git checks, context, delivery, harvesting and authorized review. The curator queue deduplicates proposed rules. Collection preserves source inboxes. A blocked project leaves the previous queue intact. Publishing and promotion require separate authorization.

## 5. Independent cold audit

For an independent review, start a fresh session at a recorded commit with only the repository location and the following brief. Record local changes separately. A second model family is optional.

> Act as an independent read-only systems auditor. Inspect tracked files, relevant local configuration and Git history without editing, committing, publishing or running mutating workflows. Respect sealed benchmarks and private material. Check documentation against implementation. Mark claims confirmed, contradicted or unverifiable. Cite paths, concrete evidence and failure modes. Use targeted searches and omit private details.
>
> Deliver a three-to-five-point executive verdict, a severity-ranked list of contradictions and broken workflows, a cut or merge list, a minimal rework plan and cold-start friction points. Cover portability, project boundaries, provenance, verification and the learning loop. Distinguish mandatory checks from manual review. Leave implementation decisions to the operator.
