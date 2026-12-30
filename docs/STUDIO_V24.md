# Studio V24 — workspace layout and animation overview
Retrain candidates before changes (source: observed only):
- NEW under camera-controls / animation visualization: separate measured XY trace from the orbit camera’s 3D display plane, never infer Z, preserve source frame; bounds fit trajectory and optional actual asset geometry, input-triggered coalesced repaint, prop-only explicit model pairing with frame delta.
- NEW under animation-timeline: map visible range to valid frame indices, show authored events and measured telemetry rather than fabricated keys, keep one authoritative playhead, bound rendering cost, and preserve linked sound and patch contracts.
- NEW under UI/accessibility: responsive docked workspace with one global room switcher, alternate navigation layout, a large viewport, outliner, inspector and timeline; preserve all prior element IDs and handlers, keyboard controls, and compact/mobile layout.

## Historical comparison and implementation

The supplied older ZIP (tools/gdk_studio.py, Dec 29) and V23 had identical 2,543-byte animation HTML sections. The historical difference was horizontal navigation versus the later fixed sidebar; the old model room, not animation room, had an orbit camera. V24 restores the wide top workspace strip by default while retaining ten rooms, the optional sidebar, compact mode, navigation hide/show, search and patch export. The Overview command displays all ten workspaces with actual embedded asset counts and routes into their existing editors.

Animation now uses three linked docks (outliner, orbit viewport, timing inspector) and a bottom timeline. Focus view hides side docks for extra viewport area. The appearance uses an original graphite / indigo / warm-amber design, compact controls, readable panel hierarchy, responsive breakpoints, keyboard focus and clear state labels. It does not copy Blender's interface.

- Orbit supports left or middle drag, Shift-drag pan, mouse wheel/pinch zoom, keyboard arrows, F fit, camera presets and explicit optional prop preview. Original planar diagnostic view, sprite PiP, timing sliders, layer visibility, linked audio and patch controls are preserved. The layer outliner supports solo and show all. Hidden planar painting is skipped to avoid duplicate rendering; it redraws when selected.
- Imported trace data are XY only; the orbit view uses display Z=0 for the measured trace. It can show a separately selected actual model mesh with XY translation from the prop trace. That is not a native animation-curve, bone/deformation or 3D motion-capture solution. The packaged demo explicitly associates the provided `slide_trace.json` with `crate_animated.glb`; no inferred mesh pairing in arbitrary projects. The renderer is a bounded CPU triangle preview (4,200 triangle maximum), not full production material rendering.
- Timeline displays source frame samples, release/contact/SFX markers, a playhead and source speed telemetry. Drag to scrub; zoom, scroll and fit the visible range; keyboard arrows, Home and End. Timing edits stay in the inspector and follow the existing patch contract. Source telemetry is not recomputed when playback FPS changes. No invented keyframes. High-frequency readout's aria-live is off to avoid repetitive announcements.
- Build from the CLI with `--studio anim` to open Animation. Optionally pass `--animation-preview-model EXACT_FILENAME` with precisely one prop clip and one matching model filename to declare a visual preview pair. V24's standalone build starts in Animation and preserves all prior embedded assets, project ID and workspace ID.

## Verification and limitations

- Independent Studio regression on isolated local Git metadata: 114/114 passed (29.104s); two additional workspace integration tests passed separately, 116 total across those runs.
- Later final focused workspace, view, timeline and legacy interface tests: 15/15 passed. New mock-DOM tests include pointer cancellation, range/scrub, source markers, paired prop geometry, mode switch, coalesced redraw and camera bounds.
- V24 generated HTML script syntax passed and every V23 ID/tag/inline-handler contract is preserved (395 prior IDs; 430 unique total). Payload differs only by the initial room and explicit preview association. No original file removed.
- Real browser visual QA, actual mobile/touch/GPU performance, screen-reader announcements and native engine animation remain UNCHECKED. Chromium wrapper exists but cannot launch the missing executable. Expanded browser smoke test included for follow-up; mock-DOM and geometry tests do not establish visual certification.
- Independent design and animation/timeline reviews approve within tested scope. No changes to model weights, personal skills or external Git.
