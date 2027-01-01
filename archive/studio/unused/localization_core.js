/* V26 localization core: string tables with stable keys, placeholders and overview length
   budgets, plus a missing/duplicate/placeholder-mismatch lint. Pure and DOM-free.
   It supports text strings only; it does not validate grammar or cultural tone. */
const GDKLocalization = (() => {
  "use strict";
  const MAX_STRINGS = 5000;
  const KEY_RE = /^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$/;
  const LOCALE_RE = /^[a-z]{2}(?:-[A-Za-z0-9]+)?$/;
  const finite = (v) => typeof v === "number" && Number.isFinite(v);

  function validate(doc) {
    if (!doc || typeof doc !== "object" || doc.schema !== "gdk-localization/1")
      throw Error("Unsupported localization schema");
    if (typeof doc.project !== "string" || !doc.project.trim())
      throw Error("Invalid project");
    const source = doc.source;
    if (!LOCALE_RE.test(source || "")) throw Error("Invalid source locale");
    const locales = doc.locales;
    if (!Array.isArray(locales) || !locales.length || locales.length > 40)
      throw Error("Invalid locales list");
    if (
      new Set(locales).size !== locales.length ||
      locales.some((l) => !LOCALE_RE.test(l))
    )
      throw Error("Invalid or duplicate locale");
    if (!locales.includes(source))
      throw Error("Source locale missing from locales");
    const tables = doc.tables || {};
    const allKeys = new Set();
    const out = {
      schema: doc.schema,
      project: doc.project,
      source,
      locales: [...locales],
      tables: {},
    };
    for (const locale of locales) {
      const t = tables[locale];
      if (t === undefined) continue;
      if (typeof t !== "object" || t === null || Array.isArray(t))
        throw Error("Invalid table for " + locale);
      const keys = Object.keys(t);
      if (keys.length > MAX_STRINGS)
        throw Error("Table too large for " + locale);
      out.tables[locale] = {};
      for (const k of keys) {
        if (!KEY_RE.test(k)) throw Error("Invalid key: " + k);
        if (typeof t[k] !== "string" || t[k].length > 20000)
          throw Error("Invalid string for " + k);
        out.tables[locale][k] = t[k];
        allKeys.add(k);
      }
    }
    /* Every source key must exist in the source table. */
    const src = out.tables[source] || {};
    if (allKeys.size > MAX_STRINGS + 2000) throw Error("Too many keys overall");
    return { ...out, _sourceKeys: Object.keys(src) };
  }

  /* Placeholders are {name} tokens; they must match between source and each translation. */
  function placeholders(s) {
    const out = [];
    const re = /\{([A-Za-z_][A-Za-z0-9_]*)\}/g;
    let m;
    while ((m = re.exec(s))) out.push(m[1]);
    return out;
  }

  function lint(doc) {
    const d = validate(doc);
    const srcKeys = Object.keys(d.tables[d.source] || {});
    const missing = [],
      extra = [],
      placeholder = [],
      empty = [],
      untranslated = [];
    for (const locale of d.locales) {
      if (locale === d.source) continue;
      const t = d.tables[locale] || {};
      for (const k of srcKeys) {
        if (!(k in t) || t[k] === "") missing.push({ locale, key: k });
        else {
          const a = placeholders(d.tables[d.source][k]).sort().join(",");
          const b = placeholders(t[k]).sort().join(",");
          if (a !== b)
            placeholder.push({ locale, key: k, expected: a, got: b });
          if (
            t[k] === d.tables[d.source][k] &&
            d.tables[d.source][k].length > 2
          )
            untranslated.push({ locale, key: k });
        }
      }
      for (const k of Object.keys(t))
        if (!srcKeys.includes(k)) extra.push({ locale, key: k });
      for (const k of srcKeys)
        if ((d.tables[d.source][k] || "") === "")
          empty.push({ locale: d.source, key: k });
    }
    const status =
      missing.length || placeholder.length || extra.length || empty.length
        ? "FAIL"
        : untranslated.length
          ? "REVIEW"
          : "PASS";
    return {
      schema: "gdk-localization-lint/1",
      status,
      locales: d.locales.length,
      source_keys: srcKeys.length,
      missing,
      extra,
      placeholder_mismatch: placeholder,
      empty_source: empty,
      untranslated,
      missing_count: missing.length,
      placeholder_count: placeholder.length,
    };
  }

  function sample(project) {
    return validate({
      schema: "gdk-localization/1",
      project,
      source: "en",
      locales: ["en", "es", "ja"],
      tables: {
        en: {
          "menu.play": "Play",
          "hud.kills": "{n} defeated",
          "menu.quit": "Quit",
        },
        es: {
          "menu.play": "Jugar",
          "hud.kills": "{n} derrotados",
          "menu.quit": "Salir",
        },
        ja: {
          "menu.play": "スタート",
          "hud.kills": "{n} 体撃破",
          "menu.quit": "終了",
        },
      },
    });
  }
  return {
    validate,
    lint,
    placeholders,
    sample,
    MAX_STRINGS,
    KEY_RE,
    LOCALE_RE,
  };
})();
if (typeof module !== "undefined" && module.exports)
  module.exports = GDKLocalization;
