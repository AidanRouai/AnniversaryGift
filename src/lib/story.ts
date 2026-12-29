import type { CardId, CustomCard, WrappedConfig } from "./config-types";

export interface StoryPhoto { src: string; small: string; w: number; h: number; month: string | null; caption: string }
export interface Stats {
  total: number;
  perMonth: { month: string; count: number }[];
  topMonth: { month: string; count: number } | null;
  busiestDay: { date: string; count: number } | null;
  longestStreak: { days: number; start: string; end: string } | null;
  topPlaces: { name: string; count: number }[];
}
export interface StoryData { source: string; stats: Stats; photos: StoryPhoto[]; custom: Record<string, StoryPhoto>; lookBack?: { place: string; photos: StoryPhoto[] }[] }

/** Only what the browser needs. Album name, seeds, place renames etc. stay out of the site. */
export type PublicConfig = Pick<WrappedConfig, "name" | "from" | "occasion" | "personality" | "message" | "music" | "seconds">;

export interface MonthReel { month: string; count: number; photos: StoryPhoto[] }
export interface Slide { place: string; year: string; photo: StoryPhoto }
interface Base { key: string; seconds: number; images: string[] }
export type Card = Base & (
  | { type: "intro"; photos: StoryPhoto[] }
  | { type: "total"; total: number; photos: StoryPhoto[] }
  | { type: "topMonth"; month: string; count: number; photos: StoryPhoto[] }
  | { type: "places"; places: { name: string; count: number }[] }
  | { type: "streak"; days: number; start: string; end: string }
  | { type: "lookBack"; title: string; slides: Slide[]; perSlide: number }
  | { type: "montage"; reel: MonthReel[]; perMonth: number }
  | { type: "personality" }
  | { type: "message" }
  | { type: "summary"; photo: StoryPhoto | null; rows: { label: string; value: string }[] }
  | { type: "text"; card: Extract<CustomCard, { kind: "text" }> }
  | { type: "photo"; card: Extract<CustomCard, { kind: "photo" }>; photo: StoryPhoto }
);

const parts = (iso: string) => iso.split("-").map(Number);
export const monthName = (iso: string) =>
  new Date(Date.UTC(parts(iso)[0], parts(iso)[1] - 1, 1)).toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
export const dayName = (iso: string) =>
  new Date(Date.UTC(parts(iso)[0], parts(iso)[1] - 1, parts(iso)[2])).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

/** Evenly spaced picks, so a few photos still represent the whole set. */
export function spread<T>(items: T[], n: number): T[] {
  if (items.length <= n) return items;
  return Array.from({ length: n }, (_, i) => items[Math.floor(((i + 0.5) * items.length) / n)]);
}

const ORDER: CardId[] = ["intro", "total", "topMonth", "places", "lookBack", "streak", "montage", "personality", "message", "summary"];
const small = (ps: StoryPhoto[]) => ps.map((p) => p.small);

/** When the first look-back slide arrives, leaving time to read the title. */
export const LOOK_BACK_START = 1.5;

/** Decide which cards to show. Anything switched off, missing or too thin is left out. */
export function buildCards(config: WrappedConfig, data: StoryData): Card[] {
  const { stats, photos } = data;
  const { minimums: min, seconds } = config;
  const activeMonths = stats.perMonth.filter((m) => m.count > 0);
  const top = activeMonths.length >= min.monthsForTopMonth ? stats.topMonth : null;
  const topPhotos = top ? spread(photos.filter((p) => p.month === top.month), 5) : [];
  const places = stats.topPlaces.length >= min.places ? stats.topPlaces.slice(0, 5) : [];
  const streak = stats.longestStreak && stats.longestStreak.days >= min.streakDays ? stats.longestStreak : null;
  const reel = activeMonths
    .map(({ month, count }) => ({ month, count, photos: spread(photos.filter((p) => p.month === month), 3) }))
    .filter((m) => m.photos.length > 0);
  const slides = (data.lookBack ?? []).flatMap(({ place, photos }) => photos.map((photo): Slide => ({ place, year: photo.month?.slice(0, 4) ?? "", photo })));
  const { personality, message, lookBack } = config;

  const make: Record<CardId, () => Card | null> = {
    intro: () => ({ type: "intro", key: "intro", seconds: 0, images: small(spread(photos, 3)), photos: spread(photos, 3) }),
    total: () => stats.total > 0
      ? { type: "total", key: "total", seconds: seconds.total, total: stats.total, photos: spread(photos, 6), images: small(spread(photos, 6)) } : null,
    topMonth: () => top && topPhotos.length > 0
      ? { type: "topMonth", key: "topMonth", seconds: seconds.topMonth, ...top, photos: topPhotos, images: small(topPhotos) } : null,
    places: () => places.length > 0 ? { type: "places", key: "places", seconds: seconds.places, places, images: [] } : null,
    lookBack: () => lookBack && slides.length > 0
      ? { type: "lookBack", key: "lookBack", title: lookBack.title, slides, perSlide: lookBack.secondsPerPhoto,
          seconds: LOOK_BACK_START + slides.length * lookBack.secondsPerPhoto + 0.8, images: slides.map((s) => s.photo.small) } : null,
    streak: () => streak ? { type: "streak", key: "streak", seconds: seconds.streak, ...streak, images: [] } : null,
    montage: () => reel.length >= min.monthsForMontage
      ? { type: "montage", key: "montage", seconds: reel.length * seconds.montagePerMonth + 1.2, perMonth: seconds.montagePerMonth, reel,
          images: reel.flatMap((m) => small(m.photos)) } : null,
    personality: () => personality.type.trim() ? { type: "personality", key: "personality", seconds: seconds.personality, images: [] } : null,
    message: () => message.body.trim()
      ? { type: "message", key: "message", images: [], seconds: Math.max(9, 4 + message.body.split(/\s+/).length / 2.6) } : null,
    summary: () => {
      const rows = [
        stats.total > 0 && { label: "Favorite moments", value: stats.total.toLocaleString("en-US") },
        top && { label: "Top month", value: monthName(top.month) },
        places[0] && { label: "Top place", value: places[0].name },
        streak && { label: "Longest streak", value: `${streak.days} days` },
        personality.type.trim() && { label: "Type", value: personality.type },
      ].filter((r): r is { label: string; value: string } => Boolean(r));
      const photo = topPhotos[0] ?? photos[0] ?? null;
      return { type: "summary", key: "summary", seconds: 0, rows, photo, images: photo ? [photo.src] : [] };
    },
  };

  return ORDER.flatMap((id) => {
    const built = config.cards[id] ? make[id]() : null;
    const extras = config.customCards.flatMap((card, i): Card[] => {
      if (card.after !== id) return [];
      const base = { key: `custom-${i}`, seconds: card.seconds ?? 7 };
      if (card.kind === "text") return [{ ...base, type: "text", card, images: [] }];
      const photo = data.custom[String(i)];
      return photo ? [{ ...base, type: "photo", card, photo, images: [photo.src] }] : [];
    });
    return built ? [built, ...extras] : extras;
  });
}
