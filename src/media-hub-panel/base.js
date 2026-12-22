/**
 * media-hub-panel — Media Hub's sidebar panel: Home (search, now playing and the Seerr carousels, a title's page in a
 * drawer with its request), Requests, Calendar (coming up), Downloads, Server (streams, disks, libraries, services) and
 * Settings (administrators). Talks to the integration over its WebSocket commands (media_hub/state, /home, /search,
 * /details, /request, /request_options, /moderate, /users, /save, /refresh). Its layout follows the other ha-* panels:
 * an illustrated header across the whole width, the tabs under it, the current tab in the address.
 * https://github.com/juju35/ha-media-hub
 */
export var MEDIA_HUB_PANEL_VERSION = '1.13.0';

export var MHP_TABS = ['home', 'requests', 'issues', 'calendar', 'downloads', 'server', 'settings'];
// The Settings tab is the administrators' only.
export var MHP_USER_TABS = ['home', 'requests', 'issues', 'calendar', 'downloads', 'server'];
export var MHP_FILTERS = ['all', 'mine', 'pending', 'approved', 'processing', 'available', 'declined', 'failed'];
// Home's carousels, in their order (keys of media_hub/home's answer).
export var MHP_ROWS = ['recent', 'trending', 'movies', 'tv', 'upcoming'];
export var MHP_ACCENT = '#ae3ec9';
// A title's or a request's status → its tone (the ha-* tile colours).
export var MHP_TONES = { available: 'ok', partial: 'ok', processing: 'info', approved: 'info', pending: 'warn', declined: 'bad', failed: 'bad', completed: 'ok', unknown: 'idle', deleted: 'idle' };
export var MHP_APPS = { jellyfin: 'Jellyfin', plex: 'Plex', emby: 'Emby', embymedia: 'Emby', music_assistant: 'Music Assistant', tautulli: 'Tautulli', sonarr: 'Sonarr', radarr: 'Radarr', lidarr: 'Lidarr', qbittorrent: 'qBittorrent', transmission: 'Transmission', sabnzbd: 'SABnzbd', deluge: 'Deluge', nzbget: 'NZBGet', overseerr: 'Seerr', seerr: 'Seerr' };
export var MHP_ICONS = {
  tv: 'M21,3H3C1.89,3 1,3.89 1,5V17A2,2 0 0,0 3,19H8V21H16V19H21A2,2 0 0,0 23,17V5C23,3.89 22.1,3 21,3M21,17H3V5H21M16,11L9,15V7',
  search: 'M9.5,3A6.5,6.5 0 0,1 16,9.5C16,11.11 15.41,12.59 14.44,13.73L14.71,14H15.5L20.5,19L19,20.5L14,15.5V14.71L13.73,14.44C12.59,15.41 11.11,16 9.5,16A6.5,6.5 0 0,1 3,9.5A6.5,6.5 0 0,1 9.5,3M9.5,5C7,5 5,7 5,9.5C5,12 7,14 9.5,14C12,14 14,12 14,9.5C14,7 12,5 9.5,5Z',
  refresh: 'M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z',
  play: 'M8,5.14V19.14L19,12.14L8,5.14Z',
  pause: 'M14,19H18V5H14M6,19H10V5H6V19Z',
  stop: 'M18,18H6V6H18V18Z',
  skip: 'M16,18H18V6H16M6,18L14.5,12L6,6V18Z',
  speed: 'M12,16A3,3 0 0,1 9,13C9,11.88 9.61,10.9 10.5,10.39L20.21,4.77L14.68,14.35C14.18,15.33 13.17,16 12,16M12,3C13.81,3 15.5,3.5 16.97,4.32L14.87,5.53C14,5.19 13,5 12,5A8,8 0 0,0 4,13C4,15.21 4.89,17.21 6.34,18.65H6.35C6.74,19.04 6.74,19.67 6.35,20.06C5.96,20.45 5.32,20.45 4.93,20.07V20.07C3.12,18.26 2,15.76 2,13A10,10 0 0,1 12,3M22,13C22,15.76 20.88,18.26 19.07,20.07C18.68,20.45 18.05,20.45 17.66,20.06C17.27,19.67 17.27,19.04 17.66,18.65C19.11,17.2 20,15.21 20,13C20,12 19.81,11 19.46,10.1L20.67,8C21.5,9.5 22,11.18 22,13Z',
  ok: 'M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z',
  close: 'M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z',
  plus: 'M19,13H13V19H11V13H5V11H11V5H13V11H19V13Z',
  star: 'M12,17.27L18.18,21L16.54,13.97L22,9.24L14.81,8.62L12,2L9.19,8.62L2,9.24L7.45,13.97L5.82,21L12,17.27Z',
  open: 'M14,3V5H17.59L7.76,14.83L9.17,16.24L19,6.41V10H21V3M19,19H5V5H12V3H5C3.89,3 3,3.9 3,5V19A2,2 0 0,0 5,21H19A2,2 0 0,0 21,19V12H19V19Z',
  left: 'M15.41,16.58L10.83,12L15.41,7.41L14,6L8,12L14,18L15.41,16.58Z',
  down: 'M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z',
  right: 'M8.59,16.58L13.17,12L8.59,7.41L10,6L16,12L10,18L8.59,16.58Z',
  movie: 'M18,4L20,8H17L15,4H13L15,8H12L10,4H8L10,8H7L5,4H4A2,2 0 0,0 2,6V18A2,2 0 0,0 4,20H20A2,2 0 0,0 22,18V4H18Z',
  warn: 'M13,14H11V10H13M13,18H11V16H13M1,21H23L12,2L1,21Z',
  trash: 'M19,4H15.5L14.5,3H9.5L8.5,4H5V6H19M6,19A2,2 0 0,0 8,21H16A2,2 0 0,0 18,19V7H6V19Z',
  edit: 'M20.71,7.04C21.1,6.65 21.1,6 20.71,5.63L18.37,3.29C18,2.9 17.35,2.9 16.96,3.29L15.12,5.12L18.87,8.87M3,17.25V21H6.75L17.81,9.93L14.06,6.18L3,17.25Z',
  dice: 'M5,3H19A2,2 0 0,1 21,5V19A2,2 0 0,1 19,21H5A2,2 0 0,1 3,19V5A2,2 0 0,1 5,3M7,5A2,2 0 0,0 5,7A2,2 0 0,0 7,9A2,2 0 0,0 9,7A2,2 0 0,0 7,5M17,15A2,2 0 0,0 15,17A2,2 0 0,0 17,19A2,2 0 0,0 19,17A2,2 0 0,0 17,15M17,5A2,2 0 0,0 15,7A2,2 0 0,0 17,9A2,2 0 0,0 19,7A2,2 0 0,0 17,5M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10M7,15A2,2 0 0,0 5,17A2,2 0 0,0 7,19A2,2 0 0,0 9,17A2,2 0 0,0 7,15Z',
  disk: 'M6,2H18A2,2 0 0,1 20,4V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V4A2,2 0 0,1 6,2M12,4A6,6 0 0,0 6,10C6,13.31 8.69,16 12.1,16L11.22,13.77C10.95,13.29 11.11,12.68 11.59,12.4L12.45,11.9C12.93,11.63 13.54,11.79 13.82,12.27L15.74,14.69C17.12,13.59 18,11.9 18,10A6,6 0 0,0 12,4M12,9A1,1 0 0,1 13,10A1,1 0 0,1 12,11A1,1 0 0,1 11,10A1,1 0 0,1 12,9Z',
};

export var mhpEsc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export var mhpIcon = (name, cls) => `<svg class="${cls || 'ic'}" viewBox="0 0 24 24" aria-hidden="true"><path d="${MHP_ICONS[name] || ''}"/></svg>`;
export var mhpFill = (text, values) => String(text).replace(/\{(\w+)\}/g, (m, k) => (values[k] == null ? m : values[k]));
// An app's logo: Home Assistant's brand image of its integration.
export var mhpBrand = (domain, dark) => `https://brands.home-assistant.io/_/${encodeURIComponent(domain)}/${dark ? 'dark_' : ''}icon.png`;
// A poster or a backdrop through the integration (/api/media_hub/image/<size>/<file>), never straight from TMDB.
export var MHP_FILE = /^\/?[A-Za-z0-9_-]{6,64}\.(?:jpg|jpeg|png|svg|webp)$/;
export var mhpImage = (path, size) => (path && MHP_FILE.test(path) ? `/api/media_hub/image/${size || 'w342'}/${path.replace(/^\//, '')}` : '');
// Two colours from a title, for the poster's place while it loads (or when there is none).
export var MHP_HUES = [['#7048e8', '#e64980'], ['#1098ad', '#74c0fc'], ['#f08c00', '#ffd43b'], ['#2f9e44', '#a9e34b'], ['#d6336c', '#ff8787'], ['#4263eb', '#91a7ff']];
export var mhpHue = (title) => {
  var h = 0;
  for (var c of String(title)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return MHP_HUES[h % MHP_HUES.length];
};
// An episode's code: S02E05.
export var mhpEp = (s, e) => (s != null && e != null ? `S${String(s).padStart(2, '0')}E${String(e).padStart(2, '0')}` : '');
// A size in bytes, in base 1024 (KiB / MiB / GiB with 2 / 1 / 0 decimals).
export var mhpBytes = (b) => {
  var units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
  var v = Number(b);
  var u = 0;
  while (v >= 1024 && u < units.length - 1) {
    v /= 1024;
    u += 1;
  }
  return `${u === 0 ? Math.round(v) : v.toFixed(u === 1 ? 2 : u === 2 ? 1 : 0)} ${units[u]}`;
};
export var mhpFolderLabel = (f, t) => (f.free > 0 ? `${f.path} (${mhpFill(t.free, { free: mhpBytes(f.free) })})` : f.path);
