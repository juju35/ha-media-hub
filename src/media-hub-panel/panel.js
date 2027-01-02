// ── Panel ──
import {
  MEDIA_HUB_PANEL_VERSION,
  MHP_ACCENT,
  MHP_APPS,
  MHP_FILTERS,
  MHP_ROWS,
  MHP_TABS,
  MHP_TONES,
  MHP_USER_TABS,
  mhpBrand,
  mhpBytes,
  mhpEp,
  mhpEsc,
  mhpFill,
  mhpFolderLabel,
  mhpHue,
  mhpIcon,
  mhpImage,
} from "./base.js";
import { mhpCalendar, mhpCalendarClick, mhpDate, mhpDayDiff, mhpFmt, mhpPatchCalendar } from "./calendar.js";
import { MHP_AGES, mhxBrowseBar, mhxBrowseResults, mhxCast, mhxMakers, mhxPeople, mhxMediaLink, mhxVisible, mhxEditor, mhxIssues, mhxPerson, mhxQuota, mhxReport, mhxTrending } from "./extras.js";
import { mediaHubPanelFold } from "./fold.js";
import { mhaActivities, mhaChanged, mhaRemotes, mhaStart } from "./harmony.js";
import { mhlName, mhlSame, mhlTarget, mhlUrl } from "./links.js";
import { MEDIA_HUB_PHONE_CSS, mediaHubPhoneWatch } from "./phone.js";
import { MH_PANEL_I18N } from "./i18n/mh-panel-i18n.js";
import { MHS_CSS, mediaHubScene } from "./scene.js";
import { MHP_STYLES } from "./styles.js";

// Contrast (ha-* charter: soft-shadowed cards): the cards stand out from the page and their rows from the cards, in a
// light theme (deeper soft shadow, rows tinted from the text colour) as in a dark one (cards raised a step with a thin
// edge). An adopted stylesheet, so it survives every render and comes after the panel's own styles.
const MHP_CONTRAST_CSS = `:host { --ha-card-box-shadow:0 1px 3px rgba(31,35,40,.10), 0 12px 30px rgba(174,62,201,.14); --secondary-background-color:color-mix(in srgb, var(--primary-text-color, #1f2328) 7%, var(--card-background-color, #fff)); }
:host(.contrast-dark) { --card-background-color:color-mix(in srgb, #fff 12%, var(--primary-background-color, #111)); --ha-card-background:var(--card-background-color); --secondary-background-color:color-mix(in srgb, #fff 19%, var(--primary-background-color, #111)); --ha-card-box-shadow:inset 0 0 0 1px rgba(255,255,255,.08), 0 10px 26px rgba(0,0,0,.45); }`;

function mhpContrast(el, hass) {
  el.classList?.toggle("contrast-dark", Boolean(hass?.themes?.darkMode));
  const root = el.shadowRoot;
  if (el._contrastSheet || !root) return;
  try {
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(MHP_CONTRAST_CSS);
    root.adoptedStyleSheets = [...root.adoptedStyleSheets, sheet];
    el._contrastSheet = sheet;
  } catch (_err) {
    // No constructable stylesheet (tests): the panel keeps its own styles
  }
}

// Carousels reloaded this often (Seerr's lists are kept 30 minutes by the integration).
const MHP_HOME_MS = 30 * 60 * 1000;
// A selector finding a control again once its part is rewritten: its first data-* attributes (data-season="2",
// data-pick="profile_id", data-act + data-id…).
const mhpCssEscape = (v) => (globalThis.CSS?.escape ? CSS.escape(v) : String(v).replace(/[^a-zA-Z0-9_-]/g, (c) => `\\${c}`));
const mhpFocusKey = (el) => {
  const attrs = [...el.attributes].filter((a) => a.name.startsWith("data-")).slice(0, 3);
  return attrs.length ? `${el.localName}${attrs.map((a) => `[${a.name}="${mhpCssEscape(a.value)}"]`).join("")}` : null;
};
// Items grouped by their day, in order (the undated ones under "later").
const mhpByDay = (items) => {
  const groups = new Map();
  for (const i of items) {
    const key = i.date ? mhpDate(i.date).toDateString() : "later";
    if (!groups.has(key)) groups.set(key, { date: i.date, items: [] });
    groups.get(key).items.push(i);
  }
  return [...groups.values()];
};
// The download history's first rows; the rest behind "Show more".
const MHP_HISTORY_FIRST = 10;
// The pages read after the ones shown, to find an available title for "Surprise me".
const MHP_SURPRISE_PAGES = 4;
// A size: one decimal under 100, none above.
const mhpSize = (v, unit) => {
  if (v == null || !Number.isFinite(Number(v))) return "";
  return `${Number(v) < 100 ? Number(v).toFixed(1) : Math.round(Number(v))} ${unit || ""}`.trim();
};
const mhpRating = (value, lang) => {
  const v = Number(value);
  if (!Number.isFinite(v) || v <= 0) return "";
  try {
    return v.toLocaleString(lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  } catch (_err) {
    return v.toFixed(1);
  }
};
const MHP_DISK_GB = { B: 1e-9, KB: 1e-6, MB: 1e-3, GB: 1, TB: 1e3, PB: 1e6, KIB: 1.024e-6, MIB: 1.048576e-3, GIB: 1.073741824, TIB: 1099.511627776, PIB: 1125899.906842624 };
const mhpUniqueDisks = (disks) => {
  const withTotal = [];
  const withoutTotal = [];
  const out = [];
  for (const x of disks || []) {
    const free = Number(x.free || 0);
    const factor = MHP_DISK_GB[String(x.unit || "GB").trim().toUpperCase()];
    if (!Number.isFinite(free) || factor == null) {
      out.push(x);
      continue;
    }
    const freeKey = Math.round(free * factor * 10);
    const total = x.total != null && Number.isFinite(Number(x.total)) && Number(x.total) > 0 ? Number(x.total) : 0;
    if (total > 0) withTotal.push({ x, freeKey, totalKey: Math.round(total * factor * 10) });
    else withoutTotal.push({ x, freeKey });
  }
  const seen = new Set();
  const seenFree = new Set();
  for (const item of withTotal) {
    const key = `${item.freeKey}|${item.totalKey}`;
    if (seen.has(key)) continue;
    seen.add(key);
    seenFree.add(item.freeKey);
    out.push(item.x);
  }
  for (const item of withoutTotal) {
    if (seenFree.has(item.freeKey)) continue;
    seenFree.add(item.freeKey);
    out.push(item.x);
  }
  return out;
};
const mhpTotalFree = (disks) => {
  const unique = mhpUniqueDisks(disks);
  if (!unique.length) return "—";
  const units = new Set(unique.map((x) => String(x.unit || "").trim().toUpperCase()));
  if (units.size === 1) return mhpSize(unique.reduce((sum, x) => sum + Number(x.free || 0), 0), unique[0].unit);
  let gb = 0;
  for (const x of unique) {
    const factor = MHP_DISK_GB[String(x.unit || "GB").trim().toUpperCase()];
    if (factor == null) return mhpSize(unique.reduce((sum, d) => sum + Number(d.free || 0), 0), unique[0].unit);
    gb += Number(x.free || 0) * factor;
  }
  return gb >= 1000 ? mhpSize(gb / 1000, "TB") : mhpSize(gb, "GB");
};
// The share of the disks in use (0 to 1), or null when no disk tells its size.
const mhpUsed = (disks) => {
  const sum = { free: 0, total: 0 };
  for (const x of mhpUniqueDisks(disks)) {
    const factor = MHP_DISK_GB[String(x.unit || "GB").trim().toUpperCase()];
    if (!x.total || factor == null) continue;
    sum.free += Number(x.free || 0) * factor;
    sum.total += Number(x.total) * factor;
  }
  return sum.total ? Math.min(1, Math.max(0, 1 - sum.free / sum.total)) : null;
};
// Only same-origin relative paths or http(s) URLs for media player artwork.
const mhpSafeUrl = (u) => (typeof u === "string" && (/^\/(?!\/)/.test(u) || /^https?:\/\//i.test(u)) ? u : "");

export class MediaHubPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._data = null;
    this._rows = null;
    this._query = "";
    this._results = null;
    this._detail = null;
    this._draft = {};
    this._filter = "all";
    this._busy = new Set();
    this._done = {};
    this._confirm = null;
    this._users = null;
    this._me = null;
    this._edit = null;
    this._confirmDel = null;
    this._issueFilter = "open";
    // Home's browse bar: films or series, a genre and/or a platform, the pages read so far.
    this._browse = { kind: "movie", ranking: "popular", genre: "", provider: "", decade: "", min_rating: "", page: 1, items: null, more: false, filters: {} };
    this._tab = new URLSearchParams(location.search).get("tab") || "home";
    // The pages opened in the drawer since the panel's own entry in the browser's history.
    this._depth = Number(history.state?.mhDepth) || 0;
    this._parts = new Map();
    this.shadowRoot.addEventListener("click", (ev) => this._click(ev));
    this.shadowRoot.addEventListener("input", (ev) => this._input(ev));
    this.shadowRoot.addEventListener("change", (ev) => this._change(ev));
    this.shadowRoot.addEventListener("keydown", (ev) => this._key(ev));
    // A list being picked from: an update redrawing it would close it (see _set).
    for (const type of ["pointerdown", "keydown"]) this.shadowRoot.addEventListener(type, (ev) => (this._picking = ev.target?.localName === "select" && ev.key !== "Escape" ? ev.target : null));
    this.shadowRoot.addEventListener("focusout", () => (this._picking = null));
    // A poster that fails to load leaves its coloured place (error events do not bubble: caught on the way down).
    this.shadowRoot.addEventListener("error", (ev) => ev.target?.localName === "img" && ev.target.remove(), true);
  }

  set hass(hass) {
    mhpContrast(this, hass);
    const first = !this._hass;
    this._hass = hass;
    // The pending requests sensor carries the hub's stamp: a new one (something changed on the server) reloads.
    const id = this._sensor && hass.states[this._sensor]?.attributes?.media_hub ? this._sensor : Object.keys(hass.states).find((k) => k.startsWith("sensor.") && hass.states[k]?.attributes?.media_hub);
    this._sensor = id || "";
    const stamp = id ? hass.states[id].attributes.stamp : "";
    const dark = !!hass.themes?.darkMode;
    const lang = this._lang();
    const remotes = mhaRemotes(hass);
    const activity = mhaChanged(this._remotes, remotes);
    this._remotes = remotes;
    if (first || stamp !== this._stamp) {
      this._stamp = stamp;
      this._darkLook = dark;
      this._langLook = lang;
      this._load();
    } else if (lang !== this._langLook) {
      this._langLook = lang;
      this._darkLook = dark;
      this._rows = null;
      this._browse.filters = {};
      this._render();
      this._loadHome();
      if (this._tab === "home" && this._data?.seerr?.configured) this._loadFilters();
    } else if (dark !== this._darkLook) {
      this._darkLook = dark;
      this._render();
    } else if (activity) this._drawActivities();
  }

  /** Drawn in English until its language file is in (scripts/i18n-split.mjs), then again in that language. */
  languageLoaded() {
    if (this._hass) this._render();
  }

  set narrow(value) {
    if (value === this._narrow) return;
    this._narrow = value;
    this._render();
  }

  connectedCallback() {
    const wrapper = this.parentElement;
    if (wrapper?.localName === "ha-panel-custom") wrapper.style.backgroundColor = "transparent";
    if (!this._fold && this.shadowRoot?.querySelector?.(".top")) this._attachFold();
    clearInterval(this._timer);
    this._timer = setInterval(() => {
      if (!document.hidden) this._load();
    }, 30000);
    this._onVis = this._onVis || (() => !document.hidden && this._load());
    document.addEventListener("visibilitychange", this._onVis);
    this._path = location.pathname;
    this._closing = false;
    // Back in the page: what was being read when it left was dropped.
    if (this._left) this._load();
    this._left = false;
    this._onPop = this._onPop || (() => this._followUrl());
    if (this._linked) this._followUrl();
    this._onEsc =
      this._onEsc ||
      ((ev) => {
        if (ev.key === "Escape" && this._detail) this._back();
      });
    this._onSlash =
      this._onSlash ||
      ((ev) => {
        if (ev.key !== "/" || ev.metaKey || ev.ctrlKey || ev.altKey || this._detail || !this._data?.seerr?.configured) return;
        const target = ev.composedPath()[0];
        if (target && (/^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || target.isContentEditable)) return;
        ev.preventDefault();
        this._setTab("home");
        this.shadowRoot.querySelector("#q")?.focus();
      });
    window.addEventListener("popstate", this._onPop);
    // Home Assistant's own navigation (a notification's or a card's link) while the panel is open.
    window.addEventListener("location-changed", this._onPop);
    window.addEventListener("keydown", this._onEsc);
    window.addEventListener("keydown", this._onSlash);
  }

  disconnectedCallback() {
    this._left = true;
    this._fold?.detach();
    this._fold = null;
    this._tabRO?.disconnect();
    this._tabRO = null;
    clearInterval(this._timer);
    clearTimeout(this._toastTimer);
    clearTimeout(this._searchTimer);
    document.removeEventListener("visibilitychange", this._onVis);
    window.removeEventListener("popstate", this._onPop);
    window.removeEventListener("location-changed", this._onPop);
    window.removeEventListener("keydown", this._onEsc);
    window.removeEventListener("keydown", this._onSlash);
  }

  _lang() {
    return String(this._hass?.locale?.language || this._hass?.language || "en");
  }

  _t() {
    const raw = this._lang();
    const lang = MH_PANEL_I18N[raw] ? raw : MH_PANEL_I18N[raw.split("-")[0]] ? raw.split("-")[0] : "en";
    return Object.assign({}, MH_PANEL_I18N.en, MH_PANEL_I18N[lang]);
  }

  _admin() {
    return Boolean(this._hass?.user?.is_admin);
  }

  _tabs() {
    if (this._admin()) return MHP_TABS;
    // An age limit: no Calendar nor Downloads, whose titles (from the *arr apps) can't be rated.
    return this._data?.age_limit != null ? MHP_USER_TABS.filter((tab) => tab !== "calendar" && tab !== "downloads") : MHP_USER_TABS;
  }

  _dark() {
    return !!this._hass?.themes?.darkMode;
  }

  async _load() {
    if (!this._hass) return;
    const seq = (this._loadSeq = (this._loadSeq || 0) + 1);
    try {
      const data = await this._hass.callWS({ type: "media_hub/state" });
      if (this._loadSeq !== seq || this.isConnected === false) return;
      this._data = data;
      this._done = {};
      this._error = "";
    } catch (err) {
      if (this._loadSeq !== seq || this.isConnected === false) return;
      this._error = err?.message || String(err);
    }
    this._render(true);
    if (this._data && !this._linked) {
      this._linked = true;
      this._followUrl();
    }
    if (this._data?.seerr?.configured && (!this._rows || Date.now() - (this._homeAt || 0) > MHP_HOME_MS)) this._loadHome();
    if (this._tab === "settings" && !this._users && this._admin()) this._loadUsers();
    if (this._tab === "requests") this._loadMe();
    if (this._tab === "home" && this._data?.seerr?.configured && !this._browse.filters[this._browse.kind]) this._loadFilters();
  }

  async _loadMe() {
    const seq = (this._meSeq = (this._meSeq || 0) + 1);
    try {
      const me = await this._hass.callWS({ type: "media_hub/me" });
      if (this._meSeq !== seq || this.isConnected === false) return;
      this._me = me;
    } catch (_err) {
      if (this._meSeq !== seq || this.isConnected === false) return;
      this._me = null;
    }
    this._render();
  }

  async _loadFilters() {
    const b = this._browse;
    const kind = b.kind;
    this._filterSeq = this._filterSeq || {};
    const seq = (this._filterSeq[kind] = (this._filterSeq[kind] || 0) + 1);
    b.filters[kind] = b.filters[kind] || {};
    try {
      const res = await this._hass.callWS({ type: "media_hub/filters", media_type: kind, language: this._lang() });
      if (this._filterSeq[kind] !== seq || this.isConnected === false) return;
      b.filters[kind] = res;
    } catch (_err) {
      if (this._filterSeq[kind] !== seq || this.isConnected === false) return;
      b.filters[kind] = { genres: [], providers: [] };
    }
    this._render();
  }

  _browseActive() {
    const b = this._browse;
    return Boolean(b.selected || b.genre || b.provider || b.decade || b.min_rating);
  }

  // The titles of a genre on Home, from a title's page: the drawer, the search and the other filters go.
  _browseGenre(kind, id) {
    this._opener = null;
    this._closeDetail();
    clearTimeout(this._searchTimer);
    this._query = "";
    this._results = null;
    const q = this.shadowRoot.querySelector("#q");
    if (q) q.value = "";
    const b = this._browse;
    Object.assign(b, { kind, selected: true, ranking: "popular", genre: String(id), provider: "", decade: "", min_rating: "", available: false, filtersOpen: false });
    this._setTab("home");
    this._loadBrowse();
    // Once the drawer's entries have left the history: the browser puts the page back where it was when they do.
    if (this._closing) this._toTop = true;
    else this._scrollTop();
  }

  _scrollTop() {
    this._toTop = false;
    this.shadowRoot.querySelector(".page")?.scrollIntoView({ block: "start" });
  }

  _browseMsg(page) {
    const b = this._browse;
    const msg = { type: "media_hub/browse", media_type: b.kind, ranking: b.ranking, page, language: this._lang() };
    if (!mhxTrending(b.ranking)) {
      if (b.genre) msg.genre = Number(b.genre);
      if (b.provider) msg.provider = Number(b.provider);
      if (b.decade && b.ranking !== "recent" && b.ranking !== "upcoming") msg.decade = Number(b.decade);
      if (b.min_rating && b.ranking !== "upcoming") msg.min_rating = Number(b.min_rating);
    }
    return msg;
  }

  async _loadBrowse(more = false) {
    const b = this._browse;
    if (!this._browseActive()) {
      b.asked = null;
      b.items = null;
      this._render();
      return;
    }
    b.page = more ? b.page + 1 : 1;
    if (!more) b.items = null;
    b.loading = true;
    this._render();
    const msg = this._browseMsg(b.page);
    const ask = Symbol();
    b.asked = ask;
    try {
      const r = await this._hass.callWS(msg);
      if (b.asked !== ask || this.isConnected === false) return;
      const found = r.results || [];
      b.items = more ? [...(b.items || []), ...found] : found;
      b.more = Boolean(r.more);
    } catch (_err) {
      if (b.asked !== ask || this.isConnected === false) return;
      b.items = b.items || [];
      b.more = false;
    }
    b.loading = false;
    this._render();
  }

  // An available title at random: from the results of the browse (a few more pages read when none of them is on the
  // server), else from Home's carousels.
  async _surprise() {
    const b = this._browse;
    const ready = (items) => (items || []).filter((i) => i.status === "available" && i.id);
    let found = [];
    if (this._browseActive()) {
      found = ready(b.items);
      this._surprising = true;
      this._render();
      const asked = b.asked;
      let more = b.more;
      try {
        for (let page = b.page + 1; !found.length && more && page <= b.page + MHP_SURPRISE_PAGES; page += 1) {
          const r = await this._hass.callWS(this._browseMsg(page));
          if (b.asked !== asked || this.isConnected === false) return;
          found = ready(r?.results);
          more = Boolean(r?.more);
        }
      } catch (_err) {
        // Seerr did not answer: nothing more to pick from.
      } finally {
        this._surprising = false;
        if (this.isConnected !== false) this._render();
      }
    } else {
      const all = Object.values(this._rows || {}).flatMap(ready);
      found = [...new Map(all.map((i) => [`${i.type}:${i.id}`, i])).values()];
    }
    if (!found.length) {
      this._toastShow(this._t().surprise_none);
      return;
    }
    const pick = found[Math.floor(Math.random() * found.length)];
    this._open(pick.type, pick.id);
  }

  async _loadHome() {
    if (!this._hass || !this._data?.seerr?.configured) return;
    const seq = (this._homeSeq = (this._homeSeq || 0) + 1);
    try {
      const rows = await this._hass.callWS({ type: "media_hub/home", language: this._lang() });
      if (this._homeSeq !== seq || this.isConnected === false) return;
      this._rows = rows;
      this._homeAt = Date.now();
    } catch (_err) {
      if (this._homeSeq !== seq || this.isConnected === false) return;
      this._rows = this._rows || {};
    }
    this._render();
  }

  async _loadUsers() {
    try {
      const users = await this._hass.callWS({ type: "media_hub/users" });
      if (this.isConnected === false) return;
      this._users = users;
    } catch (err) {
      if (this.isConnected === false) return;
      this._users = { ha: [], seerr: [], error: err?.message || String(err) };
    }
    this._render();
  }

  _setTab(tab, push = true) {
    if (!this._tabs().includes(tab)) return;
    this._tab = tab;
    this._draft = {};
    this._confirm = null;
    this._historyAll = false;
    this._historyFailed = false;
    if (push) {
      const url = new URL(location.href);
      url.searchParams.set("tab", tab);
      history.replaceState(history.state, "", url);
    }
    this._render();
    if (tab === "settings" && !this._users) this._loadUsers();
    if (tab === "requests") this._loadMe();
    if (tab === "home" && this._data?.seerr?.configured && !this._browse.filters[this._browse.kind]) this._loadFilters();
  }

  _toastShow(text) {
    this._toast = text;
    this._render();
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      this._toast = "";
      this._render();
    }, 2500);
  }

  async _ws(message, key, done, mark = false) {
    if (key) this._busy.add(key);
    this._render();
    try {
      const result = await this._hass.callWS(message);
      if (key && mark) this._done[key] = done;
      if (done) this._toastShow(done);
      return result;
    } catch (err) {
      this._toastShow(`${this._t().error}: ${err?.message || err}`);
      return null;
    } finally {
      if (key) this._busy.delete(key);
      this._render();
    }
  }

  // The drawer on another page (null: closed), at the place it was left: a page gone back to is not read from its top.
  _show(det) {
    const box = this.shadowRoot.querySelector(".drawer");
    if (this._detail && box) {
      this._detail.place = { top: box.scrollTop, strips: new Map([...box.querySelectorAll(".strip[data-row]")].map((r) => [r.dataset.row, r.scrollLeft])) };
    }
    this._detail = det;
    this._render();
    const now = det && this.shadowRoot.querySelector(".drawer");
    if (!now) return;
    now.scrollTop = det.place?.top || 0;
    for (const r of now.querySelectorAll(".strip[data-row]")) r.scrollLeft = det.place?.strips.get(r.dataset.row) || 0;
  }

  _dropDetail() {
    this._show(null);
    this._opener?.focus?.({ preventScroll: true });
    this._opener = null;
  }

  _closeDetail() {
    if (!this._detail) return;
    this._dropDetail();
    if (this._depth > 0) {
      // Back to the panel's own entry: the pages opened since leave the history (see _followUrl).
      this._closing = true;
      history.go(-this._depth);
    } else history.replaceState(history.state, "", mhlUrl(location.href, null, this._tab));
  }

  // The page the open one was reached from, else the drawer closes.
  _back() {
    const back = this._detail?.back;
    if (!back) {
      this._closeDetail();
      return;
    }
    this._show(back);
    if (this._depth > 0) {
      // Counted at once: a close asked before the browser has gone back must not go one entry too far.
      this._depth -= 1;
      history.back();
    } else history.replaceState(history.state, "", mhlUrl(location.href, back, this._tab));
  }

  // Each page opened gets its own address and history entry: the browser's (or the phone's) Back closes it.
  _pushDetail() {
    this._depth += 1;
    history.pushState({ mhDepth: this._depth }, "", mhlUrl(location.href, this._detail, this._tab));
  }

  // The panel follows its address: a link opened, Back, Forward.
  _followUrl() {
    if (location.pathname !== this._path) return;
    const depth = this._depth;
    this._depth = Number(history.state?.mhDepth) || 0;
    if (this._closing) {
      this._closing = false;
      history.replaceState(history.state, "", mhlUrl(location.href, null, this._tab));
      if (this._detail) this._pushDetail(); // another page opened meanwhile
      if (this._toTop) requestAnimationFrame(() => this._scrollTop());
      return;
    }
    const tab = new URLSearchParams(location.search).get("tab");
    if (this._tabs().includes(tab) && tab !== this._tab) this._setTab(tab, false);
    const target = this._data?.seerr?.configured ? mhlTarget(location.search) : null;
    if (!target) {
      if (this._detail) this._dropDetail();
      return;
    }
    for (let det = this._detail; det; det = det.back) {
      if (!mhlSame(det, target)) continue;
      if (det !== this._detail) this._show(det);
      return;
    }
    const inside = Boolean(this._detail) && this._depth > depth;
    if (target.personId) this._openPerson(target.personId, inside, false);
    else this._open(target.type, target.id, inside, false);
  }

  // `inside`: opened from the drawer (a similar title, a person's title): Back returns to the page it came from.
  // `push`: a new address (false: the address already points to it).
  async _open(type, id, inside = false, push = true) {
    if (!type || !id) return;
    if (!inside) this._opener = this.shadowRoot.activeElement;
    this._show({ type, id: Number(id), data: null, seasons: null, options: null, pick: {}, back: inside ? this._detail : null });
    const d = this._detail;
    if (push) this._pushDetail();
    try {
      d.data = await this._hass.callWS({ type: "media_hub/details", media_type: type, tmdb_id: Number(id), language: this._lang() });
      if (d.data?.players?.length === 1 && !d.player) d.player = d.data.players[0].entity_id;
    } catch (err) {
      d.error = err?.message || String(err);
    }
    if (this.isConnected === false) return;
    if (this._detail === d) this._render();
    this.shadowRoot.querySelector(".drawer .x")?.focus({ preventScroll: true });
    if (!d.data) return;
    const lang = this._lang();
    const [rel, col] = await Promise.all([
      this._hass.callWS({ type: "media_hub/related", media_type: type, tmdb_id: Number(id), language: lang }).catch(() => ({ results: [] })),
      d.data.collection?.id && !d.data.blocked
        ? this._hass.callWS({ type: "media_hub/collection", collection_id: Number(d.data.collection.id), language: lang }).catch(() => null)
        : Promise.resolve(null),
    ]);
    if (this.isConnected === false) return;
    d.related = (rel?.results || []).filter((i) => !(i.type === type && Number(i.id) === Number(id)));
    d.collection = col?.parts?.length > 1 ? col : null;
    if (this._detail === d) this._render();
  }

  // A person's page in the drawer; Back returns to the title it was opened from.
  async _openPerson(id, inside = true, push = true) {
    if (!inside) this._opener = this.shadowRoot.activeElement;
    const det = { personId: Number(id), person: null, back: inside ? this._detail : null };
    this._show(det);
    if (push) this._pushDetail();
    try {
      det.person = await this._hass.callWS({ type: "media_hub/person", person_id: Number(id), language: this._lang() });
    } catch (err) {
      det.error = err?.message || String(err);
    }
    if (this.isConnected === false) return;
    if (this._detail === det) {
      this._render();
      this.shadowRoot.querySelector(".drawer .x")?.focus({ preventScroll: true });
    }
  }

  async _sendReport() {
    const d = this._detail;
    const r = d?.report;
    if (!r || r.sending || this._busy.has(`report:${d.id}`)) return;
    const t = this._t();
    if (!String(r.message || "").trim()) {
      r.error = t.report_empty;
      this._render();
      return;
    }
    const msg = { type: "media_hub/report", media_type: d.type, tmdb_id: d.id, kind: r.kind, message: r.message.trim() };
    if (d.type === "tv") {
      if (r.season) msg.season = Number(r.season);
      if (r.episode) msg.episode = Number(r.episode);
    }
    r.sending = true;
    try {
      const ok = await this._ws(msg, `report:${d.id}`, t.report_sent);
      if (ok && this._detail === d) {
        d.report = { sent: true };
        this._render();
      }
    } finally {
      r.sending = false;
      if (this._detail === d && d.report === r && this.isConnected !== false) this._render();
    }
  }

  async _openEditor(el) {
    const id = Number(el.dataset.id);
    const req = (this._data?.requests || []).find((r) => r.id === id);
    if (!req) return;
    const ed = { id, type: req.type, tmdb_id: req.tmdb_id, seasons: [...(req.seasons || [])], details: null, options: null,
      pick: { server_id: req.server_id ?? undefined, profile_id: req.profile_id ?? undefined, root_folder: req.root_folder ?? undefined } };
    this._edit = ed;
    this._render();
    try {
      [ed.details, ed.options] = await Promise.all([
        this._hass.callWS({ type: "media_hub/details", media_type: req.type, tmdb_id: req.tmdb_id, language: this._lang() }),
        this._hass.callWS({ type: "media_hub/request_options", media_type: req.type }),
      ]);
    } catch (_err) {
      ed.details = ed.details || { seasons: [] };
      ed.options = ed.options || { servers: [] };
    }
    if (this.isConnected !== false && this._edit === ed) this._render();
  }

  async _requestOptions() {
    const d = this._detail;
    if (!d || d.options) return;
    d.options = { loading: true };
    this._render();
    try {
      d.options = await this._hass.callWS({ type: "media_hub/request_options", media_type: d.type });
    } catch (_err) {
      d.options = { servers: [] };
    }
    if (this.isConnected !== false && this._detail === d) this._render();
  }

  async _sendRequest() {
    const d = this._detail;
    if (!d?.data) return;
    const t = this._t();
    const msg = { type: "media_hub/request", media_type: d.type, tmdb_id: d.id };
    if (d.type === "tv" && d.seasons?.length) msg.seasons = d.seasons;
    for (const [k, v] of Object.entries(d.pick || {})) if (v !== "" && v != null) msg[k] = v;
    const ok = await this._ws(msg, `req:${d.type}:${d.id}`, t.requested_ok, true);
    if (ok && this._detail === d) {
      d.data = { ...d.data, status: ok.status || "pending" };
      this._render();
    }
  }

  _search(query) {
    this._query = query;
    clearTimeout(this._searchTimer);
    const seq = (this._searchSeq = (this._searchSeq || 0) + 1);
    if (!query.trim()) {
      this._results = null;
      this._render();
      return;
    }
    this._results = { loading: true, query };
    this._render();
    this._searchTimer = setTimeout(async () => {
      try {
        const r = await this._hass.callWS({ type: "media_hub/search", query: query.trim(), language: this._lang() });
        if (this._searchSeq !== seq || this.isConnected === false) return;
        if (this._query === query) this._results = { query, items: r.results || [], people: r.people || [] };
      } catch (err) {
        if (this._searchSeq !== seq || this.isConnected === false) return;
        if (this._query === query) this._results = { query, items: [], error: err?.message || String(err) };
      }
      this._render();
    }, 400);
  }

  _key(ev) {
    if ((ev.key === "Enter" || ev.key === " ") && ev.target?.matches?.('[data-act="bio-toggle"]')) {
      ev.preventDefault();
      if (this._detail) {
        this._detail.bioOpen = !this._detail.bioOpen;
        this._render();
      }
      return;
    }
    if ((ev.key === "Enter" || ev.key === " ") && ev.target?.matches?.('[data-act="open"][role="button"]')) {
      ev.preventDefault();
      this._open(ev.target.dataset.type, ev.target.dataset.id, !!ev.target.closest(".drawer"));
      return;
    }
    if (!ev.target?.classList?.contains("tab")) return;
    const tabs = this._tabs();
    const i = tabs.indexOf(this._tab);
    const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[ev.key];
    if (next === undefined) return;
    ev.preventDefault();
    this._setTab(tabs[(next + tabs.length) % tabs.length]);
    this.shadowRoot.querySelector(".tab.on")?.focus();
  }

  _input(ev) {
    if (ev.target?.id === "q") this._search(ev.target.value);
    // The report's fields are kept as typed, without redrawing (the field keeps its focus).
    else if (ev.target?.dataset?.report && this._detail?.report) this._detail.report[ev.target.dataset.report] = ev.target.value;
    else if (ev.target?.dataset?.opt === "upcoming_days") {
      this._draft.upcoming_days = Math.max(1, Math.min(90, Number(ev.target.value) || 1));
      this._syncSave();
    } else if (ev.target?.dataset?.opt === "disk_alert_gb") {
      this._draft.disk_alert_gb = Math.max(0, Number(ev.target.value) || 0);
      this._syncSave();
    }
  }

  _change(ev) {
    const el = ev.target;
    const d = this._detail;
    this._picking = null;
    if (el.dataset?.playerTarget && d) {
      d.player = el.value;
      this._render();
    } else if (el.dataset?.season && d) {
      const n = Number(el.dataset.season);
      const set = new Set(d.seasons || []);
      if (el.checked) set.add(n);
      else set.delete(n);
      d.seasons = [...set].sort((a, b) => a - b);
      this._render();
    } else if (el.dataset?.pick && d) {
      const key = el.dataset.pick;
      d.pick[key] = el.type === "checkbox" ? el.checked : key === "root_folder" ? el.value : el.value === "" ? "" : Number(el.value);
      if (key === "server_id") d.pick = { server_id: d.pick.server_id, is_4k: d.pick.is_4k };
      this._render();
    } else if (el.dataset?.browse) {
      this._browse[el.dataset.browse] = el.value;
      if (el.dataset.browse === "ranking") this._browse.selected = true;
      this._loadBrowse();
    } else if (el.dataset?.editSeason && this._edit) {
      const n = Number(el.dataset.editSeason);
      const set = new Set(this._edit.seasons || []);
      if (el.checked) set.add(n);
      else set.delete(n);
      this._edit.seasons = [...set].sort((a, b) => a - b);
      this._render();
    } else if (el.dataset?.edit && this._edit) {
      const key = el.dataset.edit;
      this._edit.pick[key] = el.value === "" ? undefined : key === "root_folder" ? el.value : Number(el.value);
      if (key === "server_id") this._edit.pick = { server_id: this._edit.pick.server_id };
      this._render();
    } else if (el.dataset?.opt) {
      const key = el.dataset.opt;
      if (key === "age_limits") {
        const limits = { ...(this._draft.age_limits ?? this._data?.options?.age_limits ?? {}) };
        if (el.value === "") delete limits[el.dataset.user];
        else limits[el.dataset.user] = Number(el.value);
        this._draft.age_limits = limits;
      } else if (key === "disk_alert_gb") this._draft.disk_alert_gb = Math.max(0, Number(el.value) || 0);
      else if (key === "users") {
        const users = { ...(this._draft.users ?? this._data?.options?.users ?? {}) };
        if (el.value === "") delete users[el.dataset.user];
        else users[el.dataset.user] = Number(el.value);
        this._draft.users = users;
      } else this._draft[key] = key === "upcoming_days" ? Math.max(1, Math.min(90, Number(el.value) || 1)) : el.value;
      this._syncSave();
    }
  }

  _syncSave() {
    const dirty = Object.keys(this._draft).length > 0;
    for (const btn of this.shadowRoot.querySelectorAll('[data-act="save"]')) btn.disabled = !dirty;
  }

  _click(ev) {
    const el = ev.composedPath().find((n) => n?.dataset?.act);
    if (el?.dataset.act === "calendar") {
      mhpCalendarClick(this, el.dataset.value);
      this._render();
      if (this._cal.view === "week" && /^\d+$/.test(el.dataset.value)) {
        this.shadowRoot.querySelector('.cal-days [data-selected="true"]')?.scrollIntoView({ block: "nearest" });
      }
      return;
    }
    if (el && this._extraClick(el)) return;
    if (!el) {
      if (ev.target?.classList?.contains("scrim")) this._closeDetail();
      return;
    }
    const t = this._t();
    const act = el.dataset.act;
    if (act === "tab") this._setTab(el.dataset.tab);
    else if (act === "go-tab") {
      if (el.dataset.filter) this._filter = el.dataset.filter;
      this._setTab(el.dataset.tab);
    } else if (act === "history-failed") {
      this._historyFailed = !this._historyFailed;
      this._historyAll = false;
      this._render();
    } else if (act === "find") {
      this._setTab("home");
      this.shadowRoot.querySelector("#q")?.focus();
    } else if (act === "refresh") this._ws({ type: "media_hub/refresh" }, "refresh").then((r) => r && (this._data = r) && this._render());
    else if (act === "clear") {
      this._search("");
      const q = this.shadowRoot.querySelector("#q");
      if (q) {
        q.value = "";
        q.focus();
      }
    } else if (act === "open") this._open(el.dataset.type, el.dataset.id, !!el.closest(".drawer"));
    else if (act === "close") this._closeDetail();
    else if (act === "bio-toggle" && this._detail) {
      this._detail.bioOpen = !this._detail.bioOpen;
      this._render();
    } else if (act === "scroll") {
      const row = this.shadowRoot.querySelector(`.strip[data-row="${el.dataset.row}"]`);
      const behavior = globalThis.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ? "auto" : "smooth";
      row?.scrollBy({ left: (el.dataset.dir === "next" ? 1 : -1) * row.clientWidth * 0.8, behavior });
    } else if (act === "advanced") this._requestOptions();
    else if (act === "request") this._sendRequest();
    else if (act === "filter") {
      this._filter = el.dataset.filter;
      this._render();
    } else if (act === "approve") this._ws({ type: "media_hub/moderate", request_id: Number(el.dataset.id), approve: true }, `mod:${el.dataset.id}`, t.approved_ok, true);
    else if (act === "decline") {
      this._confirm = Number(el.dataset.id);
      this._render();
    } else if (act === "decline-yes") {
      const id = this._confirm;
      this._confirm = null;
      this._ws({ type: "media_hub/moderate", request_id: id, approve: false }, `mod:${id}`, t.declined_ok, true);
    } else if (act === "decline-no") {
      this._confirm = null;
      this._render();
    } else if (act === "playpause") this._hass.callService("media_player", "media_play_pause", { entity_id: el.dataset.player })?.catch?.((err) => this._toastShow(`${t.error}: ${err?.message || err}`));
    else if (act === "stop-media") this._hass.callService("media_player", "media_stop", { entity_id: el.dataset.player })?.catch?.((err) => this._toastShow(`${t.error}: ${err?.message || err}`));
    else if (act === "next-track") this._hass.callService("media_player", "media_next_track", { entity_id: el.dataset.player })?.catch?.((err) => this._toastShow(`${t.error}: ${err?.message || err}`));
    else if (act === "requests-for") {
      this._draft.requests_for = el.dataset.value;
      this._render();
    } else if (act === "save") {
      const sent = { ...this._draft };
      this._ws({ type: "media_hub/save", ...sent }, "save", t.saved).then((ok) => {
        if (ok) {
          for (const [k, v] of Object.entries(sent)) if (this._draft[k] === v) delete this._draft[k];
          this._load();
        } else if (this._tab === "settings") {
          this._render();
        }
      });
    }
  }

  // The acts of the browse bar, a person's page, a report, the request editor, the issues and the downloads.
  _extraClick(el) {
    const t = this._t();
    const act = el.dataset.act;
    const d = this._detail;
    const b = this._browse;
    if (act === "play-title" && d?.player && !this._busy.has("play-title")) {
      this._ws({ type: "media_hub/play", media_type: d.type, tmdb_id: d.id, player: d.player, language: this._lang() }, "play-title", t.play_title);
    } else if (act === "person") this._openPerson(el.dataset.id, !!el.closest(".drawer"));
    else if (act === "cast-all" && d) {
      d.castAll = true;
      this._render();
    } else if (act === "genre") this._browseGenre(el.dataset.kind, el.dataset.id);
    else if (act === "back") this._back();
    else if (act === "report" && d) {
      d.report = { kind: "video", message: "" };
      this._render();
      this.shadowRoot.querySelector('[data-report="message"]')?.focus();
    } else if (act === "report-kind" && d?.report) {
      d.report.kind = el.dataset.kind;
      this._render();
    } else if (act === "report-cancel" && d) {
      d.report = null;
      this._render();
    } else if (act === "report-send") this._sendReport();
    else if (act === "browse-kind") {
      const changed = b.kind !== el.dataset.kind;
      b.selected = true;
      if (changed) Object.assign(b, { kind: el.dataset.kind, genre: "", provider: "" });
      this._loadBrowse();
      if (!b.filters[b.kind]) this._loadFilters();
    } else if (act === "browse-available") {
      b.available = !b.available;
      this._render();
    } else if (act === "browse-filters") {
      b.filtersOpen = !b.filtersOpen;
      this._render();
    } else if (act === "browse-remove") {
      if (["genre", "provider", "decade", "min_rating"].includes(el.dataset.filter)) {
        b[el.dataset.filter] = "";
        this._loadBrowse();
      }
    } else if (act === "browse-surprise") {
      this._surprise();
    } else if (act === "browse-clear") {
      Object.assign(b, { kind: "movie", selected: false, available: false, filtersOpen: false, ranking: "popular", genre: "", provider: "", decade: "", min_rating: "", items: null, asked: null, loading: false });
      this._render();
      if (!b.filters[b.kind]) this._loadFilters();
    } else if (act === "browse-more") this._loadBrowse(true);
    else if (act === "retry") this._ws({ type: "media_hub/manage", request_id: Number(el.dataset.id), action: "retry" }, `mod:${el.dataset.id}`, t.retried_ok);
    else if (act === "delete") {
      this._confirmDel = Number(el.dataset.id);
      this._render();
    } else if (act === "delete-yes") {
      const id = this._confirmDel;
      this._confirmDel = null;
      this._ws({ type: "media_hub/manage", request_id: id, action: "delete" }, `mod:${id}`, t.deleted_ok, true);
    } else if (act === "delete-no") {
      this._confirmDel = null;
      this._render();
    } else if (act === "edit") this._openEditor(el);
    else if (act === "edit-cancel") {
      this._edit = null;
      this._render();
    } else if (act === "edit-save" && this._edit) {
      const ed = this._edit;
      const msg = { type: "media_hub/manage", request_id: ed.id, action: "update", media_type: ed.type };
      if (ed.type === "tv" && ed.seasons?.length) msg.seasons = ed.seasons;
      for (const [k, v] of Object.entries(ed.pick)) if (v !== undefined && v !== "") msg[k] = v;
      this._edit = null;
      this._ws(msg, `mod:${ed.id}`, t.saved);
    } else if (act === "issue-filter") {
      this._issueFilter = el.dataset.filter;
      this._render();
    } else if (act === "issue-status") {
      const resolved = el.dataset.resolved === "true";
      this._ws({ type: "media_hub/issue_status", issue_id: Number(el.dataset.id), resolved }, `issue:${el.dataset.id}`, resolved ? t.resolved_ok : t.reopened_ok);
    } else if (act === "history-more") {
      this._historyAll = true;
      this._render();
    } else if (act === "torrent") {
      const start = el.dataset.start === "true";
      this._ws({ type: "media_hub/torrent", entry_id: el.dataset.entry, torrent_id: Number(el.dataset.id), start }, `torrent:${el.dataset.id}`, start ? t.resumed_ok : t.paused_ok);
    } else if (act === "dl-control") {
      const id = el.dataset.entity;
      const done = el.dataset.kind === "pause" ? t.paused_ok : el.dataset.kind === "resume" ? t.resumed_ok : "";
      this._ws({ type: "media_hub/downloader_control", entity_id: id }, `dl:${id}`, done).then((r) => r && this._load());
    } else if (act === "activity") mhaStart(this, el.dataset.entity, el.dataset.value);
    else if (act === "phone-set") {
      this._draft.phone_header = el.dataset.value;
      this._render();
    } else if (act === "notify-set") {
      this._draft.notify_requester = el.dataset.on === "true";
      this._render();
    } else if (act === "copy") {
      navigator.clipboard?.writeText(el.dataset.text || "").then(() => this._toastShow(t.copied), () => {});
    } else return false;
    return true;
  }

  // Rewrites one part of the page only when its markup changed, keeping where the user was in it: each carousel's
  // horizontal scroll (by its data-row), the drawer's scroll and the focused field (by its data-* key) with its caret —
  // a state refresh (a stream's progress, every minute) or a season ticked must not throw them back to the start.
  // A part with a list being picked from waits for the next update.
  /** The Harmony Hub's activities, in their own box of Home: the rest of the page stays as it is. */
  _drawActivities() {
    const box = this.shadowRoot.querySelector(".activities-box");
    if (!box) return;
    // A new box (the body was written again) is empty, whatever was last drawn.
    if (box !== this._activitiesBox) this._parts.delete(".activities-box");
    this._activitiesBox = box;
    this._set(".activities-box", mhaActivities(this, this._t()));
  }

  _set(selector, html) {
    if (this._parts.get(selector) === html) return;
    const el = this.shadowRoot.querySelector(selector);
    if (!el || (this._picking && el.contains(this._picking))) return;
    this._parts.set(selector, html);
    if (selector === ".body" && this._tab === "calendar" && mhpPatchCalendar(el, html)) return;
    const strips = new Map([...el.querySelectorAll(".strip[data-row]")].map((r) => [r.dataset.row, r.scrollLeft]));
    const drawer = el.querySelector(".drawer")?.scrollTop || 0;
    const active = this.shadowRoot.activeElement;
    const focus = active && el.contains(active) ? mhpFocusKey(active) : null;
    const caret = focus && active.localName === "textarea" ? [active.selectionStart, active.selectionEnd, active.scrollTop] : null;
    el.innerHTML = html;
    for (const r of el.querySelectorAll(".strip[data-row]")) if (strips.get(r.dataset.row)) r.scrollLeft = strips.get(r.dataset.row);
    const box = el.querySelector(".drawer");
    if (box && drawer) box.scrollTop = drawer;
    const field = focus && el.querySelector(focus);
    field?.focus({ preventScroll: true });
    if (field && caret) {
      field.setSelectionRange(caret[0], caret[1]);
      field.scrollTop = caret[2];
    }
  }

  /** The top bar folds on scroll into one bar with the tabs as icon pills (see mediaHubPanelFold). */
  _attachFold() {
    this._fold?.detach();
    this._fold = mediaHubPanelFold(this, {
      top: ".top",
      tabs: ".tabbar",
      tab: ".tab",
      key: (b) => b.dataset.tab,
      icons: {
        home: "mdi:home-outline",
        requests: "mdi:movie-open-plus-outline",
        issues: "mdi:alert-circle-outline",
        calendar: "mdi:calendar-month-outline",
        downloads: "mdi:download-outline",
        server: "mdi:server-outline",
        settings: "mdi:cog",
      },
      badge: ".cnt",
      name: ".top .title",
      sub: ".top .subtitle",
      icon: ".top .ico",
      status: ".top .pill",
      acts: ".top .btns > *",
      accent: MHP_ACCENT,
      menu: () => ({ hass: this._hass, narrow: this._narrow, show: Boolean(this._narrow) }),
    });
  }

  // The tab bar scrolls on a narrow screen: the open tab brought into view (once per tab), and a fade on each edge
  // that has more tabs past it.
  _tabEdges() {
    const nav = this.shadowRoot.querySelector(".tabs");
    if (!nav) return;
    if (!nav._mhEdges) {
      nav._mhEdges = () => {
        const more = nav.scrollWidth - nav.clientWidth;
        nav.classList.toggle("fade-start", more > 1 && nav.scrollLeft > 1);
        nav.classList.toggle("fade-end", more > 1 && nav.scrollLeft < more - 1);
      };
      nav.addEventListener("scroll", nav._mhEdges, { passive: true });
    }
    if (!this._tabRO && window.ResizeObserver) {
      this._tabRO = new ResizeObserver(nav._mhEdges);
      this._tabRO.observe(nav);
    }
    const on = nav.querySelector(".tab.on");
    if (on && this._centered !== this._tab) {
      this._centered = this._tab;
      const left = on.getBoundingClientRect().left - nav.getBoundingClientRect().left + nav.scrollLeft;
      nav.scrollLeft = left - (nav.clientWidth - on.offsetWidth) / 2;
    }
    nav._mhEdges();
  }

  // The header of the open tab: its icon, the tone of its state, its line of news and what its scene shows.
  _header(d, t) {
    const sessions = d?.streams?.sessions || [];
    const requests = d?.requests || [];
    const issues = (d?.issues || []).filter((i) => i.status === "open");
    const items = d?.downloads?.items || [];
    const speeds = d?.downloads?.speeds || [];
    const disks = d?.disks || [];
    const services = [...(d?.seerr?.configured ? [{ state: d.seerr.ok === false ? "error" : "ok" }] : []), ...(d?.services || [])];
    const today = d?.now || Date.now();
    const weekday = (mhpDate(today).getDay() + 6) % 7;
    const dated = (d?.upcoming || []).filter((i) => i.date && mhpDayDiff(i.date, today) >= 0);
    const days = [];
    for (const i of dated) days[weekday + mhpDayDiff(i.date, today)] ??= i.app;
    // The number of streams, one at least when Tautulli sees one that Home Assistant does not
    const live = sessions.filter((s) => !s.paused).length;
    const streams = live || Number(d?.streams?.tautulli?.count) || 0;
    const count = (list) => requests.filter((r) => list.includes(r.status)).length;
    const pending = count(["pending"]);
    const agreed = count(["approved", "processing", "available", "partial", "completed"]);
    const resolved = (d?.issues || []).length - issues.length;
    const connected = services.filter((s) => s.state === "ok").length;
    const trouble = connected < services.length;
    const low = Boolean(d?.low_disks?.length);
    const playing = streams ? mhpFill(t.subtitle_playing, { n: d?.counts?.streams || streams }) : t.subtitle_idle;
    const speed = speeds.length && speeds.every((s) => s.unit === speeds[0].unit) ? speeds.reduce((sum, s) => sum + Number(s.value || 0), 0) : 0;
    const say = (key, n, more) => (n ? mhpFill(t[key], { n, ...more }) : "");
    const [icon, tone, ...news] = {
      home: ["tv", streams ? "play" : "idle", playing, say("subtitle_downloads", d?.counts?.downloads)],
      requests: ["ticket", pending ? "warn" : agreed ? "ok" : "idle", say("sub_pending", pending), say("sub_approved", agreed), requests.length ? "" : t.no_requests],
      issues: ["alert", issues.length ? "bad" : "ok", say("sub_open", issues.length), say("sub_resolved", resolved), d?.issues?.length ? "" : t.no_issues],
      calendar: ["month", dated.length ? "info" : "idle", mhpFill(dated.length ? t.sub_upcoming : t.no_upcoming, { n: dated.length || d?.days || 14, days: d?.days || 14 })],
      downloads: ["download", items.length ? "info" : "idle", say("subtitle_downloads", items.length) || t.no_downloads, speed ? mhpSize(speed, speeds[0].unit) : ""],
      server: ["server", low ? "bad" : trouble ? "warn" : "ok", playing, disks.length ? mhpFill(t.free, { free: mhpTotalFree(disks) }) : ""],
      settings: ["cog", trouble ? "warn" : "idle", services.length ? mhpFill(t.sub_services, { n: connected, total: services.length }) : ""],
    }[this._tab];
    const tones = { ok: "good", info: "good", warn: "warn", bad: "bad" };
    return {
      icon,
      tone: d ? tone : "idle",
      sub: d ? news.filter(Boolean).join(" · ") : "",
      scene: {
        streams: streams && Math.max(streams, sessions.length),
        requests: requests.slice(0, 4).map((r) => tones[MHP_TONES[r.status]]),
        issues: issues.map((i) => i.type),
        releases: dated.map((i) => i.app),
        days,
        weekday,
        day: mhpDate(today).getDate(),
        downloads: items,
        used: mhpUsed(disks),
        low,
        trouble,
      },
    };
  }

  _render(fromLoad = false) {
    if (!this._hass) return;
    const t = this._t();
    const d = this._data;
    const tabs = this._tabs();
    if (!tabs.includes(this._tab)) this._tab = tabs[0];
    const dark = this._dark();
    const counts = d?.counts || {};
    const head = this._header(d, t);
    if (!this._built) {
      this._built = true;
      this.shadowRoot.innerHTML = `<style>${MHP_STYLES}${MHS_CSS}${MEDIA_HUB_PHONE_CSS}</style>
        <div class="page">
          <header class="top"><div class="scene-box"></div><div class="bar"><span class="menu-slot"></span><span class="head"></span><span class="btns"></span></div></header>
          <div class="tabbar"><nav class="tabs" role="tablist"></nav></div>
          <main class="wrap"><div class="searchbar" hidden>${mhpIcon("search")}<input id="q" type="search" autocomplete="off"><button type="button" class="x" data-act="clear" hidden>${mhpIcon("close")}</button></div><div class="body"></div></main>
          <div class="drawer-box"></div>
          <div class="toast" role="status" aria-live="polite"></div>
        </div>`;
    }
    this._phone?.();
    this.shadowRoot.querySelector(".page").className = `page tone-${head.tone}${dark ? " night" : ""}`;
    this._set(".scene-box", mediaHubScene(this._tab, { ...head.scene, night: dark }));
    const pending = this._admin() ? Number(counts.pending) || 0 : 0;
    this._set(
      ".head",
      `<span class="ico">${mhpIcon(head.icon)}</span>
      <span class="htxt"><span class="title">${mhpEsc(this._tab === "home" ? "Media Hub" : t[`tab_${this._tab}`])}</span><span class="subtitle">${mhpEsc(head.sub)}</span></span>
      ${pending ? `<button type="button" class="pill" data-act="go-tab" data-tab="requests" data-filter="pending">${mhpEsc(mhpFill(t.pill_pending, { n: pending }))}</button>` : ""}`,
    );
    this._set(
      ".top .btns",
      `${d?.seerr?.configured ? `<button class="round${this._tab === "home" ? " on-home" : ""}" type="button" data-act="find" title="${mhpEsc(t.search)}" aria-label="${mhpEsc(t.search)}">${mhpIcon("search")}</button>` : ""}
      <button class="round${this._busy.has("refresh") ? " spinning" : ""}" type="button" data-act="refresh" title="${mhpEsc(t.refresh)}" aria-label="${mhpEsc(t.refresh)}">${mhpIcon("refresh")}</button>`,
    );
    const openIssues = (d?.issues || []).filter((i) => i.status === "open").length;
    const badge = { requests: pending, issues: this._admin() ? openIssues : 0, downloads: Number(counts.downloads) || 0 };
    this._set(
      ".tabs",
      tabs
        .map((tab) => `<button type="button" role="tab" class="tab${tab === this._tab ? " on" : ""}" aria-selected="${tab === this._tab}" tabindex="${tab === this._tab ? 0 : -1}" data-act="tab" data-tab="${tab}">${mhpEsc(t[`tab_${tab}`])}${badge[tab] ? `<span class="cnt">${badge[tab] > 99 ? "99+" : badge[tab]}</span>` : ""}</button>`)
        .join(""),
    );
    this._tabEdges();
    const body = !d ? `<div class="empty">${mhpEsc(this._error || t.loading)}</div>` : this._tab === "issues" ? mhxIssues(this, d, t) : this[`_${this._tab}`](d, t);
    // A refresh leaves the Settings form alone while it is being edited (the field typed in keeps its focus).
    const active = this.shadowRoot.activeElement;
    const editing = this._tab === "settings" && (Object.keys(this._draft).length > 0 || (active && /^(INPUT|SELECT)$/.test(active.tagName)));
    if (!(fromLoad && editing)) this._set(".body", body);
    this._drawActivities();
    // The search field is drawn once and never rewritten, so that it keeps its focus and what is typed in it.
    const bar = this.shadowRoot.querySelector(".searchbar");
    bar.hidden = !(this._tab === "home" && d?.seerr?.configured);
    const q = bar.querySelector("#q");
    q.placeholder = t.search_placeholder;
    q.setAttribute("aria-label", t.search);
    if (q.value !== this._query && this.shadowRoot.activeElement !== q) q.value = this._query;
    const clear = bar.querySelector(".x");
    clear.hidden = !this._query;
    clear.setAttribute("aria-label", t.search_clear);
    const opening = Boolean(this._detail) && !this._drawerOpen;
    this._drawerOpen = Boolean(this._detail);
    const pageEl = this.shadowRoot.querySelector(".page");
    if (pageEl) {
      for (const child of pageEl.children) {
        if (child.classList.contains("drawer-box") || child.classList.contains("toast")) continue;
        if (child.hasAttribute("inert") !== this._drawerOpen) child.toggleAttribute("inert", this._drawerOpen);
      }
    }
    this._set(".drawer-box", !this._detail ? "" : "personId" in this._detail ? mhxPerson(this, this._detail, t, opening) : this._drawer(this._detail, t, opening));
    const toast = this.shadowRoot.querySelector(".toast");
    toast.textContent = this._toast || "";
    toast.hidden = !this._toast;
    const slot = this.shadowRoot.querySelector(".top .menu-slot");
    let menu = this.shadowRoot.querySelector("ha-menu-button");
    if (this._narrow) {
      if (!menu) {
        menu = document.createElement("ha-menu-button");
        menu.className = "menu";
      }
      if (menu.parentElement !== slot) slot.appendChild(menu);
      menu.hass = this._hass;
      menu.narrow = this._narrow;
    } else if (menu) menu.remove();
    this._syncSave();
    if (!this._fold) this._attachFold();
  }

  // ── Pieces ──

  _tag(status, t) {
    const tone = MHP_TONES[status] || "idle";
    return `<span class="tag t-${tone}">${mhpEsc(t[`st_${status}`] || status)}</span>`;
  }

  // A tag in the tone a table gives a status.
  _tag2(status, label, tones) {
    return `<span class="tag t-${tones[status] || "idle"}">${mhpEsc(label || status)}</span>`;
  }

  _art(item, size, cls, badge = "") {
    const [a, b] = mhpHue(item.title || "");
    const src = mhpImage(item.poster, size);
    return `<span class="${cls || "art"}" style="--a:${a};--b:${b}">${src ? `<img src="${mhpEsc(src)}" alt="" loading="lazy" decoding="async">` : `<span class="initial">${mhpEsc((item.title || "?").slice(0, 1))}</span>`}${badge}</span>`;
  }

  _poster(item, t) {
    const kind = item.type === "tv" ? t.series : t.film;
    const st = item.status && item.status !== "unknown" ? this._tag(item.status, t) : "";
    const score = mhpRating(item.rating, this._lang());
    return `<button type="button" class="poster" data-act="open" data-type="${mhpEsc(item.type)}" data-id="${mhpEsc(item.id)}" title="${mhpEsc(item.title)}">
      ${this._art(item, "w342", "art", score
        ? `<span class="score" title="${mhpEsc(t.browse_rating)}">${mhpIcon("star")}${mhpEsc(score)}</span>` : "")}${st}
      <span class="pt">${mhpEsc(item.title)}</span><span class="py">${mhpEsc([item.year, kind].filter(Boolean).join(" · "))}</span>
    </button>`;
  }

  _strip(key, title, items, t) {
    if (!items?.length) return "";
    return `<section class="row-block">
      <div class="row-head"><h2>${mhpEsc(title)}</h2>
        <span class="arrows"><button type="button" class="round sm" data-act="scroll" data-row="${key}" data-dir="prev" aria-label="${mhpEsc(t.previous)}">${mhpIcon("left")}</button>
        <button type="button" class="round sm" data-act="scroll" data-row="${key}" data-dir="next" aria-label="${mhpEsc(t.next)}">${mhpIcon("right")}</button></span></div>
      <div class="strip" data-row="${key}">${items.map((i) => this._poster(i, t)).join("")}</div>
    </section>`;
  }

  _session(s, t) {
    const left = s.remaining != null ? mhpFill(t.eta, { t: mhpFill(t.runtime_min, { n: s.remaining }) }) : "";
    const sub = [s.season != null && s.number != null ? mhpEp(s.season, s.number) : "", s.episode, s.artist, s.album && s.album !== s.title ? s.album : "", s.device, left].filter(Boolean).join(" · ");
    const pct = s.progress == null ? "" : `<span class="prog"><span style="width:${Math.round(s.progress)}%"></span></span>`;
    const [a, b] = mhpHue(s.title || "");
    const pic = mhpSafeUrl(s.picture);
    const btns = [
      s.controls ? `<button type="button" class="round sm" data-act="playpause" data-player="${mhpEsc(s.player)}" aria-label="${mhpEsc(t.play_pause)}" title="${mhpEsc(t.play_pause)}">${mhpIcon(s.paused ? "play" : "pause")}</button>` : "",
      s.can_stop ? `<button type="button" class="round sm" data-act="stop-media" data-player="${mhpEsc(s.player)}" aria-label="${mhpEsc(t.stop)}" title="${mhpEsc(t.stop)}">${mhpIcon("stop")}</button>` : "",
      s.can_next ? `<button type="button" class="round sm" data-act="next-track" data-player="${mhpEsc(s.player)}" aria-label="${mhpEsc(t.next_track)}" title="${mhpEsc(t.next_track)}">${mhpIcon("skip")}</button>` : "",
    ].join("");
    return `<div class="session${s.paused ? " paused" : ""}">
      <span class="dot-art" style="--a:${a};--b:${b}"><span class="initial">${mhpEsc((s.title || "?").slice(0, 1))}</span>${pic ? `<img src="${mhpEsc(pic)}" alt="" loading="lazy" decoding="async">` : ""}</span>
      <span class="txt"><span class="nm">${mhpEsc(s.title)}</span><span class="sub">${mhpEsc(sub)}</span>${pct}</span>
      ${btns ? `<span class="session-ctl">${btns}</span>` : s.paused ? `<span class="tag t-idle">${mhpEsc(t.paused)}</span>` : ""}
    </div>`;
  }

  _seerrNote(d, t) {
    if (!d.seerr?.configured) return `<div class="card note"><span class="nm">${mhpEsc(t.no_seerr_title)}</span><p class="text">${mhpEsc(t.no_seerr_text)}</p></div>`;
    if (d.seerr.ok === false) return `<div class="card note warn"><p class="text">${mhpEsc(d.seerr.error === "invalid_auth" ? t.seerr_auth : t.seerr_error)}</p></div>`;
    return "";
  }

  // ── Tabs ──

  _home(d, t) {
    const sessions = d.streams?.sessions || [];
    const playing = sessions.length ? `<section class="row-block"><div class="row-head"><h2>${mhpEsc(t.row_playing)}</h2></div><div class="sessions">${sessions.map((s) => this._session(s, t)).join("")}</div></section>` : "";
    // Drawn apart (_drawActivities): a hub's news must not write the posters again.
    const activities = `<div class="activities-box"></div>`;
    if (!d.seerr?.configured) return `${this._seerrNote(d, t)}${activities}${playing}`;
    let content;
    const r = this._results;
    if (r) {
      const items = r.items || [];
      content = r.loading
        ? `<div class="empty">${mhpEsc(t.searching)}</div>`
        : items.length || r.people?.length
          ? `${mhxPeople(r.people || [], t)}<h2>${mhpEsc(mhpFill(t.results_for, { q: r.query }))}</h2>${items.length ? `<div class="grid">${items.map((i) => this._poster(i, t)).join("")}</div>` : `<div class="empty">${mhpEsc(t.nothing_here)}</div>`}`
          : `<div class="empty">${mhpEsc(r.error || mhpFill(t.search_none, { q: r.query }))}</div>`;
    } else if (this._browseActive()) {
      content = `${mhxBrowseBar(this, t)}${mhxBrowseResults(this, t)}`;
    } else {
      const rows = this._rows;
      const strips = rows && MHP_ROWS.map((k) => this._strip(k, t[`row_${k}`], mhxVisible(rows[k] || [], this._browse), t)).join("");
      content = !rows ? `${activities}<div class="empty">${mhpEsc(t.loading)}</div>` : `${activities}${playing}${mhxBrowseBar(this, t)}${strips || `<div class="empty">${mhpEsc(t.nothing_here)}</div>`}`;
    }
    return `${this._seerrNote(d, t)}${content}`;
  }

  _requests(d, t) {
    if (!d.seerr?.configured) return this._seerrNote(d, t);
    const list = d.requests || [];
    const admin = this._admin();
    // "Mine": the requests of the user's Seerr account (shown once the user has one).
    const mine = this._me?.seerr_id;
    const match = (r, f) => f === "all" || (f === "mine" ? mine != null && r.user_id === mine : r.status === f);
    const chips = MHP_FILTERS.filter((f) => (f !== "mine" || mine != null) && (f !== "failed" || list.some((r) => r.status === "failed")))
      .map((f) => {
        const n = list.filter((r) => match(r, f)).length;
        return `<button type="button" class="chip${this._filter === f ? " on" : ""}" aria-pressed="${this._filter === f}" data-act="filter" data-filter="${f}">${mhpEsc(t[`f_${f}`])}<span class="n">${n}</span></button>`;
      })
      .join("");
    const shown = list.filter((r) => match(r, this._filter));
    const lang = this._lang();
    const rows = shown
      .map((r) => {
        const busy = this._busy.has(`mod:${r.id}`);
        const done = this._done[`mod:${r.id}`];
        const ts = r.created ? Date.parse(r.created) : NaN;
        const when = Number.isFinite(ts) ? mhpFmt(lang, { day: "numeric", month: "short" }).format(ts) : "";
        const seasons = r.type === "tv" && r.seasons?.length ? r.seasons.map((n) => mhpFill(t.season_n, { n })).join(", ") : "";
        const sub = [r.year, r.type === "tv" ? t.series : t.film, seasons, r.is4k ? "4K" : ""].filter(Boolean).join(" · ");
        let end = this._tag(r.status, t);
        if (admin && r.status === "pending" && !done) {
          end =
            this._confirm === r.id
              ? `<span class="confirm"><span class="sub">${mhpEsc(mhpFill(t.decline_confirm, { title: r.title }))}</span><button type="button" class="btn danger" data-act="decline-yes">${mhpEsc(t.decline)}</button><button type="button" class="btn" data-act="decline-no">${mhpEsc(t.cancel)}</button></span>`
              : `<span class="acts"><button type="button" class="btn primary${busy ? " spin" : ""}" data-act="approve" data-id="${mhpEsc(r.id)}"${busy ? " disabled" : ""}>${mhpIcon("ok")}${mhpEsc(t.approve)}</button><button type="button" class="btn danger" data-act="decline" data-id="${mhpEsc(r.id)}"${busy ? " disabled" : ""}>${mhpIcon("close")}${mhpEsc(t.decline)}</button></span>`;
        } else if (done) end = `<span class="tag t-${done === t.approved_ok ? "info" : "bad"}">${mhpEsc(done)}</span>`;
        // An administrator's other tools: retry a failed request, change or delete any request.
        let tools = "";
        if (admin && !done) {
          tools =
            this._confirmDel === r.id
              ? `<span class="confirm"><span class="sub">${mhpEsc(mhpFill(t.delete_confirm, { title: r.title }))}</span><button type="button" class="btn danger" data-act="delete-yes">${mhpEsc(t.delete)}</button><button type="button" class="btn" data-act="delete-no">${mhpEsc(t.cancel)}</button></span>`
              : `<span class="tools">${r.status === "failed" ? `<button type="button" class="btn primary" data-act="retry" data-id="${mhpEsc(r.id)}"${busy ? " disabled" : ""}>${mhpIcon("refresh")}${mhpEsc(t.retry)}</button>` : ""}${["pending", "approved", "failed"].includes(r.status) ? `<button type="button" class="round sm" data-act="edit" data-id="${mhpEsc(r.id)}" aria-label="${mhpEsc(t.edit)}" title="${mhpEsc(t.edit)}">${mhpIcon("edit")}</button>` : ""}<button type="button" class="round sm" data-act="delete" data-id="${mhpEsc(r.id)}" aria-label="${mhpEsc(t.delete)}" title="${mhpEsc(t.delete)}">${mhpIcon("trash")}</button></span>`;
        }
        const editor = this._edit?.id === r.id ? mhxEditor(this, this._edit, t) : "";
        return `<div class="row r-${MHP_TONES[r.status] || "idle"}${editor ? " editing" : ""}">
          <button type="button" class="thumb-btn" tabindex="-1" aria-hidden="true" data-act="open" data-type="${mhpEsc(r.type)}" data-id="${mhpEsc(r.tmdb_id)}">${this._art(r, "w185", "thumb")}</button>
          <span class="txt">${mhlName(r.type, r.tmdb_id, r.title, `request-${r.id}`)}<span class="sub">${mhpEsc(sub)}</span></span>
          <span class="cell">${mhpEsc(r.user)}${when ? ` · ${mhpEsc(when)}` : ""}</span>
          <span class="ends">${end}${tools}</span>${editor}
        </div>`;
      })
      .join("");
    const need = d.needs_account ? `<div class="card note warn"><p class="text">${mhpEsc(t.no_account)}</p></div>` : "";
    return `${this._seerrNote(d, t)}${need}${mhxQuota(this._me, t)}<div class="chips">${chips}</div><div class="list">${rows || `<div class="empty">${mhpEsc(t.no_requests)}</div>`}</div>`;
  }

  _calendar(d, t) {
    return mhpCalendar(this, d, t);
  }

  _downloads(d, t) {
    const dl = d.downloads || {};
    const dark = this._dark();
    const speeds = (dl.speeds || [])
      .map((s) => `<div class="tile"><span class="n">${mhpEsc(mhpSize(s.value, s.unit))}</span><span class="k">${mhpEsc(`${t.speed} · ${MHP_APPS[s.app] || s.app}`)}</span><span class="badge ${s.value > 0 ? "t-info" : "t-idle"}"></span></div>`)
      .join("");
    const rows = (dl.items || [])
      .map((i) => {
        const sub = [mhpEp(i.season, i.number), MHP_APPS[i.app] || i.app, i.eta && i.eta !== "None" ? mhpFill(t.eta, { t: i.eta }) : "", i.status].filter(Boolean).join(" · ");
        const pct = i.progress == null ? "" : `<span class="prog dl"><span style="width:${Math.round(i.progress)}%"></span></span>`;
        // A Transmission transfer: paused or resumed by an administrator.
        const ctl =
          this._admin() && i.entry_id && i.id != null
            ? `<button type="button" class="round sm" data-act="torrent" data-entry="${mhpEsc(i.entry_id)}" data-id="${mhpEsc(i.id)}" data-start="${!!i.paused}" aria-label="${mhpEsc(i.paused ? t.resume : t.pause)}" title="${mhpEsc(i.paused ? t.resume : t.pause)}"${this._busy.has(`torrent:${i.id}`) ? " disabled" : ""}>${mhpIcon(i.paused ? "play" : "pause")}</button>`
            : "";
        return `<div class="row slim${ctl ? " ctl" : ""}"><span class="app"><img src="${mhpEsc(mhpBrand(i.app, dark))}" alt="" loading="lazy" referrerpolicy="no-referrer"></span>
          <span class="txt"><span class="nm">${mhpEsc(i.title)}</span><span class="sub">${mhpEsc(sub)}</span>${pct}</span>
          <span class="cell end">${i.paused ? mhpEsc(t.paused) : i.progress == null ? "" : `${Math.round(i.progress)} %`}</span>${ctl}</div>`;
      })
      .join("");
    const ctls =
      this._admin() && dl.controls?.length
        ? `<div class="chips">${dl.controls
            .map((c) => {
              const icon = c.kind === "speed_limit" ? "speed" : c.kind === "resume" ? "play" : "pause";
              const pressed = c.kind === "speed_limit" ? ` aria-pressed="${!!c.on}"` : "";
              return `<button type="button" class="chip${c.on ? " on" : ""}"${pressed} data-act="dl-control" data-kind="${mhpEsc(c.kind)}" data-entity="${mhpEsc(c.entity_id)}"${this._busy.has(`dl:${c.entity_id}`) ? " disabled" : ""}>${mhpIcon(icon)}${mhpEsc(`${MHP_APPS[c.app] || c.app} · ${t[c.kind]}`)}</button>`;
            })
            .join("")}</div>`
        : "";
    const queue = `<div class="list">${rows || `<div class="empty">${mhpEsc(t.no_downloads)}</div>`}</div>`;
    return `${speeds ? `<div class="tiles">${speeds}</div>` : ""}${ctls}${queue}${this._admin() ? this._history(d.history || {}, t, dark) : ""}`;
  }

  // The recent history of SABnzbd and NZBGet (administrators): grouped by day, the first MHP_HISTORY_FIRST, then
  // "Show more" for the rest (up to the integration's 50); a client that could not be read is named.
  _history(h, t, dark) {
    const items = h.items || [];
    const errors = (h.errors || []).map((a) => MHP_APPS[a] || a);
    if (!items.length && !errors.length) return "";
    const lang = this._lang();
    const now = this._data?.now || new Date().toISOString();
    const apps = (h.apps || []).map((a) => MHP_APPS[a] || a).join(", ");
    const failed = items.filter((i) => i.status === "failed").length;
    if (!failed) this._historyFailed = false;
    const list = this._historyFailed ? items.filter((i) => i.status === "failed") : items;
    const shown = this._historyAll ? list : list.slice(0, MHP_HISTORY_FIRST);
    const hm = mhpFmt(lang, { hour: "2-digit", minute: "2-digit" });
    const days = mhpByDay(shown)
      .map((g) => {
        let label = t.later;
        if (g.date) {
          const diff = mhpDayDiff(now, g.date);
          label = diff === 0 ? t.today : diff === 1 ? t.yesterday : mhpFmt(lang, { weekday: "long", day: "numeric", month: "long" }).format(mhpDate(g.date));
        }
        const rows = g.items
          .map((i) => {
            const ok = i.status !== "failed";
            const sub = [i.date ? hm.format(mhpDate(i.date)) : "", i.size ? mhpBytes(i.size) : "", MHP_APPS[i.app] || i.app].filter(Boolean).join(" · ");
            // The failure's reason: at the end of the line, on its own line on a phone (it would be cut).
            const rsn = ok || !i.reason ? "" : `<span class="rsn"> · ${mhpEsc(i.reason)}</span>`;
            const why = ok || !i.reason ? "" : `<span class="sub why">${mhpEsc(i.reason)}</span>`;
            return `<div class="row slim"><span class="app"><img src="${mhpEsc(mhpBrand(i.app, dark))}" alt="" loading="lazy" referrerpolicy="no-referrer"></span>
              <span class="txt"><span class="nm">${mhpEsc(i.title)}</span><span class="sub">${mhpEsc(sub)}${rsn}</span>${why}</span>
              <span class="tag ${ok ? "t-ok" : "t-bad"}">${mhpEsc(ok ? t.st_completed : t.st_failed)}</span></div>`;
          })
          .join("");
        return `<section class="day"><h2>${mhpEsc(label)}</h2><div class="list">${rows}</div></section>`;
      })
      .join("");
    const more = !this._historyAll && list.length > MHP_HISTORY_FIRST ? `<button type="button" class="btn hmore" data-act="history-more">${mhpEsc(mhpFill(t.show_more, { n: list.length - MHP_HISTORY_FIRST }))}</button>` : "";
    const err = errors.length ? `<div class="card note warn"><p class="text">${mhpEsc(mhpFill(t.history_error, { apps: errors.join(", ") }))}</p></div>` : "";
    const pill = failed ? `<button type="button" class="chip${this._historyFailed ? " on" : ""}" data-act="history-failed" aria-pressed="${!!this._historyFailed}">${mhpEsc(mhpFill(t.history_failed, { n: failed }))}</button>` : "";
    return `<div class="hhead"><h2>${mhpEsc(apps ? mhpFill(t.history_title, { apps }) : t.history)}</h2>${pill}</div>${err}${days}${more}`;
  }

  _server(d, t) {
    const c = d.counts || {};
    const disks = d.disks || [];
    const free = mhpTotalFree(disks);
    const tabs = this._tabs();
    const tiles = [
      ["c_streams", c.streams || 0, c.streams ? "play" : "idle", "", ""],
      ["c_pending", c.pending || 0, c.pending ? "warn" : "idle", d.seerr?.configured ? "requests" : "", "pending"],
      ["c_downloads", c.downloads || 0, c.downloads ? "info" : "idle", tabs.includes("downloads") ? "downloads" : "", ""],
      ["c_free", free, "idle", "", ""],
    ]
      .map(([k, v, tone, tab, filter]) =>
        tab
          ? `<button type="button" class="tile tile-btn t-${tone}" data-act="go-tab" data-tab="${tab}"${filter ? ` data-filter="${filter}"` : ""}><span class="n">${mhpEsc(v)}</span><span class="k">${mhpEsc(t[k])}</span><span class="badge"></span></button>`
          : `<div class="tile t-${tone}"><span class="n">${mhpEsc(v)}</span><span class="k">${mhpEsc(t[k])}</span><span class="badge"></span></div>`,
      )
      .join("");
    const st = d.streams || {};
    const tau = st.tautulli;
    const users = (st.users || [])
      .map((u) => {
        const decision = { direct_play: t.direct_play, direct_stream: t.direct_stream, copy: t.direct_stream, transcode: t.transcode }[u.decision] || u.decision;
        return `<div class="row slim"><span class="txt"><span class="nm">${mhpEsc(u.title)}</span><span class="sub">${mhpEsc([u.user, u.resolution].filter(Boolean).join(" · "))}</span></span>${decision ? `<span class="tag t-${u.decision === "transcode" ? "warn" : "ok"}">${mhpEsc(decision)}</span>` : ""}</div>`;
      })
      .join("");
    const tauLine = tau
      ? `<div class="chips">${[
          ["direct_play", tau.direct_play],
          ["direct_stream", tau.direct_stream],
          ["transcode", tau.transcode],
        ]
          .filter(([, v]) => v != null)
          .map(([k, v]) => `<span class="chip static">${mhpEsc(t[k])} <b>${mhpEsc(Math.round(v))}</b></span>`)
          .join("")}${tau.bandwidth != null ? `<span class="chip static">${mhpEsc(t.bandwidth)} <b>${mhpEsc(mhpSize(tau.bandwidth, tau.bandwidth_unit))}</b></span>` : ""}</div>`
      : "";
    const sessions = (st.sessions || []).map((s) => this._session(s, t)).join("");
    const streams = `<div class="card"><h3>${mhpEsc(t.streams)}</h3>${tauLine}${sessions || users ? `<div class="sessions">${sessions}</div>${users ? `<div class="list">${users}</div>` : ""}` : `<p class="text">${mhpEsc(t.no_streams)}</p>`}</div>`;
    const diskRows = disks
      .map((x) => {
        const used = x.total ? Math.round((1 - x.free / x.total) * 100) : null;
        const text = x.total ? mhpFill(t.free_of, { free: mhpSize(x.free, x.unit), total: mhpSize(x.total, x.unit) }) : mhpFill(t.free, { free: mhpSize(x.free, x.unit) });
        const low = (d.low_disks || []).includes(x.path);
        return `<div class="disk${low ? " low" : ""}"><span class="nm">${mhpEsc(x.path)}${low ? ` <span class="tag t-bad">${mhpEsc(t.low_space)}</span>` : ""}</span><span class="sub">${mhpEsc(text)}</span>${used == null ? "" : `<span class="prog${used > 90 || low ? " full" : ""}"><span style="width:${used}%"></span></span>`}</div>`;
      })
      .join("");
    const dark = this._dark();
    const libs = (d.libraries || [])
      .map((l) => `<div class="lib"><span class="app"><img src="${mhpEsc(mhpBrand(l.app, dark))}" alt="" loading="lazy" referrerpolicy="no-referrer"></span><span class="txt"><span class="n">${mhpEsc(l.count)}</span><span class="sub">${mhpEsc(l.name || t[`lib_${l.kind}`] || t.lib_library)}</span></span></div>`)
      .join("");
    const svc = [...(d.services || [])];
    if (d.seerr?.configured) svc.unshift({ domain: "overseerr", name: "Seerr", title: d.seerr.version ? `v${d.seerr.version}` : "", state: d.seerr.ok === false ? "error" : "ok", own: true });
    const svcRows = svc
      .map((s) => {
        const tone = { ok: "ok", retry: "warn", error: "bad" }[s.state] || "idle";
        return `<div class="row slim"><span class="app"><img src="${mhpEsc(mhpBrand(s.domain, dark))}" alt="" loading="lazy" referrerpolicy="no-referrer"></span><span class="txt"><span class="nm">${mhpEsc(s.name)}</span><span class="sub">${mhpEsc(s.title || "")}</span></span><span class="tag t-${tone}">${mhpEsc(t[`svc_${s.state}`] || s.state)}</span></div>`;
      })
      .join("");
    return `<div class="tiles">${tiles}</div>
      <div class="cols">
        <div class="col">${streams}${diskRows ? `<div class="card"><h3>${mhpEsc(t.disks)}</h3>${diskRows}</div>` : ""}</div>
        <div class="col">${libs ? `<div class="card"><h3>${mhpEsc(t.libraries)}</h3><div class="libs">${libs}</div></div>` : ""}
          <div class="card"><h3>${mhpEsc(t.services)}</h3><div class="list">${svcRows || `<p class="text">${mhpEsc(t.no_services)}</p>`}</div></div></div>
      </div>`;
  }

  _settings(d, t) {
    const opts = { ...(d.options || {}), ...this._draft };
    const who = opts.requests_for || "everyone";
    const radios = ["everyone", "admins"].map((v) => `<button type="button" class="chip${who === v ? " on" : ""}" aria-pressed="${who === v}" data-act="requests-for" data-value="${v}">${mhpEsc(t[v === "everyone" ? "req_everyone" : "req_admins"])}</button>`).join("");
    const u = this._users;
    const users = opts.users || {};
    const limits = opts.age_limits || {};
    // A user's parental limit (administrators have none: they see everything).
    const ages = (h) =>
      h.admin
        ? `<span class="sub">${mhpEsc(t.no_limit)}</span>`
        : `<select class="sel" data-opt="age_limits" data-user="${mhpEsc(h.id)}" aria-label="${mhpEsc(t.age_limit)}">${MHP_AGES.map((a) => `<option value="${a}"${String(limits[h.id] ?? "") === String(a) ? " selected" : ""}>${mhpEsc(a === "" ? t.no_limit : mhpFill(t.age_n, { n: a }))}</option>`).join("")}</select>`;
    let mapping = `<p class="text">${mhpEsc(t.loading)}</p>`;
    if (u && !d.seerr?.configured) mapping = `<p class="text">${mhpEsc(t.no_seerr_text)}</p>`;
    else if (u) {
      const choice = (key) =>
        `<select class="sel" data-opt="users" data-user="${mhpEsc(key)}"><option value="">${mhpEsc(key === "*" ? t.no_one : t.others)}</option>${(u.seerr || []).map((s) => `<option value="${mhpEsc(s.id)}"${Number(users[key]) === s.id ? " selected" : ""}>${mhpEsc(s.name)}</option>`).join("")}</select>`;
      mapping = `<div class="map"><div class="maprow head"><span></span><span class="sub">${mhpEsc(t.seerr_account)}</span><span class="sub">${mhpEsc(t.age_limit)}</span></div>${(u.ha || []).map((h) => `<div class="maprow"><span class="nm">${mhpEsc(h.name)}</span>${choice(h.id)}${ages(h)}</div>`).join("")}<div class="maprow"><span class="nm">${mhpEsc(t.others)}</span>${choice("*")}<span></span></div></div>`;
    }
    return `<div class="cols"><div class="col">
      <div class="card"><h3>${mhpEsc(t.settings_requests)}</h3><div class="chips">${radios}</div><p class="text">${mhpEsc(t.req_note)}</p></div>
      <div class="card"><h3>${mhpEsc(t.settings_days)}</h3><input class="num" type="number" min="1" max="90" step="1" data-opt="upcoming_days" value="${mhpEsc(opts.upcoming_days || 14)}"></div>
      <div class="card"><h3>${mhpEsc(t.settings_notify)}</h3>
        <div class="chips">${[true, false].map((v) => `<button type="button" class="chip${(opts.notify_requester !== false) === v ? " on" : ""}" data-act="notify-set" data-on="${v}" aria-pressed="${(opts.notify_requester !== false) === v}">${mhpEsc(v ? t.on : t.off)}</button>`).join("")}</div>
        <p class="text">${mhpEsc(t.notify_note)}</p></div>
      <div class="card"><h3>${mhpEsc(t.settings_disk)}</h3><span class="inline"><input class="num" type="number" min="0" step="10" data-opt="disk_alert_gb" value="${mhpEsc(opts.disk_alert_gb || 0)}"> GB</span>
        <p class="text">${mhpEsc(t.disk_note)}</p></div>
      <div class="card"><h3>${mhpEsc(t.phone_header)}</h3>
        <div class="chips">${["normal", "tall"].map((v) => `<button type="button" class="chip${(opts.phone_header || "normal") === v ? " on" : ""}" data-act="phone-set" data-value="${v}" aria-pressed="${(opts.phone_header || "normal") === v}">${mhpEsc(t[`phone_${v}`])}</button>`).join("")}</div></div>
      </div><div class="col wide">
      <div class="card"><h3>${mhpEsc(t.settings_users)}</h3><p class="text">${mhpEsc(t.users_note)}</p><p class="text">${mhpEsc(t.limits_note)}</p>${mapping}</div>
      ${d.webhook ? `<div class="card"><h3>${mhpEsc(t.settings_webhook)}</h3><p class="text">${mhpEsc(t.webhook_note)}</p><span class="copyline"><code>${mhpEsc(d.webhook)}</code><button type="button" class="btn" data-act="copy" data-text="${mhpEsc(d.webhook)}">${mhpEsc(t.copy)}</button></span></div>` : ""}
      </div></div>
      <div class="actions"><button type="button" class="btn primary" data-act="save"${Object.keys(this._draft).length ? "" : " disabled"}>${mhpEsc(t.save)}</button></div>`;
  }

  // ── A title's page ──

  _drawer(det, t, opening = false) {
    const enter = opening ? " entering" : "";
    const x = det.data;
    const head = `${det.back ? `<button type="button" class="round x back-x" data-act="back" aria-label="${mhpEsc(t.back)}">${mhpIcon("left")}</button>` : ""}<button type="button" class="round x" data-act="close" aria-label="${mhpEsc(t.close)}">${mhpIcon("close")}</button>`;
    if (!x) return `<div class="scrim${enter}"></div><aside class="drawer${enter}" role="dialog" aria-modal="true" aria-label="${mhpEsc(t.loading)}">${head}<div class="empty">${mhpEsc(det.error || t.loading)}</div></aside>`;
    const back = mhpImage(x.backdrop, "w780");
    const meta = [x.year, x.type === "tv" ? t.series : t.film, x.runtime ? mhpFill(t.runtime_min, { n: x.runtime }) : "", x.age != null ? mhpFill(t.age_n, { n: x.age }) : ""].filter(Boolean).join(" · ");
    const ratingText = mhpRating(x.rating, this._lang());
    const rating = ratingText ? `<span class="rating">${mhpIcon("star")}${mhpEsc(ratingText)}</span>` : "";
    // A genre opens the titles of that genre on Home.
    const genres = (x.genres || [])
      .map((g) => (g.id
        ? `<button type="button" class="chip" data-act="genre" data-id="${mhpEsc(g.id)}" data-kind="${mhpEsc(det.type)}">${mhpEsc(g.name)}</button>`
        : `<span class="chip static">${mhpEsc(g.name)}</span>`))
      .join("");
    // Each actor opens their page (their other titles).
    const cast = mhxCast(x.cast || [], det.castAll, t);
    // Beyond the user's parental limit: no request.
    const can = this._data?.can_request && !x.blocked;
    const key = `req:${det.type}:${det.id}`;
    const busy = this._busy.has(key);
    const requested = this._done[key] || ["pending", "approved", "processing"].includes(x.status);
    let seasons = "";
    const open = (x.seasons || []).filter((s) => !["available", "partial", "pending", "processing"].includes(s.status));
    if (det.type === "tv" && x.seasons?.length) {
      seasons = `<div class="block"><h3>${mhpEsc(t.seasons)}</h3><div class="seasons">${x.seasons
        .map((s) => {
          const taken = !open.includes(s);
          return `<label class="season${taken ? " taken" : ""}"><input type="checkbox" data-season="${mhpEsc(s.number)}"${taken ? " disabled checked" : (det.seasons || []).includes(s.number) ? " checked" : ""}><span class="nm">${mhpEsc(s.name || mhpFill(t.season_n, { n: s.number }))}</span><span class="sub">${mhpEsc(taken ? t[`st_${s.status}`] || "" : mhpFill(t.episodes_n, { n: s.episodes }))}</span></label>`;
        })
        .join("")}</div><p class="text">${mhpEsc(det.seasons?.length ? "" : t.all_seasons)}</p></div>`;
    }
    let advanced = "";
    if (can && this._admin() && !requested && x.status !== "available") {
      const o = det.options;
      if (!o) advanced = `<button type="button" class="btn disclose" data-act="advanced" aria-expanded="false">${mhpEsc(t.advanced)}${mhpIcon("down")}</button>`;
      else if (o.loading) advanced = `<p class="text">${mhpEsc(t.loading)}</p>`;
      else if (o.servers?.length) {
        const pick = det.pick || {};
        const server = o.servers.find((s) => s.id === pick.server_id) || o.servers.find((s) => s.default) || o.servers[0];
        const sel = (k, label, items, val) => `<label class="field">${mhpEsc(label)}<select class="sel" data-pick="${k}"><option value="">${mhpEsc(t.default)}</option>${items.map((i) => `<option value="${mhpEsc(i.v)}"${String(val ?? "") === String(i.v) ? " selected" : ""}>${mhpEsc(i.l)}</option>`).join("")}</select></label>`;
        advanced = `<div class="block adv">${sel("server_id", t.server, o.servers.map((s) => ({ v: s.id, l: s.name + (s.is4k ? " (4K)" : "") })), pick.server_id)}
          ${sel("profile_id", t.quality, (server?.profiles || []).map((p) => ({ v: p.id, l: p.name })), pick.profile_id)}
          ${sel("root_folder", t.folder, (server?.folders || []).map((f) => ({ v: f.path, l: mhpFolderLabel(f, t) })), pick.root_folder)}
          <label class="check"><input type="checkbox" data-pick="is_4k"${pick.is_4k ? " checked" : ""}>${mhpEsc(t.request_4k)}</label></div>`;
      }
    }
    let action = this._tag(x.status, t);
    if (requested) action = this._tag(this._done[key] && x.status === "unknown" ? "pending" : x.status, t);
    else if (x.blocked) action = ""; // said in place of the title
    else if (this._data?.needs_account && x.status !== "available") action = `<p class="text">${mhpEsc(t.no_account)}</p>`;
    else if (can && x.status !== "available" && !(det.type === "tv" && x.seasons?.length && !open.length))
      action = `<button type="button" class="btn primary big${busy ? " spin" : ""}" data-act="request"${busy ? " disabled" : ""}>${mhpIcon("plus")}${mhpEsc(busy ? t.requesting : t.request)}</button>`;
    return `<div class="scrim${enter}"></div><aside class="drawer${enter}" role="dialog" aria-modal="true" aria-label="${mhpEsc(x.title || (x.blocked ? t.blocked : ""))}">
      <div class="hero"${back ? ` style="background-image:url('${mhpEsc(back)}')"` : ""}>${head}</div>
      <div class="dhead">${this._art(x, "w342", "art big")}<div class="dtxt"><h1>${mhpEsc(x.title || (x.blocked ? t.blocked : ""))}</h1><span class="sub">${mhpEsc(meta)}</span>${rating}</div></div>
      ${mhxMakers(x, det.type, t)}
      ${x.tagline ? `<p class="tagline">${mhpEsc(x.tagline)}</p>` : ""}
      ${genres ? `<div class="chips">${genres}</div>` : ""}
      <p class="overview">${mhpEsc(x.overview)}</p>
      ${mhxMediaLink(x, this._data?.services, t)}
      ${/^https?:\/\//i.test(x.trailer || "") ? `<a class="btn link" href="${mhpEsc(x.trailer)}" target="_blank" rel="noopener noreferrer">${mhpIcon("open")}${mhpEsc(t.trailer)}</a>` : ""}
      ${x.players?.length && !x.blocked && ["available", "partial"].includes(x.status) ? `<div class="actions">
        <select class="sel" data-player-target="1" aria-label="${mhpEsc(t.play_on)}"><option value="">${mhpEsc(t.play_on)}</option>
        ${x.players.map((p) => `<option value="${mhpEsc(p.entity_id)}"${det.player === p.entity_id ? " selected" : ""}>${mhpEsc(p.name)}</option>`).join("")}</select>
        <button type="button" class="btn" data-act="play-title"${!det.player || this._busy.has("play-title") ? " disabled" : ""}>${mhpEsc(t.play_title)}</button></div>` : ""}
      ${cast}
      ${can && !requested ? seasons : ""}${advanced}
      <div class="dact">${mhxReport(det, t)}<span class="grow"></span>${action}</div>
      ${det.collection?.parts?.length > 1 ? `<div class="block">${det.collection.name ? `<h3>${mhpEsc(det.collection.name)}</h3>` : ""}<div class="strip small" data-row="collection">${det.collection.parts.map((i) => this._poster(i, t)).join("")}</div></div>` : ""}
      ${det.related?.length ? `<div class="block"><h3>${mhpEsc(t.similar)}</h3><div class="strip small" data-row="related">${det.related.map((i) => this._poster(i, t)).join("")}</div></div>` : ""}
    </aside>`;
  }
}

MediaHubPanel.version = MEDIA_HUB_PANEL_VERSION;
mediaHubPhoneWatch(MediaHubPanel, (panel) => panel._data?.phone_header);
if (!customElements.get("media-hub-panel")) customElements.define("media-hub-panel", MediaHubPanel);
