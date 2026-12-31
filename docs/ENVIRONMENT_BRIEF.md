# Environment brief
A form for one place in any game. Copy it into the game's own project, not into this public repository, and fill it in before the blockout. It follows a four-part template from the user, adjusted where the notes at the end say so. The reasons are in [WORLD_LEVEL_BATTLE_DESIGN.md](WORLD_LEVEL_BATTLE_DESIGN.md).

Rules: one sentence per line. Write "none, because ..." instead of leaving a line empty. Mark every number **measured**, **chosen** or **guess**. Lines marked * must be answered before a mock-up is shown, the rest before modeling.

**Kind of place:** battle area / level / world region. Skip the lines for the other kinds.

## 1. Idea
- * Name and setting:
- * What the player does here:
- * What the player should feel, in one or two words:
- * The one thing this place does that no other place in the game does:
- * What happened here, as cause, event and what people did afterwards:
- Who made or uses it, and three things that show it without text:

## 2. Look
- * References (at least three; what is taken from each, what is changed):
- * Colors: main, second, accent, and what the accent is reserved for:
- * Light: time, weather, main light and its direction, where the brightest spot is and why:
- Shapes (two or three) and materials (few), and who else in the game shares them:
- Landmark: what, where, from which views. One for a battle area; in a level or region as many as there are places worth finding:
- Sound of the place at rest, and what each floor material sounds like:

## 3. Space
All kinds
- * Largest and smallest character, widest pose, camera height and angle:
- * Plan from above with a scale, and one side view:
- What is outside the border, and how the border looks:

Battle area
- * Where each fighter stands, and the longest and widest attack between them:
- * Every camera: position, angle of view, who must be visible:
- What stays empty behind the fighters:
- How players enter, and why they do not stay at the entrance:

| Phase | What the player sees change | Which attack causes it | What it changes in the rules | Pieces needed |
|---|---|---|---|---|
| Start | | | | |
| Turn | | | | |
| End | | | | |

Level
- Shape idea in one phrase; main route, side routes, loops and shortcuts:
- Jump, reach, door, corridor and cover sizes:
- Beats in order, with calm ones between: teach, test, twist, rest:
- What is seen first at each corner and entrance:

World region
- Paths, edges, districts, nodes, landmarks:
- What pulls the player from each stop, at least two in different directions:
- What hides and reveals the next goal:

## 4. Building it
- Pieces that repeat, with one shared grid and pivot rule:
- Hero props (unique) and clutter (reused), and what each hero prop marks:
- What moves, breaks, hurts, opens or can be climbed, and how it shows that:
- States of each piece across the phases:
- Collision, navigation and trigger shapes, apart from the visible model:
- Budgets on the weakest target machine: frame time, memory, texture detail, detail levels, what is hidden when unseen:

## 5. Before it is shown
- [ ] Every main choice names a reference or a reason
- [ ] Everything stands, hangs or leans on something that could carry it
- [ ] `tools/battle_area.py layout` passes for each battle area
- [ ] The picture works in gray (`tools/battle_area.py picture`)
- [ ] The swap test fails: this place could not stand in another game unnoticed
- [ ] The user has seen and approved the mock-up

## What was changed from the user's template
- **One to three tall landmarks** suits places that are walked through. A fixed battle area has room for one.
- **Draw calls** are one cost among several, and engines that merge or stream geometry change what they mean. The brief asks for frame time and memory first.
- **Milanote** needs a sign-up, so a folder of links or a local board does the same job. The starter-file page names its files but gives no sizes; use the engine's own mannequin and the character's measured size.
- Added: the place's one job, phases, attacks, cameras, sound, what is measured or guessed, and the checks.
