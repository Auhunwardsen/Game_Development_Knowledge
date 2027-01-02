# Studio charter

How work is planned, built, checked and learned from. [AGENTS.md](../AGENTS.md) holds the rules, [COMMANDS.md](../COMMANDS.md) the exact commands. This one guide replaces the former master blueprint and production pipeline.

## Principles

- **Two projects.** Each game lives in its own Git repository, with Git LFS for its binaries. Its assets, levels, code, style guide, logs and private choices stay there. This repository is reusable memory and checks. Its golden fixtures stay isolated.
- **Checks that do not restrict.** Hard checks (`engine_gate`) cover engine correctness, units, linear data maps, licenses, save integrity and determinism. Craft advice (`craft_advisory`) follows the game's `style_profile` (`photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, `arcade_custom`) and never blocks stylized art, custom gravity or arcade feel. Good examples are paired with broken twins.
- **Free and local.** Use native visual tools, local MCP connections, verified free human-made assets and the free tools in `harness/toolbox.json`. Nothing installs itself. No paid dependencies and no code-generated production art.
- **Evidence.** A check that could not run is reported as skipped or blocked. Approval by a person is never assumed.
- **Gaps get closed.** Reproduce a failure, find its cause, test the repair and keep a regression test. Work that no recorded skill covers starts with a `NEW under <parent path>` candidate (`source: observed only` is enough). An unfamiliar change never loosens or downgrades a concept, grader or asset that already passes. An unresolved gap needs an owner, a severity, a reproducible failure and the next check.

## Production cycle

1. Identify the active game, branch, exact engine, style, one or two roles and one milestone. Read the short context pack. UE5 C++, netcode and multiplayer also use the [Unreal overlay](../agents/roles/unreal-cpp-multiplayer.md). Verify the active scene and project over MCP with one read-only request before engine changes. If the bridge is missing, record BLOCKED. Restore it without inventing APIs or launching duplicate editors. Never invent an EngineAssociation, convert a project or overwrite project files without approval.
2. Plan one low-load task. Review unlisted risks by severity [CRITICAL], [HIGH], [MEDIUM]. Include data loss, save integrity, input conflicts, navigation holes, leaks, ghosting, memory spikes and multiplayer ownership when relevant. Wait for explicit approval of the plan and cheap mockup before production.
3. Inspect asset_catalog.json or the real Content Browser before mapping a reference, and query `git gdk recommend "<task>"` (`harness/doctor.py --recommend "<task>"`) to see installed and optional free tools. Record silhouette and scale, existing component IDs, finish, roughness and lighting differences, then missing pieces. Never invent paths. Require provenance, commercial/non-commercial eligibility and AI-training guardrails (`harness/training_guard.py` blocks MetaHuman, ActorCore, `UE-Only` and `NO-AI-TRAINING` sources from dataset ingestion, while Nov 2026+ Fab-claimed Quixel Megascans and CC0 sources are permitted; see [AAA_DISCIPLINE_PIPELINES.md](AAA_DISCIPLINE_PIPELINES.md) and [METAHUMAN_AND_DIGITAL_HUMANS.md](METAHUMAN_AND_DIGITAL_HUMANS.md)). Retain attribution. Stop if no free route exists.
4. Assemble reusable prefabs, Blueprints, Packed Level Actors or Geometry Nodes without modifying library sources. Vary material instances, trim, decals and positive transforms. Match reference camera FOV and angle. Inspect silhouette, scale, lighting and intersections in the matched view and again through a moving camera and changing lights.
5. Enforce the canonical coordinate, transform, pivot, MikkTSpace/normal, skinning (`<= 4` weights default), opaque/cutout/translucent hierarchy and linear ORM/BC5 packing contract in [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md) and [TECHNICAL_STANDARD.md](TECHNICAL_STANDARD.md). Use simplified convex hulls or merged 2D polygons (no per-tile boxes) and test moving contact across boundaries. Tune camera near planes (`0.1–0.3 m` where applicable), offset decals, fade foreground obstructions and retest near/far clipping. Prefer `1K–2K` textures with `1–2` material slots, measure peak VRAM against the target platform budget, keep particle counts, update rates and compile workers low, and enable Lumen, ray tracing or virtual shadow maps only when requested.
6. Use applicable exams (`--mode engine_gate` for hard invariants and `--mode craft_advisory` for craft guidance), independent broken twins, a clean target build and live evidence. Run the skill audit and the delivery grader for the phase. Record gaps as BLOCKED, including missing human approval. Diagnose, adapt, restore and add a reusable regression for every confirmed gap. No placeholder logic or guessed nodes. Log project results only in the game's trial log with permission.

## Work that spans departments

The [department catalog](../agents/DEPARTMENTS.md) has ten departments and 64 specialist profiles. They describe work and evidence. They are not 64 agents, and a single agent can follow the whole plan. `git gdk plan "request"` is read-only: it starts nobody, changes no permissions and certifies nothing.

| Stage | Responsibility | Output |
|---|---|---|
| Intent | Game Director | Player goal, approval, scope, constraints and success criteria |
| Planning | Production Coordinator | Departments, selected profiles, shared event order, primary skill and handoffs |
| Implementation | Assigned directors and worker roles | Changes scoped to the game and repeatable checks |
| Integration | Technical Director and relevant specialists | Replay against agreed events, units, ownership and budgets |
| Verification | QA Director and independent reviewer | Skill verdicts, success and cancellation evidence, revision-bound sign-off |
| Learning | Knowledge Curator in the hub | Sanitized candidates reviewed with tests before promotion |

Example, a two-handed attack. Agree on a stable action ID, start time and authoritative state owner before editing.

| Phase | Handoff and check |
|---|---|
| Intent and anticipation | Gameplay accepts or rejects input and stamina use. Animation starts the authored pose. AI reads the same telegraph. |
| Active | Rigging maintains hand contacts. Physics sweeps the active interval. VFX follows the actual animated motion. |
| Contact or miss | Resolve the outcome once per eligible target. Preserve a miss without phantom damage or contact cues. |
| Feedback | Sound, camera and effects consume the same outcome ID. Respect accessibility settings and surface data. |
| Recovery or cancellation | Close hit windows, release locks as authored and clear transient effects. Replaying a cancelled action must never award a late hit. |
| Independent replay | Compare event order, disagreement between peers, worst frame cost, grip drift and clipping. Keep evidence for normal, missed and interrupted runs. |

Attack tasks include gameplay combat, attack coherence and body mechanics checks. A two-handed attack also includes FK/IK, contact and twist checks ([rig pipeline](RIG_PIPELINE.md)). The reviewer adds `--integration` with the observed event order on success and cancellation. Records show that evidence was supplied. They cannot prove who reviewed it or that it is true.

## How lessons reach the next game

1. A game writes sanitized observations: in `LESSONS.md` with [the one command](../COMMANDS.md#give-a-game-the-brain), or on [the old link](OLD_GAME_LINK.md) as `- [scope] observation -> rule` lines in its ignored `GDK_INBOX.md`. The scope is universal, engine:NAME, style:NAME or profile:NAME. Private details, source files and raw requests stay in the game.
2. At milestones the retrain-curator runs `python harvest_lessons.py`. It refreshes the ignored HARVEST_QUEUE.md and preserves the sources. Correct blocked entries in the game before retrying. Review applicability and rights.
3. On a curator branch started through harness/sync.py, write a focused test class in tests/test_NAME.py. Declare verified_rule = ('scope', 'exact sanitized rule') on it. Its test_golden must accept the intended behavior and test_broken_twin must reject the precise regression. Review the pairing independently, then run `python harvest_lessons.py --promote ID --rule "sanitized rule" --suite tests.test_NAME.ClassName`. Inspect the diff, run the gates and use sync.py review and a PR.
4. After promotion, a game gets the verified rules that match its scope with its next update. A changed proof blocks a rule until it is verified again. Tasks already started keep the knowledge they started with.

Cloud practice uses isolated synthetic QA fixtures and reviewed tasks. It has no permission to read private games or generate production assets. Research suggestions stay provisional.

## Motion evidence

For games using `git gdk`, set the target before starting a milestone or visual task. Run `git gdk hardware --vram-mib N` with the agreed target. The delivery grader reads `gdk-budget.json`, includes it in approval evidence, and checks any configured FPS floor, RAM ceiling and C++ build worker limit. Legacy standalone deliveries without a configured VRAM target retain their original 10 GiB ceiling. The new completion workflow requires an explicit target. Changing the budget requires fresh review.

Run python exams/studio/grade_delivery.py --project-dir PATH on an actual capture set. A full project doctor also checks delivery.json when present. Missing evidence never means approval. The test fixture in tests/test_studio.py documents the file schema. Do not reuse fixture imagery as evidence.

- asset_catalog.json maps each referenced component ID to human_made, license, source and rights file paths inside the game, plus attribution for CC-BY. Verify the actual provenance independently.
- delivery.json stores assets, peak_vram_gb, scale, rotation, collision, applicable material and atlas measurements and chronological frames. Each frame records seconds, camera_xyz, light_xyz and a capture path. Supply three or more distinct images from one continuous live sequence. C++ submissions include a build_log path to a JSON summary of exit_code, warnings, errors, version, target and thread_cap.
- Set `telemetry` in delivery.json to a separate game-relative JSON file exported from the capture session. Provide an array in frame order, one entry per capture. Each entry includes numeric `seconds`, three-number arrays `camera_xyz` and `light_xyz`, positive `vram_gb` and lowercase `capture_sha256` of the original image file bytes. Use the highest sampled VRAM for `peak_vram_gb`. Retain the original profiler trace for manual review. The grader checks agreement and includes telemetry in the approval hash. It cannot authenticate the exporter or detect peaks between samples. Recapture older submissions without telemetry before seeking fresh approval.
- Capture variation is a minimum evidence check. It cannot establish good motion or prove reported scene metadata. An independent human reviews the complete moving sequence and reference comparison before recording status approved, human true, reviewer and the exact emitted asset_hash in delivery_approval.json. Changes invalidate approval.

## Independent cold audit

For an independent review, start a fresh session at a recorded commit with only the repository location and the following brief. Record local changes separately. A second model family is optional.

> Act as an independent read-only systems auditor. Inspect tracked files, relevant local configuration and Git history without editing, committing, publishing or running mutating workflows. Respect sealed benchmarks and private material. Check documentation against implementation. Mark claims confirmed, contradicted or unverifiable. Cite paths, concrete evidence and failure modes. Use targeted searches and omit private details.
>
> Deliver a three-to-five-point executive verdict, a severity-ranked list of contradictions and broken workflows, a cut or merge list, a minimal rework plan and cold-start friction points. Cover portability, project boundaries, provenance, verification and the learning loop. Distinguish mandatory checks from manual review. Leave implementation decisions to the operator.
