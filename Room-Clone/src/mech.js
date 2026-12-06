// One-degree-of-freedom mechanism physics.
//
// Every dial, drawer, door, crank and lever in the casket is a Mech: a mass on a
// single axis driven by a "hand spring" while grabbed, and by its own forces
// (detents, return springs, gravity, friction, end stops) at all times. That is
// what gives parts weight: they lag the finger slightly, coast when flicked,
// notch into detents and bounce off their stops.

import { clamp } from './util.js';

const all = new Set();

export class Mech {
  constructor(o = {}) {
    this.x = o.x ?? 0;
    this.v = 0;
    this.min = o.min ?? -Infinity;
    this.max = o.max ?? Infinity;
    this.mass = o.mass ?? 1;
    this.damping = o.damping ?? 4; // viscous, per unit mass
    this.friction = o.friction ?? 0; // Coulomb, force units
    this.restitution = o.restitution ?? 0.25;
    this.detent = o.detent ?? null; // { pitch, strength, offset }
    this.spring = o.spring ?? null; // { k, rest }
    this.force = o.force ?? null; // (mech) => extra force
    this.ratchet = o.ratchet ?? 0; // pitch of a one-way pawl (x may only grow)
    this.handK = o.handK ?? 5200; // hand spring stiffness (per unit mass)
    this.handC = o.handC ?? 140;
    this.onDetent = o.onDetent ?? null; // (index, speed)
    this.onLimit = o.onLimit ?? null; // (speed, which) on a real impact with a stop
    this.onReach = o.onReach ?? null; // (which) once, on arriving at a stop however gently
    this.bounceMin = o.bounceMin ?? 0.05; // impacts slower than this are dead stops
    this._at = '';
    this.onChange = o.onChange ?? null; // (x, v)
    this.onSettle = o.onSettle ?? null; // (x) once it comes to rest, not grabbed
    this.locked = o.locked ?? false;
    this.grabbed = false;
    this.target = this.x;
    this._idx = this.detentIndex();
    this._moving = false;
    all.add(this);
    if (this.onChange) this.onChange(this.x, 0);
  }

  detentIndex() {
    if (!this.detent) return 0;
    return Math.round((this.x - (this.detent.offset || 0)) / this.detent.pitch);
  }

  grab() {
    this.grabbed = true;
    this.target = this.x;
  }

  release() {
    this.grabbed = false;
  }

  kick(v) {
    this.v += v;
  }

  set(x) {
    this.x = x;
    this.v = 0;
    this.target = x;
    this._idx = this.detentIndex();
    if (this.onChange) this.onChange(this.x, 0);
  }

  step(dt) {
    if (this.locked) {
      if (this.v !== 0) this.v = 0;
      return;
    }
    const m = this.mass;
    let F = 0;
    if (this.grabbed) {
      // the hand may lean on a stop, but only gently: no chatter against the limits
      const pad = (0.3 * this.bounceMin * 240) / this.handK;
      const tgt = clamp(this.target, this.min - pad, this.max + pad);
      F += m * (this.handK * (tgt - this.x) - this.handC * this.v);
    }
    if (this.detent) {
      const d = this.detent;
      F -= d.strength * Math.sin(((this.x - (d.offset || 0)) / d.pitch) * Math.PI * 2);
    }
    if (this.spring) F -= this.spring.k * (this.x - this.spring.rest);
    if (this.force) F += this.force(this);
    F -= this.damping * m * this.v;

    // Coulomb friction with sticking.
    if (this.friction > 0) {
      if (Math.abs(this.v) < 1e-3 && Math.abs(F) <= this.friction) {
        F = 0;
        this.v = 0;
      } else {
        const s = Math.abs(this.v) > 1e-3 ? Math.sign(this.v) : Math.sign(F);
        F -= this.friction * s;
      }
    }

    const px = this.x;
    this.v += (F / m) * dt;
    this.x += this.v * dt;

    let lo = this.min;
    if (this.ratchet > 0) {
      lo = Math.max(lo, Math.floor(px / this.ratchet + 1e-6) * this.ratchet);
    }
    let at = '';
    if (this.x < lo) {
      const sp = -this.v;
      this.x = lo;
      const hard = sp > this.bounceMin && this.ratchet === 0;
      this.v = hard ? sp * this.restitution : 0;
      if (hard && this.onLimit) this.onLimit(sp, 'min');
      if (this.ratchet === 0) at = 'min';
    } else if (this.x > this.max) {
      const sp = this.v;
      this.x = this.max;
      const hard = sp > this.bounceMin;
      this.v = hard ? -sp * this.restitution : 0;
      if (hard && this.onLimit) this.onLimit(sp, 'max');
      at = 'max';
    }
    if (at !== this._at) {
      this._at = at;
      if (at && this.onReach) this.onReach(at);
    }

    if (this.detent) {
      const idx = this.detentIndex();
      if (idx !== this._idx) {
        this._idx = idx;
        if (this.onDetent) this.onDetent(idx, Math.abs(this.v));
      }
    }

    const moving = Math.abs(this.x - px) > 1e-7;
    if (moving && this.onChange) this.onChange(this.x, this.v);
    if (moving) this._still = 0;
    else this._still = (this._still || 0) + dt;
    if (this._moving && !this.grabbed && this._still > 0.12) {
      this._moving = false;
      if (this.onSettle) this.onSettle(this.x);
    } else if (moving) this._moving = true;
  }

  /** True when at rest and not held. */
  get resting() {
    return !this.grabbed && Math.abs(this.v) < 0.02;
  }

  dispose() {
    all.delete(this);
  }
}

const STEP = 1 / 240;
let acc = 0;

export function stepMechs(dt, extra) {
  acc += clamp(dt, 0, 0.05);
  while (acc >= STEP) {
    for (const m of all) m.step(STEP);
    if (extra) extra(STEP);
    acc -= STEP;
  }
}
