import { MHP_APPS, mhpEp, mhpEsc, mhpHue, mhpIcon, mhpImage } from "./base.js";

// A date as the apps give it: a moment ("2026-12-13T21:00:00Z"), or a day alone ("2026-12-13", Radarr's all-day
// releases), which is that day in the local time zone — not midnight UTC, which is another day or 01:00 elsewhere.
const MHP_DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
export const mhpDate = (s) => {
  const m = MHP_DAY.exec(String(s ?? ""));
  return m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : new Date(s);
};
// Whether a date has a time of day worth showing (a day alone, or a midnight in the source, has none).
const mhpHasTime = (s) => !!s && !MHP_DAY.test(s) && !/T00:00(:00)?(\.0+)?(Z|[+-]\d{2}:?\d{2})?$/.test(s);
// The days between two dates' local midnights (0: same day).
export const mhpDayDiff = (a, b) => Math.round((mhpDate(a).setHours(0, 0, 0, 0) - mhpDate(b).setHours(0, 0, 0, 0)) / 86400000);
const mhpFormats = new Map();
export const mhpFmt = (lang, opts) => {
  const key = `${lang}|${JSON.stringify(opts)}`;
  if (!mhpFormats.has(key)) {
    try {
      mhpFormats.set(key, new Intl.DateTimeFormat(lang, opts));
    } catch (_err) {
      mhpFormats.set(key, new Intl.DateTimeFormat("en", opts));
    }
  }
  return mhpFormats.get(key);
};

const mhcViews = ["month", "week", "agenda"];
const mhcApps = ["radarr", "sonarr", "lidarr"];
const mhcDay = (value) => mhpDate(value).setHours(0, 0, 0, 0);
// Use calendar days, not 24-hour increments, across daylight saving changes.
const mhcShift = (day, offset) => {
  const date = new Date(day);
  return date.setDate(date.getDate() + offset);
};
const mhcMonth = (day, delta = 0) => {
  const date = new Date(day);
  return new Date(date.getFullYear(), date.getMonth() + delta, 1).getTime();
};

function mhcState(panel) {
  const key = `media-hub:calendar:${panel._hass?.user?.id || "local"}`;
  if (panel._cal?.key === key) return panel._cal;
  let view = panel._narrow || globalThis.matchMedia?.("(max-width: 700px)")?.matches ? "week" : "month";
  try {
    const saved = localStorage.getItem(key);
    if (mhcViews.includes(saved)) view = saved;
  } catch (_err) {
    // Storage can be disabled in an embedded browser.
  }
  panel._cal = { key, view, app: "", selected: null };
  return panel._cal;
}

export function mhpCalendarClick(panel, value) {
  const state = mhcState(panel);
  if (mhcViews.includes(value)) {
    state.view = value;
    try {
      localStorage.setItem(state.key, value);
    } catch (_err) {
      // The in-memory choice still works.
    }
  } else if (value === "all" || mhcApps.includes(value)) {
    state.app = value === "all" ? "" : value;
    // Filtering must not move the user back to an earlier week.
  } else if (value === "today") state.selected = state.today;
  else if (value === "prev" || value === "next" || value === "jump") state.selected = state[value];
  else if (Number.isFinite(Number(value))) state.selected = Number(value);
}

// Reconcile numbered sequels without dropping the number or the subtitle.
const mhcParts = ["one", "two", "three", "four", "five", "six"];
const mhcFrench = ["premiere", "deuxieme", "troisieme", "quatrieme", "cinquieme", "sixieme"];
const mhcRoman = ["i", "ii", "iii", "iv", "v", "vi"];
function mhcTitle(s) {
  const words = String(s || "").normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim().split(" ");
  const last = words.at(-1);
  const before = words.at(-2);
  if (before === "part") {
    const n = Math.max(mhcParts.indexOf(last), mhcRoman.indexOf(last));
    if (n >= 0) words[words.length - 1] = String(n + 1);
  } else if (last === "partie" && mhcFrench.includes(before)) {
    words.splice(-2, 2, "part", String(mhcFrench.indexOf(before) + 1));
  }
  return words.join("");
}

function mhcMatch(rows, query) {
  let matches = rows.filter((r) => {
    if (r.type !== query.type || !mhpImage(r.poster, "w185")) return false;
    if (query.id) return Number(r.tmdb_id ?? r.id) === query.id;
    return (!query.year || Number(r.year) === query.year) &&
      [r.title, r.originalTitle, r.originalName, r.original_title].some((s) => s && mhcTitle(s) === query.title);
  });
  if (!query.id && !query.year && query.release && matches.some((r) => Number(r.year) === query.release)) {
    matches = matches.filter((r) => Number(r.year) === query.release);
  }
  const ids = new Set(matches.map((r) => r.tmdb_id ?? r.id).filter(Boolean));
  if (ids.size > 1) return null;
  const paths = new Set(matches.map((r) => r.poster));
  return paths.size === 1
    ? { path: matches[0].poster, id: ids.size === 1 ? Number([...ids][0]) : null, type: query.type }
    : null;
}

// Only queue missing posters used by this view. Never send album titles to Seerr.
function mhcPosters(d, state, lang, rows) {
  if (state.lang !== lang) {
    state.lang = lang;
    state.cache = new Map();
  }
  const cache = state.cache;
  for (const [key, entry] of cache) {
    if (entry.until <= Date.now()) cache.delete(key);
  }
  state.queue = new Map();
  const known = (d.requests || []).map((r) => ({ ...r, id: r.tmdb_id }));
  for (const list of Object.values(rows || {})) {
    if (Array.isArray(list)) known.push(...list);
  }
  return (item) => {
    const type = item.app === "sonarr" ? "tv" : item.app === "radarr" ? "movie" : "";
    const id = Number(item.tmdb_id ?? item.tmdbId) || null;
    if (item.poster) return { path: item.poster, id, type };
    if (!type || !item.title) return null;
    const query = item.title.replace(/\s*\((\d{4})\)\s*$/, "").trim();
    const year = Number(item.year || item.title.match(/\((\d{4})\)\s*$/)?.[1]) || null;
    const title = mhcTitle(query);
    const release = type === "movie" && item.date ? mhpDate(item.date).getFullYear() : null;
    const lookup = { type, title, year, release, id, query };
    const key = `${type}:${id}:${year}:${release}:${title}`;
    const match = mhcMatch(known, lookup);
    if (match) return match;
    const saved = cache.get(key);
    if (saved && saved.until > Date.now()) {
      return saved.path ? { path: saved.path, id: saved.id || null, type: saved.type || type } : null;
    }
    if (title && query.length <= 100 && d.seerr?.configured && d.seerr.ok !== false && d.age_limit == null &&
        state.queue.size + cache.size < 128) {
      state.queue.set(key, lookup);
    }
    return null;
  };
}

async function mhcLoadArt(panel, state) {
  if (state.loading || !state.queue.size) return;
  state.loading = true;
  const { cache, lang } = state;
  try {
    while (state.queue.size && panel._tab === "calendar" && panel.isConnected && panel._cal === state && state.cache === cache) {
      const batch = [...state.queue].slice(0, 2);
      await Promise.all(batch.map(async ([key, item]) => {
        let match = null;
        let credited = null;
        const attempts = [...new Set([lang, "en"])].map((language) => [item.query, language]);
        const clean = item.query.replace(/[^\p{L}\p{M}\p{N}]+/gu, " ").trim();
        if (clean && clean !== item.query) attempts.push([clean, "en"]);
        // Some TV listings credit the author, e.g. "Anne Rice’s Mayfair Witches".
        const short = item.type === "tv" && !item.id && item.query.match(/^\p{L}+\s+\p{L}+['’]s\s+(\S+(?:\s+\S+)+)$/iu)?.[1];
        for (const [query, language] of attempts) {
          if (!panel.isConnected || panel._tab !== "calendar" || panel._cal !== state || state.cache !== cache) return;
          try {
            const result = await panel._hass.callWS({ type: "media_hub/search", query, language });
            match = mhcMatch(result.results || [], item);
            if (match) break;
            if (short && language === "en") credited ??= mhcMatch(result.results || [], { ...item, title: mhcTitle(short) });
          } catch (err) {
            // A refused search leaves the other attempts; without any answer from Seerr, they would only time out too.
            if (!/\bHTTP \d{3}\b/.test(err?.message)) break;
          }
        }
        // The title without its author is a guess: good for a poster, not to open (and request) a page.
        if (!match && credited) match = { ...credited, id: null };
        cache.set(key, {
          path: match?.path || null,
          id: match?.id || null,
          type: match?.type || item.type,
          until: Date.now() + (match ? 3600000 : 300000),
        });
        if (state.cache === cache) state.queue.delete(key);
      }));
      if (panel.isConnected && panel._tab === "calendar" && panel._cal === state && state.cache === cache) panel._render();
    }
  } finally {
    state.loading = false;
    if (state.cache !== cache && panel._cal === state) void mhcLoadArt(panel, state);
  }
}

function mhcArt(item, posters) {
  const title = item.title || "";
  const path = posters(item)?.path || null;
  const src = mhpImage(path, "w185");
  const [a, b] = mhpHue(title);
  const icon = item.app === "sonarr" ? "tv" : item.app === "lidarr" ? "play" : "movie";
  return `<span class="thumb" aria-hidden="true" style="--a:${a};--b:${b}"><span class="cal-placeholder">${mhpIcon(icon)}<span>${mhpEsc(title)}</span></span>${
    src ? `<img src="${mhpEsc(src)}" alt="" loading="lazy">` : ""
  }</span>`;
}

const mhcDot = (app) => `<span aria-hidden="true" class="cal-dot ${mhpEsc(app)}"></span>`;
const mhcChip = (value, label, on, icon = "") =>
  `<button type="button" class="chip${on ? " on" : ""}" data-act="calendar" data-value="${value}" aria-pressed="${on}">${icon}${mhpEsc(label)}</button>`;

// Calendar-only updates keep the focused controls and unchanged images mounted.
export function mhpPatchCalendar(body, html) {
  const root = body.firstElementChild;
  if (!root?.classList.contains("cal") || !html.startsWith('<div class="cal">')) return false;
  const draft = document.createElement("template");
  draft.innerHTML = html;
  function sync(node, next) {
    if (node.isEqualNode(next)) return;
    if (node.nodeName !== next.nodeName || node.nodeType !== 1 ||
        node.getAttribute("data-entry") !== next.getAttribute("data-entry")) {
      node.replaceWith(next);
      return;
    }
    for (const attr of node.getAttributeNames()) {
      if (!next.hasAttribute(attr)) node.removeAttribute(attr);
    }
    for (const attr of next.getAttributeNames()) {
      if (node.getAttribute(attr) !== next.getAttribute(attr)) node.setAttribute(attr, next.getAttribute(attr));
    }
    // Filtering only drops or inserts entries. Keep surviving posters in place.
    if (node.classList.contains("list") && next.querySelector("[data-entry]")) {
      const keep = new Set([...next.children].map((row) => row.dataset.entry));
      for (const row of [...node.children]) if (!keep.has(row.dataset.entry)) row.remove();
    }
    const children = [...next.childNodes];
    children.forEach((child, i) => {
      const current = node.childNodes[i];
      if (current?.dataset?.entry && child.dataset?.entry && current.dataset.entry !== child.dataset.entry) {
        node.insertBefore(child, current);
      } else if (current) sync(current, child);
      else node.append(child);
    });
    while (node.childNodes.length > children.length) node.lastChild.remove();
  }
  sync(root, draft.content.firstElementChild);
  return true;
}

function mhcDetails(ctx, day, rows, weekly = false) {
  const { t, lang, posters, today } = ctx;
  const labels = { radarr: t.film, sonarr: t.series, lidarr: t.lib_artist };
  const title = day == null ? t.later : day === today ? t.today : day === mhcShift(today, 1) ? t.tomorrow : ctx.full.format(day);
  const date = ctx.agenda && day != null ? mhpFmt(lang, { weekday: "short", day: "numeric", month: "short" }).format(day) : title;
  const content = rows.map((item) => {
    const time = day != null && mhpHasTime(item.date) ? mhpFmt(lang, { hour: "2-digit", minute: "2-digit" }).format(mhpDate(item.date)) : "";
    const sub = [mhpEp(item.season, item.number), item.episode].filter(Boolean).join(" · ");
    const key = mhpEsc(JSON.stringify([item.app, item.title, item.date, item.season, item.number]));
    const match = item.app !== "lidarr" ? posters(item) : null;
    const open = match?.id && match?.type
      ? ` data-act="open" data-type="${mhpEsc(match.type)}" data-id="${mhpEsc(match.id)}" role="button" tabindex="0"`
      : "";
    const openCls = open ? " cal-open" : "";
    const info = `<span class="txt"><span class="sub">${mhcDot(item.app)} ${mhpEsc(labels[item.app] || MHP_APPS[item.app] || item.app)}</span>
      <span class="nm" title="${mhpEsc(item.title)}">${mhpEsc(item.title)}</span>${sub ? `<span class="sub cal-episode" title="${mhpEsc(sub)}">${mhpEsc(sub)}</span>` : ""}</span>`;
    const clock = `<span class="cell end">${mhpEsc(time)}</span>`;
    if (ctx.agenda) {
      return `<article class="cal-tile card${openCls}" data-entry="${key}"${open}>
        <div class="cal-date"${day === today ? ' aria-current="date"' : ""}><span>${mhpEsc(date)}</span>${clock}</div>
        ${mhcArt(item, posters)}${info}</article>`;
    }
    return `<div class="row cal-event${openCls}" data-entry="${key}"${open}>${mhcArt(item, posters)}${info}${clock}</div>`;
  });
  if (ctx.agenda) return content.join("");
  const available = day == null || (day >= today && day < ctx.end);
  const attrs = weekly ? ` data-day="${day}" data-selected="${day === ctx.selected}" data-empty="${!rows.length}"` : "";
  const heading = weekly ? mhpFmt(lang, { weekday: "short", day: "numeric" }).format(day) : title;
  const empty = weekly ? "—" : mhpEsc(t.nothing_here);
  return `<section class="day card"${attrs}><div class="cal-heading"><h2${weekly && day === today ? ' aria-current="date"' : ""}>${mhpEsc(heading)}</h2>${available ? `<span class="cnt">${rows.length}</span>` : ""}</div>
    <div class="list">${content.join("") || `<span class="empty">${empty}</span>`}</div></section>`;
}

function mhcGrid(ctx, state) {
  const { lang, today, end, groups, full, posters, t } = ctx;
  const { selected, view } = state;
  const week = view === "week";
  const { first, after } = ctx;
  const start = mhcShift(first, -((new Date(first).getDay() + 6) % 7));
  const length = week ? 7 : Math.ceil(mhpDayDiff(after, start) / 7) * 7;
  const weekday = mhpFmt(lang, { weekday: "short" });
  const num = mhpFmt(lang, { day: "numeric" });
  const names = Array.from({ length: 7 }, (_, i) => `<span class="cal-name">${mhpEsc(weekday.format(mhcShift(start, i)))}</span>`);
  const cells = Array.from({ length }, (_, i) => {
    const day = mhcShift(start, i);
    const enabled = day >= today && day < end && (week || (day >= first && day < after));
    const rows = enabled ? groups.get(day) || [] : [];
    const mini = week ? "" : rows.slice(0, 2).map((item) => `<span class="cal-mini">${mhcArt(item, posters)}${mhcDot(item.app)}</span>`).join("");
    const dots = rows.slice(0, 3).map((item) => mhcDot(item.app)).join("");
    const label = [full.format(day), ...rows.map((r) => r.title)].join(" · ");
    const monday = mhcShift(start, Math.floor(i / 7) * 7);
    const compact = !week && (mhcShift(monday, 6) < today || monday >= end);
    return `<button type="button" class="cal-day${compact ? " cal-compact" : ""}" data-act="calendar" data-value="${day}" aria-pressed="${day === selected}"
      aria-label="${mhpEsc(label)}" ${day === today ? 'aria-current="date"' : ""} ${enabled ? "" : "disabled"}>
      <span class="cal-number">${mhpEsc(num.format(day))}</span>
      <span class="cal-minis">${mini}${rows.length > 2 ? `<span class="cal-extra">+${rows.length - 2}</span>` : ""}</span>
      <span class="cal-dots">${dots}</span></button>`;
  });
  const grid = `<div class="cal-grid">${names.join("")}${cells.join("")}</div>`;
  if (week) {
    const sections = names.map((_, i) => {
      const day = mhcShift(start, i);
      return mhcDetails(ctx, day, day >= today && day < end ? groups.get(day) || [] : [], true);
    });
    return `<div class="cal-week">${grid}<div class="cal-days">${sections.join("")}</div></div>`;
  }
  const next = state.jump;
  const jump = next ? `<button type="button" class="btn" data-act="calendar" data-value="jump">${mhpEsc(t.next)} · ${mhpEsc(full.format(next))}</button>` : "";
  return `<div class="cal-layout">${grid}
    <div class="cal-selection" aria-live="polite">${mhcDetails(ctx, selected, groups.get(selected) || [])}${jump}</div></div>`;
}

export function mhpCalendar(panel, d, t) {
  const state = mhcState(panel);
  const lang = panel._lang();
  const today = mhcDay(d.now || Date.now());
  const end = mhcShift(today, d.days || 14);
  const labels = { radarr: t.films, sonarr: t.series_plural, lidarr: t.lib_artist };
  const groups = new Map();
  const later = [];
  for (const item of d.upcoming || []) {
    if (state.app && item.app !== state.app) continue;
    const day = item.date ? mhcDay(item.date) : NaN;
    if (!Number.isFinite(day)) {
      later.push(item);
      continue;
    }
    if (!groups.has(day)) groups.set(day, []);
    groups.get(day).push(item);
  }
  const days = [...groups.keys()].sort((a, b) => a - b);
  const full = mhpFmt(lang, { weekday: "long", day: "numeric", month: "long" });
  if (state.selected == null || state.selected < today || state.selected >= end) {
    state.selected = days.find((day) => day >= today && day < end) ?? today;
  }
  state.today = today;
  const { selected, view, app } = state;
  const week = view === "week";
  const first = week ? mhcShift(selected, -((new Date(selected).getDay() + 6) % 7)) : mhcMonth(selected);
  const after = week ? mhcShift(first, 7) : mhcMonth(first, 1);
  const agenda = view === "agenda";
  const ctx = { t, lang, today, end, first, after, full, selected, agenda, posters: mhcPosters(d, state, lang, panel._rows), groups };
  state.prev = mhcShift(first, -1);
  state.next = after;
  state.jump = days.find((day) => day > selected && day < end);
  const views = mhcViews.map((v) => mhcChip(v, t[`cal_${v}`], v === view)).join("");
  const filters = mhcChip("all", t.browse_all, !app) + mhcApps.map((k) => mhcChip(k, labels[k], app === k, mhcDot(k))).join("");
  const short = mhpFmt(lang, { day: "numeric", month: "short" });
  const period = mhpFmt(lang, { day: "numeric", month: "short", year: "numeric" });
  const range = (a, b) => period.formatRange ? period.formatRange(a, b) : `${short.format(a)} – ${period.format(b)}`;
  const last = mhcShift(after, -1);
  const month = week
    ? range(first, last)
    : mhpFmt(lang, { month: "long", year: "numeric" }).format(selected);
  const navigation = view === "agenda" ? "" : `<div class="cal-buttons">
    <button class="round sm" type="button" data-act="calendar" data-value="prev" aria-label="${mhpEsc(t.previous)}" ${first <= today ? "disabled" : ""}>‹</button>
    <button class="chip" type="button" data-act="calendar" data-value="today">${mhpEsc(t.today)}</button>
    <button class="round sm" type="button" data-act="calendar" data-value="next" aria-label="${mhpEsc(t.next)}" ${after >= end ? "disabled" : ""}>›</button></div>`;
  const undated = later.length ? mhcDetails(ctx, null, later) : "";
  let content = "";
  if (!agenda) content = mhcGrid(ctx, state) + undated;
  else if (days.length || later.length) {
    const tiles = days.map((day) => mhcDetails(ctx, day, groups.get(day))).join("");
    content = `<div class="cal-agenda list">${tiles}${undated}</div>`;
  }
  void mhcLoadArt(panel, state);
  const heading = agenda ? range(days[0] ?? today, days.at(-1) ?? mhcShift(end, -1)) : month;
  return `<div class="cal"><div class="cal-head"><div class="cal-period"><h2>${mhpEsc(heading)}</h2>${navigation}</div>
    <div class="cal-buttons">${views}</div></div><div class="cal-head"><div class="cal-buttons">${filters}</div>
    ${view === "month" ? `<span class="sub">${mhpEsc(range(today, mhcShift(end, -1)))}</span>` : ""}</div>
    ${content || `<div class="empty">${mhpEsc(t.nothing_here)}</div>`}</div>`;
}
