# Studio Workspace V2
Hub-only work; existing rooms and assets remain intact.

## Retrain candidates (recorded before implementation)
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: a GUI layout editor must validate versioned typed layout documents, clamp transforms to the design canvas, and export an editable document separately from rendered markup. Reject invalid imports without changing the current design. Source: observed only.
- NEW under game-dev/geometry-and-asset-modeling/video-modeling: record actual timestamps, confidence and coordinate space for video-derived feature tracks; missing points remain missing, not invented poses. A monocular feature track is not a 3D skeletal solve. Source: observed only.

## Motion trial
Fetched the silent 4.03 MB CC0 video [Big City Life](https://commons.wikimedia.org/wiki/File:Big_City_Life.webm), authored by Coverr, source page checked 2026-12-29. Only the first eight seconds were analyzed at 12 fps, decoded at 640×360. 96 sampled frames; 95 contain observations, up to 12 points; 97 track IDs across the clip due to loss/reseeding. These tracks are anonymous image-space features, not person identities or a skeleton. Raw media was removed. No training, no redistribution of raw footage, no automatic rights clearance of depicted people. A motion JSON sample stores the source digest and observed coordinates; see `tools/studio_ui/motion_sample.json`. It is an analysis specimen, not validated production animation.

Reference leads only: [Forward lunge](https://commons.wikimedia.org/wiki/File:Strength_Training_Circuit-_Forward_Lunge.webm) (US federal work) and [Lunar hops](https://commons.wikimedia.org/wiki/File:Bunny_hopping_on_the_Moon.webm) (NASA public-domain US footage). No extraction or inspection claimed for either. Check local personality and redistribution rights independently.

Optional MediaPipe adapter uses local verified model and VIDEO mode ([API](https://developers.google.com/edge/api/mediapipe/python/mp/tasks/vision/PoseLandmarker)). It preserves observed landmarks and estimated world coordinates. It does not synthesize missing joints or create a metric FBX/BVH rig. MediaPipe is not installed in the development environment; actual pose inference is untested.

## Use
Open the Studio Hub HTML generated with `python tools/gdk_studio.py --project-dir . --studio designer --out studio.html` (or `git gdk studio --studio designer` from an attached game). The sidebar retains every previous room and adds GUI Designer and Motion Capture.

- GUI Designer: choose a template or add panels, labels, buttons and progress bars. Drag the element on the 960×540 canvas or set exact position and dimensions in the inspector. Arrange layers, preview, export versioned JSON or a standalone HTML visual layout. JSON import is validated before replacing the current layout. No engine runtime behavior is automatically wired.
- Motion Capture: load the included actual feature-track sample or your own motion-track JSON. Load matching local source footage if you have rights. Use the frame scrubber and trail display to inspect tracks. Select an export frame range and save JSON, CSV or animated glTF markers. Markers are image-space QA visualization with stepped movement and hidden missing observations, NOT a reconstructed metric skeletal rig.
- Extract locally: `python tools/motion_extract.py INPUT --out clip.json --source SOURCE --license LICENSE --rights-confirmed`. Use `--method pose --model LOCAL.task` for optional MediaPipe (install SDK after approval; use the official model and record version/hash). Source file is never uploaded. Feature mode uses only NumPy/FFmpeg and tracks high-texture moving patches; it is sensitive to camera motion, occlusions and repeated patterns. Use a stationary camera, full body and good light for pose inference.
- Browser dependency: no remote scripts, libraries, network APIs or installation required by the standalone workbench. Individual source links open online. Visual layouts and imported videos are local session state; export to persist.

## Validation
- PASS: Tier 0 repository smoke gate, 27 tests.
- PASS: 22 focused studio tests (including seven workspace/motion tests and previous exchange/studio checks).
- PASS: generated full nine-room HTML; embedded script Node syntax check; actual 96-frame source trial; glTF marker output buffer/accessor/channel structural validation (97 markers, 194 channels).
- SKIPPED: MediaPipe SDK is absent; no model inference or engine retarget test.
- SKIPPED: interactive visual browser smoke test; local Chromium binary absent and the browser security policy disallows the local file URL. The standalone HTML is the actual interface preview, not a screenshot. Tier 1 full suite not run.
- No game-engine animation shipping claim. The visual GUI export is a layout with no application business logic.
