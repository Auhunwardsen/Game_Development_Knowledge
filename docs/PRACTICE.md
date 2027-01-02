# Twice-daily practice

Research runs at 08:15 and 20:15 America/Chicago in the cloud assistant. The separate Harness doctor workflow runs at 02:37 and 14:37 UTC on the default branch. It also runs on curator pushes. Research suggestions arrive in the assistant. The workflow exercises only code reviewed into the repository. It cannot read chat.

## Before a build

Use the active profile and current approved local direction. State the target hardware, frame budget, camera distance and intended player action. Check applicable fundamentals against a measured reference and name any omissions.

- Check unit conversion, scale, gravity, support, collision and body weight together. Try slopes and extreme sizes.
- Check input, anticipation, contact, damage, effects, sound and recovery on a single timeline. Retest at changed speed and display rate.
- Check silhouettes, hierarchy, contrast, cue identity and alternate channels in motion, with audio muted and at target viewing size.
- Check frame-time spikes, memory, streaming, persistence and recovery during actual transitions. Test interruption and reload.
- Follow [production standards](PRODUCTION_STANDARD.md) and run the applicable skill audit. Show a cheap mockup first and wait for explicit user approval. Verify the final version in play. A changed version needs fresh human review.

## Study to exercise

Choose a weak area. Record a dated award from its organizer or a critic aggregate of at least 90/100 with source, platform, count and retrieval date. Separately link primary developer evidence for the technique. Distinguish observation, hypothesis, limits and a competing explanation. Do not infer award causation. Use original minimal examples and no copied assets.

1. Define the desired player outcome, a measurable proxy and the failure that should break it.
2. Build a working case and one controlled fault per test. Change inputs and hold back unfamiliar cases for independent review. Reject tests that pass both versions.
3. Compare against a baseline on those held-out cases. Check for regressions in adjacent domains. Keep project choices local. Add a reusable skill or change a standard only through curator review with evidence. Preserve failures as regression tests.

### First two studies

- [2023 BAFTA Audio Achievement](https://www.bafta.org/media-centre/press-releases/bafta-announces-the-winners-of-the-2023-bafta-games-awards/) and [Santa Monica Studio's accessibility notes](https://blog.playstation.com/2022/05/19/god-of-war-ragnarok-accessibility-features-revealed/) suggest distinguishing nearby and actionable interactions. Our exercise verifies distinct cues and preserves both prompts when muted. It cannot measure whether players understand them.
- [2025 BAFTA Game Design](https://www.bafta.org/media-centre/press-releases/21st-bafta-games-awards-winners-announced/) and [Team Asobi's controller discussion](https://blog.playstation.com/2024/07/29/first-look-astro-bot-limited-edition-dualsense-wireless-controller/) suggest synchronizing tactile feedback with action. Our exercise checks a simulated contact pulse and damage on the first eligible frame. Physical device latency and feel require playtesting.

These are local hypotheses. Neither studio supplied the thresholds. The timeline test uses 30, 60 and 120 fps at half, normal and double speed. It checks five deliberate faults per combination with sound enabled and muted.

## Read the evidence

Each scheduled, manual or curator run fits retrieval weights on the reviewed development tasks and checks the validation and held-out results. An unchanged task set can produce the same result. The working retrieval configuration stays unchanged until curator review. The twice-daily assistant research is separate and has no write access.

A worker's hook stages hashed requests in the game's Git metadata under gdk/milestones. A curator running brain_upgrade.py with the same project recomputes the evidence and clears the request only after successful processing. The full project doctor runs outside the shared queue lock. Optional tool locations and engine bindings belong in ignored harness/local-private/tool_paths.json and engine_versions.json, respectively. Use verified paths and exact engine association keys.

Read the practice summary on the run's page. Reproduce the full report (practice.json) with python3 harness/practice.py SEED /tmp/regressions.json in a disposable cloud checkout with workflow dependencies. The report covers concept drills, scene checks and generated artifacts across nine domains. It does not certify an entire game or teach model weights.

Hosted runs start without a history, because keeping one needs an outside action that the repository's settings refuse. Pass the same regressions.json again on your own machine to replay one old case alongside each fresh seed. It keeps up to 24 failing seeds, two unresolved seeds with the same failure make a review candidate, and a fixed replay clears that strike. Put confirmed regressions into versioned tests. A missing history is not evidence of success.

For authorized engine testing on a provisioned runner, set UE_EDITOR to the UnrealEditor-Cmd executable, UE_PROJECT to the exact disposable project file and UE_SUITES to comma-separated automation suite names. Only engine 5.9 qualifies. The hosted job reports BLOCKED without it. Headless automation cannot approve visuals, animation quality or feel.
