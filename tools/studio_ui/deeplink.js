/* V25 deep links: a small, version-tolerant description for opening the studio
   directly on a room and optional asset, plus CC0 / free-source connectivity notes. */
const GDKDeepLink = (() => {
  "use strict";
  const rooms = [
    "anim",
    "model",
    "audio",
    "sprite",
    "lighting",
    "level",
    "motion",
    "narrative",
    "designer",
    "exchange",
  ];
  function build(room, extra = {}) {
    if (!rooms.includes(room)) throw Error("Unknown room " + room);
    const out = { v: 1, room };
    for (const k of [
      "clip",
      "model",
      "audio",
      "sprite",
      "level",
      "workspace",
    ]) {
      if (extra[k] !== undefined && extra[k] !== null && extra[k] !== "")
        out[k] = String(extra[k]).slice(0, 200);
    }
    return out;
  }
  function parse(text) {
    if (typeof text !== "string" || !text.trim()) return null;
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      return null;
    }
    if (!data || typeof data !== "object" || !rooms.includes(data.room))
      return null;
    const out = { v: 1, room: data.room };
    for (const k of ["clip", "model", "audio", "sprite", "level", "workspace"])
      if (typeof data[k] === "string" && data[k])
        out[k] = data[k].slice(0, 200);
    return out;
  }
  function hash(url) {
    const m = /[#&]gdk=([^&]+)/.exec(url || "");
    if (!m) return null;
    try {
      return parse(decodeURIComponent(m[1]));
    } catch {
      return null;
    }
  }
  /* Asset source connectivity: a project may declare which CC0 or free providers it uses.
   The studio records the choice; it never downloads or fabricates a license. */
  const SOURCE_KINDS = {
    cc0: {
      label: "CC0 / public domain",
      note: "Public-domain assets; verify the provider page and keep the source URL in the asset record.",
    },
    free: {
      label: "Free / permissive",
      note: "Free-licensed assets; record the exact license name and provider URL per asset.",
    },
    local: {
      label: "Local / original",
      note: "Files created or owned by the project; no external license required.",
    },
  };
  function selftest() {
    return (
      rooms.length === 10 &&
      build("anim", { clip: "x" }).clip === "x" &&
      parse('{"room":"model"}').room === "model" &&
      hash("#gdk=%7B%22room%22%3A%22motion%22%7D").room === "motion"
    );
  }
  return { rooms, build, parse, hash, SOURCE_KINDS, selftest };
})();
if (typeof module !== "undefined") module.exports = GDKDeepLink;
