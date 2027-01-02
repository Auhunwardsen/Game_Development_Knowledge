---
name: contract-later
description: Parked checks for areas not in use yet. Search for the heading you need; never load by default.
---

# Later areas
Condensed from the user's standard, 2027-01-02. Off until a task names the area. Lines without **[D]** are unconfirmed: check them against a primary source before they become a rule. Move a used area into its own sheet, in the form of `docs/SKILL_TEMPLATE.md`.

## Dialogue and voice
- Script line, voice file and translation share one ID. Same microphone tone and noise floor.
- Voice level from about -27 LUFS (whisper) to -15 LUFS (shout). No source found.
- Mouth shapes or portrait blips follow syllables.
- Subtitles: reading-speed limit, two lines at most, speaker name, strong backing.
- Search the dialogue graph for dead ends, unreachable branches and broken flags. Skipping or a fight starting fades voice and camera cleanly.

## Game design, interface and camera
- Fix door, corridor, jump and step sizes once. Write warning, startup, active, recovery, invulnerable, buffer, hit-pause and cancel windows per move.
- Test that progress and economy cannot get stuck or be farmed.
- Safe margins at 16:9, 16:10 and 21:9; full keyboard and controller focus; camera does not enter walls.

## Accessibility
- Xbox Accessibility Guidelines 3.2: 23 guidelines. [D] ([Microsoft](https://learn.microsoft.com/en-us/gaming/accessibility/guidelines)) That copy is an archive; the current one is on docs.xbox.com.
- Single player and local games can pause at any time, cutscenes too, except while saving or loading. [D] ([guideline 108](https://learn.microsoft.com/vi-vn/gaming/accessibility/xbox-accessibility-guidelines/108))
- Never color alone; full remapping; text scaling; shake and flash settings.

## Translation
- Test with a fake language: 40% longer, accents, visible string ends. [D] ([Microsoft](https://learn.microsoft.com/globalization/methodology/pseudolocalization)) Single strings can reach 200% or more.
- No sentences glued from pieces; fonts cover Chinese, Japanese, Korean and Cyrillic; a real speaker reviews.

## Online play and cheating
- The server decides; the client predicts and corrects; other players are interpolated; rewinding for lag has a cap; only changes are sent.
- Long test at 5 to 15% packet loss and 150 to 250 ms delay.
- Server checks speed, bounds, line of sight, fire rate and cooldown. Trades complete fully or not at all. Log odd statistics.

## Platform approval
- Separate passes for Sony, Microsoft and Nintendo. Their lists are confidential: use the official developer portal, never a remembered list.
- Suspend and resume, docked and handheld, controller unplugged, cloud save conflict, required messages, legal and age screens.

## Build and shader stutter
- Unreal: `r.PSOPrecaching` is on by default. Test first-run smoothness with `-clearPSODriverCache`. `r.PSOPrecache.Validation=2` logs misses, `1` is light enough to ship. [D] ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/pso-precaching-for-unreal-engine))
- Adding a bundled cache on top of precaching: confirm for the engine version first.
- Fly through every level on every quality tier.

## Cutscenes
- Pause and skip at any frame; position, sound and camera hand back cleanly. Close-up faces keep full detail.

## Streaming and long runs
- Look for stalls from blocking loads and mass spawning. Slow down distant animation.
- Run for hours on the weakest machine: slowest 1% of frames, texture memory ceiling, memory growth.

## Saves and modes
- Saves carry a version, migrate, and keep rolling backups. No checkpoint can trap the player.
- Single player: pause freezes simulation, timers, physics, sound and cooldowns, without drift. Loading restores AI, effects, physics and flags exactly. Seeded randomness, fixed steps.
- Online: menus while the game runs, reconnect, idle timeout, host change or server crash. Lockstep or rollback needs identical math on every machine.

## Automated checks
- Report `{asset, rule_id, severity, expected, actual}` and exit non-zero.
- Keep one broken twin per rule. Keep every budget in one versioned file.
