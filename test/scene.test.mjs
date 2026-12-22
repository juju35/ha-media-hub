// The tabs' header scenes: drawn from the panel's data, day and night, and the same markup for the same state.
import assert from "node:assert/strict";
import { test } from "node:test";
import { MHP_TABS } from "../src/media-hub-panel/base.js";
import { mediaHubScene } from "../src/media-hub-panel/scene.js";

const quiet = { streams: 0, requests: [], issues: [], releases: [], days: [], weekday: 1, day: 22, downloads: [], used: null, low: false, trouble: false };
const busy = {
  streams: 2, requests: ["warn", "good", "bad"], issues: ["audio", "other"], releases: ["radarr", "sonarr", "unknown"], days: ["", "radarr", "", "unknown"],
  weekday: 1, day: 22, downloads: [{ progress: 86 }, { progress: null }, { progress: 12, paused: true }, { progress: 5 }], used: 0.8, low: true, trouble: true,
};

test("every tab has its scene, whatever the state", () => {
  const seen = new Set();
  for (const tab of MHP_TABS) {
    for (const night of [false, true]) {
      for (const state of [quiet, busy]) {
        const html = mediaHubScene(tab, { ...state, night });
        assert.doesNotMatch(html, /undefined|NaN|null/, tab);
        assert.equal(html, mediaHubScene(tab, { ...state, night }), `${tab}: the same state, the same markup`);
        const ids = [...html.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]);
        assert.equal(new Set(ids).size, ids.length, `${tab}: unique ids`);
        for (const [, id] of html.matchAll(/url\(#([^)]+)\)/g)) assert.ok(ids.includes(id), `${tab}: ${id} is defined`);
        seen.add(html);
      }
    }
  }
  // Settings is the same whatever the state
  assert.equal(seen.size, MHP_TABS.length * 4 - 2);
});

test("the scenes follow the data", () => {
  const draw = (tab, more) => mediaHubScene(tab, { ...quiet, night: false, ...more });
  assert.equal((draw("downloads", { downloads: busy.downloads }).match(/<text/g) || []).length, 2, "a number per known progress, three items at most");
  assert.match(draw("calendar", {}), />22<\/text>/);
  assert.match(draw("calendar", { days: ["sonarr"] }), /#3982e2/);
  assert.match(draw("server", { used: 0.9, low: true }), /#e03131/);
  assert.doesNotMatch(draw("server", { used: 0.5 }), /#e03131/);
});
