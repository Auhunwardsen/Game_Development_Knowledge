# Studio V23 — narrative room and recovery safety
Candidate rules recorded before implementation (source: observed only):
- NEW under quest-graphs: an editable, engine-neutral story bible and plot graph use stable IDs, monotonic named facts, explicit ending nodes, bounded reachable-state exploration, and reverse reachability to detect paths that cannot end. Truncation is UNCHECKED, never PASS. Test seeded unreachable scenes, conditional deadlocks, loops and malformed graph imports.
- NEW under save-formats: compare the baseline snapshot with current storage before writing; unchanged content must not rotate recovery. Imported drafts must not overwrite persisted state until an explicit save. Test stale editor conflicts and malformed snapshots. Local storage comparison is best-effort, not distributed locking.
- NEW under tool integration: reject a patch whose declared project differs from the target folder before any write; legacy project-less patches remain accepted. Test target hash unchanged.
- NEW under camera-controls: fitting a scene must frame the entire transformed bounding box across every orientation. The V22 axis maximum clips a unit cube at diagonal angles; use a shared diagonal diameter with padding for both renderers. Test all corners on wide and tall canvases.
- NEW under asset-provenance: incoming default provenance must not erase previously entered source and license. Test re-emission of unchanged asset IDs.
- NEW under ui-ux-accessibility: object selection and visibility are separate native controls with an accessible name, and selection preserves focus across list rebuilds; frame selection remains distinct from Fit All.

## Using the upgrade

Historical release notes. The standalone V23 dashboard was retired when its rooms moved into the Creator Studio regular-workspace module. New builds use the single `Creator_Studio.html` dashboard. The ten rooms still include all nine earlier disciplines. Narrative Studio has:
- Campaign title/premise, named monotonic facts and initially known facts.
- Character, location, lore and theme records; scene/choice creation, editing and removal; explicit start and endings; conditional choices and fact grants. Apply field changes before changing selections; undo/redo stores sixteen committed drafts.
- An adjacency plot map, playable choices, and an exhaustive reachable-state checker up to 4,096 states. Checks detect unreachable scenes, deadlocks, states without a route to an ending, and explicitly declared fact mentions before knowledge. A capped search reports UNCHECKED; it cannot validate prose, pacing, actual game integration or subjective story quality.
- Explicit local save/recover and portable JSON import/export; import validates schema, IDs, references, text and size limits before replacing the draft. Portable files are project-name scoped; they support manual handoff, not multiuser merge or real-time co-authoring. Version 1 supports facts gained monotonically, not fact deletion or numeric variables.
- Original demonstration campaign with four reachable states and two endings.

Models: both renderers use a conservative bounding-box diagonal instead of the largest axis, so fitting a transformed model has room when rotated. Frame selection is separate from Fit All. Separate native part-selection and visibility controls preserve focus during list rebuilds.

Project workspace: duplicate content saves no longer advance the recovery snapshot; best-effort stale-storage checks reject previously observed cross-tab changes. Import and earlier recovery require explicit Save now. Existing curated provenance survives default registry re-emission. Recovered and live tuning patches are merged only if disjoint or identical; conflicting values block workspace saving/export rather than silently drop edits (use the separate patch export controls). The native patch guard rejects a mismatched declared project; project-less legacy patches remain compatible. These storage checks are not atomic locking or live networking.

The standalone release preserves the V22 embedded asset payload and its workspace identity byte-for-byte. Browser file-origin storage behavior is implementation-dependent: export workspace/media backups from V22 before changing the filename, moving the project, or updating browsers. Existing browser data is not guaranteed to move across file origins.

## Independent review and next improvements

Design comparisons (reviewed by specialist): [Inky](https://github.com/inkle/inky/blob/master/README.md) integrates narrative play and author feedback; [articy:draft conditions](https://www.articy.com/help/ad3/Scripting_Conditions_Instructions.html) document conditional flow; [Godot 3D viewport](https://docs.godotengine.org/en/4.3/tutorials/3d/introduction_to_3d.html) documents frame-selected workflow. These are design references, not copied interfaces or implementations.

Other review adjustments: normal Exchange re-emission never replaces existing registry provenance; an explicit field edit updates the specific source or license, including a revocation. Workspace offers a separate asset-metadata-only export if the recovered and live patches conflict. Recovering unsaved metadata requires confirmation. Story export uses compact JSON to fit its own import limit; importing during another edit refuses to overwrite that edit.

| Priority | Owner | Next verification / improvement |
| --- | --- | --- |
| P0 | QA + UX | Run the expanded Playwright smoke against the actual browser executable; inspect desktop/mobile, keyboard focus, overflow, local storage and file import/export. |
| P0 | Architecture | Add a project UUID/migration workflow, lock or transactional IndexedDB for local concurrent saves, explicit merge preview, workspace import undo, isolated recovery version history. |
| P1 | Narrative design | Add visual node-edge graph, character/scene links, non-monotonic variables, reader-facing dialogue scripts and native engine adapter tests; retain bounded state exploration. |
| P1 | Graphics | Browser GPU/WebGL readback with selected, hidden and tuned parts, multi-DPI performance and memory tests; native Unreal 5.9 and Unity parity remain unverified. |
| P1 | Networking | Design opt-in authenticated collaboration with revisioned edits, roles, conflict resolution, reconnect/idempotency, persistent save and abuse limits; no live service is implemented. |
| P2 | Production oversight | Full tier1/tier3, real project round-trip, human review of creative workflows and accessibility; protect source media and preserve existing rooms. |

No model weights were trained, no personal skill was promoted, and no external Git was changed by this hub development pass. Source candidates require separate curator verification.

## Release verification record (2026-12-30, candidate)

| Check | Result |
| --- | --- |
| V22 baseline Studio regression, isolated local Git snapshot | 100 PASS / 0 FAIL / 0 SKIP (34.3s) |
| V22 Tier 0, isolated local Git snapshot | 27 PASS / 0 FAIL / 0 SKIP (120.3s) |
| Final V23 Studio regression, independent refreshed isolated local Git snapshot | 105 PASS / 0 FAIL / 0 SKIP (22.429s) |
| V23 Tier 0, immediately preceding snapshot before final recovery/UI adjustments | 27 PASS / 0 FAIL / 0 SKIP (94.89s); repository prechecks passed |
| Final scoped test group after adjustments | 26 PASS / 0 FAIL / 0 SKIP |
| Narrative QA mock DOM | PASS: sample, audit, branches, edit guard, import race, export/save/recover/undo/redo; exact 524,288-byte JSON roundtrip |
| Final generated HTML | Node script syntax PASS; original STUDIO payload preserved byte-for-byte |
| Real browser / visual / GPU / mobile device / native engine narrative | UNCHECKED (Chromium executable missing; no native engine narrative adapter yet) |

QA and design agents approve the limited offline candidate, not a shipping certification. Architecture findings prompted additional guards and exports; local compare-before-save still has a race between actual storage read/write and same-name project matching is not globally unique. Technical debt remains in browser-origin storage, collaboration and graphical narrative tooling. No external Git push was made; the input ZIP was untouched.
