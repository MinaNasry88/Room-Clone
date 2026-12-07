// All sound is synthesised with WebAudio: clicks, ratchets, wood, bells, room tone.

import { clamp } from './util.js';

class Sound {
  constructor() {
    this.ctx = null;
    this.muted = false;
    this.loops = {};
  }

  /** Must be called from a user gesture. */
  init() {
    if (this.ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      this.ctx = new AC();
    } catch (e) {
      return;
    }
    const c = this.ctx;
    this.master = c.createGain();
    this.master.gain.value = 0.9;
    const comp = c.createDynamicsCompressor();
    comp.threshold.value = -14;
    comp.ratio.value = 4;
    this.master.connect(comp);
    comp.connect(c.destination);

    // A small plate-like room reverb from decaying noise.
    const len = Math.floor(c.sampleRate * 2.4);
    const ir = c.createBuffer(2, len, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = ir.getChannelData(ch);
      let lp = 0;
      for (let i = 0; i < len; i++) {
        const t = i / len;
        lp += (Math.random() * 2 - 1 - lp) * (0.55 - 0.4 * t);
        d[i] = lp * Math.pow(1 - t, 2.6);
      }
    }
    this.reverb = c.createConvolver();
    this.reverb.buffer = ir;
    this.wet = c.createGain();
    this.wet.gain.value = 0.55;
    this.reverb.connect(this.wet);
    this.wet.connect(this.master);

    const nlen = c.sampleRate * 2;
    this.noise = c.createBuffer(1, nlen, c.sampleRate);
    const nd = this.noise.getChannelData(0);
    for (let i = 0; i < nlen; i++) nd[i] = Math.random() * 2 - 1;

    this.loops.slide = this._loop(520, 0.9, 'bandpass');
    this.loops.roll = this._loop(1700, 1.6, 'bandpass');
    this.loops.whirr = this._loop(2600, 2.5, 'bandpass');
    this._ambience();
  }

  resume() {
    if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
  }

  setMuted(m) {
    this.muted = m;
    if (this.ctx) this.master.gain.setTargetAtTime(m ? 0 : 0.9, this.ctx.currentTime, 0.05);
  }

  _out(node, send = 0.15) {
    node.connect(this.master);
    if (send > 0) {
      const s = this.ctx.createGain();
      s.gain.value = send;
      node.connect(s);
      s.connect(this.reverb);
    }
  }

  _noise(dur, { type = 'bandpass', f = 2000, q = 1, vol = 0.2, attack = 0.001, send = 0.15, when = 0, f2 = 0 } = {}) {
    const c = this.ctx, t = c.currentTime + when;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    src.loopStart = Math.random();
    const flt = c.createBiquadFilter();
    flt.type = type;
    flt.frequency.setValueAtTime(f, t);
    if (f2) flt.frequency.exponentialRampToValueAtTime(f2, t + dur);
    flt.Q.value = q;
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(vol, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(flt);
    flt.connect(g);
    this._out(g, send);
    src.start(t, Math.random() * 1.5);
    src.stop(t + dur + 0.05);
  }

  _tone(f, dur, { type = 'sine', vol = 0.2, f2 = 0, attack = 0.002, send = 0.2, when = 0 } = {}) {
    const c = this.ctx, t = c.currentTime + when;
    const o = c.createOscillator();
    o.type = type;
    o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + dur);
    const g = c.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(vol, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    this._out(g, send);
    o.start(t);
    o.stop(t + dur + 0.05);
  }

  /** FM bell. */
  _bell(f, { vol = 0.14, dur = 2.4, when = 0, ratio = 3.52, index = 2.2 } = {}) {
    const c = this.ctx, t = c.currentTime + when;
    const car = c.createOscillator(), mod = c.createOscillator();
    const mg = c.createGain(), g = c.createGain();
    car.frequency.value = f;
    mod.frequency.value = f * ratio;
    mg.gain.setValueAtTime(f * index, t);
    mg.gain.exponentialRampToValueAtTime(f * 0.05, t + dur * 0.7);
    mod.connect(mg);
    mg.connect(car.frequency);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(vol, t + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    car.connect(g);
    this._out(g, 0.6);
    car.start(t); mod.start(t);
    car.stop(t + dur + 0.1); mod.stop(t + dur + 0.1);
  }

  _loop(f, q, type) {
    const c = this.ctx;
    const src = c.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const flt = c.createBiquadFilter();
    flt.type = type;
    flt.frequency.value = f;
    flt.Q.value = q;
    const g = c.createGain();
    g.gain.value = 0;
    src.connect(flt);
    flt.connect(g);
    this._out(g, 0.1);
    src.start();
    return { g, flt, level: 0 };
  }

  /** Drive a continuous friction/rolling loop. Call every frame with the current speed. */
  loop(name, level, freq = 0) {
    if (!this.ctx) return;
    const l = this.loops[name];
    if (!l) return;
    level = clamp(level, 0, 1);
    if (Math.abs(level - l.level) < 0.004 && !freq) return;
    l.level = level;
    l.g.gain.setTargetAtTime(level, this.ctx.currentTime, 0.04);
    if (freq) l.flt.frequency.setTargetAtTime(freq, this.ctx.currentTime, 0.05);
  }

  _ambience() {
    const c = this.ctx;
    const bus = c.createGain();
    bus.gain.value = 0;
    bus.gain.linearRampToValueAtTime(1, c.currentTime + 6);
    bus.connect(this.master);
    const s = c.createGain();
    s.gain.value = 0.5;
    bus.connect(s);
    s.connect(this.reverb);
    // drone: a low fifth with slow beating
    for (const [f, v] of [[55, 0.05], [55.4, 0.04], [82.5, 0.03], [110.3, 0.012], [164.9, 0.008]]) {
      const o = c.createOscillator();
      o.frequency.value = f;
      const g = c.createGain();
      g.gain.value = v;
      const lfo = c.createOscillator();
      lfo.frequency.value = 0.03 + Math.random() * 0.06;
      const lg = c.createGain();
      lg.gain.value = v * 0.6;
      lfo.connect(lg);
      lg.connect(g.gain);
      o.connect(g);
      g.connect(bus);
      o.start(); lfo.start();
    }
    // room air
    const src = c.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const lp = c.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = 260;
    const g = c.createGain();
    g.gain.value = 0.05;
    src.connect(lp); lp.connect(g); g.connect(bus);
    src.start();
    // a long-case clock somewhere in the dark
    let n = 0;
    const tick = () => {
      if (!this.ctx) return;
      const t = c.currentTime + 0.05;
      const o = c.createBufferSource();
      o.buffer = this.noise;
      const f = c.createBiquadFilter();
      f.type = 'bandpass';
      f.frequency.value = n % 2 ? 1500 : 1150;
      f.Q.value = 9;
      const gg = c.createGain();
      gg.gain.setValueAtTime(0.0001, t);
      gg.gain.linearRampToValueAtTime(0.05, t + 0.002);
      gg.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
      o.connect(f); f.connect(gg); gg.connect(bus);
      o.start(t, Math.random()); o.stop(t + 0.15);
      n++;
    };
    this._clock = setInterval(tick, 1000);
  }

  // ------------------------------------------------------------- one-shots ---
  click(vol = 1, pitch = 1) {
    if (!this.ctx) return;
    const p = pitch * (0.94 + Math.random() * 0.12);
    this._noise(0.028, { f: 3100 * p, q: 3.5, vol: 0.22 * vol, send: 0.1 });
    this._tone(880 * p, 0.03, { vol: 0.07 * vol, f2: 420 * p, send: 0.05 });
  }

  tick(vol = 1) {
    if (!this.ctx) return;
    this._noise(0.016, { f: 5200 * (0.9 + Math.random() * 0.2), q: 5, vol: 0.12 * vol, send: 0.05 });
  }

  ratchet(vol = 1) {
    if (!this.ctx) return;
    this._noise(0.022, { f: 2400 * (0.92 + Math.random() * 0.16), q: 6, vol: 0.2 * vol, send: 0.12 });
    this._tone(1900, 0.02, { vol: 0.03 * vol, f2: 900, type: 'triangle', send: 0.05 });
  }

  clunk(vol = 1) {
    if (!this.ctx) return;
    this._tone(150, 0.16, { vol: 0.5 * vol, f2: 62, send: 0.25 });
    this._noise(0.07, { type: 'lowpass', f: 1100, vol: 0.35 * vol, send: 0.25 });
    for (const [f, v] of [[523, 0.05], [1317, 0.03], [2140, 0.018]]) this._tone(f * (0.98 + Math.random() * 0.04), 0.35, { vol: v * vol, send: 0.5 });
  }

  thunk(vol = 1) {
    if (!this.ctx) return;
    this._tone(105, 0.14, { vol: 0.45 * vol, f2: 55, send: 0.2 });
    this._noise(0.06, { type: 'lowpass', f: 700, vol: 0.3 * vol, send: 0.2 });
  }

  latch(vol = 1) {
    if (!this.ctx) return;
    this.click(vol * 1.2, 0.7);
    this._tone(310, 0.09, { vol: 0.16 * vol, f2: 150, when: 0.035, send: 0.3 });
    this._noise(0.05, { f: 1500, q: 2, vol: 0.2 * vol, when: 0.035 });
  }

  ballHit(vol = 1) {
    if (!this.ctx) return;
    vol = clamp(vol, 0, 1);
    this._tone(3400 + Math.random() * 900, 0.03, { vol: 0.12 * vol, f2: 2100, send: 0.15 });
    this._noise(0.012, { type: 'highpass', f: 3500, vol: 0.14 * vol, send: 0.1 });
  }

  paper() {
    if (!this.ctx) return;
    this._noise(0.26, { type: 'highpass', f: 1800, f2: 3600, vol: 0.09, attack: 0.07, send: 0.1 });
    this._noise(0.12, { type: 'bandpass', f: 5200, q: 1, vol: 0.05, when: 0.1, send: 0.1 });
  }

  whoosh(vol = 1) {
    if (!this.ctx) return;
    this._noise(0.5, { f: 320, f2: 1300, q: 0.8, vol: 0.12 * vol, attack: 0.2, send: 0.3 });
  }

  pickup() {
    if (!this.ctx) return;
    this._bell(1318.5, { vol: 0.06, dur: 1.2 });
    this._bell(1975.5, { vol: 0.05, dur: 1.6, when: 0.07 });
    this._noise(0.1, { type: 'highpass', f: 5000, vol: 0.04 });
  }

  /** The solve motif: a rising figure in D, a different inversion each time. */
  chime(step = 0) {
    if (!this.ctx) return;
    const D = [293.66, 369.99, 440, 587.33, 659.25, 739.99, 880, 1174.66];
    const figs = [[0, 2, 4, 6], [1, 3, 4, 7], [0, 3, 5, 6], [2, 4, 6, 7], [0, 2, 3, 7], [1, 4, 6, 7]];
    const fig = figs[step % figs.length];
    fig.forEach((n, i) => this._bell(D[n], { vol: 0.09, dur: 2.8, when: i * 0.11 }));
    this._tone(73.42, 2.2, { vol: 0.12, attack: 0.25, send: 0.5 });
  }

  /** Low stir used when something large begins to move. */
  rumble(dur = 1.6, vol = 1) {
    if (!this.ctx) return;
    this._noise(dur, { type: 'lowpass', f: 140, vol: 0.5 * vol, attack: dur * 0.3, send: 0.4 });
    this._tone(46, dur, { vol: 0.2 * vol, attack: dur * 0.3, send: 0.3 });
  }

  /** The finale. */
  swell() {
    if (!this.ctx) return;
    const c = this.ctx, t = c.currentTime;
    const chord = [146.83, 220, 293.66, 369.99, 440, 659.25, 880, 1108.73];
    chord.forEach((f, i) => {
      const o = c.createOscillator();
      o.type = i < 3 ? 'triangle' : 'sine';
      o.frequency.value = f * (1 + (Math.random() - 0.5) * 0.004);
      const g = c.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.linearRampToValueAtTime(0.045 / (1 + i * 0.25), t + 3 + i * 0.25);
      g.gain.setValueAtTime(0.045 / (1 + i * 0.25), t + 9);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 16);
      o.connect(g);
      this._out(g, 0.7);
      o.start(t);
      o.stop(t + 16.5);
    });
    [1174.66, 1479.98, 1760, 2349.32, 1760, 2217.46, 2959.96].forEach((f, i) => this._bell(f, { vol: 0.05, dur: 4, when: 1.2 + i * 0.42 }));
  }
}

export const sound = new Sound();
