---
name: contract-later-genres
description: Parked checks per genre. Read only the row of the game being made.
---

# Later genres
Condensed from the user's standard, 2027-01-02. Read one row, and only when the game's profile names that genre. Unconfirmed unless marked **[D]**.

| Genre | Check |
|---|---|
| Action, souls-like | Exact startup, active, recovery, invulnerable and cancel frames; blade path against walls; no endless stagger; lock-on camera in corners |
| Fighting | Rollback: save, load and replay one tick gives the same state; separate push, hurt, hit and throw boxes; opposite directions pressed together; both hit at once |
| Shooter | Server ticks as budgeted; muzzle and camera agree on what is blocked; rewind cap; fast shots do not pass through walls |
| Role-playing, tactical | No quest order can get stuck; math at level 1 and top level; tile occupancy, height and line of sight; ties in turn order |
| Strategy | Checksum per tick and per system finds the first difference between machines; 200 or more units through a narrow gap; hidden units are never sent to the client |
| Open world, survival | No stall at area borders; dropped items persist with a cap; building updates navigation; light over 24 hours |
| Platformer | Late jump, early press, hang at the top and corner help tuned in milliseconds; fast movement on thin and moving platforms; no ability gate traps the player |
| Racing | Physics steps independent of frame rate; no shortcut counts as a lap; wall riding does not pay; force feedback does not clip; ghosts replay exactly |
| Horror, stealth | What the enemy sees and hears matches what is shown; sound through walls and doors; leash and reset; nothing spawns silently behind the player |
| Puzzle, story | Every state solvable, with undo and reset; every ending reachable; relationship flags and music changes |
| Large online, extraction | Moving between servers loses and copies nothing; trades held in escrow; loot survives a restart |
| VR | Quest store: at least 60 frames a second, tested for the length of the content or 45 minutes, whichever is shorter [D] ([Meta](https://developers.meta.com/horizon/resources/vrc-quest-performance-1/)); vignette and snap turn; true scale |
