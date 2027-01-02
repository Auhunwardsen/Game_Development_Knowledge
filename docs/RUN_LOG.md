# Run log
Newest first. One entry per rerun, including runs that found nothing.

## 2026-12-28, game links and scoped learning
- A private game inbox supplied one reusable hook-location rule. A separate Git directory passed. A redirect to shared hooks was rejected and its contents preserved. Harvesting again returned zero pending entries and project context loaded the rule.
- Independent review caught stale hook paths, unrelated suite selection, cache traversal and incomplete final evidence. Added regression cases and kept five permission roles plus the Unreal overlay. The first cloud run failed the old five-file assertion. The updated role test and all ten gate checks passed locally.
- No live game motion or clean engine build certified. Check permissions, inventory, target hardware and approval on each game.

## 2026-12-28, independent review after merge
- PR 17 passed 103 tests, nine gates and 11 live fixtures on run 52381487973. Exact ID choices resolved 90 concept and 86 reference lookups at interactive limits. Learned weights scored 26 of 28 versus 24 baseline. The comparison did not qualify for adoption.
- An independent review found branch rollback, conflicting approval flags, worker queue and regression classification gaps. The follow-up tests cover these paths. All 198 drill suffixes map to a domain.
- Remaining limits include optional software, engine testing and human review. Confirm the next scheduled run independently from manual dispatch.

## 2026-12-28, milestone hooks and registry
- Disposable Windows Git tests passed for ordinary work, checked milestones, final and release, preserved hooks, missing targets and a detached worker with a simulated doctor. WIP took 0.172 seconds in one run.
- The registry checks installation separately from catalog status. Check local paths and runtime compatibility before relying on any tool. A version query cannot prove engine compatibility.
- Review cloud CI for the complete gate and live fixture results. Real game approval remains separate.

## 2026-12-28, twice-daily verification
- Review branch 4c9a56e passed unit tests, gate and fresh practice on GitHub Actions run 52376837342. Nine generated exams and scene checks supplement the concept drills.
- Two award studies informed original interaction tests. See docs/PRACTICE.md for sources and limits. No new rule promoted.
- Next evidence needed includes UE 5.9 runtime results, device feedback and independent play review. The hosted runner lacks the editor and a project.

## 2026-12-28, world, level and battle area design (user request)
- Twelve sources from developers and critics became `docs/WORLD_LEVEL_BATTLE_DESIGN.md`, and the user's template became `docs/ENVIRONMENT_BRIEF.md`. The sources were read through page summaries; most are experience, not studies.
- Tree version 18, 5 more skills (13 in this version). Two have a check: `tools/battle_area.py` finds blocked attack paths and cameras in a layout, and fighters that do not separate in gray in a picture. Three about meaning stay drafts: the place's job in the fight, story in the place, hero props against clutter.
- First real picture: in one boss fight screenshot with a hand-made mask the fighters passed (76% of the outline separates), but about two thirds of the brightest spots were off the fighters, on lamps, windows, candles and wet ground. The layout check then ran on three real block-outs. It passed one where a hanging stone cut into its post, so it now also reports props that go into each other.
- Not a full curator run: no drills, exam rounds or examples. `learned/latest` was not moved.
- Next: show the three drafts to players.

## 2026-12-28, mandatory skill check (user request)
- All 844 skills were judged against one real boss fight. 318 matter to it, 75 of those are gaps and 163 were never checked. The rules existed; nothing forced anyone to look at them.
- New: `tools/skill_gate.py` and rule 9 in AGENTS.md. A skill without a verdict, a pass without evidence, or a maker passing their own work stops the work.
- Tree version 18, 8 new skills. Five come from failures in that fight: parts that float, surfaces on one plane, attacks that sound alike, text lost in front of lights, skills nobody looked at. The sixth, at the user's request, follows an attack from its starting point to its end (`docs/ATTACK_COHESION.md`, `tools/attack_chain.py`). `lab/scene_checks.py` runs each the right and the wrong way; all cases are simulated.
- The sound skill stays a draft: the check measures difference, and no listener has tried it yet.
- First real use: a 96-frame two-handed swing passed all seven links and was rejected by the user, because it ignored collision and physics. Measured faults: the body rose 11 cm in a frame with nothing pushing it, the blade tip reached 56 m/s and stopped dead, and the target hardly moved. The tool now also checks overlap, footing, balance, gravity, weight and the target's reaction, asks for both hands and all loose cloth, and refuses to finish without that data. Eighth new skill: `attack-obeys-the-body`.
- The user's technical artist standard is in `docs/TECHNICAL_STANDARD.md` with a role in `roles/`; 14 places were adjusted at the user's request after checking engine documentation (Source 2 normal maps are +Y, not -Y). The user's standing rules for all game work are in `docs/PRODUCTION_STANDARD.md`. 21 additions found by audits are in a file of their own and wait for the user's review. The gate asks for a verdict on every point and for new aspects at the end.
- Large terrain, from an article the user shared: 8 sources, `docs/LARGE_TERRAIN.md` on when each method is worth using, and a seventh skill on snapping and morphing detail rings. Methods were compared from their sources, not measured here.
- Known risk, not fixed: `harness/sync.py` with any unknown argument, even `--help`, starts a real finish run.
- Not a full curator run: no drills, exam rounds or examples. `learned/latest` was not moved.
- Next: everyday search words for the 8 new skills, which need the sealed measurement first; the sound rule with a listener; the support check on a real exported scene.

## 2026-12-27, Windows portability and evidence refresh
- Base 172d73c. Fixed Windows audio metering, filename fixtures, path classification and test environment isolation. Symlink checks require Windows link privileges or a Linux filesystem.
- Eight new briefs (202612280 through 202612287) on Blender 5.3.1 and Godot 4.8. Fingerprint 5b2f50f2f9e06d2d passed 7,880 of 7,880 checks and caught 5,824 of 5,824 faults.
- Windows seed 433420095 passed all 908 offline checks. Linux optional checks passed 18 and skipped 16. Unreal Editor was unavailable.
- The evidence runner now regenerates the concept and scope guides. Next, validate the Unreal integration in a configured editor.

## 2026-12-27, morning scheduled run
- Batch 0016. Sources: 58 new over 16 tree branches, 547 in total, 7 leads, 99 of 100 web calls, 11 older ones read again.
- Concepts: 77 updated, at least 2 per tree branch, 49 drafts settled, 8 new skills (tree version 17). 711 of 844 skills verified, 133 drafts.
- Godot is available again without GitHub: Ubuntu's archive carries 4.7.2 (`lab/godot_from_ubuntu.sh`). All engine checks pass on both physics engines, and the adopted movement predictor with its third network now runs there, at most 0.04 mm from the training code.
- Drills: 14 new, 198 in total, ten clean rounds. Two failed a rare case first, because their samples were too small; limits unchanged.
- Exams: new area `story_ops`, a branching story and a play log, 11 checks and 12 broken twins. Counted round on seeds 1391-1398: 7,856 of 7,856 passed, 5,752 of 5,752 faults caught. A first round (1381-1388) was repeated because the new grader crashed on a junk file. Real programs: 32 PASS, 0 FAIL, 2 SKIPPED. Blind pictures: 12 of 12.
- Real files: new `lab/capture_checks.py`, 5 checks on recordings and stems. Its first crash test was too easy and passed the wrong way; killing the recorder showed that plain MP4 keeps nothing.
- Training: rounds 15 and 16 ask how far off a prediction may be. Both refused: better than the simple rule on 12 of 17 and 13 of 18 styles, but up to 39% and 18% worse on others. Updates and seeds are at a plateau.
- Examples: 324 added, 15,987 in total (2.07%), twelve Python packages as new sources. The 27 GitHub sources were not refreshed.
- Harness: finder retrained and adopted. Everyday words for 59 more skills and one new rule: 25 to 30 of 44 sealed requests, none lost, adopted; the author of the requests also wrote the words, so part of it may be memory. Exact values 37 of 40 from memory, 40 of 40 with the finder. Five new candidate lessons.
- Corrected rules: three holds at all times when climbing; 440 problems, not 440 reports.
- Looked for missing skills in all 18 tree branches through drafts and new sources; new ones came in testing, audio, geometry, performance, multiplayer, story, tools and research. Nothing new was found in the others.
- The first two promotions were refused: one test of the loop runner hangs when the checks are started in the background, because Ctrl-C is then ignored. The test now resets it, and `harness/sync.py` names the test that failed.
- Shortfalls: see the batch. Next: everyday requests from real users; fresh movement styles for the radius model; exam checks for production and toolchains; the 133 drafts.

## 2026-12-27, wave E: mesh intake and high to low baking (user request)
- New rules: `ingestion.json`, `detail_maps.schema.json`; the critic rubrics got 3 questions (no reviewer has used them yet). New tools: `ingest_mesh.py`, `bake_high_to_low.py`. New grader: `grade_bake_fidelity.py`.
- Saving data maps: with the Non-Color tag every way of saving was exact; with a wrong tag `save_render` moved values by up to 131 of 255. The baker checks the tag and reads each map back.
- Two real 1024 px bakes from our own dense meshes, a ribbed panel and the grenade: no missed rays, all checks pass. Still visible: small dashes under the grenade's yellow band, sparkles where paint chips meet steep louver edges.
- The first large sweep found 3 misses of one planted fault in 738 briefs: the grader tested too few points. Fixed; the three seeds and 414 further briefs were clean.
- Waves D, E and F together: 40,000 random old requests gave the same output; 7,000 fresh briefs for the three D and F areas were clean. Exams: 7,768 of 7,768 on seeds 1371-1378, 5,656 of 5,656 faults caught.
- Not proven: artist-made sculpts, rigged input (refused), any engine reading the detail maps, curvature maps.
- 7 candidate lessons. No training, no new sources, tree unchanged.

## 2026-12-26, waves D and F: hardware budgets and reference intake (user request)
- New rules: `optimization.json`, `reference_intake.json`, `reference_manifest.schema.json`; request keys `hardware` and `shipping`. 3,000 random old requests gave the same output.
- New graders: `grade_vram_compression`, `grade_runtime_budgets`, `grade_reference_pack`. New tools: `optimize_asset.py`, `curate_references.py`. Smoke check of 200 briefs per area only; the large sweep and the counted round come with wave E.
- Our golden grenade, rifle and truck are over their texture budgets as PNG sources (16, 64, 64 MB) and fail shipping mode. BC7 would bring them inside (estimates from file data, no engine). They stay as they are.
- Not proven: real KTX2 encoding (no official package installs here), frame rate, real memory, sharpness limits on real photos, that a picture's angle label is true.
- 5 candidate lessons. No training, tree unchanged.
- Next: high to low baking.

## 2026-12-26, evening scheduled run
- Batch 0015. Sources: 53 new over 14 tree branches, 489 in total, 10 leads, all 100 web calls used, 12 older ones read again. Seven pages first taken for new were already in the ledger.
- Concepts: 69 updated, at least 2 per tree branch, and 7 new skills (tree version 16). 654 of 836 skills verified, 182 drafts.
- Drills: 27 new, 184 in total, eleven clean rounds. Point tracking failed first: the average of checked points is still wrong, the median is right; the rule was corrected.
- Real files: new `lab/file_checks.py`, 5 checks, all hold and each wrong way fails. Our rule "30% longer covers most languages" was wrong for short labels and is corrected.
- Exams: practice round on seeds 1361-1368 without Godot, 4,432 of 4,432 passed and 3,488 of 3,488 broken twins caught. Not counted: Godot could not be installed, so no exam code was changed. Real programs: 19 PASS, 0 FAIL, 15 SKIPPED. Blind pictures: 12 of 12.
- Training: round 13 refused (fast smooth curves up to 1.5% worse). Round 14 adopted: a third network answers only for rough movement, 1 to 2% better there and unchanged elsewhere, confirmed on fresh seeds. Updates and seeds are at a plateau. Not in the Godot script yet.
- Examples: 322 added, 15,663 in total (2.10%), twelve Python packages as new sources, two of them Unreal tools. The 27 GitHub sources were not refreshed.
- Harness: everyday words for 455 more skills, 13 to 21 of 40 sealed requests, none lost, adopted. `check-low-long-thumps` adopted (1,575 to 1,600 of 1,600). Six new candidate lessons.
- Looked for missing skills in all 18 tree branches through the drafts and the new sources; new ones came in worlds, NPCs, gameplay and research. Nothing new was found in the others.
- Merged with waves B and C, which were pushed while this ran; both sides kept. Their label rule asks for about 35% extra room; measured here, labels up to 10 letters need twice the width.
- Shortfalls: see the batch. Next: bring that label rule in line; a run that may fetch Godot, to port the new predictor and add exam checks for story, interfaces and production; everyday requests from real users; a straight-line choice for dashes in the predictor.

## 2026-12-26, waves B and C: 2D, interface, movement, cameras, audio systems, feel, AI, economy, netcode (user request)
- New rules: `2d_art.json`, `camera.json`, `ai_nav.json`, `economy_persistence.json`, `netcode.json`; more in `ui.json`, `animation.json`, `audio.json`, `gameplay.json`. 103 new fields; 50,000 random old requests gave the same output.
- Seven new graders: `grade_2d_ui`, `grade_locomotion_camera`, `grade_audio_systems`, `grade_game_feel`, `grade_ai_contracts`, `grade_economy_save`, `grade_netcode_contracts`. About 13,000 fresh briefs before the counted round found one chance failure (a palette with the same color twice), fixed.
- They read neutral JSON, pictures and sound. Bank files of audio middleware and engine files are "not checkable", never a pass. A pass proves the declared numbers fit together, not that the game is fun, fair or fast.
- Corrected in the plan: the camera probe was too small for its near clip; a fixed history margin is too short at low snapshot rates.
- Known limits: very short labels can need far more than 35% extra room; a file can declare its own small network delay; voices in the tests are synthetic; no real font, atlas or recording was tested.
- Exams: 6,768 of 6,768 on seeds 1361-1368, 4,976 of 4,976 faults caught. 4 candidate lessons. No training, no new sources, tree unchanged.
- Next: optimization with reference intake, then high to low baking.

## 2026-12-26, wave A: characters, level pieces, scene light (user request)
- New rules: `characters.json` (52 face shapes with Apple's names, hair, cloth), `environments.json` (grid kits, foliage, terrain, decals, broken pieces), `rendering.json` (lightmap, tone mapping, exposure, probes, shadows, distant groups).
- New graders: `exams/grade_character_rig.py`, `exams/grade_environment_kit.py`, `exams/grade_scene_budget.py`, 13 good kinds and 88 broken twins. About 2,900 fresh briefs without a miss before the counted round.
- Fixed in our own code: `exams/glb.py` ignored sparse accessors, the way Blender stores face shapes by default.
- Differences from the request: kit walls keep their line, not their face, on the grid; terrain sizes are per profile, because engines disagree; faces cannot be part of a Nanite mesh; `COLOR_0` carries one meaning per mesh.
- A pass on scene settings proves the declaration, not the look. No artist-made character, tree or terrain was tested. Not graded and said so: strand hair budgets, cloth motion, eye aim, impostors, erosion, scattering, debris.
- Known limitation for a later polish pass: one name matches one rule per file, so "robot with cape" keeps a human face unless overridden.
- Exams: 4,472 of 4,472 on seeds 1351-1358, 3,528 of 3,528 faults caught. 5 candidate lessons. No training, no new sources, tree unchanged.
- Next: 2D and interface, movement and cameras, audio systems, game feel, AI, economy and saves, netcode in one wave.

## 2026-12-26, reality alignment and reference briefs (user request)
- `harness/ontologies/reality_alignment.json`: archetypes for 8 disciplines, chosen per part, sound and clip. `"reality": "toy"` changes all of them; a toy style alone changes the look only. `reference_brief` adds real dimensions and must-have traits; a size that does not fit is refused.
- `tools/material_library.py`: texture breakup in meters instead of a share of the model, dirt from below, dust on top, cavities, separate tread, sidewall and hub. `tools/contact_sheet.py`: eye level for large things, tabletop view for small ones.
- `exams/grade_audio_realism.py`: shape of shots, reloads, engine ramps and bird calls. `harness/critic_rubrics.json` with 43 questions and `tools/review_record.py`; no review has been run.
- Proof in `lab/lookdev/`: truck at 2048 px, grenade and toy truck at 1024 px pass every material check. The truck no longer looks like a miniature; its panels are still plain, because chips and grain do not fit its texture and are listed for the engine.
- Audio limits rest on synthetic sounds. Known wrong passes: a music box as a bird, decaying pink noise as a shot in 4 of 200. The golden rifle shot passes; the other four golden sounds are not graded.
- One check passed on a single click in 4 of 953 briefs; fixed before the counted round.
- Exams: 2,648 of 2,648 on seeds 1341-1348, 2,824 of 2,824 faults caught. 6 candidate lessons. No training, no new sources, tree unchanged.
- Next: characters, environment kits and scene lighting.

## 2026-12-26, UV, LOD chain and bend topology graders (user request)
- `exams/grade_uv_forensics.py` (padding, overlap, stretch, density), `exams/grade_lod_chain.py` (levels, triangles, bounds, outline, slots) and `exams/grade_deformation_topology.py` (loops, quads, poles, pinching, pose test, optional `.obj` cage). Limits come from `harness/ontologies/geometry.json` per genre and kind.
- Golden and re-textured shooter files: all UV checks pass. Two misses stay open: the rifle keeps 16% at its last LOD step (35 to 60% asked), and the truck loses 10% of its bounds at LOD2 because the aerial is gone. Report: `lab/report_mesh_forensics.json`.
- Differences from the request: n-gons cannot be seen in a `.glb`, so they need the source mesh beside it, otherwise "not checkable"; poles are counted after the quads are rebuilt; exact shared charts are allowed and reported.
- Checked twice: a near-limit outline score is measured again at a higher resolution. Separate code gave the same verdict for the rifle.
- Bend limits come from generated limbs and Blender-made bodies. A plausible Blender body with 7 edges at the hip fails. No artist-made character was tested.
- Exams: 2,480 of 2,480 on seeds 1331-1338, 2,624 of 2,624 faults caught. 4 candidate lessons. No training, no new sources, tree unchanged.
- Next: rebuild the rifle's and truck's last LOD, try an artist-made character, first import in Unreal 5.9.

## 2026-12-26, spec resolver, material library, look-dev grader (user request)
- `tools/resolve_spec.py` turns a short request into a full spec from 5 genre profiles and 8 ontologies; every value names its rule. Most numbers are starting points, not measured.
- `tools/material_library.py` bakes 7 material presets in Blender, `tools/contact_sheet.py` draws six panels, `exams/grade_lookdev.py` grades each slot against the spec (24 checks, 22 broken twins).
- Proof: golden grenade and truck re-textured at 1024 px; all checks pass, rig, clips and triangles unchanged, results in `lab/lookdev/`. The golden files themselves were not changed; they would fail the new color rule (dark parts under sRGB 30).
- Changed from the request because tests showed it cannot work: every color is baked as emission (the plain bake is also wrong for non-metals); the Unity mask map is a separate picture; -18 LUFS is for loops only; the clean paint spread limit is 0.03.
- Weak: truck glass looks flat, truck grain is coarse at 1024 px, wear is not placed by use. Nothing was opened in an engine.
- Exams: 1,792 of 1,792 on seeds 1321-1328, 2,304 of 2,304 faults caught. 4 candidate lessons. No training, no new sources, tree unchanged.
- Next: UV, LOD chain and bend topology graders.

## 2026-12-26, loop runner v2, Unity check, local PC setup (user request)
- `tools/run_auto_loop.sh` v2 works in place, with a lock, time limits, limits on changed files and deleted lines, retries for rate limits, `logs/STOP_LOOP`, and a saved copy in Git before every undo. A run without a change counts as a failure, as the user asked. The 25 runs were not started.
- `tools/pick_random_prompt.py`: five weighted kinds of task, a 10-run pause per skill, more weight on areas that failed lately. `tools/loop_dashboard.py` reads the history.
- `exams/grade_unity.py`: HDRP mask map channels and applied scale, 2 broken twins. No Unity was run. Twins made by the loop go in `exams/twins/`.
- `local_pc/`: settings for Blender, Unity, Godot and Unreal 5.9 servers, and a read-only tool check. Tested with an imitated Windows layout, not on a real PC; no server was started.
- Chance failures found and fixed in our own makers: overlapping melody notes (56 of 4,000 briefs), low impacts too dull (47 of 4,000), a mix over its true peak (1 of 40), a planted UV fault that was not always one (2.5%). The limits stayed the same.
- Exams: a first round on seeds 1301-1308 missed 2 of 2,128 faults (that UV one) and was not counted. After the fix: 1,600 of 1,600 on seeds 1311-1318, 2,128 of 2,128 caught.
- 4 candidate lessons. No training, no new sources, tree unchanged.
- Next: spec resolver and look-dev, then mesh graders.

## 2026-12-26, shooter asset pack (user request)
- New golden pack in `exams/golden/fps_slice`: rifle, grenade, truck and five sounds, with a grader, 26 broken twins and a Godot import script. Report: `lab/report_fps_slice.json`.
- Result: 36 of 36 model checks and 18 of 18 sound checks pass; 26 of 26 twins fail the check meant for them. Blender, Godot, the glTF validator, FFmpeg and SoX pass. Unreal: `SKIPPED (UE_ROOT not available)`.
- Found in our own work: holes in 17 beveled parts, uneven texture density, half-metal paint, a ground check that read the unposed skin, and no check for swapped roughness and metal. All fixed.
- Found in tools: Godot 4.8 renames and loops clips ending in `Cycle`, and draws `UCX_` hulls and all detail levels; the glTF validator reports 0 errors on five broken models.
- 8 candidate lessons added to `harness/playbook.json`; none is adopted yet, because no held-out test was run on them.
- Exams: 1,584 of 1,584 passed on seeds 1201-1208, 2,112 of 2,112 faults caught. No training, no new sources, concepts and tree unchanged.
- Next: import in Unreal 5.9 with a Physics Asset, tiling materials for vehicles, first-person arms.

## 2026-12-26, Unreal target set to 5.9
- On the user's request Unreal answers now target 5.9 (AGENTS.md, toolchain guide, `lab/unreal`).
- New rule: always the newest stable version of each tool, unless a known bug makes it unusable. Blender 5.3.1 and Godot 4.8 are current; the table is in the toolchain guide.
- 3 new skills from Epic's 5.9 notes: ray tracing switches, tone curve default, build tools. Tree version 15. They rest on documentation; nothing was run in Unreal.
- The reader gave no Chaos, Substrate, MetaSounds or Nanite entries from those notes, so these are still open.

## 2026-12-26, morning scheduled run
- Batch 0014. Sources: 50 new over 17 tree branches, 436 in total, 13 leads, all 100 web calls used. 3 older ones read again instead of 10.
- Concepts: 79 updated, at least 2 per tree branch, and 9 new skills (tree version 14). 592 of 826 skills verified, 234 drafts.
- Drills: 13 new, 157 in total. Early rounds failed single cases in five drills; three new rules (planes, labels, win rates) and two old ones (server clock, plant tiles) were corrected, then ten clean rounds.
- Real files: new `lab/asset_checks.py`, 4 checks in Blender, all hold and each wrong way fails. Found: the textbook stopping distance is about 5 cm too long.
- Exams: practice round on seeds 961-968 without Godot, 1,544 of 1,544 passed and 2,072 of 2,072 broken twins caught. Not counted: Godot could not be installed, so no exam code was changed and no exam check added. Blind pictures: 10 of 12.
- Training: rounds 11 and 12 gave the single network the gate's roughness numbers. Weaving is fixed, but smooth movement is up to 5% worse, so both were refused. Updates no longer help.
- Examples: 309 added, 1 dropped, 15,341 in total (2.05% net), nine Python packages as new sources. The 27 GitHub sources were not refreshed. Finder retrained and adopted.
- Harness: step-fits-leg adopted (389 to 400 of 400). A larger everyday word list was refused (26 to 27 of 40, p = 0.5).
- Known fault, not fixed: the impact sound maker misses its brightness limit in 47 of 4,000 briefs, so the test suite fails by chance about once in 85 runs. The fix changes exam code and needs a counted round with Godot.
- Shortfalls: see the batch. Next: allow the lab to fetch Godot and the example sources, or keep copies where the run can reach them; then exam checks for story, interfaces and production, and smooth slow tracks for the predictor.

## 2026-12-26, deep expansion, first part
- Batch 0013: 18 stress checks, 20 drafts rewritten (9 verified), 22 new skills (tree version 13), 10 new checks with 27 broken twins, 6 more twins for old graders, 9 drills (144 in total), 7 new sources, 8 candidate lessons. 542 of 817 skills verified.
- Seeds 951-958 on the final code: 198 checks, 1,584 of 1,584 passed, 2,112 of 2,112 broken twins caught.
- Lookup with messy prompts: 5 to 19 of 25 on a set opened once.
- The independent check refused the first version: 16 skills went back to draft, 12 broken files had passed the new graders, and the loop runner could delete files saved while it ran. All corrected; details in the batch.
- Fewer drafts than asked: 20 instead of 50 to 60. 27 of 36 drills were thrown away because they could not fail. See the shortfall.

## 2026-12-26, unattended loop runner
- New: `tools/run_auto_loop.sh`, `tools/pick_random_prompt.py`, the read-only `skill-researcher` agent and tests with stand-in agents. Since batch 0013 it works in its own folder. Dry run of 25 prompts works. The loop itself was not started, and no real agent was run through it.
- `tests/__init__.py` was added because `python3 -m unittest` alone found 0 tests before.
- 531 leaves are drafts or shallow (no number, or resting on a source only).

## 2026-12-26, cloud 3D sprint 1 of 3
- 15 drafts verified in mesh export, rigging, engine rules and budgets; 516 of 795 verified (5 went back to draft in batch 0013). New exam `mesh3d` (9 checks, 20 broken twins), 8 real-program checks, 9 drills (140 in total). Batch 0012.
- Seeds 921-928: 187 checks, 1,496 of 1,496 passed, 1,800 of 1,800 broken twins caught.
- Learned: a clean glTF validator report says nothing about size, winding, UVs or holes; Godot's import returns success with a broken file; Blender's default FBX armature has scale 100.
- Three drills failed at first; the rules now state those limits. No new sources or data (see shortfall).
- Next: the user's deep expansion, which covers sprints 2 and 3.

## 2026-12-26, first run with the new procedure
- Sources: 60 new, 379 in total, over 11 tree branches; 10 more were dropped as already read. 11 older ones read again.
- Concepts: 24 drafts verified and 2 skills added (steps that fit the leg, graders attacked by others); 501 of 795 verified, tree version 12. The audit sent four back to draft and had 13 shortened to what their source says.
- Tests: new `pipeline` exam and three subtle twins. Seeds 911-918 on the final code: 178 checks, 1,424 of 1,424 passed, 1,640 of 1,640 broken twins caught (an earlier round on 901-908 also passed, but the independent check then fooled the new grader seven ways; fixed). 10 drill rounds, 131 of 131 each. Real programs: 23 PASS, 0 FAIL, 2 SKIPPED (Unreal, dxc).
- Examples: 306 added (2.08%), 15,033 in total.
- Not done: no model training and no lesson sweep; reasons in `training/suite/batches/0011/shortfall.md`.
- Next: Sprint 1 of the 3D roadmap, then a new open source for production and design examples.

## 2026-12-26, merge of the evening run into the upgrade
- Why: pull request 5 put the upgrade on `main` without the evening run, which had finished meanwhile on `learned/latest`. This merge keeps both. Details: `docs/UPGRADE_CHECKPOINT.md`, now only in Git history.
- Result: tree version 11 with 793 skills (475 verified, 318 draft), 319 sources, 71 tests pass. The upgrade's batch record is now 0010.
- Exam round after the merge, seeds 851-858: 172 checks, 1,376 of 1,376 passed, 1,488 of 1,488 broken twins caught. Tier B: 21 PASS, 0 FAIL, 2 SKIPPED (Unreal, dxc).
- Limits changed since the start of the upgrade: step sounds 70 to 40 ms (stricter). The texture seam limit stays 1.6 but is compared with the largest step nearby, which is more lenient on textures with strong detail; planted seams start at 9.9. The size cap of a context pack in the tests went from 6,000 to 7,000 characters.
- Audit: agent A done, agent B approved before the merge, agent C refused once because this entry was missing.
- Next: the first run with the new procedure, batch 0011.

## 2026-12-25, agent-agnostic upgrade requested by the user
- Seven phases, each checked by a separate read-only agent before the next. Every first check except Phase 1 found real faults; all were fixed. Handoffs: docs/UPGRADE_CHECKPOINT.md, now only in Git history. Batch 0010.
- Lookup: `concepts.py --brief` finds a right skill for 51 of 92 and 16 of 40 open everyday requests, up from 0. `context.py` is unchanged at 56 and 19.
- Exams: 153 checks in the recorded round, 1,224 of 1,224 passed, 1,344 of 1,344 broken twins caught. Real tools: 21 passed, 2 skipped because Unreal and dxc are not installed.
- Also added on request: a global installer for five agents, and higher working targets for machines with 8 or more cores.
- Not done: nothing has run in the Unreal editor; no drills or data (batch 0010 shortfall). No license is chosen for the original work.
- Next: first learning run on the new setup, shallowest branches first: production and design, application toolchains, tools and content pipeline, testing and release.

## 2026-12-25, evening scheduled run
- Sources: 80 new read across all 18 tree branches, 319 total; 7 leads. 9 of the 80 are talks or lectures read as slides or transcripts. 12 older ones read again. 78 of 100 web calls used. The Blender manual does not allow automatic reading and one arXiv paper hit a fetch limit twice; both stay leads.
- Concepts: 144 existing skills updated (at least 2 per tree branch) and 25 added; 475 of 793 verified (339 of 768 before). 318 are still drafts.
- Drills: 40 new, 131 in total. Ten counted rounds; one of them failed 1 case in 200, was fixed, and seven clean rounds followed. Corrected: crafting prices, error budget limit, camera follow, choice of the last training checkpoint.
- Real programs: new `lab/app_checks.py`, 36 paired checks in 15 programs, all right ways pass and all wrong ways fail. Found: OpenUSD units come only from the opened layer; a flat calibration board gives a low error and a wrong lens.
- Exams: new release pack and production plan, 18 checks with broken twins. First round 991 of 992: the video grader timed landings by the widest frame, which noise decides. The measurement was wrong and now uses the start of the widest stance; the limit is unchanged. Fresh round on 8 new briefs: 992 of 992, 840 of 840 planted faults caught. Blind picture test: 12 of 12.
- Training: rounds 9 and 10 tried one network in place of the adopted pair. Both refused: 7% worse at weaving, which it never saw. Plateau reached for updates and seeds. Learning from the pair beat learning from the truth by 2%.
- Examples: 360 added, 33 vague ones dropped, 14,727 in total (2.3% net growth). New sources: 18F methods, Open Source Guides, Cesium for Unreal and an Unreal style guide. 400 of 400 match their source. Finder retrained: first eight 61.1% against 54.3% for plain search.
- Quiz: 36 of 40 from memory, 40 of 40 with the pack; pooled 72 against 80 of 80 (p = 0.004), now proven.
- Everyday wording: first change refused, because it lost one request (9 to 23 of 40). Second change adopted on another sealed set: 9 to 15 of 40, none lost (p = 0.016). Far below the 90% goal.
- Lessons: search-many-orders adopted (587 to 600 of 600). lower-body-to-reach adopted after 300 more briefs (271 to 300). lift-foot-first stays a candidate: its failure showed once in 300.
- Tree: version 11, 25 new skills, at least one per tree branch.
- Not done: nothing here has run in Unreal; no agent comparison, because nobody asked for one.
- Next: everyday requests from real users, a small predictor that also gets the gate's roughness numbers, exams for performance and testing, and a new example source for audio (344 left) and performance (342 left).

## 2026-12-25, agent comparison requested by the user
- Eight agents, 24 matched files: 19 passed every check with the context pack, 10 without (p = 0.006), for about 11% more tokens. Limits are in harness/experiments/context-1/README.md; the main one is that the result leans on explosions.
- All eight failed footstep loudness. New lesson: match the hit, 61 to 200 of 200 briefs. The older lesson compare-takes is now proven too, 182 to 200 of 200.
- Unclear brief wording found by the agents was fixed.
- Tree: version 10, 2 new skills.
- Next: repeat the comparison on new kinds (door, wall kit, vase, animation), and drop pack parts that did not help, such as the mix.

## 2026-12-25, training data for the harness, requested by the user
- Data: 14,400 checked examples, 800 per tree branch, from 23 openly licensed official sources. 400 of 400 sampled examples match their source. About 40,000 more are in reserve.
- Learned: the reference finder improved on 3,227 held-out questions, first place 25.6% to 32.6% and first eight 54.6% to 61.1%. Adopted.
- Refused: dictionary synonyms (57 to 52 of 92 on used requests) and a learned word model.
- Weak spot: everyday requests, 18 of 40 on a new sealed set.
- Quiz: Claude 36 of 40 from memory, context pack 40 of 40, not proven (p = 0.06).
- Sources: 29 new, 5 of them talks or lectures read as transcripts, slides or abstracts. Epic's tutorial pages gave no readable text and stay leads.
- Benchmark: GameDevBench registered as a sealed exam, not run yet.
- Tree: version 9, 4 new skills.
- Next: another source for production and design (75 left in reserve), then everyday phrasing collected from real requests and tested on a third sealed set.

## 2026-12-25, second learning step requested by the user
- New: harness/ hands an agent the concepts a task needs, grades one submission per brief, and keeps only lessons that pass an exact test on unseen briefs. Runs pull first and push last. 6 sources read.
- Lessons on 40 briefs, with and without each: 5 of 8 adopted, 3 refused as not proven (failures too rare to rule out luck).
- Context finding: 17 of 28 sealed requests. Learned weights did not help and were refused. That sealed set is now used up.
- A larger run also found a grader crash on a robot brief that asks for almost no turn; fixed.
- Moved back to draft: lower the body to reach, because its evidence did not pass the gate.
- Tree: version 8, agent harness learning with 10 skills.
- Not measured: whether agents do better with the context pack than without it.

## 2026-12-25, hands-on exams requested by the user
- New: exams/ makes real models, animations, sounds, effects, textures and videos from random briefs, and separate graders read only the finished files. 104 checks, 86 with broken twins.
- Results: first full round on 10 briefs passed 977 of 980. Three real flaws were fixed in the assets (a foot skimming the floor, a tall character who could not reach a low crate, two footstep takes too alike). Final round on 8 new briefs: 832 of 832, and 688 of 688 planted faults caught.
- Seen only by looking: a control bone showed through the floor.
- Recognition: video 270 of 270 on unseen characters and cameras, one picture 77%, shuffled labels 12%. The clips are clean and synthetic. Blind test by Claude: 11 of 12; a dog walk was called a trot.
- Concepts: 39 moved from draft to verified by exams. Tree: version 7, 12 new skills.
- Next: harder recognition (cluttered scenes, varied timing), exams for shallow branches in docs/LEARNING_SCOPE.md, and Unreal.

## 2026-12-25, morning scheduled run
- Sources: 50 new read across all 18 tree branches, 204 total. Leads: 10. Re-read: 9 of the 10 wanted; the tenth needed permission nobody was there to give. Web budget of 100 calls used up.
- Concepts: 105 updated, 739 of 739 covered, 283 verified. 14 entries went back to draft because only a talk or forum post supported them; tests now enforce that rule.
- Drills: 32 new, 91 total, 10 rounds, all pass. Corrected while practicing: the split-isolation drill held out too few groups, and the band-limited drill picked pitches where aliasing cannot be seen. Four trivial drills that could not fail were dropped before counting.
- Training: round 7 refused (worse at weaving). Round 8, a gate between two frozen models, passed the rule on two test sets and is the new default predictor. Update plateau reached; seed plateau not tested (CPU limit).
- Lab: Godot checks for the gated model, debris removal and dialog focus; FFmpeg and Blender export checks. All pass in both physics engines.
- Tree: version 6, 20 new skills, at least one per tree branch.
- Next: copy the gated pair into one cheaper network; drafts in rigging, worlds and application toolchains; nothing here has been run in Unreal.

## 2026-12-25, session requested by the user
- Sources: 56 new read, 154 total. Leads: 3.
- Concepts: all 719 skills have a concept and test.
- Drills: 59 concepts, 10 rounds, all pass.
- Training: rounds 4 to 6 reached a plateau; none adopted. See training/suite/batches/0005/README.md.
- Tree: version 5, 20 new skills.
- Next: one predictor for clean and jittery positions; drills for more drafts; nothing here has been run in Unreal.
