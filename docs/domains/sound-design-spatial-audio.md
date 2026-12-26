# Sound and spatial audio
Effects, footsteps, loops, buses, 3D attenuation, occlusion, middleware naming and DAW hand-off. Primary category: `sound-design-spatial-audio` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "spatial audio attenuation occlusion"`

## Rules and budgets
- True peak at most -1 dBTP; mix within 1 LU of target; speech at least 9 dB over music in the speech band. [T] (`mix/*` limits)
- DC offset under 0.005; last 10 ms of a one shot at least 50 dB under peak. [T] (`impact/*` limits)
- Footsteps never repeat back to back (0 in 1,000 picks, 8 voice cap); takes within 1.5 dB over 150 ms. [T] ([lab report](../../lab/report_jolt.json), `footsteps/takes_equal_loudness`)
- Music loop: whole bars within 1 ms, no step bigger than normal sample steps, reverb tail folded to the start. [T] ([batch 0006](../../training/suite/batches/0006/README.md))
- Separate music, voice, effects, ambience, chat sliders plus mono. [D] ([XAG 105](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/105))
- Occlusion lowers level and high frequencies over 100 to 300 ms, never a hard switch. [S]
- For rhythm, add the time since the last audio mix and subtract the output delay from the reported position. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
- Godot `AudioStreamPlayer3D` attenuation: inverse distance, inverse square, logarithmic or disabled; distance low-pass cutoff 5,000 Hz by default. [S] (read in the 4.8 class reference; Tier B measures it) Unreal distances are cm; Unity and Godot m.
- FMOD / Wwise naming [S]: banks `Master`, `SFX`, `Level_<name>`; events `event:/SFX/Player/Footstep_Stone`; buses `bus:/SFX`, `bus:/Music`, `bus:/VO`, `bus:/Ambience`, `bus:/UI`. Wwise events `Play_Player_Footstep`, `Stop_Amb_Cave`; SoundBanks per level. Game code sends IDs, never file paths.
- Steam Audio adds HRTF and occlusion to Unity, Unreal, FMOD and Wwise. [D] ([README](https://raw.githubusercontent.com/ValveSoftware/steam-audio/master/README.md)) OpenAL Soft ships an HRTF set; occlusion and air absorption come through its EFX extension. [D] ([README](https://raw.githubusercontent.com/kcat/openal-soft/master/README.md))
- DAW hand-off (FL Studio, Ardour, Audacity) [S]: WAV, 48 kHz, 24 bit master (16 bit ship), mono for 3D one shots, stereo for music and ambience; stems start at bar 1 with equal length; loop start and end in samples plus BPM and bars; names like `SFX_Footstep_Stone_01.wav`, `MUS_Cave_Calm_120bpm_Drums.wav`; no limiter on stems. FL Studio exports mixer tracks as separate files. [S] ([manual](https://www.image-line.com/fl-studio-learning/fl-studio-online-manual/html/fformats_save_export.htm))

## Common failures
- Click at loop seam -> cut mid-wave or tail dropped -> fold the tail, match slope.
- 3D sound not positional -> stereo source -> export mono.
- Peaks clip after encoding -> only sample peaks checked -> measure oversampled peak.
- Silence after bus rename -> unknown bus falls back to Master in Godot -> check names at load.
- Harsh synth highs -> naive saw or square aliasing -> band-limited oscillator.

## Checks
- Tier A: `sfx/sample_format` `sfx/true_peak` `sfx/loudness_range` `sfx/no_dc_offset` `sfx/tail_trimmed` `loop/no_click` `loop/stereo_in_phase` `spatial/level_falls_with_distance` `spatial/pan_keeps_level`.
- Tier B (`python3 exams/run.py --tier b`): Pure Data, FluidSynth, FFmpeg, SoX, Godot; missing tools SKIPPED. Lab: [audio_check.py](../../lab/audio_check.py).

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [VFX](vfx-particles.md), [human motion](everyday-human-motion.md), [UI](ui-ux-accessibility.md), [environments](environments-architecture-terrain.md).
Hand to others: event IDs, buses, attenuation range, loop points, subtitles, voice priority.

## Limits
Headless checks are not listening tests. FMOD, Wwise, Steam Audio and the DAWs were not run here. Only original or licensed audio; no copyrighted music reproduction.
