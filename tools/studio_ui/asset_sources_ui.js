/* V25 asset-source panel: records which provider and license each Exchange file came from. */
const GDKAssetSourcesUI = (() => {
  "use strict";
  if (typeof document === "undefined") return null;
  const A = typeof GDKAssetSources !== "undefined" ? GDKAssetSources : null,
    $ = (id) => document.getElementById(id);
  let entries = [],
    currentFile = "";
  function storageKey() {
    return "gdk-asset-sources-" + (window.STUDIO?.workspace_id || "local");
  }
  function load() {
    try {
      const raw = localStorage.getItem(storageKey());
      entries = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(entries)) entries = [];
    } catch {
      entries = [];
    }
  }
  function save() {
    try {
      localStorage.setItem(storageKey(), JSON.stringify(entries));
    } catch {}
  }
  function selectedFile() {
    return currentFile;
  }
  function render() {
    const list = $("exSourceList");
    if (!list) return;
    list.innerHTML = "";
    if (!entries.length) {
      const p = document.createElement("p");
      p.className = "muted";
      p.textContent = "No sources recorded yet.";
      list.appendChild(p);
      return;
    }
    entries.forEach((e) => {
      const row = document.createElement("div");
      row.className = "part-item";
      row.textContent =
        (e.file || "*") +
        " · " +
        (A.KINDS[e.kind] || e.kind) +
        " · " +
        (e.provider || "") +
        (e.url ? " · " + e.url : "");
      list.appendChild(row);
    });
  }
  function addSource() {
    if (!A) return;
    const kind = $("exSourceKind")?.value || "local",
      provider = $("exProvider")?.value || "",
      url = $("exProviderUrl")?.value || "";
    const file = selectedFile();
    try {
      entries = A.add(entries, { kind, provider, url, file });
      save();
      render();
      $("exSourceNote").textContent = file
        ? "Recorded source for " +
          file +
          ". Verify the license on the provider page."
        : "Recorded project-level source (no file selected). Verify the license on the provider page.";
    } catch (e) {
      $("exSourceNote").textContent = e.message;
    }
  }
  function copySources() {
    const text = A.toText(entries);
    navigator.clipboard
      ?.writeText(text)
      .then(() => {
        if ($("exSourceNote"))
          $("exSourceNote").textContent =
            "Copied " +
            (entries.length ? entries.length : 0) +
            " source entries.";
      })
      .catch(() => {
        if ($("exSourceNote"))
          $("exSourceNote").textContent = text || "No sources recorded yet.";
      });
  }
  function init() {
    if (!$("exSourcesPanel")) return;
    load();
    render();
    $("exSourceAdd")?.addEventListener("click", addSource);
    $("exSourceCopy")?.addEventListener("click", copySources);
    document.addEventListener("gdk-room-change", (e) => {
      if (e.detail === "exchange") {
        load();
        render();
      }
    });
    document.addEventListener("gdk-asset-selected", (e) => {
      currentFile = e.detail && e.detail.file ? e.detail.file : "";
      render();
    });
  }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", init);
  else init();
  return { addSource, copySources, render, getEntries: () => entries.slice() };
})();
