import assert from "node:assert/strict";
import { test } from "node:test";
import { mhpCalendar, mhpCalendarClick, mhpDayDiff } from "../src/media-hub-panel/calendar.js";
import en from "../src/media-hub-panel/i18n/en.js";

test("look up a series once for repeated episodes and disambiguate by year", async () => {
  const calls = [];
  const panel = {
    _lang: () => "en", _tab: "calendar", isConnected: true, _render() {},
    _hass: { async callWS(msg) {
      calls.push(msg.query);
      return { results: [1990, 2026].map((year) => ({ type: "tv", title: "City", year, poster: `/city${year}.jpg` })) };
    } },
  };
  const data = { now: "2026-12-29", seerr: { configured: true },
    upcoming: [1, 2].map((number) => ({ app: "sonarr", title: "City (2026)", number, date: "2026-12-29" })) };
  mhpCalendar(panel, data, en);
  await new Promise((resolve) => setImmediate(resolve));
  const html = mhpCalendar(panel, data, en);
  assert.match(html, /city2026.jpg/);
  assert.doesNotMatch(html, /city1990.jpg/);
  assert.deepEqual(calls, ["City"]);
});

test("retry a failed localized lookup and match punctuation and author variants", async () => {
  const calls = [];
  const panel = {
    _lang: () => "fr", _tab: "calendar", isConnected: true, _render() {},
    _hass: { async callWS({ query, language }) {
      calls.push([query, language]);
      if (language === "fr") throw new Error("HTTP 500");
      const dexter = query === "Dexter: Resurrection";
      return { results: [{ type: "tv", title: dexter ? "Dexter: Resurrection" : "Mayfair Witches",
        id: dexter ? 259909 : 207863, poster: dexter ? "/dexter.jpg" : "/mayfair.jpg" }] };
    } },
  };
  const data = { now: "2026-12-29", seerr: { configured: true },
    upcoming: ["Dexter: Resurrection", "Anne Rice’s Mayfair Witches"].map((title) =>
      ({ app: "sonarr", title, date: "2026-12-29" })) };
  mhpCalendar(panel, data, en);
  await new Promise((resolve) => setImmediate(resolve));
  const html = mhpCalendar(panel, data, en);
  assert.match(html, /dexter\.jpg/);
  assert.match(html, /mayfair\.jpg/);
  assert.match(html, /data-act="open" data-type="tv" data-id="259909"/);
  // The title without its author is a guess: a poster, no page to open.
  assert.doesNotMatch(html, /data-id="207863"/);
  assert.deepEqual(calls.filter(([q]) => q === "Dexter: Resurrection").map(([, lang]) => lang), ["fr", "en"]);
});

async function lookUp(item, callWS) {
  const calls = [];
  const panel = {
    _lang: () => "en", _tab: "calendar", isConnected: true, _render() {},
    _hass: { async callWS(msg) {
      calls.push(msg.query);
      return callWS(msg);
    } },
  };
  const data = { now: "2026-12-29", seerr: { configured: true }, upcoming: [{ app: "sonarr", date: "2026-12-29", ...item }] };
  mhpCalendar(panel, data, en);
  await new Promise((resolve) => setImmediate(resolve));
  return { calls, html: mhpCalendar(panel, data, en) };
}

test("search the title as it is written, then without its punctuation", async () => {
  const { calls } = await lookUp({ title: "S.W.A.T." }, () => ({ results: [] }));
  assert.deepEqual(calls, ["S.W.A.T.", "S W A T"]);
});

test("without any answer from Seerr, the other attempts are not made", async () => {
  const { calls } = await lookUp({ title: "S.W.A.T." }, () => {
    throw new Error("TimeoutError");
  });
  assert.deepEqual(calls, ["S.W.A.T."]);
});

test("the title without its author: not when ambiguous, nor with a TMDB id, and after the full title", async () => {
  const row = (id, title = "Mayfair Witches") => ({ type: "tv", title, id, poster: `/poster${id}.jpg` });
  const title = "Anne Rice’s Mayfair Witches";
  const ambiguous = await lookUp({ title }, () => ({ results: [row(1), row(2)] }));
  assert.doesNotMatch(ambiguous.html, /<img/);
  const known = await lookUp({ title, tmdb_id: 3 }, () => ({ results: [row(1)] }));
  assert.doesNotMatch(known.html, /<img/);
  const full = await lookUp({ title }, ({ query }) => ({ results: [query.includes("’") ? row(1) : row(2, title)] }));
  assert.match(full.html, /poster2\.jpg/);
  assert.match(full.html, /data-id="2"/);
});

function calendar(upcoming, requests = []) {
  const panel = { _lang: () => "en" };
  const data = { now: "2026-12-29", days: 7, upcoming, requests };
  const show = (value) => {
    if (value) mhpCalendarClick(panel, value);
    return mhpCalendar(panel, data, en);
  };
  show();
  show("month");
  return show;
}

test("cross the year within the fetched window and return to today", () => {
  const show = calendar([{ app: "radarr", date: "2027-01-02", title: "Day alone" }]);
  assert.match(show(), /Saturday, January 2/);
  assert.match(show(), /class="cell end"><\/span>/);
  assert.match(show(), /data-value="next"[^>]+disabled/);
  assert.match(show("today"), /December 2026/);
  assert.match(show(), /data-value="prev"[^>]+disabled/);
  assert.match(show("jump"), /January 2027/);
  assert.equal(show("week").match(/class="cal-day"/g).length, 7);
  assert.equal(mhpDayDiff("2026-03-30", "2026-03-28"), 2);
});

test("week shows every release in the week and filtering preserves the period", () => {
  const show = calendar([
    { app: "sonarr", date: "2026-12-29", title: "First" },
    { app: "radarr", date: "2027-01-03", title: "Sunday" },
    { app: "sonarr", date: "2027-01-04", title: "Next Monday" },
  ]);
  const week = show("week");
  assert.equal(week.match(/data-day="/g).length, 7);
  assert.match(week, /First.*Sunday/s);
  assert.doesNotMatch(week, /Next Monday|data-value="jump"/);
  assert.match(show("next"), /Next Monday/);
  assert.doesNotMatch(show("sonarr"), /First/);
  const agenda = show("agenda");
  assert.match(agenda, /First.*Next Monday/s);
  assert.equal(agenda.match(/class="cal-date"/g).length, 2);
  assert.match(agenda, /Tue, Dec 29.*Mon, Jan 4/s);
});

test("the 90th day is selectable across a year boundary, but not the 91st", () => {
  const panel = { _lang: () => "en" };
  const data = { now: "2026-12-14", days: 90, upcoming: [
    { app: "radarr", title: "Opening", date: "2026-12-14" },
    { app: "radarr", title: "Final", date: "2027-03-13" },
  ] };
  mhpCalendar(panel, data, en);
  mhpCalendarClick(panel, "month");
  mhpCalendar(panel, data, en);
  mhpCalendarClick(panel, "jump");
  const html = mhpCalendar(panel, data, en);
  assert.match(html, /March 2027/);
  assert.match(html, /Saturday, March 13 · Final/);
  assert.match(html, /Sunday, March 14"\s+disabled/);
  assert.match(html, /data-value="next"[^>]+disabled/);
});

test("filters preserve undated entries and escape titles", () => {
  const show = calendar([
    { app: "sonarr", date: "2026-12-29", title: "Series A", season: 2, number: 5 },
    { app: "lidarr", title: "<album>" },
  ]);
  assert.match(show(), /S02E05/);
  assert.doesNotMatch(show("lidarr"), /Series A/);
  assert.match(show("agenda"), /Later.*&lt;album&gt;/s);
  assert.match(show("all"), /Series A/);
});

test("posters use the proxy and ambiguous titles fall back to a labelled icon", () => {
  const films = [{ app: "radarr", date: "2026-12-30", title: "City" }];
  const requests = [
    { title: "City", type: "tv", poster: "/series01.jpg" },
    { title: "City", type: "movie", poster: "/poster01.jpg" },
  ];
  const show = calendar(films, requests);
  assert.match(show(), /\/api\/media_hub\/image\/w185\/poster01.jpg/);
  assert.doesNotMatch(show(), /series01/);
  requests.push({ title: "City", type: "movie", poster: "/poster02.jpg" });
  assert.doesNotMatch(show(), /<img/);
  assert.match(show(), /class="cal-placeholder"><svg.*?<\/svg><span>City<\/span>/);
});

test("reuse localized home artwork without confusing sequels", () => {
  const panel = { _lang: () => "fr", _rows: { movies: [2, 3].map((n) => ({
    id: n, type: "movie", title: `City : ${n === 2 ? "Deuxième" : "Troisième"} partie`, poster: `/poster0${n}.jpg`,
  })) } };
  const html = mhpCalendar(panel, { now: "2026-12-29", upcoming: [
    { app: "radarr", title: "City: Part Three", date: "2026-12-29" },
  ] }, en);
  assert.match(html, /poster03.jpg/);
  assert.doesNotMatch(html, /poster02.jpg/);
});

test("matched calendar releases expose data-act=open with unambiguous TMDB id", () => {
  const show = calendar(
    [
      { app: "radarr", date: "2026-12-29", title: "Glass Garden" },
      { app: "radarr", date: "2026-12-29", title: "Ambiguous" },
      { app: "lidarr", date: "2026-12-29", title: "Album" },
    ],
    [
      { tmdb_id: 603, type: "movie", title: "Glass Garden", poster: "/glass01.jpg" },
      { tmdb_id: 1, type: "movie", title: "Ambiguous", poster: "/ambig01.jpg" },
      { tmdb_id: 2, type: "movie", title: "Ambiguous", poster: "/ambig02.jpg" },
    ],
  );
  const html = show();
  assert.match(html, /cal-open[^>]*data-act="open" data-type="movie" data-id="603"/);
  assert.doesNotMatch(html, /data-id="1"|data-id="2"/);
  assert.equal((html.match(/data-act="open"/g) || []).length, 1);
});
