"use client";
import { type MotionValue, backOut, cubicBezier, motion, useTransform } from "motion/react";
import type { CSSProperties, ReactNode } from "react";

/** Seconds since the card appeared. It stops while paused, so everything derived from it stops too. */
export type Clock = MotionValue<number>;

const out = cubicBezier(0.16, 1, 0.3, 1);

/** 0 to 1 between `at` and `at + length`. */
export function useAt(t: Clock, at: number, length = 0.7, spring = false) {
  return useTransform(t, [at, at + length], [0, 1], { ease: spring ? backOut : out });
}

interface Props { t: Clock; at: number; children?: ReactNode; className?: string; style?: CSSProperties }

export function Rise({ t, at, children, className, style, y = 28 }: Props & { y?: number }) {
  const p = useAt(t, at);
  const offset = useTransform(p, (v) => (1 - v) * y);
  return <motion.div className={className} style={{ ...style, opacity: p, y: offset }}>{children}</motion.div>;
}

export function Pop({ t, at, children, className, style, rotate = 0, from = 0 }: Props & { rotate?: number; from?: number }) {
  const p = useAt(t, at, 0.55, true);
  const scale = useTransform(p, (v) => from + (1 - from) * v);
  const opacity = useTransform(t, [at, at + 0.08], [0, 1]);
  return <motion.div className={className} style={{ ...style, rotate, scale, opacity }}>{children}</motion.div>;
}

/** Text slides up from behind an edge. */
export function Reveal({ t, at, children, className, style }: Props) {
  const p = useAt(t, at, 0.8);
  const y = useTransform(p, (v) => `${(1 - v) * 110}%`);
  return (
    <div className={className} style={{ ...style, overflow: "hidden", paddingBottom: "0.18em", marginBottom: "-0.18em" /* room for g, p and y */ }}>
      <motion.div style={{ y }}>{children}</motion.div>
    </div>
  );
}

/** Like cqw, but shrinks on short screens (e.g. Safari with its toolbars showing). */
export const u = (n: number) => `min(${n.toFixed(2)}cqw, ${(n * 0.465).toFixed(2)}cqh)`;

/** Poster-type size that fits the longest line into `width` cqw. */
export function fit(lines: string[], width: number, max: number) {
  return u(Math.min(max, width / (Math.max(1, ...lines.map((l) => l.length)) * 0.78)));
}
