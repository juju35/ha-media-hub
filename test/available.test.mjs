import assert from "node:assert/strict";
import { test } from "node:test";
import { mhxBrowseBar, mhxBrowseResults, mhxMediaLink, mhxVisible } from "../src/media-hub-panel/extras.js";
import t from "../src/media-hub-panel/i18n/fr.js";

test("available only respects other filters and keeps pagination on an empty page", () => {
  const b = { kind: "tv", genre: "3", filters: {}, filtersOpen: true, available: true, more: true, items: [{ status: "pending" }] };
  const panel = { _browse: b, _poster: (i) => i.status };
  assert.match(mhxBrowseBar(panel, t), /Disponibles uniquement/);
  const html = mhxBrowseResults(panel, t);
  assert.match(html, /browse-more/);
  assert.doesNotMatch(html, /pending/);
  b.items.push({ status: "available" });
  assert.equal(mhxVisible(b.items, b).length, 1);
  assert.equal(mhxVisible(b.items, {}).length, 2);
});

test("playback link respects availability, parental limits and server names", () => {
  const item = { status: "available", media_url: "https://home.example/web" };
  assert.match(mhxMediaLink(item, [{ domain: "embymedia" }], t), /Ouvrir dans Emby/);
  assert.match(mhxMediaLink({ ...item, media_url: "https://app.plex.tv/home" }, [], t), /Ouvrir dans Plex/);
  for (const change of [{ blocked: true }, { status: "partial" }, { media_url: null }, { media_url: "javascript:void(0)" }]) {
    assert.equal(mhxMediaLink({ ...item, ...change }, [], t), "");
  }
});
