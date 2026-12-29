"use client";
import { AnimatePresence, motion, useAnimationFrame, useIsPresent, useMotionValue, useReducedMotion, type MotionValue } from "motion/react";
import { type PointerEvent, useCallback, useEffect, useRef, useState } from "react";
import type { Card, PublicConfig } from "../lib/story";
import * as C from "./cards";

const HOLD_MS = 200;
const SWIPE_PX = 45;

const loaded = new Map<string, Promise<unknown>>();
const keep: HTMLImageElement[] = []; // holding a reference keeps decoded images warm
function preload(card?: Card) {
  return Promise.all((card?.images ?? []).map((src) => {
    if (!loaded.has(src)) {
      const im = new Image();
      im.src = src;
      keep.push(im);
      loaded.set(src, im.decode().catch(() => loaded.delete(src)));
    }
    return loaded.get(src);
  }));
}

export function Story({ cards, config }: { cards: Card[]; config: PublicConfig }) {
  const [index, setIndex] = useState(0);
  const [run, setRun] = useState(0);
  const [side, setSide] = useState(1);
  const [held, setHeld] = useState(false);
  const [away, setAway] = useState(false);
  const [muted, setMuted] = useState(false);
  const progress = useMotionValue(0);
  const audio = useRef<HTMLAudioElement>(null);
  const press = useRef<{ x: number; y: number; timer: number; held: boolean } | null>(null);
  const still = useReducedMotion() ?? false;
  const card = cards[index];
  const colours = colourOf(card);

  const go = useCallback((step: number) => {
    const next = index + step;
    if (next < 0 || next >= cards.length) return;
    progress.set(0);
    setSide(step);
    setIndex(next);
  }, [index, cards.length, progress]);

  /** Called only from a tap, swipe or key press, so browsers allow the music to begin. */
  const act = useCallback((step: number) => {
    const el = audio.current;
    if (el?.paused && config.music) {
      el.volume = config.music.volume;
      el.play().catch(() => {});
    }
    go(step);
  }, [go, config.music]);

  const replay = () => { progress.set(0); setSide(-1); setRun((r) => r + 1); setIndex(0); };

  useEffect(() => {
    preload(cards[index]).then(() => preload(cards[index + 1]));
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", colours.bg);
  }, [index, cards, colours.bg]);

  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const control = (e.target as HTMLElement).closest?.("[data-control]");
      if (e.key === "ArrowRight") act(1);
      else if (e.key === "ArrowLeft") act(-1);
      else if ((e.key === " " || e.key === "Enter") && !control) {
        e.preventDefault();
        if (index === 0) act(1);
        else if (e.key === " " && !e.repeat) setHeld((h) => !h);
      }
    };
    const visibility = () => {
      setAway(document.hidden);
      const el = audio.current;
      if (!el) return;
      if (document.hidden) { el.dataset.resume = String(!el.paused); el.pause(); }
      else if (el.dataset.resume === "true") el.play().catch(() => {});
    };
    addEventListener("keydown", key);
    document.addEventListener("visibilitychange", visibility);
    return () => { removeEventListener("keydown", key); document.removeEventListener("visibilitychange", visibility); };
  }, [act, index]);

  const down = (e: PointerEvent<HTMLElement>) => {
    if ((e.target as HTMLElement).closest("[data-control]") || !e.isPrimary || e.button > 0) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const p = { x: e.clientX, y: e.clientY, held: false, timer: 0 };
    p.timer = window.setTimeout(() => { p.held = true; setHeld(true); }, HOLD_MS);
    press.current = p;
  };
  const up = (e: PointerEvent<HTMLElement>) => {
    const p = press.current;
    if (!p) return;
    press.current = null;
    clearTimeout(p.timer);
    setHeld(false);
    if (e.type === "pointercancel") return;
    const dx = e.clientX - p.x, dy = e.clientY - p.y;
    if (Math.abs(dx) > SWIPE_PX && Math.abs(dx) > Math.abs(dy)) return act(dx < 0 ? 1 : -1);
    if (p.held || Math.hypot(dx, dy) > SWIPE_PX) return;
    const box = e.currentTarget.getBoundingClientRect();
    act(index > 0 && e.clientX - box.left < box.width * 0.32 ? -1 : 1);
  };

  return (
    <main className="flex h-dvh items-center justify-center transition-colors duration-500" style={{ background: colours.wall }}>
      <section className="stage" aria-roledescription="story" aria-label={`Card ${index + 1} of ${cards.length}`} data-card={card.key} data-paused={held || away}
        onPointerDown={down} onPointerUp={up} onPointerCancel={up} onContextMenu={(e) => e.preventDefault()}>
        <AnimatePresence initial={false}>
          <Frame key={`${run}-${card.key}`} card={card} config={config} paused={held || away} still={still} side={side} progress={progress} onDone={() => go(1)} onReplay={replay} />
        </AnimatePresence>
        <div aria-hidden className="absolute z-20 flex" style={{ top: "calc(env(safe-area-inset-top) + 12px)", left: 12, right: config.music ? 58 : 12, gap: 4, color: colours.ink }}>
          {cards.map((c, i) => (
            <div key={c.key} className="relative h-[3.5px] flex-1 overflow-hidden rounded-full">
              <div className="absolute inset-0 bg-current opacity-30" />
              {i <= index && <motion.div className="absolute inset-0 origin-left bg-current" style={{ scaleX: i < index ? 1 : progress }} />}
            </div>
          ))}
        </div>
        {config.music && (
          <button type="button" data-control aria-label={muted ? "Turn music on" : "Mute music"} onClick={() => setMuted(!muted)}
            className="absolute z-20 grid h-11 w-11 cursor-pointer place-items-center" style={{ top: "calc(env(safe-area-inset-top) - 2px)", right: 6, color: colours.ink }}>
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z" fill="currentColor" />
              {muted ? <path d="m16 9.5 5 5m0-5-5 5" /> : <path d="M15.5 9a4.2 4.2 0 0 1 0 6M18.3 6.5a8 8 0 0 1 0 11" />}
            </svg>
          </button>
        )}
      </section>
      {config.music && <audio ref={audio} src={`/music/${encodeURIComponent(config.music.file)}`} loop muted={muted} preload="auto" />}
    </main>
  );
}

function colourOf(card: Card) {
  const base = C.PALETTE[card.type];
  return card.type === "text" || card.type === "photo" ? { ...base, bg: card.card.background ?? base.bg, ink: card.card.ink ?? base.ink } : base;
}

interface FrameProps {
  card: Card; config: PublicConfig; paused: boolean; still: boolean; side: number;
  progress: MotionValue<number>; onDone: () => void; onReplay: () => void;
}
function Frame({ card, config, paused, still, side, progress, onDone, onReplay }: FrameProps) {
  const t = useMotionValue(0);
  const elapsed = useRef(0);
  const done = useRef(false);
  const [ready, setReady] = useState(false);
  const present = useIsPresent();
  const { bg, ink } = colourOf(card);

  useEffect(() => {
    let live = true;
    const start = () => { if (live) setReady(true); };
    preload(card).then(start);
    const fallback = setTimeout(start, 5000); // a slow image must not freeze the story
    return () => { live = false; clearTimeout(fallback); };
  }, [card]);

  // Reduced motion: every card starts in its finished state.
  useEffect(() => { if (still) t.set(999); }, [still, t]);

  useAnimationFrame((_, delta) => {
    if (!ready || paused || !present || done.current) return;
    elapsed.current += Math.min(delta, 100) / 1000;
    if (!still) t.set(elapsed.current);
    progress.set(card.seconds ? Math.min(1, elapsed.current / card.seconds) : 1);
    if (card.seconds && elapsed.current >= card.seconds) { done.current = true; onDone(); }
  });

  const shared = { t, config, still };
  const from = `circle(0% at ${side > 0 ? 100 : 0}% 60%)`;
  return (
    <motion.div className="absolute inset-0 overflow-hidden" style={{ background: bg, color: ink, zIndex: present ? 1 : 0 }}
      initial={still ? { opacity: 0 } : { clipPath: from }}
      animate={still ? { opacity: 1 } : { clipPath: `circle(150% at ${side > 0 ? 100 : 0}% 60%)` }}
      exit={{ opacity: 0.999 }} transition={{ duration: still ? 0.25 : 0.6, ease: [0.5, 0, 0.2, 1] }}>
      {card.type === "intro" && <C.Intro card={card} {...shared} />}
      {card.type === "total" && <C.Total card={card} {...shared} />}
      {card.type === "topMonth" && <C.TopMonth card={card} {...shared} />}
      {card.type === "places" && <C.Places card={card} {...shared} />}
      {card.type === "lookBack" && <C.LookBack card={card} {...shared} />}
      {card.type === "streak" && <C.Streak card={card} {...shared} />}
      {card.type === "montage" && <C.Montage card={card} {...shared} />}
      {card.type === "personality" && <C.Personality card={card} {...shared} />}
      {card.type === "message" && <C.Message card={card} {...shared} />}
      {card.type === "summary" && <C.Summary card={card} {...shared} onReplay={onReplay} />}
      {card.type === "text" && <C.TextCard card={card} {...shared} />}
      {card.type === "photo" && <C.PhotoCard card={card} {...shared} />}
    </motion.div>
  );
}
