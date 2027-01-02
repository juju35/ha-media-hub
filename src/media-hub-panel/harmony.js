// Home's activities of a Logitech Harmony Hub, read live from its remote entity (Home Assistant's Harmony integration):
// the current one is outlined, a tap starts another, "Turn off" beside the title ends it. One line per hub.
import { mhpEsc, mhpFill, mhpIcon } from "./base.js";

// What the hub calls having no activity.
const MHA_OFF = "PowerOff";

// The Harmony remotes of Home Assistant. An entity hidden there stays out of the panel. The registry holds every entity
// and only changes with an entity's settings: read again only then.
let mhaRegistry;
let mhaIds = [];
export const mhaRemotes = (hass) => {
  const registry = hass?.entities;
  if (!registry) return [];
  if (registry !== mhaRegistry) {
    mhaRegistry = registry;
    mhaIds = Object.keys(registry)
      .filter((id) => id.startsWith("remote.") && registry[id].platform === "harmony" && !registry[id].hidden)
      .sort();
  }
  return mhaIds.map((id) => hass.states[id]).filter(Boolean);
};

// Whether a hub changed between two updates of Home Assistant (its state objects are replaced when they do).
export const mhaChanged = (before, after) => before?.length !== after.length || after.some((s, i) => s !== before[i]);

const mhaBusyKey = (id) => `activity:${id}`;

const mhaHub = (panel, hub, title, t) => {
  const id = hub.entity_id;
  const a = hub.attributes;
  // "Turn off" comes and goes beside the title: the row keeps its height, so nothing moves under it.
  const head = (off = "") => `<div class="row-head hub-head"><h2>${mhpEsc(title)}</h2>${off}</div>`;
  if (hub.state === "unavailable") return `<section class="row-block">${head()}<p class="text hub-off">${mhpEsc(t.activity_offline)}</p></section>`;
  const names = Array.isArray(a.activity_list) ? a.activity_list : [];
  if (!names.length) return "";
  const asked = panel._busy.has(mhaBusyKey(id)) ? panel._activity?.[id] : undefined;
  // The activity being started: the one just tapped, then the one the hub says it is starting.
  const starting = asked ?? a.activity_starting;
  const chip = (name, label, icon, on) => {
    const wait = starting === name;
    const pressed = name === MHA_OFF ? "" : ` aria-pressed="${on}"`;
    const face = wait ? mhpIcon("refresh") : icon ? mhpIcon(icon) : "";
    return `<button type="button" class="chip${on ? " on" : ""}${wait ? " spin" : ""}" data-act="activity" data-entity="${mhpEsc(id)}" data-value="${mhpEsc(name)}"${pressed}${wait ? ' aria-busy="true"' : ""}${asked ? " disabled" : ""}>${face}${mhpEsc(label)}</button>`;
  };
  const active = hub.state === "on" || (starting && starting !== MHA_OFF);
  const off = active || starting === MHA_OFF ? chip(MHA_OFF, t.activity_off, "power", false) : "";
  return `<section class="row-block">${head(off)}<div class="chips activities">${names.map((n) => chip(n, n, "", hub.state === "on" && a.current_activity === n)).join("")}</div></section>`;
};

export const mhaActivities = (panel, t) => {
  const hubs = mhaRemotes(panel._hass);
  return hubs
    .map((hub) => mhaHub(panel, hub, hubs.length > 1 ? mhpFill(t.row_activities_of, { name: hub.attributes.friendly_name || hub.entity_id }) : t.row_activities, t))
    .join("");
};

// A tap: the activity already running is left alone (the hub would do nothing).
export const mhaStart = async (panel, id, name) => {
  const hub = panel._hass.states[id];
  const key = mhaBusyKey(id);
  if (!hub || panel._busy.has(key) || (hub.state === "on" && hub.attributes.current_activity === name)) return;
  panel._activity = { ...panel._activity, [id]: name };
  panel._busy.add(key);
  panel._drawActivities();
  try {
    if (name === MHA_OFF) await panel._hass.callService("remote", "turn_off", { entity_id: id });
    else await panel._hass.callService("remote", "turn_on", { entity_id: id, activity: name });
  } catch (err) {
    panel._toastShow(`${panel._t().error}: ${err?.message || err}`);
  } finally {
    panel._busy.delete(key);
    panel._drawActivities();
  }
};
