# World, level and battle area design
How to decide what a place does before anyone builds it. Fill in [ENVIRONMENT_BRIEF.md](ENVIRONMENT_BRIEF.md) while reading. Read one section: battle areas for a fight, levels for a route, worlds for the space between places.

Evidence: **[D]** a developer, talk or article says so (linked), **[J]** judgment written here, **[T]** checked by a program on simulated cases. The sources were read through page summaries on 2026-12-28; no game was played and no footage watched for this. Most are experience, not studies, so treat them as good starting points and test them in the game.

## Battle areas
**Start from the fight, not from the scenery.**
1. List the longest attack, the widest pose, the largest enemy and every camera. The floor follows from these. No source gives a size that fits every game: *God of War* (2018) also began with the question how large the area must be for everything else the fight needs. [D] ([Santa Monica Studio](https://blog.playstation.com/2018/08/16/fighting-a-god-behind-the-scenes-of-god-of-wars-first-boss-battle/))
2. Keep the ground that attacks cross flat, empty and clearly bordered. Developers complain most about waist-high objects that cut an attack short. Faster movement needs more room. [D] ([melee level design](https://gamedeveloper.com/design/level-design-for-melee-combat-systems))
3. Detail belongs at the edges and behind the fighters. [J] The same studio tested how dense breakable trees and rocks could get before they got in the way. [D]
4. Check for a blocked path or camera, and for scenery that goes into other scenery, with `tools/battle_area.py layout`. It compares boxes; test the final models with their real meshes. [T]

**Give the place one job in the fight.** An area that could be swapped for any other adds nothing. Pick one main idea: [J]

| Job | Seen in | Without free movement (turn-based) |
|---|---|---|
| Protects, then stops protecting | Pillars that one of two bosses smashes; towers that a rider breaks | The fighters' shelter visibly goes, and the enemy's next attack changes |
| Buys time | Gravestones, stairs and a drop | An object that takes one hit, or delays one attack by a turn |
| Restricts | A narrow bridge; a hull that fills with water | Fewer usable positions or targets as the fight goes on |
| Turns dangerous | Shallows that carry lightning in the second phase | A marked zone announced one turn ahead |
| Says who the enemy is | A parent's body on the shore; an empty plain of ash | Same; costs no rules |

Examples from [an analysis of twelve arenas](https://abandonedoldworkshop.wordpress.com/2019/10/24/how-dark-souls-bloodborne-and-sekiro-boss-arenas-support-game-mechanics-and-storytelling/) [D]; the last column is an adaptation. [J]

**Let the place follow the fight.** A boss fight has a reveal, a normal phase, an escalation, a turning point and an end. [D] ([Stout](https://www.gamedeveloper.com/design/boss-battle-design-and-structure)) Give each phase one visible change to the place, caused by an attack the player saw, and never undone by accident. Plan the pieces for every state before modeling. [J] Moving to a second area also brings back everything breakable. [D] (Santa Monica Studio)

**Fighters first, place second.**
- Look at the picture in gray. Fighters should have the strongest light and dark; the ground may have detail, but with little difference between its light and dark. [D] ([reducing visual confusion](https://gamedeveloper.com/design/how-to-reduce-visual-confusion-in-your-game)) The reverse also works, dark figures on a pale place, if the whole game does it. Measure with `tools/battle_area.py picture`. [T]
- Small lamps, windows and candles are often the brightest things in the picture. Light only what should be looked at. The tool reports how many of the brightest spots are not on the fighters. [J]
- Pixel characters on 3D sets: the makers of *Octopath Traveler* found that too little depth looked dull, and too much resolution and saturation lost the charm of pixel art. [D] ([interview](https://www.siliconera.com/project-octopath-traveler-developers-answer-project-started-troubles-developing-hd-2d/)) A point light with each attack makes the fighters cast shadows on the set, which ties the two together. [D] ([Unreal](https://www.unrealengine.com/spotlights/octopath-traveler-s-hd-2d-art-style-and-story-make-for-a-jrpg-dream-come-true))

**Entry and honesty.**
- If players can stay in the doorway, they will. Put something worth having inside, hide part of the area from the door, or close the door behind them. [D] ([the door problem](https://gamedeveloper.com/design/the-door-problem-of-combat-design))
- What looks usable is usable, or clearly is not. In one playtest players kept trying a wheel that only worked in a later phase. [D] ([boss tips](https://gamedeveloper.com/design/opinion-boss-design---tips-from-a-combat-designer))

## Levels
1. **One idea in one phrase.** Draw 5 to 10 tiny sketches of the basic shape and name each. A shape without a name is not ready. Then bubbles for rooms, then a plan, then arrows for the route. [D] ([Level Design Book, layout](https://book.leveldesignbook.com/process/layout.md))
2. **A drawing is not a level.** Only a gray blockout that someone plays shows whether it works. [D] (same)
3. **Sizes before models.** Measure the character's jump, reach and speed in the engine, choose building sizes, then walk through a test map. Camera height and angle change how large a room feels. [D] ([metrics](https://book.leveldesignbook.com/process/blockout/metrics.md))
4. **Beats.** Prototype many small battles and puzzles, keep the best, then order them: calm, teach, test, twist, rest. Constant intensity numbs. The last fight needs the highest stakes, not the highest difficulty. [D] ([pacing](https://book.leveldesignbook.com/process/preproduction/pacing))
5. **Guide by light, landmark and width.** Squint: the route is still the clearest part of the picture. Narrow feels dangerous, wide invites exploring. Show a danger or reward before it can be reached, and end danger with a clear, calm exit. [D] ([lessons from Disneyland](https://craphound.com/disneylandleveldesign.txt))

## Worlds
1. **From large to small:** world, regions, places, moments. [D] (Disneyland talk)
2. **Hills as curtains.** *Breath of the Wild* uses triangles in three sizes: large ones are landmarks, medium ones hide what lies behind, small ones change the rhythm of moving. A distant goal is revealed step by step, and there is always a choice, over or around. [D] ([talk, translated](https://gist.github.com/idbrii/e39fe96279aa1670319bfa521d907399))
3. **Several pulls at once.** The team first placed towers along a line; players felt led. Then they ranked places by how strongly they attract and let them compete, and play spread across the map. Record where testers go. [D] (same talk)
4. **Five parts of a mental map:** paths, edges, districts, nodes, landmarks. A landmark works best next to a place that matters. Sharp borders help orientation and cost realism. [D] ([analysis](https://gamedeveloper.com/design/realism-and-legibility-in-open-world-level-design))
5. Ground that reaches for kilometers: [LARGE_TERRAIN.md](LARGE_TERRAIN.md).

## What the place tells
- **What happened here?** Choose one event and leave its chain of causes in order: what was there, what struck it, what people did afterwards. Players connect the pieces themselves, so do not explain it. Keep it in line with the rest of the world, and let the fight leave marks of the same kind. [D] ([Smith and Worch, GDC 2010](https://slidetodoc.com/level-design-workshop-what-happened-here-environmental-storytelling/))
- **Hero props and clutter.** Unique, showy pieces mark what matters; on something unimportant they mislead. Clutter comes in uneven clusters with a reason, not spread evenly. Bring many pieces to half finished and judge them together. [D] ([environment art](https://book.leveldesignbook.com/process/env-art.md))
- **Shapes and materials.** Two or three basic shapes and a few materials for everything one people built. *Team Fortress 2* told its two sides apart by angular, warm and natural against straight, cool and industrial. [D] ([Valve](https://cdn.fastly.steamstatic.com/apps/valve/2008/GDC2008_StylizationWithAPurpose_TF2.pdf)) Do not count on round meaning friendly or red meaning danger by itself. [D] (environment art)
- **Kits.** Agree the footprint first, make an ugly working version early, loop the kit back on itself and stack it to find errors. Reuse walls freely, but not the details that catch the eye, or players notice the copies. [D] ([Skyrim](https://gamedeveloper.com/design/skyrim-s-modular-approach-to-level-design))

## Check
1. `python3 tools/battle_area.py layout LAYOUT.json` on the blockout, before any art.
2. `python3 tools/battle_area.py picture SHOT.png MASK.png` on a picture from each fight camera, without interface.
3. `python3 lab/scene_checks.py OUT.json` runs both rules the right and the wrong way.
4. Show the picture for five seconds to someone new: who fights, where is the danger, whose place is this?
5. Swap test: put the fight into another area of the game. If nothing is lost, the place has no job yet.

The tool's limits are starting values chosen here. A pass means that nothing is in the way; it never means that the place is good.
