// Orbit camera with named views. Each view frames a part of the casket; moving
// between them is an eased dolly, and within a view the player may orbit and zoom
// inside that view's limits.

import * as THREE from 'three';
import { angDiff, clamp, ease, lerp } from './util.js';

export class Rig {
  constructor(camera) {
    this.camera = camera;
    this.target = new THREE.Vector3(0, 0.2, 0);
    this.az = 0.6;
    this.pol = 1.1;
    this.dist = 3;
    this.g = { az: 0.6, pol: 1.1, zoom: 1 };
    this.view = null;
    this.azBase = 0;
    this.trans = null;
    this.time = 0;
    this.shake = 0;
  }

  fitDist(radius) {
    const v = (this.camera.fov * Math.PI) / 360;
    const h = Math.atan(Math.tan(v) * this.camera.aspect);
    return radius / Math.sin(Math.min(v, h));
  }

  /** view: { name, target:Vector3, az?, pol, radius, azRange?, polRange:[min,max], zoomRange:[min,max] } */
  setView(view, { instant = false, dur = 1.25, az = null, pol = null } = {}) {
    const wantAz = az ?? view.az;
    const toAz = wantAz == null ? this.g.az : this.g.az + angDiff(wantAz, this.g.az);
    this.view = view;
    this.azBase = view.az == null ? null : this.g.az + angDiff(view.az, this.g.az);
    this.g.az = toAz;
    this.g.pol = pol ?? view.pol;
    this.g.zoom = 1;
    if (instant) {
      this.az = this.g.az;
      this.pol = this.g.pol;
      this.dist = this.fitDist(view.radius);
      this.target.copy(view.target);
      this.trans = null;
    } else {
      this.trans = { t: 0, dur, target: this.target.clone(), az: this.az, pol: this.pol, dist: this.dist };
    }
  }

  get busy() {
    return !!this.trans;
  }

  orbit(dx, dy) {
    if (this.trans || !this.view) return;
    const v = this.view;
    this.g.az -= dx * 0.0052;
    this.g.pol = clamp(this.g.pol - dy * 0.0042, v.polRange[0], v.polRange[1]);
    if (v.azRange != null && this.azBase != null) this.g.az = clamp(this.g.az, this.azBase - v.azRange, this.azBase + v.azRange);
  }

  /** Returns true if the player is trying to pull back past the view's limit. */
  zoomBy(f) {
    if (this.trans || !this.view) return false;
    const [lo, hi] = this.view.zoomRange;
    const z = this.g.zoom * f;
    this.g.zoom = clamp(z, lo, hi);
    return z > hi * 1.04;
  }

  update(dt) {
    if (!this.view) return;
    this.time += dt;
    const v = this.view;
    const goalDist = this.fitDist(v.radius) * this.g.zoom;
    if (this.trans) {
      const tr = this.trans;
      tr.t += dt / tr.dur;
      const k = ease.inOut(Math.min(1, tr.t));
      this.target.lerpVectors(tr.target, v.target, k);
      this.az = lerp(tr.az, this.g.az, k);
      this.pol = lerp(tr.pol, this.g.pol, k);
      this.dist = lerp(tr.dist, goalDist, k);
      if (tr.t >= 1) this.trans = null;
    } else {
      const a = 1 - Math.exp(-dt * 11);
      this.az += (this.g.az - this.az) * a;
      this.pol += (this.g.pol - this.pol) * a;
      this.dist += (goalDist - this.dist) * a;
      this.target.lerp(v.target, a);
    }
    const sp = Math.sin(this.pol), cp = Math.cos(this.pol);
    const c = this.camera;
    // a breath of handheld drift keeps the frame alive
    const bx = Math.sin(this.time * 0.31) * 0.0016 + Math.sin(this.time * 47) * this.shake;
    const by = Math.sin(this.time * 0.23 + 1.7) * 0.0012 + Math.cos(this.time * 53) * this.shake;
    c.position.set(
      this.target.x + this.dist * sp * Math.sin(this.az) + bx,
      Math.max(0.03, this.target.y + this.dist * cp + by),
      this.target.z + this.dist * sp * Math.cos(this.az)
    );
    c.lookAt(this.target);
    this.shake *= Math.exp(-dt * 5);
  }
}
