---
name: contract-sound
description: Check sound files, variation, voice limits and loudness of the whole mix.
---

# Sound
Finds clicks, repetition, crowding and a mix that is too loud. Use on finished sounds and on the running game. Not for making them: use the audio card in `skills/creator-studio/SKILL.md`.

## Inputs
- Sound files, event list, recording of real play

## Steps
1. Files: 48 kHz, no clipping, no constant offset, loops join without a click.
2. Repeat each common sound ten times fast. Takes, pitch and level vary slightly; no machine-gun effect.
3. Set how many copies may play at once, and which stops first.
4. Order the mix: speech, then critical fight sounds, then ambience, then music. Lower ones dip, then return smoothly.
5. Walk around, away from and behind a wall. Level, side and echo follow the space.
6. Step through hits in a recording: sound within 35 ms of contact. [S]
7. Measure **30 minutes of mixed play**, not single files. Console and PC: -24 LUFS, within 2. Handheld: -18. Peak at most -1 dBTP. [D] ([Audiokinetic on PlayStation's guidance](https://audiokinetic.com/en/mastering-a-game-with-wwise-part1))

## Output
Loudness of the mix, file faults, list of sounds without takes or limits.

## Constraints
- Never push each effect to -24. Single sounds are balanced against each other, then the whole mix is measured.
- Less than 30 minutes of play: report the number as early, not as a pass.
- Loudness is not quality. A person listens too.
