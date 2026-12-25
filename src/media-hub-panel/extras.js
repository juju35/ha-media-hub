// ── Extras: browse by genre or platform, a person's page, reporting a problem, the Issues tab, a request's editor ──
import { MHP_APPS, mhpEp, mhpEsc, mhpFill, mhpFolderLabel, mhpHue, mhpIcon, mhpImage } from "./base.js";
import { mhlName } from "./links.js";

// How many of the cast a title's page shows at first.
var MHX_CAST = 8;

// The kinds of problem a title can be reported for (Seerr's issue types).
export var MHP_ISSUE_KINDS = ["video", "audio", "subtitles", "other"];
export var MHP_ISSUE_TONES = { open: "warn", resolved: "ok" };
// The parental limits offered in the Settings tab ("" : none).
export var MHP_AGES = ["", 0, 6, 10, 12, 14, 16, 18];
export var MHP_DECADES = [
  { id: 2020, name: "2020+" },
  { id: 2010, name: "2010–2019" },
  { id: 2000, name: "2000–2009" },
  { id: 1990, name: "1990–1999" },
  { id: 1980, name: "1980–1989" },
  { id: 1970, name: "≤ 1979" },
];
export var MHP_RATINGS = [
  { id: 8, name: "8+" },
  { id: 7, name: "7+" },
  { id: 6, name: "6+" },
];

/** Whether a ranking is one of Seerr's trends (which take no genre nor platform). */
export function mhxTrending(ranking) {
  return ranking === "day" || ranking === "week";
}

export function mhxMediaLink(item, services, t) {
  if (item.blocked || item.status !== "available" || !/^https?:\/\//i.test(item.media_url || "")) return "";
  const players = ["emby", "embymedia", "jellyfin", "plex"];
  const names = new Set((services || []).filter((s) => players.includes(s.domain)).map((s) => MHP_APPS[s.domain]));
  const known = item.media_url.match(/(?:\/\/|[./-])(emby|jellyfin|plex)(?:[.:/-]|$)/i);
  const app = known ? MHP_APPS[known[1].toLowerCase()] : names.size === 1 ? [...names][0] : t.media_server;
  return `<a class="btn link" href="${mhpEsc(item.media_url)}" target="_blank" rel="noopener noreferrer">${mhpIcon("open")}${mhpEsc(mhpFill(t.open_media, { app }))}</a>`;
}

export function mhxVisible(items, browse) {
  return browse.available ? items.filter((item) => item.status === "available") : items;
}

/** The browse bar of the Home tab: all, films or series, a ranking, the filters (a genre, a platform). */
export function mhxBrowseBar(panel, t) {
  const b = panel._browse;
  const f = b.filters[b.kind] || {};
  const active = Boolean(b.selected || b.genre || b.provider || b.decade || b.min_rating);
  const kinds = ["movie", "tv"]
    .map((k) => `<button type="button" class="chip${active && b.kind === k ? " on" : ""}" aria-pressed="${active && b.kind === k}" data-act="browse-kind" data-kind="${k}">${mhpEsc(k === "tv" ? t.series_plural : t.films)}</button>`)
    .join("");
  const options = (items, val, none) =>
    `<option value="">${mhpEsc(none)}</option>${(items || []).map((i) => `<option value="${mhpEsc(i.id)}"${String(val) === String(i.id) ? " selected" : ""}>${mhpEsc(i.name)}</option>`).join("")}`;
  const rankings = [
    ["popular", t.browse_popular], ["day", t.browse_day],
    ["week", t.browse_week], ["rated", t.browse_rated],
    ["recent", t.browse_recent], ["upcoming", t.browse_upcoming],
  ];
  const trending = mhxTrending(b.ranking);
  const dated = b.ranking !== "recent" && b.ranking !== "upcoming";
  const filters = [
    ["genre", f.genres, t.genre, t.all_genres],
    ["provider", f.providers, t.platform, t.all_platforms],
    ...(dated ? [["decade", MHP_DECADES, t.decade, t.all_decades]] : []),
    // Nobody has voted yet for a title not out.
    ...(b.ranking === "upcoming" ? [] : [["min_rating", MHP_RATINGS, t.min_rating, t.all_ratings]]),
  ];
  const available = `<button type="button" class="chip${b.available ? " on" : ""}" data-act="browse-available" aria-pressed="${!!b.available}">${b.available ? "✓ " : ""}${mhpEsc(t.only_available)}</button>`;
  // Nothing to pick from until the titles are there.
  const waiting = panel._surprising || (active ? !b.items || b.loading : !panel._rows);
  const surprise = `<button type="button" class="chip" data-act="browse-surprise"${waiting ? " disabled" : ""}>${mhpIcon("dice")}${mhpEsc(t.surprise)}</button>`;
  const applied = filters.filter(([key]) => b[key]);
  const chips = applied.map(([key, items, label]) => {
    const name = items?.find((i) => String(i.id) === b[key])?.name || label;
    return `<button type="button" class="chip" data-act="browse-remove" data-filter="${key}" aria-label="${mhpEsc(mhpFill(t.browse_remove, { name }))}">${mhpEsc(name)}${mhpIcon("close")}</button>`;
  }).join("");
  return `<div class="browse">
    <div class="browse-kinds">
      <button type="button" class="chip${active ? "" : " on"}" aria-pressed="${!active}" data-act="browse-clear">${mhpEsc(t.browse_all)}</button>${kinds}
    </div>
    <select class="sel" data-browse="ranking" aria-label="${mhpEsc(t.browse_sort)}">
      ${rankings.map(([id, label]) => `<option value="${id}"${b.ranking === id ? " selected" : ""}>${mhpEsc(label)}</option>`).join("")}
    </select>
    ${surprise}
    ${trending ? available : `
      <button type="button" class="chip${b.filtersOpen ? " on" : ""}" data-act="browse-filters" aria-expanded="${!!b.filtersOpen}">${mhpEsc(t.browse_filters)}${applied.length ? `<span class="n">${applied.length}</span>` : ""}<span class="fold${b.filtersOpen ? " open" : ""}">${mhpIcon("down")}</span></button>
      ${b.filtersOpen ? `<div class="browse-filters">${filters.map(([key, items, label, all]) =>
        `<select class="sel" data-browse="${key}" aria-label="${mhpEsc(label)}">${options(items, b[key], all)}</select>`).join("")}${available}</div>` : ""}
      ${b.available && !b.filtersOpen ? available : ""}
      ${chips ? `<div class="browse-filters">${chips}</div>` : ""}`}
  </div>`;
}

/** The results of a browse (a genre and/or a platform), with a button for the next page. */
export function mhxBrowseResults(panel, t) {
  const b = panel._browse;
  if (!b.items) return `<div class="empty">${mhpEsc(t.loading)}</div>`;
  const items = mhxVisible(b.items, b);
  const grid = items.length ? `<div class="grid">${items.map((i) => panel._poster(i, t)).join("")}</div>` : `<div class="empty">${mhpEsc(t.nothing_here)}</div>`;
  return `${grid}
    ${b.more ? `<div class="actions center"><button type="button" class="btn" data-act="browse-more"${b.loading ? " disabled" : ""}>${mhpEsc(b.loading ? t.loading : t.more)}</button></div>` : ""}`;
}

/** A person in a list: portrait, name and a line under it; it opens their page. */
function mhxPersonRow(p, sub) {
  const [a, b] = mhpHue(p.name || "");
  const photo = mhpImage(p.photo, "w185");
  const body = `<span class="avatar" style="--a:${a};--b:${b}"><span class="initial">${mhpEsc((p.name || "?").slice(0, 1))}</span>${photo ? `<img src="${mhpEsc(photo)}" alt="" loading="lazy" decoding="async">` : ""}</span><span class="ptxt"><span class="nm">${mhpEsc(p.name)}</span><span class="sub">${mhpEsc(sub)}</span></span>`;
  return p.id ? `<button type="button" class="person" data-act="person" data-id="${mhpEsc(p.id)}">${body}</button>` : `<span class="person">${body}</span>`;
}

/** A title's cast: the first ones, then everyone. */
export function mhxCast(cast, all, t) {
  if (!cast.length) return "";
  const more = all ? 0 : cast.length - MHX_CAST;
  return `<div class="block"><h3>${mhpEsc(t.cast)}</h3><div class="cast">${(more > 0 ? cast.slice(0, MHX_CAST) : cast).map((c) => mhxPersonRow(c, c.character)).join("")}</div>
    ${more > 0 ? `<button type="button" class="btn link" data-act="cast-all">${mhpEsc(mhpFill(t.show_more, { n: more }))}</button>` : ""}</div>`;
}

/** Who made a title: a film's directors, a series' creators. */
export function mhxMakers(item, type, t) {
  const names = (item.makers || []).map((p) => (p.id ? `<button type="button" class="who" data-act="person" data-id="${mhpEsc(p.id)}">${mhpEsc(p.name)}</button>` : mhpEsc(p.name)));
  return names.length ? `<p class="makers"><span>${mhpEsc(type === "tv" ? t.created_by : t.directed_by)}</span> ${names.join(", ")}</p>` : "";
}

/** The people a search found, above its titles. */
export function mhxPeople(people, t) {
  return people.length ? `<h2>${mhpEsc(t.people)}</h2><div class="cast people">${people.map((p) => mhxPersonRow(p, (p.known_for || []).join(", "))).join("")}</div>` : "";
}

/** A person's page, in the drawer: photo, name, biography, the titles they were in. */
export function mhxPerson(panel, det, t, opening = false) {
  const p = det.person;
  const enter = opening ? " entering" : "";
  const back = det.back ? `<button type="button" class="btn back" data-act="back">${mhpIcon("left")}${mhpEsc(t.back)}</button>` : "";
  const close = `<button type="button" class="round x" data-act="close" aria-label="${mhpEsc(t.close)}">${mhpIcon("close")}</button>`;
  if (!p) return `<div class="scrim${enter}"></div><aside class="drawer${enter}" role="dialog" aria-modal="true">${close}${back}<div class="empty">${mhpEsc(det.error || t.loading)}</div></aside>`;
  const photo = mhpImage(p.photo, "w185");
  return `<div class="scrim${enter}"></div><aside class="drawer${enter}" role="dialog" aria-modal="true" aria-label="${mhpEsc(p.name)}">${close}${back}
    <div class="dhead plain">${photo ? `<span class="art big face"><img src="${mhpEsc(photo)}" alt="" loading="lazy"></span>` : ""}
      <div class="dtxt"><h1>${mhpEsc(p.name)}</h1><span class="sub">${mhpEsc(p.known_for || "")}</span></div></div>
    ${p.biography ? `<p class="overview${det.bioOpen ? "" : " clamp"}" data-act="bio-toggle" role="button" tabindex="0" aria-expanded="${!!det.bioOpen}">${mhpEsc(p.biography)}</p>` : ""}
    <div class="block"><h3>${mhpEsc(t.filmography)}</h3><div class="grid small">${(p.titles || []).map((i) => (i.role ? panel._poster(i, t).replace(/<\/button>\s*$/, `<span class="role">${mhpEsc(i.role)}</span></button>`) : panel._poster(i, t))).join("") || `<p class="text">${mhpEsc(t.nothing_here)}</p>`}</div></div>
  </aside>`;
}

/** Report a problem: a button, then the kind, the episode (series) and a message. */
export function mhxReport(det, t) {
  const r = det.report;
  if (!det.data?.media_id) return "";
  if (!r) return `<button type="button" class="btn link" data-act="report">${mhpIcon("warn")}${mhpEsc(t.report)}</button>`;
  if (r.sent) return `<p class="text ok">${mhpEsc(t.report_sent)}</p>`;
  const kinds = MHP_ISSUE_KINDS.map((k) => `<button type="button" class="chip${r.kind === k ? " on" : ""}" data-act="report-kind" data-kind="${k}">${mhpEsc(t[`issue_${k}`])}</button>`).join("");
  const episode =
    det.type === "tv"
      ? `<div class="grid2"><label class="field">${mhpEsc(t.season)}<input class="num" type="number" min="0" step="1" data-report="season" value="${mhpEsc(r.season ?? "")}" placeholder="0"></label>
         <label class="field">${mhpEsc(t.episode)}<input class="num" type="number" min="0" step="1" data-report="episode" value="${mhpEsc(r.episode ?? "")}" placeholder="0"></label></div>`
      : "";
  return `<div class="block report"><h3>${mhpEsc(t.report)}</h3><div class="chips">${kinds}</div>${episode}
    <textarea class="area" rows="3" data-report="message" placeholder="${mhpEsc(t.report_placeholder)}">${mhpEsc(r.message || "")}</textarea>
    ${r.error ? `<p class="text bad">${mhpEsc(r.error)}</p>` : ""}
    <div class="actions"><button type="button" class="btn" data-act="report-cancel">${mhpEsc(t.cancel)}</button><button type="button" class="btn primary" data-act="report-send">${mhpEsc(t.send)}</button></div></div>`;
}

/** The Issues tab: every reported problem; administrators resolve or reopen them. */
export function mhxIssues(panel, d, t) {
  const list = d.issues || [];
  const admin = panel._admin();
  const lang = panel._lang();
  const chips = ["open", "resolved", "all"]
    .map((f) => {
      const n = f === "all" ? list.length : list.filter((i) => i.status === f).length;
      return `<button type="button" class="chip${panel._issueFilter === f ? " on" : ""}" data-act="issue-filter" data-filter="${f}">${mhpEsc(t[`if_${f}`])}<span class="n">${n}</span></button>`;
    })
    .join("");
  const rows = list
    .filter((i) => panel._issueFilter === "all" || i.status === panel._issueFilter)
    .map((i) => {
      const when = i.created ? new Intl.DateTimeFormat(lang, { day: "numeric", month: "short" }).format(new Date(i.created)) : "";
      const where = i.media_type === "tv" && (i.season || i.episode) ? mhpEp(i.season || 0, i.episode || 0) : "";
      const busy = panel._busy.has(`issue:${i.id}`);
      const end = admin
        ? `<span class="acts">${panel._tag2(i.status, t[`is_${i.status}`], MHP_ISSUE_TONES)}<button type="button" class="btn${i.status === "open" ? " primary" : ""}" data-act="issue-status" data-id="${mhpEsc(i.id)}" data-resolved="${i.status === "open"}"${busy ? " disabled" : ""}>${mhpEsc(i.status === "open" ? t.resolve : t.reopen)}</button></span>`
        : panel._tag2(i.status, t[`is_${i.status}`], MHP_ISSUE_TONES);
      return `<div class="row r-${MHP_ISSUE_TONES[i.status] || "idle"}">
        <button type="button" class="thumb-btn" tabindex="-1" aria-hidden="true" data-act="open" data-type="${mhpEsc(i.media_type)}" data-id="${mhpEsc(i.tmdb_id)}">${panel._art(i, "w185", "thumb")}</button>
        <span class="txt">${mhlName(i.media_type, i.tmdb_id, i.title, `issue-${i.id}`)}<span class="sub">${mhpEsc([t[`issue_${i.type}`], where].filter(Boolean).join(" · "))}</span><span class="sub wrapline">${mhpEsc(i.message)}</span></span>
        <span class="cell">${mhpEsc(i.user)}${when ? ` · ${mhpEsc(when)}` : ""}</span>${end}</div>`;
    })
    .join("");
  return `${panel._seerrNote(d, t)}<div class="chips">${chips}</div><p class="text">${mhpEsc(t.issues_hint)}</p><div class="list">${rows || `<div class="empty">${mhpEsc(t.no_issues)}</div>`}</div>`;
}

/** An administrator's editor of a request, under its row: seasons (series), server, quality profile, root folder. */
export function mhxEditor(panel, ed, t) {
  if (!ed.details || !ed.options) return `<div class="editor"><p class="text">${mhpEsc(t.loading)}</p></div>`;
  const pick = ed.pick;
  const server = (ed.options.servers || []).find((s) => s.id === pick.server_id) || (ed.options.servers || [])[0];
  const sel = (k, label, items, val) =>
    `<label class="field">${mhpEsc(label)}<select class="sel" data-edit="${k}"><option value="">${mhpEsc(t.default)}</option>${items.map((i) => `<option value="${mhpEsc(i.v)}"${String(val ?? "") === String(i.v) ? " selected" : ""}>${mhpEsc(i.l)}</option>`).join("")}</select></label>`;
  const seasons =
    ed.type === "tv"
      ? `<div class="seasons inline">${(ed.details.seasons || [])
          .map((s) => `<label class="season"><input type="checkbox" data-edit-season="${mhpEsc(s.number)}"${(ed.seasons || []).includes(s.number) ? " checked" : ""}><span class="nm">${mhpEsc(mhpFill(t.season_n, { n: s.number }))}</span><span class="sub">${mhpEsc(t[`st_${s.status}`] || "")}</span></label>`)
          .join("")}</div>`
      : "";
  return `<div class="editor">${seasons}<div class="adv">
    ${sel("server_id", t.server, (ed.options.servers || []).map((s) => ({ v: s.id, l: s.name })), pick.server_id)}
    ${sel("profile_id", t.quality, (server?.profiles || []).map((p) => ({ v: p.id, l: p.name })), pick.profile_id)}
    ${sel("root_folder", t.folder, (server?.folders || []).map((f) => ({ v: f.path, l: mhpFolderLabel(f, t) })), pick.root_folder)}</div>
    <div class="actions"><button type="button" class="btn" data-act="edit-cancel">${mhpEsc(t.cancel)}</button><button type="button" class="btn primary" data-act="edit-save">${mhpEsc(t.save)}</button></div></div>`;
}

/** The quota line of the Requests tab ("Films: 3 of 5 left over 7 days"). */
export function mhxQuota(me, t) {
  const q = me?.quota;
  if (!q) return "";
  const line = (kind, label) => {
    const x = q[kind];
    if (!x?.limit) return "";
    return `<span class="chip static${x.restricted ? " t-bad" : ""}">${mhpEsc(label)} <b>${mhpEsc(mhpFill(t.quota_left, { left: x.remaining ?? 0, limit: x.limit, days: x.days || 7 }))}</b></span>`;
  };
  const parts = [line("movie", t.films), line("tv", t.series_plural)].filter(Boolean).join("");
  return parts ? `<div class="chips quota"><span class="sub">${mhpEsc(t.my_quota)}</span>${parts}</div>` : "";
}
