import io

p = "tools/studio_ui/rig_export.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")

# 1) Add a skinning helper just before skeletonGltf.
anchor = "  function skeletonGltf(clip, S, opts = {}) {"
assert anchor in s, "skeletonGltf anchor missing"
helper = """  /* Smooth skin weights for a mesh against the rest skeleton.
     Every vertex is weighted by inverse squared distance to each bone segment
     (joint -> its child joint). The four strongest influences are kept and
     normalized so WEIGHTS_0 sums to 1 per vertex. Pure distance weighting gives
     usable, reproducible deformation without inventing a painted weight map. */
  function computeSkinWeights(positions, S, restJoints, parentOf, names) {
    /* Bone segments: [jointName, a, b] where b is the child joint position. */
    const segments = [];
    for (const n of names) {
      const child = names.find((k) => parentOf.get(k) === n);
      const a = restJoints[n];
      if (!a) continue;
      const b = child ? restJoints[child] : null;
      segments.push({ name: n, a, b });
    }
    const counts = new Map();
    const jointsAttr = [], weightsAttr = [];
    for (let v = 0; v < positions.length; v += 3) {
      const px = positions[v], py = positions[v + 1], pz = positions[v + 2];
      const scores = [];
      for (let si = 0; si < segments.length; si++) {
        const seg = segments[si];
        const ax = seg.a[0], ay = seg.a[1], az = seg.a[2];
        let d2;
        if (seg.b) {
          /* Closest point on segment a->b (clamped projection). */
          const bx = seg.b[0] - ax, by = seg.b[1] - ay, bz = seg.b[2] - az;
          const len2 = bx * bx + by * by + bz * bz;
          let t = len2 > 1e-12 ? ((px - ax) * bx + (py - ay) * by + (pz - az) * bz) / len2 : 0;
          t = Math.max(0, Math.min(1, t));
          const cx = ax + bx * t, cy = ay + by * t, cz = az + bz * t;
          d2 = (px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2;
        } else {
          d2 = (px - ax) ** 2 + (py - ay) ** 2 + (pz - az) ** 2;
        }
        scores.push({ seg: si, score: 1 / (d2 + 1e-6) });
      }
      scores.sort((a, b) => b.score - a.score);
      const top = scores.slice(0, 4);
      const sum = top.reduce((acc, s) => acc + s.score, 0) || 1;
      const j4 = [0, 0, 0, 0], w4 = [0, 0, 0, 0];
      for (let k = 0; k < top.length; k++) {
        j4[k] = segments[top[k].seg].jointIndex;
        w4[k] = top[k].score / sum;
      }
      jointsAttr.push(j4[0], j4[1], j4[2], j4[3]);
      weightsAttr.push(w4[0], w4[1], w4[2], w4[3]);
    }
    return { jointsAttr, weightsAttr, segments };
  }
  function skeletonGltf(clip, S, opts = {}) {"""
s = s.replace(anchor, helper, 1)

# 2) The segment needs the joint index in the exported node list. We attach it during build.
#    Replace the whole skin block to support opts.mesh (real geometry) and fall back to cubes.
start = s.find("    /* Optional skin: a small cube per joint")
end = s.find("    const bin = new Uint8Array(cursor);", start)
assert start > 0 and end > start, (start, end)
new_skin = """    /* Optional skin. When a mesh is supplied (opts.mesh, the studio's model parts),
       its real geometry is auto-weighted to the skeleton. Without a mesh the export
       falls back to a small rigid cube per joint so the skin contract can still be
       checked; that fallback is not a character mesh. */
    let skin = null, skinMesh = null, skinAcc = null, skinStats = null;
    if (opts.skin) {
      const jointIndex2 = index;
      const jointIds = [];
      for (const [, ji] of jointIndex2) jointIds.push(ji);
      const restJoints = {};
      for (const [name, ji] of jointIndex2) {
        const p0 = frames[0].joints[name]?.p;
        restJoints[name] = p0 || [0, 0, 0];
      }
      const invBind = [];
      for (const [name, ji] of jointIndex2) {
        const p0 = restJoints[name] || [0, 0, 0];
        invBind.push(1,0,0,0, 0,1,0,0, 0,0,1,0, -p0[0],-p0[1],-p0[2],1);
      }
      let positions = [], indices = [], jointsAttr = [], weightsAttr = [], usedMesh = false;
      if (opts.mesh && Array.isArray(opts.mesh) && opts.mesh.length) {
        /* Build the mesh from the model parts in one buffer: positions + triangles. */
        for (const part of opts.mesh) {
          const v = part.v || [];
          for (const p of v) positions.push(p[0], p[1], p[2]);
        }
        let vbase = 0;
        for (const part of opts.mesh) {
          const vlen = (part.v || []).length;
          for (const f of part.f || []) indices.push(vbase + f[0], vbase + f[1], vbase + f[2]);
          vbase += vlen;
        }
        /* Segment index lookup: each segment must carry the exported joint index. */
        const segParent = parentOf;
        const segNames = names;
        const segIndex = new Map();
        for (const n of segNames) segIndex.set(n, jointIndex2.get(n));
        /* Reuse computeSkinWeights but with the exported joint index attached. */
        const segs = [];
        for (const n of segNames) {
          const child = segNames.find((k) => segParent.get(k) === n);
          segs.push({ name: n, jointIndex: segIndex.get(n), a: restJoints[n], b: child ? restJoints[child] : null });
        }
        const top4 = [];
        for (let v = 0; v < positions.length; v += 3) {
          const px = positions[v], py = positions[v + 1], pz = positions[v + 2];
          const scores = [];
          for (let si = 0; si < segs.length; si++) {
            const seg = segs[si];
            const ax = seg.a[0], ay = seg.a[1], az = seg.a[2];
            let d2;
            if (seg.b) {
              const bx = seg.b[0] - ax, by = seg.b[1] - ay, bz = seg.b[2] - az;
              const len2 = bx * bx + by * by + bz * bz;
              let t = len2 > 1e-12 ? ((px - ax) * bx + (py - ay) * by + (pz - az) * bz) / len2 : 0;
              t = Math.max(0, Math.min(1, t));
              const cx = ax + bx * t, cy = ay + by * t, cz = az + bz * t;
              d2 = (px - cx) ** 2 + (py - cy) ** 2 + (pz - cz) ** 2;
            } else {
              d2 = (px - ax) ** 2 + (py - ay) ** 2 + (pz - az) ** 2;
            }
            scores.push({ jointIndex: seg.jointIndex, score: 1 / (d2 + 1e-6) });
          }
          scores.sort((a, b) => b.score - a.score);
          const top = scores.slice(0, 4);
          const sum = top.reduce((acc, s) => acc + s.score, 0) || 1;
          const j4 = [0, 0, 0, 0], w4 = [0, 0, 0, 0];
          for (let k = 0; k < top.length; k++) { j4[k] = top[k].jointIndex; w4[k] = top[k].score / sum; }
          jointsAttr.push(j4[0], j4[1], j4[2], j4[3]);
          weightsAttr.push(w4[0], w4[1], w4[2], w4[3]);
        }
        usedMesh = true;
        skinStats = { source: 'mesh', vertices: positions.length / 3, triangles: indices.length / 3 };
      } else {
        const cube = [
          [-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
          [-1,-1,1],[1,1,1],[-1,1,1],
        ];
        const cubeIdx = [
          0,1,2, 0,2,3,
          4,6,5, 4,7,6,
          0,4,5, 0,5,1,
          1,5,6, 1,6,2,
          2,6,7,2,7,3,
          3,7,4, 3,4,0,
        ];
        const half = 0.02;
        let vbase = 0, k = 0;
        for (const [name, ji] of jointIndex2) {
          const p0 = restJoints[name] || [0, 0, 0];
          for (const c of cube) {
            positions.push(p0[0] + c[0] * half, p0[1] + c[1] * half, p0[2] + c[2] * half);
            jointsAttr.push(ji, 0, 0, 0);
            weightsAttr.push(1, 0, 0, 0);
          }
          for (const ci of cubeIdx) indices.push(vbase + ci);
          vbase += 8; k++;
        }
        skinStats = { source: 'joint-cubes', vertices: positions.length / 3, triangles: indices.length / 3 };
      }
      const pmin = [Infinity, Infinity, Infinity], pmax = [-Infinity, -Infinity, -Infinity];
      for (let k = 0; k < positions.length; k += 3) {
        for (let a = 0; a < 3; a++) {
          const v = positions[k + a];
          if (v < pmin[a]) pmin[a] = v;
          if (v > pmax[a]) pmax[a] = v;
        }
      }
      const posAcc = addN(positions, 3, "VEC3", pmin, pmax, 5126, 34962);
      const idxAcc = (() => {
        const a = new Uint16Array(indices), b = new Uint8Array(a.buffer);
        const vi = views.length;
        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, target: 34963 });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: 5123, count: indices.length, type: "SCALAR" });
        return id;
      })();
      const jointsAcc = (() => {
        const a = new Uint16Array(jointsAttr), b = new Uint8Array(a.buffer);
        const vi = views.length;
        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, target: 34962 });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: 5123, count: jointsAttr.length / 4, type: "VEC4" });
        return id;
      })();
      const weightsAcc = addN(weightsAttr, 4, "VEC4", null, null, 5126, 34962);
      const invBindAcc = addN(invBind, 16, "MAT4");
      const meshNodeIndex = nodes.length;
      nodes.push({ name: usedMesh ? (opts.meshName || "skinned_mesh") : "skeleton_preview_mesh", mesh: 0, skin: 0 });
      skin = { joints: jointIds, inverseBindMatrices: invBindAcc, skeleton: 0 };
      skinMesh = {
        primitives: [{ attributes: { POSITION: posAcc, JOINTS_0: jointsAcc, WEIGHTS_0: weightsAcc }, indices: idxAcc }],
      };
      skinAcc = meshNodeIndex;
    }
"""
s = s[:start] + new_skin + s[end:]

# 3) expose skinStats in the returned gltf extras
s = s.replace(
    "          keys: clip.keys || null,\n",
    "          keys: clip.keys || null,\n          ...(skinStats ? { skin: skinStats } : {}),\n",
    1,
)

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("mesh skinning patched")
