// Home's Harmony Hub activities: which remotes are shown, the state they draw and what a tap asks of Home Assistant.
import assert from "node:assert/strict";
import { test } from "node:test";
import { mhaActivities, mhaChanged, mhaRemotes, mhaStart } from "../src/media-hub-panel/harmony.js";
import t from "../src/media-hub-panel/i18n/en.js";

const ID = "remote.living_room";
const remote = (state, attributes, id = ID) => ({
  entity_id: id,
  state,
  attributes: { friendly_name: "Living room", activity_list: ["Cinema", "TV & radio"], current_activity: "PowerOff", activity_starting: null, ...attributes },
});
const setup = (hub, more = {}) => {
  const calls = [];
  const states = { [hub.entity_id]: hub, ...more.states };
  const entities = { [hub.entity_id]: { platform: "harmony" }, ...more.entities };
  const callService = more.callService || (async (...args) => calls.push(args));
  return { calls, toasts: [], _hass: { states, entities, callService }, _busy: new Set(), _drawActivities() {}, _t: () => t, _toastShow(text) { this.toasts.push(text); } };
};
const chips = (html) => [...html.matchAll(/<button[^>]*data-value="([^"]*)"[^>]*>/g)].map((m) => ({ name: m[1], on: m[0].includes('class="chip on'), busy: m[0].includes("aria-busy"), disabled: m[0].includes(" disabled") }));

test("only the visible remotes of the Harmony integration are shown", () => {
  const other = (id) => remote("on", {}, id);
  const panel = setup(remote("off"), {
    states: { "remote.tv": other("remote.tv"), "remote.hidden": other("remote.hidden") },
    entities: { "remote.tv": { platform: "androidtv_remote" }, "remote.hidden": { platform: "harmony", hidden: true }, "remote.gone": { platform: "harmony" }, "select.hub": { platform: "harmony" } },
  });
  assert.deepEqual(mhaRemotes(panel._hass).map((s) => s.entity_id), [ID]);
  assert.deepEqual(mhaRemotes({ states: {} }), []);
  assert.equal(mhaActivities(setup(remote("off"), { entities: { [ID]: { platform: "other" } } }), t), "");
});

test("the hub off, then on an activity, then starting one", () => {
  const off = mhaActivities(setup(remote("off")), t);
  assert.deepEqual(chips(off).map((c) => [c.name, c.on]), [["Cinema", false], ["TV &amp; radio", false]]);
  const on = chips(mhaActivities(setup(remote("on", { current_activity: "Cinema" })), t));
  assert.deepEqual(on.map((c) => [c.name, c.on, c.busy]), [["PowerOff", false, false], ["Cinema", true, false], ["TV &amp; radio", false, false]]);
  const starting = chips(mhaActivities(setup(remote("on", { current_activity: "Cinema", activity_starting: "Cinema" })), t));
  assert.deepEqual(starting.map((c) => [c.name, c.busy]), [["PowerOff", false], ["Cinema", true], ["TV &amp; radio", false]]);
  const stopping = chips(mhaActivities(setup(remote("off", { activity_starting: "PowerOff" })), t));
  assert.deepEqual(stopping[0], { name: "PowerOff", on: false, busy: true, disabled: false });
});

test("a hub that can't be reached says so, several hubs are named", () => {
  assert.match(mhaActivities(setup({ entity_id: ID, state: "unavailable", attributes: {} }), t), /can&#39;t be reached/);
  const two = setup(remote("off"), { states: { "remote.b": remote("off", { friendly_name: "Bed <b>" }, "remote.b") }, entities: { "remote.b": { platform: "harmony" } } });
  const html = mhaActivities(two, t);
  assert.match(html, /Activities · Living room/);
  assert.match(html, /Activities · Bed &lt;b&gt;/);
});

test("a tap starts the activity or turns the hub off", async () => {
  const panel = setup(remote("on", { current_activity: "TV & radio" }));
  const asked = mhaStart(panel, ID, "Cinema");
  const during = chips(mhaActivities(panel, t));
  assert.ok(during.every((c) => c.disabled));
  assert.deepEqual(during.filter((c) => c.busy).map((c) => c.name), ["Cinema"]);
  await mhaStart(panel, ID, "PowerOff"); // ignored: one is on its way
  await asked;
  await mhaStart(panel, ID, "TV & radio"); // ignored: already running
  await mhaStart(panel, ID, "PowerOff");
  assert.deepEqual(panel.calls, [
    ["remote", "turn_on", { entity_id: ID, activity: "Cinema" }],
    ["remote", "turn_off", { entity_id: ID }],
  ]);
  assert.equal(panel._busy.size, 0);
});

test("a refusal of Home Assistant is shown and frees the buttons", async () => {
  const panel = setup(remote("off"), { callService: async () => { throw new Error("Unauthorized"); } });
  await mhaStart(panel, ID, "Cinema");
  assert.deepEqual(panel.toasts, ["Error: Unauthorized"]);
  assert.ok(chips(mhaActivities(panel, t)).every((c) => !c.disabled && !c.busy));
});

test("only a change of a hub asks for a redraw", () => {
  const hub = remote("off");
  assert.equal(mhaChanged(undefined, []), true);
  assert.equal(mhaChanged([hub], [hub]), false);
  assert.equal(mhaChanged([hub], [{ ...hub }]), true);
  assert.equal(mhaChanged([hub], []), true);
});
