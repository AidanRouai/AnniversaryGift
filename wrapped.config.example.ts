import type { WrappedConfig } from "./src/lib/config-types";

// Fake data, safe to commit. Your real values go in wrapped.config.ts (gitignored).
const config: WrappedConfig = {
  name: "Robin",
  from: "Sam",
  occasion: "anniversary",
  album: "Example Album",
  dateRange: "all",
  pipeline: {
    useAllUpTo: 40,
    perMonth: 3,
    seed: 26,
    nearDuplicateDistance: 8,
    nearDuplicateMinutes: 10,
    blurThreshold: 60,
    clusterRadiusKm: 5,
    maxEdge: 1600,
    webpQuality: 82,
  },
  places: { rename: {}, exclude: [] },
  cards: {
    intro: true, total: true, topMonth: true, places: true, streak: true,
    lookBack: true, montage: true, personality: true, message: true, summary: true,
  },
  minimums: { monthsForTopMonth: 2, places: 3, streakDays: 3, monthsForMontage: 3 },
  seconds: { total: 7, topMonth: 8, places: 11, streak: 8, personality: 9, montagePerMonth: 1.5 },
  lookBack: {
    title: "Let's look back on the years",
    before: null,
    photosPerPlace: 3,
    secondsPerPhoto: 1.2,
    leaveOut: [],
    places: [
      { name: "Seattle" },
      { name: "The coast", from: ["Cannon Beach"] },
      { name: "Bend" },
      { name: "Hood River" },
    ],
  },
  personality: {
    type: "The Snack Diplomat",
    description: "Says “I'm not hungry”, then negotiates for exactly half of yours.",
    traits: ["Fry inspector", "Always cold", "Correct about directions"],
  },
  message: {
    heading: "Happy anniversary",
    body: "Every one of these photos has a better story behind it than I could fit on a screen.\n\nThank you for a year I'd happily live twice.",
    signoff: "Love, Sam",
  },
  customCards: [],
  music: null,
};

export default config;
