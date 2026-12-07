// Pointer input: one finger/mouse drags a mechanism if one is under it, otherwise
// orbits; two fingers or the wheel zoom; a short press without movement is a tap.
// Also provides the two standard drag-to-mechanism mappings (rotary and slider).

import * as THREE from 'three';
import { angDiff } from './util.js';

export class Input {
  /**
   * hooks: pick(x,y) -> {interact, point, object}|null, makeCtx(x,y) -> {ray,camera},
   *        orbit(dx,dy), zoom(f), tap(x,y), hover(x,y), blocked() -> bool
   */
  constructor(el, hooks) {
    this.el = el;
    this.h = hooks;
    this.pointers = new Map();
    this.active = null;
    this.ctx = null;
    this.pinch = 0;
    el.addEventListener('pointerdown', (e) => this.down(e));
    el.addEventListener('pointermove', (e) => this.move(e));
    el.addEventListener('pointerup', (e) => this.up(e));
    el.addEventListener('pointercancel', (e) => this.up(e, true));
    el.addEventListener('wheel', (e) => {
      e.preventDefault();
      if (!this.h.blocked()) this.h.zoom(Math.exp(e.deltaY * 0.0011));
    }, { passive: false });
    el.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  pos(e) {
    const r = this.el.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  down(e) {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    const p = this.pos(e);
    this.pointers.set(e.pointerId, { ...p, sx: p.x, sy: p.y, t: performance.now(), moved: 0 });
    try { this.el.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    this.h.pointerType?.(e.pointerType, p.x, p.y);
    if (this.h.blocked()) return;
    if (this.pointers.size === 1) {
      const hit = this.h.pick(p.x, p.y);
      if (hit && hit.interact && hit.interact.enabled !== false) {
        this.active = hit.interact;
        this.ctx = { ...this.h.makeCtx(p.x, p.y), x: p.x, y: p.y, sx: p.x, sy: p.y, dx: 0, dy: 0, point: hit.point, object: hit.object };
        this.active.grab(this.ctx);
        this.el.style.cursor = 'grabbing';
      }
    } else if (this.pointers.size === 2) {
      this.dropActive();
      const [a, b] = [...this.pointers.values()];
      this.pinch = Math.hypot(a.x - b.x, a.y - b.y);
    }
  }

  move(e) {
    const p = this.pos(e);
    const rec = this.pointers.get(e.pointerId);
    this.h.pointerType?.(e.pointerType, p.x, p.y);
    if (!rec) {
      if (e.pointerType === 'mouse') this.h.hover(p.x, p.y);
      return;
    }
    const dx = p.x - rec.x, dy = p.y - rec.y;
    rec.x = p.x; rec.y = p.y;
    rec.moved += Math.abs(dx) + Math.abs(dy);
    if (this.h.blocked()) return;
    if (this.pointers.size >= 2) {
      const [a, b] = [...this.pointers.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y);
      if (this.pinch > 0 && d > 0) this.h.zoom(this.pinch / d);
      this.pinch = d;
      return;
    }
    if (this.active) {
      Object.assign(this.ctx, this.h.makeCtx(p.x, p.y), { x: p.x, y: p.y, dx, dy });
      this.active.drag(this.ctx);
    } else if (rec.moved > 4) {
      this.h.orbit(dx, dy);
    }
  }

  up(e, cancelled = false) {
    const rec = this.pointers.get(e.pointerId);
    if (!rec) return;
    this.pointers.delete(e.pointerId);
    try { this.el.releasePointerCapture(e.pointerId); } catch (err) { /* ignore */ }
    const wasActive = !!this.active;
    if (this.pointers.size === 0) this.dropActive();
    this.pinch = 0;
    if (cancelled || this.h.blocked()) return;
    const quick = performance.now() - rec.t < 380 && rec.moved < 9;
    if (quick && this.pointers.size === 0) this.h.tap(rec.x, rec.y, wasActive);
  }

  dropActive() {
    if (this.active) {
      this.active.release(this.ctx);
      this.active = null;
      this.ctx = null;
      this.el.style.cursor = '';
    }
  }
}

// ---------------------------------------------------------------- mappings ---
const _plane = new THREE.Plane();
const _v = new THREE.Vector3();
const _a = new THREE.Vector3();
const _b = new THREE.Vector3();

/**
 * Turn `obj` (about `axis`, expressed in its parent's space) by dragging around it.
 * The pointer's angle around the pivot is tracked on the plane of rotation, so the
 * part stays under the finger.
 */
export function rotaryInteract(obj, mech, axis, { sign = 1, onGrab = null, onRelease = null } = {}) {
  let pivot = new THREE.Vector3(), n = new THREE.Vector3(), u = new THREE.Vector3(), w = new THREE.Vector3();
  let prev = 0, total = 0, x0 = 0, valid = false;
  const angle = (ctx) => {
    if (Math.abs(ctx.ray.direction.dot(n)) < 0.1) return null;
    const hit = ctx.ray.intersectPlane(_plane, _v);
    if (!hit) return null;
    _v.sub(pivot);
    return Math.atan2(_v.dot(w), _v.dot(u));
  };
  return {
    enabled: true,
    mech,
    grab(ctx) {
      obj.getWorldPosition(pivot);
      n.copy(axis).transformDirection(obj.parent.matrixWorld);
      // put the plane of rotation through the grabbed point so depth matches the finger
      _plane.setFromNormalAndCoplanarPoint(n, ctx.point || pivot);
      _plane.projectPoint(pivot, pivot);
      u.set(1, 0, 0);
      if (Math.abs(n.x) > 0.9) u.set(0, 1, 0);
      u.addScaledVector(n, -u.dot(n)).normalize();
      w.crossVectors(n, u);
      const a = angle(ctx);
      valid = a != null;
      prev = a || 0;
      total = 0;
      x0 = mech.x;
      mech.grab();
      if (onGrab) onGrab();
    },
    drag(ctx) {
      const a = angle(ctx);
      if (a == null) return;
      if (!valid) { prev = a; valid = true; return; }
      total += angDiff(a, prev);
      prev = a;
      mech.target = x0 + sign * total;
    },
    release() {
      mech.release();
      if (onRelease) onRelease();
    },
  };
}

/**
 * Slide `obj` along `axis` (in its parent's space). Uses the on-screen direction of
 * the axis at the moment of the grab; when the axis points at the camera, pulling
 * down the screen draws the part out.
 */
export function sliderInteract(obj, mech, axis, { onGrab = null, onRelease = null } = {}) {
  const dir = new THREE.Vector2();
  let pxPerM = 600, x0 = 0;
  return {
    enabled: true,
    mech,
    grab(ctx) {
      const p0 = ctx.point ? _a.copy(ctx.point) : obj.getWorldPosition(_a);
      _b.copy(axis).transformDirection(obj.parent.matrixWorld).multiplyScalar(0.05).add(p0);
      const s0 = p0.clone().project(ctx.camera), s1 = _b.clone().project(ctx.camera);
      dir.set((s1.x - s0.x) * 0.5 * ctx.width, -(s1.y - s0.y) * 0.5 * ctx.height);
      pxPerM = dir.length() / 0.05;
      if (pxPerM < 260) {
        dir.set(0, 1);
        pxPerM = 700;
      } else dir.normalize();
      x0 = mech.x;
      mech.grab();
      if (onGrab) onGrab();
    },
    drag(ctx) {
      mech.target = x0 + ((ctx.x - ctx.sx) * dir.x + (ctx.y - ctx.sy) * dir.y) / pxPerM;
    },
    release() {
      mech.release();
      if (onRelease) onRelease();
    },
  };
}
