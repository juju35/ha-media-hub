// ── Links: the open title or person in the address (?title=movie-603, ?person=287), and the names that open a page ──
import { mhpEsc } from "./base.js";

const MHL_TITLE = /^(movie|tv)-([1-9]\d{0,9})$/;
const MHL_PERSON = /^[1-9]\d{0,9}$/;

/** The title or the person an address points to, or null. */
export function mhlTarget(search) {
  const params = new URLSearchParams(search);
  const title = MHL_TITLE.exec(params.get("title") || "");
  if (title) return { type: title[1], id: Number(title[2]) };
  const person = params.get("person") || "";
  return MHL_PERSON.test(person) ? { personId: Number(person) } : null;
}

/** The address of a page of the drawer (null: of the panel alone), on a tab. */
export function mhlUrl(href, det, tab) {
  const url = new URL(href);
  url.searchParams.delete("title");
  url.searchParams.delete("person");
  if (tab) url.searchParams.set("tab", tab);
  if (det?.personId) url.searchParams.set("person", det.personId);
  else if (det?.id) url.searchParams.set("title", `${det.type}-${det.id}`);
  return url.toString();
}

/** Whether two pages of the drawer are the same title or the same person. */
export function mhlSame(a, b) {
  if (!a || !b) return false;
  return a.personId || b.personId ? a.personId === b.personId : a.type === b.type && a.id === b.id;
}

/** A row's title, opening its page (plain text when Seerr gave no TMDB id). `key` tells the row apart. */
export function mhlName(type, id, title, key) {
  if (!type || !id) return `<span class="nm">${mhpEsc(title)}</span>`;
  return `<button type="button" class="nm" data-name="${mhpEsc(key)}" data-act="open" data-type="${mhpEsc(type)}" data-id="${mhpEsc(id)}">${mhpEsc(title)}</button>`;
}
