// Geometry helpers: turned parts, mouldings, gears, fasteners, and a static-mesh baker.

import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { TAU } from './util.js';

export const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

export function rbox(w, h, d, r = 0.0015, seg = 2) {
  return new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.01, h / 2.01, d / 2.01));
}

/** Surface of revolution about +Y from [radius, y] pairs. */
export function lathe(pts, seg = 48) {
  return new THREE.LatheGeometry(orient(pts).map((p) => new THREE.Vector2(Math.max(0, p[0]), p[1])), seg);
}

/**
 * LatheGeometry faces outward only when the profile runs counter-clockwise in the
 * (radius, y) half-plane, i.e. up the outside. Reverse profiles written the other way.
 */
function orient(pts) {
  const area = (poly) => {
    let a = 0;
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length];
      a += p[0] * q[1] - q[0] * p[1];
    }
    return a / 2;
  };
  // Closing the profile along the axis settles it for anything that rises or falls
  // steadily (a pedestal, a knob, a moulding). A ring section standing clear of the axis
  // (bezel, collar, washer) doubles back on itself, and is closed on itself instead.
  const n = pts.length - 1;
  let a = area([...pts, [0, pts[n][1]], [0, pts[0][1]]]);
  let up = false, down = false, len = 0;
  for (let i = 0; i < n; i++) {
    const dy = pts[i + 1][1] - pts[i][1];
    if (dy > 1e-9) up = true;
    if (dy < -1e-9) down = true;
    len += Math.hypot(pts[i + 1][0] - pts[i][0], dy);
  }
  if (up && down && pts[0][0] > 1e-6 && pts[n][0] > 1e-6) {
    const direct = area(pts);
    if (Math.abs(direct) > 0.04 * len * len) a = direct;
  }
  return a < 0 ? [...pts].reverse() : pts;
}

/** Same, with the axis pointing along +Z (for parts mounted on a vertical face). */
export function latheZ(pts, seg = 48) {
  const g = lathe(pts, seg);
  g.rotateX(Math.PI / 2);
  return g;
}

/** A square "lathe": sweeps a moulding profile around a square of half-width p[0]. */
export function squareLathe(pts) {
  let g = new THREE.LatheGeometry(orient(pts).map((p) => new THREE.Vector2(p[0] * Math.SQRT2, p[1])), 4, Math.PI / 4);
  g = g.toNonIndexed();
  g.computeVertexNormals();
  // wood grain runs along the length of a moulding: texture v follows the perimeter
  const uv = g.attributes.uv;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i) * 0.22 + 0.31, uv.getX(i) * 3.6);
  return g;
}

/** A rounded box whose large faces carry planar wood UVs (grain along `grain`: 'x' or 'y'). */
export function woodBox(w, h, d, r = 0.002, grain = 'y', off = 0) {
  const g = rbox(w, h, d, r);
  planarUV(g, 2.3, 2.3, 0.37 + off, 0.21 + off * 0.7, grain === 'x');
  return g;
}

/** Rewrite UVs as a planar projection of x/y (after any centring), so plates take engraved maps. */
export function planarUV(geo, sx, sy = sx, ox = 0.5, oy = 0.5, swap = false) {
  const p = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const u = p.getX(i) * sx + ox, v = p.getY(i) * sy + oy;
    if (swap) uv.setXY(i, v, u);
    else uv.setXY(i, u, v);
  }
  uv.needsUpdate = true;
  return geo;
}

/** Planar UVs from x/z (for parts lying flat). */
export function planarUVxz(geo, s, ox = 0.5, oy = 0.5) {
  const p = geo.attributes.position, uv = geo.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, p.getX(i) * s + ox, -p.getZ(i) * s + oy);
  uv.needsUpdate = true;
  return geo;
}

export function rectShape(w, h, r = 0) {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  if (r <= 0) {
    s.moveTo(x, y); s.lineTo(x + w, y); s.lineTo(x + w, y + h); s.lineTo(x, y + h); s.closePath();
    return s;
  }
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0, false);
  s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2, false);
  s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI, false);
  s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5, false);
  return s;
}

export function rectHole(x0, y0, x1, y1) {
  const p = new THREE.Path();
  p.moveTo(x0, y0); p.lineTo(x0, y1); p.lineTo(x1, y1); p.lineTo(x1, y0); p.closePath();
  return p;
}

export function circleHole(cx, cy, r) {
  const p = new THREE.Path();
  p.absarc(cx, cy, r, 0, TAU, true);
  return p;
}

export function starShape(n, R, r, rot = Math.PI / 2) {
  const s = new THREE.Shape();
  for (let i = 0; i < n * 2; i++) {
    const a = rot + (i * Math.PI) / n, rr = i % 2 ? r : R;
    s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * rr, Math.sin(a) * rr);
  }
  s.closePath();
  return s;
}

/** Extrude a shape along +Z; front face at z = depth. Bevelled for highlight-catching edges. */
export function plate(shape, depth, bevel = 0.0006, curveSegments = 24) {
  const g = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(1e-4, depth - bevel * 2),
    bevelEnabled: bevel > 0,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 2,
    curveSegments,
  });
  if (bevel > 0) g.translate(0, 0, bevel);
  return g;
}

/** A frame (rectangle with a rectangular hole), extruded. */
export function frameGeo(w, h, bar, depth, bevel = 0.0012) {
  const s = rectShape(w, h, 0.002);
  s.holes.push(rectHole(-w / 2 + bar, -h / 2 + bar, w / 2 - bar, h / 2 - bar));
  return plate(s, depth, bevel, 6);
}

// ------------------------------------------------------------------ gears ---
export function gearShape(N, m, { bore = 0.0022, spokes = 0, hub = 0, rim = 0 } = {}) {
  const rp = (m * N) / 2, ra = rp + m, rr = rp - 1.2 * m, p = TAU / N;
  const s = new THREE.Shape();
  const prof = [
    [rr, -0.31], [rp - 0.5 * m, -0.285], [rp, -0.25], [rp + 0.55 * m, -0.18], [ra, -0.115],
    [ra, 0.115], [rp + 0.55 * m, 0.18], [rp, 0.25], [rp - 0.5 * m, 0.285], [rr, 0.31],
  ];
  let first = true;
  for (let i = 0; i < N; i++) {
    for (const [r, f] of prof) {
      const a = i * p + f * p;
      s[first ? 'moveTo' : 'lineTo'](Math.cos(a) * r, Math.sin(a) * r);
      first = false;
    }
  }
  s.closePath();
  if (bore > 0) s.holes.push(circleHole(0, 0, bore));
  if (spokes > 0) {
    const ri = rim || rr - 1.6 * m, rh = hub || Math.max(bore * 2.6, rp * 0.3), w = Math.max(0.0028, rp * 0.16);
    const mi = Math.asin(w / 2 / ri), mh = Math.asin(w / 2 / rh);
    for (let k = 0; k < spokes; k++) {
      const a0 = (k * TAU) / spokes, a1 = ((k + 1) * TAU) / spokes;
      const h = new THREE.Path();
      h.absarc(0, 0, ri, a0 + mi, a1 - mi, false);
      h.absarc(0, 0, rh, a1 - mh, a0 + mh, true);
      h.closePath();
      s.holes.push(h);
    }
  }
  return { shape: s, rp, ra, rr };
}

export function gearGeo(N, m, thickness, opts = {}) {
  const { shape, ra } = gearShape(N, m, opts);
  const g = plate(shape, thickness, 0.00035, 10);
  g.translate(0, 0, -thickness / 2);
  planarUV(g, 0.5 / ra);
  return g;
}

// -------------------------------------------------------------- fasteners ---
export function mesh(geo, mat, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

const cache = new Map();
function cached(key, make) {
  if (!cache.has(key)) cache.set(key, make());
  return cache.get(key);
}

/** A slotted screw head facing +Z. */
export function screw(r, headMat, slotMat, slotAngle = 0) {
  const k = Math.round(r * 1e5);
  const head = cached('sh' + k, () => latheZ([[0, r * 0.5], [r * 0.55, r * 0.46], [r * 0.9, r * 0.3], [r, 0]], 14));
  const slot = cached('ss' + k, () => new THREE.BoxGeometry(r * 1.7, r * 0.24, r * 0.3));
  const g = new THREE.Group();
  g.add(mesh(head, headMat));
  const s = mesh(slot, slotMat, 0, 0, r * 0.4);
  s.rotation.z = slotAngle;
  s.castShadow = false;
  g.add(s);
  return g;
}

/** A domed rivet facing +Z. */
export function rivet(r, mat) {
  const geo = cached('rv' + Math.round(r * 1e5), () => {
    const g = new THREE.SphereGeometry(r, 12, 6, 0, TAU, 0, Math.PI / 2);
    g.rotateX(Math.PI / 2);
    g.scale(1, 1, 0.7);
    return g;
  });
  return mesh(geo, mat);
}

/** A wire scroll ornament in the XY plane (fits in roughly a size x size square). */
export function scrollGeo(size, turns = 1.4, wire = 0.0011) {
  const pts = [];
  const n = 40;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const a = t * TAU * turns;
    const r = size * 0.5 * (1 - t * 0.82);
    pts.push(new THREE.Vector3(Math.cos(a) * r - size * 0.08 * t, Math.sin(a) * r, 0));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  return new THREE.TubeGeometry(curve, 64, wire, 6, false);
}

// ------------------------------------------------------------------ baker ---
function isBoundary(o) {
  const u = o.userData;
  return u.dynamic || u.interact || u.socket || u.tap || u.focus || u.nobake;
}

/**
 * Merge every static mesh under `root` (not crossing dynamic/interactive children)
 * into one mesh per material. Cuts draw calls by an order of magnitude.
 */
export function bake(root) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert();
  const buckets = new Map();
  const doomed = [];
  const m4 = new THREE.Matrix4();
  (function walk(o) {
    for (const c of o.children) {
      if (isBoundary(c)) continue;
      if (c.isMesh && !c.isInstancedMesh && !Array.isArray(c.material)) {
        const key = c.material.uuid + (c.castShadow ? 'c' : '') + (c.receiveShadow ? 'r' : '');
        if (!buckets.has(key)) buckets.set(key, { mat: c.material, cast: c.castShadow, recv: c.receiveShadow, geos: [] });
        let g = c.geometry.index ? c.geometry.toNonIndexed() : c.geometry.clone();
        for (const name of Object.keys(g.attributes)) {
          if (name !== 'position' && name !== 'normal' && name !== 'uv') g.deleteAttribute(name);
        }
        if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
        if (!g.attributes.normal) g.computeVertexNormals();
        m4.multiplyMatrices(inv, c.matrixWorld);
        g.applyMatrix4(m4);
        if (m4.determinant() < 0) flipWinding(g);
        buckets.get(key).geos.push(g);
        doomed.push(c);
      }
      walk(c);
    }
  })(root);
  for (const c of doomed) c.parent.remove(c);
  for (const b of buckets.values()) {
    const merged = mergeGeometries(b.geos, false);
    for (const g of b.geos) g.dispose();
    const m = new THREE.Mesh(merged, b.mat);
    m.castShadow = b.cast;
    m.receiveShadow = b.recv;
    m.userData.baked = true;
    root.add(m);
  }
  return root;
}

function flipWinding(g) {
  for (const name of Object.keys(g.attributes)) {
    const a = g.attributes[name], n = a.itemSize, arr = a.array;
    for (let i = 0; i < a.count; i += 3) {
      for (let k = 0; k < n; k++) {
        const t = arr[(i + 1) * n + k];
        arr[(i + 1) * n + k] = arr[(i + 2) * n + k];
        arr[(i + 2) * n + k] = t;
      }
    }
  }
}
