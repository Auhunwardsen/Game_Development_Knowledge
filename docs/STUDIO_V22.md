# Studio V22 — unified 3D viewport and compatibility candidates

Retrain candidates, recorded before implementation (source: observed only):
- NEW under camera-controls: one shared, clamped camera model across geometry and GPU inspectors; pointer/touch/keyboard gestures, fit views, frame-coalesced redraw, pixel budget and hidden-room pause.
- NEW under materials-shaders: source material channels use bounded textures; glTF linear roughness/metallic/occlusion with base-color sRGB; explicit cutout/fallback semantics, no claim of engine parity.
- NEW under skeletal-rigging: compute bind-world basis conversion for rotated target joint axes with explicit opt-in and compatible world rest directions; preserve old strict behavior; reject ambiguous transforms.
- NEW under contact-detection: report persistent foot contacts from position and velocity and support deterministic two-bone contact correction in a separate trial, not an automatic alteration of captures.
- NEW under motion-systems: improve non-skeletal local-video tracking against global exposure shifts by normalized patch comparison and forward/reverse agreement; reject repetitive/low-contrast patches; pose landmark confidence and finite-coordinate gates retain missing data rather than fabricate it.

## Usage and design
Open Models. Geometry mode retains shaded/wireframe/normal/silhouette checks. Material mode uses the same camera, visible parts, and tuning transforms; source material factors are used by default, and roughness/metallic sliders switch to manual overrides. Textures load only after opening Material mode; disable embedded textures to free their GPU objects. Drag or arrow keys orbit, shift-drag or Pan pans, wheel/pinch/+/- zooms, Fit or F frames visible geometry, Home resets, select standard orientations, Expand toggles browser fullscreen. Part search, selection, solo/show-all, notes and patch exports remain available. Quality can be changed locally without navigating away. Pixel caps: Eco 400k, Balanced 900k, High 1.6M; CPU triangle caps 2.5k/8k/18k. GPU caps remain 8k/30k/80k. The source generator still samples a maximum 1,200 triangles per part. No continuous animation loop for model inspection.

Material preview reads base color, metallic/roughness, occlusion and normal maps when embedded PNG/JPEG and UV0 are available, with a bounded subset of glTF material factors and alpha masking. It uses GGX-style direct lighting, derivative tangent basis (where supported), and ambient approximation; no HDR environment, UV transform/alternate UV sets, sampler-specific wrap, sorted transparency or full engine shading parity. BLEND materials are explicitly shown opaque. Manual factors do not alter source files. Texture decode limits: eight textures per model, 512×512 max, 1 MiB raw PNG budget per model, 4 MiB encoded aggregate.

Motion Capture → Skeletal Alignment: set a calibrated minimum ankle Y in meters, then Suggest planted ankles. Low-speed, near-ground stretches need at least 3 frames. Existing explicit true/false labels remain unchanged; candidate labels are undoable. Existing two-bone contact lock is a separate Repair action and never fabricates depth or stretches unreachable limbs.

CLI retarget: add `--allow-rest-axes` to explicitly map rotated local joint bases. It converts bind-relative rotation into a compatible target joint basis; differing world rest bone directions, nonunit transforms, unsupported hierarchy and scale still reject. Strict V21 path remains default.

Video extraction: local feature mode now uses illumination-normalized patch matching, ambiguity rejection, and forward/reverse checks. Actual pose inference remains optional, using an authorized local MediaPipe model; no pose model or recorded video was added.

## Verification and limitations
- Native shader compile, link and 32×32 test triangle readback PASS with and without derivative extension on Mesa llvmpipe; center RGBA [193,133,85,255]. Not WebGL browser/device timing or a material-map fidelity test.
- Rotated local-axis weighted mesh trial: expected vertex [−1,2,0] after 90° source bend, source target hash unchanged. Godot 4.8 stable native GLB import PASS (1 skeleton, 1 weighted mesh, 1 rotation track). First invocation lacked fixture path; corrected setup and single retry passed.
- Known synthetic exposure shift +70 with 5px horizontal / 3px vertical movement: exact integer displacement and reverse match; flat and repetitive patches rejected. Not real-world human pose accuracy.
- Camera core tests cover bounds, shared transforms, frame coalescing, pixel budgets and navigation. Example 2,000 arithmetic camera updates took 2–19 ms in several Node runs; not frame time. Browser binary missing (Chromium installation path unavailable). Desktop/mobile GUI behavior, actual WebGL frame rate, native Unity/Unreal and broader Tier 1 are unverified. Native Godot import does not certify all rigs. Blender native reference exists from previous V20, no new Blender render performed. No independent human/agent approval.
- Studio regression suite 100/100 passed; Tier 0 27/27 passed. Final HTML syntax and required model controls verified.
