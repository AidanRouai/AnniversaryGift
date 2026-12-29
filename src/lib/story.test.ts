import assert from "node:assert/strict";
import { test } from "node:test";
import config from "../../wrapped.config.example";
import { buildCards, dayName, monthName, spread, type StoryData } from "./story";

const photo = (i: number, month: string | null) => ({ src: `/${i}.webp`, small: `/${i}-s.webp`, w: 4, h: 3, month, caption: "" });
const full: StoryData = {
  source: "fixture", custom: {},
  photos: ["2026-01", "2026-02", "2026-03", null].map((m, i) => photo(i, m)),
  stats: {
    total: 9, perMonth: [{ month: "2026-01", count: 2 }, { month: "2026-02", count: 5 }, { month: "2026-03", count: 1 }],
    topMonth: { month: "2026-02", count: 5 }, busiestDay: null, longestStreak: { days: 4, start: "2026-02-01", end: "2026-02-04" },
    topPlaces: ["A", "B", "C"].map((name) => ({ name, count: 1 })),
  },
};
const types = (c = config, d = full) => buildCards(c, d).map((x) => x.type);

test("all the standard cards, in order", () => {
  assert.deepEqual(types(), ["intro", "total", "topMonth", "places", "streak", "montage", "personality", "message", "summary"]);
});
test("the look-back flattens trips into slides, and is skipped without photos", () => {
  const d: StoryData = { ...full, lookBack: [{ place: "A", photos: [photo(1, "2024-05"), photo(2, "2024-06")] }, { place: "B", photos: [photo(3, null)] }] };
  const card = buildCards(config, d).find((c) => c.type === "lookBack");
  assert.deepEqual(card?.type === "lookBack" && card.slides.map((s) => [s.place, s.year]), [["A", "2024"], ["A", "2024"], ["B", ""]]);
  assert.equal(types(config, d)[4], "lookBack");
  assert.ok(!types().includes("lookBack"));
});
test("thin or missing data skips the card", () => {
  const thin: StoryData = { ...full, photos: [], stats: { total: 0, perMonth: [], topMonth: null, busiestDay: null, longestStreak: { days: 2, start: "2026-01-01", end: "2026-01-02" }, topPlaces: [{ name: "A", count: 1 }] } };
  assert.deepEqual(types(config, thin), ["intro", "personality", "message", "summary"]);
});
test("cards can be switched off, and custom cards still appear", () => {
  const c = { ...config, cards: { ...config.cards, streak: false }, customCards: [{ kind: "text" as const, after: "streak" as const, title: "Hi" }, { kind: "photo" as const, after: "intro" as const, image: "x.jpg" }] };
  assert.deepEqual(types(c).slice(3, 5), ["places", "text"]);
  assert.ok(types(c, { ...full, custom: { "1": photo(9, null) } }).includes("photo"));
});
test("dates never shift by timezone", () => {
  assert.equal(monthName("2026-01"), "January");
  assert.equal(dayName("2026-03-01"), "Mar 1");
});
test("spread covers the whole range", () => {
  assert.deepEqual(spread([1, 2, 3, 4, 5, 6], 3), [2, 4, 6]);
});
