# Game Development Knowledge Hub • Master Blueprint

This is the operating guide for the portable game development knowledge hub. Start with the [command reference](../COMMANDS.md) for setup, verification and curator intake. Read [AGENTS.md](../AGENTS.md) for repository rules and the [studio charter](STUDIO_CHARTER.md) for production standards.

For procedural character work, see the [updated IK/FK pipeline](RIG_PIPELINE.md) for role handoffs, rig intake and verification.

Use the [production pipeline](PRODUCTION_PIPELINE.md) to coordinate departments and keep QA independent.

## 1. North Star

1. **Structured craft.** Select the relevant roles, engine overlay and style for each task. Keep universal rules independent of any single game. Put reusable project settings in `harness/profiles/<project>.json` and private creative decisions in the game.
2. **Deterministic verification.** Pair golden examples with broken twins. Require build evidence, applicable exams and a moving viewport review. Report unavailable checks as skipped or blocked.
3. **Free, local tools.** Prefer local MCP connections, native visual tools and verified free human-made assets. Preserve licenses and attribution. Keep paid dependencies and code-generated production art out of the workflow. Isolate synthetic QA fixtures.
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

The hub is the checkout containing [attach_game.py](../attach_game.py). The game is a separate Git root. Its tracked link carries settings and its local Git key `gameknowledge.hub` points to this machine's checkout. The ignored hub registry lists locally attached games. Reattach each clone. Preserve both the pointer and external Git directory of legacy games. Check actual paths before moving a game or initiating an engine conversion.

Keep drive letters, monitor placement, editor locations, private project names and version-specific launch preferences in local workstation notes. Never assume a particular machine or automatically convert a project. Direct graders at the active game root. Lab fixtures are for harness tests only.

## 4. Commands and learning

Use [COMMANDS.md](../COMMANDS.md) as the single command reference. It covers new games, reattachment, inbox migration, Git checks, context, delivery, harvesting and authorized review. The curator queue deduplicates proposed rules. Collection preserves source inboxes. A blocked project leaves the previous queue intact. Publishing and promotion require separate authorization.

## 5. Independent cold audit

For an independent review, start a fresh session at a recorded commit with only the repository location and the following brief. Record local changes separately. A second model family is optional.

> Act as an independent read-only systems auditor. Inspect tracked files, relevant local configuration and Git history without editing, committing, publishing or running mutating workflows. Respect sealed benchmarks and private material. Check documentation against implementation. Mark claims confirmed, contradicted or unverifiable. Cite paths, concrete evidence and failure modes. Use targeted searches and omit private details.
>
> Deliver a three-to-five-point executive verdict, a severity-ranked list of contradictions and broken workflows, a cut or merge list, a minimal rework plan and cold-start friction points. Cover portability, project boundaries, provenance, verification and the learning loop. Distinguish mandatory checks from manual review. Leave implementation decisions to the operator.
