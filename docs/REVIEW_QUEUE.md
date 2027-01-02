# Review queue
Every finding from an outside review of `main` at 8b61599 on 2027-01-02, in the order to fix them. Take the top open item, test it with a broken version first, then set its state.

Checked: **run** = reproduced by running the code. **read** = seen in the code or text. **not checked** = the reviewer's word only. Nothing here is fixed until its State says so.

## 1. Checks that pass bad work
| ID | Problem and smallest fix | Where | Checked | State |
|---|---|---|---|---|
| R01 | Clothes that clip on every frame give 0 faults, only a "look once" note. Fail constant overlap unless the pair is in `meantToTouch` | `tools/studio_ui/look_around.js` `run` | run | fixed in PR 54 |
| R02 | Clothes puffed out on every frame measure 0, because only change counts. Measure at rest too | same file, `balloons` | run | fixed in PR 54; an evenly puffed garment still needs an eye |
| R03 | Blend measures speed from raw angles: a joint passing 180 degrees came out at -599. Use the short way round | `tools/studio_ui/motion_feel.js` `blend` | run | fixed in PR 54 |
| R04 | A cut in one joint alone is not reported (two are needed), nor is a jump in position | same file, `no_blend` | read | fixed in PR 54 |
| R05 | The inertia check only asks whether a loose part moves. A skirt moving in step with its parent, at double the turn, passes. Measure lag, direction and settling | same file, `no_inertia` | read; the skirt case not checked | fixed: a loose part that turns in step with its parent is reported |
| R06 | The hips-lead check applies to any fast chain. Keep it to forceful actions; careful reaches may be led by the hand | same file, `stiffSwing` | read | no change: only chains faster than 1.2 body heights a second are judged |
| R07 | A hand 5 cm off the weapon passes, 7 cm fails; the props card says 2 cm. Use one limit | `tools/action_forensics.py` `melee_coupled` | run | fixed in PR 54 |
| R08 | The automatic grip repair corrects the recorded numbers, not the model. Ask for a new measurement of the export | same file, `autofix_clip` | read | fixed in PR 54 |
| R09 | Overlap depth is invented: 2 mm per touching triangle pair, so a denser mesh fails sooner. Measure depth, or say it is not measured | same file, `blender_bvh_probe` | read | fixed in PR 54 |
| R10 | Hand size allows 16% either way, left hand only, never width, note only. The card says .10 to .11 of height. Check both hands, palm, wrist, fingers and thumb, open and gripping, against the asset's own spec so styles stay free | `tools/studio_ui/shape.js` `sizes` | read | fixed in PR 54: both hands, 14% slack. Open: width, and the shared mock-up hand is 12% of body height against 10.8% |
| R11 | A sound file or frames folder that does not exist gives PASS. A missing model crashes | `tools/agent_preflight.py` | run | fixed in PR 54 |
| R12 | The check command that `git gdk brief` prints lacks the file it needs | `gdk.py` `build_brief` | read | fixed in PR 54 |
| R13 | An audit with all 917 items marked "no" says FINISHED. Need one real pass, and let `git gdk finish ID` alone decide for linked games | `tools/skill_gate.py`; its test expects this | run | fixed in PR 54 |
| R14 | `creative_override` can waive `fixed_step_independent`, `hash_matches`, `no_tunneling` and `scale_applied` in shipping | `exams/modes.py` `grade` | run | fixed in PR 54 |
| R15 | `save_round_trip` is not protected, because the list says `round_trip` | `exams/modes.py` | run | fixed in PR 54 |
| R16 | In `engine_gate` an open Tier 2 point is advice but a failed one blocks, against AGENTS.md | `tools/skill_gate.py` | read | fixed in PR 54 |
| R17 | Documented `--file` kinds do not exist: `character_rig`, `mesh3d`, `deformation_topology`, `locomotion_camera`. Name real kinds and test every documented command | `docs/domains/anti-clipping-pipeline.md`, `character-pipeline.md`, `docs/METAHUMAN_AND_DIGITAL_HUMANS.md` | run | fixed in PR 54 |
| R18 | Painted sprites with soft edges are allowed by the standard but refused by the delivery grader | `docs/TECHNICAL_STANDARD.md` section 4, `exams/studio/grade_delivery.py` | read | fixed for HD-2D, with a `soft_edge_proof` file |

## 2. Finding the right lesson
| ID | Problem and smallest fix | Where | Checked | State |
|---|---|---|---|---|
| R19 | "fix clipping skirt on the archer" finds text width, kits, Audacity and footsteps. "make a sweatshirt" finds nothing. Resolve the subject (garment, hand) before ranking; keep the sentences as tests | `harness/context.py` | run | fixed for clothes and hands; other subjects still use the word ranking |
| R20 | The shown lessons and the audit scope come from two different rankings. Use one | `harness/context.py` `pack`, `gdk.py` `start` | read | fixed: the audit starts from the lessons shown |
| R21 | Clothing and hand jobs are filed as gameplay and skip the visual approval. Decide "visual" from the asset skills too | `gdk.py` `HINTS`, `route`, `start` | run | fixed |

## 3. Git and rules that disagree
| ID | Problem and smallest fix | Where | Checked | State |
|---|---|---|---|---|
| R22 | Nothing proves that an approved last commit reached `main`. Add a read-only check: intended commit, branch commit, stacked parents, real check results, then look again after the merge. Squash merges need a content check | `harness/sync.py`, this queue | read; how the two missed merges happened is not proven | fixed: `tools/merge_check.py COMMIT` after a merge |
| R23 | Two branches both take the next free row number (A40 and A41 collided), and a duplicate silently overwrites. Refuse duplicates in `standard()`; take numbers after looking at open branches | `tools/skill_gate.py`, `docs/TECHNICAL_STANDARD_ADDITIONS.md` | read | fixed in PR 54 |
| R24 | Game workers are told never to change hub files and also to update a card in the same change. Two modes: game work writes only `GDK_INBOX.md`, hub work changes cards and rows | `AGENTS.md`, `roles/technical-artist.md`, `skills/creator-studio/SKILL.md` | read | fixed: game work writes to its inbox, hub work changes cards and rows |
| R25 | Only the curator may push, yet every hub thread pushes a branch and opens a pull request. Say what is really allowed (found while checking, not by the reviewer) | `AGENTS.md` root rule 3 | read | fixed: the owner allowed an own branch for a pull request |
| R26 | A missing role counts as curator, the one role that may push | `harness/sync.py`, `harness/gate.py` | read | fixed: `sync.py` refuses without `AGENT_ROLE` |
| R27 | The warning that `sync.py --help` starts a run is out of date | `HANDOFF.md` | read | fixed with this file |
| R28 | Elbow limit 150 in one card, about 155 at full draw in another. The 155 is a measured average, not a limit | `rig.md`, `props.md` | read | open: the card lock asks for two assets that showed it, or the owner's word |
| R29 | Segment limit 3% in the model card, 15 to 25% in the code | `model.md`, `shape.js` | read | no conflict: the card compares with the chosen design, the code with an average adult |
| R30 | At most 4 bones per point in one sheet, up to 8 where the engine keeps them in the contract | `skills/skeletal-rigging/references/skinning.md`, `docs/INTEGRATION_CONTRACT.md` | read | fixed: both now say 4, and 8 only where shown to work |
| R31 | "Research first, always" against "skip for fixes with a known cause". Say: reuse the saved sheet, research only what is new | `AGENTS.md`, `skills/research-first/SKILL.md` | read | fixed |
| R32 | Show "first 10 lines" of a failure or "last 20". Pick one | `AGENTS.md` | read | fixed: 20 lines at most |
| R33 | Steel is 7,850 in the card and 7,820 in the code. One material list should feed both | `real-world.md`, `real_world.js` | read | fixed: 7,850 in both |
| R34 | "Belt and skirt share a bone" should say waistband. Three cases: tight (body weights), fitted (shared attachment, corrective shapes), loose (held at waist or shoulder, own panels, collision) | `loose-parts.md`, row A39 | read | fixed in the card and row A39; the three cases are not written out |
| R35 | "No stiffness" for cloth and rope is wrong for stiff cloth. Bending, stretching, squeezing and damping are separate | `real-world.md` | read | open: the card lock asks for two assets that showed it, or the owner's word |
| R36 | Notes say 16 test suites; there are 42 files. Count them by program | `AGENTS.md`, `tools/run_test_group.py` | run | fixed by the new test groups (PR 55) |
| R37 | Tiers repeat work: 0 and 1 run the same gates, 2 repeats four modules of 1, 3 runs all again. The listed alternative to tier 1 leaves out two gate scripts | same | read | fixed by the new test groups (PR 55) |

## 4. Less reading
Sizes at 4 bytes per token. The reviewer counted 191,334 bytes, about 47,800 tokens, for one clothing job; the sum is right. Its savings (13,300 in all) are estimates and overlap.

| ID | Change | Tokens saved | Checked | State |
|---|---|---|---|---|
| R38 | `AGENTS.md` from 19 KB to about 9 KB; setup, curator and delegation parts move to linked files | 2,500 every session (reviewer: 727) | from file size | fixed: 10 KB, details in `docs/AGENT_GUIDE.md` |
| R39 | Three fitting lessons instead of eight, references on demand | 1,080 a lookup | not checked | done another way: eight found, four shown in full, the rest by name |
| R40 | One briefing in place of `context.py`, `concepts.py --brief`, `gdk brief` and the doctor call | 2,300 a task | not checked | fixed: `context.py` alone; measured saving about 825 tokens a task, not 2,300 |
| R41 | List all standard titles, print only the rows that fit | 2,330 a visual task | not checked | fixed: `tools/standards.py "TASK"`; about 5.6 KB instead of 35 KB |
| R42 | Only the matching part of: toolchain guide 1,700, 10-discipline guide 1,530, `INDEX.md` 1,340, rig taxonomy 860, charter 620, audio and capture 570, saved workflows 290 | as listed | run | fixed: `search_knowledge.py "words" --in FILE` prints only the matching parts. A guide of 6 to 15 KB becomes 1 to 3 KB |
| R43 | Roles inherit the shared permission and report text instead of repeating it | small | run | kept on purpose: the vendor-neutral check asks every role file to work alone, and sharing the text would save about 115 tokens |
| R44 | Numbers used by both graders and guides live in one small file that both read | fewer conflicts | run | fixed: `docs/shared_numbers.json`, and a test fails when a check and a guide disagree. Found on the way: one check allowed 2 cm of foot slide where the others allow 1 |
| R45 | Longer goal: about 7,000 tokens before work starts (rules 800, handoff 400, role 350, routing 800, cards 1,800, standards 1,500, workflow and research 1,000, commands 350) | goal only | not checked | open |

Also open: R46, settled: a search for sentences that stand in two guides found almost only links and one old report, so there is now a rule in `docs/AGENT_GUIDE.md` and nothing was rewritten. R47, fixed: the toolchain skill now names the registry in both places. R48, GitHub's own checks have not started since 2026-12-29, so no pull request since then was tested there (run; needs the owner). For R07, the archer's finger-to-handle measurement in `examples/creator_studio/archer/check_archer_v3.py` can be reused.

## Marked down
- R33 and R32 are true but change nothing a person would see.
- R34 was called a contradiction. Overstated: the same row already says long skirts need their own bones.
- R22: the reviewer suspected, and could not show, how the two merges were missed.

## Keep
Broken twins in the tests, the bright-color turnaround, approval tied to the exact file, `git gdk finish`, the card change lock, private game files with curator review, research sheets, one Creator Studio, and the [D] [T] [S] marks. Every rule stays; only when it is read changes. The reviewer's main advice: make the knowledge that exists reliably picked and enforced before adding more.

## Open branches on 2027-01-02, 00:55 UTC
Branch names start with `claude/project-thread-`.
- **PR 52, `lv9e9w` (in `main` since 01:01 UTC):** thirteen moving mock-ups (clothes, weapons, four men, bear, car), scripts in `examples/creator_studio/variations/`, and `tools/check_mechanics.js`. Drafts, no full audit. Only the bear and car pass `check_360`. Failing: armor padding 2 to 4 cm through, hand through the hip plate, skin at the dress armhole, other clothes 1 to 4 cm, hind foot of the bear sliding 8 cm/s, a foot of the strong man 13 cm/s, men's faces look too feminine. Next: the owner picks a group to build in full; people and clothes suggested first.
- **PR 53, `7jirg5` (in `main` since 01:01 UTC):** the owner's forensics standard as short sheets in `skills/gamedev-contracts/`.
- **`ol56sf`, no PR yet:** foot sliding on one-surface bodies, steps and stairs, seats as support. Speed and knee curves are in but nobody has looked at them. A two-legged run that brakes and turns works on six starters; heels still slide in the turn (fighter 16 cm, mage 23 cm). Then tests, a research sheet, the full suite, the PR.
- **`lm1k74`, no PR yet:** `python3 tools/run_test_group.py full` runs all tests and gates in parallel, about 2 minutes on 4 cores, 920 passed, 22 skipped, none removed. `quick` does not work yet. Then the docs (settles R36 and R37) and the PR.
- **`pd86tb`:** this queue. Agreed split while those are open: this branch edits `look_around.js`, `shape.js`, and `blend`, `no_blend` and `no_inertia` in `motion_feel.js`; `ol56sf` edits `real_world.js`, `run_turn.js`, `motion_curves.js` and the clip buttons in `tools/gdk_creator.py`; `lv9e9w` keeps `check_mechanics.js` and the examples.
