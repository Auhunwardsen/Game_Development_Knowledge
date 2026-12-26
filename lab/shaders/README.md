# Shader lab (Tier B inputs for `grade_shaders.py`)
| File | Used by | Shows |
|---|---|---|
| `check_shader.gd` | `shader_set/godot_compile` | Godot's shader language front end accepts the file (headless dummy renderer, no GPU backend) |
| `render_shader.gd` | `shader_set/godot_render` | a software GL render matches the formula; needs `xvfb-run` |
| `check_ktx2.gd` | `texture_set/godot_ktx2` | the engine's KTX reader opens the hand-written file |
