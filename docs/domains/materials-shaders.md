# Materials and shaders

Status: proposed engineering specification and test plan. Not a claim of a completed subsystem. Primary category: `materials-shaders`.

## Mechanisms and design intent
PBR channels, color space, texture maps, surface response, UVs, normal basis and variants.

## Implementation approach
Separate base color/metallic/roughness/normal; validate linear vs sRGB; choose shader graph or portable material; measure overdraw and draw calls.

### Implementation phases
1. Establish target platform, player intent, authoring tool and measurable acceptance criteria. Create a minimal original prototype with explicit inputs/state/outputs.
2. Represent required data and stable IDs in the shared interface schema. Keep editable source, asset transforms, licensing and source version.
3. Implement core method above, including bounded parameters, failure states, recovery, deterministic or seeded tests where practical.
4. Integrate with linked disciplines through stable event/asset contracts; test offline first, then applicable network and save-state behavior.
5. Profile, validate actual output and revise. Record both successful and failing measurements, test environment and unavailable checks. Do not use a descriptive plan as proof.

## Engine-tested guidance (batch 0003)
- glTF packs roughness in green and metallic in blue. Check channels, normal maps and tangents after import.
- Triangulate faces with more than 4 sides before exporting tangents; Blender refused to write tangents for wheel caps until this was done.
Evidence: [batch 0003](../../training/suite/batches/0003/README.md), tested in Godot 4.8 only.

## Tested guidance (batch 0006)
- Multiply color by alpha before filtering, or hidden pixel colors tint cutout edges.
- Draw blended layers from far to near.
Evidence: [batch 0006](../../training/suite/batches/0006/README.md). Small simulations or cited sources unless an engine is named.

## Data contract
Texture paths/hashes, UV sets, channel assignments, shader variant, material tags, quality budget.

Use meters/seconds internally, document axes and sample rates, convert on import. Record data type, units, valid range, default, source, and schema version for each input. Store authoritative simulation separately from presentation. Declare whether a state can be serialized, replicated, predicted, interrupted, or reset.

## Example and acceptance tests
Original wet stone or worn metal; test normal/tangent orientation, lighting range, UV seams, mipmaps and engine import.

- Verify editable source/artifact opens and schema is valid. Record content hash and exact engine/tool version.
- Test normal conditions, boundary conditions, invalid inputs, interruption and restoration as appropriate; record expected and observed outcomes.
- For visual assets, inspect at intended viewpoints and runtime scale; measure actual performance rather than assuming it.
- For algorithmic assets, compare a simple baseline on independent held-out scenarios; avoid tuning on the final test.
- For network-relevant systems, compare authoritative state after delay, jitter, reconnect and duplicate events.
- Require explicit provenance and quality sign-off before marking training approved. Log untested aspects and rejected attempts.

## Tested guidance (batch 0009)
- Add bumps as slopes, not as averaged normals.
- Blend two ground materials separately at three to five detail scales to hide the seam (paper, not tested here).
- Texture memory is width times height times bits per pixel, plus a third. PNG size on disk says nothing about it.
Evidence: [batch 0009](../../training/suite/batches/0009/README.md). Small simulations or cited sources unless a program is named.

## Cross-category links
Environment, props, VFX, lighting. Follow [cross-domain contract](../INTEGRATION_CONTRACT.md).

## Limitations and guardrails
Do not republish texture packs without rights; appearance depends on renderer.

## Agent output contract
Return actual original assets or executable mechanics when requested, implementation source, reproduction instructions, category ID, dependencies, source/rights metadata, and test report with status. If blocked, provide the specific next evidence or tool needed, not an invented success.
