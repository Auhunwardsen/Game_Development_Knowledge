# Six small game assets

Make each file below in this folder with your own Python code (numpy, scipy and Pillow are installed). Everything must be game-ready and original. A strict automatic grader measures each finished file against professional standards you are not shown; one failed check fails the file, and you hand in once.

## impact.wav
Make: one original impact sound
File: mono 48 kHz 16-bit .wav, about 1.4 s
Brief: {"pitch_hz": 79.464, "decay_s": 0.082}

## footsteps.wav
Make: footstep takes for one surface
File: mono 48 kHz .wav; one take every 0.5 s, as many as the brief says, no gaps between slots
Brief: {"takes": 6}

## mix.wav
Make: a 12 s dialogue mix
File: 3-channel 48 kHz .wav: speech stand-in, music after ducking, effects; the sum is the mix. Speech and events happen at the brief's times (event = [time, strength])
Brief: {"target_lufs": -16, "speech_s": [[1.369, 4.369], [6.369, 9.369]], "events": [[5.069, 1.0], [5.769, 0.25], [10.169, 1.0], [10.869, 0.25]]}

## explosion.png
Make: an explosion flipbook
File: RGBA .png, 8 by 8 cells, frames in reading order, cell size in the brief
Brief: {"cell": 96, "fps": 30}

## telegraph.png
Make: two ground markers seen from above
File: RGBA .png, 512 by 256: danger marker centered in the left cell, safe marker in the right; one cell covers cell_m meters
Brief: {"cell_m": 10, "danger_radius_m": 2.383, "safe_radius_m": 3.912}

## material.png
Make: a tiling worn-paint metal material
File: RGB .png, four square panels left to right: base color, normal (green up), occlusion/roughness/metal, height
Brief: {"size": 256, "bump": 0.021, "paint": [0.609, 0.219, 0.314]}
