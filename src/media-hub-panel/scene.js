// ── Header scene ──
// The top bar's scene: a film evening seen from behind the sofa. While something plays, two people watch a big screen
// showing a row of posters: the chosen one breathes, with its play sign. Idle, the screen is off (its standby light
// red) and the sofa empty. By night (the dark theme), the room is dark. 230 × 80, without ids.
export var MHP_LOOP = 3;
export function mediaHubScene({ night, playing }) {
  var k = (day, dark) => (night ? dark : day);
  var glow = playing ? `<animate attributeName="opacity" values="1;.55;1" dur="${MHP_LOOP}s" repeatCount="indefinite"/>` : '';
  var light = playing ? `<animate attributeName="opacity" values="${k('.09;.18;.09', '.16;.3;.16')}" dur="${MHP_LOOP}s" repeatCount="indefinite"/>` : '';
  var screen = playing
    ? `<rect x="239" y="7" width="174" height="51" fill="#2f245c" rx="1"/>
    <rect x="244" y="11" width="60" height="4" fill="#fff" rx="1" opacity=".85"/>
    <rect x="244" y="18" width="36" height="2.5" fill="#a994f0" rx="1"/>
    <rect x="246" y="25" width="27" height="28" fill="#e2574c" rx="1.5" opacity=".85"/>
    <circle cx="259.5" cy="36.76" r="6.48" fill="#ffd98a"/>
    <rect x="279" y="25" width="27" height="28" fill="#2f7fa0" rx="1.5" opacity=".85"/>
    <path d="M281 49l10.26 -14l10.26 14Z" fill="#cfeefd"/>
    <rect x="345" y="25" width="27" height="28" fill="#2f8f6a" rx="1.5" opacity=".85"/>
    <path d="M347 49l10.26 -14l10.26 14Z" fill="#e6f7c9"/>
    <rect x="378" y="25" width="27" height="28" fill="#e8890c" rx="1.5" opacity=".85"/>
    <circle cx="391.5" cy="36.76" r="6.48" fill="#fff0c9"/>
    <rect x="310" y="21" width="31" height="34" fill="#6f4bc0" rx="1.5" stroke="#fff" stroke-width="1.8"/>
    <circle cx="325.5" cy="35.28" r="7.44" fill="#ffb3dc">${glow}</circle><path d="M322 33l9 5l-9 5Z" fill="#fff"/><circle cx="409" cy="60" r="0.9" fill="#5ee79d"/>`
    : `<rect x="239" y="7" width="174" height="51" fill="#0d1016" rx="1"/>
    <path d="M239 7h78.3l-34.8 51h-43.5Z" fill="#fff" opacity=".05"/>
    <circle cx="409" cy="55" r="0.9" fill="#e5383b"/>`;
  return `<svg class="scene ${playing ? 'playing' : 'idle'}" viewBox="200 0 230 80" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">
    ${playing ? `<ellipse cx="326" cy="34" rx="116" ry="56" fill="#7b5cff" opacity="${k("0.09", "0.16")}" style="filter:blur(9px)">${light}</ellipse>` : ''}
    <rect x="236" y="4" width="180" height="58" fill="#14101f" rx="3"/>
    ${screen}
    <path d="M252 80V66q0 -8 8 -8H380q8 0 8 8V80Z" fill="${k("#5a6fb0", "#33426e")}"/>
    <path d="M296 60V80M342 60V80" stroke="${k("#43568f", "#253154")}" stroke-width="1.2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M244 80V70q0 -5 6 -5t6 5V80ZM384 80V70q0 -5 6 -5t6 5V80Z" fill="${k("#4b5f9e", "#2b385f")}"/>
    ${
      playing
        ? `<circle cx="282" cy="53" r="7" fill="#5b3a26"/>
          <circle cx="318" cy="53" r="7" fill="#c98a3c"/>
          <circle cx="277" cy="48" r="2.6" fill="#5b3a26"/>
          <path d="M300 58h38l4 14q-20 5 -44 0Z" fill="#ff8a5c"/>
          <path d="M302 62h37M301 67h39" stroke="#fff" stroke-width="1.4" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".7"/>`
        : ''
    }
    <rect x="402" y="62" width="18" height="18" fill="${k("#a87447", "#6b4d35")}" rx="1"/>
    <path d="M405 52h12l-1.5 10h-9Z" fill="#fff"/>
    <path d="M408.5 53l.8 8M413.5 53l-.8 8" stroke="#e5383b" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="406" cy="50.5" r="2.1" fill="#ffe9a8"/>
    <circle cx="410" cy="49" r="2.1" fill="#ffe9a8"/>
    <circle cx="414" cy="50.5" r="2.1" fill="#ffe9a8"/>
    <circle cx="412" cy="48" r="2.1" fill="#ffe9a8"/>
  </svg>`;
}
