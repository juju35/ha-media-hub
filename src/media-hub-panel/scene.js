// ── Header scene ──
// jscpd:ignore-start
// The living room of ha-media-server-card's header (each repository keeps its own copy): the television on its stand,
// a speaker, a lamp and the arm of the sofa. While something plays, the screen shows a picture that breathes and a
// play sign; idle, the screen is off. By night (the dark theme), the room is dark and the lamp is lit. 200 × 80.
export var MHP_LOOP = 3;
export function mediaHubScene({ night, playing }) {
  var tv = night ? '#0e0c13' : '#1d1b26';
  var sofa = night ? ['#4b3f6b', '#40365c'] : ['#8e7cc3', '#7b68b0'];
  var glow = playing ? `<animate attributeName="opacity" values=".12;.32;.12" dur="${MHP_LOOP}s" repeatCount="indefinite"/>` : '';
  var shift = playing ? `<animateTransform attributeName="gradientTransform" type="translate" values="0 0;.25 0;0 0" dur="${MHP_LOOP}s" repeatCount="indefinite"/>` : '';
  var screen = playing
    ? `<rect x="73" y="13" width="80" height="44" rx="1" fill="url(#mhp-screen)"/>
       <circle cx="96" cy="30" r="9" fill="#fff" opacity=".18">${glow}</circle>
       <path d="M74 54 L96 38 L112 48 L130 34 L152 50 L152 56 L74 56Z" fill="#000" opacity=".18"/>
       <path d="M108 30 L108 42 L118 36Z" fill="#fff" opacity=".9"/>`
    : `<rect x="73" y="13" width="80" height="44" rx="1" fill="${night ? '#16131d' : '#2b2836'}"/><path d="M78 16 L100 16 L80 34Z" fill="#fff" opacity=".05"/>`;
  return `<svg class="scene" viewBox="0 0 200 80" preserveAspectRatio="xMaxYMax meet" aria-hidden="true">
    <defs><linearGradient id="mhp-screen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7048e8"/><stop offset="1" stop-color="#e64980"/>${shift}</linearGradient></defs>
    <rect x="70" y="10" width="86" height="50" rx="3" fill="${tv}"/>${screen}
    <path d="M76 27l11 -11m-5 14 14 -14" stroke="#fff" opacity=".15" stroke-width="2"/><circle cx="150" cy="58.5" r=".9" fill="${playing ? "#5ee79d" : "#dc686a"}"/><rect x="104" y="60" width="18" height="4" fill="${tv}"/>
    <rect x="60" y="64" width="110" height="6" rx="1" fill="${night ? '#4a372f' : '#6d4c41'}"/>
    <rect x="164" y="34" width="12" height="30" rx="2" fill="${night ? '#241f2c' : '#3b3346'}"/><circle cx="170" cy="44" r="3" fill="#6b5f7a"/><circle cx="170" cy="55" r="4" fill="#6b5f7a"/>
    <path d="M8 80 V58 Q8 50 16 50 H52 Q60 50 60 58 V80Z" fill="${sofa[0]}"/><rect x="4" y="60" width="60" height="20" rx="6" fill="${sofa[1]}"/>
    <path d="M8 70h52M34 61v18" stroke="#f8e8ff" opacity=".36"/><rect x="15" y="53" width="14" height="12" rx="3" fill="#e1ae55" transform="rotate(-12 22 59)"/><circle cx="170" cy="55" r="2" fill="#212234"/><circle cx="170" cy="44" r="1.4" fill="#212234"/><rect x="182" y="40" width="3" height="28" fill="#6b5f7a"/><path d="M176 40 H192 L188 30 H180Z" fill="${night ? '#ffd75e' : '#ffe8a3'}"/>
    ${night ? '<path d="M178 40 L170 72 H198 L190 40Z" fill="#ffd75e" opacity=".12"/>' : ''}
  </svg>`;
}
// jscpd:ignore-end
