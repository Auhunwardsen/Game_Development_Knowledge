# Validation: Studio Exchange
- PASS: Tier 0 smoke, 27 tests (temporary local Git metadata created for archive audit; original archive had none).
- PASS: existing studio test suite, 12 tests.
- PASS: new exchange contract tests, 3 tests.
- PASS: generated HTML with original bundled GLB/WAV fixture; JavaScript syntax check via Node.
- SKIPPED: optional Playwright browser test; installed Chromium wrapper could not find its executable. No screenshots or interactive browser behavior were verified. No claim of shipping readiness or engine validation.
- SKIPPED: complete Tier 1 suite has not been run.
- Catalog entries are source leads only. No external asset pack, audio track or artwork downloaded. Freesound is a per-item unreviewed lead.
- Existing six-room model/animation/audio/sprite/lighting/level workflows retained. Default all-room opening changed to exchange; explicit room arguments remain available.
- Browser import is session-only, metadata-only for model/animation/data and unsupported previews. Actual conversions are raster image exports and PCM WAV where supported by a browser; engine import and mesh conversion are handoffs to existing tools.
