// ── Header scenes: one per tab ──
// Each tab has its own scene, drawn from the panel's data: Home (the living room), Requests (the box office), Issues
// (the repair bench), Calendar (the cinema's street and the next four weeks), Downloads (the conveyor to the disk),
// Server (the rack, the shelves, the screens served) and Settings (the projection booth). Two layers: the backdrop
// (wall and floor, the header's whole width) and the scene (534 × 80, at the right). By night (the dark theme), both
// darken. The moving parts loop in MHP_LOOP seconds or a whole fraction of it, so that the captures loop too.
import { MHS_TONE, mhsAt, mhsCard, mhsClip, mhsCloud, mhsDot, mhsFill, mhsGlow, mhsGrad, mhsIcon, mhsId, mhsLine, mhsMark, mhsMoon, mhsMove, mhsPalette, mhsPlant, mhsPoster, mhsRect, mhsReset, mhsRing, mhsShade, mhsSofa, mhsSun, mhsTable, mhsText } from "./scene-kit.js";

export const MHP_LOOP = 3;
const MHS_GOLD = "#ffd43b";
const MHS_APP = { radarr: "#ae3ec9", sonarr: "#3982e2", lidarr: "#df8c33" };
const MHS_SCREEN_OFF = "#201d2e";

// ── The backdrops ──
// [wall by day (top, bottom), by night, pattern, floor, a skirting board]
const MHS_ROOMS = {
  home: [["#f4edfc", "#ddcdf4"], ["#292040", "#1b152c"], "stripes", "wood", true],
  requests: [["#fff3df", "#fbdcb0"], ["#33251c", "#221812"], "dots", "dark", true],
  issues: [["#fdecef", "#f7cbd2"], ["#33202b", "#21141c"], "bricks", "tiles", false],
  calendar: [["#a9d4fb", "#ffe3cf"], ["#141c42", "#3b3472"], "sky", "road", false],
  downloads: [["#e3f8f7", "#b9e9e6"], ["#17323a", "#0f2128"], "bricks", "concrete", false],
  server: [["#e8edfb", "#c8d3f1"], ["#1f2646", "#141930"], "tiles", "tiles", false],
  settings: [["#f0f0f6", "#d5d5e6"], ["#26263a", "#191927"], "planks", "dark", true],
};
const mhsTile = (w, h, content) => {
  const id = mhsId();
  return [`<defs><pattern id="${id}" width="${w}" height="${h}" patternUnits="userSpaceOnUse">${content}</pattern></defs>`, `url(#${id})`];
};
const MHS_WALLS = {
  stripes: (n) => mhsTile(22, 80, mhsRect(0, 0, 11, 80, "#fff", 0, `opacity="${n ? 0.025 : 0.35}"`)),
  dots: (n) => mhsTile(16, 14, `<g fill="#fff" opacity="${n ? 0.09 : 0.8}">${["3 3", "11 10"].map((c) => `<circle cx="${c.split(" ")[0]}" cy="${c.split(" ")[1]}" r="1"/>`).join("")}</g>`),
  bricks: (n) => mhsTile(24, 12, `<path d="M0 .5H24M0 6.500H24M6 .5V6.500M18 6.500V12" stroke="${n ? "#000" : "#8d8d9c"}" opacity="${n ? 0.28 : 0.28}" fill="none"/>`),
  tiles: (n) => mhsTile(20, 16, `<path d="M0 .5H20M.5 0V16" stroke="${n ? "#000" : "#fff"}" opacity="${n ? 0.25 : 0.9}" fill="none"/>`),
  planks: (n) => mhsTile(73, 13, `<path d="M0 .5H73M29 .5V13" stroke="${n ? "#000" : "#8a5a34"}" opacity=".35" fill="none"/>`),
  sky: (n) => mhsTile(420, 80, n ? `<g fill="#fff" opacity=".8">${[[14, 12], [66, 30], [122, 9], [160, 24], [214, 7], [260, 20], [306, 10], [352, 28], [398, 14]].map(([x, y], i) => mhsDot(x, y, 0.6 + (i % 3) * 0.2, "#fff")).join("")}</g>` : ""),
};
// The floors, 10 px under the ground line: [face, joints, their colour] by day and by night
const MHS_FLOORS = {
  wood: { day: ["#c79a6b", "#a57a4e"], night: ["#5b4130", "#412d20"], w: 71, joints: "M0 85H71M37 80v5M7 85v5" },
  dark: { day: ["#6b4a3a", "#4f3529"], night: ["#241d2b", "#15101b"], w: 71, joints: "M0 85H71M37 80v5M7 85v5" },
  tiles: { day: ["#b9c6cf", "#94a4b0"], night: ["#434c58", "#323a45"], w: 27, joints: "M0 85H27M.5 80v10" },
  concrete: { day: ["#98a2ad", "#818c98"], night: ["#333b46", "#272e38"], w: 93, joints: "M.5 81v9" },
  road: { day: ["#6f7882", "#ffffff"], night: ["#2e343d", "#a9adb3"], w: 26, joints: "M4 85.500h14" },
};
const MHS_SKYLINE = "M0 80V60H24V50H52V64H80V42H106V60H140V54H170V66H214V46H240V58H276V38H300V62H340V52H372V64H420V80Z";
export const mhsBackdrop = (tab, n) => {
  const [day, night, wall, floor, skirting] = MHS_ROOMS[tab];
  const [skyDefs, sky] = mhsGrad(...(n ? night : day));
  const [wallDefs, paper] = MHS_WALLS[wall](n);
  const f = MHS_FLOORS[floor];
  const [face, line] = n ? f.night : f.day;
  const [floorDefs, joints] = mhsTile(f.w, 90, `<path d="${f.joints}" stroke="${line}" stroke-width="${floor === "road" ? 1.4 : 0.9}" fill="none"/>`);
  const [cityDefs, city] = floor === "road" ? mhsTile(420, 80, mhsFill(MHS_SKYLINE, n ? "#2a2c5e" : "#8fb4e0", 'opacity=".6"')) : ["", ""];
  const wide = (y, h, fill, more = "") => `<rect y="${y}" width="100%" height="${h}" fill="${fill}" ${more}/>`;
  return `<svg class="wall" aria-hidden="true">${skyDefs}${wallDefs}<rect width="100%" height="100%" fill="${sky}"/><rect width="100%" height="100%" fill="${paper}"/></svg>
    <svg class="ground" aria-hidden="true">${floorDefs}${cityDefs}<g transform="translate(0 -28)">${city ? wide(28, 52, city) : ""}${skirting ? wide(74.6, 5.4, n ? "#3f4a5c" : "#fff", 'opacity=".85"') + wide(74.2, 0.8, "#000", 'opacity=".12"') : ""}${wide(80, 10, face)}${wide(80, 10, joints)}${wide(80, 1.3, "#fff", 'opacity=".2"')}</g></svg>`;
};

// ── The scenes ──
const MHS_SCENES = {
  // The living room: the big screen with its posters, the chosen one playing; idle, the screen is off.
  home(n, s) {
    const p = mhsPalette(n);
    const on = s.streams > 0;
    const speaker = (x) => mhsRect(x, 26, 19, 42, n ? "#3a3350" : "#4a4062", 3) + mhsDot(x + 9.5, 36, 4, n ? "#6e6490" : "#8d82b0") + mhsDot(x + 9.5, 36, 1.5, "#1a1626") + mhsDot(x + 9.5, 53, 7, n ? "#6e6490" : "#8d82b0") + mhsMove(on ? "mhs-beat" : "", mhsDot(x + 9.5, 53, 4, "#2a2440"));
    const [defs, screen] = mhsGrad("#3b2370", "#1d1440");
    const posters = [[2, 199], [3, 235], [1, 313], [4, 349]].map(([i, x]) => mhsPoster(x, 16, 27, 36, i)).join("");
    const picture = on
      ? defs + mhsRect(194, 5, 184, 56, screen) + posters + mhsPoster(269, 8, 34, 46, 0, "#fff") + mhsRect(269, 57, 34, 2.5, "#fff", 1.2, 'opacity=".3"') + mhsRect(269, 57, 21, 2.5, "#ff7ac8", 1.2) + mhsMove("mhs-breathe", mhsDot(286, 31, 9, "#14121f", 'opacity=".6"') + mhsFill("M283 26.200V35.800L291 31Z", "#fff"))
      : mhsRect(194, 5, 184, 56, MHS_SCREEN_OFF) + mhsFill("M194 5H262L214 61H194Z", "#fff", 'opacity=".06"');
    const corn = [[446, 38], [452, 35], [458, 37], [464, 35], [470, 38], [449, 41], [456, 41], [463, 41], [468, 42]].map(([x, y]) => mhsDot(x, y, 4, "#fff6d8", 'stroke="#eccb7a" stroke-width=".7"')).join("");
    return [
      on ? mhsMove("mhs-glow", mhsGlow(282, 36, 190, 70, "#a45cff", n ? 0.5 : 0.28)) : "",
      mhsShade(18, 12), mhsRect(16.6, 26, 2.8, 53, n ? "#8b7a66" : "#8a6a4d"), mhsRect(9, 77.5, 18, 2.5, n ? "#8b7a66" : "#8a6a4d", 1.2), n ? mhsGlow(18, 34, 46, 44, "#ffcf5a", 0.6) : "", mhsFill("M8 28L12 9H24L28 28Z", n ? "#ffdf87" : "#ffe9ae", 'stroke="#e0b252" stroke-width=".8"'),
      mhsAt(36, 80, 1.42, mhsSofa(n)),
      mhsShade(286, 128), mhsRect(160, 68, 252, 9, p.wood, 2), mhsRect(160, 68, 252, 2, "#fff", 1, 'opacity=".2"'), mhsLine("M244 69.500v7M328 69.500v7", p.wood2, 1), mhsLine("M172 77v3M400 77v3", p.wood2, 3.5),
      speaker(165), speaker(388), mhsRect(268, 62, 36, 6, p.frame), mhsRect(191, 2, 190, 62, p.frame, 4), mhsClip(194, 5, 184, 56, 2, picture), mhsDot(374, 62.5, 1.1, on ? "#5fe08a" : "#ff6b6b"),
      mhsTable(p, 432, 60, 62), corn, mhsFill("M443 42H474L470 62H447Z", "#fff"), mhsFill("M443 42h6l1.500 20h-3.500ZM455.500 42h6l-.5 20h-5ZM468 42h6l-4 20h-3.500Z", "#e64980"),
      mhsPlant(n, 512, 1.65),
    ].join("");
  },

  // The box office: the last four requests on their stands, each with its state; the stamp waits while one is pending.
  requests(n, s) {
    const p = mhsPalette(n);
    const waiting = s.requests.includes("warn");
    const stand = (tone, i) => {
      const x = 144 + i * 58;
      return (tone === "warn" ? mhsGlow(x + 22, 40, 40, 46, MHS_TONE.warn, 0.4) : "") + mhsPoster(x, 8, 45, 62, [0, 2, 1, 3][i], tone === "warn" ? MHS_TONE.warn : p.edge) + mhsRect(x + 21, 70, 3, 10, p.metal2) + mhsRect(x + 12, 78, 21, 2.5, p.metal2, 1) + (tone ? mhsMove(tone === "warn" ? "mhs-breathe" : "", mhsMark(x + 43, 12, tone, 8.4)) : "");
    };
    const ticket = (x, y, turn, fill, art = "") => mhsAt(x, y, 1, mhsFill("M-38 -17H38V-6a6 6 0 0 0 0 12V17H-38V6a6 6 0 0 0 0 -12Z", fill, 'stroke="#fff" stroke-width="1.5"') + mhsLine("M16 -14V14", "#fff", 1.6, 'stroke-dasharray="2.5 3.5"') + art, turn);
    const awning = Array.from({ length: 8 }, (_, i) => mhsFill(`M${2 + i * 15} 5H${17 + i * 15}V20a7.500 6 0 0 1 -15 0Z`, i % 2 ? "#fff" : n ? "#b33a43" : "#f0525a")).join("");
    return [
      mhsShade(62, 62), mhsRect(8, 18, 108, 62, n ? "#7c2c34" : "#d6484f", 3), mhsRect(20, 24, 84, 32, n ? "#ffce63" : "#fff1c4", 2), n ? mhsGlow(62, 40, 62, 38, "#ffc34d", 0.45) : "",
      mhsDot(62, 38, 7.5, "#f2c19a"), mhsFill("M54.200 37a8 8 0 0 1 15.600 0q-4 -4 -8 -3.500t-7.600 3.500Z", "#5b3a29"), mhsFill("M48 56q1 -11 14 -11t14 11Z", "#3b5bdb"), mhsFill("M59.500 46.500l2.500 2.500l2.500 -2.500v4l-2.500 -1.700l-2.500 1.700Z", MHS_GOLD),
      mhsRect(4, 55, 116, 6, p.wood, 2), Array.from({ length: 5 }, (_, i) => mhsRect(14 + i * 20, 65, 14, 11, "#fff", 2, 'opacity=".14"')).join(""), awning, mhsRect(2, 3, 120, 4, n ? "#8d2b34" : "#c93a42", 1.5),
      [0, 1, 2, 3].map((i) => stand(s.requests[i], i)).join(""),
      ticket(434, 52, 10, n ? "#b9791a" : "#f59f00"), ticket(430, 34, -8, n ? "#a63a72" : "#e64980", mhsIcon("star", -12, 0, 21, "#fff") + mhsIcon("film", 27, 0, 12, "#fff")),
      mhsShade(503, 25), mhsMove(waiting ? "mhs-lift" : "", mhsDot(503, 18, 10, p.wood) + mhsRect(498.5, 24, 9, 22, p.wood2, 2) + mhsFill("M487 58q0 -13 16 -13t16 13Z", p.wood) + mhsRect(484, 57, 38, 7, n ? "#3a3f5c" : "#454c6e", 2)), mhsRect(484, 74, 38, 6, waiting ? MHS_TONE.warn : MHS_TONE.good, 2),
    ].join("");
  },

  // The repair bench: a broken picture while a problem is open, the kinds of problem in red; all green once solved.
  issues(n, s) {
    const p = mhsPalette(n);
    const on = s.issues.length > 0;
    const view = mhsRect(12, 7, 164, 56, "#1a4f9c") + mhsRect(12, 7, 164, 30, "#4aa3df") + mhsDot(140, 21, 8, "#ffe066") + mhsFill("M12 50L52 20L80 42L112 26L176 52V63H12Z", "#1b3f73") + mhsFill("M12 57q41 -8 82 0t82 0V63H12Z", "#0f2c55");
    const slip = (x, y, h) => mhsClip(12, y, 164, h, 0, mhsAt(x, 0, 1, view));
    const noise = [[20, 14, 30], [120, 32, 40], [40, 53, 52], [138, 54, 26]].map(([x, y, w]) => mhsRect(x, y, w, 4, "#fff", 0, 'opacity=".55"')).join("");
    const broken = view + slip(20, 20, 9) + slip(-16, 38, 8) + mhsRect(12, 20, 164, 1.6, "#ff3b6b") + mhsRect(12, 29, 110, 2, "#3bffe0") + mhsRect(60, 37, 116, 1.8, "#fff") + mhsRect(12, 46, 164, 1.6, "#ff3b6b") + mhsMove("mhs-blink", noise);
    const sign = on
      ? mhsMove("mhs-breathe", mhsFill("M94 13L118 55H70Z", "#fff", 'stroke="#fff" stroke-width="7" stroke-linejoin="round"') + mhsFill("M94 15L115.500 53H72.500Z", MHS_TONE.bad, `stroke="${MHS_TONE.bad}" stroke-width="3" stroke-linejoin="round"`) + mhsRect(91.7, 26, 4.6, 15, "#fff", 2) + mhsDot(94, 47, 2.7, "#fff"))
      : mhsMark(94, 35, "good", 15);
    const strip = "M240 77C262 81 268 60 282 62S292 78 300 74S304 66 309 66";
    const reel = mhsDot(0, 0, 29, n ? "#59607e" : "#8a93ab") + mhsDot(0, 0, 25, n ? "#7a83a3" : "#b9c1d3") + [0, 72, 144, 216, 288].map((a) => mhsDot(0, -15, 7, n ? "#2a1a24" : "#fdeef0", `transform="rotate(${a})"`)).join("") + mhsDot(0, 0, 4, "#2b3048");
    const bubble = (kind, i) => {
      const x = 316 + i * 49;
      const bad = s.issues.includes(kind);
      const color = bad ? (n ? "#ff9a9a" : MHS_TONE.bad) : n ? "#8fe0a5" : MHS_TONE.good;
      return mhsCard(p, x, 14, 41, 38, 8, bad ? MHS_TONE.bad : "") + mhsFill(`M${x + 9} 51l1 10l10 -10Z`, p.card, `stroke="${bad ? MHS_TONE.bad : p.edge}" stroke-width="${bad ? 2 : 1}" stroke-linejoin="round"`) + mhsRect(x + 9.5, 48, 12, 3.2, p.card) + mhsIcon(bad && kind !== "subtitles" ? `${kind}Off` : kind, x + 20.5, 32.5, 24, color) + (bad || !on ? mhsMark(x + 40, 15, bad ? "bad" : "good", 6) : "");
    };
    return [
      on ? mhsGlow(98, 36, 120, 54, "#ff5470", n ? 0.4 : 0.25) : "",
      mhsShade(94, 70), mhsRect(76, 66, 36, 8, p.frame), mhsRect(56, 74, 76, 6, p.frame, 2.5), mhsRect(8, 3, 172, 64, p.frame, 5), mhsClip(12, 7, 164, 56, 2, on ? broken : view), sign,
      on ? mhsLine(strip, "#23202e", 9.5) + `<path d="${strip}" stroke="#fff" stroke-width="7" stroke-dasharray="1.6 2.6" fill="none" opacity=".75"/>` + mhsLine(strip, "#6a4a7e", 4) : "", mhsShade(232, 28), mhsAt(232, 50, 1, mhsMove(on ? "" : "mhs-turn", reel)),
      ["video", "audio", "subtitles"].map(bubble).join(""),
      mhsShade(503, 27), mhsLine("M493 50V44q0 -5 5 -5h12q5 0 5 5v6", p.metal2, 3.5), `<g transform="rotate(14 489 40)">${mhsRect(486, 22, 5, 30, "#f59f00", 1.5)}${mhsRect(487.2, 10, 2.6, 13, p.metal)}</g>`, mhsIcon("wrench", 519, 33, 28, p.metal), mhsRect(476, 49, 54, 31, n ? "#a8323d" : "#e03f4c", 4), mhsRect(476, 58, 54, 3, "#000", 0, 'opacity=".2"'), mhsRect(497, 55, 12, 9, MHS_GOLD, 1.5),
    ].join("");
  },

  // The cinema's street: the next two releases on the marquee, four weeks from this Monday with the releases in their
  // app's colour, today outlined and on the clapperboard.
  calendar(n, s) {
    const p = mhsPalette(n);
    const next = s.releases.slice(0, 2);
    const stripes = (y, lean) => mhsRect(438, y, 76, 11, "#fff") + [0, 1, 2, 3, 4].map((i) => mhsFill(`M${436 + i * 17} ${lean > 0 ? y : y + 11}l8 ${lean * 11}h8.500l-8 ${-lean * 11}Z`, "#20243a")).join("");
    const bulbs = Array.from({ length: 13 }, (_, i) => mhsDot(22 + i * 10.3, 31, 1.7, i % 2 ? "#fff3bf" : MHS_GOLD)).join("");
    const lines = next.map((app, i) => mhsRect(25, 38 + i * 7.5, 11, 5, MHS_APP[app] || "#727272", 1.2) + mhsRect(40, 39 + i * 7.5, 46 + i * 12, 3, "#3b3350", 1.5) + mhsRect(128, 39 + i * 7.5, 15, 3, "#9a90ad", 1.5)).join("");
    const days = Array.from({ length: 28 }, (_, i) => {
      const x = 261 + (i % 7) * 20.8;
      const y = 23.5 + Math.floor(i / 7) * 12.8;
      const app = s.days[i];
      return mhsRect(x, y, 18.5, 10.8, app ? MHS_APP[app] || "#727272" : n ? "#3a4060" : "#eaeef6", 2) + (app ? mhsFill(`M${x + 7.3} ${y + 2.6}v5.600l5 -2.800Z`, "#fff") : "") + (i === s.weekday ? mhsRect(x - 1, y - 1, 20.5, 12.8, "none", 3, 'stroke="#e03131" stroke-width="2"') : "");
    }).join("");
    return [
      n ? mhsMoon(214, 14, 6) : mhsSun(214, 15, 7), mhsMove("mhs-drift", mhsAt(192, 32, 0.5, mhsCloud(n))),
      mhsShade(84, 84), mhsFill("M8 80V26H56V4H112V26H160V80Z", n ? "#6b3a5e" : "#c65b7c"), mhsFill("M56 4H112V26H56Z", n ? "#8a4a78" : "#e07a98"), mhsRect(4, 22, 160, 5, n ? "#8a4a78" : "#f0a0b6", 1), mhsIcon("clap", 84, 14, 17, "#fff3bf"),
      n ? mhsGlow(84, 44, 104, 40, "#ffd45a", 0.5) : "", mhsRect(14, 27, 140, 29, "#20182c", 3), mhsMove(next.length ? "mhs-glow" : "", bulbs), mhsRect(20, 35, 128, 18, "#fff9e6", 1.5), lines || mhsRect(56, 42.5, 56, 3, "#b9b0c6", 1.5),
      mhsPoster(20, 58, 13, 18, 2), mhsPoster(135, 58, 13, 18, 4), mhsRect(62, 58, 21, 22, n ? "#ffd970" : "#ffe9a8"), mhsRect(85, 58, 21, 22, n ? "#ffd970" : "#ffe9a8"), mhsLine("M80 69v4M88 69v4", "#8a5a1c", 1.6),
      mhsCard(p, 254, 6, 158, 70, 6), mhsFill("M254 19V12a6 6 0 0 1 6 -6H406a6 6 0 0 1 6 6V19Z", "#1c7ed6"), [280, 314, 352, 386].map((x) => mhsRect(x - 1.5, 2, 3, 9, p.ink, 1.5)).join(""), days,
      mhsShade(476, 34), mhsRect(438, 38, 76, 40, n ? "#31364f" : "#2f3550", 4), mhsClip(438, 27, 76, 11, 2, stripes(27, -1)), `<g transform="rotate(${next.length ? -9 : -3} 440 26)">${mhsClip(438, 14, 76, 11, 2, stripes(14, 1))}</g>`, mhsDot(443, 27, 3, "#adb5cc"), mhsText(476, 66, 22, "#fff", s.day),
    ].join("");
  },

  // The conveyor: up to three downloads with their progress, from the cloud to the disk; empty, two boxes done.
  downloads(n, s) {
    const p = mhsPalette(n);
    const on = s.downloads.length > 0;
    const parts = [["#f59f00", 3], ["#22b8cf", 4], ["#ae3ec9", 2]];
    const crate = ({ progress, paused }, i) => {
      const x = 332 - i * 98;
      const [color, art] = parts[i];
      return mhsCard(p, x - 24, 9, 84, 54, 6) + mhsPoster(x - 19, 14, 30, 44, art) + mhsRing(x + 36, 36, 17, 5, progress == null ? null : progress / 100, paused ? p.metal2 : color, p.track) + (progress == null ? "" : mhsText(x + 36, 40.5, 12, p.ink, Math.round(progress)));
    };
    const box = (x) => mhsRect(x, 33, 52, 30, n ? "#8a6540" : "#dcae74", 2) + mhsRect(x, 33, 52, 5, "#000", 1, 'opacity=".12"') + mhsRect(x + 21, 33, 10, 30, "#fff", 0, 'opacity=".35"') + mhsMark(x + 26, 50, "good", 7);
    const [defs, body] = mhsGrad(...(n ? ["#5b6785", "#3a445e"] : ["#8b98b5", "#5f6d8c"]));
    const platter = mhsDot(476, 36, 27, "none") + mhsFill("M476 36L468 11A27 27 0 0 1 486 11Z", "#fff", 'opacity=".55"') + mhsFill("M476 36L468 61A27 27 0 0 0 486 61Z", "#fff", 'opacity=".35"');
    const arm = n ? "#dfe5f2" : "#33405c";
    return [
      mhsMove(on ? "mhs-lift" : "", mhsAt(46, 37, 1.35, mhsCloud(n)) + mhsDot(48, 31, 11.5, on ? "#1c7ed6" : p.metal2) + mhsLine("M48 25v11M43 31.500l5 5l5 -5", "#fff", 2.6)), on ? mhsLine("M34 51v10M48 51v11M62 51v10", "#1c7ed6", 3, 'class="mhs-flow"') : "",
      mhsShade(226, 200), mhsRect(18, 65, 398, 11, n ? "#2a3348" : "#48536e", 5.5), Array.from({ length: 16 }, (_, i) => mhsMove(on ? "mhs-turn" : "", mhsDot(27 + i * 25.3, 70.5, 3.8, p.metal) + mhsLine(`M${24.5 + i * 25.3} 70.500h5`, p.metal2, 1.2))).join(""), mhsRect(18, 63.5, 398, 2.5, n ? "#46526f" : "#6a7694", 1), [60, 220, 380].map((x) => mhsRect(x, 75, 5, 5, p.metal2)).join(""),
      on ? s.downloads.slice(0, 3).map(crate).join("") : box(190) + box(286),
      defs, mhsShade(482, 46), mhsRect(436, 4, 92, 75, body, 7), mhsDot(476, 36, 27, n ? "#a7b2cc" : "#e6ebf5"), mhsMove(on ? "mhs-turn" : "", platter), mhsDot(476, 36, 8, n ? "#59657f" : "#8b98b5"), mhsDot(476, 36, 3, "#fff"), mhsLine("M517 62L492 45L484 41", arm, 3.5), mhsDot(517, 62, 5, arm),
      mhsRect(444, 69, 54, 5, p.track, 2.5), s.used == null ? "" : mhsRect(444, 69, 54 * s.used, 5, s.low ? MHS_TONE.bad : "#12b886", 2.5), mhsMove(on ? "mhs-blink" : "", mhsDot(520, 12, 2.4, "#5fe08a")),
    ].join("");
  },

  // The server room: the rack, the shelves of films, the storage used (red when a disk is low) and a screen lit per
  // stream, up to two.
  server(n, s) {
    const p = mhsPalette(n);
    const on = s.streams > 0;
    const units = [0, 1, 2, 3].map((i) => {
      const y = 8 + i * 17.5;
      const bays = [0, 1, 2, 3, 4, 5].map((k) => mhsRect(17 + k * 9, y + 3, 7, 8.5, n ? "#59648f" : "#7986b8", 1)).join("");
      const leds = mhsDot(80, y + 7.2, 2.4, i === 1 && s.trouble ? "#ffc531" : "#5fe08a") + (i < 3 ? mhsDot(72, y + 7.2, 2.4, "#4dabf7") : "");
      return mhsRect(13, y, 74, 14.5, n ? "#1c223c" : "#2a3254", 2.5) + (i === 3 ? bays : mhsRect(18, y + 4, 26, 2.2, "#6675a8", 1) + mhsRect(18, y + 8, 18, 2.2, "#6675a8", 1)) + mhsMove(on ? `mhs-blink${i % 2 ? " mhs-late" : ""}` : "", leds);
    }).join("");
    const spines = ["#e64980", "#4dabf7", MHS_GOLD, "#9775fa", "#38d9a9", "#ff922b", "#f1f3f5", "#748ffc", "#ff8787"];
    const shelf = (row, many) => Array.from({ length: many }, (_, i) => {
      const h = 25 + ((i * 7 + row * 3) % 5);
      const y = 39 + row * 36 - h;
      return mhsRect(129 + i * 7, y, 6.2, h, spines[(i * 2 + row * 4) % 9], 0.8) + mhsRect(130.3 + i * 7, y + 4, 3.6, 7, "#fff", 0.5, 'opacity=".55"');
    }).join("");
    const dark = n ? "#241a16" : "#5e4027";
    const film = mhsRect(369, 7, 86, 46, "#5f3dc4") + mhsDot(430, 20, 7, "#ffd8a8") + mhsFill("M369 46L394 22L414 40L432 28L455 46V53H369Z", "#2b1a63") + mhsFill("M407 22V38L421 30Z", "#fff") + mhsRect(374, 48, 76, 2.5, "#fff", 1, 'opacity=".35"') + mhsRect(374, 48, 48, 2.5, "#ff7ac8", 1);
    const sea = mhsRect(472, 38, 54, 36, "#0c8599") + mhsRect(472, 60, 54, 14, "#0b4f6c") + mhsFill("M488 60h22l-4 6h-14ZM499 43v15h-9Z", "#fff") + mhsFill("M513 43V50L519 46.500Z", "#fff");
    return [
      mhsShade(50, 48), on ? mhsGlow(50, 40, 70, 50, "#5c7cfa", 0.3) : "", mhsRect(8, 3, 84, 77, n ? "#3a4366" : "#4b5780", 5), units,
      mhsShade(180, 62), mhsRect(122, 3, 116, 77, p.wood2, 3), mhsRect(127, 8, 106, 31, dark), mhsRect(127, 44, 106, 31, dark), shelf(0, 12), shelf(1, 8), mhsPoster(214, 11, 17, 27, 1), mhsPoster(188, 47, 19, 27, 3), mhsPoster(210, 47, 19, 27, 4),
      mhsShade(292, 20), mhsCard(p, 257, 6, 70, 70, 9, s.low ? MHS_TONE.bad : ""), mhsRing(292, 38, 24, 8, s.used, s.low ? MHS_TONE.bad : "#4c6ef5", p.track), mhsIcon("disk", 292, 38, 22, p.ink),
      on ? mhsLine("M331 34C350 34 346 26 364 26", "#7048e8", 2.8, 'class="mhs-flow"') : "", s.streams > 1 ? mhsLine("M331 46C390 78 420 62 446 56", "#12b886", 2.8, 'class="mhs-flow"') : "",
      mhsShade(410, 34), mhsRect(366, 4, 92, 52, p.frame, 4), mhsRect(405, 56, 14, 6, p.frame), mhsClip(369, 7, 86, 46, 2, on ? film : mhsRect(369, 7, 86, 46, MHS_SCREEN_OFF) + mhsFill("M369 7H404L380 53H369Z", "#fff", 'opacity=".06"')), mhsRect(378, 62, 68, 4, p.wood, 1.5), mhsRect(384, 66, 4, 14, p.wood2), mhsRect(436, 66, 4, 14, p.wood2),
      mhsShade(498, 30), mhsRect(468, 34, 62, 44, p.frame, 5), mhsClip(472, 38, 54, 36, 2, s.streams > 1 ? sea : mhsRect(472, 38, 54, 36, MHS_SCREEN_OFF)),
    ].join("");
  },

  // The projection booth: the projector, the mixing desk, the remote and the cogs. The same whatever the state.
  settings(n) {
    const p = mhsPalette(n);
    const ink = "#f1f3f9";
    const spool = (x) => mhsAt(x, 15, 1, mhsMove("mhs-turn", mhsDot(0, 0, 13.5, n ? "#7a83a3" : "#aab3cc") + [0, 90, 180, 270].map((a) => mhsDot(0, -7.6, 3.6, n ? "#26263a" : "#f0f0f6", `transform="rotate(${a})"`)).join("") + mhsDot(0, 0, 2.2, "#2b3048")));
    const fader = ([v, color], i) => {
      const x = 218 + i * 18;
      return mhsRect(x - 1.5, 16, 3, 38, "#11131f", 1.5) + mhsRect(x - 1.5, 16 + 38 * v, 3, 38 * (1 - v), color, 1.5) + mhsRect(x - 6, 13 + 38 * v, 12, 7, ink, 2) + mhsRect(x - 6, 16 + 38 * v, 12, 1.3, "#454c70");
    };
    const knob = ([color, turn], i) => mhsDot(316 + i * 17, 21, 6.5, ink) + `<g transform="rotate(${turn} ${316 + i * 17} 21)">${mhsRect(315 + i * 17, 14.5, 2, 6, color, 1)}</g>`;
    const beam = mhsId();
    return [
      `<defs><linearGradient id="${beam}"><stop offset="0" stop-color="${MHS_GOLD}" stop-opacity=".75"/><stop offset="1" stop-color="${MHS_GOLD}" stop-opacity="0"/></linearGradient></defs>`, mhsMove("mhs-glow", mhsFill("M112 35L186 10V68L112 49Z", `url(#${beam})`)),
      mhsShade(66, 46), mhsLine("M56 58L38 79M76 58L94 79M66 58V79", p.metal2, 4), mhsRect(24, 26, 74, 32, n ? "#4a4f70" : "#5a6188", 5), mhsRect(98, 34, 15, 16, n ? "#6a7096" : "#7d86b3", 2), spool(42), spool(76), mhsRect(31, 33, 24, 4, "#fff", 2, 'opacity=".3"'), mhsDot(80, 44, 7, MHS_GOLD), mhsLine("M80 44l3.500 -3.500", "#7a5108", 2), mhsDot(35, 48, 2.4, "#5fe08a"), mhsDot(43, 48, 2.4, "#ae3ec9"),
      mhsTable(p, 174, 214, 65), mhsFill("M188 65L198 6H364L374 65Z", n ? "#343956" : "#454c70"), mhsFill("M194.500 59L203 11H359L367.500 59Z", n ? "#22263c" : "#2f3554"),
      [[0.3, "#ae3ec9"], [0.62, "#4dabf7"], [0.42, "#38d9a9"], [0.75, MHS_GOLD], [0.52, "#ff8787"]].map(fader).join(""), [["#ae3ec9", 40], ["#4dabf7", -50], [MHS_GOLD, 100]].map(knob).join(""),
      [1, 1, 0].map((v, i) => mhsRect(308 + i * 17, 34, 14, 8, v ? MHS_TONE.good : "#5f688f", 4) + mhsDot(308 + i * 17 + (v ? 10 : 4), 38, 3, "#fff")).join(""), mhsRect(308, 47, 48, 7, "#11131f", 1.5), [0, 1, 2, 3, 4, 5, 6].map((i) => mhsRect(310.5 + i * 6.4, 49, 4.6, 3, i < 4 ? "#5fe08a" : i < 6 ? MHS_GOLD : "#5f688f", 0.8)).join(""),
      mhsShade(427, 17), mhsRect(411, 4, 32, 75, n ? "#454b6b" : "#fff", 9, `stroke="${p.edge}"`), mhsDot(420, 12.5, 3, "#e03131"), mhsDot(427, 29, 11.5, n ? "#2b3048" : "#e6e9f3"), mhsDot(427, 29, 4.5, "#ae3ec9"), mhsFill("M427 19.300l2.600 3.200h-5.200ZM427 38.700l2.600 -3.200h-5.200ZM417.300 29l3.200 -2.600v5.200ZM436.700 29l-3.200 -2.600v5.200Z", p.ink),
      [[419, 48, "#4dabf7"], [427, 48], [435, 48, "#38d9a9"], [419, 57], [427, 57, MHS_GOLD], [435, 57]].map(([x, y, color]) => mhsDot(x, y, 2.9, color || p.metal2)).join(""), mhsRect(417, 65, 20, 6, p.metal2, 3),
      mhsMove("mhs-cog", mhsIcon("cog", 488, 44, 58, n ? "#c574d8" : "#ae3ec9")), mhsMove("mhs-cog mhs-back", mhsIcon("cog", 520, 18, 28, n ? "#7c86b5" : "#6d78a8")),
    ].join("");
  },
};

// The header's drawing for a tab. `s`: `night`, `streams` (playing now), `requests` (the last ones' tones), `issues`
// (the kinds open), `releases` (the next ones' apps), `days` (28, from this Monday: the app of a release, or empty),
// `weekday` (today in it), `day` (today's number), `downloads` ({ progress, paused }), `used` (the storage, 0 to 1, or
// null), `low` (a disk is low), `trouble` (a service is not connected).
export function mediaHubScene(tab, s) {
  mhsReset();
  return `${mhsBackdrop(tab, s.night)}<div class="wash"></div><svg class="scene scene-${tab}" viewBox="0 0 534 80" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">${MHS_SCENES[tab](s.night, s)}</svg>`;
}

export const MHS_CSS = `
  .mhs-beat, .mhs-breathe, .mhs-turn, .mhs-cog { transform-box: fill-box; transform-origin: center; }
  .mhs-beat { animation: mhs-beat ${MHP_LOOP / 4}s ease-in-out infinite; }
  .mhs-breathe { animation: mhs-breathe ${MHP_LOOP / 2}s ease-in-out infinite; }
  .mhs-turn { animation: mhs-turn ${MHP_LOOP}s linear infinite; }
  .mhs-cog { animation: mhs-cog ${MHP_LOOP}s linear infinite; }
  .mhs-back { animation-direction: reverse; }
  .mhs-lift { animation: mhs-lift ${MHP_LOOP}s ease-in-out infinite; }
  .mhs-drift { animation: mhs-drift ${MHP_LOOP * 3}s ease-in-out infinite; }
  .mhs-glow { animation: mhs-glow ${MHP_LOOP}s ease-in-out infinite; }
  .mhs-blink { animation: mhs-glow ${MHP_LOOP / 3}s steps(2) infinite; }
  .mhs-late { animation-delay: ${-MHP_LOOP / 6}s; }
  .mhs-flow { stroke-dasharray: 3 5; animation: mhs-flow ${MHP_LOOP / 2}s linear infinite; }
  @keyframes mhs-beat { 50% { transform: scale(1.15); } }
  @keyframes mhs-breathe { 50% { transform: scale(1.1); } }
  @keyframes mhs-turn { to { transform: rotate(360deg); } }
  @keyframes mhs-cog { to { transform: rotate(60deg); } }
  @keyframes mhs-lift { 50% { transform: translateY(-3px); } }
  @keyframes mhs-drift { 50% { transform: translateX(10px); } }
  @keyframes mhs-glow { 50% { opacity: .5; } }
  @keyframes mhs-flow { to { stroke-dashoffset: -16; } }
  @media (prefers-reduced-motion: reduce) { [class^="mhs-"] { animation: none; } }
`;
