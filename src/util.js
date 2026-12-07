// Small shared helpers: math, seeded randomness, tweens.

export const TAU = Math.PI * 2;
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => t * t * (3 - 2 * t);
export const deg = (d) => (d * Math.PI) / 180;

/** Shortest signed angular difference a - b, in (-PI, PI]. */
export function angDiff(a, b) {
  let d = (a - b) % TAU;
  if (d > Math.PI) d -= TAU;
  if (d <= -Math.PI) d += TAU;
  return d;
}

export const ease = {
  linear: (t) => t,
  in: (t) => t * t * t,
  out: (t) => 1 - Math.pow(1 - t, 3),
  inOut: (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  outBack: (t) => {
    const c1 = 1.70158, c3 = c1 + 1;
    return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
  },
};

/** Deterministic PRNG (mulberry32). */
export function rng(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------------------------------------------------------------- tweens ---
const tweens = new Set();

/** Run fn(k) with k eased 0→1 over `dur` seconds of game time. Resolves when done. */
export function tween(dur, fn, easeFn = ease.inOut) {
  return new Promise((resolve) => {
    const tw = { t: 0, dur: Math.max(1e-4, dur), fn, easeFn, resolve };
    fn(easeFn(0));
    tweens.add(tw);
  });
}

export function wait(sec) {
  return tween(sec, () => {}, ease.linear);
}

export function updateTweens(dt) {
  for (const tw of tweens) {
    tw.t += dt;
    const k = Math.min(1, tw.t / tw.dur);
    tw.fn(tw.easeFn(k));
    if (k >= 1) {
      tweens.delete(tw);
      tw.resolve();
    }
  }
}
