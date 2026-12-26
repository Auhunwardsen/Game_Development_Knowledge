# Six small game assets

Make each file below in this folder with your own Python code (numpy, scipy and Pillow are installed). Everything must be game-ready and original. A strict automatic grader measures each finished file against professional standards you are not shown; one failed check fails the file, and you hand in once.

## impact.wav
Make: one original impact sound
File: mono 48 kHz 16-bit .wav, about 1.4 s
Brief: {"pitch_hz": 108.61, "decay_s": 0.117}

<notes>
# Context for: impact hit sound attack body tail punch small phone speaker peak

## Rules proven on held-out tests
- Add a short bright click at the start of an impact. (Two of three impacts were too dull for a phone speaker.)

## Concepts
- transient design [verified]: The first 20 ms decides punch; shape it apart from the body. Test: Impacts stay clear on phone speakers.
- sound modeling [draft]: Build each sound from attack, body and tail layers. Test: Muting one layer changes the sound in the expected way.
- temporal consistency [verified]: Smooth tracks forward and backward together so contacts and impacts keep their time. One-way smoothing makes every hit late. Test: The peak of an impact moves by at most one frame.
- aquatic movement [verified]: Send a wave from head to tail that grows along the body. Test: Tail swing is larger than head swing.
- distance sound delay [verified]: Delay the sound of far events by distance divided by 343 meters per second; the flash comes first. Test: The sound arrives within 50 ms of the expected time.
- event routing [verified]: Trigger by event name with a few number parameters, so sound can change without code. In Unreal, MetaSounds does this with named inputs. Test: A sound designer changes a sound without touching game code.
- sound to picture sync [verified]: Trigger each step sound from the foot landing in the clip, so sound and picture keep one pace at any speed. Test: Middle offset is within 70 ms and pace within 4% in the finished video.
- motion capture cleanup [draft]: Fix swaps and gaps first, then smooth lightly, then lock the feet. Test: Impacts keep their peak speed.

## Official references (check the version you use)
- AudioServer.get_bus_peak_volume_left_db: Returns the peak volume of the left speaker at bus index bus_idx and channel index channel. method [godot: doc/classes/AudioServer.xml]
- AudioServer.get_bus_peak_volume_right_db: Returns the peak volume of the right speaker at bus index bus_idx and channel index channel. method [godot: doc/classes/AudioServer.xml]
- showwavespic peak: Use peak samples values for each drawn sample. option [ffmpeg: doc/filters.texi]
- Bone.tail_local: Location of tail end of the bone relative to armature. float shown as "Armature-Relative Tail" [blender: Bone]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>

## footsteps.wav
Make: footstep takes for one surface
File: mono 48 kHz .wav; one take every 0.5 s, as many as the brief says, no gaps between slots
Brief: {"takes": 6}

<notes>
# Context for: footsteps variation repeated sound takes loudness

## Hints, not proven yet
- Compare each new take with the earlier ones and redo it if they sound too alike. (Two of six footstep takes matched at 0.80.)

## Concepts
- non repeating footsteps [verified]: Original footstep variations without immediate repeats, clipping or DC offset, tied to animation contact events. Test: No sample plays twice in a row in 1,000 steps.
- sound variation [verified]: 30 listeners rated learned variations above simple procedural ones, but real recordings scored best. Record several real takes first, then vary them. Test: Blind-test variations against recordings.
- loudness [verified]: Mix to one loudness target and leave peak headroom. Test: Measured loudness stays within 1 LU of the target.
- distance sound delay [verified]: Delay the sound of far events by distance divided by 343 meters per second; the flash comes first. Test: The sound arrives within 50 ms of the expected time.
- sound modeling [draft]: Build each sound from attack, body and tail layers. Test: Muting one layer changes the sound in the expected way.
- 3d attenuation [verified]: Set near and far distances per sound type, not one curve for all. Test: Footsteps fade out before gunshot-level events.
- event routing [verified]: Trigger by event name with a few number parameters, so sound can change without code. In Unreal, MetaSounds does this with named inputs. Test: A sound designer changes a sound without touching game code.
- sound to picture sync [verified]: Trigger each step sound from the foot landing in the clip, so sound and picture keep one pace at any speed. Test: Middle offset is within 70 ms and pace within 4% in the finished video.

## Official references (check the version you use)
- Using a type variation: Now that a type variation has been created you can apply it to your nodes. In the inspector dock, under the Theme property of a control node, you can find the Theme Type Variation property. It is empty by default, which means that only [godot-docs: tutorials/ui/gui_theme_type_variations.rst]
- RepeatNode: The this is used to execute a child several times, as long as it succeed. declaration class RepeatNode : public DecoratorNode To succeed, the child must return SUCCESS N times (port "num_cycles"). If the child returns FAILURE, the loo [behaviortree: include/behaviortree_cpp/decorators/repeat_node.h]
- Creating a type variation: To create a type variation open the theme editor, then click the plus icon next to the Type dropdown on the right side of the editor. Type in what you want to name your theme type variation in the text box, then click Add Type. Below the Type dropdown are the property tabs. Switch to the tab w [godot-docs: tutorials/ui/gui_theme_type_variations.rst]
- SoundStrip.sound_offset: Subframe offset of the sound source start expressed in seconds. float shown as "Sound Offset" [blender: SoundStrip]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>

## mix.wav
Make: a 12 s dialogue mix
File: 3-channel 48 kHz .wav: speech stand-in, music after ducking, effects; the sum is the mix. Speech and events happen at the brief's times (event = [time, strength])
Brief: {"target_lufs": -16, "speech_s": [[1.249, 4.2490000000000006], [6.2490000000000006, 9.249]], "events": [[4.949, 1.0], [5.649000000000001, 0.25], [10.049000000000001, 1.0], [10.749, 0.25]]}

<notes>
# Context for: mix dialogue music ducking loudness peak limiter dynamics

## Rules proven on held-out tests
- Put the limiter on the whole mix, not on one group of sounds. (Limiting only the effects made loud and quiet hits equally loud.)

## Concepts
- loudness [verified]: Mix to one loudness target and leave peak headroom. Test: Measured loudness stays within 1 LU of the target.
- whole mix limiting [verified]: Catch peaks with one limiter on the whole mix. Limiting only the effects made loud and quiet ones equally loud. Test: Loud and quiet events stay at least 5 dB apart at the target loudness.
- dialogue editing [draft]: Trim breaths lightly and match loudness between lines. Test: Lines from different days sound alike.
- dynamics [verified]: Compress to control peaks, not to make all sounds equally loud. Test: Quiet and loud events keep a clear difference.
- interactive layers [verified]: Fade layers in and out in time, all at the same length and tempo. Source: In two games, players reported more immersion with music that followed game events than with the original score. Tie music changes to game events. Test: Any mix of layers sounds intentional.
- mixing [verified]: Rank sounds by importance and lower the rest when key ones play. Give music, voice, effects, ambience and chat separate volume sliders, plus a mono switch. Test: Each slider changes only its own group, and mono keeps every sound.
- stems [verified]: Export all parts from the same start with matching loudness. Source: Intensity sets how many layers play and mood sets which ones. Use one intensity value and one mood value. Test: Stems summed equal the full mix.
- ardour [draft]: Record many tracks and mix with groups. Test: Stems align and loudness is on target.

## Official references (check the version you use)
- Music Room: A music room is a screen that allows the user to select and play music tracks from the game. These tracks may start off locked when the user first begins playing a particular game, and will be unlocked as the user listens to the music while playing the  [renpy: sphinx/source/rooms.rst]
- AudioEffectHardLimiter: Adds a limiter audio effect to an audio bus. class inherits AudioEffect Prevents audio signals from exceeding a specified volume level. A "limiter" disallows audio signals from exceeding a given volume thr [godot: doc/classes/AudioEffectHardLimiter.xml]
- HardLimiter: A "limiter" disallows audio signals from exceeding a given volume threshold level. Hard limiters predict volume peaks, and will smoothly apply gain reduction when the volume crosses the ceiling threshold level. It works similarly to a compress [godot-docs: tutorials/audio/audio_effects.rst]
- Adding music: To add music that plays continuously in the background, we're going to use another feature in Godot: autoloads. To play audio, all you need to do is add an AudioStreamPlayer node to your scene and attach an audio file to it. When you start the scene, it can play automatic [godot-docs: getting_started/first_3d_game/08.score_and_replay.rst]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>

## explosion.png
Make: an explosion flipbook
File: RGBA .png, 8 by 8 cells, frames in reading order, cell size in the brief
Brief: {"cell": 96, "fps": 30}

<notes>
# Context for: explosion flipbook particles flash emitter lifecycle

## Concepts
- flipbook sheets [verified]: Start and end a flipbook effect on an empty frame, peak early, fill the cell, and never touch its edge. Test: The sheet passes the explosion exam at 30 frames per second.
- emitter lifecycle [verified]: Every effect needs a start, an end and an owner that cleans it up. Test: Live effect count returns to zero after a fight.
- particle collisions [draft]: Use depth or simple planes unless the bounce matters to play. Test: Cost stays flat as scene detail grows.
- photosensitive flash limits [verified]: Count brightness swings of 10% or more. Stay under about 3 per second or 20% of the screen, and watch saturated red separately. Test: Effects stay at or under 3 flashes in any second, or under 20% of the screen.
- cloth and hair secondary motion [verified]: Drive a few helper bones with damped springs and collide only with simple shapes. Test: No explosion after a teleport.
- distance sound delay [verified]: Delay the sound of far events by distance divided by 343 meters per second; the flash comes first. Test: The sound arrives within 50 ms of the expected time.
- vfx particles [verified]: Show gameplay meaning first, beauty second. Test: Players read danger areas correctly.
- physics and vehicles [draft]: Choose stable and predictable over exact; players notice jitter more than error. Test: Ten minutes of play shows no jitter or explosion.

## Official references (check the version you use)
- Particle sub-emitters: Sometimes a visual effect cannot be created with a single particle system alone. Sometimes a particle system needs to be spawned as a response to something that happens in another particle system. Fireworks are a good example of that. They u [godot-docs: tutorials/3d/particles/subemitters.rst]
- ParticleEdit.emitter_distance: Distance to keep particles away from the emitter. float shown as "Emitter Distance" [blender: ParticleEdit]
- Emitter mode: When you assign a sub-emitter, you don't see it spawn right away. Emitting is disabled by default and needs to be enabled first. Set the Mode property in the Sub Emitter group of the ParticleProcessMaterial to something other  [godot-docs: tutorials/3d/particles/subemitters.rst]
- VisualShaderNodeParticleMeshEmitter.surface_index: Index of the surface that emits particles. use_all_surfaces must be false for this to take effect. member int [godot: modules/visual_shader/doc_classes/VisualShaderNodeParticleMeshEmitter.xml]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>

## telegraph.png
Make: two ground markers seen from above
File: RGBA .png, 512 by 256: danger marker centered in the left cell, safe marker in the right; one cell covers cell_m meters
Brief: {"cell_m": 10, "danger_radius_m": 2.631, "safe_radius_m": 3.551}

<notes>
# Context for: danger marker safe area readability color blind contrast

## Concepts
- danger area markers [verified]: Draw the danger marker at the exact size of the damage area and give danger and safe areas different shapes. Test: The edge is within 10 cm of the damage radius.
- effect readability [verified]: Reserve the brightest colors and shapes for danger. Test: Testers spot the threat in a busy scene.
- color contrast [verified]: 4.5:1 for standard text, 3:1 for large text, 7:1 in high contrast mode. Automate contrast checks with these ratios. Test: Text reaches 4.5:1 and large text 3:1.
- game only cooldown feedback [verified]: Show readiness with shape, light and sound, not color alone. Test: A color-blind tester knows when it is ready.
- vfx particles [verified]: Show gameplay meaning first, beauty second. Test: Players read danger areas correctly.
- responsive layouts [draft]: Anchor to edges and safe areas, not pixel positions. Test: Layout holds from 16:10 to 32:9.
- color space [verified]: Mark color images as sRGB and data maps as linear. Test: A 50% roughness map reads 0.5 in the shader.
- occlusion [draft]: Mark hidden areas as unknown rather than inventing detail silently. Test: Each unseen area is flagged in the notes.

## Official references (check the version you use)
- Camera.show_safe_areas: Show TV title safe and action safe areas in this view. boolean shown as "Show Safe Areas" [blender: Camera]
- BrightContrastModifier.contrast: Adjust the difference in luminosity between pixels. float shown as "Contrast" [blender: BrightContrastModifier]
- EditorSettings.interface/theme/contrast: The contrast factor to use when deriving the editor theme's base color (see interface/theme/base_color). member float When using positive values, the derived colors will be darker than the base color. This contrast factor can be set to a negative value, which will  [godot: doc/classes/EditorSettings.xml]
- EditorSettings.text_editor/theme/highlighting/comment_markers/critical_color: The script editor's critical comment marker text color. member Color These markers are determined by text_editor/theme/highlighting/comment_markers/critical_list. [godot: doc/classes/EditorSettings.xml]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>

## material.png
Make: a tiling worn-paint metal material
File: RGB .png, four square panels left to right: base color, normal (green up), occlusion/roughness/metal, height
Brief: {"size": 256, "bump": 0.025, "paint": [0.427, 0.452, 0.358]}

<notes>
# Context for: texture material normal map metal roughness tile base color

## Concepts
- material maker [verified]: Build materials from nodes and expose a few settings. Source: Free node-based texture and brush tool built with Godot. Make original tiling materials at no cost. Test: Normal direction and roughness look right in the engine.
- color space [verified]: Mark color images as sRGB and data maps as linear. Test: A 50% roughness map reads 0.5 in the shader.
- texture maps [draft]: Pack grayscale maps into channels and size them by screen use. Test: No texture is sharper than the screen can show.
- texture estimation [verified]: Remove baked light and shadow from photos before using them as base color. Test: The texture looks neutral under a rotated light.
- validation [draft]: Normal direction and roughness look right in the engine. Test: A deliberately broken file fails this check.
- materials shaders [draft]: Share a few master materials and vary them with parameters. Test: New props need no new master material.
- reflections [verified]: Cheaply restores light lost on rough metals under image-based lighting; less accurate for small lights. Add it when rough metals look too dark. Test: White furnace test: a white rough metal must not darken.
- textures materials [draft]: Make tiling images and masks, and keep the layered source. Test: The texture tiles 4 by 4 with no visible seam.

## Official references (check the version you use)
- Normal-roughness texture: Similarly, the normal-roughness texture can be used to read the normals and roughness of objects rendered in the depth prepass. The normal is stored in the .xyz channels (mapped to the 0-1 range) while the roughness is stored in the .w channel. [godot-docs: tutorials/shaders/screen-reading_shaders.rst]
- ImageTexture.use_normal_map: Use image RGB values for normal mapping. boolean shown as "Normal Map" [blender: ImageTexture]
- Bent normal map: A bent normal map describes the average direction of ambient lighting. Unlike a regular normal map, this is used to improve how a material reacts to lighting rather than add surface detail. This is achieved in two ways: Godot only  [godot-docs: tutorials/3d/standard_material_3d.rst]
- GLTFDocument.TEXTURE_MAP_MODE_REMAP_TO_STANDARD_MATERIAL: Import the texture maps in the glTF file remapped to the most suitable texture slots based on Godot's StandardMaterial3D class. constant This is the default behavior. [godot: modules/gltf/doc_classes/GLTFDocument.xml]

A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.
</notes>
