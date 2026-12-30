/* V25 deep-link UI: opens the room named in the URL hash and records optional focus. */
const GDKDeepLinkUI = (() => {
  "use strict";
  if (typeof document === "undefined") return null;
  const L =
    typeof GDKDeepLink !== "undefined"
      ? GDKDeepLink
      : { parse: () => null, hash: () => null };
  function openFromHash() {
    const target = L.hash(location.hash);
    if (!target) return null;
    const tab = document.getElementById("tab-" + target.room);
    if (!tab) return null;
    tab.click();
    document.dispatchEvent(new CustomEvent("gdk-deeplink", { detail: target }));
    return target;
  }
  window.addEventListener("hashchange", () => {
    const t = openFromHash();
    if (t && window.sessionStorage) {
      try {
        sessionStorage.setItem("gdk-deeplink", JSON.stringify(t));
      } catch {}
    }
  });
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", () => {
      try {
        openFromHash();
      } catch {}
    });
  else {
    try {
      openFromHash();
    } catch {}
  }
  return { openFromHash };
})();
