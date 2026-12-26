# Tools, builds and QA

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `tooling-build-qa`.

## Mechanisms and design intent
Deterministic build, source versioning, asset import validation, reproducible tests, regression tracking and rollout.

## Implementation approach
Version-pin dependencies, test fixtures and schema validator, continuous integration scripts and artifacts, package verification and rollback.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- Two builds of the same Godot pack gave identical hashes. Make this a release check.
- Run gameplay checks headless on every change with lab/run_lab.sh and fail on any regression.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Compare sorted geometry, not file hashes: Blender wrote one beveled model with the same triangles in another order.
- Rebuild from content hashes, not dates. Put a checksum in every save file.
- lab/tool_checks.py rejects unapplied scale, open meshes and missing UVs before export.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Build/version IDs, dependency lock, test case/environment, logs, checksums, output manifest, provenance.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
CLI validates batch assets and performs import smoke tests; prove failure on malformed or duplicate data, reproduce build, verify archive.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Check the finished package: names, contents list, leftovers, every language, credits and private paths.
- Test from a fresh clone. Files you forgot to add still work on your own machine.
- Link build targets by name; a raw linker flag failed from an empty folder.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
All categories. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Do not imply CI or engine test ran when only local checks executed.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
