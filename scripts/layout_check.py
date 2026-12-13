"""Layout regression check of the panel: a state update must not rebuild it.

Mounts the panel in Chromium, pushes Home Assistant updates and fails when:
- the panel's DOM changes on an update of an entity it does not follow;
- the search field loses its focus (or what is typed in it) while the results come in;
- a data refresh drops the focus of a Settings field being edited.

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
  const answer = async (m) => {
    if (m.type === 'media_hub/home') return { recent: [item(1), item(2)], trending: [item(3)] };
    if (m.type === 'media_hub/search') { await wait(20); return { results: [item(7), item(8)] }; }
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
  return { unrelated, searchKept, focusKept, saveEnabled };
}
"""


def main() -> int:
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
        page = browser.new_page()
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
    for error in errors:
        print(f"::error::{error}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
