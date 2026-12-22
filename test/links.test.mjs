import assert from "node:assert/strict";
import { test } from "node:test";
import { mhlName, mhlSame, mhlTarget, mhlUrl } from "../src/media-hub-panel/links.js";

test("an address points to a title or a person, and nothing else", () => {
  assert.deepEqual(mhlTarget("?tab=home&title=movie-603"), { type: "movie", id: 603 });
  assert.deepEqual(mhlTarget("?title=tv-1399"), { type: "tv", id: 1399 });
  assert.deepEqual(mhlTarget("?person=287"), { personId: 287 });
  for (const bad of ["", "?tab=home", "?title=603", "?title=movie-0", "?title=album-3", "?title=movie-3x", "?person=abc", "?person=-1"]) assert.equal(mhlTarget(bad), null, bad);
});

test("an address carries one page, and keeps the rest", () => {
  const base = "http://ha.test/media-hub?tab=home&kiosk=1";
  const title = mhlUrl(base, { type: "movie", id: 603 }, "requests");
  assert.equal(title, "http://ha.test/media-hub?tab=requests&kiosk=1&title=movie-603");
  const person = mhlUrl(title, { personId: 287 });
  assert.equal(person, "http://ha.test/media-hub?tab=requests&kiosk=1&person=287");
  assert.equal(mhlUrl(person, null, "home"), base);
});

test("the same page is the same title or person", () => {
  assert.ok(mhlSame({ type: "tv", id: 9, data: {} }, { type: "tv", id: 9 }));
  assert.ok(!mhlSame({ type: "tv", id: 9 }, { type: "movie", id: 9 }));
  assert.ok(!mhlSame({ type: "tv", id: 9 }, { personId: 9 }));
  assert.ok(mhlSame({ personId: 9, person: null }, { personId: 9 }));
  assert.ok(!mhlSame(null, { personId: 9 }));
});

test("a title opens its page only with a TMDB id", () => {
  assert.match(mhlName("movie", 603, "A <b>", "request-1"), /^<button .*data-act="open" data-type="movie" data-id="603">A &lt;b&gt;<\/button>$/);
  assert.equal(mhlName("movie", null, "A", "request-1"), '<span class="nm">A</span>');
});
