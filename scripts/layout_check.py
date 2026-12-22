"""Layout regression check of the panel: a state update must not rebuild it.

Mounts the panel in Chromium, pushes Home Assistant updates and fails when:
- the panel's DOM changes on an update of an entity it does not follow;
- the search field loses its focus (or what is typed in it) while the results come in;
- a data refresh drops the focus of a Settings field being edited;
- a refresh that changes a stream's progress throws a carousel back to its start;
- ticking a season in a title's page scrolls the drawer back to its top;
- an update moves the caret of a report being written, or closes a list being picked from;
- a failed save drops the changes made in Settings;
- the browser's Back does not close a title's page or loses the place in the one it returns to, or a link to a title
  does not open it;
- a title's page does not list its whole cast, its genre does not open Home on it, or a person found has no page;
- a release given as a day alone (Radarr's "2026-12-13") shows a time or lands on another day.

Usage: python scripts/layout_check.py  (needs `pip install playwright` and `playwright install chromium`;
CHROMIUM_PATH=/path/to/chrome to use another browser). Run by the Screenshots workflow.
"""

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

FRONTEND = Path(__file__).resolve().parent.parent / "custom_components/media_hub/frontend"

PROBE = """
async () => {
  const frames = (n) => new Promise((r) => { const f = (k) => (k ? requestAnimationFrame(() => f(k - 1)) : r()); f(n); });
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const id = 'sensor.media_hub_pending_requests';
  const data = { version: 'x', stamp: 'a', admin: true, can_request: true, days: 14, counts: { streams: 0, pending: 0, downloads: 0 },
    seerr: { configured: true, ok: true }, streams: { sessions: [], tautulli: null, users: [] }, upcoming: [],
    downloads: { items: [], speeds: [], counts: [] }, requests: [], disks: [], libraries: [], services: [],
    options: { requests_for: 'everyone', upcoming_days: 14, users: {} } };
  const item = (n) => ({ id: n, type: 'movie', title: 'Title ' + n, year: 2025, poster: null, status: 'unknown' });
  const many = (from) => Array.from({ length: 20 }, (_, i) => item(from + i));
  const day = new Date(); day.setDate(day.getDate() + 2);
  const iso = `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
  data.upcoming = [{ app: 'radarr', kind: 'upcoming', title: 'Day alone', episode: '', season: null, number: null, date: iso, progress: null, status: '', eta: null }];
  const session = (p) => ({ player: 'media_player.tv', app: 'jellyfin', title: 'Film', episode: '', season: null, number: null, device: 'TV', paused: false, progress: p, controls: true });
  data.streams = { sessions: [session(10)], tautulli: null, users: [] };
  const detail = { id: 9, type: 'tv', title: 'Series', year: 2025, poster: null, backdrop: null, overview: 'x '.repeat(400), rating: 7, status: 'unknown',
    genres: [{ id: 18, name: 'Drama' }, { id: 35, name: 'Comedy' }], makers: [{ id: 21, name: 'Ada Finch' }],
    cast: Array.from({ length: 12 }, (_, i) => ({ id: 100 + i, name: 'Actor ' + i, character: 'Role', photo: null })), trailer: null, runtime: 40, tagline: '', requested: [],
    seasons: Array.from({ length: 12 }, (_, i) => ({ number: i + 1, name: 'Season ' + (i + 1), episodes: 8, status: 'unknown' })) };
  const answer = async (m) => {
    if (m.type === 'media_hub/home') return { recent: many(1), trending: many(30) };
    if (m.type === 'media_hub/details') return structuredClone(detail);
    if (m.type === 'media_hub/person') return { id: m.person_id, name: 'Robin Vale', biography: 'b '.repeat(900), titles: many(50) };
    if (m.type === 'media_hub/search') { await wait(20); return { results: [item(7), item(8)], people: [{ id: 7, name: 'Robin Vale', photo: null, known_for: [] }] }; }
    if (m.type === 'media_hub/browse') return { results: [item(m.genre)], more: false };
    if (m.type === 'media_hub/users') return { ha: [{ id: 'u1', name: 'Sam' }], seerr: [{ id: 3, name: 'Sam' }] };
    return structuredClone(data);
  };
  let hass = { language: 'en', locale: { language: 'en' }, themes: { darkMode: false }, user: { is_admin: true }, callWS: answer,
    states: { [id]: { entity_id: id, state: '0', attributes: { media_hub: true, stamp: 'a' } }, 'sensor.other': { state: '0', attributes: {} } } };
  history.replaceState(null, '', '/media-hub?tab=home');
  const el = document.createElement('media-hub-panel');
  el.hass = hass;
  document.body.appendChild(el);
  await wait(60);
  await frames(2);
  let mutations = 0;
  const mo = new MutationObserver((list) => (mutations += list.length));
  mo.observe(el.shadowRoot, { subtree: true, childList: true, attributes: true, characterData: true });
  for (let i = 0; i < 10; i++) {
    hass = { ...hass, states: { ...hass.states, 'sensor.other': { state: String(i), attributes: {} } } };
    el.hass = hass;
    await frames(1);
  }
  const unrelated = mutations + mo.takeRecords().length;
  mo.disconnect();
  // Typing a search: the results come in, the field keeps its focus and its text.
  const q = el.shadowRoot.querySelector('#q');
  q.focus();
  q.value = 'tit';
  q.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  await wait(500);
  await frames(2);
  const searchKept = el.shadowRoot.activeElement === q && q.isConnected && q.value === 'tit' && !!el.shadowRoot.querySelector('.grid .poster');
  // A Settings field being edited, then the hub's stamp changes: the data is fetched again, the field keeps its focus.
  el._setTab('settings');
  await wait(60);
  const days = el.shadowRoot.querySelector('input[data-opt="upcoming_days"]');
  days.focus();
  days.value = '21';
  days.dispatchEvent(new Event('change', { bubbles: true }));
  hass = { ...hass, states: { ...hass.states, [id]: { ...hass.states[id], attributes: { media_hub: true, stamp: 'b' } } } };
  el.hass = hass;
  await wait(60);
  await frames(2);
  const focusKept = el.shadowRoot.activeElement === days && days.isConnected;
  const saveEnabled = !el.shadowRoot.querySelector('[data-act="save"]').disabled;
  // A carousel scrolled, then a refresh with a stream further on: the carousel stays where it was.
  el._setTab('home');
  el._search('');
  await wait(60);
  const strip = () => el.shadowRoot.querySelector('.strip[data-row="recent"]');
  strip().scrollLeft = 300;
  await frames(2);
  const before = Math.round(strip().scrollLeft); // where scroll snapping left it
  data.streams = { sessions: [session(40)], tautulli: null, users: [] };
  hass = { ...hass, states: { ...hass.states, [id]: { ...hass.states[id], attributes: { media_hub: true, stamp: 'c' } } } };
  el.hass = hass;
  await wait(80);
  await frames(2);
  const stripKept = before > 0 && Math.round(strip().scrollLeft) === before && el.shadowRoot.querySelector('.session .prog > span').style.width === '40%';
  // A title's page scrolled down, a season ticked: the drawer stays where it was.
  await el._open('tv', 9);
  await frames(1);
  const drawer = () => el.shadowRoot.querySelector('.drawer');
  drawer().scrollTop = 200;
  const box = el.shadowRoot.querySelector('input[data-season="10"]');
  box.checked = true;
  box.dispatchEvent(new Event('change', { bubbles: true }));
  await frames(1);
  const drawerKept = drawer().scrollTop === 200 && el.shadowRoot.querySelector('input[data-season="10"]').checked;
  // A report being written: a redraw of the drawer keeps the caret where it was.
  el._detail.data.media_id = 31;
  el._detail.report = { kind: 'video', message: '' };
  el._render();
  const area = () => el.shadowRoot.querySelector('textarea[data-report="message"]');
  area().focus();
  area().value = 'No sound at all';
  area().dispatchEvent(new Event('input', { bubbles: true }));
  area().setSelectionRange(3, 3);
  el._render();
  const caretKept = el.shadowRoot.activeElement === area() && area().value === 'No sound at all' && area().selectionStart === 3;
  el._detail = null;
  // A list being picked from: an update leaves it, the next one after the choice redraws.
  el._setTab('home');
  el._render();
  const list = el.shadowRoot.querySelector('select.sel');
  list.focus();
  list.dispatchEvent(new Event('pointerdown', { bubbles: true }));
  data.streams = { sessions: [session(60)], tautulli: null, users: [] };
  await el._load();
  const left = list.isConnected;
  list.dispatchEvent(new Event('focusout', { bubbles: true }));
  await el._load();
  const listKept = left && !list.isConnected;
  // A save that fails: the changes stay in the form.
  el._setTab('settings');
  el._draft = { upcoming_days: 33 };
  el._render();
  hass = { ...hass, callWS: async (m) => { if (m.type === 'media_hub/save') throw new Error('no'); return answer(m); } };
  el.hass = hass;
  el.shadowRoot.querySelector('[data-act="save"]').click();
  await wait(40);
  const draftKept = el._draft.upcoming_days === 33 && el.shadowRoot.querySelector('input[data-opt="upcoming_days"]').value === '33';
  // The pages of the drawer in the browser's history: title, person, Back (where it was), close, then a link.
  el._setTab('home');
  el._closeDetail();
  await wait(60);
  const params = () => new URLSearchParams(location.search);
  await el._open('tv', 9);
  const opened = params().get('title') === 'tv-9';
  drawer().scrollTop = 150;
  await el._openPerson(7);
  const person = params().get('person') === '7' && !params().has('title') && drawer().scrollTop === 0;
  history.back();
  await wait(60);
  const returned = params().get('title') === 'tv-9' && el._detail?.id === 9 && drawer().scrollTop === 150;
  await el._openPerson(7);
  el._closeDetail();
  await wait(60);
  const closed = !drawer() && !params().has('title') && !params().has('person') && el._depth === 0;
  history.forward();
  await wait(80);
  const forward = el._detail?.id === 9;
  history.back();
  await wait(60);
  const backCloses = !drawer() && params().get('tab') === 'home';
  history.pushState(null, '', '/media-hub?title=movie-9');
  window.dispatchEvent(new Event('location-changed'));
  await wait(60);
  const linked = el._detail?.type === 'movie' && !!drawer() && !el.shadowRoot.querySelector('.drawer [data-act="back"]');
  el._closeDetail();
  await wait(40);
  const cleaned = !params().has('title') && !drawer();
  // Back then close before the browser has gone back: the panel's own entry, not the one before it.
  history.pushState(null, '', '/media-hub?tab=home&own=1');
  await el._open('tv', 9);
  await el._openPerson(7);
  el._back();
  el._closeDetail();
  await wait(100);
  const quickClose = !drawer() && params().get('own') === '1' && !params().has('title') && el._depth === 0;
  // A new panel (a page loaded on a link) opens it too.
  history.replaceState(null, '', '/media-hub?tab=home&person=7');
  const fresh = document.createElement('media-hub-panel');
  fresh.hass = { ...hass, callWS: answer };
  document.body.appendChild(fresh);
  await wait(80);
  const page = fresh.shadowRoot.querySelector('.drawer');
  const loaded = fresh._detail?.personId === 7 && !!page?.querySelector('.dhead.plain') && getComputedStyle(page).flexDirection === 'column' && page.scrollWidth <= page.clientWidth;
  fresh._closeDetail();
  fresh.remove();
  // The whole cast, someone found by the search, and a genre: Home shows its titles, the drawer and the search gone.
  await el._open('tv', 9);
  const few = drawer().querySelectorAll('.cast .person').length;
  drawer().querySelector('[data-act="cast-all"]').click();
  const castAll = few === 8 && drawer().querySelectorAll('.cast .person').length === 12 && !drawer().querySelector('[data-act="cast-all"]');
  drawer().querySelector('[data-act="genre"][data-id="35"]').focus();
  el._detail.castAll = false;
  el._render();
  const genreFocus = el.shadowRoot.activeElement?.dataset.id === '35';
  const maker = drawer().querySelector('.makers .who')?.dataset.id === '21';
  el._closeDetail();
  await wait(60);
  const field = el.shadowRoot.querySelector('#q');
  field.value = 'robin';
  field.dispatchEvent(new Event('input', { bubbles: true, composed: true }));
  await wait(500);
  el.shadowRoot.querySelector('.person').click();
  await wait(60);
  const people = el._detail?.personId === 7 && !drawer().querySelector('[data-act="back"]');
  await el._open('tv', 9, true);
  drawer().querySelector('[data-act="genre"]').click();
  await wait(100);
  const b = el._browse;
  const genre = !drawer() && !params().has('title') && !params().has('person') && el._depth === 0 && el._results === null && b.kind === 'tv' && b.genre === '18'
    && el.shadowRoot.querySelector('.grid .poster')?.dataset.id === '18' && !el.shadowRoot.querySelector('#q')?.value;
  el.shadowRoot.querySelector('[data-act="browse-clear"]').click();
  const nav = { quickClose, genreFocus, castAll, maker, people, genre, opened, person, returned, closed, forward, backCloses, linked, cleaned, loaded };
  // A day alone: on its own day (in two days), without a time.
  el._setTab('calendar');
  await wait(40);
  const heading = el.shadowRoot.querySelector('.day h2').textContent;
  const expected = new Intl.DateTimeFormat('en', { weekday: 'long', day: 'numeric', month: 'long' }).format(day);
  const dayKept = heading === expected && el.shadowRoot.querySelector('.day .cell.end').textContent.trim() === '';
  return { unrelated, searchKept, focusKept, saveEnabled, stripKept, drawerKept, caretKept, listKept, draftKept, dayKept, nav };
}
"""


def main() -> int:
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page(viewport={"width": 1100, "height": 800})
        page.on("pageerror", lambda err: errors.append(f"page error: {err}"))
        # A real origin (not about:blank), so that the panel can keep its tab in the address.
        html = "<!doctype html><body style='margin:0;font-family:sans-serif'></body>"
        page.route("http://ha.test/**", lambda route: route.fulfill(content_type="text/html", body=html))
        page.goto("http://ha.test/media-hub")
        page.add_script_tag(content=(FRONTEND / "media-hub-panel.js").read_text(encoding="utf-8"))
        panel = page.evaluate(PROBE)
        browser.close()
    print(json.dumps(panel))
    if panel["unrelated"]:
        errors.append(f"panel: {panel['unrelated']} DOM mutations on updates of an entity it does not use")
    if not panel["searchKept"]:
        errors.append("panel: the search field lost its focus or its text while the results came in")
    if not panel["focusKept"] or not panel["saveEnabled"]:
        errors.append("panel: a data refresh dropped the field being edited")
    if not panel["stripKept"]:
        errors.append("panel: a refresh threw a carousel back to its start")
    if not panel["drawerKept"]:
        errors.append("panel: ticking a season scrolled the title's page back to its top")
    if not panel["caretKept"]:
        errors.append("panel: an update moved the caret of a report being written")
    if not panel["listKept"]:
        errors.append("panel: an update closed a list being picked from, or never redrew it")
    if not panel["draftKept"]:
        errors.append("panel: a failed save dropped the changes made in Settings")
    if not panel["dayKept"]:
        errors.append("panel: a release given as a day alone showed a time or landed on another day")
    for step, ok in panel["nav"].items():
        if not ok:
            errors.append(f"panel: the drawer and the browser's history disagree ({step})")
    for error in errors:
        print(f"::error::{error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
