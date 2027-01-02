# Motion, effect and sound terms
How to read the columns: [README](README.md). Cards for the work itself: [Creator Studio basics](../../skills/creator-studio/SKILL.md), [skeletal rigging](../../skills/skeletal-rigging/SKILL.md), [attack cohesion](../ATTACK_COHESION.md). Source for browser sound: [spatial sound](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API/Web_audio_spatialization_basics).

## Characters
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Skeletal Animation; Control Rig; IK (Inverse Kinematics); Full-Body IK; Foot IK / Foot Placement | Bones move skin; IK starts from hand or foot and solves back | Knees snap straight; feet hover on steps. Check: slope, stair and crouch | part: pose, foot and weapon IK; flat ground only |
| Animation Blending; Additive Animation | One move runs into the next; additive lays a breath or hit on top | Pose jumps; additive built on the wrong base pose. Check: step through the join | part: blend yes, additive no |
| Blend Spaces; State Machines; Motion Matching | Mix by speed and direction; rules for what may follow; or search recorded motion for the best next pose | Feet of a walk and a run out of step. Check: every allowed change from either foot | engine |
| Root Motion; Motion Warping | The clip moves the body; warping stretches it to reach the target | The body slides when both clip and code move it. Check: one owner of movement | part: root motion; no warping |
| Procedural Animation; Secondary Motion; Cloth Simulation | Worked out instead of keyed: lag, sway, hanging cloth | Everything lags equally. Check: heavy parts stop later than light ones | part: springs, and skirts and shirt hems from the Clothes tool; hands press cloth in a little |
| Ragdoll; Physical Animation | Physics takes the body, fully or in part | Explodes inside a wall. Check: trigger next to a wall and hand back control | no |
| Hair / Groom; Strand Hair | Cards for most, strands for heroes | Shows the scalp or the strip ends. Check: full circle | yes |
| Facial Animation; Blend Shapes / Morph Targets; Eye Shading; Skin Shading | Faces act: brows, lids, lips. Eyes need a wet shine and a lid shadow | Dead stare; only the jaw moves. Check: read the feeling with the sound off | part: jaw and skin; no face shapes |
| Retargeting | Moves a clip to another body | Hands miss the weapon, feet skate. Check: contacts again after each transfer | part: command line tool |

## Effects and physics
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Particle Systems; GPU Particles; Niagara-style VFX; Flipbook Textures; Soft Particles | Many small pictures. Flipbooks play a filmed puff; soft ones fade where they meet the ground | Hard line where smoke cuts the floor. Check: low camera beside the effect | part: sparks, dust, trails, rings |
| Fluid Simulation; Smoke / Fire Simulation | Simulate once, then bake to a flipbook for the game | Live simulation for a small torch. Check: cost against a flipbook | engine |
| Destruction; Fracture; Debris | Break along the material: wood splinters, stone chips | Pieces appear before the hit, or never go away. Check: hit frame; count pieces after 10 s | no |
| Rigid Body Physics; Vehicle Physics; Soft Body | Weight, contact, tires, squash | Jitter at rest, tunneling when fast. Check: stack of boxes, fastest throw | part: checks weight and wheels, does not simulate |
| Impact Effects | Spark, dust, mark and sound picked by both materials and timed to one frame | Same spark on wood and steel. Check: table of weapon against surface | part: compares material, sound and look |
| Screen-Space Effects | Picture tricks: outlines, speed lines, distortion | Break at the screen edge. Check: target half off screen | no |

## Game feel
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Hit Stop | Holds the hit for a few frames so it lands. Heavier hit, longer hold | Everything stops, effects too. Check: attacker and target hold, sparks go on | yes, whole scene |
| Screen Shake; Juice | Several small answers to one action: sound, flash, push, shake | All at full strength each time. Check: ten in a row, then mute one at a time | no |
| Camera Lag / Smoothing; Camera Look-Ahead | Calm follow, and more view ahead of the player | Frame rate changes it; swings on each turn. Check: 30 and 120 fps, quick left and right | no |
| Coyote Time; Input Buffering; Animation Canceling; Responsive Controls | Forgives a press slightly early or late; lets a move end early on purpose | Cancels skip the recovery that made it fair. Check: list which frames may be canceled | part: cancel frame is stored |
| Haptics / Rumble | The hit in the hand, matched to the sound | One long buzz. Check: eyes closed, tell light from heavy | engine |
| Easing Curves; Squash & Stretch; Anticipation; Follow-Through | Speeds up and slows down; keeps volume when squashed; wind-up before, settling after | Even speed looks robotic. Check: speed curve has one clear peak | part: no squash |

## Sound
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Spatial Audio; HRTF; Ambisonics; Doppler Effect | Where a sound is. HRTF uses the shape of the head, for headphones; ambisonics is sound from all around; Doppler is the pitch of passing things. Browsers can do HRTF and distance | Side to side only; front and back mixed up. Check: eyes closed, point at it | part: distance, no direction |
| Occlusion / Obstruction; Reverb Zones; Convolution Reverb | A wall dulls sound; each space has its echo. Convolution uses a recorded room | Cellar sounds like a field; echo jumps at the door. Check: clap in each room | no |
| Procedural Audio; Adaptive Music; Dynamic Mixing | Sound made by rules; music that follows the fight; quiet things step back for the warning | Music cuts mid-bar. Check: the warning is heard in the loudest second | part: made sounds and mix, no music states |
| Footstep Surface Detection; Ambient Soundscapes | Step sound by ground; a bed of wind plus rare single sounds | Same step twice in a row; a loop you can hear. Check: one minute with eyes closed | part: step sounds from the material, varied in Run, Brake, Turn |
