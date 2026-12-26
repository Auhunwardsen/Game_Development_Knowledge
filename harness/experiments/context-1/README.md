# Agent comparison 1: does the context pack help?
Eight agents made the same six assets in four matched pairs. One of each pair also got the context packs. The plan was pushed to Git before any result.

| Asset | With context | Without |
|---|---|---|
| Impact | 3 of 4 | 1 of 4 |
| Footsteps | 0 of 4 | 0 of 4 |
| Dialogue mix | 4 of 4 | 4 of 4 |
| Explosion | 4 of 4 | 0 of 4 |
| Danger markers | 4 of 4 | 2 of 4 |
| Metal material | 4 of 4 | 3 of 4 |
| **All checks passed** | **19 of 24** | **10 of 24** |

Fixed 10, broke 1, p = 0.006, so the planned test was met. Single checks passed: 90% against 80%. Tokens per agent: about 88,694 against 79,950, or 11% more.

**What it does not show**
- Four agents per group; files by one agent are not independent, and counting whole agents (4 of 4 pairs better) gives p = 0.0625.
- The notes and the grader come from the same project, so part of the gain is knowing the house standard, such as an empty first frame.
- The result depends on explosions: without them p = 0.0625.
- Agent logs could not be read; the graders were moved away and the scripts left behind touch only their own folder.
- One model, one day, sounds and images only; no 3D, animation or engine work.

**What it taught**
- All eight failed footsteps on uneven loudness, which the pack never mentioned. The new lesson `match-hit-loudness` took our own maker from 61 to 200 of 200 briefs.
- The mix needed no help: agents already know how to do it, so that pack only costs tokens.
- The one loss was an impact whose click came late and dull although the pack asked for a bright click.

Files: `plan.json`, `packs.json`, `results.json`, `notes.json`, and each agent's task and code in `agents/`. Never put that code or these briefs into a context pack, or later comparisons are spoiled.
