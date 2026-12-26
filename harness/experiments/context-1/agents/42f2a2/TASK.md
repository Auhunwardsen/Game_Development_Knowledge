# Six small game assets

Make each file below in this folder with your own Python code (numpy, scipy and Pillow are installed). Everything must be game-ready and original. A strict automatic grader measures each finished file against professional standards you are not shown; one failed check fails the file, and you hand in once.

## impact.wav
Make: one original impact sound
File: mono 48 kHz 16-bit .wav, about 1.4 s
Brief: {"pitch_hz": 79.895, "decay_s": 0.179}

## footsteps.wav
Make: footstep takes for one surface
File: mono 48 kHz .wav; one take every 0.5 s, as many as the brief says, no gaps between slots
Brief: {"takes": 6}

## mix.wav
Make: a 12 s dialogue mix
File: 3-channel 48 kHz .wav: speech stand-in, music after ducking, effects; the sum is the mix. Speech and events happen at the brief's times (event = [time, strength])
Brief: {"target_lufs": -16, "speech_s": [[1.333, 4.333], [6.333, 9.333]], "events": [[5.033, 1.0], [5.7330000000000005, 0.25], [10.133000000000001, 1.0], [10.833, 0.25]]}

## explosion.png
Make: an explosion flipbook
File: RGBA .png, 8 by 8 cells, frames in reading order, cell size in the brief
Brief: {"cell": 96, "fps": 30}

## telegraph.png
Make: two ground markers seen from above
File: RGBA .png, 512 by 256: danger marker centered in the left cell, safe marker in the right; one cell covers cell_m meters
Brief: {"cell_m": 10, "danger_radius_m": 2.886, "safe_radius_m": 3.189}

## material.png
Make: a tiling worn-paint metal material
File: RGB .png, four square panels left to right: base color, normal (green up), occlusion/roughness/metal, height
Brief: {"size": 256, "bump": 0.028, "paint": [0.322, 0.296, 0.297]}
