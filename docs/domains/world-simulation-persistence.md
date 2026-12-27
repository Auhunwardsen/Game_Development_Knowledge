# World simulation and persistence
World time, weather, persistent objects, save files and migrations. Primary category: `world-simulation-persistence`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "world simulation persistence"` and `--brief "save formats"`

## Rules and budgets
- Store IDs above 2^53 as strings or binary: JSON turned integers into floats and corrupted a 64-bit ID. [T] ([0003](../../training/suite/batches/0003/README.md))
- Write to a temporary file, keep the previous save, store a checksum, and test recovery from a truncated file: 1 cut file must load the backup. [T] (0003)
- A checksum, not file size, detects damage: a 1-bit flip must be reported. [S] (checksum in every save [T], [0006](../../training/suite/batches/0006/README.md))
- Every save carries a schema version (integer, start at 1); migrate step by step and keep one fixture per old version. [S]
- `load(save(x)) == x` for all authoritative fields; 0 fields lost after a second round trip. [S]
- Save facts (IDs, flags, counts), not engine object references or scene paths. [D] ([Godot saving](https://docs.godotengine.org/en/latest/tutorials/io/saving_games.html) on naming persistent state)
- Advance world time in fixed ticks, apart from frame time; on reload run at most N missed ticks (e.g. 1000), then summarize. [S]
- Autosave under 1 frame (16.7 ms) on the main thread: copy state, write on a worker. [S]
- Save only what differs from the original level, so later level fixes still appear. [T] ([0009](../../training/suite/batches/0009/README.md))
- Derive day and night from one server clock. Clients counting their own frames drift apart. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| Engine | Save differences |
|---|---|
| Godot | Write under `user://`. JSON numbers come back as floats [T]; `var_to_bytes` kept the 64-bit ID in the lab [T] |
| Unreal | SaveGame objects; only marked properties serialize; positions are centimeters, Z up [S] |
| Unity | `persistentDataPath`; `JsonUtility` does not handle dictionaries [S] |

Keep a neutral save (meters, seconds, stable string IDs) if a world must move between engines: Unreal axes and units differ from Godot and Unity. [S] In Unreal, World Partition data layers switch quest or story sets; preload before activating, since activating many at once causes slow frames. [D] ([Data Layers](https://dev.epicgames.com/documentation/unreal-engine/world-partition-data-layers-in-unreal-engine))

## Common failures
- IDs change after load -> parsed as float -> strings, and a test above 2^53.
- Save gone after a crash -> overwritten in place -> temp file, rename, backup.
- Old save crashes -> no migration -> versioned steps with fixtures.
- Reward granted twice after reload -> event not marked done -> persist applied event IDs.
- Opened door closes again after streaming -> state lived in the node -> keep state in a store keyed by ID, apply on load.

## Checks
`session/save_round_trip` (version, required fields, types, round trip, migration) and `session/server_owns_state` (Tier A). The engine lab `t_saves` in [`lab.gd`](../../lab/godot/lab.gd) ([`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`) covers truncation and one migration.

- Back up a running database with its own backup command; a plain copy of the open file can be empty. Backup interval = allowed loss minus the time one backup takes. [T] ([0015](../../training/suite/batches/0015/README.md))
- Slow changes such as plant growth: store the start time and work out the stage when someone looks. [T, simulated] ([0015](../../training/suite/batches/0015/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: clock, weather mix (materials, VFX, audio), persistent keys. Related: [narrative](single-player-narrative.md), [inventory](gameplay-progression-inventory.md), [networking](multiplayer-networking.md), [streaming](performance-streaming-lod.md).

## Limits
Weather, ecosystems and long unload periods are untested. Cloud sync and console save rules are not covered. Environment simulation is a game abstraction, not a scientific model.
