// Boot: wait for fonts (they are drawn into engraved textures), pick a quality
// level, build the game, then offer the Begin button.

import { Game } from './game.js';
import { ui } from './ui.js';

function pickQuality() {
  const coarse = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
  const mobile = coarse || /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent);
  const q = mobile
    ? { shadow: 1024, msaa: 4, smaa: true, supersample: 1, maxPixelRatio: 2.5, minPixelRatio: 1.25, maxPixels: 5.2e6, dust: 160, sunShadow: false }
    : { shadow: 2048, msaa: 4, smaa: true, supersample: 1.5, maxPixelRatio: 2.5, minPixelRatio: 1, maxPixels: 9.5e6, dust: 340, sunShadow: true };
  let params = '';
  try { params = window.location.search + window.location.hash; } catch (e) { /* sandboxed */ }
  // high: the device's own preset, never lowered. ultra: everything, never lowered.
  if (/q=high|#high\b/.test(params)) Object.assign(q, { fixed: true });
  if (/q=ultra|#ultra\b/.test(params)) Object.assign(q, { shadow: 4096, msaa: 8, supersample: 2, ssCap: 3, maxPixelRatio: 3, maxPixels: 17e6, fixed: true });
  if (/q=low|#low\b/.test(params)) Object.assign(q, { shadow: 512, msaa: 0, smaa: false, supersample: 1, maxPixelRatio: 1, minPixelRatio: 0.5, dust: 60, sunShadow: false, scale: 0.5, fixed: true });
  if (/q=test/.test(params)) Object.assign(q, { shadow: 1024, msaa: 0, smaa: false, supersample: 1, maxPixelRatio: 1, dust: 120, sunShadow: false, fixed: true });
  return q;
}

async function boot() {
  const canvas = document.getElementById('c');
  try {
    if (document.fonts && document.fonts.load) {
      await Promise.race([
        Promise.all([
          document.fonts.load('600 20px "Cinzel"'),
          document.fonts.load('italic 20px "IM Fell English"'),
          document.fonts.load('italic 20px "Cormorant Garamond"'),
        ]),
        new Promise((r) => setTimeout(r, 2500)),
      ]);
    }
  } catch (e) { /* fall back to system serif */ }

  const game = new Game(canvas, pickQuality());
  window.__vesper = game;
  try {
    await game.load((t) => ui.loading(t));
  } catch (e) {
    console.error(e);
    ui.loading('This device cannot draw the casket (WebGL 2 is needed).');
    return;
  }
  ui.ready(() => game.begin());
}

boot();
