import io

p = "tools/studio_ui/rig_export.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
rl = "\r\n" in raw
s = raw.replace("\r\n", "\n")

# 1) JOINTS_0 must be UNSIGNED_BYTE or UNSIGNED_SHORT: write a dedicated helper + use it.
old_j = """      const jointsAcc = addN(jointsAttr, 4, "VEC4");
      const weightsAcc = addN(weightsAttr, 4, "VEC4");"""
new_j = """      /* JOINTS_0 must be unsigned byte or unsigned short in glTF; write UNSIGNED_SHORT. */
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
      const weightsAcc = addN(weightsAttr, 4, "VEC4");"""
assert old_j in s
s = s.replace(old_j, new_j, 1)

# 2) POSITION and weights accessors should have a bufferView target (ARRAY_BUFFER 34962),
#    indices ELEMENT_ARRAY_BUFFER 34963. The view for indices is created inside idxAcc.
old_idx = """        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: 5123, count: indices.length, type: "SCALAR" });"""
new_idx = """        views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, target: 34963 });
        offsets.push(b);
        cursor += b.length;
        const id = accessors.length;
        accessors.push({ bufferView: vi, componentType: 5123, count: indices.length, type: "SCALAR" });"""
assert old_idx in s
s = s.replace(old_idx, new_idx, 1)

# 3) give addN an optional view target so attribute views are marked ARRAY_BUFFER.
old_addn = """    function addN(values, componentCount, type, min, max, componentType) {
      const a = new Float32Array(values), b = new Uint8Array(a.buffer);
      const vi = views.length;
      views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length });
      offsets.push(b);
      cursor += b.length;
      const id = accessors.length;
      accessors.push({ bufferView: vi, componentType: componentType || 5126, count: values.length / componentCount, type, ...(min ? { min, max } : {}) });
      return id;
    }"""
new_addn = """    function addN(values, componentCount, type, min, max, componentType, target) {
      const a = new Float32Array(values), b = new Uint8Array(a.buffer);
      const vi = views.length;
      views.push({ buffer: 0, byteOffset: cursor, byteLength: b.length, ...(target ? { target } : {}) });
      offsets.push(b);
      cursor += b.length;
      const id = accessors.length;
      accessors.push({ bufferView: vi, componentType: componentType || 5126, count: values.length / componentCount, type, ...(min ? { min, max } : {}) });
      return id;
    }"""
assert old_addn in s
s = s.replace(old_addn, new_addn, 1)

# 4) pass target 34962 for POSITION and weights
s = s.replace(
    'const posAcc = addN(positions, 3, "VEC3", [-1000, -1000, -1000], [1000, 1000, 1000]);',
    'const posAcc = addN(positions, 3, "VEC3", [-1000, -1000, -1000], [1000, 1000, 1000], 5126, 34962);',
)
s = s.replace(
    'const weightsAcc = addN(weightsAttr, 4, "VEC4");',
    'const weightsAcc = addN(weightsAttr, 4, "VEC4", null, null, 5126, 34962);',
)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("skin accessor fix applied")
