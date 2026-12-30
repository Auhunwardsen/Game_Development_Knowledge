import io

p = "tools/studio_ui/rig_export.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")

# Insert skin build just before the binary buffer packing.
old_bin = """    const bin = new Uint8Array(cursor);"""
new_bin = """    /* Optional skin: a small cube per joint, rigidly weighted to that joint. This proves
       the skin/bind-matrix contract works without inventing a character mesh or weights
       for geometry the capture never recorded. */
    let skin = null;
    let skinMeshNode = null;
    if (opts.skin) {
      const jointIndex = index;
      const jointCount = jointIndex.size;
      const positions = [], indices = [], jointsAttr = [], weightsAttr = [], invBind = [];
      let vbase = 0;
      const half = 0.02;
      const cube = [
        [-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
        [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],
      ];
      const cubeIdx = [0,1,2,0,2,3, 4,6,5,4,7,6, 0,4,5,0,5,1, 1,5,6,1,6,2, 2,6,7,2,7,3, 3,7,4,3,4,0];
      for (const [name, ji] of jointIndex) {
        const rest = frames[0].joints[name]?.p || [0, 0, 0];
        for (const c of cube) {
          positions.push(rest[0] + c[0] * half, rest[1] + c[1] * half, rest[2] + c[2] * half);
          jointsAttr.push(ji, 0, 0, 0);
          weightsAttr.push(1, 0, 0, 0);
        }
        for (const ci of cubeIdx) indices.push(vbase + ci);
        vbase += 8;
        /* Inverse bind matrix: inverse translation of the joint's rest world position. */
        invBind.push(1,0,0,0, 0,1,0,0, 0,0,1,0, -rest[0],-rest[1],-rest[2],1);
      }
      const posAcc = add(positions, "VEC3", [ -1000,-1000,-1000 ], [ 1000,1000,1000 ]);
      const idxAcc = (() => {
        const a = new Uint16Array(indices);
        const b = new Uint8Array(a.buffer);
        const vi = views.length;
        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: 5123, count: indices.length, type: "SCALAR" });
        return id;
      })();
      const jointsAcc = add(jointsAttr, "VEC4");
      const weightsAcc = add(weightsAttr, "VEC4");
      const invBindAcc = add(invBind, "MAT4");
      const meshIdx = (() => {
        const meshes = [];
        meshes.push({ primitives: [{ attributes: { POSITION: posAcc, JOINTS_0: jointsAcc, WEIGHTS_0: weightsAcc }, indices: idxAcc }] });
        return meshes;
      })();
      const meshNodeIndex = nodes.length;
      nodes.push({ name: "skeleton_preview_mesh", mesh: 0, skin: 0 });
      skin = { joints: [...jointIndex.values()], inverseBindMatrices: invBindAcc, skeleton: 0 };
      skinMeshNode = meshNodeIndex;
    }
    const bin = new Uint8Array(cursor);"""
assert old_bin in s
s = s.replace(old_bin, new_bin, 1)

# Add meshes + skins to the returned gltf, and put the preview mesh node in the scene.
old_ret = """      scene: 0,
      scenes: [{ nodes: [0] }],
      nodes,
      animations: [{ name: "edited_joint_positions", samplers, channels }],"""
new_ret = """      scene: 0,
      scenes: [{ nodes: skinMeshNode === null ? [0] : [0, skinMeshNode] }],
      nodes,
      ...(skin
        ? {
            meshes: [
              {
                primitives: [
                  {
                    attributes: { POSITION: skinPreview.positions, JOINTS_0: skinPreview.joints, WEIGHTS_0: skinPreview.weights },
                    indices: skinPreview.indices,
                  },
                ],
              },
            ],
            skins: [skin],
          }
        : {}),
      animations: [{ name: "edited_joint_positions", samplers, channels }],"""
assert old_ret in s
s = s.replace(old_ret, new_ret, 1)

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("skin block inserted (needs accessor id capture fix)")
