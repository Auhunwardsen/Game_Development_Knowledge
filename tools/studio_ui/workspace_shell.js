/* V25 workspace shell: shared dock controls, focus view and layout persistence.
   Pure helper functions are exported for tests; the DOM wiring only runs when a
   browser document with studio rooms exists. */
const GDKWorkspaceShell = (() => {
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
  const validRoom = (id) => rooms.includes(id);
  function focusRoom(room) {
    return validRoom(room) ? room : null;
  }
  function nextRoom(current, step) {
    const i = rooms.indexOf(current);
    return i < 0 ? rooms[0] : rooms[(i + step + rooms.length) % rooms.length];
  }
  function summary(counts) {
    const c = counts || {};
    return [
      {
        id: "clips",
        label: "Clips",
        value: Number.isFinite(c.clips) ? String(c.clips) : "0",
      },
      {
        id: "models",
        label: "Models",
        value: Number.isFinite(c.models) ? String(c.models) : "0",
      },
      {
        id: "audio",
        label: "Audio",
        value: Number.isFinite(c.audio) ? String(c.audio) : "0",
      },
      {
        id: "sprites",
        label: "Sprites",
        value: Number.isFinite(c.sprites) ? String(c.sprites) : "0",
      },
      {
        id: "levels",
        label: "Layouts",
        value: Number.isFinite(c.levels) ? String(c.levels) : "0",
      },
    ];
  }
  return { rooms, validRoom, focusRoom, nextRoom, summary };
})();
if (typeof module !== "undefined") module.exports = GDKWorkspaceShell;

if (typeof document !== "undefined" && document.querySelectorAll) {
  (() => {
    "use strict";
    const $ = (id) => document.getElementById(id);
    const body = document.body;
    /* One focus toggle per room: hides side docks for the active workspace and remembers it. */
    function setFocus(room, on) {
      const roomEl = $("room-" + room);
      if (!roomEl) return;
      const active = roomEl.classList.contains("active");
      if (active) body.classList.toggle("ws-focus", !!on);
      syncToggles();
    }
    function syncToggles() {
      for (const r of GDKWorkspaceShell.rooms) {
        const b = $("wsFocus-" + r);
        if (!b) continue;
        const roomEl = $("room-" + r),
          active = roomEl && roomEl.classList.contains("active");
        const on =
          active &&
          (r === "anim"
            ? roomEl.classList.contains("anim-focus")
            : body.classList.contains("ws-focus"));
        b.setAttribute("aria-pressed", String(!!on));
        b.textContent = on ? "Exit focus" : "Focus view";
      }
    }
    function injectStyles() {
      if ($("wsShellStyle")) return;
      const link = document.querySelector("link[data-ws-shell]");
      if (link) return;
    }
    /* Create one focus toggle inside each editable room's heading so the toggle is live. */
    function ensureFocusButtons() {
      for (const r of ["model", "audio", "sprite", "lighting", "level"]) {
        const roomEl = $("room-" + r);
        if (!roomEl) continue;
        if ($("wsFocus-" + r)) continue;
        const head = roomEl.querySelector(".ws-heading");
        if (!head) continue;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.id = "wsFocus-" + r;
        btn.className = "ws-focus-btn";
        btn.textContent = "Focus view";
        btn.setAttribute("aria-pressed", "false");
        btn.title = "Maximize this workspace; side docks hide";
        head.appendChild(btn);
      }
    }
    document.addEventListener("gdk-room-change", (e) => {
      const room = e.detail;
      for (const r of GDKWorkspaceShell.rooms) {
        const b = $("wsFocus-" + r);
        if (!b) continue;
        b.onclick = () => {
          if (r === "anim") {
            $("animFocus")?.click();
            syncToggles();
            return;
          }
          setFocus(r, !body.classList.contains("ws-focus"));
        };
      }
      if (room !== "anim") body.classList.remove("ws-focus");
      syncToggles();
    });
    document.addEventListener("keydown", (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return;
      if (
        e.key === "f" &&
        !e.target.closest("input,textarea,select,[contenteditable]")
      ) {
        const active = document.querySelector(".room.active");
        if (!active) return;
        const room = active.id.replace("room-", "");
        if (room === "anim" && $("animFocus")) {
          $("animFocus").click();
          syncToggles();
          e.preventDefault();
        } else {
          setFocus(room, !body.classList.contains("ws-focus"));
          e.preventDefault();
        }
      }
    });
    injectStyles();
    ensureFocusButtons();
    syncToggles();
  })();
}
