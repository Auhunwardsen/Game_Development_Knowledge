# Studio asset exchange
Hub-only change. No production game assets or game projects are modified.

## Retrain candidates (recorded before implementation)
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: browser exchange must distinguish a source-file copy, a real conversion and an editor handoff. Validate by byte-for-byte roundtrip and decoded image dimensions; unsupported conversions must never be labelled successful. Source: observed only.
- NEW under game-dev/engine-architecture/engine-interoperability: untrusted filenames and catalog text must be displayed as text, not executable markup, and source metadata cannot constitute asset approval. Source: observed only.

## Workflow
Open `Creator_Studio.html` and choose the Asset Exchange tab. In an attached project, `git gdk studio` builds the Studio with that game's models. Browse the curated resource links, verify the exact asset license, and download only the needed asset to your game's own directory. Import local files using the picker or drop zone. The exchange does not upload files. Limits: 100 files, 100 MiB per file, 250 MiB total per session. Files remain in memory until the tab is closed; download a copy and the inventory before leaving. The inventory contains metadata, not source bytes, and does not grant training or redistribution rights.

Select an asset to preview browser-compatible images, audio and video, or inspect basic file metadata. The exchange can export original bytes unchanged and convert supported raster images to PNG, JPEG or WebP. JPEG loses transparency and uses a white backing; JPEG/WebP quality is 0.92. Audio supported by the browser can be resampled to 48 kHz 16-bit PCM WAV (up to stereo; verify headroom separately). Model, animation, shader, font and data files are transferred unchanged; conversion is not implied. The matching studio handoff gives the appropriate command for the existing project editor; run it with actual paths in the project. No automatic import into an engine; recheck references, units, axes and licenses at the engine boundary. Do not upload inventory exports containing private paths or unreviewed rights to a public repository.

Catalog links are research leads, not packaged downloads. Free portions only where applicable. Some providers only distribute collections; do not bulk download through this hub. No automatic external fetch, scripts, installers, or training.

## Checks

Run `python -m unittest discover -s tests -p test_studio_exchange.py` and `node --check tools/studio_ui/exchange.js`. Browser test (optional Playwright and Chromium): `node tools/check_creator_tabs.js Creator_Studio.html`. No browsers or additional tools are installed automatically.
