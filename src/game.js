// The game: owns the stage, camera, inventory, lens, inspection mode and hints,
// and gives the puzzles a small API to report into.

import * as THREE from 'three';
import { createStage } from './stage.js';
import { DIM, buildCasket } from './casket.js';
import { buildPuzzles } from './puzzles.js';
import { ITEMS, buildMedallion } from './items.js';
import { Rig } from './camera.js';
import { Input, rotaryInteract } from './input.js';
import { Mech, stepMechs } from './mech.js';
import { sound } from './audio.js';
import { ui } from './ui.js';
import { clamp, ease, smooth, tween, updateTweens, wait } from './util.js';

const mkView = (name, t, az, pol, radius, o = {}) => ({
  name, target: new THREE.Vector3(...t), az, pol, radius,
  azRange: o.azRange ?? null, polRange: o.polRange ?? [0.3, 1.5], zoomRange: o.zoomRange ?? [0.6, 1.3],
  exposure: o.exposure ?? 1.08,
});

const TAKE_LINES = {
  medallion: 'A medallion: two brass leaves, pinned at the heart.',
  lens: 'The Vesper Glass. Tap it in your inventory to look through it.',
  gear12: 'A small brass wheel. Twelve teeth.',
  gear24: 'A great wheel of red bronze, heavy for its size.',
  crank: 'A winding crank, its socket worn bright.',
};

export class Game {
  constructor(canvasEl, quality) {
    this.canvas = canvasEl;
    this.quality = quality;
    this.flags = {};
    this.debug = {};
    this.events = {};
    this.sliders = [];
    this.stepFns = [];
    this.frameFns = [];
    this.inventory = [];
    this.thumbs = {};
    this.time = 0;
    this.block = 0;
    this.started = false;
    this.inspecting = null;
    this.lensOn = false;
    this.lensR = 0;
    this.lensPos = { x: 0, y: 0 };
    this.pointer = { x: 0, y: 0, type: 'mouse', seen: false };
    this.chimes = 0;
    this.hintTier = 0;
    this.hintKey = '';
    this.idle = 0;
    this.raycaster = new THREE.Raycaster();
    this.ndc = new THREE.Vector2();
    this.fps = { t: 0, n: 0, slow: 0 };
  }

  onStep(fn) { this.stepFns.push(fn); }
  onFrame(fn) { this.frameFns.push(fn); }

  async load(progress) {
    const tick = () => new Promise((r) => setTimeout(r, 0));
    progress('Lighting the lamp…');
    await tick();
    this.stage = createStage(this.canvas, this.quality);
    progress('Fitting the works…');
    await tick();
    this.casket = buildCasket();
    this.stage.scene.add(this.casket.root);
    this.rig = new Rig(this.stage.camera);
    this.views = {
      overview: mkView('overview', [0, 0.175, 0], null, 1.12, 0.46, { polRange: [0.22, 1.5], zoomRange: [0.66, 1.4] }),
      front: mkView('front', [0, 0.195, 0.19], 0, 1.2, 0.205, { azRange: 1.0, polRange: [0.4, 1.5] }),
      right: mkView('right', [0.19, 0.212, 0], Math.PI / 2, 1.25, 0.2, { azRange: 1.0 }),
      back: mkView('back', [0, 0.218, -0.19], Math.PI, 1.3, 0.21, { azRange: 1.0 }),
      left: mkView('left', [-0.19, 0.195, 0], -Math.PI / 2, 1.2, 0.205, { azRange: 1.0, polRange: [0.4, 1.5] }),
      top: mkView('top', [0, 0.37, 0], null, 0.3, 0.19, { polRange: [0.04, 0.95], exposure: 0.84 }), // the lid lies full in the lamp
      letter: mkView('letter', [0.325, 0.0, 0.265], 0.32, 0.4, 0.145, { azRange: 0.7, polRange: [0.1, 1.0] }),
      // looked at from under the raised lid, so never from steeply above
      orrery: mkView('orrery', [0, 0.39, 0], null, 1.13, 0.14, { polRange: [1.06, 1.46], zoomRange: [0.62, 1.3] }),
    };
    buildPuzzles(this);
    this.pickRoots = [this.casket.root, this.letter];
    this.wireEvents();
    progress('Polishing…');
    await tick();
    for (const id of Object.keys(ITEMS)) this.thumbs[id] = this.makeThumb(id);
    this.stage.resize();
    this.stage.renderer.compile(this.stage.scene, this.stage.camera);

    this.input = new Input(this.canvas, {
      blocked: () => this.block > 0 || !this.started,
      pick: (x, y) => this.pick(x, y),
      makeCtx: (x, y) => this.makeCtx(x, y),
      orbit: (dx, dy) => this.orbit(dx, dy),
      zoom: (f) => this.zoom(f),
      tap: (x, y) => this.tap(x, y),
      hover: (x, y) => this.hover(x, y),
      pointerType: (type, x, y) => { this.pointer.type = type; this.pointer.x = x; this.pointer.y = y; this.pointer.seen = true; },
    });
    ui.init(this);
    window.addEventListener('resize', () => this.stage.resize());

    this.rig.setView(this.views.overview, { instant: true, az: 1.15, pol: 1.0 });
    this.rig.dist *= 1.25;
    this.stage.post.uFade.value = 0.3;
    this.last = performance.now();
    requestAnimationFrame((t) => this.frame(t));
  }

  begin() {
    sound.init();
    sound.resume();
    this.started = true;
    ui.hud(true);
    this.rig.setView(this.views.overview, { dur: 4.5, az: 0.5, pol: 1.12 });
    const f0 = this.stage.post.uFade.value;
    tween(3, (k) => { this.stage.post.uFade.value = f0 + (1 - f0) * k; }, ease.inOut);
    setTimeout(() => { if (!this.flags.read && !this.flags.dusk) this.caption('A letter lies on the table beside the casket.', 6); }, 4800);
  }

  // ------------------------------------------------------------- events ---
  wireEvents() {
    const E = this.events;
    const glow = E.lift;
    E.mazeSolved = () => this.cinematic(async () => {
      this.caption('The ball drops — and rolls on, somewhere inside the walls.', 4);
      this.goto('back', { dur: 2.0 });
      await wait(2.2);
      await E.openBack();
      await wait(1.3);
      this.solved('It struck something. On the far side, two doors spring apart.');
    });
    E.liftStart = () => this.caption('Something heavy begins to climb.', 4);
    E.lift = (p) => {
      glow(p);
      const e = smooth(p);
      this.views.top.target.y = 0.37 + DIM.LIFT * e;
      this.views.overview.target.y = 0.175 + 0.1 * e;
      this.views.overview.radius = 0.46 + 0.08 * e;
      this.views.back.target.y = 0.218 + 0.05 * e;
      this.views.back.radius = 0.21 + 0.06 * e;
    };
    E.liftDone = () => this.cinematic(async () => {
      await wait(0.6);
      this.goto('overview', { dur: 3, pol: 1.22 });
      await wait(3.1);
      E.orreryLive();
      this.solved('The casket stands open like a lantern. Three small worlds wait inside.');
    });
    E.finaleStart = () => {
      this.toggleLens(false);
      this.block++;
      this.goto('orrery', { dur: 3.5, pol: 1.15 });
      tween(6, (k) => { this.stage.dust.material.uniforms.uSwirl.value = k * 1.2; }, ease.inOut);
      setTimeout(() => { this.block--; }, 5200);
    };
    E.takeStar = async () => {
      if (this.flags.ended) return;
      this.flags.ended = true;
      this.block++;
      sound.pickup();
      sound.chime(5);
      E.starTaken();
      const u = this.stage.post.uFade;
      tween(1.2, (k) => { this.stage.bloom.strength = 0.3 + k * 1.6; }, ease.in);
      await wait(1.3);
      await tween(2.4, (k) => { u.value = 1 - k; }, ease.inOut);
      ui.showEnd();
    };
  }

  async cinematic(fn) {
    this.block++;
    this.input.dropActive();
    try { await fn(); } finally { this.block--; }
  }

  solved(text) {
    sound.chime(this.chimes++);
    if (text) this.caption(text, 6);
    this.hintTier = 0;
    this.idle = 0;
    ui.pulseHint(false);
    ui.hideHint();
  }

  caption(text, dur) {
    ui.caption(text, dur);
  }

  // ---------------------------------------------------------- inventory ---
  has(id) { return this.inventory.includes(id); }

  addItem(id) {
    if (this.has(id)) return;
    this.inventory.push(id);
    ui.addItem(id, ITEMS[id].name, this.thumbs[id], { tool: !!ITEMS[id].tool });
    this.idle = 0;
  }

  consume(id) {
    this.inventory = this.inventory.filter((i) => i !== id);
    ui.removeItem(id);
    this.idle = 0;
  }

  async take(id, obj) {
    if (obj.userData.taken) return;
    obj.userData.taken = true;
    obj.userData.tap = null;
    sound.pickup();
    const p0 = obj.position.clone(), s0 = obj.scale.clone();
    await tween(0.45, (k) => {
      obj.position.y = p0.y + 0.035 * k;
      obj.scale.copy(s0).multiplyScalar(1 - k * k);
      obj.rotation.y += 0.06;
    }, ease.in);
    obj.removeFromParent();
    this.flags[id + 'Taken'] = true;
    this.addItem(id);
    this.hintTier = 0;
    if (TAKE_LINES[id]) this.caption(TAKE_LINES[id], 5.5);
  }

  makeThumb(id) {
    const def = ITEMS[id];
    if (!this.thumbScene) {
      this.thumbScene = new THREE.Scene();
      this.thumbScene.environment = this.stage.scene.environment;
      this.thumbScene.environmentIntensity = 1.1;
      const k = new THREE.DirectionalLight(0xffe2b8, 3.2);
      k.position.set(0.6, 1, 1);
      this.thumbScene.add(k, new THREE.AmbientLight(0x554433, 0.8));
      this.thumbCam = new THREE.PerspectiveCamera(30, 1, 0.01, 5);
      this.thumbCam.position.set(0, 0, 0.32);
    }
    const holder = this.holderFor(def, def.make().group, 0.118);
    this.thumbScene.add(holder);
    const r = this.stage.renderer;
    r.setPixelRatio(1);
    r.setSize(320, 320, false);
    r.setRenderTarget(null);
    r.setClearColor(0x000000, 1);
    r.render(this.thumbScene, this.thumbCam);
    const url = r.domElement.toDataURL('image/png');
    this.thumbScene.remove(holder);
    return url;
  }

  holderFor(def, group, span) {
    const holder = new THREE.Group();
    const c = def.centre || [0, 0, 0];
    group.position.set(-c[0], -c[1], -c[2]);
    const tilt = new THREE.Group();
    tilt.add(group);
    tilt.rotation.set(def.pose[0] - 0.9, def.pose[1], def.pose[2]);
    holder.add(tilt);
    holder.scale.setScalar(span / def.size);
    return holder;
  }

  slotTapped(id) {
    if (!this.started || this.block > 0) return;
    if (ITEMS[id].tool) return this.toggleLens();
    this.openInspect(id);
  }

  dragHover() {}

  /** An item dragged from the inventory was released over the scene. */
  dropItem(id, clientX, clientY) {
    if (this.block > 0 || this.inspecting) return;
    const rect = this.canvas.getBoundingClientRect();
    const x = clientX - rect.left, y = clientY - rect.top;
    this.setRay(x, y);
    const hits = this.raycaster.intersectObjects(this.pickRoots, true);
    if (!hits.length) return;
    const from = this.raycaster.ray.at(0.3, new THREE.Vector3());
    let msg = null;
    for (const h of hits) {
      if (h.distance > hits[0].distance + 0.05) break;
      const s = this.resolve(h.object).socket;
      if (!s) continue;
      const res = s.accepts(id);
      if (res === true || res === 'wrong') {
        this.cinematic(() => s.use(id, from));
        return;
      }
      if (typeof res === 'string') msg = msg || res;
    }
    this.caption(msg || 'That does nothing here.', 3.5);
  }

  // --------------------------------------------------------------- lens ---
  toggleLens(force) {
    if (!this.has('lens')) return;
    const on = force ?? !this.lensOn;
    if (on === this.lensOn) return;
    this.lensOn = on;
    ui.setActive('lens', on);
    sound.whoosh(0.35);
    if (on && this.pointer.type !== 'mouse') {
      this.lensPos.x = this.stage.width / 2;
      this.lensPos.y = this.stage.height * 0.42;
    } else if (on) {
      this.lensPos.x = this.pointer.seen ? this.pointer.x : this.stage.width / 2;
      this.lensPos.y = this.pointer.seen ? this.pointer.y : this.stage.height / 2;
    }
    if (on && !this.flags.lensUsed) {
      this.flags.lensUsed = true;
      this.caption(this.pointer.type === 'mouse' ? 'The glass follows your hand. Look at old things through it.' : 'Touch where you want to look. The glass hovers just above your finger.', 6);
    }
  }

  updateLens(dt) {
    const s = this.stage;
    const R = Math.min(s.width, s.height) * 0.215;
    const goal = this.lensOn && !this.inspecting ? R : 0;
    this.lensR += (goal - this.lensR) * (1 - Math.exp(-dt * 9));
    if (this.lensR < 0.5) this.lensR = 0;
    if (this.lensOn && this.pointer.seen) {
      let tx = this.pointer.x, ty = this.pointer.y;
      if (this.pointer.type !== 'mouse') ty -= R * 1.15;
      const a = 1 - Math.exp(-dt * 16);
      this.lensPos.x += (clamp(tx, 0, s.width) - this.lensPos.x) * a;
      this.lensPos.y += (clamp(ty, R * 0.4, s.height) - this.lensPos.y) * a;
    }
    s.lens.x = this.lensPos.x;
    s.lens.y = this.lensPos.y;
    s.lens.r = this.lensR;
  }

  // ------------------------------------------------------------ inspect ---
  openInspect(id) {
    if (this.inspecting) return;
    const def = ITEMS[id];
    let built;
    if (id === 'medallion') {
      built = buildMedallion('closed');
      const mech = new Mech({
        x: 0, min: 0, max: Math.PI / 2, damping: 9, friction: 2.2, restitution: 0, bounceMin: 0.4,
        detent: { pitch: Math.PI / 12, strength: 5 },
        onChange: (x) => { built.top.rotation.z = -x; },
        onDetent: () => sound.tick(0.7),
        onReach: (which) => { if (which === 'max') this.revealKey(built, mech); },
      });
      built.top.userData.interact = rotaryInteract(built.top, mech, new THREE.Vector3(0, 0, 1), { sign: -1 });
      built.mech = mech;
    } else built = def.make();
    const holder = this.holderFor(def, built.group, 0.085);
    const s = this.stage;
    s.inspectScene.add(holder);
    s.inspectPass.enabled = true;
    tween(0.5, (k) => { s.veil.material.opacity = 0.88 * k; holder.scale.setScalar((0.085 / def.size) * (0.6 + 0.4 * k)); }, ease.out);
    this.inspecting = { id, holder, built, vx: 0, vy: 0.4 };
    sound.whoosh(0.3);
    ui.showInspect(def.name, def.desc);
  }

  async revealKey(built, mech) {
    if (this.flags.key) return;
    this.flags.key = true;
    mech.locked = true;
    built.top.userData.interact.enabled = false;
    sound.latch(1);
    await wait(0.25);
    sound.whoosh(0.4);
    await tween(0.9, (k) => { built.arm.rotation.z = k * Math.PI; }, ease.outBack);
    sound.click(1, 0.7);
    this.consume('medallion');
    this.addItem('key');
    if (this.inspecting) this.inspecting.id = 'key';
    ui.setInspectText(ITEMS.key.name, ITEMS.key.desc);
    this.solved('');
  }

  closeInspect() {
    const ins = this.inspecting;
    if (!ins || ins.closing) return;
    ins.closing = true;
    const s = this.stage;
    ui.hideInspect();
    tween(0.35, (k) => { s.veil.material.opacity = 0.88 * (1 - k); ins.holder.scale.multiplyScalar(1 - 0.12 * k); }, ease.in).then(() => {
      s.inspectScene.remove(ins.holder);
      if (ins.built.mech) ins.built.mech.dispose();
      s.inspectPass.enabled = false;
      this.inspecting = null;
    });
  }

  // ------------------------------------------------------------- letter ---
  readLetter() {
    if (this.lensOn) return; // reading through the glass happens in the scene
    this.flags.read = true;
    sound.paper();
    ui.showNote();
    this.block++;
    this.noteOpen = true;
  }

  closeNote() {
    if (!this.noteOpen) return;
    this.noteOpen = false;
    sound.paper();
    ui.hideNote();
    this.block--;
  }

  // -------------------------------------------------------------- hints ---
  hintLines() {
    const f = this.flags;
    if (!f.dusk) return ['dusk', ['The letter on the table is worth reading first.', 'The great star on the front face turns, and its red jewel is a pointer.', 'Turn the star until the jewel rests on the right-hand station of the ring: a half-sunk sun with one star above it.']];
    if (!f.medallionTaken) return ['med', ['Something let go beneath the star. Look lower.', 'The drawer under the front face is loose. Draw it out and take what lies inside.']];
    if (!f.key) return ['key', ['The medallion deserves a closer look. Tap it in your inventory.', 'Its upper leaf turns against the lower. Drag it a quarter turn, clockwise.']];
    if (!f.door) return ['door', ['A key wants a lock. Try another face of the casket.', 'On the right-hand face a small brass tear hangs over the keyhole. Swing it all the way aside.', 'Drag the key from your inventory onto the keyhole, then turn it by hand.']];
    if (!f.lensTaken) return ['lens', ['The little cupboard stands open. Take what it holds.']];
    if (!f.dials) return ['dials', ['The letter promised more, "for the glass alone". Raise the glass and read it again.', 'Three signs glow under the postscript: a comet, a moon, a ringed world. The left face has three dials.', 'Set the dials left to right — comet, crescent moon, ringed planet — each under its pointer.']];
    if (!f.crankTaken || !f.gear24Taken) return ['d2', ['A drawer on the left face has come loose. Empty it.']];
    if (!f.gear12Taken) return ['g12', ['There was a small wheel hanging in the cupboard on the right face.']];
    if (!f.maze) return ['maze', ['The lid holds a steel ball in a ring maze. Drag across the glass to tilt the tray.', 'Each ring has one gap. Walk the ball inward, ring by ring, to the hole at the centre.']];
    if (!f.train) return ['train', ['Doors have opened on the back face. Two wheels are missing from the train.', 'Drag each wheel from your inventory onto a bare spindle. The small wheel sits to the left; the great wheel to the right.']];
    if (!f.crankOn) return ['crank', ['The first wheel of the train ends in a square boss. The crank fits it.']];
    if (!f.open) return ['wind', ['Wind the crank: drag it round and round, clockwise.']];
    if (!f.orrery) return ['orrery', ['Three worlds on three arms. Each can be pushed around the sun.', 'The glass shows where each world stood that winter. Look at the orrery through it: three ghosts hang in the air.', 'Push each world round until it stands inside its own ghost — the red world in the star, the ringed world in the ringed sign, the pale world in the crescent.']];
    return ['end', ['Take it.']];
  }

  showHint() {
    if (!this.started) return;
    const [key, lines] = this.hintLines();
    if (key !== this.hintKey) { this.hintKey = key; this.hintTier = 0; }
    const i = Math.min(this.hintTier, lines.length - 1);
    ui.showHint(lines[i], i < lines.length - 1);
    this.hintTier++;
    this.idle = 0;
  }

  // -------------------------------------------------------------- input ---
  setRay(x, y, cam = this.stage.camera) {
    this.ndc.set((x / this.stage.width) * 2 - 1, -(y / this.stage.height) * 2 + 1);
    this.raycaster.setFromCamera(this.ndc, cam);
  }

  makeCtx(x, y) {
    const cam = this.inspecting ? this.stage.inspectCam : this.stage.camera;
    this.setRay(x, y, cam);
    return { ray: this.raycaster.ray.clone(), camera: cam, width: this.stage.width, height: this.stage.height };
  }

  resolve(obj) {
    const out = { interact: null, tap: null, socket: null, focus: null };
    for (let o = obj; o; o = o.parent) {
      const u = o.userData;
      if (!out.interact && u.interact && u.interact.enabled !== false) out.interact = u.interact;
      if (!out.tap && u.tap) out.tap = u.tap;
      if (!out.socket && u.socket) out.socket = u.socket;
      if (!out.focus && u.focus) out.focus = u.focus;
    }
    return out;
  }

  firstHit(x, y) {
    if (this.inspecting) {
      this.setRay(x, y, this.stage.inspectCam);
      return this.raycaster.intersectObject(this.inspecting.holder, true)[0] || null;
    }
    this.setRay(x, y);
    const hits = this.raycaster.intersectObjects(this.pickRoots, true);
    // sockets are invisible helpers: they must not block mechanisms behind them
    for (const h of hits) if (!h.object.userData.socket) return h;
    return null;
  }

  pick(x, y) {
    const h = this.firstHit(x, y);
    if (!h) return null;
    const r = this.resolve(h.object);
    return { interact: r.interact, point: h.point, object: h.object };
  }

  orbit(dx, dy) {
    const ins = this.inspecting;
    if (ins) {
      ins.vy = dx * 0.5;
      ins.vx = dy * 0.5;
      this.spinInspect(dx * 0.0085, dy * 0.0085);
      return;
    }
    this.rig.orbit(dx, dy);
  }

  spinInspect(ay, ax) {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(ax, ay, 0, 'XYZ'));
    this.inspecting.holder.quaternion.premultiply(q);
  }

  zoom(f) {
    if (this.inspecting) return;
    if (this.rig.zoomBy(f) && this.rig.view.name !== 'overview') this.back();
  }

  goto(name, opts) {
    const v = this.views[name];
    if (!v) return;
    this.rig.setView(v, opts);
    ui.showBack(name !== 'overview');
  }

  /** A drawer has come open: tip the camera up so its contents can be seen. */
  lookInto(faceName) {
    if (this.rig.view && this.rig.view.name === faceName && !this.rig.busy) this.rig.g.pol = Math.min(this.rig.g.pol, 0.82);
  }

  back() {
    if (!this.started) return;
    if (this.noteOpen) return this.closeNote();
    if (this.inspecting) return this.closeInspect();
    if (this.block > 0) return;
    if (this.rig.view.name !== 'overview') this.goto('overview');
  }

  tap(x, y) {
    this.idle = 0;
    ui.hideHint();
    if (this.inspecting) {
      const h = this.firstHit(x, y);
      if (!h) this.closeInspect();
      return;
    }
    this.setRay(x, y);
    const hits = this.raycaster.intersectObjects(this.pickRoots, true);
    if (!hits.length) return;
    const r = this.resolve(hits[0].object);
    if (r.focus && r.focus !== this.rig.view.name) {
      if (r.focus === 'orrery' && !this.flags.open) return;
      this.goto(r.focus);
      return;
    }
    if (r.tap) return r.tap();
    if (r.socket && r.socket.hint) this.caption(r.socket.hint + ' Something from your inventory may belong here.', 4);
  }

  hover(x, y) {
    if (!this.started || this.block > 0) return;
    this._hoverT = (this._hoverT || 0) + 1;
    if (this._hoverT % 3) return;
    const h = this.firstHit(x, y);
    let cur = '';
    if (h) {
      const r = this.resolve(h.object);
      if (r.interact) cur = 'grab';
      else if (r.tap || (r.focus && r.focus !== this.rig.view.name)) cur = 'pointer';
    }
    this.canvas.style.cursor = cur;
  }

  // -------------------------------------------------------------- frame ---
  frame(now) {
    requestAnimationFrame((t) => this.frame(t));
    const raw = (now - this.last) / 1000;
    this.last = now;
    const dt = clamp(raw, 0, 0.05);
    this.time += dt;
    updateTweens(dt);
    stepMechs(dt, (h) => { for (const fn of this.stepFns) fn(h); });
    for (const fn of this.frameFns) fn(dt);

    let sv = 0;
    for (const m of this.sliders) sv = Math.max(sv, Math.abs(m.v));
    sound.loop('slide', clamp(sv * 3.2, 0, 0.5));

    if (!this.started) this.rig.g.az += dt * 0.05;
    this.rig.update(dt);
    this.updateLens(dt);

    const ins = this.inspecting;
    if (ins && !this.input.pointers.size) {
      this.spinInspect(ins.vy * dt * 0.6, ins.vx * dt * 0.6);
      const d = Math.exp(-dt * 2.2);
      ins.vx *= d;
      ins.vy = ins.vy * d + 0.25 * (1 - d);
    }

    if (this.started && this.block === 0 && !ins) {
      this.idle += dt;
      if (this.idle > 80) { ui.pulseHint(true); this.idle = -1e9; }
    }

    // the eye adapts as it leans in to brighter or darker parts of the table
    const r = this.stage.renderer;
    r.toneMappingExposure += (this.rig.view.exposure - r.toneMappingExposure) * (1 - Math.exp(-dt * 2.2));

    this.stage.render(dt);
    this.adapt(raw);
  }

  /**
   * Give up supersampling, a step at a time, only if the device really cannot keep up:
   * under about 24 frames a second for three windows running. It never goes below the
   * preset's floor (one drawn pixel per screen pixel on a desktop).
   */
  adapt(raw) {
    if (!this.started || this.quality.fixed || raw > 0.25) return; // a long gap is a hidden tab, not a slow one
    const f = this.fps;
    f.t += raw;
    f.n++;
    if (f.t < 2.5) return;
    const avg = f.t / f.n;
    f.t = 0;
    f.n = 0;
    if (avg > 1 / 24) f.slow++;
    else f.slow = Math.max(0, f.slow - 1);
    if (f.slow >= 3) {
      f.slow = 0;
      const before = this.stage.pixelRatio;
      this.quality.scale = (this.quality.scale || 1) * 0.86;
      this.stage.resize();
      if (this.stage.pixelRatio >= before - 1e-3) this.quality.fixed = true; // already at the floor
    }
  }
}

