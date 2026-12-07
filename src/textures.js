// Procedural textures. Everything in the game is generated at load: no image files.
//
// Convention for "data" textures: R = height (bumpMap), G = roughness (roughnessMap).

import * as THREE from 'three';
import { TAU, clamp, lerp, rng } from './util.js';

export const FONT_ENGRAVE = '"Cinzel", "Trajan Pro", "Times New Roman", serif';
export const FONT_HAND = '"IM Fell English", "Palatino Linotype", Georgia, serif';

let maxAniso = 4;
export function setMaxAnisotropy(a) {
  maxAniso = Math.min(8, a);
}

export function canvas(w, h = w) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

export function tex(c, { srgb = false, repeat = null, wrap = false } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = maxAniso;
  if (repeat || wrap) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    if (repeat) t.repeat.set(repeat[0], repeat[1]);
  }
  return t;
}

// ----------------------------------------------------------------- noise ---
function makeNoise(seed) {
  const r = rng(seed);
  const perm = new Uint8Array(512);
  const vals = new Float32Array(256);
  for (let i = 0; i < 256; i++) {
    perm[i] = i;
    vals[i] = r();
  }
  for (let i = 255; i > 0; i--) {
    const j = Math.floor(r() * (i + 1));
    const t = perm[i];
    perm[i] = perm[j];
    perm[j] = t;
  }
  for (let i = 0; i < 256; i++) perm[i + 256] = perm[i];
  return (x, y, px = 256, py = 256) => {
    const xi = Math.floor(x), yi = Math.floor(y);
    const xf = x - xi, yf = y - yi;
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const x0 = (((xi % px) + px) % px) & 255, x1 = ((x0 + 1) % px) & 255;
    const y0 = (((yi % py) + py) % py) & 255, y1 = ((y0 + 1) % py) & 255;
    const a = vals[perm[perm[x0] + y0]], b = vals[perm[perm[x1] + y0]];
    const c = vals[perm[perm[x0] + y1]], d = vals[perm[perm[x1] + y1]];
    return a + (b - a) * u + (c - a + (a - b - c + d) * u) * v;
  };
}

function fbm(n, x, y, oct, px, py) {
  let s = 0, a = 0.5, t = 0;
  for (let i = 0; i < oct; i++) {
    s += a * n(x, y, px, py);
    t += a;
    x *= 2; y *= 2; px *= 2; py *= 2; a *= 0.5;
  }
  return s / t;
}

function pixels(size, fn) {
  const c = canvas(size), d = canvas(size);
  const cc = c.getContext('2d'), dc = d.getContext('2d');
  const ci = cc.createImageData(size, size), di = dc.createImageData(size, size);
  const out = [0, 0, 0, 0, 0]; // r g b height rough
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      fn(x / size, y / size, out, x, y);
      const i = (y * size + x) * 4;
      ci.data[i] = out[0]; ci.data[i + 1] = out[1]; ci.data[i + 2] = out[2]; ci.data[i + 3] = 255;
      di.data[i] = clamp(out[3], 0, 1) * 255;
      di.data[i + 1] = clamp(out[4], 0, 1) * 255;
      di.data[i + 2] = 0; di.data[i + 3] = 255;
    }
  }
  cc.putImageData(ci, 0, 0);
  dc.putImageData(di, 0, 0);
  return { color: c, data: d };
}

// ------------------------------------------------------------------ wood ---
export function woodCanvases(seed = 3, size = 1024) {
  const n = makeNoise(seed);
  const dark = [36, 21, 12], light = [116, 72, 40];
  return pixels(size, (u, v, o) => {
    const warp = fbm(n, u * 4, v * 2, 4, 4, 2);
    const rings = u * 16 + (warp - 0.5) * 6.5;
    const s = 0.5 + 0.5 * Math.sin(rings * TAU);
    const fiber = fbm(n, u * 128, v * 4, 3, 128, 4);
    const pn = n(u * 512, v * 40, 512, 40);
    const pore = pn > 0.78 ? (pn - 0.78) / 0.22 : 0;
    const tone = fbm(n, u * 2 + 7, v * 2 + 3, 2, 2, 2);
    const t = clamp(0.2 + 0.4 * Math.pow(s, 1.4) + 0.6 * (fiber - 0.5) + 0.45 * (tone - 0.5), 0, 1);
    const k = 1 - 0.5 * pore;
    o[0] = lerp(dark[0], light[0], t) * k;
    o[1] = lerp(dark[1], light[1], t) * k;
    o[2] = lerp(dark[2], light[2], t) * k;
    o[3] = 0.55 + 0.22 * s + 0.25 * (fiber - 0.5) - 0.5 * pore;
    o[4] = 0.34 + 0.18 * (1 - s) + 0.35 * pore + 0.12 * (fiber - 0.5);
  });
}

// ----------------------------------------------------------------- brass ---
let brassBase = null;
export function brassCanvases(size = 512) {
  if (brassBase) return brassBase;
  const n = makeNoise(11);
  const r = rng(5);
  const row = new Float32Array(size);
  let acc = 0.5;
  for (let i = 0; i < size; i++) {
    acc = clamp(acc + (r() - 0.5) * 0.5, 0, 1);
    row[i] = acc;
  }
  row[size - 1] = (row[0] + row[size - 2]) / 2;
  const base = [216, 170, 92], pat = [118, 84, 40];
  const out = pixels(size, (u, v, o, x, y) => {
    const p0 = fbm(n, u * 5, v * 5, 5, 5, 5);
    const p = clamp((p0 - 0.5) / 0.22, 0, 1);
    const sp = n(u * 256, v * 256) > 0.93 ? 1 : 0;
    const k = (0.9 + 0.16 * row[y]) * (1 - 0.22 * sp);
    o[0] = lerp(base[0], pat[0], p * 0.72) * k;
    o[1] = lerp(base[1], pat[1], p * 0.72) * k;
    o[2] = lerp(base[2], pat[2], p * 0.72) * k;
    o[3] = 0.5 + 0.1 * (row[y] - 0.5) - 0.05 * sp;
    o[4] = 0.24 + 0.3 * p + 0.14 * (row[y] - 0.5) + 0.2 * sp;
  });
  // hairline scratches
  for (const [c, light, darkc] of [
    [out.color, 'rgba(255,236,190,0.10)', 'rgba(40,24,8,0.10)'],
    [out.data, 'rgba(160,150,0,0.25)', 'rgba(90,170,0,0.25)'],
  ]) {
    const ctx = c.getContext('2d');
    const rr = rng(9);
    for (let i = 0; i < 90; i++) {
      const x = rr() * size, y = rr() * size, a = rr() * TAU, l = 20 + rr() * 120;
      ctx.strokeStyle = i % 3 ? light : darkc;
      ctx.lineWidth = 0.6 + rr() * 0.7;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + (rr() - 0.5) * 12, y + Math.sin(a) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l);
      ctx.stroke();
    }
  }
  brassBase = out;
  return out;
}

/** Lathe-turned brass: concentric brushing around the centre of the canvas. */
function paintCircularBrass(cc, dc, w, h, seed = 2, silver = false) {
  const r = rng(seed);
  const cx = w / 2, cy = h / 2, R = Math.hypot(cx, cy);
  cc.fillStyle = silver ? 'rgb(226,220,203)' : 'rgb(206,160,84)';
  cc.fillRect(0, 0, w, h);
  dc.fillStyle = silver ? 'rgb(128,128,0)' : 'rgb(128,70,0)';
  dc.fillRect(0, 0, w, h);
  for (let rad = 1; rad < R; rad += 1.1) {
    const a = r();
    cc.strokeStyle = a > 0.5 ? `rgba(255,232,180,${(a - 0.5) * 0.22})` : `rgba(60,36,10,${(0.5 - a) * 0.26})`;
    cc.lineWidth = 1.3;
    cc.beginPath(); cc.arc(cx, cy, rad, 0, TAU); cc.stroke();
    dc.strokeStyle = `rgb(${Math.round(105 + a * 46)},${Math.round((silver ? 100 : 48) + r() * 52)},0)`;
    dc.lineWidth = 1.3;
    dc.beginPath(); dc.arc(cx, cy, rad, 0, TAU); dc.stroke();
  }
  // patina blotches
  const n = makeNoise(seed + 40);
  const blot = canvas(64);
  const bc = blot.getContext('2d');
  const id = bc.createImageData(64, 64);
  for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) {
    const p = clamp((fbm(n, x / 12, y / 12, 3, 64, 64) - 0.52) / 0.2, 0, 1);
    const i = (y * 64 + x) * 4;
    id.data[i] = 70; id.data[i + 1] = 46; id.data[i + 2] = 16; id.data[i + 3] = p * (silver ? 60 : 120);
  }
  bc.putImageData(id, 0, 0);
  cc.drawImage(blot, 0, 0, w, h);
}

/**
 * An engraved brass plate. `draw(ctx, w, h)` strokes/fills using the *current*
 * styles and must not set colours itself: it is run once with dark ink on the colour
 * canvas and once with (low height, high roughness) on the data canvas.
 */
export function engravedCanvases(w, h, draw, { base = 'flat', ink = 'rgba(30,18,8,0.93)' } = {}) {
  const c = canvas(w, h), d = canvas(w, h);
  const cc = c.getContext('2d'), dc = d.getContext('2d');
  if (base === 'circ' || base === 'silver') {
    paintCircularBrass(cc, dc, w, h, 2, base === 'silver');
  } else {
    const b = brassCanvases();
    cc.fillStyle = cc.createPattern(b.color, 'repeat');
    cc.fillRect(0, 0, w, h);
    dc.fillStyle = dc.createPattern(b.data, 'repeat');
    dc.fillRect(0, 0, w, h);
  }
  for (const [ctx, style] of [[cc, ink], [dc, 'rgb(18,225,0)']]) {
    ctx.strokeStyle = style;
    ctx.fillStyle = style;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.save();
    draw(ctx, w, h);
    ctx.restore();
  }
  return { color: c, data: d };
}

// ---------------------------------------------------------------- glyphs ---
export const GLYPHS = ['sun', 'moon', 'star', 'comet', 'saturn', 'spiral', 'hourglass', 'wave'];

/** Draw a glyph centred at (x,y) with radius r, rotated by rot. Uses current styles. */
export function glyph(ctx, name, x, y, r, rot = 0) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot);
  ctx.lineWidth = Math.max(1.2, r * 0.11);
  ctx.beginPath();
  switch (name) {
    case 'sun':
      ctx.arc(0, 0, r * 0.4, 0, TAU);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(0, 0, r * 0.12, 0, TAU);
      ctx.fill();
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const a = (i * TAU) / 8;
        const r1 = r * 0.58, r2 = r * (i % 2 ? 0.82 : 1);
        ctx.moveTo(Math.cos(a) * r1, Math.sin(a) * r1);
        ctx.lineTo(Math.cos(a) * r2, Math.sin(a) * r2);
      }
      ctx.stroke();
      break;
    case 'moon':
      ctx.arc(0, 0, r * 0.82, -Math.PI * 0.62, Math.PI * 0.62, true);
      ctx.arc(r * 0.42, 0, r * 0.74, Math.PI * 0.78, -Math.PI * 0.78, false);
      ctx.closePath();
      ctx.fill();
      break;
    case 'star':
      for (let i = 0; i < 8; i++) {
        const a = (i * TAU) / 8 - Math.PI / 2;
        const rr = i % 2 ? r * 0.2 : r;
        ctx[i ? 'lineTo' : 'moveTo'](Math.cos(a) * rr, Math.sin(a) * rr);
      }
      ctx.closePath();
      ctx.fill();
      break;
    case 'comet':
      ctx.arc(r * 0.45, -r * 0.45, r * 0.26, 0, TAU);
      ctx.fill();
      ctx.beginPath();
      for (let i = -1; i <= 1; i++) {
        ctx.moveTo(r * 0.3 + i * r * 0.12, -r * 0.3 - i * r * 0.12);
        ctx.quadraticCurveTo(-r * 0.2 + i * r * 0.3, r * 0.1 - i * r * 0.3, -r * 0.85 + i * r * 0.28, r * 0.85 + i * r * 0.28 * -1);
      }
      ctx.stroke();
      break;
    case 'saturn':
      ctx.arc(0, 0, r * 0.42, 0, TAU);
      ctx.fill();
      ctx.beginPath();
      ctx.ellipse(0, 0, r, r * 0.3, -0.4, 0, TAU);
      ctx.stroke();
      break;
    case 'spiral':
      for (let i = 0; i <= 60; i++) {
        const a = (i / 60) * TAU * 2.3, rr = (i / 60) * r * 0.95;
        ctx[i ? 'lineTo' : 'moveTo'](Math.cos(a) * rr, Math.sin(a) * rr);
      }
      ctx.stroke();
      break;
    case 'hourglass':
      ctx.moveTo(-r * 0.6, -r * 0.85);
      ctx.lineTo(r * 0.6, -r * 0.85);
      ctx.lineTo(-r * 0.6, r * 0.85);
      ctx.lineTo(r * 0.6, r * 0.85);
      ctx.closePath();
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-r * 0.32, r * 0.42); ctx.lineTo(r * 0.32, r * 0.42); ctx.lineTo(0, 0.02 * r);
      ctx.closePath();
      ctx.fill();
      break;
    case 'wave':
      for (let k = -1; k <= 1; k++) {
        for (let i = 0; i <= 24; i++) {
          const px = -r + (i / 24) * 2 * r;
          const py = k * r * 0.5 + Math.sin((i / 24) * TAU * 1.5) * r * 0.2;
          ctx[i ? 'lineTo' : 'moveTo'](px, py);
        }
      }
      ctx.stroke();
      break;
    // --- the four stations of the day ring on the maker's face ---
    case 'noon':
      glyph(ctx, 'sun', 0, 0, r);
      break;
    case 'midnight':
      glyph(ctx, 'moon', -r * 0.1, 0, r * 0.8);
      ctx.beginPath();
      for (const [sx, sy] of [[0.55, -0.5], [0.7, 0.35], [0.25, 0.75]]) {
        ctx.moveTo(sx * r + r * 0.07, sy * r);
        ctx.arc(sx * r, sy * r, r * 0.07, 0, TAU);
      }
      ctx.fill();
      break;
    case 'dusk':
    case 'dawn': {
      // half sun on the horizon
      ctx.moveTo(-r, r * 0.35); ctx.lineTo(r, r * 0.35);
      ctx.moveTo(r * 0.5, r * 0.35);
      ctx.arc(0, r * 0.35, r * 0.5, 0, Math.PI, true);
      ctx.moveTo(-r * 0.6, r * 0.62); ctx.lineTo(r * 0.6, r * 0.62);
      ctx.moveTo(-r * 0.3, r * 0.86); ctx.lineTo(r * 0.3, r * 0.86);
      ctx.stroke();
      if (name === 'dawn') {
        ctx.beginPath();
        for (let i = 1; i < 6; i++) {
          const a = Math.PI + (i * Math.PI) / 6;
          ctx.moveTo(Math.cos(a) * r * 0.65, r * 0.35 + Math.sin(a) * r * 0.65);
          ctx.lineTo(Math.cos(a) * r * 0.95, r * 0.35 + Math.sin(a) * r * 0.95);
        }
        ctx.stroke();
      } else {
        glyph(ctx, 'star', 0, -r * 0.62, r * 0.36);
      }
      break;
    }
  }
  ctx.restore();
}

// ----------------------------------------------------------- small maps ---
export function knurlCanvas() {
  const s = 64, c = canvas(s), x = c.getContext('2d');
  x.fillStyle = 'rgb(70,120,0)';
  x.fillRect(0, 0, s, s);
  x.strokeStyle = 'rgb(220,60,0)';
  x.lineWidth = 3.2;
  for (let i = -s; i < s * 2; i += 8) {
    x.beginPath(); x.moveTo(i, 0); x.lineTo(i + s, s); x.stroke();
    x.beginPath(); x.moveTo(i, s); x.lineTo(i + s, 0); x.stroke();
  }
  return c;
}

export function threadCanvas() {
  const s = 64, c = canvas(s), x = c.getContext('2d');
  x.fillStyle = 'rgb(60,130,0)';
  x.fillRect(0, 0, s, s);
  x.strokeStyle = 'rgb(230,60,0)';
  x.lineWidth = 7;
  for (let i = -s; i < s * 2; i += 16) {
    x.beginPath(); x.moveTo(-4, i + 8); x.lineTo(s + 4, i - 8 + 0.0); x.stroke();
  }
  return c;
}

export function leatherCanvases(size = 512) {
  const n = makeNoise(21);
  return pixels(size, (u, v, o) => {
    const a = fbm(n, u * 64, v * 64, 3, 64, 64);
    const cell = Math.abs(n(u * 96, v * 96, 96, 96) - 0.5) * 2;
    const wear = fbm(n, u * 3, v * 3, 4, 3, 3);
    const k = 0.75 + 0.35 * a + 0.25 * (wear - 0.5);
    o[0] = 26 * k; o[1] = 46 * k; o[2] = 38 * k;
    o[3] = 0.35 + 0.4 * a + 0.3 * cell;
    o[4] = 0.5 + 0.25 * cell - 0.2 * (wear - 0.5);
  });
}

/** Blued steel with perlage (overlapping engine-turned circles), like a watch plate. */
export function perlageCanvases(w = 768, h = 512) {
  const c = canvas(w, h), d = canvas(w, h);
  const cc = c.getContext('2d'), dc = d.getContext('2d');
  cc.fillStyle = 'rgb(30,36,52)';
  cc.fillRect(0, 0, w, h);
  dc.fillStyle = 'rgb(128,95,0)';
  dc.fillRect(0, 0, w, h);
  const R = 30;
  let rowi = 0;
  for (let y = -R; y < h + R; y += R * 0.8, rowi++) {
    for (let x = -R + (rowi % 2 ? R * 0.5 : 0); x < w + R; x += R) {
      const g = cc.createRadialGradient(x, y, 1, x, y, R);
      g.addColorStop(0, 'rgba(96,112,150,0.75)');
      g.addColorStop(0.55, 'rgba(40,48,70,0.85)');
      g.addColorStop(1, 'rgba(20,24,38,0.95)');
      cc.fillStyle = g;
      cc.beginPath(); cc.arc(x, y, R, 0, TAU); cc.fill();
      dc.fillStyle = 'rgb(128,105,0)';
      dc.beginPath(); dc.arc(x, y, R, 0, TAU); dc.fill();
      for (let rr = 3; rr < R; rr += 3) {
        dc.strokeStyle = `rgb(${rr % 6 ? 150 : 100},${rr % 6 ? 60 : 130},0)`;
        dc.lineWidth = 1.5;
        dc.beginPath(); dc.arc(x, y, rr, 0, TAU); dc.stroke();
      }
    }
  }
  return { color: c, data: d };
}

/** Deep-blue enamel night sky with gilt stars and invented constellations. */
export function skyCanvases(size = 1024, seed = 77, { ring = true } = {}) {
  const c = canvas(size), e = canvas(size);
  const cc = c.getContext('2d'), ec = e.getContext('2d');
  const g = cc.createRadialGradient(size / 2, size / 2, size * 0.05, size / 2, size / 2, size * 0.72);
  g.addColorStop(0, 'rgb(22,34,84)');
  g.addColorStop(0.6, 'rgb(12,18,52)');
  g.addColorStop(1, 'rgb(5,7,24)');
  cc.fillStyle = g;
  cc.fillRect(0, 0, size, size);
  ec.fillStyle = '#000';
  ec.fillRect(0, 0, size, size);
  const r = rng(seed);
  const gold = 'rgb(232,196,120)';
  const both = (fn) => { fn(cc); fn(ec); };
  both((x) => { x.fillStyle = gold; x.strokeStyle = gold; x.lineCap = 'round'; });
  // field stars
  for (let i = 0; i < 420; i++) {
    const px = r() * size, py = r() * size, s = r();
    const rad = s > 0.96 ? 3.2 : s > 0.8 ? 1.8 : 0.9;
    both((x) => { x.globalAlpha = 0.5 + r() * 0.5; x.beginPath(); x.arc(px, py, rad, 0, TAU); x.fill(); });
  }
  // constellations
  for (let k = 0; k < 9; k++) {
    let px = size * (0.12 + r() * 0.76), py = size * (0.12 + r() * 0.76);
    const pts = [[px, py]];
    const nseg = 3 + Math.floor(r() * 4);
    let a = r() * TAU;
    for (let i = 0; i < nseg; i++) {
      a += (r() - 0.5) * 2.2;
      const l = size * (0.04 + r() * 0.06);
      px += Math.cos(a) * l; py += Math.sin(a) * l;
      pts.push([px, py]);
    }
    both((x) => {
      x.globalAlpha = 0.55; x.lineWidth = 1.4;
      x.beginPath();
      pts.forEach((p, i) => x[i ? 'lineTo' : 'moveTo'](p[0], p[1]));
      x.stroke();
      x.globalAlpha = 1;
      for (const p of pts) glyph(x, 'star', p[0], p[1], 5 + r() * 6);
    });
  }
  if (ring) {
    both((x) => {
      x.globalAlpha = 0.9; x.lineWidth = 2.5;
      for (const rad of [0.47, 0.455]) { x.beginPath(); x.arc(size / 2, size / 2, size * rad, 0, TAU); x.stroke(); }
      x.lineWidth = 2;
      for (let i = 0; i < 72; i++) {
        const a = (i / 72) * TAU, r1 = size * 0.455, r2 = size * (i % 6 ? 0.44 : 0.425);
        x.beginPath();
        x.moveTo(size / 2 + Math.cos(a) * r1, size / 2 + Math.sin(a) * r1);
        x.lineTo(size / 2 + Math.cos(a) * r2, size / 2 + Math.sin(a) * r2);
        x.stroke();
      }
    });
  }
  both((x) => { x.globalAlpha = 1; });
  return { color: c, emissive: e };
}

/** The arched observatory window: moon, stars, leaded mullions. */
export function windowCanvas() {
  const w = 512, h = 1024, c = canvas(w, h), x = c.getContext('2d');
  x.fillStyle = '#000';
  x.fillRect(0, 0, w, h);
  x.save();
  x.beginPath();
  x.moveTo(20, h); x.lineTo(20, 280); x.arc(w / 2, 280, w / 2 - 20, Math.PI, 0); x.lineTo(w - 20, h);
  x.closePath();
  x.clip();
  const g = x.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, 'rgb(10,18,48)');
  g.addColorStop(0.7, 'rgb(28,44,88)');
  g.addColorStop(1, 'rgb(52,70,112)');
  x.fillStyle = g;
  x.fillRect(0, 0, w, h);
  const r = rng(4);
  for (let i = 0; i < 260; i++) {
    x.fillStyle = `rgba(230,236,255,${0.3 + r() * 0.7})`;
    x.beginPath(); x.arc(r() * w, r() * h * 0.9, r() > 0.92 ? 2 : 1, 0, TAU); x.fill();
  }
  const mg = x.createRadialGradient(330, 300, 10, 330, 300, 190);
  mg.addColorStop(0, 'rgba(235,240,255,1)');
  mg.addColorStop(0.2, 'rgba(225,232,255,0.95)');
  mg.addColorStop(0.24, 'rgba(160,185,240,0.35)');
  mg.addColorStop(1, 'rgba(120,150,230,0)');
  x.fillStyle = mg;
  x.fillRect(0, 0, w, h);
  x.restore();
  // mullions
  x.strokeStyle = '#000';
  x.lineWidth = 10;
  for (let i = 1; i < 4; i++) { x.beginPath(); x.moveTo((w * i) / 4, 0); x.lineTo((w * i) / 4, h); x.stroke(); }
  for (let j = 1; j < 7; j++) { x.beginPath(); x.moveTo(0, (h * j) / 7 + 60); x.lineTo(w, (h * j) / 7 + 60); x.stroke(); }
  return c;
}

// ---------------------------------------------------------------- letter ---
export const LETTER_LINES = [
  ['My dear Wren,', 1],
  ['', 0],
  ['If this has reached you, then the observatory is yours — and so is the casket on the table.', 0],
  ['', 0],
  ['I built it the winter the comet came, to keep one small thing safe from men who count the stars only to own them.', 0],
  ['', 0],
  ['No key that money buys will open it. Every lock upon it answers to the sky. Begin where every honest night begins: set the jewel where the evening star hangs above the drowning sun.', 0],
  ['', 0],
  ['After that, trust your hands. Brass remembers.', 0],
  ['', 0],
  ['— O. M.', 2],
  ['', 0],
  ['P.S.  The rest I have written for the glass alone.', 0],
];

export function letterCanvases() {
  const w = 1024, h = 1448;
  const n = makeNoise(31);
  const c = canvas(w, h), x = c.getContext('2d');
  // parchment base (low-res noise, upscaled)
  const s = 256, small = canvas(s, Math.round((s * h) / w)), sc = small.getContext('2d');
  const id = sc.createImageData(small.width, small.height);
  for (let yy = 0; yy < small.height; yy++) for (let xx = 0; xx < small.width; xx++) {
    const u = xx / small.width, v = yy / small.height;
    const st = fbm(n, u * 6, v * 8, 5, 256, 256);
    const edge = Math.min(u, 1 - u, v, 1 - v);
    const k = 0.86 + 0.2 * st - 0.25 * Math.pow(1 - clamp(edge * 9, 0, 1), 2);
    const i = (yy * small.width + xx) * 4;
    id.data[i] = 228 * k; id.data[i + 1] = 211 * k; id.data[i + 2] = 174 * k; id.data[i + 3] = 255;
  }
  sc.putImageData(id, 0, 0);
  x.drawImage(small, 0, 0, w, h);
  // fibres
  const r = rng(8);
  for (let i = 0; i < 500; i++) {
    x.strokeStyle = `rgba(${r() > 0.5 ? '120,96,60' : '250,240,215'},${0.05 + r() * 0.1})`;
    x.lineWidth = 0.8;
    const px = r() * w, py = r() * h, a = r() * TAU, l = 6 + r() * 22;
    x.beginPath(); x.moveTo(px, py); x.lineTo(px + Math.cos(a) * l, py + Math.sin(a) * l); x.stroke();
  }
  // fold creases
  for (const fy of [h / 3, (2 * h) / 3]) {
    x.fillStyle = 'rgba(80,60,30,0.12)'; x.fillRect(0, fy - 2, w, 3);
    x.fillStyle = 'rgba(255,250,235,0.20)'; x.fillRect(0, fy + 1, w, 2);
  }
  // ink
  x.fillStyle = 'rgba(42,28,20,0.9)';
  x.textBaseline = 'alphabetic';
  let y = 170;
  const margin = 120, maxW = w - margin * 2;
  for (const [line, kind] of LETTER_LINES) {
    const sizePx = kind === 1 ? 54 : 37;
    x.font = `italic ${sizePx}px ${FONT_HAND}`;
    if (!line) { y += 26; continue; }
    const words = line.split(' ');
    let cur = '';
    const rows = [];
    for (const wd of words) {
      const t = cur ? cur + ' ' + wd : wd;
      if (x.measureText(t).width > maxW && cur) { rows.push(cur); cur = wd; } else cur = t;
    }
    rows.push(cur);
    for (const row of rows) {
      const tx = kind === 2 ? w - margin - x.measureText(row).width : margin;
      x.fillText(row, tx + (r() - 0.5) * 3, y + (r() - 0.5) * 2);
      y += sizePx * 1.42;
    }
  }
  const psY = y;
  // hidden layer: what the glass shows (white on black, used as an alpha mask)
  const hc = canvas(w, h), hx = hc.getContext('2d');
  hx.fillStyle = '#000';
  hx.fillRect(0, 0, w, h);
  hx.fillStyle = '#fff';
  hx.strokeStyle = '#fff';
  hx.lineCap = 'round';
  const gy = Math.min(h - 200, psY + 120);
  ['comet', 'moon', 'saturn'].forEach((gname, i) => {
    const gx = w / 2 + (i - 1) * 250;
    glyph(hx, gname, gx, gy, 78);
    hx.lineWidth = 3;
    hx.beginPath(); hx.arc(gx, gy, 108, 0, TAU); hx.stroke();
    hx.font = `600 40px ${FONT_ENGRAVE}`;
    const lab = ['I', 'II', 'III'][i];
    hx.fillText(lab, gx - hx.measureText(lab).width / 2, gy + 168);
  });
  hx.lineWidth = 2.5;
  hx.beginPath(); hx.moveTo(w / 2 - 330, gy - 150); hx.lineTo(w / 2 + 330, gy - 150); hx.stroke();
  return { color: c, hidden: hc };
}

/** Soft round sprite for dust and glows. */
export function dotCanvas() {
  const c = canvas(64), x = c.getContext('2d');
  const g = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  g.addColorStop(0, 'rgba(255,255,255,1)');
  g.addColorStop(0.3, 'rgba(255,255,255,0.45)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = g;
  x.fillRect(0, 0, 64, 64);
  return c;
}
