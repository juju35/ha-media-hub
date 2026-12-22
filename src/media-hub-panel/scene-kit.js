// ── Header scenes: the drawing kit ──
// The bricks of the tabs' header scenes (scene.js): shapes, posters, clouds, furniture. Every scene is 534 × 80, its
// ground at y = 80. The gradients' and clips' ids are numbered from `mhsReset()`, so the same state gives the same
// markup and the header is not redrawn for nothing.
const MHS_ICONS = {
  star: 'M12,17.27L18.18,21L16.54,13.97L22,9.24L14.81,8.62L12,2L9.19,8.62L2,9.24L7.45,13.97L5.82,21L12,17.27Z',
  film: 'M18,9H16V7H18M18,13H16V11H18M18,17H16V15H18M8,9H6V7H8M8,13H6V11H8M8,17H6V15H8M18,3V5H16V3H8V5H6V3H4V21H6V19H8V21H16V19H18V21H20V3H18Z',
  videoOff: 'M3.27,2L2,3.27L4.73,6H4A1,1 0 0,0 3,7V17A1,1 0 0,0 4,18H16C16.2,18 16.39,17.92 16.54,17.82L19.73,21L21,19.73M21,6.5L17,10.5V7A1,1 0 0,0 16,6H9.82L21,17.18V6.5Z',
  video: 'M17,10.5V7A1,1 0 0,0 16,6H4A1,1 0 0,0 3,7V17A1,1 0 0,0 4,18H16A1,1 0 0,0 17,17V13.5L21,17.5V6.5L17,10.5Z',
  audioOff: 'M12,4L9.91,6.09L12,8.18M4.27,3L3,4.27L7.73,9H3V15H7L12,20V13.27L16.25,17.53C15.58,18.04 14.83,18.46 14,18.7V20.77C15.38,20.45 16.63,19.82 17.68,18.96L19.73,21L21,19.73L12,10.73M19,12C19,12.94 18.8,13.82 18.46,14.64L19.97,16.15C20.62,14.91 21,13.5 21,12C21,7.72 18,4.14 14,3.23V5.29C16.89,6.15 19,8.83 19,12M16.5,12C16.5,10.23 15.5,8.71 14,7.97V10.18L16.45,12.63C16.5,12.43 16.5,12.21 16.5,12Z',
  audio: 'M14,3.23V5.29C16.89,6.15 19,8.83 19,12C19,15.17 16.89,17.84 14,18.7V20.77C18,19.86 21,16.28 21,12C21,7.72 18,4.14 14,3.23M16.5,12C16.5,10.23 15.5,8.71 14,7.97V16C15.5,15.29 16.5,13.76 16.5,12M3,9V15H7L12,20V4L7,9H3Z',
  subtitles: 'M20,4A2,2 0 0,1 22,6V18A2,2 0 0,1 20,20H4A2,2 0 0,1 2,18V6A2,2 0 0,1 4,4H20M20,18V6H4V18H20M6,10H8V12H6V10M6,14H14V16H6V14M16,14H18V16H16V14M10,10H18V12H10V10Z',
  wrench: 'M22.7,19L13.6,9.9C14.5,7.6 14,4.9 12.1,3C10.1,1 7.1,0.6 4.7,1.7L9,6L6,9L1.6,4.7C0.4,7.1 0.9,10.1 2.9,12.1C4.8,14 7.5,14.5 9.8,13.6L18.9,22.7C19.3,23.1 19.9,23.1 20.3,22.7L22.6,20.4C23.1,20 23.1,19.3 22.7,19Z',
  clap: 'M20.84 2.18L16.91 2.96L19.65 6.5L21.62 6.1L20.84 2.18M13.97 3.54L12 3.93L14.75 7.46L16.71 7.07L13.97 3.54M9.07 4.5L7.1 4.91L9.85 8.44L11.81 8.05L9.07 4.5M4.16 5.5L3.18 5.69A2 2 0 0 0 1.61 8.04L2 10L6.9 9.03L4.16 5.5M2 10V20C2 21.11 2.9 22 4 22H20C21.11 22 22 21.11 22 20V10H2Z',
  disk: 'M6,2H18A2,2 0 0,1 20,4V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V4A2,2 0 0,1 6,2M12,4A6,6 0 0,0 6,10C6,13.31 8.69,16 12.1,16L11.22,13.77C10.95,13.29 11.11,12.68 11.59,12.4L12.45,11.9C12.93,11.63 13.54,11.79 13.82,12.27L15.74,14.69C17.12,13.59 18,11.9 18,10A6,6 0 0,0 12,4M12,9A1,1 0 0,1 13,10A1,1 0 0,1 12,11A1,1 0 0,1 11,10A1,1 0 0,1 12,9M7,18A1,1 0 0,0 6,19A1,1 0 0,0 7,20A1,1 0 0,0 8,19A1,1 0 0,0 7,18M12.09,13.27L14.58,19.58L17.17,18.08L12.95,12.77L12.09,13.27Z',
  cog: 'M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z',
};
let mhsCount = 0;
export const mhsId = () => `mhs${(mhsCount += 1)}`;
export const mhsReset = () => {
  mhsCount = 0;
};
export const mhsRect = (x, y, w, h, fill, rx = 0, more = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"${rx ? ` rx="${rx}"` : ""} ${more}/>`;
export const mhsDot = (x, y, r, fill, more = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${more}/>`;
export const mhsFill = (d, fill, more = "") => `<path d="${d}" fill="${fill}" ${more}/>`;
export const mhsLine = (d, stroke, w = 1.4, more = "") => `<path d="${d}" stroke="${stroke}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round" ${more}/>`;
export const mhsText = (x, y, size, fill, text) => `<text x="${x}" y="${y}" font-size="${size}" font-weight="700" fill="${fill}" text-anchor="middle">${text}</text>`;
export const mhsAt = (x, y, s, content, turn = 0) => `<g transform="translate(${x} ${y})${turn ? ` rotate(${turn})` : ""} scale(${s})">${content}</g>`;
export const mhsMove = (cls, content) => (cls ? `<g class="${cls}">${content}</g>` : content);
export const mhsIcon = (name, x, y, size, fill) => `<path transform="translate(${x - size / 2} ${y - size / 2}) scale(${size / 24})" d="${MHS_ICONS[name]}" fill="${fill}"/>`;
// A vertical gradient: [its definition, the fill that uses it]
export const mhsGrad = (a, b) => {
  const id = mhsId();
  return [`<defs><linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient></defs>`, `url(#${id})`];
};
export const mhsGlow = (x, y, rx, ry, color, opacity) => {
  const id = mhsId();
  return `<defs><radialGradient id="${id}"><stop offset="0" stop-color="${color}" stop-opacity="${opacity}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient></defs><ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="url(#${id})"/>`;
};
export const mhsClip = (x, y, w, h, r, content) => {
  const id = mhsId();
  return `<defs><clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}"/></clipPath></defs><g clip-path="url(#${id})">${content}</g>`;
};
export const mhsShade = (x, rx) => `<ellipse cx="${x}" cy="80" rx="${rx}" ry="1.8" fill="#0b1d33" opacity=".2"/>`;
export const MHS_TONE = { good: "#2f9e44", warn: "#f08c00", bad: "#e03131" };
// A state's badge on an object: a tick, a clock (waiting) or a cross
export const mhsMark = (x, y, tone, r) => {
  const sign = { good: "M-3 .2l2.2 2.3l4.2 -4.8", warn: "M0 -3.8V0l2.6 1.8", bad: "M-2.7 -2.7l5.4 5.4M2.7 -2.7l-5.4 5.4" }[tone];
  return mhsAt(x, y, 1, mhsDot(0, 0, r + 1.6, "#fff") + mhsDot(0, 0, r, MHS_TONE[tone]) + mhsAt(0, 0, r / 7, mhsLine(sign, "#fff", 1.8)));
};
// A gauge: `v` from 0 to 1, or null (its track only)
export const mhsRing = (x, y, r, w, v, color, track) => {
  const l = 2 * Math.PI * r;
  const arc = v == null || v <= 0 ? "" : `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${color}" stroke-width="${w}" stroke-linecap="round" stroke-dasharray="${(l * Math.min(1, v)).toFixed(1)} ${l.toFixed(1)}" transform="rotate(-90 ${x} ${y})"/>`;
  return mhsDot(x, y, r, "none", `stroke="${track}" stroke-width="${w}"`) + arc;
};
export const mhsPalette = (n) => ({
  card: n ? "#2c3049" : "#fff", edge: n ? "#565d80" : "#cbd0df", ink: n ? "#e6e8f4" : "#2c3350", frame: n ? "#454463" : "#14121f",
  wood: n ? "#7a5a3c" : "#c98f55", wood2: n ? "#533b26" : "#9c6a3a", metal: n ? "#6a7390" : "#c3cad8", metal2: n ? "#474f6b" : "#98a2b6", track: n ? "#191c2d" : "#e3e7f1",
});
export const mhsCard = (p, x, y, w, h, r, edge) => mhsRect(x + 1, y + 2, w, h, "#0b1030", r, 'opacity=".14"') + mhsRect(x, y, w, h, p.card, r, `stroke="${edge || p.edge}" stroke-width="${edge ? 2 : 1}"`);
export const mhsTable = (p, x, w, y) => mhsShade(x + w / 2, w / 2) + mhsRect(x + 9, y + 4, 5, 76 - y, p.wood2) + mhsRect(x + w - 14, y + 4, 5, 76 - y, p.wood2) + mhsRect(x, y, w, 5, p.wood, 2);

// Invented posters: two colours of sky, a picture on a 30 × 42 grid, the title as two strokes
const MHS_POSTERS = [
  ["#ff8a5c", "#c2255c", '<circle cx="20" cy="12" r="5.5" fill="#fff3bf"/><path d="M0 30L10 16L17 25L23 19L30 28V42H0Z" fill="#5c1238" opacity=".75"/>'],
  ["#22b8cf", "#1a4f9c", '<path d="M6 27H24L20 32H9Z" fill="#fff"/><path d="M15 7V25H6ZM16.5 11L23 25H16.5Z" fill="#e7f9ff"/><path d="M0 31q7.500 -3 15 0t15 0V42H0Z" fill="#12356e" opacity=".8"/>'],
  ["#9775fa", "#3b2a86", '<circle cx="15" cy="17" r="8" fill="#e5dbff"/><ellipse cx="15" cy="17" rx="13" ry="3" fill="none" stroke="#ffd8a8" stroke-width="1.6" transform="rotate(-18 15 17)"/><g fill="#fff"><circle cx="5" cy="6" r=".8"/><circle cx="25" cy="8" r=".8"/><circle cx="6" cy="28" r=".8"/><circle cx="24" cy="27" r=".8"/></g>'],
  ["#69db7c", "#087f5b", '<path d="M15 6L24 22H6ZM15 13L26 31H4Z" fill="#e6fcf5" opacity=".9"/><path d="M13.500 31h3v4h-3Z" fill="#5b3a1e"/>'],
  ["#f783ac", "#862e9c", '<path d="M15 30C-2 19 6 5 15 14C24 5 32 19 15 30Z" fill="#fff0f6"/>'],
];
export const mhsPoster = (x, y, w, h, i, edge) => {
  const [a, b, picture] = MHS_POSTERS[i % MHS_POSTERS.length];
  const [defs, sky] = mhsGrad(a, b);
  const art = `<g transform="translate(${x} ${y}) scale(${w / 30} ${h / 42})">${mhsRect(0, 0, 30, 42, sky)}${picture}${mhsRect(0, 34.5, 30, 8, b, 0, 'opacity=".75"')}${mhsRect(5, 36, 20, 1.9, "#fff", 1)}${mhsRect(9, 39, 12, 1.2, "#fff", 0.6, 'opacity=".6"')}</g>`;
  return mhsRect(x + 1, y + 2, w, h, "#000", 2.5, 'opacity=".22"') + defs + mhsClip(x, y, w, h, 2.5, art) + (edge ? mhsRect(x - 1, y - 1, w + 2, h + 2, "none", 3.5, `stroke="${edge}" stroke-width="2"`) : "");
};
export const mhsCloud = (n) => {
  const [defs, fill] = mhsGrad(...(n ? ["#5a6f92", "#36486a"] : ["#ffffff", "#cfe1f2"]));
  return `${defs}<path fill="${fill}" d="M-20 7.600a7.300 7.300 0 0 1 -1 -14.500a9.500 9.500 0 0 1 14.500 -8.500a12 12 0 0 1 22.500 2.900a9 9 0 0 1 9.500 9.300a5.500 5.500 0 0 1 .5 10.800Z"/>${mhsLine("M-15 -6a9 9 0 0 1 9 -7M-1 -17a11 11 0 0 1 9 -2.4", "#fff", 1.6, `opacity="${n ? 0.22 : 1}"`)}${mhsLine("M-7 3a7 7 0 0 1 9 -5M9 4a8 8 0 0 1 9 -6", n ? "#2c3c5b" : "#b7cfe6", 1.5, 'opacity=".75"')}`;
};
export const mhsSun = (x, y, r) => mhsGlow(x, y, r * 3, r * 3, "#ffdf70", 0.75) + mhsDot(x, y, r, "#ffc022") + mhsDot(x - r * 0.25, y - r * 0.3, r * 0.55, "#fff3ad", 'opacity=".55"');
export const mhsMoon = (x, y, r) => mhsGlow(x, y, r * 3, r * 3, "#dfe8ff", 0.4) + mhsDot(x, y, r, "#f1ecd2") + `<g fill="#d6cfae" opacity=".8">${mhsDot(x - 2, y - 1.5, r * 0.24, "inherit")}${mhsDot(x + 2, y + 1.4, r * 0.3, "inherit")}</g>`.replace(/ fill="inherit"/g, "");
export const mhsPlant = (n, x, k) => mhsShade(x, 11 * k) + mhsAt(x, 80, k,
  mhsFill("M0 -10Q-9 -16 -10 -27Q-1 -22 0 -10M0 -10Q9 -15 11 -25Q2 -21 0 -10M0 -10Q-3 -22 1 -33Q5 -22 0 -10M0 -10Q-10 -10 -14 -17Q-5 -18 0 -10M0 -10Q9 -9 14 -15Q6 -17 0 -10", n ? "#2f7a4e" : "#4aa564") +
  mhsLine("M0 -10Q-5 -18 -9 -25M0 -10Q5 -17 10 -24M0 -10Q0 -22 1 -31", n ? "#235e3b" : "#2f8048", 0.8) + mhsFill("M-7 -11H7L5 0H-5Z", n ? "#8a4a2c" : "#d0744a") + mhsRect(-8, -13, 16, 3.2, n ? "#9b5635" : "#e08a5e", 1));
export const mhsSofa = (n) => {
  const [a, b, seam] = n ? ["#8a63c9", "#5f409b", "#42296f"] : ["#b48af0", "#8a5cd6", "#6a3fb3"];
  const [defs, fill] = mhsGrad(a, b);
  return `${defs}<ellipse cx="35" cy="0" rx="38" ry="2" fill="#000" opacity=".16"/>${mhsLine("M8 -4v4M62 -4v4", n ? "#3c2b20" : "#7a5438", 2.6)}${mhsFill("M8 -28Q8 -33 13 -33H57Q62 -33 62 -28V-10H8Z", fill)}${mhsRect(8, -17, 54, 10, a, 2.5)}${mhsLine("M35 -32V-7M10 -7.500H60", seam, 1)}${mhsFill("M0 -18Q0 -23 5 -23Q10 -23 10 -18V-4H2Q0 -4 0 -6ZM60 -18Q60 -23 65 -23Q70 -23 70 -18V-6Q70 -4 68 -4H60Z", fill, `stroke="${seam}" stroke-width=".7"`)}${mhsRect(13, -28, 13, 12, "#ffd166", 2.5, 'transform="rotate(-8 19 -22)"')}`;
};
