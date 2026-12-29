/** Every tunable value lives in wrapped.config.ts, typed by this file. */
export type CardId =
  | "intro" | "total" | "topMonth" | "places" | "streak"
  | "montage" | "personality" | "message" | "summary";

export type CustomCard =
  | { kind: "text"; after: CardId; title: string; body?: string; background?: string; ink?: string; seconds?: number }
  | { kind: "photo"; after: CardId; /** path to a local image, relative to the project */ image: string; caption?: string; background?: string; ink?: string; seconds?: number };

export interface WrappedConfig {
  name: string;
  from: string;
  /** Used in headings, e.g. "Happy anniversary" */
  occasion: string;
  /** Exact Apple Photos album name */
  album: string;
  /** "all", or inclusive local dates as YYYY-MM-DD */
  dateRange: "all" | { from: string; to: string };
  pipeline: {
    /** At or below this many photos, use them all */
    useAllUpTo: number;
    perMonth: number;
    seed: number;
    /** 0-64: higher treats more photos as near-identical */
    nearDuplicateDistance: number;
    /** Similar shots only count as duplicates if taken this close together */
    nearDuplicateMinutes: number;
    /** Sharpness below this is flagged as blurry in the contact sheet */
    blurThreshold: number;
    clusterRadiusKm: number;
    maxEdge: number;
    webpQuality: number;
  };
  places: {
    /** Rename any place or unnamed cluster: { "spot-1a2b": "The lake house" } */
    rename: Record<string, string>;
    /** Leave these out of the ranking (names before renaming) */
    exclude: string[];
  };
  /** Turn any card off here */
  cards: Record<CardId, boolean>;
  /** A card is skipped when its data falls below these */
  minimums: { monthsForTopMonth: number; places: number; streakDays: number; monthsForMontage: number };
  /** Seconds each card stays up. Montage and message lengths adapt to content. */
  seconds: { total: number; topMonth: number; places: number; streak: number; personality: number; montagePerMonth: number };
  personality: { type: string; description: string; traits: string[] };
  message: { heading: string; body: string; signoff: string };
  customCards: CustomCard[];
  /** File inside public/music/, or null for no music */
  music: { file: string; volume: number } | null;
}
