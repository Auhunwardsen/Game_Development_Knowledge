# Handoff
Updated: 2027-01-01 04:50 UTC

Public file, hub work only. Private game work has its own `HANDOFF.md` outside this repository (see AGENTS.md).

## Now
- `main` is at 898c2fd. It holds the merged Creator Studio workspaces (PRs 35 and 36) and the battle area guides (PR 34).
- PR 37 (`claude/project-thread-lv9e9w`) makes Creator Studio keep textures, frames, effects and sound when a scene is reopened. Open, waiting for the owner to merge. Chrome on Windows, GLB export of painted textures and Unreal import were not tested.
- This handoff, its rule in AGENTS.md and its check are on `claude/project-thread-ge00r0`. All 874 tests passed there (22 skipped).
- Short Creator Studio skills are being written on `claude/project-thread-t4jybe`; it changes only item 2 of the working rules in AGENTS.md.

## Next
- After a merge, pull `main` in the local checkout before opening new Creator Studio scenes.

## Blocked
- GitHub Actions: every run since 2026-12-29 09:57 UTC ends in `startup_failure` with no jobs, on `main` too. The workflow file had not changed since runs that passed, so the cause is probably a repository or account setting. Until it is fixed, run the tests locally.
- Merges wait for the owner.

## Watch out
- Several agents share one local checkout. Work on your own branch or worktree and never switch someone else's branch.
- `harness/sync.py` starts a real commit, push and promotion even with an unknown argument such as `--help`.
- The `_tmp_*.py` files in the root came in with a commit and look like scratch. Ask the owner before deleting them.
