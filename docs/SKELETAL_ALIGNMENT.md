# Skeletal alignment and capture compliance
Hub-only tool. Does not alter existing production rigs or clips.

## Retrain candidates (recorded before implementation)
- NEW under game-dev/rigging-and-animation/skeletal-rigging/retargeting: preserve captured joints, explicitly distinguish camera-plane vs inferred 3D vs calibrated world, and refuse to fabricate unobserved limbs. Record every correction, validate on output. Source: observed only.
- NEW under game-dev/tools-and-content-pipeline/capture-workflow/motion-capture: repair only short bounded gaps with valid endpoints; report unresolved frame ranges, contact labels and post-repair compliance independently. Source: observed only.
- NEW under game-dev/rigging-and-animation/skeletal-rigging: target bone-length fitting is positional alignment, not a skin/rotation retarget. Do not claim engine compliance until verified on target rig. Source: observed only.

## Studio workflow
1. Open Motion Capture → Skeletal alignment. Import a canonical skeleton JSON, send an actual MediaPipe pose-estimate clip from the capture workspace, or load the intentionally corrupted synthetic QA demo.
2. Inspect original (blue) vs current (mint) in front, side or oblique views. Use playback, frame scrub and a finding's jump-to-frame button. The viewport is fixed across the clip to expose root drift.
3. Repair isolated spikes and short occlusions, optionally smooth, and align all measurable parent-child lengths to the source median or an explicitly supplied target. The raw clip stays unchanged; original/current JSON and a full audit can be exported.
4. Select a joint and manually set XYZ for the current frame. Image-plane depth is locked at zero. Import/export a target JSON (`gdk-skeleton-target/1`, matching units, lengths keyed by child joint). Undo up to 12 operations, or restore original.
5. In calibrated world data, explicitly label planted ankles on each relevant frame and optionally enter the calibrated minimum ankle height. Contact lock solves a two-bone knee/ankle chain without stretching. Unreachable constraints, manual conflicts and missing inputs remain visible. Mark looping clips for endpoint checks.
6. Run compliance again. Review warnings and skipped checks. A 3D positional glTF export requires zero failures and warnings; it contains 16 joint nodes and local translation tracks, not skinning or rotation retargeting. JSON is available even when unresolved, for further editing.

## Audit profile
| Check | Threshold or condition |
|---|---|
| Missing or low confidence | Observed confidence below 0.5; bounded interpolation explicitly labeled with confidence 0 |
| Timestamp continuity | Deviation from 1/fps beyond max(2 ms, 10% of frame period) |
| Bone length | Over 5% from target |
| Isolated jump | Warning above 15% torso reference scale from neighbor interpolation |
| Joint bend | Warning below 10 degrees; degenerate limbs fail |
| Ground/foot contact | World calibration and explicit labels; more than 1 cm penetration or drift |
| Loop seam | Root-relative joint mismatch >2 mm world or 1% torso scale otherwise |

The repair pass removes only isolated strong outliers (>22% torso scale, neighboring positions <18% apart), interpolates between trusted endpoints for at most 3 consecutive frames by default (configurable 0–10), and uses optional 25% neighbor interpolation for smoothing. It does not fill endpoint or long gaps. It skips fixed-length projection on planted frames to preserve contact constraints; unresolved lengths remain failures. Manual points are not overwritten. The profile cannot establish capture accuracy, anatomical rotation limits, hand/finger motion, skin deformation, signed twist, target engine compatibility, physical ground contact from monocular estimates, or ownership/licensing of external inputs. Existing generic feature-point video tracks cannot be treated as skeletons. MediaPipe installation and matching pose model are required for new pose estimation; not bundled. No automatic training approval.

## QA fixture
The 45-frame, 30 fps, 16-joint synthetic fixture contains 2 missing wrist positions, a spike, a displaced knee and a low-confidence wrist. The default repair reduces 7 failures and 3 warnings to 0/0, with 7 correction events. This is a deterministic unit-test fixture, not a real captured person or evidence of universal repair performance. Audit exports retain unchecked categories.
