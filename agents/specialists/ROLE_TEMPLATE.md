# Role: <Name, for example Combat Designer>
Copy to `roles/<name>.md` once the user approves the role. Keep it under 25 lines and name no game: a game's own choices stay in `harness/profiles/<project>.json`.

## Role & Trigger
- Start this role when: <the task or symptom that needs it>
- Do not start it when: <a core role in `agents/ROUTING.md` already covers the task>

## Core Responsibility & Quality Bar
- Owns: <the one result this role delivers>
- Good means: <2 or 3 things that can be checked, with the command or measurement>
- Not its job: <what it hands to another role>

## Allowed Tools / Skills
- Skills: <only the `SKILL.md` files it needs>
- Tools: <commands, and at most one MCP server>
- Permission: `read-only` or `scoped-write` (<folders it may change>)
- Unfamiliar work: if no recorded concept covers part of the task, record a `NEW under <parent path>` candidate in the report or a scoped `GDK_INBOX.md` line before changing it (`source: observed only` is enough); never loosen or downgrade a concept, grader or asset that already passes.

## Handoff Format (10 lines at most, no logs)
- Result: <files changed, or the finding>
- Checks: PASS / FAIL / SKIPPED, with counts
- Open: <risks, and choices only the user can make>
- Next: <the role or step that follows>
