# Audio lab (Tier B inputs for `grade_audiotech.py`)
| File | Used by | What it does |
|---|---|---|
| `patch.pd` | `sfx/pd_render` | tone plus filtered noise through an envelope, recorded to a table and saved with `soundfiler`; `@OUT@` and `@GAIN@` are filled in |
| `midiwrite.py` | `loop/fluidsynth_stem` | writes a small one-track MIDI file |
| `check_audio.gd` | `loop/godot_audio_server` | creates buses, plays a 3D tone at 2 m and 8 m, reads levels from a capture effect |

Outputs go to a temporary folder. These are level and format checks, not listening tests.
