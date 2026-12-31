# Suspense, pacing and entertainment engine

Continuity is the floor, not the ceiling. Every scene, quest and character beat must generate curiosity, dread or emotional friction; a beat that only delivers exposition or moves the player from A to B gets rewritten or cut. Primary category: `single-player-narrative`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first

`python3 tools/concepts.py --brief "quest graphs pacing narrative"`

## Rules and budgets

- Connect beats with causality, never with "and then": every major event triggers the next by consequence ("Therefore...") or complication ("But..."). [S]
- Every act and major quest carries a visible ticking clock (what happens if the player does nothing) and a personal cost (what the protagonist loses beyond "the world ends"). [S]
- Subtext over exposition: characters deflect, lie, project or talk around the truth; lore arrives through environmental clues, conflict and action, never walls of text. [S]
- No safe choices: at branching points force value-vs-value dilemmas (save an ally vs. protect the mission; a truth that destroys trust vs. a dangerous lie), never good-vs-evil. [S]
- Information asymmetry, tracked in three layers: **mystery** (the player sees only footprints), **suspense** (the player knows the bomb is under the table, the character does not), **dread** (both know, and escape is closing). [S]
- Chart 10 to 15 beats for pacing, not every encounter; alternate high-tension sequences (combat, chase, betrayal) with short breather beats so tension spikes instead of flatlining. [D] ([PaceMaker](https://arxiv.org/html/2408.15001))
- One micro-conflict per scene: two characters in the same room wanting mutually exclusive things. Every scene ends on a hook — an unanswered question, a sudden threat, or a shift in power. [S]
- Exposition budget: at most 3 lines of uninterrupted lore before the scene must act or cut away. [S]

## Character systems

- The antagonist has a logical worldview and is the hero of their own story; they adapt to the player's actions instead of waiting in a boss room. [S]
- Twists are foreshadowed at least twice before they land; a twist with zero setup reads as cheap. [S]
- The protagonist makes risky choices; following orders without cost is a passive protagonist and the beat gets rewritten. [S]
- Victories cost something: a win that triggers no loss and no worse problem is a zero-cost win and gets cut or paid for. [S]

## Audit gates

Run the adversarial pass before a scene ships. Flag, do not smooth over:

- `[FLAT_BEAT_FLAG: <location> — <why it is flat> — <fix>]` for exposition dumps, passive protagonists, unfounded twists, zero-cost wins and predictable beats.
- Verdict per act: `TENSION_STATUS: APPROVED` or `TENSION_STATUS: REJECTED`. A rejected act returns to the beat chart, not to line edits.

## Common failures

- Middle sags -> beats connected by "and then" -> re-chain with Therefore/But, cut beats that survive no re-chaining.
- Player stops caring -> no personal cost -> tie the stakes to something the protagonist can actually lose this act.
- Lore dump kills momentum -> exposition over 3 lines -> move the fact into a clue, a conflict or an action.
- Twist feels cheap -> no foreshadowing -> plant two earlier hints or cut the twist.
- Player wins without paying -> zero-cost victory -> add the cost or a worse problem it triggers.
- Quest flatlines -> same tension level throughout -> interleave one breather between two spikes.

## Checks

- Chart the act's beats and mark each connection Therefore or But; a beat with neither gets cut or re-chained.
- `python3 exams/run.py --tier a` for the story ops and economy checks; quest state search for softlocks and fail paths (see [narrative](single-player-narrative.md)).
- Human review decides tension; no grader can measure whether a scene is boring.

## Workflow and links

[Narrative and quests](single-player-narrative.md) - [UI, UX and accessibility](ui-ux-accessibility.md) - [level design and puzzles](level-design-puzzles.md) - [character pipeline](character-pipeline.md) - [integration contract](../INTEGRATION_CONTRACT.md).

## Limits

Entertainment value has no automated grader; the audit gates here are a structured reading pass, and the human verdict stays the decision. Pacing numbers come from one study and one charting habit, not a measured floor.
