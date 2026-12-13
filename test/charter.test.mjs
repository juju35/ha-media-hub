// ha-* charter: no filled button in the panel (an outline on a see-through face; the main action with an accent
// outline, a danger with a red one; the picked filter outlined, not filled), list rows with a 10 px radius.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bundle } from "../scripts/bundle.mjs";

const panel = bundle("src/media-hub-panel/index.js");
// The declarations of every CSS rule with this exact selector at the start of a line.
const rule = (css, sel) =>
  [...css.matchAll(new RegExp(`(?:^|\\n)[ \\t]*${sel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} ?\\{([^}]*)\\}`, "g"))].map((m) => m[1]).join(";");
const NEUTRAL = /border: 1px solid color-mix\(in srgb, var\(--primary-text-color, #212121\) 18%, transparent\)/;

test("charter: no filled button", () => {
  for (const sel of [".btn", ".btn.primary", ".btn.danger", ".chip", ".chip.on", '.pf-pill[aria-selected="true"]', ".pf-acts > .on"]) {
    assert.ok(rule(panel, sel), `${sel} is styled`);
    assert.doesNotMatch(rule(panel, sel).replace(/background: transparent;?/, ""), /background/, sel);
  }
  assert.match(rule(panel, ".btn"), NEUTRAL);
  assert.match(rule(panel, ".btn"), /border-radius: 18px/);
  assert.match(rule(panel, ".chip"), NEUTRAL);
  for (const sel of [".btn.primary", ".btn.danger", ".chip.on"]) assert.match(rule(panel, sel), / 60%, transparent\)/, sel);
});

test("charter: rows and tiles with a 10 px radius", () => {
  for (const sel of [".row", ".session", ".card, .tile"]) assert.match(rule(panel, sel), /border-radius: 10px/, sel);
});

test("every language has the English keys, and only those", async () => {
  const { default: en } = await import("../src/media-hub-panel/i18n/en.js");
  const langs = ["fr", "de", "es", "it", "nl", "pt", "pl", "sr", "sr-Latn", "ro", "da", "sv", "bg", "ru", "uk", "hu", "sk", "cs", "sl", "lv", "el"];
  for (const lang of langs) {
    const { default: t } = await import(`../src/media-hub-panel/i18n/${lang}.js`);
    assert.deepEqual(Object.keys(t).sort(), Object.keys(en).sort(), lang);
    for (const [k, v] of Object.entries(en)) {
      const holes = (s) => [...String(s).matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
      assert.deepEqual(holes(t[k]), holes(v), `${lang}.${k}`);
      assert.ok(String(t[k]).trim(), `${lang}.${k} is empty`);
    }
  }
});
