"use client";
import { motion, useMotionValueEvent, useTransform } from "motion/react";
import { Fragment, useState } from "react";
import { type Card, LOOK_BACK_START, type PublicConfig, type Slide, type StoryPhoto, dayName, monthName } from "../lib/story";
import { type Clock, Pop, Reveal, Rise, fit, u, useAt } from "./motion";

type Of<T extends Card["type"]> = Extract<Card, { type: T }>;
interface P<T extends Card["type"]> { card: Of<T>; t: Clock; config: PublicConfig; still: boolean }

export const PALETTE: Record<Card["type"], { bg: string; ink: string; /** shown around the card on desktop */ wall: string }> = {
  intro: { bg: "#ff5a36", ink: "#3d0714", wall: "#ffa6d6" },
  total: { bg: "#ffd93b", ink: "#2a1263", wall: "#ff5a36" },
  topMonth: { bg: "#ffa6d6", ink: "#5a0a2e", wall: "#5a0a2e" },
  places: { bg: "#0b5c4a", ink: "#f4ffe0", wall: "#06352b" },
  lookBack: { bg: "#ff9a3d", ink: "#431407", wall: "#431407" },
  streak: { bg: "#2b3ff2", ink: "#eef2ff", wall: "#101a6b" },
  montage: { bg: "#14092b", ink: "#ffffff", wall: "#2a1263" },
  personality: { bg: "#c7a6ff", ink: "#2b0b5e", wall: "#2b0b5e" },
  message: { bg: "#bfe4ff", ink: "#12245a", wall: "#ffd93b" },
  summary: { bg: "#2a1263", ink: "#fff3fa", wall: "#ffa6d6" },
  text: { bg: "#c9f26b", ink: "#1c3010", wall: "#0b5c4a" },
  photo: { bg: "#3d0714", ink: "#ffe1ef", wall: "#ff5a36" },
};
const STRIPES = ["#ff5a36", "#ffd93b", "#ffa6d6", "#7fd1ff", "#c9f26b"];
const img = (p: StoryPhoto, large = false) => <img src={large ? p.src : p.small} alt={p.caption} className="h-full w-full object-cover" draggable={false} />;

export function Intro({ card, t, config }: P<"intro">) {
  const letters = [...config.name];
  return (
    <>
      <h1 className="sr-only">{config.name}, your year is ready</h1>
      <div aria-hidden className="absolute flex items-center overflow-hidden font-poster leading-none text-[#ffe1ef]"
        style={{ left: "1cqw", top: "var(--top)", bottom: "var(--bottom)", width: "50cqw", writingMode: "vertical-rl", transform: "rotate(180deg)",
          fontSize: `min(42cqw, ${(84 / (letters.length * 0.74)).toFixed(2)}cqh)` }}>
        {letters.map((c, i) => <Letter key={i} t={t} at={0.15 + i * 0.07}>{c}</Letter>)}
      </div>
      {card.photos.map((p, i) => (
        <Pop key={p.src} t={t} at={0.7 + i * 0.18} className="absolute overflow-hidden rounded-full"
          style={{ width: u(42), height: u(42), right: `${[4, -9, 6][i]}cqw`, top: `calc(var(--top) + ${3 + i * 17.5}cqh)` }}>{img(p)}</Pop>
      ))}
      <Rise t={t} at={1.4} className="absolute font-extrabold" style={{ right: "6cqw", bottom: "calc(var(--bottom) + 11cqh)", width: "40cqw", fontSize: u(11.5), lineHeight: 0.92 }}>
        your year is ready
      </Rise>
      <Pop t={t} at={2} className="absolute rounded-full font-bold" style={{ right: "6cqw", bottom: "var(--bottom)", width: "40cqw", padding: "3.4cqw 0", textAlign: "center", fontSize: u(4.6), background: "#3d0714", color: "#ffe1ef" }}>
        Tap to start
      </Pop>
    </>
  );
}
function Letter({ t, at, children }: { t: Clock; at: number; children: string }) {
  const p = useAt(t, at, 0.9);
  const x = useTransform(p, (v) => `${(1 - v) * 105}%`);
  return <motion.span style={{ x, display: "block" }}>{children === " " ? "\u00a0" : children}</motion.span>;
}

export function Total({ card, t }: P<"total">) {
  const n = useAt(t, 0.4, 2.4);
  const text = useTransform(n, (v) => Math.round(v * card.total).toLocaleString("en-US"));
  const x = useTransform(t, (v) => `${-Math.min(v, 12) * 4.5}cqw`);
  const x2 = useTransform(t, (v) => `${-60 + Math.min(v, 12) * 4.5}cqw`);
  const final = card.total.toLocaleString("en-US");
  const row = [...card.photos, ...card.photos];
  return (
    <>
      <Rise t={t} at={0.1} className="absolute font-bold" style={{ left: "7cqw", top: "calc(var(--top) + 4cqh)", fontSize: u(6.4) }}>One album. Just us.</Rise>
      <div className="absolute inset-x-0 text-center font-poster tabular-nums" style={{ top: "calc(var(--top) + 9cqh)", fontSize: fit([final], 90, 56), lineHeight: 1.1 }}>
        <motion.span aria-hidden>{text}</motion.span><span className="sr-only">{final}</span>
      </div>
      <Rise t={t} at={1.6} className="absolute font-extrabold" style={{ left: "7cqw", right: "7cqw", top: "calc(var(--top) + 38cqh)", fontSize: u(13), lineHeight: 0.92 }}>
        favorite {card.total === 1 ? "moment" : "moments"}
      </Rise>
      <div aria-hidden className="absolute" style={{ left: "-15cqw", bottom: "-3cqh", width: "130cqw", transform: "rotate(-7deg)" }}>
        {[x, x2].map((shift, r) => (
          <motion.div key={r} className="flex" style={{ x: shift, gap: "2.5cqw", marginBottom: "2.5cqw" }}>
            {(r ? [...row].reverse() : row).map((p, i) => <div key={i} className="shrink-0 overflow-hidden" style={{ width: `${17 * Math.max(0.7, Math.min(1.5, p.w / p.h))}cqh`, height: "17cqh", borderRadius: "2.5cqw" }}>{img(p)}</div>)}
          </motion.div>
        ))}
      </div>
    </>
  );
}

// left, top, width (cqw / cqh / cqw) and tilt, tuned per number of photos
const COLLAGE: Record<number, [number, number, number, number][]> = {
  1: [[12, 6, 76, -3]],
  2: [[5, 2, 62, -5], [32, 27, 62, 4]],
  3: [[3, 0, 56, -6], [42, 15, 55, 5], [6, 33, 58, -3]],
  4: [[2, 0, 50, -6], [47, 5, 50, 5], [3, 27, 50, 4], [44, 32, 52, -5]],
  5: [[2, 0, 48, -7], [49, 3, 48, 6], [25, 17, 50, -2], [2, 34, 48, 5], [48, 36, 49, -6]],
};
export function TopMonth({ card, t }: P<"topMonth">) {
  const name = monthName(card.month);
  // With captions, use fewer prints so none of the writing gets covered.
  const captioned = card.photos.filter((p) => p.caption);
  const prints = captioned.length ? [...captioned, ...card.photos.filter((p) => !p.caption)].slice(0, 3) : card.photos;
  return (
    <>
      <Rise t={t} at={0.1} className="absolute font-bold" style={{ left: "6cqw", top: "calc(var(--top) + 2.5cqh)", fontSize: u(6) }}>Our biggest month was</Rise>
      <Reveal t={t} at={0.6} className="absolute inset-x-0 text-center font-poster" style={{ top: "calc(var(--top) + 6cqh)", fontSize: fit([name], 93, 34), lineHeight: 1.15 }}>{name}</Reveal>
      <div className="absolute inset-x-0" style={{ top: "calc(var(--top) + 26cqh)" }}>
        {prints.map((p, i) => {
          const [left, top, width, tilt] = COLLAGE[prints.length][i];
          const ratio = Math.max(0.8, Math.min(1.4, p.w / p.h));
          return (
            <Pop key={p.src} t={t} at={1.3 + i * 0.32} from={1.5} rotate={tilt} className="absolute bg-white shadow-[0_1cqw_3cqw_rgba(60,0,30,.28)]"
              style={{ left: `${left}cqw`, top: `${top}cqh`, width: u(ratio < 1 ? width * 0.84 : width), aspectRatio: ratio, padding: "1.6cqw" }}>
              <div className="flex h-full flex-col">
                <div className="min-h-0 flex-1">{img(p)}</div>
                {p.caption && <div className="font-hand" style={{ fontSize: u(4.4), lineHeight: 1.05, padding: `1.4cqw ${i === 0 && prints.length > 1 ? "30%" : "1cqw"} 0 ${i === 1 && prints.length > 2 ? "28%" : "1cqw"}` }}>{p.caption}</div>}
              </div>
            </Pop>
          );
        })}
      </div>
      <Pop t={t} at={3.2} rotate={-8} className="absolute z-10 grid place-items-center rounded-full text-center" style={{ right: "5cqw", bottom: "var(--bottom)", width: "31cqw", height: "31cqw", background: "#5a0a2e", color: "#ffd93b" }}>
        <div><div className="font-poster" style={{ fontSize: u(11), lineHeight: 1 }}>{card.count}</div><div className="font-bold" style={{ fontSize: u(4) }}>moments</div></div>
      </Pop>
    </>
  );
}

export function Places({ card, t }: P<"places">) {
  const n = card.places.length;
  return (
    <>
      <Rise t={t} at={0.1} className="absolute font-extrabold" style={{ left: "6cqw", top: "calc(var(--top) + 2cqh)", fontSize: u(12), lineHeight: 0.95 }}>Where we<br />kept ending up</Rise>
      <ol className="absolute inset-x-0 bottom-0 flex flex-col" style={{ top: "calc(var(--top) + 18cqh)" }}>
        {card.places.map((p, i) => <Band key={p.name} t={t} rank={i + 1} {...p} at={i === 0 ? 1.2 + (n - 1) * 1.15 + 0.9 : 1.2 + (n - 1 - i) * 1.15} last={i === n - 1} />)}
      </ol>
    </>
  );
}
function Band({ t, rank, name, count, at, last }: { t: Clock; rank: number; name: string; count: number; at: number; last: boolean }) {
  const p = useAt(t, at, 0.75);
  const x = useTransform(p, (v) => `${(1 - v) * (rank % 2 ? -101 : 101)}%`);
  const size = [2.5, 1.55, 1.25, 1.05, 1][rank - 1];
  return (
    <motion.li className="flex items-center" style={{ x, flex: size, background: STRIPES[rank - 1], color: "#25061a", padding: "0 6cqw", gap: "4cqw", paddingBottom: last ? "env(safe-area-inset-bottom)" : 0 }}>
      <span className="shrink-0 font-poster" style={{ fontSize: u([19, 12, 10, 8.5, 8][rank - 1]), lineHeight: 1 }}>{rank}</span>
      <span className="min-w-0">
        <span className="line-clamp-2 font-extrabold" style={{ fontSize: u(Math.min([13, 9.5, 8.5, 7.5, 7][rank - 1], 105 / Math.max(6, name.length))), lineHeight: 1 }}>{name}</span>
        <span className="block font-medium" style={{ fontSize: u(4), marginTop: "0.6cqh" }}>{count} {count === 1 ? "moment" : "moments"}</span>
      </span>
    </motion.li>
  );
}

export function LookBack({ card, t, still }: P<"lookBack">) {
  const { slides, perSlide } = card;
  const [now, setNow] = useState(-1);
  useMotionValueEvent(t, "change", (v) => setNow(Math.min(slides.length - 1, Math.floor((v - LOOK_BACK_START) / perSlide))));
  const title = <Rise t={t} at={0.1} className="absolute font-extrabold" style={{ left: "6cqw", right: "6cqw", top: "calc(var(--top) + 2cqh)", fontSize: u(11), lineHeight: 0.95, textWrap: "balance" }}>{card.title}</Rise>;
  if (still) {
    const firsts = slides.filter((s, i) => slides.findIndex((o) => o.place === s.place) === i).slice(0, 12);
    return (
      <>
        {title}
        <div className="absolute grid grid-cols-2" style={{ inset: "calc(var(--top) + 16cqh) 5cqw var(--bottom)", gap: "2.5cqw", gridAutoRows: "1fr" }}>
          {firsts.map((s) => (
            <div key={s.place} className="flex min-h-0 flex-col bg-[#fff8ec]" style={{ padding: "1.6cqw 1.6cqw 0" }}>
              <div className="min-h-0 flex-1 overflow-hidden">{img(s.photo)}</div>
              <div className="font-hand" style={{ fontSize: u(5), lineHeight: 1.3 }}>{s.place} {s.year}</div>
            </div>
          ))}
        </div>
      </>
    );
  }
  const current = slides[Math.max(0, now)];
  const first = slides.findIndex((s) => s.place === current.place);
  return (
    <>
      {title}
      {slides.map((s, i) => Math.abs(i - now) <= 1 && <Mount key={s.photo.src} current={i === now} slide={s} t={t} i={i} at={LOOK_BACK_START + i * perSlide} leave={i < slides.length - 1 ? LOOK_BACK_START + (i + 1) * perSlide : null} />)}
      <Reveal key={current.place} t={t} at={LOOK_BACK_START + first * perSlide + 0.1} className="absolute inset-x-0 text-center font-poster" style={{ bottom: "var(--bottom)", fontSize: fit([current.place], 90, 22), lineHeight: 1.15 }}>{current.place}</Reveal>
    </>
  );
}
/** A cardboard projector slide: slides in from the right, then gets pushed out by the next one. */
function Mount({ slide, current, t, i, at, leave }: { slide: Slide; current: boolean; t: Clock; i: number; at: number; leave: number | null }) {
  const enter = useAt(t, at, 0.5);
  const exit = useAt(t, leave ?? 1e6, 0.5);
  const x = useTransform(() => `${(1 - enter.get() - exit.get()) * 115}cqw`);
  const { w, h } = slide.photo;
  const ratio = Math.max(0.75, Math.min(1.34, w / h));
  return (
    <div aria-hidden={!current} className="absolute inset-x-0 grid place-items-center" style={{ top: "calc(var(--top) + 15cqh)", bottom: "calc(var(--bottom) + 13cqh)" }}>
      <motion.div className="bg-[#fff8ec] shadow-[0_1.5cqw_4cqw_rgba(67,20,7,.35)]" style={{ x, rotate: [-2.5, 1.8, -1, 2.8][i % 4], width: u(ratio < 1 ? 76 : 88), padding: `${u(5)} ${u(5)} 0`, borderRadius: "3cqw" }}>
        <div className="overflow-hidden" style={{ aspectRatio: ratio, borderRadius: "1.6cqw" }}>{img(slide.photo)}</div>
        <div className="flex items-center justify-between font-hand" style={{ fontSize: u(6.4), height: u(12) }}><span>{slide.place}</span><span>{slide.year}</span></div>
      </motion.div>
    </div>
  );
}

export function Streak({ card, t }: P<"streak">) {
  const shown = Math.min(card.days, 35);
  const cols = shown <= 12 ? 3 : shown <= 20 ? 4 : 5;
  const rows = Math.ceil(shown / cols);
  const cell = Math.min(86 / cols, 88 / rows);
  const [y, m, d] = card.start.split("-").map(Number);
  const step = Math.min(0.28, 3.6 / shown);
  return (
    <>
      <div className="absolute flex items-end" style={{ left: "6cqw", top: "calc(var(--top) + 1cqh)", gap: "3cqw" }}>
        <Pop t={t} at={0.2} className="font-poster text-[#c9f26b]" style={{ fontSize: u(card.days > 99 ? 32 : 46), lineHeight: 1.05, transformOrigin: "0% 100%" }}>{card.days}</Pop>
        <Rise t={t} at={0.6} className="font-extrabold" style={{ fontSize: u(10), lineHeight: 0.92, paddingBottom: u(6) }}>days<br />in a row</Rise>
      </div>
      <Rise t={t} at={0.9} className="absolute font-semibold" style={{ left: "7cqw", right: "7cqw", top: "calc(var(--top) + 25cqh)", fontSize: u(5.4), lineHeight: 1.2 }}>
        Our longest run of saved days, {dayName(card.start)} to {dayName(card.end)}.
      </Rise>
      <div aria-hidden className="absolute inset-x-0 flex items-center justify-center" style={{ top: "calc(var(--top) + 34cqh)", bottom: "var(--bottom)" }}>
        <div className="relative" style={{ width: `${cell * cols}cqw`, height: `${cell * rows}cqw` }}>
          {Array.from({ length: shown }, (_, i) => {
            const row = Math.floor(i / cols), across = i % cols, col = row % 2 ? cols - 1 - across : across; // snakes back and forth
            const turn = across === cols - 1;
            const day = new Date(Date.UTC(y, m - 1, d + i)).getUTCDate();
            return (
              <Fragment key={i}>
                {i < shown - 1 && <Pop t={t} at={1.35 + i * step} className="absolute bg-[#c9f26b]" style={turn
                  ? { left: `${(col + 0.5) * cell - 1}cqw`, top: `${(row + 0.5) * cell}cqw`, width: "2cqw", height: `${cell}cqw` }
                  : { left: `${(row % 2 ? col - 0.5 : col + 0.5) * cell}cqw`, top: `${(row + 0.5) * cell - 1}cqw`, width: `${cell}cqw`, height: "2cqw" }} />}
                <Pop t={t} at={1.2 + i * step} className="absolute z-10 grid place-items-center rounded-full font-poster" style={{ left: `${(col + 0.1) * cell}cqw`, top: `${(row + 0.1) * cell}cqw`, width: `${cell * 0.8}cqw`, height: `${cell * 0.8}cqw`, fontSize: u(cell * 0.32),
                  background: i === shown - 1 ? "#ff5a36" : "#c9f26b", color: "#101a6b" }}>{day}</Pop>
              </Fragment>
            );
          })}
        </div>
      </div>
    </>
  );
}

export function Montage({ card, t, still }: P<"montage">) {
  const [now, setNow] = useState(0);
  useMotionValueEvent(t, "change", (v) => setNow(Math.min(card.reel.length - 1, Math.floor(v / card.perMonth))));
  if (still) {
    return (
      <div className="absolute grid grid-cols-3" style={{ inset: "var(--top) 4cqw var(--bottom)", gap: "2cqw", gridAutoRows: "1fr" }}>
        {card.reel.slice(-12).map((m) => <div key={m.month} className="relative min-h-0 overflow-hidden">{img(m.photos[0])}<b className="absolute bottom-0 left-0 bg-[#14092b]" style={{ fontSize: u(4), padding: "0.5cqw 2cqw" }}>{monthName(m.month).slice(0, 3)}</b></div>)}
      </div>
    );
  }
  const colour = STRIPES[now % STRIPES.length];
  const name = monthName(card.reel[now].month);
  const caption = card.reel[now].photos.find((p) => p.caption)?.caption;
  return (
    <>
      {card.reel.map((m, i) => Math.abs(i - now) <= 1 && <Month key={m.month} photos={m.photos} t={t} at={i * card.perMonth} visible={i === now} />)}
      <div className="absolute inset-x-0 top-0" style={{ height: "14cqh", background: "linear-gradient(rgba(20,9,43,.6), transparent)" }} />
      <div className="absolute inset-x-0 bottom-0" style={{ height: "46cqh", background: "linear-gradient(transparent, rgba(20,9,43,.88))" }} />
      <div className="absolute inset-x-0 text-center font-poster" style={{ bottom: "calc(var(--bottom) + 5.5cqh)", color: colour, fontSize: fit([name], 92, 30), lineHeight: 1.1 }}>
        {caption && <div className="font-hand text-white" style={{ fontSize: u(6.6), padding: "0 8cqw 1cqh" }}>{caption}</div>}
        {name}
      </div>
      <div aria-hidden className="absolute flex justify-between font-bold" style={{ left: "6cqw", right: "6cqw", bottom: "var(--bottom)", fontSize: u(Math.min(4.4, 60 / card.reel.length)) }}>
        {card.reel.map((m, i) => <span key={m.month} style={{ color: i === now ? colour : "#fff", opacity: i <= now ? 1 : 0.45 }}>{monthName(m.month)[0]}</span>)}
      </div>
    </>
  );
}
function Month({ photos, t, at, visible }: { photos: StoryPhoto[]; t: Clock; at: number; visible: boolean }) {
  const scale = useTransform(t, [at, at + 1.8], [1.1, 1]);
  // Stack photos until they roughly fill a phone screen, so nothing is cropped hard.
  const stack: StoryPhoto[] = [];
  let tall = 0;
  for (const p of photos) if (tall < 1.7) { stack.push(p); tall += p.h / p.w; }
  const fills = tall >= 1.5;
  return (
    <div className="absolute inset-0 flex flex-col justify-center" style={{ visibility: visible ? "visible" : "hidden" }}>
      {stack.map((p) => <div key={p.src} className="min-h-0 overflow-hidden" style={fills ? { flex: `${p.h / p.w} 1 0` } : { aspectRatio: p.w / p.h, marginBottom: "2cqw" }}><motion.div className="h-full" style={{ scale }}>{img(p)}</motion.div></div>)}
    </div>
  );
}

const SEAL = Array.from({ length: 72 }, (_, i) => {
  const a = (i / 72) * Math.PI * 2, r = 46 + 3.6 * Math.cos(a * 12);
  return `${(50 + r * Math.cos(a)).toFixed(2)},${(50 + r * Math.sin(a)).toFixed(2)}`;
}).join(" ");
export function Personality({ t, config }: P<"personality">) {
  const { type, description, traits } = config.personality;
  const words = type.split(" ");
  // Join short words like "The" to the next one to save lines.
  const lines = words.reduce<string[]>((a, w) => (a.length && a[a.length - 1].length <= 3 ? [...a.slice(0, -1), `${a[a.length - 1]} ${w}`] : [...a, w]), []);
  const rotate = useTransform(t, (v) => Math.min(v, 60) * 7);
  return (
    <>
      <Rise t={t} at={0.1} className="absolute font-extrabold" style={{ left: "7cqw", top: "calc(var(--top) + 2.5cqh)", fontSize: u(8), lineHeight: 1 }}>Your personality type</Rise>
      <Pop t={t} at={0.8} className="absolute grid place-items-center" style={{ left: `calc(50cqw - ${u(49)})`, top: "calc(var(--top) + 8cqh)", width: u(98), height: u(98) }}>
        <motion.svg aria-hidden viewBox="0 0 100 100" className="absolute inset-0" style={{ rotate }}><polygon points={SEAL} fill="#ffd93b" /></motion.svg>
        <div className="relative text-center font-poster" style={{ fontSize: fit(lines, 70, 15), lineHeight: 1.12, maxWidth: "76cqw" }}>
          {lines.map((l, i) => <Reveal key={i} t={t} at={1.3 + i * 0.18}>{l}</Reveal>)}
        </div>
      </Pop>
      <div className="absolute" style={{ left: "7cqw", right: "7cqw", bottom: "calc(var(--bottom) + 1cqh)" }}>
        <Rise t={t} at={2.3} className="font-semibold" style={{ fontSize: u(description.length > 130 ? 4.6 : 5.6), lineHeight: 1.22 }}>{description}</Rise>
        <div className="flex flex-wrap" style={{ gap: "2.4cqw", marginTop: "2.6cqh" }}>
          {traits.map((s, i) => <Pop key={s} t={t} at={3 + i * 0.35} rotate={[-3, 2, -1.5, 3][i % 4]} className="font-bold" style={{ background: ["#2b0b5e", "#ff5a36", "#fff"][i % 3], color: ["#ffe1ef", "#2b0b5e", "#2b0b5e"][i % 3], fontSize: u(4.6), padding: "1.6cqw 3.4cqw" }}>{s}</Pop>)}
        </div>
      </div>
    </>
  );
}

export function Message({ t, config }: P<"message">) {
  const { heading, body, signoff } = config.message;
  const paragraphs = body.split(/\n\s*\n/);
  const size = Math.max(4.1, Math.min(8.6, 0.9 * Math.sqrt(10900 / ((body.length + paragraphs.length * 30) * 0.55))));
  return (
    <div className="absolute flex flex-col justify-center" style={{ inset: "calc(var(--top) + 2cqh) 8cqw var(--bottom)" }}>
      <Rise t={t} at={0.2} className="font-poster" style={{ fontSize: fit(heading.split(" "), 84, 13), lineHeight: 1.08, color: "#d92f0d" }}>{heading}</Rise>
      <div className="font-hand" style={{ fontSize: u(size), lineHeight: 1.24, marginTop: "3cqh" }}>
        {paragraphs.map((p, i) => <Rise key={i} t={t} at={0.9 + i * 0.7} y={14} style={{ marginBottom: "0.75em", whiteSpace: "pre-line" }}>{p}</Rise>)}
        <Rise t={t} at={1.2 + paragraphs.length * 0.7} y={14} style={{ fontSize: "1.25em" }}>{signoff}</Rise>
      </div>
    </div>
  );
}

export function Summary({ card, t, config, onReplay }: P<"summary"> & { onReplay: () => void }) {
  return (
    <>
      {card.photo && <Pop t={t} at={0.2} className="absolute overflow-hidden rounded-full" style={{ right: "-14cqw", top: "calc(var(--top) - 1cqh)", width: u(76), height: u(76) }}>{img(card.photo, true)}</Pop>}
      <div className="absolute inset-x-0" style={{ bottom: "var(--bottom)" }}>
        <Rise t={t} at={0.6} className="font-poster" style={{ padding: "0 6cqw", fontSize: fit([config.name, `& ${config.from}`], 86, 15), lineHeight: 1.04, marginBottom: "2cqh" }}>{config.name}<br />&amp; {config.from}</Rise>
        {card.rows.map((r, i) => <SummaryRow key={r.label} t={t} at={0.9 + i * 0.16} colour={STRIPES[i % 5]} {...r} />)}
        <Pop t={t} at={2} style={{ margin: "2.4cqh 6cqw 0" }}>
          <button type="button" data-control onClick={onReplay} className="w-full cursor-pointer rounded-full font-bold" style={{ background: "#fff3fa", color: "#2a1263", fontSize: u(5), padding: "3.6cqw" }}>Replay</button>
        </Pop>
      </div>
    </>
  );
}
function SummaryRow({ t, at, colour, label, value }: { t: Clock; at: number; colour: string; label: string; value: string }) {
  const p = useAt(t, at, 0.8);
  const x = useTransform(p, (v) => `${(1 - v) * -101}%`);
  return (
    <motion.div className="flex items-center justify-between" style={{ x, background: colour, color: "#25061a", padding: "1.15cqh 6cqw", gap: "4cqw" }}>
      <span className="shrink-0 font-medium" style={{ fontSize: u(4.2) }}>{label}</span>
      <span className="text-right font-extrabold" style={{ fontSize: u(value.length > 18 ? 4.8 : 6.4), lineHeight: 1.05 }}>{value}</span>
    </motion.div>
  );
}

export function TextCard({ card: { card }, t }: P<"text">) {
  return (
    <div className="absolute flex flex-col justify-end" style={{ inset: "var(--top) 7cqw calc(var(--bottom) + 4cqh)" }}>
      <Rise t={t} at={0.2} className="font-poster" style={{ fontSize: fit(card.title.split(" "), 86, 17), lineHeight: 1.08 }}>{card.title}</Rise>
      {card.body && <Rise t={t} at={0.9} className="font-semibold" style={{ fontSize: u(6), lineHeight: 1.22, marginTop: "3cqh", whiteSpace: "pre-line" }}>{card.body}</Rise>}
    </div>
  );
}

export function PhotoCard({ card: { card, photo }, t }: P<"photo">) {
  const ratio = photo.w / photo.h;
  return (
    <div className="absolute flex flex-col items-center justify-center" style={{ inset: "var(--top) 0 var(--bottom)", gap: "3cqh" }}>
      <Pop t={t} at={0.15} from={0.85} style={{ width: `min(100cqw, ${(66 * ratio).toFixed(1)}cqh)`, aspectRatio: ratio }}>{img(photo, true)}</Pop>
      {card.caption && <Rise t={t} at={0.8} className="text-center font-hand" style={{ fontSize: u(8), lineHeight: 1.1, padding: "0 7cqw" }}>{card.caption}</Rise>}
    </div>
  );
}
