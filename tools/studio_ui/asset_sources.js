/* V25 asset-source connectivity: records the provider and license for local files.
   It never downloads, fetches or invents a license; every entry is user supplied. */
const GDKAssetSources = (() => {
  "use strict";
  const KINDS = {
    cc0: "CC0 / public domain",
    free: "Free / permissive",
    local: "Local / original",
  };
  const MAX = 200;
  function normalize(entry) {
    if (!entry || typeof entry !== "object") return null;
    const kind = KINDS[entry.kind] ? entry.kind : "local";
    const provider = String(entry.provider || "")
      .trim()
      .slice(0, 80);
    const url = String(entry.url || "")
      .trim()
      .slice(0, 300);
    const file = String(entry.file || "")
      .trim()
      .slice(0, 200);
    if (!provider && !file) return null;
    if (url && !/^https?:\/\//i.test(url)) return null;
    return { kind, provider, url, file };
  }
  function add(list, entry) {
    const e = normalize(entry);
    if (!e)
      throw Error(
        "Source needs a provider or file name, and an http(s) URL if given.",
      );
    const next = (Array.isArray(list) ? list : []).filter(
      (x) => !(x.file === e.file && e.file),
    );
    next.push(e);
    return next.slice(-MAX);
  }
  function forFile(list, file) {
    return (Array.isArray(list) ? list : []).filter((x) => x.file === file);
  }
  function toText(list) {
    return (Array.isArray(list) ? list : [])
      .map(
        (x) =>
          `${x.file || "*"}\t${KINDS[x.kind] || x.kind}\t${x.provider || ""}\t${x.url || ""}`,
      )
      .join("\n");
  }
  function demo() {
    return add(
      add([], {
        kind: "cc0",
        provider: "Poly Haven",
        url: "https://polyhaven.com",
        file: "crate.glb",
      }),
      {
        kind: "free",
        provider: "Kenney",
        url: "https://kenney.nl",
        file: "ui_click.wav",
      },
    );
  }
  return { KINDS, MAX, normalize, add, forFile, toText, demo };
})();
if (typeof module !== "undefined") module.exports = GDKAssetSources;
