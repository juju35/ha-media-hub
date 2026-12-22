// ── Phones: the header ──
// Home Assistant keeps a panel clear of the screen's edges (the status bar, a camera or a status capsule at the side) by
// padding around it. The header, the tabs and the folded bar are drawn up to the edges all the same, their content
// staying clear: the padding is measured on the element around the panel and handed to the styles as `--ph-t`, `--ph-r`
// and `--ph-l` (0 where there is none). With `phone_header: tall`, a panel under 600 px gets a 118 px header, the scene
// under the title and the buttons (`ph-tall` on the panel).
export const mediaHubPhone = (host, choice) => {
  const around = host.parentElement;
  const style = around && typeof getComputedStyle === "function" ? getComputedStyle(around) : null;
  const px = (side) => Math.max(0, Math.round(Number.parseFloat(style?.[`padding${side}`]) || 0));
  // Not laid out yet (its first render): the page's width, until the next measure
  const width = host.clientWidth || globalThis.innerWidth || 0;
  for (const [name, side] of [["t", "Top"], ["r", "Right"], ["l", "Left"]]) host.style?.setProperty?.(`--ph-${name}`, `${px(side)}px`);
  host.toggleAttribute?.("ph-tall", choice === "tall" && width > 0 && width < 600);
};

/** Keeps the header measured: when the panel comes in, when the window changes, and on `_phone()` after a new setting. */
export const mediaHubPhoneWatch = (Panel, choice) => {
  const { connectedCallback, disconnectedCallback } = Panel.prototype;
  Panel.prototype._phone = function () {
    mediaHubPhone(this, choice(this));
  };
  Panel.prototype.connectedCallback = function (...args) {
    this._onPhone ??= () => this._phone();
    globalThis.addEventListener?.("resize", this._onPhone);
    this._phone();
    return connectedCallback?.apply(this, args);
  };
  Panel.prototype.disconnectedCallback = function (...args) {
    globalThis.removeEventListener?.("resize", this._onPhone);
    return disconnectedCallback?.apply(this, args);
  };
};

export const MEDIA_HUB_PHONE_CSS = `
  .top { margin:calc(-1 * var(--ph-t,0px)) calc(-1 * var(--ph-r,0px)) 0 calc(-1 * var(--ph-l,0px)); }
  /* A see-through border at the sides: the row's background runs under it, no tab does. */
  .tabbar, .pf-fold { margin-inline:calc(-1 * var(--ph-l,0px)) calc(-1 * var(--ph-r,0px)); border-inline:0 solid transparent;
    border-left-width:var(--ph-l,0px); border-right-width:var(--ph-r,0px); }
  .pf-fold { padding-top:var(--ph-t,0px); }
  .top { height:calc(90px + var(--ph-t,0px)); }
  .bar { top:var(--ph-t,0px); left:calc(24px + var(--ph-l,0px)); right:calc(24px + var(--ph-r,0px)); }
  :host([ph-tall]) .top { height:calc(118px + var(--ph-t,0px)); }
  :host([ph-tall]) .bar { bottom:66px; }
  :host([ph-tall]) .scene { display:block; right:calc(12px + var(--ph-r,0px)); width:calc(100% - 24px - var(--ph-l,0px) - var(--ph-r,0px)); height:58px; opacity:1; }
  :host([ph-tall]) .wash { display:block; width:100%; bottom:auto; height:calc(66px + var(--ph-t,0px)); background:linear-gradient(180deg, rgba(255,255,255,.68) 60%, rgba(255,255,255,0)); }
  :host([ph-tall]) .night .wash { background:linear-gradient(180deg, rgba(14,14,28,.68) 60%, rgba(14,14,28,0)); }
`;
