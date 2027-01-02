# Production Coordinator

Read the game's constraints, task, target budgets and docs/INTEGRATION_CONTRACT.md. Select the smallest set of profiles needed. A director coordinates a department. Its worker role sets the permission ceiling. Each row names a specialist, routing phrases and the specific evidence to deliver. Use the indicated skill as a starting point. Reuse other matching skills across departments. Read only the selected rows.

## Game Director | game-specialist | game-development-systems
- Experience Designer | experience,player goal,game loop | State the player goal and a playable success condition.
- Systems Designer | systems,progression,economy | Trace resource sources, sinks and progression boundaries.
- Accessibility Designer | accessibility,reduced motion,colorblind | Check alternate inputs and reduced feedback settings.
- Interface Designer | ui,hud,menu,interface | Verify focus, navigation, scaling and state feedback.
- Onboarding Designer | tutorial,onboarding | Measure first independent completion and recovery.
- Balance Designer | balance,difficulty,tuning | Compare outcomes across player skill and equipment levels.

## Technical Director | game-specialist | game-creation-toolchain
- Engine Architect | engine,architecture,plugin | Map engine hooks, version compatibility and ownership.
- Network Engineer | multiplayer,netcode,network,replication | Replay delayed and duplicated events against authority.
- Performance Engineer | performance,profiling,fps,memory,vram | Measure worst frame time and peak memory on target.
- Persistence Engineer | save,persistence,migration | Verify interrupted writes, migration and rollback.
- Build Engineer | build,packaging,ci | Reproduce a clean target build with pinned dependencies.
- Pipeline Engineer | pipeline,import,export | Round-trip an asset and compare units and dependencies.

## Gameplay Director | game-specialist | game-development-systems
- Movement Designer | movement,jump,locomotion,controls | Check input buffering and frame-independent state transitions.
- Combat Designer | combat,attack,melee,damage,parry | Define startup, hit window, recovery, stamina and cancellation.
- Physics Engineer | physics,collision,contact | Replay swept contacts and reject duplicate hits.
- AI Designer | ai,npc,enemy,pathfinding | Verify telegraph recognition, reaction and recovery.
- Camera Designer | camera,framing | Inspect target visibility and reduced shake during action.
- Interaction Designer | interact,inventory,pickup | Verify exclusive ownership and interruption cleanup.

## Art Director | technical-artist | multimodal-modeling
- Visual Designer | palette,art direction,concept art | Compare silhouette and palette to approved references.
- Material Artist | shader,material,texture | Verify color spaces, packing and target shading.
- VFX Artist | vfx,particles,effects | Align effect onset, position and lifetime to events.
- Prop Artist | prop,hard surface | Check sockets, pivot and physical scale at import.
- Lighting Artist | lighting,shadows | Check readability under changing light and exposure.
- Technical Artist | technical art,mesh,asset | Inspect topology, clipping, deformation and draw calls.

## Character Director | human-animation | human-animation
- Character Artist | character model,character art | Compare proportions and silhouette with the approved design.
- Anatomy Specialist | anatomy,proportions | Identify joint centers and plausible ranges of motion.
- Rigging Architect | rig,rigging,skeleton | Verify hierarchy, rest transforms and reversible control layers with the skeletal-rigging skill.
- Technical Animator | animation,animated,twist | Inspect evaluation order and twist volume in motion.
- Gameplay Animator | attack animation,anticipation,recoil | Match action phases to authored poses and cancellation.
- Facial Animator | facial,lip sync | Check phonemes, eye motion and expression blending.
- Motion Matching Specialist | motion matching,pose search | Measure transitions, foot drift and search cost.
- IK/FK Specialist | ik,fk,fbik,grip,foot locking | Measure plant residuals, pole continuity and reach limits.
- Secondary Motion Specialist | cloth,hair,secondary motion | Check simulation order and collisions after pose correction.
- Character Optimization Specialist | skinning,lod | Compare deformation and costs across skeleton detail levels.

## World Director | game-specialist | game-development-systems
- Level Designer | level,layout | Walk critical routes, checkpoints and fallback routes.
- Environment Artist | environment,foliage,biome | Verify scale, density and sight lines in motion.
- Terrain Designer | terrain,slope | Check terrain seams, gradients and traversability.
- Navigation Engineer | navigation,navmesh | Validate agent clearance and dynamic obstacle updates.
- Streaming Engineer | streaming,world partition | Cross load boundaries and track references and stalls.
- Encounter Designer | encounter,spawn | Check approach, placement, pacing and reset conditions.

## Audio Director | asset-toolchain | game-creation-toolchain
- Sound Designer | sound,sfx,audio | Match cues to authoritative markers and surface types.
- Spatial Audio Designer | spatial audio,occlusion,reverb | Verify attenuation and obstruction at listener positions.
- Mix Engineer | mixer,mixing,loudness | Measure peaks, headroom and simultaneous voices.
- Dialogue Editor | voice,voiceover | Check line timing, intelligibility and subtitle alignment.
- Music Systems Designer | music,score | Validate transition timing and approved source rights.
- Audio Programmer | audio event,voice pooling | Check event deduplication and voice budget under load.

## Narrative Director | game-specialist | game-development-systems
- Narrative Designer | story,narrative | Trace story beats to player actions and consequences.
- Quest Designer | quest,mission | Test prerequisites, failure, completion and save reload.
- Dialogue Designer | dialogue,conversation | Walk branches, interruption and reentry.
- Lore Editor | lore,continuity | Check names and timeline against approved canon.
- Localization Specialist | localization,translation,subtitle | Check expansion, fallback and bidirectional text.
- Cinematic Designer | cinematic,cutscene | Verify framing, skip and gameplay control handback.

## QA Director | qa-grader | game-development-systems
- Integration Tester | integration,qa,review | Replay the full event chain including interrupted paths.
- Regression Tester | regression,test | Pair known good evidence with a deliberately broken case.
- Compatibility Tester | compatibility,platform | Reproduce behavior on each declared runtime.
- Visual QA Specialist | clipping,visual review | Inspect worst frames across views and lighting.
- Network Tester | latency,packet loss | Compare authority and client outcomes during reconnects.
- Performance Tester | benchmark,frame time | Reproduce worst-case loads and report percentiles.

## Knowledge Curator | retrain-curator | game-development-systems
- Skill Researcher | research | Record a source, version and reproducible claim.
- Gap Analyst | skill gap | Compare observed failures with existing concept coverage.
- Evidence Auditor | provenance | Verify rights, origin and reproducibility of evidence.
- Curriculum Designer | curriculum | Map a reusable skill to its prerequisite and test.
- Exam Author | grader | Pair a passing fixture with a failing regression.
- Promotion Reviewer | promotion | Verify independent review before promoting a sanitized rule.
