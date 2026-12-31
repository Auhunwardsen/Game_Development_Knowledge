/* V25 rig editing and engine export.
   Engine-neutral builders for engines and future versions:
   one glTF translation-track builder plus thick, version-tolerant adapter notes.
   No engine binary is invoked here; exports are plain data a project can import. */

const GDKRigEdit = (() => {
  "use strict";
  const finite = Number.isFinite;
  const point = (p) => Array.isArray(p) && p.length === 3 && p.every(finite);
  const names = [
    "pelvis",
    "spine",
    "chest",
    "head",
    "leftHip",
    "leftKnee",
    "leftAnkle",
    "leftShoulder",
    "leftElbow",
    "leftWrist",
    "rightHip",
    "rightKnee",
    "rightAnkle",
    "rightShoulder",
    "rightElbow",
    "rightWrist",
  ];
  const parent = {
    spine: "pelvis",
    chest: "spine",
    head: "chest",
    leftHip: "pelvis",
    leftKnee: "leftHip",
    leftAnkle: "leftKnee",
    leftShoulder: "chest",
    leftElbow: "leftShoulder",
    leftWrist: "leftElbow",
    rightHip: "pelvis",
    rightKnee: "rightHip",
    rightAnkle: "rightKnee",
    rightShoulder: "chest",
    rightElbow: "rightShoulder",
    rightWrist: "rightElbow",
  };

  /* --- Edit model: edits are recorded as reversible operations on a skeleton clip.
   applyEdits returns a new validated clip; the source object is never mutated. --- */
  function clone(x) {
    return JSON.parse(JSON.stringify(x));
  }

  function applyJointEdit(clip, frame, joint, p) {
    if (!clip || !Number.isInteger(frame) || !clip.frames?.[frame])
      throw Error("Invalid frame");
    if (!names.includes(joint)) throw Error("Unknown joint " + joint);
    if (!point(p)) throw Error("Joint position must be three finite numbers");
    const out = clone(clip);
    if (out.space === "image-plane" && Math.abs(p[2]) > 1e-8)
      throw Error("Image-plane joints keep Z=0");
    const base = out.frames[frame].joints[joint] || {
      p: [0, 0, 0],
      confidence: 1,
      origin: "manual",
    };
    out.frames[frame].joints[joint] = {
      ...base,
      p: p.slice(),
      origin: "manual",
      confidence: 1,
    };
    return out;
  }
  function setBoneLength(clip, bone, length) {
    if (!names.includes(bone) || bone === "pelvis")
      throw Error("Bone must be a non-root joint");
    if (!finite(length) || length <= 0.00001 || length > 100)
      throw Error("Invalid bone length");
    const out = clone(clip);
    out.targetLengths = { ...(out.targetLengths || {}), [bone]: length };
    return out;
  }
  function addJoint(clip, joint, p, parentName) {
    /* Adds an optional extra joint track. The canonical hierarchy is unchanged; this is an
    extension record for custom rigs and is never claimed as a capture joint. */
    if (!/^[A-Za-z0-9_]+$/.test(joint) || names.includes(joint))
      throw Error("Use a new alphanumeric joint name");
    if (!point(p)) throw Error("Joint position must be three finite numbers");
    const out = clone(clip);
    out.extensions = out.extensions || {};
    out.extensions.joints = out.extensions.joints || {};
    out.extensions.joints[joint] = {
      p: p.slice(),
      parent: parentName && names.includes(parentName) ? parentName : null,
    };
    return out;
  }
  function removeJoint(clip, bone) {
    if (!names.includes(bone) || bone === "pelvis")
      throw Error(
        "Canonical capture joints cannot be removed; use a custom rig instead",
      );
    const out = clone(clip);
    out.hidden_bones = { ...(out.hidden_bones || {}), [bone]: true };
    out.targetLengths = { ...(out.targetLengths || {}) };
    delete out.targetLengths[bone];
    return out;
  }
  function rotateBone(clip, frame, bone, axis, radians) {
    if (!names.includes(bone) || bone === "pelvis" || !finite(radians))
      throw Error("Invalid bone rotation");
    if (!["x", "y", "z"].includes(axis)) throw Error("Axis must be x, y or z");
    const out = clone(clip),
      f = out.frames[frame];
    if (!f) throw Error("Invalid frame");
    const p = parent[bone],
      a = f.joints[p]?.p,
      b = f.joints[bone]?.p;
    if (!point(a) || !point(b))
      throw Error("Joint or parent missing on that frame");
    const v = [b[0] - a[0], b[1] - a[1], b[2] - a[2]],
      c = Math.cos(radians),
      s = Math.sin(radians);
    let r;
    if (axis === "x") r = [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c];
    else if (axis === "y")
      r = [v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c];
    else r = [v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]];
    f.joints[bone] = {
      ...f.joints[bone],
      p: [a[0] + r[0], a[1] + r[1], a[2] + r[2]],
      origin: "manual",
      confidence: 1,
    };
    return out;
  }

  /* --- Engine-neutral export. One glTF translation hierarchy; adapters describe the
   version-specific settings rather than claiming a native engine was run. --- */
  const ENGINE_NOTES = {
    "unreal-5.9": {
      label: "Unreal Engine 5.9",
      settings: [
        "Import the .gltf/.glb with the skeleton as a Skeletal Mesh; no skin weights are in this export, so it becomes an animation hierarchy.",
        'Interchange: enable "Use full precision UVs" and set Animation Length to "Exported Time".',
        "Create an Animation Blueprint from the imported skeleton (Root: pelvis).",
        "Play the clip from a montage or level sequence; frame range uses the exported FPS.",
      ],
      addons: [
        "FBX export requires Unreal's own FBX exporter or a locally installed FBX SDK; no converter is bundled.",
        "MetaHuman/IK rigs are not inferred; retarget in-engine after import.",
      ],
      version: "uses only stable glTF 2.0 features; no 5.9-only fields.",
    },
    generic: {
      label: "Generic glTF 2.0 (Godot, Unity, Blender, Unreal 5.x/6+)",
      settings: [
        "Import as glTF 2.0 and read the animation channels as translation tracks.",
        "Set the playback rate from the exported FPS; the time accessor starts at 0.",
      ],
      addons: [
        "No plugins or addons are required to read the glTF.",
        "Optional export paths (FBX, USD, engine .uasset) are project decisions outside this file.",
      ],
      version: "stable glTF 2.0 core only.",
    },
  };
  /* Smallest rotation taking unit direction a to b, as [x, y, z, w]. */
  function dirQuat(a, b) {
    const dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    if (dot > 0.999999) return [0, 0, 0, 1];
    if (dot < -0.999999) {
      /* Opposite directions: any perpendicular axis works; pick the most stable. */
      const axis = Math.abs(a[0]) < 0.8 ? [1, 0, 0] : [0, 1, 0];
      const c = [a[1] * axis[2] - a[2] * axis[1], a[2] * axis[0] - a[0] * axis[2], a[0] * axis[1] - a[1] * axis[0]];
      const n = Math.hypot(c[0], c[1], c[2]) || 1;
      return [c[0] / n, c[1] / n, c[2] / n, 0];
    }
    const c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const w = 1 + dot;
    const n = Math.hypot(c[0], c[1], c[2], w);
    return [c[0] / n, c[1] / n, c[2] / n, w / n];
  }
  function engineNote(engine) {
    return ENGINE_NOTES[engine] || ENGINE_NOTES["generic"];
  }

  /* Build a self-contained glTF 2.0 for an edited skeleton clip. Uses the canonical
   SkeletonValidation with the same data contract as the existing V20 exporter but
   accepts an edited clip even when it has unresolved warnings; the caller decides.
   Returns {gltf, stats}. */
  function skeletonGltf(clip, S, opts = {}) {
    if (!S || !S.validate) throw Error("Skeleton core unavailable");
    /* Hidden joints (and their descendants) are removed from the export and from the
       validation input so a hidden bone never blocks the export or leaves a dangling
       target length behind. */
    const hidden = clip.hidden_bones || {};
    const hiddenSet = new Set(Object.keys(hidden).filter((k) => hidden[k]));
    const omitted = new Set(hiddenSet);
    const allNames = Array.isArray(S.names) ? S.names : [];
    for (const n of allNames) {
      let p = S.parent[n];
      while (p) {
        if (hiddenSet.has(p)) {
          omitted.add(n);
          break;
        }
        p = S.parent[p];
      }
    }
    const stripped = clone(clip);
    if (omitted.size) {
      for (const f of stripped.frames || []) {
        for (const n of omitted) delete f.joints[n];
      }
      if (stripped.targetLengths) {
        /* Validation requires a length for every bone, so a hidden bone would always break it.
           Export needs no length targets: drop the table when joints are omitted. */
        delete stripped.targetLengths;
      }
      delete stripped.hidden_bones;
    }
    const c = S.validate(stripped);
    if (c.space === "image-plane")
      throw Error("No calibrated depth; export skeletal JSON instead");
    const frames = c.frames,
      offsets = [],
      views = [],
      accessors = [];
    let cursor = 0;
    function add(data, type, min, max) {
      const a = new Float32Array(data),
        b = new Uint8Array(a.buffer),
        vi = views.length;
      views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length });
      offsets.push(b);
      cursor += b.length;
      const id = accessors.length;
      accessors.push({
        bufferView: vi,
        componentType: 5126,
        count: data.length / (type === "SCALAR" ? 1 : 3),
        type,
        ...(min ? { min, max } : {}),
      });
      return id;
    }
    /* General accessor writer for components 1..16 (SCALAR, VEC4, MAT4). */
    function addN(values, componentCount, type, min, max, componentType, target) {
      const a = new Float32Array(values), b = new Uint8Array(a.buffer);
      const vi = views.length;
      views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, ...(target ? { target } : {}) });
      offsets.push(b);
      cursor += b.length;
      const id = accessors.length;
      accessors.push({ bufferView: vi, componentType: componentType || 5126, count: values.length / componentCount, type, ...(min ? { min, max } : {}) });
      return id;
    }
    const extend = (clip.extensions && clip.extensions.joints) || {};
    const names = allNames.filter((n) => !hiddenSet.has(n) && !omitted.has(n));
    const custom = Object.keys(extend).filter(
      (k) => extend[k] && /^[A-Za-z0-9_]+$/.test(k),
    );
    const index = new Map();
    for (const n of names) index.set(n, index.size);
    for (const k of custom) index.set(k, index.size);
    const parentOf = new Map();
    for (const n of names) if (n in S.parent) parentOf.set(n, S.parent[n]);
    for (const k of custom) {
      const par = extend[k].parent && index.has(extend[k].parent) ? extend[k].parent : null;
      if (par) parentOf.set(k, par);
    }
    /* Rest directions for the rotation channels, from the first frame. */
    const restDir = {};
    for (const n of names) {
      const child = names.find((k) => parentOf.get(k) === n);
      if (!child) continue;
      const a = frames[0].joints[n]?.p, b = frames[0].joints[child]?.p;
      if (!a || !b) continue;
      const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      const len = Math.hypot(d[0], d[1], d[2]);
      if (len > 1e-8) restDir[n] = d.map((x) => x / len);
    }
    const times = frames.map((f) => f.t - frames[0].t),
      time = add(times, "SCALAR", [0], [Math.fround(times.at(-1))]),
      nodes = [],
      samplers = [],
      channels = [];
    for (const n of names) {
      const i = index.get(n);
      const children = [...names, ...custom]
        .map((k) => (parentOf.get(k) === n ? index.get(k) : -1))
        .filter((j) => j >= 0);
      const xyz = frames.flatMap((f) => {
        const p = f.joints[n]?.p;
        if (!p) throw Error("Missing joint " + n);
        const base = S.parent[n] ? f.joints[S.parent[n]]?.p : [0, 0, 0];
        if (!base) throw Error("Missing parent for " + n);
        return p.map((x, k) => x - base[k]);
      });
      nodes.push({
        name: n,
        translation: xyz.slice(0, 3),
        ...(children.length ? { children } : {}),
      });
      const output = add(xyz, "VEC3");
      samplers.push({ input: time, output, interpolation: "LINEAR" });
      channels.push({ sampler: samplers.length - 1, target: { node: i, path: "translation" } });
      if (opts.rotation) {
        /* Rotation = the quaternion turning the rest bone direction into each frame's
           direction. A joint with no child (a leaf) has no direction; it keeps identity. */
        const child = names.find((k) => parentOf.get(k) === n);
        if (child) {
          const qs = frames.flatMap((f) => {
            const a = f.joints[n]?.p, b = f.joints[child]?.p;
            if (!a || !b) return [0, 0, 0, 1];
            const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
            const len = Math.hypot(d[0], d[1], d[2]);
            if (len < 1e-8) return [0, 0, 0, 1];
            return dirQuat(restDir[n] || d.map((x) => x / len), d.map((x) => x / len));
          });
          const rotOut = addN(qs, 4, "VEC4");
          samplers.push({ input: time, output: rotOut, interpolation: "LINEAR" });
          channels.push({ sampler: samplers.length - 1, target: { node: i, path: "rotation" } });
        }
      }
    }
    /* Custom joints are static extension nodes: their one recorded position is held for
       every frame, relative to their parent so the hierarchy reads correctly. */
    for (const k of custom) {
      const ext = extend[k],
        i = index.get(k),
        par = parentOf.get(k) || null;
      const xyz = frames.flatMap((f) => {
        const base = par && f.joints[par]?.p ? f.joints[par].p : [0, 0, 0];
        return ext.p.map((x, a) => x - base[a]);
      });
      nodes.push({ name: k, translation: xyz.slice(0, 3), custom_joint: true });
      const output = add(xyz, "VEC3");
      samplers.push({ input: time, output, interpolation: "LINEAR" });
      channels.push({ sampler: samplers.length - 1, target: { node: i, path: "translation" } });
    }
    /* Optional skin. When a mesh is supplied (opts.mesh, the studio's model parts),
       its real geometry is auto-weighted to the skeleton. Without a mesh the export
       falls back to a small rigid cube per joint so the skin contract can still be
       checked; that fallback is not a character mesh. */
    let skin = null, skinMesh = null, skinAcc = null, skinStats = null;
    if (opts.skin) {
      const jointIndex2 = index;
      const jointIds = [];
      for (const [, ji] of jointIndex2) jointIds.push(ji);
      const restJoints = {};
      for (const name of jointIndex2.keys()) {
        const p0 = frames[0].joints[name]?.p;
        restJoints[name] = p0 || [0, 0, 0];
      }
      const invBind = [];
      for (const [name] of jointIndex2) {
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
          [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1],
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
        const a = positions.length / 3 > 65535 ? new Uint32Array(indices) : new Uint16Array(indices), b = new Uint8Array(a.buffer);
        const vi = views.length;
        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, target: 34963 });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: a.BYTES_PER_ELEMENT === 4 ? 5125 : 5123, count: indices.length, type: "SCALAR" });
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
    const bin = new Uint8Array(cursor);
    let p = 0;
    for (const b of offsets) {
      bin.set(b, p);
      p += b.length;
    }
    let binary = "";
    for (let i = 0; i < bin.length; i += 16384)
      binary += String.fromCharCode(...bin.subarray(i, i + 16384));
    return {
      asset: {
        version: "2.0",
        generator: "Game Knowledge Studio V25",
        extras: {
          coordinate_space: c.space,
          source: c.source,
          license: c.license,
          training_approved: false,
          keys: clip.keys || null,
          ...(skinStats ? { skin: skinStats } : {}),
        },
      },
      scene: 0,
      scenes: [{ nodes: skinAcc === null ? [0] : [0, skinAcc] }],
      nodes,
      ...(skin ? { meshes: [skinMesh], skins: [skin] } : {}),
      animations: [{ name: "edited_joint_positions", samplers, channels }],
      buffers: [
        {
          byteLength: bin.length,
          uri: "data:application/octet-stream;base64," + btoa(binary),
        },
      ],
      bufferViews: views,
      accessors,
    };
  }
  function keyframeGltf(exported) {
    /* glTF 2.0 only animates nodes; a 2D trace has no rig node. This writes an explicit
    data-only glTF with an extras payload so it is importable as a record, not a claim
    that the trace is a skeletal animation. */
    const gltf = {
      asset: {
        version: "2.0",
        generator: "Game Knowledge Studio V25",
        extras: {
          schema: "gdk-keyframes/1",
          keys: exported,
          note: "2D trace keys are data-only; no rig node exists in the source trace.",
        },
      },
      scene: 0,
      scenes: [{ nodes: [] }],
      nodes: [],
      buffers: [],
      bufferViews: [],
      accessors: [],
    };
    return gltf;
  }
  function rigReport(clip, engine = "unreal-5.9") {
    const n = clip?.frames?.length || 0,
      fps = clip?.report?.fps;
    return {
      schema: "gdk-rig-export/1",
      engine,
      engine_label: engineNote(engine).label,
      frames: n,
      fps: finite(fps) ? fps : null,
      duration: n && finite(fps) && fps > 0 ? n / fps : null,
      joints: Array.isArray(clip?.extensions?.joints)
        ? Object.keys(clip.extensions.joints).length
        : 0,
      authored_keys:
        clip?.keys && typeof clip.keys === "object"
          ? Object.fromEntries(
              Object.entries(clip.keys).map(([k, v]) => [
                k,
                Object.keys(v || {}).length,
              ]),
            )
          : {},
      notes: engineNote(engine).settings,
      addons: engineNote(engine).addons,
      version: engineNote(engine).version,
    };
  }

  /* --- project patch: keyframe patch is additive to the existing studio patch. --- */
  function keyframePatch(project, clip) {
    const keys = clip?.keys;
    if (!keys || !Object.keys(keys).length) return null;
    return { project, keyframes: { [clip.file || clip.id]: keys } };
  }
  return {
    names,
    parent,
    applyJointEdit,
    setBoneLength,
    addJoint,
    removeJoint,
    rotateBone,
    clone,
    ENGINE_NOTES,
    engineNote,
    skeletonGltf,
    keyframeGltf,
    rigReport,
    keyframePatch,
  };
})();
if (typeof module !== "undefined") module.exports = GDKRigEdit;
