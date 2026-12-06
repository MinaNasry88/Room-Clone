// The eight mechanisms of the casket, in the order the player meets them.
// Each builder mounts geometry on the carcass, wires Mech physics to it, and
// reports progress to the game (G).

import * as THREE from 'three';
import { DIM, drawNameplate } from './casket.js';
import { M, engraved, hiddenMaterial } from './materials.js';
import * as T from './textures.js';
import { Mech } from './mech.js';
import { rotaryInteract, sliderInteract } from './input.js';
import { sound } from './audio.js';
import { V3, bake, woodBox, frameGeo, gearGeo, lathe, latheZ, mesh, planarUV, planarUVxz, plate, rbox, rectShape, rivet, screw, scrollGeo, starShape } from './geo.js';
import { buildCrank, buildGear, buildLens, buildMedallion } from './items.js';
import { TAU, clamp, deg, ease, lerp, rng, smooth, tween, wait } from './util.js';

const Z = V3(0, 0, 1);
const Y = V3(0, 1, 0);
const mod = (n, m) => ((n % m) + m) % m;

function backside(mat) {
  const m = mat.clone();
  m.side = THREE.BackSide;
  return m;
}

function pickMesh(geo) {
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ visible: false }));
  m.userData.nobake = true;
  return m;
}

// ============================================================== drawers ===
function makeDrawer(G, face, faceName) {
  const { W } = DIM;
  const yc = 0.102;
  const cav = new THREE.Mesh(new THREE.BoxGeometry(0.224, 0.046, 0.128), backside(M.ink));
  cav.position.set(0, yc, W - 0.066);
  face.add(cav);

  const d = new THREE.Group();
  d.position.set(0, yc, W);
  face.add(d);
  d.add(mesh(woodBox(0.2205, 0.0445, 0.012, 0.002, 'x', 0.3), M.walnut, 0, 0, -0.0045));
  d.add(mesh(frameGeo(0.196, 0.03, 0.0016, 0.0009, 0.0003), M.brassBright, 0, 0, 0.0014));
  d.add(mesh(new THREE.BoxGeometry(0.204, 0.004, 0.112), M.pale, 0, -0.0195, -0.066));
  for (const sx of [-1, 1]) d.add(mesh(new THREE.BoxGeometry(0.004, 0.034, 0.112), M.pale, sx * 0.102, -0.0045, -0.066));
  d.add(mesh(new THREE.BoxGeometry(0.208, 0.034, 0.004), M.pale, 0, -0.0045, -0.122));
  d.add(mesh(new THREE.BoxGeometry(0.198, 0.0012, 0.108), M.velvet, 0, -0.0172, -0.066));
  for (const sx of [-1, 1]) {
    d.add(mesh(latheZ([[0, 0], [0.0056, 0], [0.0044, 0.0016], [0.0044, 0.0042], [0.003, 0.0062], [0, 0.0066]], 16), M.brassBright, sx * 0.028, 0, 0.0015));
  }
  const bail = new THREE.Group();
  bail.userData.dynamic = true;
  bail.position.set(0, 0, 0.0062);
  const bg = new THREE.TorusGeometry(0.028, 0.0017, 8, 28, Math.PI);
  bg.rotateZ(Math.PI);
  bail.add(mesh(bg, M.brass));
  d.add(bail);

  let looked = false;
  const mech = new Mech({
    x: 0, min: 0, max: 0.104, damping: 7, friction: 0.5, restitution: 0.22, locked: true,
    onChange: (x) => {
      d.position.z = W + x;
      if (x > 0.05 && !looked) { looked = true; G.lookInto(faceName); }
    },
    onLimit: (sp) => sound.thunk(clamp(sp * 2.5, 0.15, 1)),
  });
  d.userData.interact = sliderInteract(d, mech, Z);
  d.userData.interact.enabled = false;
  G.sliders.push(mech);

  // the bail is a real pendulum, driven by the drawer's acceleration
  let s = 0, sv = 0, pv = 0;
  G.onStep((dt) => {
    const a = (mech.v - pv) / dt;
    pv = mech.v;
    sv += (-350 * Math.sin(s) - (a / 0.028) * Math.cos(s) - 3.2 * sv) * dt;
    s += sv * dt;
    if (s < 0) {
      if (sv < -0.6) sound.tick(clamp(-sv * 0.25, 0.1, 0.8));
      s = 0;
      sv = -sv * 0.3;
    } else if (s > 2.2) { s = 2.2; sv = 0; }
    bail.rotation.x = -s;
  });

  return {
    group: d, mech,
    unlock() {
      mech.locked = false;
      d.userData.interact.enabled = true;
      mech.kick(0.24);
    },
  };
}

// ======================================================= 1. maker's face ===
function drawDayRing(x, w) {
  const c = w / 2;
  const circle = (r, lw) => { x.lineWidth = lw; x.beginPath(); x.arc(c, c, r, 0, TAU); x.stroke(); };
  circle(503, 5); circle(492, 2); circle(386, 4); circle(377, 2);
  x.lineWidth = 2.5;
  for (let i = 0; i < 8; i++) {
    const a = ((i + 0.5) / 8) * TAU;
    x.beginPath();
    x.moveTo(c + Math.cos(a) * 390, c + Math.sin(a) * 390);
    x.lineTo(c + Math.cos(a) * 488, c + Math.sin(a) * 488);
    x.stroke();
  }
  const st = ['noon', null, 'dusk', null, 'midnight', null, 'dawn', null];
  st.forEach((name, k) => {
    const a = -Math.PI / 2 + (k * Math.PI) / 4;
    const px = c + Math.cos(a) * 440, py = c + Math.sin(a) * 440;
    if (name) T.glyph(x, name, px, py, 43);
    else T.glyph(x, 'star', px, py, 15, Math.PI / 4);
  });
}

function buildFront(G) {
  const face = G.casket.faces.front;
  const { W } = DIM;
  const yc = 0.232;
  face.add(mesh(frameGeo(0.33, 0.186, 0.011, 0.005), M.ebony, 0, yc, W));
  face.add(mesh(frameGeo(0.3, 0.156, 0.0016, 0.0007, 0.0002), M.brassBright, 0, yc, W));
  // filigree in the four corners of the panel
  const sg = scrollGeo(0.034, 1.5, 0.001);
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const s = mesh(sg, M.brassBright, sx * 0.118, yc + sy * 0.048, W + 0.001);
    s.scale.set(sx, sy, 1);
    face.add(s);
    const s2 = mesh(sg, M.brass, sx * 0.1, yc + sy * 0.064, W + 0.001);
    s2.scale.set(-sx * 0.55, sy * 0.55, 0.8);
    face.add(s2);
    const rv = rivet(0.0022, M.brassBright);
    rv.position.set(sx * 0.136, yc + sy * 0.066, W);
    face.add(rv);
  }

  const ringGeo = latheZ([[0.055, 0], [0.055, 0.0045], [0.0575, 0.006], [0.0735, 0.006], [0.076, 0.0045], [0.076, 0]], 96);
  planarUV(ringGeo, 0.5 / 0.076);
  face.add(mesh(ringGeo, engraved(1024, 1024, drawDayRing, { base: 'silver' }), 0, yc, W));

  const dial = new THREE.Group();
  dial.position.set(0, yc, W + 0.0005);
  face.add(dial);
  const discGeo = latheZ([[0, 0.0045], [0.045, 0.0045], [0.0515, 0.0036], [0.0535, 0.002], [0.0535, 0]], 96);
  planarUV(discGeo, 0.5 / 0.0535);
  const discMat = engraved(512, 512, (x, w) => {
    const c = w / 2;
    x.lineWidth = 2;
    for (const r of [0.47, 0.455, 0.2]) { x.beginPath(); x.arc(c, c, w * r, 0, TAU); x.stroke(); }
    for (let i = 0; i < 64; i++) {
      const a = (i / 64) * TAU;
      x.beginPath();
      x.moveTo(c + Math.cos(a) * w * 0.455, c + Math.sin(a) * w * 0.455);
      x.lineTo(c + Math.cos(a) * w * (i % 8 ? 0.44 : 0.42), c + Math.sin(a) * w * (i % 8 ? 0.44 : 0.42));
      x.stroke();
    }
  }, { base: 'circ' });
  dial.add(mesh(discGeo, discMat));
  dial.add(mesh(plate(starShape(8, 0.046, 0.019), 0.0028, 0.0007), M.brassBright, 0, 0, 0.0045));
  dial.add(mesh(plate(starShape(8, 0.03, 0.0125, Math.PI / 2 + Math.PI / 8), 0.0042, 0.0007), M.brass, 0, 0, 0.0045));
  dial.add(mesh(latheZ([[0, 0.0045], [0.0115, 0.0045], [0.0115, 0.008], [0.0098, 0.0095], [0.0098, 0.015], [0.0075, 0.017], [0, 0.017]], 40), M.knurl));
  const jewel = mesh(new THREE.SphereGeometry(0.0042, 20, 12), M.garnet, 0, 0.0385, 0.0078);
  jewel.scale.z = 0.62;
  dial.add(jewel);
  dial.add(mesh(new THREE.TorusGeometry(0.0046, 0.001, 8, 24), M.brassBright, 0, 0.0385, 0.0076));

  const mech = new Mech({
    x: (5 * Math.PI) / 4, damping: 13, friction: 0.4,
    detent: { pitch: Math.PI / 4, strength: 150 },
    onChange: (x) => { dial.rotation.z = -x; },
    onDetent: (i, sp) => sound.click(clamp(0.45 + sp * 0.15, 0.4, 1), 0.82),
    onSettle: (x) => {
      if (!G.flags.dusk && mod(Math.round(x / (Math.PI / 4)), 8) === 2) solve();
    },
  });
  dial.userData.interact = rotaryInteract(dial, mech, Z, { sign: -1 });
  bake(dial);

  const drawer = makeDrawer(G, face, 'front');
  const med = buildMedallion('closed').group;
  med.rotation.set(-Math.PI / 2, 0, 0.5);
  med.position.set(0.012, -0.0114, -0.062);
  med.userData.tap = () => {
    if (drawer.mech.x < 0.045) return G.caption('The drawer is barely open.');
    G.take('medallion', med);
  };
  bake(med);
  drawer.group.add(med);
  bake(drawer.group);

  async function solve() {
    G.flags.dusk = true;
    mech.locked = true;
    dial.userData.interact.enabled = false;
    sound.clunk(0.9);
    G.rig.shake = 0.0012;
    await wait(0.35);
    drawer.unlock();
    sound.latch();
    G.solved('Somewhere beneath the star, a catch lets go.');
  }
  G.debug.dusk = () => { mech.set((2 * Math.PI) / 4); solve(); };
  G.debug.frontDrawer = drawer;
}

// ========================================================= 2. lock face ===
function buildRight(G) {
  const face = G.casket.faces.right;
  const { W } = DIM;
  const yc = 0.23;
  face.add(mesh(frameGeo(0.228, 0.188, 0.014, 0.006), M.ebony, 0, yc, W));
  for (const sx of [-1, 1]) {
    const sp = plate(starShape(8, 0.017, 0.007), 0.002, 0.0005);
    face.add(mesh(sp, M.brassBright, sx * 0.143, yc, W));
    face.add(mesh(scrollGeo(0.03, 1.4, 0.001), M.brass, sx * 0.143, yc + 0.052, W + 0.001));
    const s2 = mesh(scrollGeo(0.03, 1.4, 0.001), M.brass, sx * 0.143, yc - 0.052, W + 0.001);
    s2.scale.y = -1;
    face.add(s2);
  }
  const niche = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.16, 0.056), backside(M.velvet));
  niche.position.set(0, yc, W - 0.032);
  niche.receiveShadow = true;
  face.add(niche);

  // --- the door, hinged on its left edge
  const door = new THREE.Group();
  door.userData.dynamic = true;
  door.position.set(-0.1, yc, W - 0.001);
  face.add(door);
  door.add(mesh(woodBox(0.1975, 0.1575, 0.011, 0.002, 'y', 0.5), M.walnut, 0.1, 0, -0.0045));
  door.add(mesh(frameGeo(0.168, 0.128, 0.008, 0.0032), M.ebony, 0.1, 0, 0.001));
  door.add(mesh(frameGeo(0.146, 0.106, 0.0014, 0.0006, 0.0002), M.brassBright, 0.1, 0, 0.001));
  for (const sy of [-1, 1]) {
    door.add(mesh(new THREE.CylinderGeometry(0.0038, 0.0038, 0.03, 14), M.brass, 0.001, sy * 0.052, 0.0034));
    door.add(mesh(rbox(0.022, 0.024, 0.0014, 0.0005), M.brass, 0.013, sy * 0.052, 0.0017));
    for (const k of [-1, 1]) {
      const s = screw(0.0018, M.brassBright, M.ink, k);
      s.position.set(0.016, sy * 0.052 + k * 0.007, 0.0024);
      door.add(s);
    }
  }
  // escutcheon with keyhole
  const es = new THREE.Shape();
  es.absellipse(0, 0, 0.02, 0.031, 0, TAU, false, 0);
  const kh = new THREE.Path();
  kh.absarc(0, 0.0045, 0.0036, -0.5, Math.PI + 0.5, false);
  kh.lineTo(-0.0019, -0.009); kh.lineTo(0.0019, -0.009);
  kh.closePath();
  es.holes.push(kh);
  const eg = plate(es, 0.0022, 0.0005, 32);
  planarUV(eg, 0.5 / 0.02, 0.5 / 0.031);
  const escMat = engraved(256, 396, (x, w, h) => {
    x.lineWidth = 3;
    x.beginPath(); x.ellipse(w / 2, h / 2, w * 0.46, h * 0.47, 0, 0, TAU); x.stroke();
    x.lineWidth = 1.5;
    x.beginPath(); x.ellipse(w / 2, h / 2, w * 0.41, h * 0.435, 0, 0, TAU); x.stroke();
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * TAU + 0.31;
      T.glyph(x, 'star', w / 2 + Math.cos(a) * w * 0.31, h / 2 + Math.sin(a) * h * 0.35, 9);
    }
  });
  door.add(mesh(eg, escMat, 0.1, 0, 0.0012));
  door.add(mesh(new THREE.PlaneGeometry(0.012, 0.02), M.ink, 0.1, -0.001, 0.0013));

  const cover = new THREE.Group();
  cover.userData.dynamic = true;
  cover.position.set(0.1, 0.0215, 0.0036);
  const r1 = 0.0048, r2 = 0.0106, dd = 0.0225, beta = Math.asin((r2 - r1) / dd);
  const cs = new THREE.Shape();
  cs.absarc(0, 0, r1, beta, Math.PI - beta, false);
  cs.absarc(0, -dd, r2, Math.PI - beta, TAU + beta, false);
  cs.closePath();
  cover.add(mesh(plate(cs, 0.0015, 0.0004, 24), M.brassBright));
  const cp = rivet(0.0024, M.brass); cp.position.z = 0.0015; cover.add(cp);
  cover.add(mesh(latheZ([[0, 0], [0.0026, 0], [0.002, 0.0012], [0.0024, 0.0024], [0, 0.003]], 14), M.brass, 0, -0.0275, 0.0015));
  door.add(cover);
  const coverMech = new Mech({
    x: 0, min: -2.05, max: 2.05, damping: 1.7, friction: 1.4, restitution: 0.12, bounceMin: 0.4,
    force: (m) => -60 * Math.sin(m.x) + (Math.abs(m.x) > 1.75 ? Math.sign(m.x) * 110 : 0),
    onChange: (x) => { cover.rotation.z = x; },
    onLimit: (sp) => sound.tick(clamp(sp * 0.2, 0.2, 1)),
  });
  cover.userData.interact = rotaryInteract(cover, coverMech, Z);
  bake(cover);

  const doorMech = new Mech({
    x: 0, min: 0, max: 1.95, locked: true, spring: { k: 13, rest: 1.82 }, damping: 3, restitution: 0.3, bounceMin: 0.3,
    onChange: (x) => { door.rotation.y = -x; },
    onLimit: (sp) => sound.thunk(clamp(sp * 0.4, 0.1, 0.7)),
  });

  const socket = pickMesh(new THREE.CircleGeometry(0.014, 16));
  socket.position.set(0.1, -0.001, 0.0037);
  socket.userData.socket = {
    hint: 'A keyhole.',
    accepts: (id) => {
      if (id !== 'key') return id === 'medallion' ? 'The medallion will not go in as it is.' : false;
      return Math.abs(coverMech.x) > 1.5 ? true : 'A brass tear hangs over the keyhole.';
    },
    use: (id, from) => insertKey(from),
  };
  door.add(socket);

  // --- what the cupboard holds
  const floorY = yc - 0.08;
  face.add(mesh(lathe([[0, 0], [0.014, 0], [0.015, 0.002], [0.009, 0.005], [0.006, 0.009], [0.006, 0.013], [0, 0.013]], 24), M.brass, -0.042, floorY, W - 0.034));
  const lens = buildLens().group;
  lens.position.set(-0.042, floorY + 0.0675 + 0.007, W - 0.034);
  lens.rotation.y = 0.25;
  lens.userData.tap = () => G.take('lens', lens);
  face.add(lens);
  face.add(mesh(new THREE.CylinderGeometry(0.002, 0.002, 0.014, 10).rotateX(Math.PI / 2), M.brassBright, 0.048, yc + 0.012, W - 0.053));
  const g12 = buildGear(12).group;
  g12.position.set(0.048, yc + 0.012, W - 0.0505);
  g12.rotation.z = 0.2;
  g12.userData.tap = () => G.take('gear12', g12);
  bake(g12);
  face.add(g12);

  let keyTurn = null;
  async function insertKey(from) {
    G.consume('key');
    keyTurn = new THREE.Group();
    keyTurn.userData.dynamic = true;
    keyTurn.position.set(0.1, -0.0023, 0);
    keyTurn.rotation.z = -Math.PI / 2;
    const key = buildMedallion('key').group;
    key.rotation.x = Math.PI / 2;
    keyTurn.add(key);
    bake(key);
    // the bow stands edge-on to the door: give the fingers something generous to hold
    keyTurn.add(pickMesh(new THREE.SphereGeometry(0.024, 12, 8)));
    door.add(keyTurn);
    const zIn = 0.0034 - 0.011 + 0.0492;
    const start = door.worldToLocal(from.clone());
    await tween(0.55, (k) => {
      keyTurn.position.set(lerp(start.x, 0.1, k), lerp(start.y, -0.0023, k), lerp(start.z, zIn + 0.03, k));
    }, ease.out);
    await tween(0.35, (k) => { keyTurn.position.z = zIn + 0.03 * (1 - k); }, ease.inOut);
    sound.latch(0.8);
    const km = new Mech({
      x: 0, min: 0, max: Math.PI / 2, damping: 10, friction: 3.5, restitution: 0, bounceMin: 0.4,
      onChange: (x) => { keyTurn.rotation.z = -Math.PI / 2 - x; },
      onReach: (which) => { if (which === 'max') unlock(km); },
      onDetent: () => sound.tick(0.6),
      detent: { pitch: Math.PI / 8, strength: 6 },
    });
    keyTurn.userData.interact = rotaryInteract(keyTurn, km, Z, { sign: -1 });
    G.flags.keyIn = true;
    G.caption('It fits. Turn it.');
  }

  async function unlock(km) {
    if (G.flags.door) return;
    G.flags.door = true;
    km.locked = true;
    keyTurn.userData.interact.enabled = false;
    cover.userData.interact.enabled = false;
    sound.clunk(1);
    G.rig.shake = 0.0015;
    await wait(0.45);
    doorMech.locked = false;
    sound.whoosh(0.5);
    G.solved('The bolt draws back, and the door lets go of its frame.');
  }

  bake(lens);
  bake(door);
  G.debug.cover = coverMech;
  G.debug.keyIn = async () => {
    if (!G.flags.keyIn) { coverMech.set(2.0); G.addItem('key'); await insertKey(V3(0.5, 0.3, 0)); }
  };
  G.debug.keyMech = () => keyTurn.userData.interact.mech;
  G.debug.door = async () => {
    await G.debug.keyIn();
    keyTurn.userData.interact.mech.set(Math.PI / 2 - 0.01);
    keyTurn.userData.interact.mech.kick(2);
  };
}

// ========================================================= 3. dial face ===
const DIAL_CODE = [3, 1, 4]; // comet, moon, saturn

function buildLeft(G) {
  const face = G.casket.faces.left;
  const { W } = DIM;
  const yc = 0.234;
  face.add(mesh(frameGeo(0.33, 0.186, 0.011, 0.005), M.ebony, 0, yc - 0.002, W));

  const pg = plate(rectShape(0.3, 0.106, 0.008), 0.0026, 0.0006, 8);
  planarUV(pg, 1 / 0.3, 1 / 0.106);
  const S = 1024 / 0.3;
  const plateMat = engraved(1024, 362, (x, w, h) => {
    x.lineWidth = 4; x.strokeRect(10, 10, w - 20, h - 20);
    x.lineWidth = 1.5; x.strokeRect(19, 19, w - 38, h - 38);
    [-0.095, 0, 0.095].forEach((dx, i) => {
      const cx = w / 2 + dx * S, cy = h / 2 + 0.004 * S;
      x.lineWidth = 2;
      x.beginPath(); x.arc(cx, cy, 0.0405 * S, 0, TAU); x.stroke();
      for (let k = 0; k < 40; k++) {
        const a = (k / 40) * TAU;
        x.beginPath();
        x.moveTo(cx + Math.cos(a) * 0.0405 * S, cy + Math.sin(a) * 0.0405 * S);
        x.lineTo(cx + Math.cos(a) * (k % 5 ? 0.043 : 0.045) * S, cy + Math.sin(a) * (k % 5 ? 0.043 : 0.045) * S);
        x.stroke();
      }
      x.font = `600 30px ${T.FONT_ENGRAVE}`;
      const lab = ['I', 'II', 'III'][i];
      x.fillText(lab, cx - 0.046 * S - x.measureText(lab).width / 2, 58);
    });
    T.glyph(x, 'star', 40, h - 40, 10);
    T.glyph(x, 'star', w - 40, h - 40, 10);
  });
  face.add(mesh(pg, plateMat, 0, yc, W));
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const s = screw(0.002, M.blued, M.ink, sx + sy);
    s.position.set(sx * 0.141, yc + sy * 0.044, W + 0.0026);
    face.add(s);
  }

  const dialMat = engraved(512, 512, (x, w) => {
    const c = w / 2;
    x.lineWidth = 2.5;
    for (const r of [245, 232, 116]) { x.beginPath(); x.arc(c, c, r, 0, TAU); x.stroke(); }
    for (let k = 0; k < 8; k++) {
      const a = -Math.PI / 2 + (k * Math.PI) / 4;
      T.glyph(x, T.GLYPHS[k], c + Math.cos(a) * 175, c + Math.sin(a) * 175, 33, (k * Math.PI) / 4);
      const b = a + Math.PI / 8;
      x.lineWidth = 2;
      x.beginPath();
      x.moveTo(c + Math.cos(b) * 120, c + Math.sin(b) * 120);
      x.lineTo(c + Math.cos(b) * 229, c + Math.sin(b) * 229);
      x.stroke();
    }
  }, { base: 'silver' });

  const discGeo = latheZ([[0, 0.006], [0.024, 0.006], [0.0315, 0.0052], [0.0345, 0.0035], [0.0345, 0]], 72);
  planarUV(discGeo, 0.5 / 0.0345);
  const rimGeo = new THREE.CylinderGeometry(0.0358, 0.0358, 0.0036, 64, 1, true).rotateX(Math.PI / 2);
  const knobGeo = latheZ([[0, 0.006], [0.0075, 0.006], [0.0075, 0.0068], [0.0062, 0.008], [0.0062, 0.0115], [0.0045, 0.013], [0, 0.013]], 24);
  const tri = new THREE.Shape();
  tri.moveTo(-0.0045, 0.008); tri.lineTo(0.0045, 0.008); tri.lineTo(0, 0); tri.closePath();
  const triGeo = plate(tri, 0.0022, 0.0004, 2);

  const start = [6, 2, 7];
  const mechs = [];
  [-0.095, 0, 0.095].forEach((dx, i) => {
    const dial = new THREE.Group();
    dial.position.set(dx, yc - 0.004, W + 0.0026);
    face.add(dial);
    dial.add(mesh(discGeo, dialMat));
    dial.add(mesh(rimGeo, M.knurl, 0, 0, 0.0018));
    dial.add(mesh(knobGeo, M.brassBright));
    face.add(mesh(triGeo, M.brassBright, dx, yc - 0.004 + 0.0375, W + 0.0026));
    const mech = new Mech({
      x: (start[i] * Math.PI) / 4, damping: 12, friction: 0.4,
      detent: { pitch: Math.PI / 4, strength: 150 },
      onChange: (x) => { dial.rotation.z = x; },
      onDetent: (k, sp) => sound.click(clamp(0.4 + sp * 0.15, 0.35, 1), 1 + i * 0.12),
      onSettle: () => check(),
    });
    dial.userData.interact = rotaryInteract(dial, mech, Z);
    bake(dial);
    mechs.push(mech);
  });

  const drawer = makeDrawer(G, face, 'left');
  const crank = buildCrank().group;
  crank.rotation.set(-Math.PI / 2, 0, 1.9);
  crank.position.set(-0.05, -0.0166, -0.085);
  crank.userData.tap = () => {
    if (drawer.mech.x < 0.06) return G.caption('The drawer is barely open.');
    G.take('crank', crank);
  };
  bake(crank);
  drawer.group.add(crank);
  const g24 = buildGear(24).group;
  g24.rotation.set(-Math.PI / 2, 0, 0.3);
  g24.position.set(0.04, -0.0136, -0.062);
  g24.userData.tap = () => {
    if (drawer.mech.x < 0.06) return G.caption('The drawer is barely open.');
    G.take('gear24', g24);
  };
  bake(g24);
  drawer.group.add(g24);
  bake(drawer.group);

  function check() {
    if (G.flags.dials) return;
    for (let i = 0; i < 3; i++) {
      if (!mechs[i].resting || mod(Math.round(mechs[i].x / (Math.PI / 4)), 8) !== DIAL_CODE[i]) return;
    }
    solve();
  }
  async function solve() {
    G.flags.dials = true;
    for (const m of mechs) m.locked = true;
    for (let i = 0; i < 3; i++) {
      await wait(0.22);
      sound.click(1, 0.6 + i * 0.08);
    }
    await wait(0.25);
    sound.clunk(0.9);
    G.rig.shake = 0.0012;
    drawer.unlock();
    G.solved('Three pins fall, one after another.');
  }
  G.debug.dials = () => { mechs.forEach((m, i) => m.set((DIAL_CODE[i] * Math.PI) / 4)); solve(); };
  G.debug.dialMechs = mechs;
  G.debug.leftDrawer = drawer;
}

// ============================================================ 4. the lid ===
const MAZE = {
  R: 0.1, // inner face of the outer wall
  ball: 0.006,
  wall: 0.0015, // half thickness
  rings: [
    { r: 0.079, gap: deg(200) },
    { r: 0.058, gap: deg(40) },
    { r: 0.037, gap: deg(250) },
  ],
  spokes: [
    { a: deg(110), r0: 0.079, r1: 0.1 },
    { a: deg(290), r0: 0.058, r1: 0.079 },
    { a: deg(150), r0: 0.037, r1: 0.058 },
  ],
  hole: 0.0115,
  start: [0.0895, deg(20)],
};

function buildTop(G) {
  const lid = G.casket.lid;
  const floorY = 0.0125;

  // fixed parts: bezel, glass, nameplate
  lid.add(mesh(lathe([[0.1035, 0.031], [0.1035, 0.0372], [0.107, 0.0395], [0.12, 0.0395], [0.1245, 0.0372], [0.1245, 0.036]], 96), M.brass));
  lid.add(mesh(new THREE.TorusGeometry(0.1255, 0.0013, 8, 96).rotateX(Math.PI / 2), M.knurl, 0, 0.0368, 0));
  const np = plate(rectShape(0.12, 0.019, 0.002), 0.0014, 0.0004, 6);
  planarUV(np, 1 / 0.12, 1 / 0.019);
  np.rotateX(-Math.PI / 2);
  lid.add(mesh(np, engraved(512, 82, drawNameplate), 0, 0.0362, 0.156));
  bake(lid);
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.1045, 64).rotateX(-Math.PI / 2), M.glass);
  glass.position.y = 0.0352;
  glass.raycast = () => {};
  lid.add(glass);

  const tray = new THREE.Group();
  tray.userData.dynamic = true;
  tray.position.y = floorY;
  lid.add(tray);
  const fl = new THREE.CircleGeometry(0.1035, 72).rotateX(-Math.PI / 2);
  tray.add(mesh(fl, M.skySmall));
  tray.add(mesh(lathe([[0.1, 0], [0.1, 0.0075], [0.1035, 0.0075], [0.1035, 0]], 96), M.brass));
  const segs = [];
  const H = 0.0065;
  for (const ring of MAZE.rings) {
    const half = 0.0125 / ring.r;
    const a0 = ring.gap + half, a1 = ring.gap - half + TAU;
    const sh = new THREE.Shape();
    // maze angle phi maps to shape angle -phi (the shape is laid flat by rotating about X)
    sh.absarc(0, 0, ring.r + MAZE.wall, -a0, -a1, true);
    sh.absarc(0, 0, ring.r - MAZE.wall, -a1, -a0, false);
    sh.closePath();
    const g = new THREE.ExtrudeGeometry(sh, { depth: H, bevelEnabled: false, curveSegments: 72 });
    g.rotateX(-Math.PI / 2);
    tray.add(mesh(g, M.brassBright));
    const n = Math.ceil((a1 - a0) / deg(3));
    for (let i = 0; i < n; i++) {
      const p = a0 + ((a1 - a0) * i) / n, q = a0 + ((a1 - a0) * (i + 1)) / n;
      segs.push([Math.cos(p) * ring.r, Math.sin(p) * ring.r, Math.cos(q) * ring.r, Math.sin(q) * ring.r]);
    }
    for (const a of [a0, a1]) tray.add(mesh(new THREE.CylinderGeometry(0.0021, 0.0021, H + 0.0008, 10), M.brass, Math.cos(a) * ring.r, (H + 0.0008) / 2, Math.sin(a) * ring.r));
  }
  for (const s of MAZE.spokes) {
    const len = s.r1 - s.r0;
    const b = mesh(new THREE.BoxGeometry(len, H, MAZE.wall * 2), M.brassBright, Math.cos(s.a) * (s.r0 + len / 2), H / 2, Math.sin(s.a) * (s.r0 + len / 2));
    b.rotation.y = -s.a;
    tray.add(b);
    segs.push([Math.cos(s.a) * s.r0, Math.sin(s.a) * s.r0, Math.cos(s.a) * s.r1, Math.sin(s.a) * s.r1]);
  }
  tray.add(mesh(new THREE.CircleGeometry(MAZE.hole, 32).rotateX(-Math.PI / 2), M.ink, 0, 0.0003, 0));
  tray.add(mesh(lathe([[MAZE.hole - 0.0004, 0], [MAZE.hole - 0.0004, 0.0009], [MAZE.hole + 0.0016, 0.0009], [MAZE.hole + 0.0022, 0]], 32), M.brassBright));
  bake(tray);
  const ball = mesh(new THREE.SphereGeometry(MAZE.ball, 28, 18), M.chrome);
  tray.add(ball);

  // --- tilt: two sprung axes following the drag
  const MAXT = 0.1;
  const mk = () => new Mech({ x: 0, min: -MAXT, max: MAXT, handK: 240, handC: 24, damping: 9, spring: { k: 70, rest: 0 }, restitution: 0 });
  const tx = mk(), tz = mk();
  const right = new THREE.Vector3(), fwd = new THREE.Vector3();
  tray.userData.interact = {
    enabled: true,
    grab(ctx) {
      right.setFromMatrixColumn(ctx.camera.matrixWorld, 0).setY(0).normalize();
      fwd.set(right.z, 0, -right.x); // away from the camera, on the table plane
      tx.grab(); tz.grab();
      if (!G.flags.mazeTouched) { G.flags.mazeTouched = true; G.caption('The tray tips under your finger. The ball is steel, and heavy.'); }
    },
    drag(ctx) {
      const dx = (ctx.x - ctx.sx) / 120, dy = -(ctx.y - ctx.sy) / 120;
      let wx = right.x * dx + fwd.x * dy, wz = right.z * dx + fwd.z * dy;
      const l = Math.hypot(wx, wz);
      if (l > 1) { wx /= l; wz /= l; }
      tx.target = wx * MAXT;
      tz.target = wz * MAXT;
    },
    release() { tx.release(); tz.release(); },
  };

  // --- the ball: a rolling sphere with real collisions against the maze walls
  const p = { x: Math.cos(MAZE.start[1]) * MAZE.start[0], z: Math.sin(MAZE.start[1]) * MAZE.start[0] };
  const v = { x: 0, z: 0 };
  const GR = 9.81 * (5 / 7); // a solid sphere rolling without slipping
  const RB = MAZE.ball, RW = RB + MAZE.wall;
  let fallen = false, lastHit = 0, speed = 0;
  const axis = new THREE.Vector3(), q = new THREE.Quaternion();
  const place = () => ball.position.set(p.x, RB, p.z);
  place();

  G.onStep((dt) => {
    tray.rotation.x = tz.x;
    tray.rotation.z = -tx.x;
    if (fallen) return;
    const ax = GR * Math.sin(tx.x), az = GR * Math.sin(tz.x);
    const sub = 2, h = dt / sub;
    for (let s = 0; s < sub; s++) {
      v.x += ax * h; v.z += az * h;
      const sp = Math.hypot(v.x, v.z);
      if (sp > 1e-5) {
        const dec = Math.min(sp, (0.012 + 0.25 * sp) * h); // rolling resistance
        v.x -= (v.x / sp) * dec; v.z -= (v.z / sp) * dec;
      }
      p.x += v.x * h; p.z += v.z * h;
      const hit = (nx, nz) => {
        const vn = v.x * nx + v.z * nz;
        if (vn < 0) {
          v.x -= 1.34 * vn * nx; v.z -= 1.34 * vn * nz;
          if (vn < -0.035 && G.time - lastHit > 0.05) { lastHit = G.time; sound.ballHit(-vn * 2.6); }
        }
      };
      const r = Math.hypot(p.x, p.z);
      if (r > MAZE.R - RB) {
        const nx = -p.x / r, nz = -p.z / r;
        p.x = -nx * (MAZE.R - RB); p.z = -nz * (MAZE.R - RB);
        hit(nx, nz);
      }
      for (const sg of segs) {
        const ex = sg[2] - sg[0], ez = sg[3] - sg[1];
        const t = clamp(((p.x - sg[0]) * ex + (p.z - sg[1]) * ez) / (ex * ex + ez * ez), 0, 1);
        const dx = p.x - (sg[0] + ex * t), dz = p.z - (sg[1] + ez * t);
        const d2 = dx * dx + dz * dz;
        if (d2 < RW * RW && d2 > 1e-12) {
          const d = Math.sqrt(d2), nx = dx / d, nz = dz / d;
          p.x += nx * (RW - d); p.z += nz * (RW - d);
          hit(nx, nz);
        }
      }
    }
    speed = Math.hypot(v.x, v.z);
    if (speed > 1e-4) {
      axis.set(v.z, 0, -v.x).normalize();
      q.setFromAxisAngle(axis, (speed * dt) / RB);
      ball.quaternion.premultiply(q);
    }
    place();
    if (Math.hypot(p.x, p.z) < MAZE.hole - 0.0035) drop();
  });
  G.onFrame(() => sound.loop('roll', fallen ? 0 : clamp(speed * 2.4, 0, 0.5), 1100 + speed * 5000));

  async function drop() {
    if (fallen) return;
    fallen = true;
    G.flags.maze = true;
    tray.userData.interact.enabled = false;
    tx.release(); tz.release();
    sound.ballHit(1);
    const x0 = p.x, z0 = p.z;
    await tween(0.28, (k) => { ball.position.set(lerp(x0, 0, k), RB - 0.016 * k * k, lerp(z0, 0, k)); ball.scale.setScalar(1 - 0.3 * k); }, ease.linear);
    ball.visible = false;
    // the ball rolls on, down through the walls
    for (let i = 0; i < 7; i++) {
      sound.ballHit(0.5 - i * 0.05);
      sound.thunk(0.12);
      await wait(0.16 + i * 0.012);
    }
    G.events.mazeSolved();
  }
  G.debug.maze = () => { p.x = 0; p.z = 0; v.x = 0; v.z = 0; };
  G.debug.ball = { p, v, tx, tz };
}

// ========================================================== 5. gear face ===
function buildBack(G) {
  const face = G.casket.faces.back;
  const { W } = DIM;
  const yc = 0.23;
  const r = rng(77);
  face.add(mesh(frameGeo(0.318, 0.208, 0.014, 0.006), M.ebony, 0, yc, W));
  const cav = new THREE.Mesh(new THREE.BoxGeometry(0.29, 0.18, 0.036), backside(M.ebony));
  cav.position.set(0, yc, W - 0.02);
  cav.receiveShadow = true;
  face.add(cav);
  const bp = new THREE.PlaneGeometry(0.29, 0.18);
  const backplate = mesh(bp, M.perlage, 0, yc, W - 0.0375);
  backplate.castShadow = false;
  face.add(backplate);
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
    const s = screw(0.0026, M.blued, M.ink, r() * 3);
    s.position.set(sx * 0.136, yc + sy * 0.081, W - 0.0375);
    face.add(s);
  }

  // --- doors
  const doors = [];
  for (const sx of [-1, 1]) {
    const door = new THREE.Group();
    door.userData.dynamic = true;
    door.position.set(sx * 0.145, yc, W - 0.001);
    face.add(door);
    door.add(mesh(woodBox(0.1442, 0.1775, 0.01, 0.002, 'y', 0.2 + sx * 0.1), M.walnut, -sx * 0.0725, 0, -0.004));
    door.add(mesh(frameGeo(0.118, 0.15, 0.007, 0.003), M.ebony, -sx * 0.0725, 0, 0.001));
    door.add(mesh(plate(starShape(8, 0.026, 0.011), 0.002, 0.0005), M.brassBright, -sx * 0.0725, 0, 0.001));
    door.add(mesh(plate(starShape(8, 0.015, 0.0065, Math.PI / 2 + Math.PI / 8), 0.003, 0.0005), M.brass, -sx * 0.0725, 0, 0.001));
    const inner = new THREE.PlaneGeometry(0.136, 0.17).rotateY(Math.PI);
    const im = mesh(inner, M.skySmall, -sx * 0.0725, 0, -0.0092);
    im.castShadow = false;
    door.add(im);
    for (const sy of [-1, 1]) {
      door.add(mesh(new THREE.CylinderGeometry(0.0036, 0.0036, 0.03, 14), M.brass, 0, sy * 0.058, 0.0032));
      door.add(mesh(rbox(0.05, 0.012, 0.0014, 0.0005), M.brass, -sx * 0.026, sy * 0.058, 0.0016));
      const s = screw(0.0018, M.brassBright, M.ink, r() * 3);
      s.position.set(-sx * 0.042, sy * 0.058, 0.0023);
      door.add(s);
    }
    if (sx > 0) door.add(mesh(rbox(0.006, 0.172, 0.004, 0.0015), M.brass, -0.1445, 0, 0.002));
    bake(door);
    const mech = new Mech({
      x: 0, min: 0, max: 2.0, locked: true, spring: { k: 15, rest: 1.9 }, damping: 3.4 + (sx > 0 ? 0.5 : 0), restitution: 0.3, bounceMin: 0.3,
      onChange: (x) => { door.rotation.y = sx * x; },
      onLimit: (sp) => sound.thunk(clamp(sp * 0.4, 0.1, 0.7)),
    });
    doors.push(mech);
  }

  // --- the train
  const m = 0.0035;
  const rp = (N) => (m * N) / 2;
  const zG = W - 0.027;
  const train = new THREE.Group();
  train.position.set(0, yc, zG);
  face.add(train);
  const defs = [
    { id: 'D', N: 16, fixed: true },
    { id: 'A', N: 12, item: 'gear12', ang: 40 },
    { id: 'M', N: 20, fixed: true, ang: -35 },
    { id: 'B', N: 24, item: 'gear24', ang: 33 },
    { id: 'E', N: 16, fixed: true, ang: -25 },
  ];
  let px = -0.1, py = -0.03;
  const nodes = defs.map((d, i) => {
    if (i > 0) {
      const dist = rp(defs[i - 1].N) + rp(d.N), a = deg(d.ang);
      px += Math.cos(a) * dist; py += Math.sin(a) * dist;
    }
    const g = new THREE.Group();
    g.userData.dynamic = true;
    g.position.set(px, py, 0);
    train.add(g);
    // spindle, seat and jewel
    train.add(mesh(new THREE.CylinderGeometry(0.0021, 0.0021, 0.013, 10).rotateX(Math.PI / 2), M.steel, px, py, -0.004));
    train.add(mesh(latheZ([[0, 0], [0.0052, 0], [0.0052, 0.0012], [0.004, 0.002], [0, 0.002]], 18), M.brassBright, px, py, -0.0105));
    const node = { ...d, x: px, y: py, g, theta: 0, phase: 0, placed: !!d.fixed, driven: false };
    if (d.fixed) {
      const gear = buildGear(d.N, d.id === 'M' ? 'circ' : 'circ').group;
      bake(gear);
      g.add(gear);
      const jw = mesh(new THREE.SphereGeometry(0.0016, 10, 8), M.garnet, px, py, 0.0042);
      jw.scale.z = 0.6;
      train.add(jw);
    } else {
      const sock = pickMesh(new THREE.CylinderGeometry(rp(d.N) * 0.9, rp(d.N) * 0.9, 0.012, 20).rotateX(Math.PI / 2));
      sock.position.set(px, py, 0);
      sock.userData.socket = {
        hint: 'A bare spindle. A wheel is missing here.',
        accepts: (id) => {
          if (node.placed) return false;
          if (id === d.item) return true;
          if (id === 'gear12' || id === 'gear24') return 'wrong';
          return false;
        },
        use: (id, from) => (id === d.item ? placeGear(node, from) : rejectGear(node, id, from)),
      };
      train.add(sock);
      node.sock = sock;
    }
    return node;
  });
  const [D, A, Mi, B, E] = nodes;

  // bridge over the idler, the pawl on the drive wheel, and the maker's plate
  const br = rectShape(0.07, 0.009, 0.004);
  const brg = mesh(plate(br, 0.0018, 0.0005, 8), M.brass, Mi.x, Mi.y, 0.0048);
  brg.rotation.z = 0.9;
  train.add(brg);
  for (const k of [-1, 1]) {
    const s = screw(0.002, M.blued, M.ink, r() * 3);
    s.position.set(Mi.x + Math.cos(0.9) * 0.029 * k, Mi.y + Math.sin(0.9) * 0.029 * k, 0.0066);
    train.add(s);
    train.add(mesh(new THREE.CylinderGeometry(0.003, 0.003, 0.0155, 10).rotateX(Math.PI / 2), M.brassDark, Mi.x + Math.cos(0.9) * 0.029 * k, Mi.y + Math.sin(0.9) * 0.029 * k, -0.003));
  }
  const pawl = new THREE.Group();
  pawl.userData.dynamic = true;
  pawl.position.set(D.x - 0.012, D.y + 0.041, 0.001);
  const ps = new THREE.Shape();
  ps.moveTo(-0.003, 0.003); ps.lineTo(0.004, 0.003); ps.lineTo(0.0125, -0.0105); ps.lineTo(0.009, -0.012); ps.lineTo(0.001, -0.002); ps.lineTo(-0.003, -0.002);
  ps.closePath();
  pawl.add(mesh(plate(ps, 0.002, 0.0004, 2), M.steel));
  const psw = screw(0.0018, M.blued, M.ink, 1); psw.position.z = 0.002; pawl.add(psw);
  train.add(pawl);
  bake(pawl);
  const pawlMech = new Mech({ x: 0, min: 0, max: 0.5, spring: { k: 900, rest: 0 }, damping: 16, restitution: 0.2, onChange: (x) => { pawl.rotation.z = x; } });

  const mp = plate(rectShape(0.074, 0.016, 0.002), 0.0012, 0.0003, 6);
  planarUV(mp, 1 / 0.074, 1 / 0.016);
  train.add(mesh(mp, engraved(512, 110, (x, w, h) => {
    x.lineWidth = 3; x.strokeRect(6, 6, w - 12, h - 12);
    x.font = `600 44px ${T.FONT_ENGRAVE}`;
    x.textBaseline = 'middle';
    const t = 'O · M · FECIT';
    x.fillText(t, (w - x.measureText(t).width) / 2, h / 2 + 3);
  }), 0.062, -0.076, -0.0105));

  // the tell-tale: a hand that sweeps from SHUT to OPEN as the lid rises
  const sp = plate(rectShape(0.094, 0.03, 0.003), 0.0012, 0.0003, 6);
  planarUV(sp, 1 / 0.094, 1 / 0.03);
  train.add(mesh(sp, engraved(512, 164, (x, w, h) => {
    x.lineWidth = 3; x.strokeRect(6, 6, w - 12, h - 12);
    x.lineWidth = 2.5;
    x.beginPath(); x.arc(w / 2, h + 10, 120, Math.PI * 1.18, Math.PI * 1.82); x.stroke();
    for (let i = 0; i <= 10; i++) {
      const a = Math.PI * (1.18 + 0.064 * i);
      x.beginPath();
      x.moveTo(w / 2 + Math.cos(a) * 120, h + 10 + Math.sin(a) * 120);
      x.lineTo(w / 2 + Math.cos(a) * (i % 5 ? 132 : 140), h + 10 + Math.sin(a) * (i % 5 ? 132 : 140));
      x.stroke();
    }
    x.font = `600 27px ${T.FONT_ENGRAVE}`;
    x.fillText('SHUT', 22, h - 24);
    x.fillText('OPEN', w - 22 - x.measureText('OPEN').width, h - 24);
  }, { base: 'silver' }), -0.052, 0.07, -0.0105));
  const hand = new THREE.Group();
  hand.userData.dynamic = true;
  hand.position.set(-0.052, 0.0575, -0.0088);
  const hs = new THREE.Shape();
  hs.moveTo(-0.0012, 0); hs.lineTo(-0.0004, 0.021); hs.lineTo(0.0004, 0.021); hs.lineTo(0.0012, 0); hs.closePath();
  hand.add(mesh(plate(hs, 0.0008, 0.0002, 2), M.blued));
  hand.add(mesh(new THREE.CylinderGeometry(0.0022, 0.0022, 0.0016, 12).rotateX(Math.PI / 2), M.blued));
  train.add(hand);
  bake(train);

  // --- kinematics: each driven wheel meshes exactly with the one before it
  function ideal(i, j) {
    const phi = Math.atan2(j.y - i.y, j.x - i.x), pj = TAU / j.N;
    return phi + Math.PI - pj / 2 - (i.N / j.N) * (i.theta - phi);
  }
  function update() {
    D.g.rotation.z = D.theta;
    let prev = D, driven = true;
    for (let k = 1; k < nodes.length; k++) {
      const n = nodes[k];
      driven = driven && n.placed && (k === 1 || nodes[k - 1].driven);
      n.driven = driven;
      if (driven) n.theta = ideal(prev, n) + n.phase;
      n.g.rotation.z = n.theta;
      prev = n;
    }
  }
  /** When wheels come into mesh, let each newly driven wheel settle its teeth into the gaps. */
  function engage() {
    let prev = D, chain = true;
    for (let k = 1; k < nodes.length; k++) {
      const n = nodes[k];
      chain = chain && n.placed;
      if (chain && !n.driven) {
        const pj = TAU / n.N;
        const dlt = n.theta - ideal(prev, n);
        const snapped = Math.round(dlt / pj) * pj;
        n.phase = dlt;
        n.driven = true;
        tween(0.16, (t) => { n.phase = lerp(dlt, snapped, t); update(); }, ease.out);
      }
      prev = n;
    }
    update();
  }
  D.driven = true;
  update();

  async function placeGear(node, from) {
    G.consume(node.item);
    const gear = buildGear(node.N).group;
    bake(gear);
    node.g.add(gear);
    const start = node.g.worldToLocal(from.clone());
    sound.whoosh(0.4);
    await tween(0.5, (k) => { gear.position.set(lerp(start.x, 0, k), lerp(start.y, 0, k), lerp(start.z, 0.018, k)); gear.rotation.z = (1 - k) * 2; }, ease.out);
    await tween(0.22, (k) => { gear.position.z = 0.018 * (1 - k); }, ease.in);
    sound.latch(0.9);
    node.placed = true;
    node.sock.userData.socket = null;
    node.sock.removeFromParent();
    engage();
    if (A.placed && B.placed) {
      G.flags.train = true;
      G.caption(G.flags.crankOn ? 'The train is whole. Wind it.' : 'The train is whole. It wants only a hand to drive it.');
    }
  }
  async function rejectGear(node, id, from) {
    const gear = buildGear(id === 'gear12' ? 12 : 24).group;
    bake(gear);
    node.g.add(gear);
    const start = node.g.worldToLocal(from.clone());
    await tween(0.4, (k) => { gear.position.set(lerp(start.x, 0, k), lerp(start.y, 0, k), lerp(start.z, 0.02, k)); }, ease.out);
    sound.ballHit(0.9);
    sound.tick(1);
    G.caption(id === 'gear12' ? 'Too small. It turns on the spindle and touches nothing.' : 'Too large. Its teeth jam against the wheels either side.');
    await tween(0.35, (k) => { gear.position.z = 0.02 + 0.05 * k; gear.scale.setScalar(1 - k); }, ease.in);
    gear.removeFromParent();
  }

  // --- the crank drives D through a ratchet
  D.g.add(mesh(new THREE.BoxGeometry(0.0056, 0.0056, 0.009), M.brassBright, 0, 0, 0.006));
  const TURNS = 3.4;
  let progress = 0, lastX = 0, lastTooth = 0, crankSpeed = 0;
  const crankMech = new Mech({
    x: 0, damping: 1.4, friction: 0.9, ratchet: TAU / 16, locked: true,
    onChange: (x, v) => {
      const dx = x - lastX;
      lastX = x;
      crankSpeed = Math.abs(v);
      D.theta = -x;
      update();
      const tooth = Math.floor(x / (TAU / 16));
      if (tooth !== lastTooth) { lastTooth = tooth; sound.ratchet(0.8); pawlMech.kick(9); }
      if (E.driven && progress < 1) {
        if (progress === 0) { sound.rumble(2.2, 0.8); G.events.liftStart(); }
        progress = Math.min(1, progress + dx / (TAU * TURNS));
        hand.rotation.z = lerp(1.0, -1.0, progress);
        G.casket.setLift(progress);
        G.events.lift(progress);
        if (progress >= 1) done();
      }
    },
  });
  hand.rotation.z = 1.0;
  G.onFrame(() => {
    sound.loop('whirr', clamp(crankSpeed * (E.driven ? 0.035 : 0.012), 0, 0.3), 1800 + crankSpeed * 150);
    crankMech.damping = E.driven && progress < 1 ? 3.2 : 1.4;
    if (crankMech.resting) crankSpeed = 0;
  });

  const crankSock = pickMesh(new THREE.CylinderGeometry(0.03, 0.03, 0.016, 20).rotateX(Math.PI / 2));
  crankSock.position.set(D.x, D.y, 0.004);
  crankSock.userData.socket = {
    hint: 'The first wheel ends in a square boss.',
    accepts: (id) => id === 'crank',
    use: (id, from) => attachCrank(from),
  };
  train.add(crankSock);

  async function attachCrank(from) {
    G.consume('crank');
    crankSock.removeFromParent();
    const crank = buildCrank().group;
    bake(crank);
    D.g.add(crank);
    const start = D.g.worldToLocal(from.clone());
    const zOn = 0.0045;
    sound.whoosh(0.4);
    await tween(0.5, (k) => { crank.position.set(lerp(start.x, 0, k), lerp(start.y, 0, k), lerp(start.z, zOn + 0.02, k)); }, ease.out);
    await tween(0.22, (k) => { crank.position.z = zOn + 0.02 * (1 - k); }, ease.in);
    sound.latch(1);
    crankMech.locked = false;
    D.g.userData.interact = rotaryInteract(D.g, crankMech, Z, { sign: -1 });
    G.flags.crankOn = true;
    G.caption(G.flags.train ? 'Wind it — round and round.' : 'The crank turns the first wheel, but the train is broken in two places.');
  }

  async function done() {
    G.flags.open = true;
    crankMech.locked = true;
    D.g.userData.interact.enabled = false;
    sound.clunk(1);
    G.events.liftDone();
  }

  G.events.openBack = async () => {
    sound.clunk(0.8);
    await wait(0.3);
    doors[0].locked = false;
    sound.whoosh(0.5);
    await wait(0.18);
    doors[1].locked = false;
  };
  G.debug.back = { nodes, crankMech, placeGear, attachCrank, doors };
  G.debug.wind = () => { crankMech.locked = false; crankMech.kick(60); };
}

// ============================================================ 6. orrery ===
const ORBITS = [0.046, 0.073, 0.1];
const ORRERY_TARGET = [4, 9, 7];
const ORRERY_START = [1, 6, 10];

function buildOrrery(G) {
  const mount = G.casket.orreryMount;
  const SC = 512 / 0.118;

  const baseGeo = lathe([[0, 0], [0.118, 0], [0.118, 0.004], [0.114, 0.006], [0, 0.006]], 96);
  planarUVxz(baseGeo, 0.5 / 0.118);
  const baseMat = engraved(1024, 1024, (x, w) => {
    const c = w / 2;
    const circle = (r, lw) => { x.lineWidth = lw; x.beginPath(); x.arc(c, c, r, 0, TAU); x.stroke(); };
    circle(490, 4); circle(478, 2); circle(452, 2);
    for (const R of ORBITS) circle(R * SC, 2.5);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * TAU;
      for (const R of ORBITS) {
        const px = c + Math.sin(a) * R * SC, py = c + Math.cos(a) * R * SC;
        x.beginPath(); x.arc(px, py, 5, 0, TAU); x.fill();
      }
      x.lineWidth = 2;
      x.beginPath();
      x.moveTo(c + Math.sin(a) * 452, c + Math.cos(a) * 452);
      x.lineTo(c + Math.sin(a) * 478, c + Math.cos(a) * 478);
      x.stroke();
      const b = a + TAU / 24;
      T.glyph(x, T.GLYPHS[i % 8], c + Math.sin(b) * 465, c + Math.cos(b) * 465, 10, -b + Math.PI);
    }
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * TAU;
      x.lineWidth = i % 2 ? 1.5 : 3;
      x.beginPath();
      x.moveTo(c + Math.cos(a) * 70, c + Math.sin(a) * 70);
      x.lineTo(c + Math.cos(a) * (i % 2 ? 120 : 160), c + Math.sin(a) * (i % 2 ? 120 : 160));
      x.stroke();
    }
  }, { base: 'circ' });
  mount.add(mesh(baseGeo, baseMat));
  mount.add(mesh(lathe([[0, 0.006], [0.0125, 0.006], [0.0135, 0.009], [0.0072, 0.013], [0.0048, 0.02], [0.0042, 0.05], [0.0058, 0.053], [0.004, 0.056], [0, 0.056]], 28), M.brass));

  // what the glass shows: where each world stood
  const hc = T.canvas(1024), hx = hc.getContext('2d');
  hx.fillStyle = '#000'; hx.fillRect(0, 0, 1024, 1024);
  hx.strokeStyle = '#fff'; hx.fillStyle = '#fff'; hx.lineCap = 'round';
  ORBITS.forEach((R, i) => {
    const a = (ORRERY_TARGET[i] / 12) * TAU;
    const px = 512 + Math.sin(a) * R * SC, py = 512 + Math.cos(a) * R * SC;
    hx.setLineDash([6, 12]);
    hx.lineWidth = 2;
    hx.beginPath(); hx.arc(512, 512, R * SC, 0, TAU); hx.stroke();
    hx.setLineDash([]);
    hx.lineWidth = 4;
    hx.beginPath(); hx.arc(px, py, 30 + i * 5, 0, TAU); hx.stroke();
    hx.lineWidth = 2;
    hx.beginPath(); hx.arc(px, py, 40 + i * 5, 0, TAU); hx.stroke();
    T.glyph(hx, ['star', 'saturn', 'moon'][i], px, py, 15 + i * 2);
    hx.lineWidth = 1.5;
    hx.beginPath(); hx.moveTo(512, 512); hx.lineTo(px, py); hx.stroke();
  });
  const marks = new THREE.Mesh(new THREE.CircleGeometry(0.118, 64).rotateX(-Math.PI / 2), hiddenMaterial(T.tex(hc), 0x8fe0ff, 2.0, 0.6));
  marks.position.y = 0.0066;
  marks.raycast = () => {};
  marks.userData.nobake = true;
  mount.add(marks);
  // ...and, standing in the air at the height of the worlds, the ghost of each one
  const ghosts = ORBITS.map((R, i) => {
    const gc = T.canvas(128), gx = gc.getContext('2d');
    gx.fillStyle = '#000'; gx.fillRect(0, 0, 128, 128);
    gx.strokeStyle = '#fff'; gx.fillStyle = '#fff';
    gx.lineWidth = 3; gx.beginPath(); gx.arc(64, 64, 52, 0, TAU); gx.stroke();
    gx.lineWidth = 1.5; gx.beginPath(); gx.arc(64, 64, 59, 0, TAU); gx.stroke();
    T.glyph(gx, ['star', 'saturn', 'moon'][i], 64, 64, 30);
    const a = (ORRERY_TARGET[i] / 12) * TAU;
    const ghost = new THREE.Mesh(new THREE.PlaneGeometry(0.034, 0.034), hiddenMaterial(T.tex(gc), 0x9fe6ff, 1.9, 0));
    ghost.position.set(Math.sin(a) * R, 0.068, Math.cos(a) * R);
    ghost.raycast = () => {};
    ghost.userData.nobake = true;
    mount.add(ghost);
    return ghost;
  });
  G.onFrame(() => { for (const g of ghosts) g.quaternion.copy(G.stage.camera.quaternion); });

  // --- three worlds on three arms
  const PLANE = 0.068;
  const arms = [];
  ORBITS.forEach((R, i) => {
    const y = 0.02 + i * 0.01;
    const arm = new THREE.Group();
    arm.userData.dynamic = true;
    arm.position.y = y;
    mount.add(arm);
    arm.add(mesh(lathe([[0.0048, -0.003], [0.0082, -0.003], [0.009, -0.002], [0.009, 0.002], [0.0082, 0.003], [0.0048, 0.003]], 24), M.brassBright));
    const len = R + 0.018;
    arm.add(mesh(new THREE.CylinderGeometry(0.0012, 0.0012, len, 8).rotateX(Math.PI / 2), M.brass, 0, 0, (R - 0.018) / 2));
    arm.add(mesh(new THREE.SphereGeometry(0.0042, 14, 10), M.brassDark, 0, 0, -0.019));
    const ph = PLANE - y;
    arm.add(mesh(new THREE.CylinderGeometry(0.001, 0.001, ph, 8), M.brass, 0, ph / 2, R));
    arm.add(mesh(new THREE.SphereGeometry(0.002, 10, 8), M.brassBright, 0, 0, R));
    if (i === 0) {
      arm.add(mesh(new THREE.SphereGeometry(0.0075, 28, 18), M.enamelRed, 0, ph, R));
      arm.add(mesh(new THREE.TorusGeometry(0.0076, 0.0005, 6, 32).rotateX(Math.PI / 2), M.brassBright, 0, ph, R));
    } else if (i === 1) {
      arm.add(mesh(new THREE.SphereGeometry(0.0112, 32, 20), M.enamel, 0, ph, R));
      const ring = mesh(lathe([[0.0145, -0.0002], [0.0195, -0.0002], [0.0195, 0.0002], [0.0145, 0.0002]], 48), M.brassBright, 0, ph, R);
      ring.rotation.set(0.42, 0, 0.2);
      arm.add(ring);
    } else {
      arm.add(mesh(new THREE.SphereGeometry(0.009, 28, 18), M.moonstone, 0, ph, R));
      arm.add(mesh(new THREE.CylinderGeometry(0.0005, 0.0005, 0.016, 6).rotateZ(Math.PI / 2), M.brass, 0.008, ph, R));
      arm.add(mesh(new THREE.SphereGeometry(0.003, 14, 10), M.steel, 0.016, ph, R));
    }
    const grip = pickMesh(new THREE.SphereGeometry(0.021, 10, 8));
    grip.position.set(0, ph, R);
    arm.add(grip);
    const mech = new Mech({
      x: (ORRERY_START[i] / 12) * TAU, damping: 8.5, friction: 0.9,
      detent: { pitch: TAU / 12, strength: 24 },
      onChange: (x) => { arm.rotation.y = x; },
      onDetent: (k, sp) => sound.click(clamp(0.3 + sp * 0.3, 0.25, 0.9), 1.5 + i * 0.2),
      onSettle: () => check(),
    });
    arm.userData.interact = rotaryInteract(arm, mech, Y);
    arm.userData.interact.enabled = false;
    bake(arm);
    arms.push({ arm, mech });
  });

  // --- the sun: six brass petals around a core
  const sun = new THREE.Group();
  sun.userData.dynamic = true;
  sun.position.y = PLANE;
  mount.add(sun);
  const RS = 0.0205;
  const petalMat = M.brassBright.clone();
  petalMat.side = THREE.DoubleSide;
  const petals = [];
  for (let i = 0; i < 6; i++) {
    const psi = deg(i * 60 + 30);
    const hinge = new THREE.Group();
    hinge.position.y = -RS;
    const pm = new THREE.Mesh(new THREE.SphereGeometry(RS, 10, 16, deg(i * 60 + 2.5), deg(55), 0.1, Math.PI - 0.2), petalMat);
    pm.position.y = RS;
    hinge.add(pm);
    sun.add(hinge);
    const dir = new THREE.Vector3(-Math.cos(psi), 0, Math.sin(psi));
    petals.push({ hinge, axis: new THREE.Vector3(dir.z, 0, -dir.x) });
  }
  const coreMat = new THREE.MeshStandardMaterial({ color: 0xfff4d8, emissive: 0xffd08a, emissiveIntensity: 0, roughness: 0.2 });
  const core = new THREE.Mesh(new THREE.OctahedronGeometry(0.0085, 0), coreMat);
  core.scale.y = 1.55;
  sun.add(core);
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: T.tex(T.dotCanvas()), blending: THREE.AdditiveBlending, depthWrite: false, color: new THREE.Color(1.0, 0.82, 0.5), opacity: 0, transparent: true }));
  halo.scale.setScalar(0.11);
  halo.raycast = () => {};
  sun.add(halo);
  const light = new THREE.PointLight(0xffc27a, 0, 2.4, 2);
  light.position.y = PLANE;
  mount.add(light);
  if (G.stage.quality.sunShadow) {
    light.castShadow = true;
    light.shadow.mapSize.set(512, 512);
    light.shadow.camera.near = 0.03;
    light.shadow.camera.far = 1.2;
    light.shadow.bias = -0.002;
  }
  light.visible = false;
  bake(mount);

  let glow = 0; // 0 dark, 1 lantern, 2 finale
  const setGlow = (g) => {
    glow = g;
    light.visible = g > 0.001;
    light.intensity = 0.19 * Math.min(1, g) + 1.0 * Math.max(0, g - 1);
    coreMat.emissiveIntensity = 2.2 * Math.min(1, g) + 9 * Math.max(0, g - 1);
    halo.material.opacity = 0.25 * Math.min(1, g) + 0.4 * Math.max(0, g - 1);
  };
  G.events.lift = (p) => setGlow(smooth(clamp((p - 0.1) / 0.9, 0, 1)));
  G.onFrame((dt) => {
    if (glow > 0) {
      core.rotation.y += dt * (0.3 + glow * 0.5);
      halo.scale.setScalar(0.11 * (1 + 0.05 * Math.sin(G.time * 2.1)) * (0.8 + 0.5 * Math.max(0, glow - 1)));
    }
  });

  G.events.orreryLive = () => { for (const a of arms) a.arm.userData.interact.enabled = true; };

  function check() {
    if (G.flags.orrery || !G.flags.open) return;
    for (let i = 0; i < 3; i++) {
      if (!arms[i].mech.resting || mod(Math.round(arms[i].mech.x / (TAU / 12)), 12) !== ORRERY_TARGET[i]) return;
    }
    finale();
  }

  async function finale() {
    G.flags.orrery = true;
    for (const a of arms) { a.mech.locked = true; a.arm.userData.interact.enabled = false; }
    G.events.finaleStart();
    sound.clunk(1);
    G.rig.shake = 0.002;
    await wait(0.7);
    sound.swell();
    tween(4.5, (k) => setGlow(1 + k), ease.inOut);
    for (let i = 0; i < 6; i++) {
      const p = petals[i];
      tween(1.9, (k) => p.hinge.quaternion.setFromAxisAngle(p.axis, k * 1.75), ease.outBack);
      sound.tick(0.8);
      await wait(0.2);
    }
    await tween(2.2, (k) => { core.position.y = 0.028 * k; halo.position.y = 0.028 * k; light.position.y = PLANE + 0.028 * k; }, ease.inOut);
    core.userData.tap = () => G.events.takeStar();
    const grab = pickMesh(new THREE.SphereGeometry(0.03, 10, 8));
    grab.position.y = 0.028;
    grab.userData.tap = () => G.events.takeStar();
    sun.add(grab);
    G.flags.starReady = true;
    G.caption('There it is. The first star of every evening, kept in brass.', 7);
  }
  G.events.starTaken = () => tween(1.6, (k) => { core.scale.set(1 + k * 3, 1.55 * (1 + k * 3), 1 + k * 3); setGlow(2 + k * 4); }, ease.in);

  G.debug.orrery = () => { arms.forEach((a, i) => a.mech.set((ORRERY_TARGET[i] / 12) * TAU)); finale(); };
  G.debug.arms = arms;
}

// ============================================================ the letter ===
function buildLetter(G) {
  const lc = T.letterCanvases();
  const w = 0.15, h = 0.212;
  const group = new THREE.Group();
  group.position.set(0.325, 0, 0.265);
  group.rotation.y = 0.32;
  group.userData.focus = 'letter';
  G.stage.scene.add(group);

  const wave = (geo) => {
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const v = p.getY(i) / h + 0.5, u = p.getX(i) / w + 0.5;
      p.setZ(i, 0.0035 * Math.pow(Math.abs(Math.sin(v * Math.PI * 3)), 0.7) * (0.6 + 0.4 * u) + 0.0012);
    }
    geo.computeVertexNormals();
    geo.rotateX(-Math.PI / 2);
    return geo;
  };
  const paperMat = new THREE.MeshStandardMaterial({ map: T.tex(lc.color, { srgb: true }), color: 0xa89f90, roughness: 0.92, side: THREE.DoubleSide });
  const paper = mesh(wave(new THREE.PlaneGeometry(w, h, 10, 30)), paperMat);
  paper.userData.tap = () => G.readLetter();
  group.add(paper);
  const hid = new THREE.Mesh(wave(new THREE.PlaneGeometry(w, h, 10, 30)), hiddenMaterial(T.tex(lc.hidden), 0x8fe0ff, 1.9));
  hid.position.y = 0.0006;
  hid.raycast = () => {};
  group.add(hid);

  // the envelope it came in, and its broken seal
  const envMat = new THREE.MeshStandardMaterial({ color: 0x7d6f54, roughness: 0.95 });
  const env = mesh(new THREE.PlaneGeometry(0.17, 0.12).rotateX(-Math.PI / 2), envMat, -0.05, 0.0007, -0.085);
  env.rotation.y = -0.5;
  group.add(env);
  const seal = mesh(lathe([[0, 0], [0.0105, 0], [0.0115, 0.001], [0.0095, 0.0022], [0.006, 0.0018], [0, 0.0024]], 20), M.wax, -0.062, 0.001, -0.07);
  group.add(seal);
  G.letter = group;
}

export function buildPuzzles(G) {
  buildLetter(G);
  buildFront(G);
  buildRight(G);
  buildLeft(G);
  buildTop(G);
  buildBack(G);
  buildOrrery(G);
  for (const f of Object.values(G.casket.faces)) bake(f);
}
