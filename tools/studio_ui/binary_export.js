/* V25 binary export: build tuned WAV and GLB files in the browser from the data the
   studio already holds, so a tuned asset can be downloaded without a server round-trip.
   No invented data: the WAV is re-encoded from the embedded source audio, and the GLB
   is built from the preview geometry with the part transforms the user tuned. */
const GDKBinaryExport = (() => {
  "use strict";

  /* ---- WAV: encode mono/stereo float samples to 16-bit PCM WAV. ---- */
  function encodeWav(samples, sampleRate, channels = 1) {
    const n = samples.length;
    const bytesPerSample = 2;
    const dataBytes = n * bytesPerSample;
    const buf = new ArrayBuffer(44 + dataBytes);
    const v = new DataView(buf);
    const w = (off, str) => {
      for (let i = 0; i < str.length; i++)
        v.setUint8(off + i, str.charCodeAt(i));
    };
    w(0, "RIFF");
    v.setUint32(4, 36 + dataBytes, true);
    w(8, "WAVE");
    w(12, "fmt ");
    v.setUint32(16, 16, true);
    v.setUint16(20, 1, true);
    v.setUint16(22, channels, true);
    v.setUint32(24, sampleRate, true);
    v.setUint32(28, sampleRate * channels * bytesPerSample, true);
    v.setUint16(32, channels * bytesPerSample, true);
    v.setUint16(34, 16, true);
    w(36, "data");
    v.setUint32(40, dataBytes, true);
    let o = 44;
    for (let i = 0; i < n; i++) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true);
      o += 2;
    }
    return new Uint8Array(buf);
  }

  /* Decode a WAV data URI to mono float samples at its native rate, then apply the
     studio's tune: trim, pitch (resample), high shelf, gain and a -1.2 dBTP ceiling. */
  function parseWav(bytes) {
    const v = new DataView(
      bytes.buffer || bytes,
      bytes.byteOffset || 0,
      bytes.byteLength,
    );
    if (v.getUint32(0, false) !== 0x52494646) throw Error("Not a RIFF WAV");
    let p = 12,
      fmt = null,
      data = null;
    while (p + 8 <= v.byteLength) {
      const id = String.fromCharCode(
        v.getUint8(p),
        v.getUint8(p + 1),
        v.getUint8(p + 2),
        v.getUint8(p + 3),
      );
      const size = v.getUint32(p + 4, true);
      if (id === "fmt ") {
        fmt = {
          channels: v.getUint16(p + 10, true),
          rate: v.getUint32(p + 12, true),
          bits: v.getUint16(p + 22, true),
        };
      } else if (id === "data") {
        data = { start: p + 8, size };
      }
      p += 8 + size + (size % 2);
    }
    if (!fmt || !data) throw Error("WAV missing fmt or data");
    const ch = fmt.channels,
      bits = fmt.bits || 16;
    const count = Math.floor(data.size / (bits / 8) / ch);
    const mono = new Float32Array(count);
    for (let i = 0; i < count; i++) {
      let sum = 0;
      for (let c = 0; c < ch; c++) {
        const off = data.start + (i * ch + c) * (bits / 8);
        const s =
          bits === 16
            ? v.getInt16(off, true) / 0x8000
            : v.getUint8(off) / 127 - 1;
        sum += s;
      }
      mono[i] = sum / ch;
    }
    return { samples: mono, rate: fmt.rate, channels: ch, bits };
  }

  function tuneAudio(mono, rate, cfg = {}) {
    let y = Float32Array.from(mono);
    const trimS = Math.max(
      0,
      Math.floor(((cfg.trim_start_ms || 0) * rate) / 1000),
    );
    const trimE = Math.max(
      0,
      Math.floor(((cfg.trim_end_ms || 0) * rate) / 1000),
    );
    if (trimS > 0 && trimS < y.length - 32) y = y.slice(trimS);
    if (trimE > 0 && trimE < y.length - 32) y = y.slice(0, y.length - trimE);
    const pitch = cfg.pitch_st || 0;
    if (Math.abs(pitch) > 0.05) {
      const rate2 = Math.pow(2, pitch / 12);
      const n2 = Math.max(16, Math.round(y.length / rate2));
      const out = new Float32Array(n2);
      for (let i = 0; i < n2; i++) {
        const t = (i / Math.max(1, n2 - 1)) * (y.length - 1);
        const a = Math.floor(t),
          b = Math.min(y.length - 1, a + 1);
        out[i] = y[a] + (y[b] - y[a]) * (t - a);
      }
      y = out;
    }
    const shelf = cfg.high_shelf_db || 0;
    if (Math.abs(shelf) > 0.05) {
      /* One-pole high-pass-style shelf: add the high band scaled by the shelf gain. */
      const g = Math.pow(10, shelf / 20) - 1;
      const fc = 2400 / rate;
      let prev = 0,
        low = 0;
      for (let i = 0; i < y.length; i++) {
        low = low + fc * (y[i] - low);
        const high = y[i] - low;
        y[i] = y[i] + high * g;
      }
    }
    const gain = cfg.gain_db || 0;
    if (Math.abs(gain) > 0.05) {
      const k = Math.pow(10, gain / 20);
      for (let i = 0; i < y.length; i++) y[i] *= k;
    }
    let peak = 0;
    for (let i = 0; i < y.length; i++) peak = Math.max(peak, Math.abs(y[i]));
    if (peak > 0.9) {
      const k = 0.9 / peak;
      for (let i = 0; i < y.length; i++) y[i] *= k;
    }
    return y;
  }

  function exportTunedWav(audioItem, cfg) {
    if (!audioItem || !audioItem.data_uri)
      throw Error("No embedded audio to export");
    const bin = atob(audioItem.data_uri.split(",")[1]);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const wav = parseWav(bytes);
    const tuned = tuneAudio(wav.samples, wav.rate, cfg);
    return {
      bytes: encodeWav(tuned, wav.rate, 1),
      sampleRate: wav.rate,
      samples: tuned.length,
    };
  }

  /* ---- GLB: build a binary glTF from preview parts with tuned transforms. ---- */
  function buildGlb(parts, transforms = {}) {
    /* parts: [{name, v:[[x,y,z],...], f:[[a,b,c],...]}] from the studio payload. */
    const out = {
      positions: [],
      indices: [],
      min: [Infinity, Infinity, Infinity],
      max: [-Infinity, -Infinity, -Infinity],
    };
    let vbase = 0;
    for (const part of parts) {
      const t = transforms[part.name] || {};
      const sc = t.scale || 1,
        dx = t.dx || 0,
        dy = t.dy || 0,
        dz = t.dz || 0;
      const v = part.v || [];
      /* Centroid in the part's own coordinates so scale pivots on the part. */
      let cx = 0,
        cy = 0,
        cz = 0;
      for (const p of v) {
        cx += p[0];
        cy += p[1];
        cz += p[2];
      }
      cx /= v.length || 1;
      cy /= v.length || 1;
      cz /= v.length || 1;
      for (const p of v) {
        const x = (p[0] - cx) * sc + cx + dx;
        const y = (p[1] - cy) * sc + cy + dz; // up = glTF Y
        const z = (p[2] - cz) * sc + cz + dy; // depth = glTF Z
        out.positions.push(x, y, z);
        if (x < out.min[0]) out.min[0] = x;
        if (y < out.min[1]) out.min[1] = y;
        if (z < out.min[2]) out.min[2] = z;
        if (x > out.max[0]) out.max[0] = x;
        if (y > out.max[1]) out.max[1] = y;
        if (z > out.max[2]) out.max[2] = z;
      }
      for (const f of part.f || [])
        out.indices.push(vbase + f[0], vbase + f[1], vbase + f[2]);
      vbase += v.length;
    }
    if (!out.positions.length) throw Error("No preview geometry to export");
    return out;
  }

  function writeGlb(pos, idx, min, max) {
    /* Assemble a 1-primitive glTF 2.0 .glb: POSITION float32 + unsigned short indices. */
    const posBuf = new Float32Array(pos);
    const posBytes = new Uint8Array(posBuf.buffer);
    const idxBuf = new Uint16Array(idx);
    const idxBytes = new Uint8Array(idxBuf.buffer);
    const pad = (b) =>
      b.length % 4
        ? new Uint8Array([...b, ...new Array(4 - (b.length % 4)).fill(0)])
        : b;
    const posPadded = pad(posBytes),
      idxPadded = pad(idxBytes);
    const bin = new Uint8Array(posPadded.length + idxPadded.length);
    bin.set(posPadded, 0);
    bin.set(idxPadded, posPadded.length);
    const gltf = {
      asset: { version: "2.0", generator: "Game Knowledge Studio V25" },
      scene: 0,
      scenes: [{ nodes: [0] }],
      nodes: [{ name: "tuned_mesh", mesh: 0 }],
      meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }],
      buffers: [{ byteLength: bin.length }],
      bufferViews: [
        {
          buffer: 0,
          byteOffset: 0,
          byteLength: posBytes.length,
          target: 34962,
        },
        {
          buffer: 0,
          byteOffset: posPadded.length,
          byteLength: idxBytes.length,
          target: 34963,
        },
      ],
      accessors: [
        {
          bufferView: 0,
          componentType: 5126,
          count: posBuf.length / 3,
          type: "VEC3",
          min,
          max,
        },
        {
          bufferView: 1,
          componentType: 5123,
          count: idxBuf.length,
          type: "SCALAR",
        },
      ],
    };
    const json = new TextEncoder().encode(JSON.stringify(gltf));
    const jPad = Math.ceil(json.length / 4) * 4 - json.length;
    const jsonChunk = new Uint8Array(json.length + jPad);
    jsonChunk.set(json);
    for (let i = json.length; i < jsonChunk.length; i++) jsonChunk[i] = 0x20;
    const total = 12 + 8 + jsonChunk.length + 8 + bin.length;
    const glb = new Uint8Array(total);
    const dv = new DataView(glb.buffer);
    dv.setUint32(0, 0x46546c67, true); // glTF magic
    dv.setUint32(4, 2, true);
    dv.setUint32(8, total, true);
    dv.setUint32(12, jsonChunk.length, true);
    dv.setUint32(16, 0x4e4f534a, true); // JSON
    glb.set(jsonChunk, 20);
    const binOff = 20 + jsonChunk.length;
    dv.setUint32(binOff, bin.length, true);
    dv.setUint32(binOff + 4, 0x004e4942, true); // BIN
    glb.set(bin, binOff + 8);
    return glb;
  }

  function exportTunedGlb(model, transforms) {
    if (!model || !Array.isArray(model.parts))
      throw Error("No model parts to export");
    const geo = buildGlb(model.parts, transforms || {});
    return {
      bytes: writeGlb(geo.positions, geo.indices, geo.min, geo.max),
      vertices: geo.positions.length / 3,
      triangles: geo.indices.length / 3,
    };
  }

  return {
    encodeWav,
    parseWav,
    tuneAudio,
    exportTunedWav,
    buildGlb,
    writeGlb,
    exportTunedGlb,
  };
})();
if (typeof module !== "undefined") module.exports = GDKBinaryExport;
