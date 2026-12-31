# Creator Studio asset generation readiness

Checked 2026-12-29 against the tools connected to this Codex session and the current Creator Studio source.

## Live queue

| Status | Area | Current result |
|---|---|---|
| 🟢 | One Creator Studio | 17 embedded workspaces, 0 iframes; 102 route checks across 6 viewport widths. |
| 🟢 | Any creature rig | 10 archetypes checked for joint hierarchy and nonconstant motion; custom imported GLB rigs report roots, leaves, depth, and hierarchy errors. Fighter has 54 visible, bone-bound finger/toe segment meshes; all 54 move in sampled poses. |
| 🟢 | Image → 2D/3D/sprite | CC0 web image fetched, cutout + inflated mesh created, and 8-frame sprite baked with nonzero alpha. |
| 🟢 | Web rights | Each fetched file gets URL + SHA-256 + exact license page + author + license ID; production downloads block until modification and redistribution are confirmed. Records survive reload and travel in project/GLB manifests. |
| 🟢 | Video → animation | Two exact-file CC0 fixtures retarget; measured frame coverage, tracking score, signal range, and loop error are recorded. The result is labeled an estimate; pending review and its reachable approval control survive reload, export stays blocked until approval. |
| 🟢 | Audio → effect cue | Web WAV fetched, decoded/cleaned to 48 kHz, and attached to a cue; rights use the same export gate. |
| 🟢 | GLB exchange | 75,264-vertex voxel preserves its UINT32 index range; sampled rotation/translation channels round-trip within 0.05° / 0.0001 m. Matrix-authored animated joints with rest rotation/scale are explicitly rejected because the editor bone schema cannot preserve them yet. |
| 🟡 | UE 5.9 / target-engine import | Not run in this session. Browser/GLB checks are not an Unreal import test. |
| 🔴 | In-page image/video provider generation | No provider bridge is connected to the standalone HTML. Connected image/audio tools run outside the page; no video generation provider is available here. |
| 🟡 | User’s normal Chrome session | Checks used local headless Chrome. The Chrome-native-host tools were not available in this session. |

The green checks describe the tested paths and exact fixtures below. They do not establish semantic video accuracy or clear rights automatically: the user must inspect the source’s exact license and manually record it, and must review each estimated retarget before export.

## What works in this session

| Capability | Available here | Boundary |
|---|---|---|
| Original image generation and edits | `image_gen__imagegen` | Runs through the connected image tool, outside the standalone `Creator_Studio.html` page. The page has no image-provider bridge or credentials. |
| Sound effects, ambience, music, speech | Sound plugin `sound_generate_audio` | Runs through the connected Sound tool, outside the standalone page. Its outputs need deliberate import/export and provenance handling. |
| Video inspection | Video Understanding tools | Reads user-provided video; it does not render new video. |
| Video generation | No generation tool is connected to this session | The Sora web/app and API have been discontinued; OpenAI's deprecations page lists no one-to-one replacement. Do not wire the retired `/v1/videos` API. |
| Online human-made assets | The hub has a source directory in `ASSET_SOURCES.md` and a one-asset CC0 fetch tool | Check the exact asset's license, attribution, and redistribution terms before import. This is sourcing, not generation. |

The presence of a generation tool in Codex does not make it callable by a local static HTML page. The current page cannot safely hold provider secrets, start remote jobs, or receive completed files from these tools. The dashboard's Asset Exchange is a local asset workspace, not a connected marketplace or generation provider.

## Rights and production boundary

The public hub's current asset-source rule says production art must be verified free human-made assets or authored with native visual tools; generated art is currently excluded. Keep generated images/audio/video out of public hub production records until that policy is changed by maintainers. Linked-game projects should follow their own scoped rights rules. A model's generation policy or an output's originality claim is not proof that an output is copyright-clear. Keep provider terms, prompt/input ownership, source references, and human review in the record.

For web assets, record source URL, exact file license, author/attribution, hash, modifications, and redistribution status in the linked game's `asset-records.json`. A permissive license does not automatically make every file on the same website permissive. For references, inspect and learn from the source without copying protected game assets.

## Work queue for a real connected pipeline

1. **Policy gate:** decide whether generated outputs are permitted in the linked game and identify what may be stored in the public hub. Preserve the current no-generated-art restriction until authorized policy changes land.
2. **Provider adapters:** connect a current image provider, a current video provider, and audio generation through an authenticated local service or supported app integration. Keep keys outside the HTML and Git. Do not implement the retired Sora endpoint.
3. **Unified job queue:** expose capability, prompt, references, dimensions/duration, cost estimate, provider job ID, queued/running/succeeded/failed/cancelled status, retry rules, and output location. Make the queue resumable without embedding large media or long prompts in agent context.
4. **Rights manifest:** attach provider/version, request timestamp, prompt hash, reference inputs, ownership/permission declaration, terms snapshot/link, output hash, human edits, and export/license decision to each output. Reject exports when permissions are unknown or contradicted.
5. **Creator handoff:** support safe import to Image & Capture, Sprite & Palette, Motion Capture/rigging, Effects, and Audio. Use format validators and preview the asset before engine export. Animations need an explicit rig/skeleton mapping and retarget check; video alone is not a validated animation asset.
6. **Verification:** test provider connectivity with one inexpensive disposable request per modality, then validate import, editing, export, and rights records end to end. Report unsupported providers as `SKIPPED`, not as passing.

## Current acceptance coverage

| Workflow or edge | State | Evidence or remaining work |
|---|---|---|
| Local image → 2D, 2.5D, voxel, inflated, and PBR paths | Partial | Scanner controls are wired; landscape/portrait, alpha-empty, black palette, and Moss Brick full-bleed handling have regression checks. Rendered asset-quality grading and full export round trips remain. |
| Local/web image → matched 2D and 3D assets | Partial | Local upload and aspect-preserving fit are covered. The exact Wikimedia fixture below passed URL fetch, scan, cutout, inflated 3D insertion, and sprite bake. Arbitrary-host CORS and provider handoff remain unverified. Web-derived exports require a recorded exact-file license and rights confirmation. |
| Local video → tracked animation and rig | Partial | Decode failure/timeout handling and editable estimated retargets are covered. The extractor uses 2D silhouette heuristics; it does not semantically identify body parts or certify motion accuracy. Human review gates export. |
| Web video capture → animation | Partial | Two CORS-enabled CC0 files pass URL fetch, decode, retarget, frame-coverage, signal-range, loop-closure, manual-review-gate, and pending-review reload/reachability checks. This is file URL ingest, not live recording or video generation. Other hosts/codecs and engine import remain unverified. |
| Audio import/edit/export | Partial | URL fetch and local decode/cleanup/cue creation passed for the exact fixture below. Exact-file rights are recorded and gate export. Connected audio generation remains outside the page. |
| Mesh import/edit/export | Partial | Headless Chrome exported and reimported a synthetic 75,264-vertex voxel mesh; the smoke decodes every UINT32 index and asserts the maximum (75,263) is in range. Third-party >65k-vertex files and UE 5.9 import remain unverified. |
| Triangle density | No fixed triangle-count gate | Image-to-mesh sampling reaches 96×96; the tested voxel had 37,632 triangles and exported without truncation. Browser memory and target-engine budgets remain diagnostics to report, not silent truncation rules. |
| Creator areas and merged navigation | Partial | 17 workspaces are built into one document with no iframes. Headless route checks and interaction smoke pass; viewport-specific visual review is still needed for all areas. |

## External web capture smoke inputs

These are temporary QA inputs fetched directly by headless Chrome from Wikimedia Commons; they are not copied into the repository or treated as production assets. Their file pages label each work CC0:

- [Animation Image.png](https://commons.wikimedia.org/wiki/File:Animation_Image.png) → web URL fetch, alpha/background scan, 2D cutout and inflated 3D insertion. Smoke result: 95.3% foreground mask and two new mesh rows.
- [Sample Flash Animation.webm](https://commons.wikimedia.org/wiki/File:Sample_Flash_Animation.webm) → web URL fetch, decoded video sampling, and rig retarget. Smoke result: 2.678 s decoded and 21 keyframe frames added.
- [Sample2.wav](https://commons.wikimedia.org/wiki/File:Sample2.wav) → web URL fetch, 48 kHz decode/cleanup, and custom effect-cue attachment. Smoke result: 120,000 samples and one new cue.

For these exact CORS-enabled sources, the browser smoke verifies Studio state creation, web-source hashes and rights-record blocking/approval, image scan and 2D/3D insertion, sprite bake with nonzero alpha, two decoded videos followed by changed keyframe data, coverage and loop metrics, the manual motion review gate, and audio decode/cleanup followed by a new cue at 48 kHz. The checks do not establish general visual quality, semantic video accuracy, arbitrary-host behavior, external provider generation, or UE 5.9 import correctness. The video path is URL file fetch plus local estimated retargeting, not provider generation or live recording.

## Current public source baseline

Use the exact-file checks and source list in [ASSET_SOURCES.md](ASSET_SOURCES.md). The list currently identifies CC0 starting points such as Kenney and Poly Haven and mixed-license sources such as OpenGameArt, Sketchfab, and itch.io. Each selected file still requires an individual license check. The source page also lists motion libraries, but some require account or per-clip terms; treat them as unverified until checked.

## Primary status sources

- OpenAI Help Center, [What to know about the Sora discontinuation](https://help.openai.com/en/articles/20001152-what-to-know-about-the-sora-discontinuation): Sora web/app ended April 26, 2026; Sora API ended September 24, 2026.
- OpenAI Developers, [API deprecations](https://developers.openai.com/api/docs/deprecations): lists the Videos API retirement and no one-to-one replacement.
- Repository policy: [Asset sources](ASSET_SOURCES.md), [datasets notice](../harness/datasets/NOTICE.md), and [asset record schema](../schemas/asset-record.schema.json).
