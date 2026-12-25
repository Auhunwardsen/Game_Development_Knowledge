# Research and tool index (reviewed 2026-12-25)

Sources below support the practical synthesis in movement.md and production.md. This is an index and original synthesis, not redistributed datasets or trained weights. Check exact versions and asset licenses before downloading/training/distributing. Research-only materials may be read for conceptual education; do not import restricted motion data into commercial outputs.

| Source | What to learn / use | Rights and limits |
|---|---|---|
| [CMU Graphics Lab MoCap](https://mocap.cs.cmu.edu/) | 2,605 trials; locomotion, interactions, activities and situations; ASF/AMC files and format notes | commercial product use stated; direct resale prohibited, including converted data; no crawling; verify training/redistribution scope |
| [AMASS](https://amass.is.tue.mpg.de/) / [license](https://github.com/nghorbani/amass/blob/master/LICENSE.txt) | standardization, SMPL-family body motion, corpus diversity | noncommercial scientific research; underlying model/data terms separate |
| [LaFAN1](https://github.com/ubisoft/ubisoft-laforge-animation-dataset) | temporal inbetweening, transition benchmark | dataset CC BY-NC-ND 4.0; no commercial or derivative redistribution |
| [Motion-X](https://motion-x-dataset.github.io/) | whole-body motion and annotations | annotation CC BY-NC-SA; component terms differ |
| [KIT Whole-Body Database](https://motion-database.humanoids.kit.edu/list/motions/) | walking, balance, climbing, bimanual grasp, object trajectories | individually verify dataset terms; public access is not permission |
| [KIT grasp recordings](https://motion-database.humanoids.kit.edu/details/datasets/3534/) | finger joint angles, object and arm tracking, multiple objects and subjects | check exact dataset rights |
| [KIT bimanual manipulation](https://motion-database.humanoids.kit.edu/details/datasets/3321/) | two hands plus whole body and object 6D trajectories | check exact dataset rights |
| [GRAB](https://grab.is.tue.mpg.de/) / [license](https://github.com/otaheri/GRAB/blob/master/LICENSE) | coordinated grasp, body pose, contact and object transforms | noncommercial research and subject restrictions |
| [BEAT](https://github.com/RayMusk/BEAT) | speech-aligned gesture, facial blendshapes, expressive motion | verify data, audio, model and code licenses separately |
| [OpenFace](https://github.com/TadasBaltrusaitis/OpenFace) / [action units](https://github.com/TadasBaltrusaitis/OpenFace/wiki/Action-Units) | facial landmarks, gaze, visible facial actions | confirm code/model/data commercial rights; AUs do not prove emotional state |
| [Social Signal Interpretation](https://github.com/hcmlab/ssi) | timestamped gesture, head movement, multimodal sensor analysis | verify specific component licenses |
| [OpenSim](https://github.com/opensim-org/opensim-core) | musculoskeletal modeling, IK, dynamic simulation | Apache 2.0 core; check model assets |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | 33 body landmarks plus separate hand/face tracking | Apache 2.0 code; verify model assets; monocular depth/occlusion limitations |
| [FreeMoCap](https://github.com/freemocap/freemocap) | local markerless multiview capture | AGPL 3.0 code; review obligations |
| [FlowHMR](https://github.com/flowhmr/flowhmr) | physically informed monocular motion reconstruction | Apache 2.0 code; check weights/dependencies |
| [GVHMR](https://github.com/zju3dv/GVHMR) | global motion from moving-camera footage | verify license and SMPL dependencies before use |
| [Kimodo](https://github.com/nv-tlabs/kimodo) | controllable kinematic motion diffusion | Apache 2.0 code; checkpoints separately licensed |
| [SinMDM](https://github.com/SinMDM/SinMDM) | generate variations from a single motion sequence | MIT code; source sequence and weights have separate rights |
| [MimicKit](https://github.com/xbpeng/MimicKit) | lightweight physics motion imitation, AMP / DeepMimic methods | Apache 2.0 code; assets separate |
| [DeepMimic](https://github.com/xbpeng/DeepMimic) | reference pose tracking and reinforcement-learning physical control | MIT code; deprecated in favor of MimicKit |
| [Motion Matching implementation](https://github.com/orangeduck/Motion-Matching) | trajectory and foot feature search, inertia-based blends, learned alternative | MIT code; animation data separate |
| [Learned Motion Matching paper](https://www.theorangeduck.com/page/learned-motion-matching) | compression/scalability of neural motion controllers | study publication; verify implementation/data terms |
| [Unreal Game Animation Sample](https://dev.epicgames.com/documentation/en-us/unreal-engine/game-animation-sample-project-in-unreal-engine) | Pose Search, movement model, motion matching | Epic sample/engine terms, not public domain |
| [Unreal Motion Warping](https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-warping-in-unreal-engine) | align root motion to interaction targets | official docs |
| [Unreal Pose Warping](https://dev.epicgames.com/documentation/en-us/unreal-engine/pose-warping-in-unreal-engine) | adapt stride and orientation to locomotion | official docs |
| [Unreal FBIK](https://dev.epicgames.com/documentation/en-us/unreal-engine/control-rig-fullbody-ik-in-unreal-engine) | procedural ground and reach constraints | official docs |
| [Unreal IK retargeting](https://dev.epicgames.com/documentation/en-us/unreal-engine/ik-rig-animation-retargeting-in-unreal-engine) | different skeleton sizes, preserve contacts | official docs |

## Acquisition checklist
For each external file record exact source URL, project/version or commit, filename, SHA256, copyright/license, permitted use (research, training, generation, distribution), dependencies, consent and known domain gaps. Keep restricted materials outside production paths. For user footage record consent and permission to retain/use. Download only needed files through authorized access; do not bypass registration. Evaluate on held-out subjects/actions, not just training examples. 

## Complex motion sources (expanded 2026-12-25)
| Source | Coverage and use | Rights / caveats |
|---|---|---|
| [HOLD, RAI Institute & Boston Dynamics](https://github.com/rai-opensource/hold) | 552 trajectories including mirrored versions; 120 Hz human capture, multi-speed locomotion, push responses, step/reach, lifting, carrying, chair/box interactions; BVH at 100% and 80% scale | CC BY 4.0; attribute contributors; do not mistake robot retargets for original human recordings |
| [ExpTech G1 Moves](https://huggingface.co/datasets/exptech/g1-moves) | 60 captured clips across dance and other skills, original 51-joint BVH/FBX alongside robot trajectories and policies | CC BY 4.0 dataset; select /capture/ files for humans, verify any other assets separately |
| [AddBiomechanics](https://addbiomechanics.org/download_data.html) | scaled skeletons, measured ground reaction forces and inverse-dynamics estimates; evaluate dynamics, not only appearance | CC BY 4.0 according to project; verify selected subdataset and model terms |
| [Inter-X](https://github.com/liangxuy/Inter-X) | multi-person motion, interaction timing and relationship annotations; paper/code research | requires research authorization for dataset; do not treat as commercial training data |
| [AIST++](https://google.github.io/aistplusplus_dataset/) / [motion-only downloads](https://google.github.io/aistplusplus_dataset/download.html) | 1,408 dance sequences, genre differences and full-body timing | verify annotation and original data terms separately; use motion only, not bundled music |
| [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) and [Library 2](https://quaternius.com/packs/universalanimationlibrary2.html) | authored game-ready directional locomotion, crawling, swimming, sitting, parkour, object action; FBX/GLB/Blend | CC0, some download tiers paid; animations are stylized/authored, not evidence of measured biomechanics |
| [Kinemiq CC0 animation releases](https://github.com/Kinemiq/free-game-animations) | 35 CC0 retargeted examples based on Quaternius, including climb, sit/stand, jump phases, pick-up, roll | CC0 claimed for these releases; other marketplace files may differ |
| [FORM-HOI](https://nvidia-isaac.github.io/FORM-HOI/) | human-object interaction trajectories and markerless collection pipeline | dataset page states CC BY 4.0; check file availability and specific terms |

## Large-scale reference inventory
- [HumanML3D official index](https://raw.githubusercontent.com/EricGuo5513/HumanML3D/main/index.csv): downloaded and counted 14,616 clip IDs, 11,715 distinct source paths across 18 source collections. Metadata only; mixed underlying licensing, not cleared/used for training. See mega-catalog-summary.json for checksum and counts.
- Eight additional HOLD source captures reserved as four validation and four test recordings for the million-update experiment. The active prior remains the original 1,000-fit selection because further optimization failed to improve validation. See mega-training-report.json for measured results.
