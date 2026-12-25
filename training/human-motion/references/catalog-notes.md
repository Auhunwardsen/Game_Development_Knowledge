# Reference inventory and rights
Retrieved 2026-12-25 from https://raw.githubusercontent.com/EricGuo5513/HumanML3D/main/index.csv (official project https://github.com/EricGuo5513/HumanML3D). The CSV is an unchanged factual index, not motion data. 14,616 distinct clip IDs, 11,715 distinct source paths, 18 source collections. Multiple segments may share a source. The clip IDs and paths are pointers, not downloaded recordings, reviewed papers, or usable pose sequences. These entries are explicitly **NOT CLEARED FOR TRAINING**; the underlying collection includes AMASS and HumanAct12, which have separate terms. No HumanML3D clip was used in this run.

The separate recording manifest lists actual CC BY 4.0 human capture BVH files downloaded from HOLD and ExpTech G1 Moves, with per-file SHA-256, URLs, unit conventions and splits. Raw captures are not included: fetch them using the manifest and check rights, hashes, and approvals. The previous 25 captured recordings were training inputs; eight newly downloaded HOLD recordings were reserved for validation and test. No claim of independent subjects.

Additional reference targets (not acquired or trained):
- AddBiomechanics: https://addbiomechanics.org/download_data.html — ground reaction force, kinematics, inverse dynamics; CC BY 4.0 per project, individual terms still matter; archive endpoint returned HTTP 503 at acquisition attempt.
- AMASS: https://amass.is.tue.mpg.de/ — scientific research restrictions; inspect each constituent source and body-model license.
- HumanML3D: https://github.com/EricGuo5513/HumanML3D — text-conditioned movement; mixed underlying rights.
- OpenSim: https://github.com/opensim-org/opensim-core — musculoskeletal dynamics and constraints.
- DeepMimic/MimicKit: https://github.com/xbpeng/MimicKit — physical motion imitation and task-conditioned policies.
- Motion Matching: https://github.com/orangeduck/Motion-Matching — retrieval and trajectory control.
- Additional references in mechanics/sources.md, covering motion retargeting, hand/face tracking, multi-person interaction and game-engine integration.

Licensing gates: include only explicitly authorized source versions; store provenance, license text and attribution; gate research-only data from commercial models, test assets and generation; preserve subject/privacy rights. Record derived model lineage. Public accessibility is not itself a license. No claim that catalog entries have all been individually inspected.
