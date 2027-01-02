// ── Styles ──
import { MHP_ACCENT } from "./base.js";

export var MHP_STYLES = `
  :host { display: block; --ok: var(--success-color, #43a047); --warn: var(--warning-color, #ffa600); --bad: var(--error-color, #db4437);
          --idle: var(--secondary-text-color, #727272); --info: #1c7ed6; --play: ${MHP_ACCENT}; --accent: ${MHP_ACCENT}; }
  .page { min-height: 100vh; background: transparent; color: var(--primary-text-color); font-family: var(--paper-font-body1_-_font-family, inherit); }
  .page.tone-play { --c: var(--play); } .page.tone-idle { --c: var(--idle); }
  .page.tone-ok { --c: var(--ok); } .page.tone-warn { --c: var(--warn); } .page.tone-bad { --c: var(--bad); } .page.tone-info { --c: var(--info); }
  /* Illustrated header: 90 px, the open tab's title on the wall, its scene at the right, a 10 px floor (see scene.js). */
  .top { position: relative; height: 90px; overflow: hidden; background: #efe7f8; }
  .night .top { background: #221b36; }
  .scene-box svg { font-family: Roboto, var(--paper-font-body1_-_font-family, sans-serif); }
  .wall { position: absolute; left: 0; top: 0; width: 100%; height: calc(100% - 10px); }
  .ground { position: absolute; left: 0; bottom: 0; width: 100%; height: 62px; }
  .wash { position: absolute; left: 0; top: 0; bottom: 10px; width: min(480px, 100%); background: linear-gradient(90deg, rgba(255,255,255,.62) 65%, rgba(255,255,255,0)); }
  .night .wash { background: linear-gradient(90deg, rgba(14,14,28,.5) 65%, rgba(14,14,28,0)); }
  /* The whole scene, smaller when the room between the title and the buttons is narrower. */
  .scene { position: absolute; overflow: visible; right: calc(136px + var(--ph-r, 0px)); bottom: 10px; height: 80px; width: min(534px, calc(100% - 516px)); }
  @media (max-width: 860px) { .scene { width: 300px; opacity: .45; } }
  /* A phone: the scene would cover the title and its line, which carry the news. */
  @media (max-width: 600px) { .scene, .wash { display: none; } }
  .bar { position: absolute; left: 24px; right: 24px; top: 0; bottom: 10px; display: flex; align-items: center; gap: 12px; }
  .head { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px; }
  .btns, .menu-slot { flex: none; display: flex; align-items: center; gap: 12px; }
  .menu-slot:empty, .btns:empty { display: none; }
  .menu { color: #0d2a45; } .night .menu { color: #fff; }
  .ico { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; color: color-mix(in srgb, var(--c) 85%, #10283f);
         background: rgba(255,255,255,.88); box-shadow: inset 0 0 0 1px rgba(13,42,69,.08); }
  .night .ico { color: color-mix(in srgb, var(--c) 72%, #fff); background: rgba(255,255,255,.12); box-shadow: inset 0 0 0 1px rgba(255,255,255,.14); }
  .tone-idle .ico { color: #6b7680; } .night.tone-idle .ico { color: #a7b0b8; }
  .ic { width: 20px; height: 20px; fill: currentColor; flex: none; }
  .htxt { flex: 0 1 auto; min-width: 0; display: flex; flex-direction: column; }
  .title { font-size: 20px; font-weight: 700; line-height: 26px; color: #0d2a45; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .subtitle { font-size: 13px; line-height: 18px; color: #3b5b78; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .night .title { color: #fff; } .night .subtitle { color: rgba(255,255,255,.78); }
  .head::after { content: ""; flex: 1; }
  .pill { flex: 0 1 auto; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 18px; font-size: 12px; line-height: 14px; font-weight: 600;
          padding: 4px 12px; border-radius: 999px; border: 0; font-family: inherit; cursor: pointer; color: color-mix(in srgb, var(--warn) 55%, #111); background: color-mix(in srgb, var(--warn) 22%, #fff); }
  .pill:hover { filter: brightness(.95); }
  .pill:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .night .pill { color: color-mix(in srgb, var(--warn) 40%, #fff); background: color-mix(in srgb, var(--warn) 22%, #2b2436); }
  .round { all: unset; box-sizing: border-box; flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; cursor: pointer;
           color: #33506b; border: 1px solid rgba(13,42,69,.16); background: rgba(255,255,255,.86); }
  .night .round { color: #fff; border-color: rgba(255,255,255,.2); background: rgba(34,34,54,.8); }
  .round.sm { width: 32px; height: 32px; color: var(--primary-text-color); background: transparent; border-color: color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); }
  .round.sm .ic { width: 18px; height: 18px; }
  .round:hover { background: color-mix(in srgb, var(--accent) 10%, transparent); }
  .round.spinning .ic, .btn.spin .ic, .chip.spin .ic { animation: mhp-spin 1s linear infinite; }
  @keyframes mhp-spin { to { transform: rotate(360deg); } }
  .round:focus-visible, .tab:focus-visible, .btn:focus-visible, .chip:focus-visible, .poster:focus-visible, .thumb-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .tabbar { display: flex; align-items: center; gap: 12px; padding: 0 24px; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.2)); background: var(--card-background-color, #fff); }
  .tabs { flex: 1; min-width: 0; display: flex; gap: 24px; overflow-x: auto; scrollbar-width: none; }
  /* More tabs past an edge: that edge fades out, to show the bar scrolls. */
  .tabs.fade-end { mask-image: linear-gradient(to right, #000 calc(100% - 40px), transparent); }
  .tabs.fade-start { mask-image: linear-gradient(to left, #000 calc(100% - 40px), transparent); }
  .tabs.fade-start.fade-end { mask-image: linear-gradient(to right, transparent, #000 40px, #000 calc(100% - 40px), transparent); }
  .tab { font: inherit; font-size: 14px; font-weight: 600; background: none; border: 0; padding: 14px 0; cursor: pointer; white-space: nowrap; display: inline-flex; align-items: center; gap: 6px;
         color: var(--secondary-text-color); border-bottom: 3px solid transparent; }
  .tab.on { color: var(--primary-text-color); border-bottom-color: var(--accent); }
  .cnt { min-width: 18px; height: 18px; padding: 0 5px; box-sizing: border-box; border-radius: 9px; font-size: 11px; line-height: 18px; text-align: center; color: #fff; background: var(--accent); }
  .wrap { max-width: 1280px; margin: 0 auto; padding: 20px 24px 40px; display: flex; flex-direction: column; gap: 16px; }
  .body { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
  h2 { margin: 4px 0 0; font-size: 13px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
  h3 { margin: 0; font-size: 15px; font-weight: 700; }
  .empty { padding: 32px 12px; text-align: center; color: var(--secondary-text-color); }
  .text { margin: 0; font-size: 13px; line-height: 1.5; color: var(--secondary-text-color); }
  .text:empty { display: none; }
  .card, .tile { position: relative; background: var(--card-background-color, #fff); border-radius: 10px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .card { padding: 14px; display: flex; flex-direction: column; gap: 10px; }
  .card.note { border-left: 0; }
  .card.note.warn { background: color-mix(in srgb, var(--warn) 10%, var(--card-background-color, #fff)); }
  .searchbar { display: flex; align-items: center; gap: 10px; padding: 0 14px; height: 46px; border-radius: 23px; color: var(--secondary-text-color);
               background: var(--card-background-color, #fff); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .searchbar[hidden] { display: none; }
  .searchbar input { flex: 1; min-width: 0; font: inherit; font-size: 15px; border: 0; outline: 0; background: transparent; color: var(--primary-text-color); }
  .searchbar input::-webkit-search-cancel-button { display: none; }
  .x { all: unset; flex: none; cursor: pointer; display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; color: var(--secondary-text-color); }
  .x[hidden] { display: none; }
  .row-block { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
  .row-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .arrows { display: flex; gap: 6px; }
  @media (hover: none) { .arrows { display: none; } }
  .strip { display: grid; grid-auto-flow: column; grid-auto-columns: 148px; gap: 14px; overflow-x: auto; scroll-snap-type: x proximity; padding: 2px 2px 8px; scrollbar-width: thin; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(148px, 1fr)); gap: 18px 14px; }
  .poster { all: unset; box-sizing: border-box; position: relative; display: flex; flex-direction: column; gap: 3px; cursor: pointer; scroll-snap-align: start; min-width: 0; }
  .art { position: relative; display: grid; place-items: center; aspect-ratio: 2 / 3; border-radius: 10px; overflow: hidden;
         background: linear-gradient(135deg, var(--a), var(--b)); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .art img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .art .score { position: absolute; bottom: 7px; right: 7px; display: inline-flex; align-items: center; gap: 3px; border-radius: 999px;
    padding: 3px 8px 3px 6px; font-size: 11px; font-weight: 600; color: #fff; background: rgba(0,0,0,.55);
    backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
  .art .score svg { width: 12px; height: 12px; fill: #f5c518; }
  .art .initial { font-size: 34px; font-weight: 700; color: rgba(255,255,255,.85); }
  .poster:hover .art { transform: translateY(-2px); transition: transform .15s; }
  .poster > .tag { position: absolute; left: 8px; top: 8px; max-width: calc(100% - 16px); box-sizing: border-box; border-radius: 11px; white-space: normal; text-align: start; backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
                   background: color-mix(in srgb, var(--tc) 28%, rgba(0,0,0,.45)); color: #fff; }
  .pt { margin-top: 5px; font-size: 13px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .py { font-size: 12px; color: var(--secondary-text-color); }
  .sessions { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 10px; }
  .session { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 10px; background: var(--card-background-color, #fff);
             box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.06)); }
  .card .session { background: var(--secondary-background-color, rgba(127,127,127,.08)); box-shadow: none; }
  .dot-art { position: relative; overflow: hidden; flex: none; width: 40px; height: 40px; border-radius: 10px; display: grid; place-items: center; background: linear-gradient(135deg, var(--a), var(--b)); }
  .dot-art img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .dot-art .initial { font-size: 17px; font-weight: 700; color: rgba(255,255,255,.9); }
  .prog { display: block; height: 6px; margin-top: 6px; border-radius: 3px; overflow: hidden; background: color-mix(in srgb, var(--play) 16%, transparent); }
  .prog > span { display: block; height: 100%; border-radius: 3px; background: var(--play); }
  .prog.dl { background: color-mix(in srgb, var(--info) 16%, transparent); } .prog.dl > span { background: var(--info); }
  .disk .prog { background: color-mix(in srgb, var(--ok) 16%, transparent); } .disk .prog > span { background: var(--ok); }
  .disk .prog.full > span { background: var(--bad); }
  .session.paused .prog > span { background: var(--idle); }
  .session-ctl { flex: none; display: flex; align-items: center; gap: 6px; }
  .txt { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .nm { font-size: 14px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  button.nm { margin: 0; padding: 0; border: 0; background: none; color: inherit; font-family: inherit; line-height: inherit; text-align: start; max-width: 100%; justify-self: start; align-self: flex-start; cursor: pointer; }
  /* A finger's worth of height, without moving the lines around it. */
  @media (pointer: coarse) { button.nm { padding-block: 12px; margin-block: -12px; } }
  button.nm:hover { color: var(--accent); }
  button.nm:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; border-radius: 4px; }
  .sub, .cell { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .chips { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  /* Filters: outlined on a see-through face (ha-* charter), the picked one with an accent outline — never filled. */
  .chip { font: inherit; font-size: 13px; font-weight: 500; padding: 5px 12px; border-radius: 18px; cursor: pointer; color: var(--primary-text-color);
          border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent); background: transparent; display: inline-flex; align-items: center; gap: 6px; }
  button.chip:hover { background: color-mix(in srgb, var(--accent) 8%, transparent); border-color: color-mix(in srgb, var(--accent) 40%, transparent); }
  .chip.on { color: color-mix(in srgb, var(--accent) 40%, var(--primary-text-color)); border-color: color-mix(in srgb, var(--accent) 60%, transparent); }
  .chip.static { cursor: default; background: var(--secondary-background-color, rgba(127,127,127,.1)); border-color: transparent; }
  .chip:disabled { opacity: .55; cursor: default; }
  .chip .n { font-size: 11px; color: var(--secondary-text-color); }
  .chip .ic { width: 16px; height: 16px; }
  .activities-box { display: contents; }
  .hub-head { min-height: 40px; }
  .hub-off { min-height: 40px; display: flex; align-items: center; }
  .hub-head h2 { min-width: 0; overflow-wrap: anywhere; }
  .hub-head .chip { flex: none; min-height: 40px; padding-inline: 14px; }
  .activities .chip { min-height: 40px; padding-inline: 16px; max-width: 100%; overflow-wrap: anywhere; }
  .list { display: flex; flex-direction: column; gap: 6px; }
  .row { --c: var(--ok); display: grid; grid-template-columns: 44px minmax(0, 2fr) minmax(0, 1fr) auto; align-items: center; gap: 12px;
         padding: 8px 14px 8px 8px; border-radius: 10px; background: var(--card-background-color, #fff); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.06)); }
  .row.slim { grid-template-columns: 34px minmax(0, 1fr) auto; padding: 8px 14px; }
  .card .row { background: var(--secondary-background-color, rgba(127,127,127,.08)); box-shadow: none; }
  .card .row.slim:not(:has(.app)) { grid-template-columns: minmax(0, 1fr) auto; }
  @media (max-width: 760px) { .row { grid-template-columns: 44px minmax(0, 1fr) auto; } .row .cell:not(.end) { display: none; } }
  .row .end { justify-self: end; font-variant-numeric: tabular-nums; }
  .thumb-btn { all: unset; cursor: pointer; display: block; }
  .thumb { position: relative; display: grid; place-items: center; width: 44px; height: 66px; border-radius: 6px; overflow: hidden; background: linear-gradient(135deg, var(--a), var(--b)); }
  .thumb img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .thumb .initial { font-weight: 700; color: rgba(255,255,255,.85); }
  .app { width: 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; background: var(--secondary-background-color, rgba(127,127,127,.1)); }
  .app img { width: 22px; height: 22px; object-fit: contain; }
  .tag { justify-self: end; font-size: 11px; font-weight: 600; padding: 3px 9px; border-radius: 999px; white-space: nowrap;
         color: color-mix(in srgb, var(--tc) 75%, var(--primary-text-color)); background: color-mix(in srgb, var(--tc) 16%, transparent); }
  .t-ok { --tc: var(--ok); } .t-bad { --tc: var(--bad); } .t-warn { --tc: var(--warn); } .t-idle { --tc: var(--idle); } .t-info { --tc: var(--info); } .t-play { --tc: var(--play); }
  .acts, .confirm { display: flex; align-items: center; gap: 8px; justify-self: end; }
  .ends { display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: 8px; justify-self: end; }
  /* A phone: a row waiting for an answer puts its buttons under the title, which keeps its width. */
  @media (max-width: 760px) {
    .row:has(> .ends .acts, > .ends .confirm, > .acts) { grid-template-columns: 44px minmax(0, 1fr); }
    .row:has(> .ends .acts, > .ends .confirm, > .acts) > .thumb-btn { grid-row: span 2; align-self: start; }
    .row > .ends:has(.acts, .confirm), .row > .acts { grid-column: 2; justify-self: start; justify-content: flex-start; }
  }
  .confirm .sub { white-space: normal; max-width: 220px; }
  /* No filled button (ha-* charter): an outline on a see-through face; the main action with an accent outline, a
     danger with a red one. */
  .btn { font: inherit; font-size: 13px; font-weight: 500; padding: 5px 14px; border-radius: 18px; cursor: pointer; color: var(--primary-text-color);
         background: transparent; border: 1px solid color-mix(in srgb, var(--primary-text-color, #212121) 18%, transparent);
         display: inline-flex; align-items: center; gap: 6px; text-decoration: none; }
  .btn .ic { width: 16px; height: 16px; }
  .btn:not([disabled]):hover { background: color-mix(in srgb, var(--accent) 8%, transparent); border-color: color-mix(in srgb, var(--accent) 40%, transparent); }
  .btn.primary { color: color-mix(in srgb, var(--accent) 40%, var(--primary-text-color)); border-color: color-mix(in srgb, var(--accent) 60%, transparent); }
  .btn.danger { color: color-mix(in srgb, var(--bad) 40%, var(--primary-text-color)); border-color: color-mix(in srgb, var(--bad) 60%, transparent); }
  .btn.danger:not([disabled]):hover { background: color-mix(in srgb, var(--bad) 8%, transparent); }
  .btn.big { padding: 9px 20px; font-size: 14px; }
  .btn.link { align-self: flex-start; }
  .btn[disabled] { opacity: .5; cursor: default; }
  .tiles { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
  @media (max-width: 700px) { .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .tile { padding: 14px; display: flex; flex-direction: column; gap: 4px; }
  .tile-btn { font: inherit; color: inherit; text-align: left; border: 0; cursor: pointer; }
  .tile-btn:hover { box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 45%, transparent), var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.08)); }
  .tile-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .tile .n { font-size: 24px; font-weight: 700; font-variant-numeric: tabular-nums; } .tile .k { font-size: 13px; color: var(--secondary-text-color); }
  .tile.t-play .n { color: var(--play); }
  .badge { position: absolute; right: 12px; top: 12px; width: 9px; height: 9px; border-radius: 50%; background: var(--tc, var(--idle)); }
  .cols { display: flex; flex-wrap: wrap; gap: 20px; } .col { flex: 1 1 420px; min-width: 0; display: flex; flex-direction: column; gap: 16px; } .col.wide { flex: 2 1 520px; }
  .disk { display: flex; flex-direction: column; gap: 2px; padding: 6px 0; border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); }
  .disk:first-of-type { border-top: 0; }
  .libs { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 10px; }
  .lib { display: flex; align-items: center; gap: 10px; padding: 10px; border-radius: 10px; background: var(--secondary-background-color, rgba(127,127,127,.08)); }
  .lib .n { font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .hhead { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 8px; }
  .hhead h2 { margin: 0; }
  .sub.why { display: none; }
  .hmore { align-self: center; }
  @media (max-width: 600px) { .sub .rsn { display: none; } .sub.why { display: block; white-space: normal; } }
  .day { display: flex; flex-direction: column; gap: 8px; }
  /* Calendar: shrink to dots before two posters would crowd a day. */
  .cal { container-type: inline-size; display: flex; flex-direction: column; gap: 14px; --cal-line: var(--divider-color, rgba(127,127,127,.2)); }
  .cal-head, .cal-period, .cal-heading, .cal-buttons { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
  .cal-head, .cal-heading { justify-content: space-between; }
  .cal h2 { font-size: 17px; color: var(--primary-text-color); text-transform: none; letter-spacing: normal; margin: 0; overflow-wrap: anywhere; }
  .cal h2::first-letter { text-transform: uppercase; }
  .cal-period h2 { font-size: 21px; }
  .cal-buttons .chip { min-height: 36px; justify-content: center; }
  .cal-buttons .round { font-size: 22px; }
  .cal-buttons :disabled { opacity: .35; cursor: default; }
  .cal-dot { width: 7px; height: 7px; border-radius: 50%; display: inline-block; flex: none; background: var(--idle); }
  .cal-dot.sonarr { background: #3982e2; }
  .cal-dot.radarr { background: var(--accent); }
  .cal-dot.lidarr { background: #df8c33; }
  .cal-layout { display: grid; grid-template-columns: minmax(0, 1fr) 320px; gap: 16px; align-items: start; }
  .cal-selection { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .cal-selection .btn { align-self: center; white-space: normal; }
  .cal-heading h2 { flex: 1; }
  .cal .cal-event { --cover: 80px; grid-template-columns: var(--cover) minmax(0, 1fr) auto; background: transparent; padding: 8px 0; }
  .cal-agenda, .cal-week, .cal-days { display: grid; gap: 12px; grid-template-columns: minmax(0, 1fr); }
  .cal-agenda { grid-template-columns: repeat(auto-fill, minmax(min(100%, 164px), 1fr)); }
  .cal-tile { min-width: 0; gap: 9px; padding: 10px; border-radius: 14px; }
  .cal-date { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap;
              gap: 2px; font-size: 13px; font-weight: 600; }
  .cal-date > span:first-child::first-letter { text-transform: uppercase; }
  .cal-date[aria-current] { color: var(--accent); }
  .cal-date .end { font-variant-numeric: tabular-nums; }
  .cal-tile .thumb { width: 100%; height: auto; aspect-ratio: 2/3; border-radius: 8px; }
  .cal-tile .txt { gap: 4px; }
  .cal-tile .nm, .cal-tile .sub { white-space: normal; overflow-wrap: anywhere; }
  @container (max-width: 520px) {
    .cal-agenda { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
    .cal-tile { padding: 8px; }
    .cal-date { font-size: 12px; }
  }
  .cal .chip.on { background: color-mix(in srgb, var(--accent) 10%, transparent); }
  @media (prefers-reduced-motion: no-preference) {
    .cal-day, .cal .chip { transition: background-color .12s, box-shadow .12s, border-color .12s; }
  }
  .cal-event .thumb { width: var(--cover); height: auto; aspect-ratio: 2/3; border-radius: 9px; }
  .cal-placeholder { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
                     gap: 7px; padding: 4px; background: linear-gradient(155deg, #12152822, #121528bb); color: white; text-align: center; }
  .cal-placeholder span { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
                          font-size: 11px; font-weight: 600; overflow-wrap: anywhere; max-width: 100%; }
  .cal-mini .cal-placeholder span { font-size: 9px; -webkit-line-clamp: 2; }
  .cal-mini .cal-placeholder .ic { width: 15px; height: 15px; }
  .cal-event .nm, .cal-event .sub { white-space: normal; overflow-wrap: anywhere; }
  .cal-open { cursor: pointer; }
  .cal-open:hover .nm { color: var(--accent); }
  .cal-open:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 10px; }
  .cal-event + .cal-event { border-top: 1px solid var(--cal-line); border-radius: 0; padding-top: 14px; }
  .cal-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); background: var(--card-background-color, #fff);
              border-radius: 14px; border: 1px solid var(--cal-line); overflow: hidden; }
  .cal-name { padding: 12px 0; font-size: 11px; font-weight: 600; text-align: center; text-transform: uppercase; color: var(--secondary-text-color); }
  .cal-day { display: flex; flex-direction: column; align-items: flex-start; gap: 4px; padding: 6px; min-width: 0; height: 136px; position: relative;
             font: inherit; color: inherit; font-size: 13px; font-weight: 600; background: transparent; cursor: pointer; border: 0;
             border-top: 1px solid var(--cal-line); border-inline-end: 1px solid var(--cal-line); }
  .cal-day:nth-child(7n) { border-inline-end: 0; }
  .cal-day:disabled { background: var(--secondary-background-color); color: var(--secondary-text-color); opacity: .55; cursor: default; }
  .cal-day:not(:disabled):hover { background: color-mix(in srgb, var(--accent) 6%, transparent); }
  .cal-day[aria-pressed=true] { border-radius: 10px; box-shadow: inset 0 0 0 2px var(--accent); }
  .cal-day:focus-visible { outline: 2px solid currentColor; outline-offset: -4px; }
  .cal-number { display: grid; place-items: center; min-width: 25px; height: 25px; }
  .cal-day[aria-current] .cal-number { border-radius: 50%; background: var(--accent); color: white; }
  .cal-minis { display: flex; gap: 5px; width: 100%; justify-content: center; }
  .cal-mini { position: relative; width: min(52px, calc((100% - 5px) / 2)); }
  .cal-mini:only-child { width: min(60px, 100%); }
  .cal-mini .thumb { width: 100%; height: auto; aspect-ratio: 2/3; }
  .cal-mini .cal-dot { position: absolute; bottom: -1px; right: -1px; outline: 2px solid var(--card-background-color, #fff); }
  .cal-extra { position: absolute; top: 10px; inset-inline-end: 7px; font-size: 11px; }
  .cal-dots { display: none; gap: 3px; }
  .cal-days .day { min-width: 0; scroll-margin-block: 72px 16px; }
  .cal-days h2[aria-current] { color: var(--accent); }
  .cal-week .cal-day { align-items: center; height: 56px; gap: 6px; }
  .cal-week .cal-dots { display: flex; }
  .cal-week .cal-minis { display: none; }
  @container (min-width: 761px) {
    .cal-week .cal-grid { display: none; }
    .cal-days { grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 8px; align-items: start; }
    .cal-days [data-empty=true] .cnt { background: var(--cal-line); color: var(--secondary-text-color); }
    .cal-days .day { padding: 10px 8px; gap: 8px; }
    .cal-days .cal-heading { gap: 3px; height: 24px; flex-wrap: nowrap; padding-bottom: 8px; border-bottom: 1px solid var(--cal-line); }
    .cal-days h2 { font-size: 14px; }
    .cal-days .cal-event { --w: min(108px, calc((100cqi - 168px) / 7)); display: grid;
      grid-template-columns: minmax(0, 1fr); grid-template-rows: calc(var(--w) * 1.5) 16px 34px 30px;
      gap: 4px; text-align: center; justify-items: center; align-items: start; padding: 12px 0 0; }
    .cal-days .cal-event .thumb { width: var(--w); grid-row: 1; }
    .cal-days .txt { display: contents; }
    .cal-days .nm, .cal-days .cal-episode { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; max-width: 100%; }
    .cal-days .nm { grid-row: 3; font-size: 14px; line-height: 17px; }
    .cal-days .sub, .cal-days .end { font-size: 12px; line-height: 15px; }
    .cal-days .sub:first-child, .cal-days .end { grid-area: 2 / 1; }
    .cal-days .sub:first-child { justify-self: start; max-width: calc(100% - 34px); white-space: nowrap; }
    .cal-days .cal-episode { grid-area: 4 / 1; }
    .cal-days .cal-event:has(.end:empty) .sub:first-child { justify-self: center; max-width: 100%; }
    .cal-days .empty { padding: 8px 0; }
  }
  @container (max-width: 760px) {
    .cal-days [data-empty=true][data-selected=false] { display: none; }
    .cal-days [data-selected=true] { box-shadow: inset 0 0 0 2px var(--accent); }
  }
  @container (max-width: 960px) {
    .cal-layout { grid-template-columns: minmax(0, 1fr); }
  }
  @container (min-width: 701px) {
    .cal-day.cal-compact { height: 34px; padding-block: 4px; gap: 0; align-items: center; }
  }
  @container (max-width: 700px) {
    .cal .cal-event { --cover: min(88px, 25cqi); gap: 10px; }
    .cal-head, .cal-period { gap: 10px; }
    .cal-period { width: 100%; justify-content: space-between; }
    .cal-period h2 { font-size: 17px; flex: 1; }
    .cal-head > .cal-buttons { width: 100%; gap: 5px; }
    .cal-buttons .chip { flex: auto; font-size: 12px; padding: 5px 8px; }
    .cal-grid { padding: 5px; }
    .cal-day { align-items: center; padding: 3px 0; height: 45px; border: 0; }
    .cal-day:disabled { background: transparent; }
    .cal-dots { display: flex; }
    .cal-minis { display: none; }
    .cal-name { padding: 7px 0; font-size: 10px; }
  }
  .map { display: flex; flex-direction: column; gap: 8px; }
  .maprow { display: grid; align-items: center; gap: 12px; }
  .sel, .num { font: inherit; font-size: 14px; padding: 8px 10px; border-radius: 10px; color: var(--primary-text-color);
               background: var(--card-background-color, transparent); border: 1px solid var(--divider-color, rgba(127,127,127,.35)); min-width: 0; }
  .num { width: 90px; }
  .actions { display: flex; justify-content: flex-end; }
  .field { display: flex; flex-direction: column; gap: 6px; font-size: 13px; font-weight: 500; color: var(--secondary-text-color); }
  .check { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; }
  /* A title's page: a drawer at the right (the whole width on a phone), over a dimmed page. */
  .scrim { position: fixed; inset: 0; z-index: 10; background: rgba(0,0,0,.4); }
  .scrim.entering { animation: mhp-fade .16s ease-out; }
  .drawer { position: fixed; z-index: 11; top: 0; right: 0; bottom: 0; width: min(520px, 100%); overflow-y: auto; box-sizing: border-box;
            display: flex; flex-direction: column; gap: 14px; padding: 0 22px calc(28px + env(safe-area-inset-bottom, 0px)); background: var(--card-background-color, #fff); color: var(--primary-text-color);
            box-shadow: -8px 0 30px rgba(0,0,0,.25); }
  .drawer.entering { animation: mhp-slide .16s ease-out; }
  @keyframes mhp-fade { from { opacity: 0; } }
  @keyframes mhp-slide { from { transform: translateX(24px); opacity: .7; } }
  .hero { position: relative; flex: none; height: 190px; margin: 0 -22px; background: linear-gradient(135deg, #7048e8, #e64980) center / cover no-repeat; }
  .hero::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 40%, var(--card-background-color, #fff)); }
  .drawer > .round.x, .hero > .round.x { position: absolute; z-index: 1; top: 12px; right: 12px; color: #fff; background: rgba(0,0,0,.35); border-color: rgba(255,255,255,.3); }
  .drawer > .round.x { position: sticky; align-self: flex-end; margin-top: 12px; color: var(--primary-text-color); background: transparent; border-color: var(--divider-color, rgba(127,127,127,.3)); }
  .dhead { position: relative; display: flex; align-items: flex-end; gap: 16px; margin-top: -86px; }
  .art.big { flex: none; width: 116px; }
  .dtxt { min-width: 0; display: flex; flex-direction: column; gap: 4px; padding-bottom: 4px; }
  .dtxt h1 { margin: 0; font-size: 22px; line-height: 1.2; }
  .rating { display: inline-flex; align-items: center; gap: 4px; font-size: 13px; font-weight: 600; color: var(--primary-text-color); }
  .rating .ic { width: 16px; height: 16px; fill: #f5c518; }
  .tagline { margin: 0; font-style: italic; color: var(--secondary-text-color); }
  .overview { margin: 0; font-size: 14px; line-height: 1.55; }
  .block { display: flex; flex-direction: column; gap: 8px; }
  .cast { display: grid; grid-template-columns: repeat(auto-fill, minmax(165px, 1fr)); gap: 8px 12px; }
  /* The people found: room for the titles they are known for. */
  .cast.people { grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); }
  .person { display: flex; flex-direction: row; align-items: center; gap: 10px; min-width: 0; }
  .ptxt { min-width: 0; display: flex; flex-direction: column; }
  .avatar { position: relative; flex: none; width: 36px; height: 36px; border-radius: 50%; overflow: hidden; display: grid; place-items: center; background: linear-gradient(135deg, var(--a), var(--b)); }
  .avatar img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  .avatar .initial { font-size: 14px; font-weight: 700; color: rgba(255,255,255,.9); }
  .person .nm { font-size: 13px; }
  .makers { margin: 0; font-size: 14px; line-height: 1.5; }
  .makers > span { color: var(--secondary-text-color); }
  .who { all: unset; cursor: pointer; font-weight: 600; text-decoration: underline dotted color-mix(in srgb, var(--secondary-text-color) 60%, transparent); text-underline-offset: 3px; }
  .who:hover { color: var(--accent); text-decoration: underline; }
  .who:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 4px; }
  @media (pointer: coarse) { .who { padding-block: 10px; margin-block: -10px; } }
  .block > .btn.link { align-self: flex-start; }
  .seasons { display: flex; flex-direction: column; gap: 6px; }
  .season { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 10px; padding: 6px 10px; border-radius: 10px;
            background: var(--secondary-background-color, rgba(127,127,127,.08)); cursor: pointer; }
  .season.taken { cursor: default; opacity: .7; }
  .adv { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .adv .check { grid-column: 1 / -1; }
  .dact { position: sticky; bottom: 0; z-index: 2; margin: 0 -22px; padding: 12px 22px calc(12px + env(safe-area-inset-bottom, 0px)); background: var(--card-background-color, #fff);
          border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex-wrap: wrap; }
  .dact .btn.link { align-self: center; }
  .btn.disclose { align-self: flex-start; }
  /* Browse by genre or platform, people, reports, the request editor, the settings' extra rows. */
  .browse { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .browse .sel { min-width: 0; flex: 1 1 150px; max-width: 260px; min-height: 40px; }
  .browse .chip { min-height: 40px; justify-content: center; }
  .browse .chip svg { width: 16px; height: 16px; fill: currentColor; }
  .browse .fold { display: inline-flex; transition: transform .15s; }
  .browse .fold.open { transform: rotate(180deg); }
  .browse-kinds, .browse-filters { display: flex; gap: 6px; }
  .browse-filters { flex-wrap: wrap; flex-basis: 100%; }
  .browse-filters .chip { max-width: 100%; overflow-wrap: anywhere; }
  @media (max-width: 640px) {
    .browse-kinds { flex-basis: 100%; }
    .browse-kinds .chip { flex: 1; }
    .browse .sel { max-width: 100%; }
  }
  .grid.small { grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 14px 10px; }
  .strip.small { grid-auto-columns: 110px; gap: 10px; }
  .actions.center { justify-content: center; }
  button.person { all: unset; box-sizing: border-box; cursor: pointer; display: flex; flex-direction: row; align-items: center; gap: 10px; min-width: 0; border-radius: 8px; padding: 2px 4px; margin: -2px -4px; }
  button.person .nm { text-decoration: underline dotted color-mix(in srgb, var(--secondary-text-color) 60%, transparent); text-underline-offset: 3px; }
  button.person:hover .nm { color: var(--accent); text-decoration: underline; }
  .poster .role { font-size: 12px; font-style: italic; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  button.person:focus-visible { outline: 2px solid var(--accent); }
  .btn.back { align-self: flex-start; margin-top: 12px; }
  .round.x + .btn.back { margin-top: -42px; }
  .hero > .round.back-x { right: auto; left: 12px; }
  .dhead.plain { margin-top: 0; align-items: center; }
  .art.face { width: 96px; border-radius: 50%; aspect-ratio: 1; }
  /* flex-shrink 0: in the drawer's column a short screen would squeeze the clamped text to nothing. */
  .clamp { flex-shrink: 0; display: -webkit-box; -webkit-line-clamp: 6; -webkit-box-orient: vertical; overflow: hidden; }
  [data-act="bio-toggle"] { cursor: pointer; }
  .dact { flex-wrap: wrap; align-items: center; gap: 10px; }
  .dact .grow { flex: 1; }
  .dact .report { flex: 1 0 100%; order: -1; }
  .report .grid2, .grid2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .area { font: inherit; font-size: 14px; padding: 8px 10px; border-radius: 10px; resize: vertical; color: var(--primary-text-color);
          background: transparent; border: 1px solid var(--divider-color, rgba(127,127,127,.35)); }
  .text.ok { color: var(--ok); } .text.bad { color: var(--bad); }
  .ends { display: flex; align-items: center; justify-content: flex-end; flex-wrap: wrap; gap: 8px; justify-self: end; }
  .tools { display: flex; align-items: center; gap: 6px; }
  .row.editing { grid-template-rows: auto auto; }
  .editor { grid-column: 1 / -1; display: flex; flex-direction: column; gap: 10px; padding: 10px 0 4px; border-top: 1px solid var(--divider-color, rgba(127,127,127,.15)); }
  .seasons.inline { flex-direction: row; flex-wrap: wrap; }
  .row.slim.ctl { grid-template-columns: 34px minmax(0, 1fr) auto auto; }
  .disk.low .nm { color: var(--bad); }
  .maprow { grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr) minmax(0, .8fr); }
  .maprow.head { padding-bottom: 2px; }
  /* A phone: the user's name on its own line, the account and the age limit side by side under it. */
  @media (max-width: 600px) {
    .maprow { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 6px 10px; }
    .maprow > .nm { grid-column: 1 / -1; }
    .maprow.head > span:first-child { display: none; }
  }
  /* The header's search on Home: the search bar is right there, until the top bar folds. */
  :host(:not([pf-folded])) .round.on-home { display: none; }
  .copyline { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .copyline code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; padding: 6px 8px;
                   border-radius: 8px; background: var(--secondary-background-color, rgba(127,127,127,.1)); }
  .inline { display: inline-flex; align-items: center; gap: 6px; }
  .quota .sub { margin-right: 4px; }
  .chip.static.t-bad { color: var(--bad); }
  .wrapline { white-space: normal; }
  .toast { position: fixed; z-index: 12; left: 50%; bottom: calc(24px + env(safe-area-inset-bottom, 0px)); transform: translateX(-50%); padding: 10px 18px; border-radius: 999px; font-size: 13px;
           background: var(--primary-text-color); color: var(--primary-background-color); box-shadow: 0 6px 20px rgba(0,0,0,.2); }
  .toast[hidden] { display: none; }
  @media (max-width: 600px) { .wrap { padding: 14px 12px 32px; } .tabbar { padding: 0 12px; } .bar { left: 12px; right: 12px; } .pill { display: none; } }
  @media (prefers-reduced-motion: reduce) { .poster:hover .art { transform: none; } .scrim.entering, .drawer.entering, .round.spinning .ic, .btn.spin .ic, .chip.spin .ic { animation: none; } .browse .fold { transition: none; } }
`;
