# Gameplay progression/inventory
Items, resources, cooldowns, progression, economy and transactions in a game. Primary category: `gameplay-progression-inventory`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "gameplay progression inventory"`

## Rules and budgets
- Fuzz trades and crafting with repeated request IDs and assert total value is unchanged: 20,000 random requests passed. [T] ([0003](../../training/suite/batches/0003/README.md))
- Log every gain and loss of a resource; the log finds the exact step of a leak, the total only shows there is one. [T] ([0006](../../training/suite/batches/0006/README.md))
- A move checks space and ownership first and then happens completely or not at all: 0 items destroyed by a full bag. [S]
- Reject non-positive or over-cap quantities on the authority side (1 <= n <= stack cap). [S]
- Each command has a unique ID and applies once; persist applied IDs with the save. [S]
- Use integers for currency and counts; 0 floating-point money. [S]
- Cooldowns use simulation ticks, not wall-clock time, so pause and time changes are fair. [S]
- Random rewards: a shuffle bag or a pity limit (guarantee within N draws, state N). [S]
- Simulate at least 1,000 sessions for economy balance, then confirm with people; simulated balancing helped unevenly across levels. Session count [S]; study [D] ([CoG 2024](https://arxiv.org/pdf/2407.11396)).
- Price crafted items from the full raw material cost. Pricing from already marked-up parts let players craft for profit in 72 of 100 random recipe sets. [T] ([0009](../../training/suite/batches/0009/README.md))
- Work out the odds you display after luck bonuses. [T] ([0009](../../training/suite/batches/0009/README.md))
- Keep catch-up help small: 1.5% kept the better racer ahead, 15% made results a coin toss. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
- Keep item definitions in data with stable string IDs: Godot Resources or JSON, Unreal DataTables or data assets, Unity ScriptableObjects. [S]
- Never save an engine object reference or asset path as the item identity; renames break saves. [S]
- Unreal ships an ability system for costs and cooldowns; check built-ins before writing one ([D](https://dev.epicgames.com/documentation/unreal-engine/gameplay-systems-in-unreal-engine?lang=en-US)).
- ScriptableObjects and Godot Resources are shared instances: keep per-player state outside them. [S]
- World pickups use the engine's units (cm in Unreal, m in Godot and Unity); inventory logic should not depend on them. [S]

## Common failures
- Duplicated item -> drop and save race, or retried request -> one transaction, idempotent ID.
- Negative balance -> check and spend in separate steps -> atomic update on the authority.
- One player's upgrade changes all -> shared data asset mutated -> copy into instance state.
- Old save loses items -> item ID renamed -> alias table and migration.
- Screen disagrees with truth -> UI holds its own counts -> render from state.

## Checks
`session/server_owns_state` (duplicate event IDs apply once, out-of-range requests rejected) and `session/save_round_trip` (Tier A). Engine lab `t_inventory` in [`lab.gd`](../../lab/godot/lab.gd), run by [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`.

- Any change to a trade offer clears both acceptances. [T, simulated] ([0015](../../training/suite/batches/0015/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: item and ability IDs, caps, award events. Related: [narrative](single-player-narrative.md), [networking](multiplayer-networking.md), [persistence](world-simulation-persistence.md), [UI](ui-ux-accessibility.md), [props](interactive-props.md).

## Limits
Balance, fun and long-term economy are untested; no real players. Virtual game systems only, not real-world financial or gambling advice; follow platform and local rules for paid random items.
