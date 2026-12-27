# Narrative and quests
Quest graphs, branching outcomes, dialogue, recovery and persistence. Primary category: `single-player-narrative`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "quest graphs"` and `--brief "single player narrative"`

## Rules and budgets
- Model quests as states with needs and blocks, then search every state for a reachable ending. The checker found 2 softlocks planted in a small quest and 0 in the good version. [T] ([0003](../../training/suite/batches/0003/README.md))
- Choose word forms with each language's own plural rule; Russian needs 3 forms. [T] ([0006](../../training/suite/batches/0006/README.md))
- Store story facts in 1 place as named flags; scenes read them and never keep private copies. [S]
- Save facts and choices, with a version, not the current dialogue node alone. [S]
- Every quest has a fail or recovery path: 0 states where a lost item or dead NPC blocks progress. [S]
- Each line has a stable ID; 0 hard-coded user text in scripts. [S]
- Subtitles: at most 2 lines of about 40 characters, speaker named at each change. [D] ([XAG 104](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/104))
- Chart 10 to 15 story beats for pacing, not every encounter. [D] ([PaceMaker](https://arxiv.org/html/2408.15001))
- Count actions per mission against games you compare with: one study of 2,191 missions averaged 15.7 (main) and 11.7 (side). [D] ([preprint](https://arxiv.org/pdf/2603.18398), partly read)
- Save at clear resume points and give new values a default; code added in an update does not run for old saves. [D] ([0009](../../training/suite/batches/0009/README.md))
- Never join sentence pieces; word order changes between languages. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
- Ink is engine-neutral script; Dialogic is a Godot add-on needing 4.5 or later ([D](https://github.com/dialogic-godot/dialogic)); Unreal and Unity need a chosen plugin or your own data tables. [S]
- Keep quest logic as data (JSON, resources or tables) so one checker reads it without the engine. [S]
- Unreal localizes `FText`, not `FString`; Godot uses `tr()` with CSV or gettext files. [S]
- Data layers in Unreal can switch quest sets; preload before activating ([D](https://dev.epicgames.com/documentation/unreal-engine/world-partition-data-layers-in-unreal-engine)).

## Common failures
- Quest cannot finish -> order assumed -> store conditions, run the state search.
- Old save shows the wrong ending -> flags renamed -> migrate with fixtures.
- Reward given twice -> replayed event -> event IDs applied once.
- Grammar breaks in translation -> sentences built from pieces -> whole messages with variables and plural selectors.
- Subtitle cut off -> fixed box -> wrap and test a longer pseudo-translation.

## Checks
`session/save_round_trip`, `voice/subtitle_starts_with_speech`, `voice/subtitle_readable`, `voice/lines_equal_loudness`. Engine lab `t_quests` in [`lab.gd`](../../lab/godot/lab.gd), run by [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`. No check judges story quality.
- A line mentions only what was seen on every way there; save facts by name, never by place in the level. [T] ([0016](../../training/suite/batches/0016/README.md))
- Before a forced change of hero, show the new one with friends and in trouble (12 interviews). [D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: flags, trigger IDs, line IDs and voice files, rewards. Related: [level design](level-design-puzzles.md), [inventory](gameplay-progression-inventory.md), [UI](ui-ux-accessibility.md), [sound](sound-design-spatial-audio.md), [persistence](world-simulation-persistence.md).

## Limits
Only a small quest was checked; large state spaces need abstraction ([D](https://searchworks.jioinstitute.edu.in/articles/edsair__edsair.doi...........76902ee879d7025fe4ded4581f0221f3)). No player testing of story. Do not copy existing stories or characters; text and voice rights are separate.
