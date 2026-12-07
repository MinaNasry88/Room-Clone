// The casket's carcass: plinth, walls, corner posts, deck, well and the rising lid.
// The puzzles (puzzles.js) mount their mechanisms onto the face groups built here.

import * as THREE from 'three';
import { M, engraved } from './materials.js';
import { FONT_ENGRAVE, glyph } from './textures.js';
import { bake, circleHole, frameGeo, lathe, mesh, planarUV, plate, rbox, rectHole, rivet, screw, squareLathe } from './geo.js';
import { TAU, rng, smooth, clamp, lerp } from './util.js';

export const DIM = {
  W: 0.19, // half width of the body
  Y0: 0.07, // bottom of the body
  YB: 0.134, // top of the drawer band
  Y1: 0.33, // top of the body
  WALL: 0.012,
  LIFT: 0.215, // how far the lid rises
  WELL: 0.125, // radius of the orrery well
};

export const FACES = ['front', 'right', 'back', 'left'];

const HOLES = {
  front: [[-0.112, 0.079, 0.112, 0.125]],
  right: [[-0.1, 0.15, 0.1, 0.31]],
  back: [[-0.145, 0.14, 0.145, 0.32]],
  left: [[-0.112, 0.079, 0.112, 0.125]],
};

function wallGeo(name, i) {
  const { W, Y0, Y1, WALL } = DIM;
  const s = new THREE.Shape();
  s.moveTo(-W, Y0); s.lineTo(W, Y0); s.lineTo(W, Y1); s.lineTo(-W, Y1); s.closePath();
  for (const h of HOLES[name]) s.holes.push(rectHole(...h));
  const g = new THREE.ExtrudeGeometry(s, { depth: WALL, bevelEnabled: false });
  g.translate(0, 0, W - WALL);
  planarUV(g, 2.3, 2.3, 0.13 + i * 0.27, 0.1 + i * 0.19);
  return g;
}

/** A running frieze of waves and stars for the brass strips. */
function drawFrieze(x, w, h) {
  x.lineWidth = 3;
  x.strokeRect(8, 8, w - 16, h - 16);
  x.lineWidth = 1.5;
  x.strokeRect(15, 15, w - 30, h - 30);
  const n = 9;
  for (let i = 0; i < n; i++) {
    const cx = ((i + 0.5) / n) * w;
    if (i % 2 === 0) glyph(x, 'star', cx, h / 2, h * 0.2);
    else {
      x.lineWidth = 2.5;
      x.beginPath();
      for (let k = 0; k <= 20; k++) {
        const px = cx - w / n * 0.42 + (k / 20) * (w / n) * 0.84;
        const py = h / 2 + Math.sin((k / 20) * TAU) * h * 0.14;
        x[k ? 'lineTo' : 'moveTo'](px, py);
      }
      x.stroke();
    }
  }
}

function drawNameplate(x, w, h) {
  x.lineWidth = 3;
  x.strokeRect(7, 7, w - 14, h - 14);
  x.font = `600 ${Math.round(h * 0.46)}px ${FONT_ENGRAVE}`;
  x.textBaseline = 'middle';
  const t = 'V E S P E R';
  x.fillText(t, (w - x.measureText(t).width) / 2, h / 2 + 2);
  glyph(x, 'star', 34, h / 2, 12);
  glyph(x, 'star', w - 34, h / 2, 12);
}

function drawCornerFan(x, w, h) {
  x.lineWidth = 3;
  x.strokeRect(6, 6, w - 12, h - 12);
  x.lineWidth = 2;
  for (let i = 0; i <= 8; i++) {
    const a = (i / 8) * (Math.PI / 2);
    x.beginPath();
    x.moveTo(14, h - 14);
    x.lineTo(14 + Math.cos(a) * (w - 34), h - 14 - Math.sin(a) * (h - 34));
    x.stroke();
  }
  for (const r of [0.35, 0.62, 0.86]) {
    x.beginPath();
    x.arc(14, h - 14, (w - 30) * r, -Math.PI / 2, 0);
    x.stroke();
  }
  glyph(x, 'star', w - 40, 40, 16);
}

export function buildCasket() {
  const { W, Y0, YB, Y1 } = DIM;
  const root = new THREE.Group();
  const body = new THREE.Group();
  root.add(body);
  const r = rng(42);

  // ---- plinth and feet
  const plinth = squareLathe([[0, 0.03], [0.214, 0.03], [0.222, 0.034], [0.223, 0.044], [0.217, 0.048], [0.211, 0.055], [0.201, 0.063], [0.196, 0.07], [0, 0.07]]);
  body.add(mesh(plinth, M.ebony));
  const bead = squareLathe([[0.197, 0.0685], [0.2, 0.07], [0.2, 0.0725], [0.197, 0.074]]);
  body.add(mesh(bead, M.brass));
  const foot = lathe([[0, 0], [0.019, 0], [0.027, 0.005], [0.03, 0.013], [0.026, 0.021], [0.019, 0.025], [0.021, 0.031], [0, 0.031]], 28);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) body.add(mesh(foot, M.brass, sx * 0.186, 0, sz * 0.186));

  // ---- corner posts with brass caps
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const px = sx * (W - 0.009), pz = sz * (W - 0.009);
    body.add(mesh(rbox(0.03, Y1 - Y0, 0.03, 0.0035), M.ebony, px, (Y0 + Y1) / 2, pz));
    for (const y of [Y0 + 0.014, Y1 - 0.014]) {
      body.add(mesh(rbox(0.0335, 0.026, 0.0335, 0.0015), M.brass, px, y, pz));
      const a = rivet(0.0026, M.brassBright); a.position.set(px, y, pz + sz * 0.0168); if (sz < 0) a.rotation.y = Math.PI; body.add(a);
      const b = rivet(0.0026, M.brassBright); b.position.set(px + sx * 0.0168, y, pz); b.rotation.y = (sx * Math.PI) / 2; body.add(b);
    }
    // a slim brass fillet up the arris
    body.add(mesh(rbox(0.0034, Y1 - Y0 - 0.052, 0.0034, 0.0012), M.brassDark, px + sx * 0.0142, (Y0 + Y1) / 2, pz + sz * 0.0142));
  }

  // ---- deck: the plate under the lid, with the orrery well sunk through it
  const ds = new THREE.Shape();
  ds.moveTo(-W, -W); ds.lineTo(W, -W); ds.lineTo(W, W); ds.lineTo(-W, W); ds.closePath();
  ds.holes.push(circleHole(0, 0, DIM.WELL));
  const dg = new THREE.ExtrudeGeometry(ds, { depth: 0.004, bevelEnabled: false, curveSegments: 48 });
  planarUV(dg, 1 / 0.38, 1 / 0.38 * 1.5);
  dg.rotateX(-Math.PI / 2);
  body.add(mesh(dg, M.perlage, 0, Y1 - 0.004, 0));
  body.add(mesh(lathe([[DIM.WELL - 0.001, -0.004], [DIM.WELL - 0.001, 0.0012], [DIM.WELL + 0.002, 0.0022], [DIM.WELL + 0.009, 0.0022], [DIM.WELL + 0.011, 0.0008], [DIM.WELL + 0.011, 0]], 96), M.brass, 0, Y1, 0));
  const wellMat = M.velvetBlue.clone();
  wellMat.side = THREE.BackSide;
  const well = new THREE.Mesh(new THREE.CylinderGeometry(DIM.WELL, DIM.WELL, 0.126, 64, 1, true), wellMat);
  well.position.y = Y1 - 0.063;
  well.receiveShadow = true;
  body.add(well);
  const wf = new THREE.CircleGeometry(DIM.WELL, 64);
  wf.rotateX(-Math.PI / 2);
  body.add(mesh(wf, M.velvetBlue, 0, Y1 - 0.126, 0));
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    body.add(mesh(lathe([[0.0062, 0], [0.0062, 0.004], [0.009, 0.004], [0.0115, 0.0025], [0.0115, 0]], 20), M.brassBright, sx * 0.158, Y1, sz * 0.158));
    for (let k = 0; k < 2; k++) {
      const s = screw(0.0022, M.blued, M.ink, r() * 3);
      s.rotation.x = -Math.PI / 2;
      s.position.set(sx * (0.158 - (k ? 0.03 : 0)), Y1, sz * (0.158 - (k ? 0 : 0.03)));
      body.add(s);
    }
  }
  bake(body);

  // ---- the four faces. Local frame: x right, y up, z out of the face.
  const faces = {};
  FACES.forEach((name, i) => {
    const g = new THREE.Group();
    g.rotation.y = (i * Math.PI) / 2;
    g.userData.focus = name;
    root.add(g);
    faces[name] = g;
    g.add(mesh(wallGeo(name, i), M.walnut));
    // rails: a brass bead above the drawer band and under the cornice
    g.add(mesh(rbox(0.338, 0.0032, 0.0034, 0.0014), M.brass, 0, YB, W + 0.001));
    g.add(mesh(rbox(0.338, 0.0026, 0.003, 0.0012), M.brassDark, 0, Y1 - 0.0045, W + 0.0008));
  });

  // plain faces get a frieze in the drawer band
  const friezeMat = engraved(1024, 128, drawFrieze);
  for (const name of ['right', 'back']) {
    const fg = plate(new THREE.Shape([new THREE.Vector2(-0.13, -0.016), new THREE.Vector2(0.13, -0.016), new THREE.Vector2(0.13, 0.016), new THREE.Vector2(-0.13, 0.016)]), 0.0022, 0.0005);
    planarUV(fg, 1 / 0.26, 1 / 0.032);
    faces[name].add(mesh(fg, friezeMat, 0, (Y0 + YB) / 2 + 0.002, W));
    for (const sx of [-1, 1]) {
      const s = screw(0.0022, M.brassBright, M.ink, r() * 3);
      s.position.set(sx * 0.122, (Y0 + YB) / 2 + 0.002, W + 0.0022);
      faces[name].add(s);
    }
  }

  // ---- the lid: cornice, top plate, painted underside, four lead screws
  const lid = new THREE.Group();
  lid.userData.dynamic = true;
  lid.userData.focus = 'top';
  lid.position.y = Y1;
  root.add(lid);
  const cornice = squareLathe([[0.186, 0], [0.203, 0.0015], [0.211, 0.007], [0.2135, 0.015], [0.2095, 0.0205], [0.2035, 0.0235], [0.2005, 0.029], [0.197, 0.034], [0.19, 0.0362]]);
  lid.add(mesh(cornice, M.ebony));
  lid.add(mesh(squareLathe([[0.203, 0.0228], [0.2062, 0.0236], [0.2062, 0.0262], [0.203, 0.027]]), M.brass));
  const ts = new THREE.Shape();
  ts.moveTo(-0.1915, -0.1915); ts.lineTo(0.1915, -0.1915); ts.lineTo(0.1915, 0.1915); ts.lineTo(-0.1915, 0.1915); ts.closePath();
  ts.holes.push(circleHole(0, 0, 0.1185));
  const tg = new THREE.ExtrudeGeometry(ts, { depth: 0.0042, bevelEnabled: false, curveSegments: 48 });
  planarUV(tg, 2.3, 2.3, 0.4, 0.7);
  tg.rotateX(-Math.PI / 2);
  lid.add(mesh(tg, M.walnut, 0, 0.032, 0));
  // inlay stringing and corner plates on top
  const str = frameGeo(0.345, 0.345, 0.0018, 0.0006, 0.0002);
  str.rotateX(-Math.PI / 2);
  lid.add(mesh(str, M.brassBright, 0, 0.0362, 0));
  const fanMat = engraved(256, 256, drawCornerFan);
  for (let k = 0; k < 4; k++) {
    const fan = plate(new THREE.Shape([new THREE.Vector2(-0.024, -0.024), new THREE.Vector2(0.024, -0.024), new THREE.Vector2(0.024, 0.024), new THREE.Vector2(-0.024, 0.024)]), 0.0016, 0.0004);
    planarUV(fan, 1 / 0.048);
    fan.rotateX(-Math.PI / 2);
    const holder = new THREE.Group();
    holder.rotation.y = (k * Math.PI) / 2;
    const fm = mesh(fan, fanMat, -0.142, 0.0362, 0.142);
    holder.add(fm);
    const fin = mesh(lathe([[0, 0], [0.006, 0], [0.0075, 0.002], [0.0045, 0.004], [0.0055, 0.008], [0.003, 0.011], [0, 0.0118]], 20), M.brassBright, -0.158, 0.0378, 0.158);
    holder.add(fin);
    lid.add(holder);
  }
  // the cup that holds the maze tray
  const cupMat = M.ink.clone();
  cupMat.side = THREE.DoubleSide;
  lid.add(mesh(lathe([[0, 0.003], [0.118, 0.003], [0.118, 0.034]], 64), cupMat));
  // the painted sky on the underside
  const under = new THREE.PlaneGeometry(0.372, 0.372);
  under.rotateX(Math.PI / 2);
  const um = mesh(under, M.sky, 0, 0.0006, 0);
  um.castShadow = false;
  lid.add(um);
  bake(lid);

  const screws = [];
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const sg = new THREE.CylinderGeometry(0.0054, 0.0054, DIM.LIFT + 0.03, 14, 1);
    const s = mesh(sg, M.thread, sx * 0.158, -(DIM.LIFT + 0.03) / 2 + 0.002, sz * 0.158);
    s.userData.dynamic = true;
    lid.add(s);
    screws.push(s);
  }

  // where the orrery will stand
  const orreryMount = new THREE.Group();
  orreryMount.userData.dynamic = true;
  orreryMount.userData.focus = 'orrery';
  root.add(orreryMount);

  const casket = {
    root, body, faces, lid, screws, orreryMount,
    lift: 0,
    /** p in 0..1: how far the casket has been wound open. */
    setLift(p) {
      this.lift = p;
      const e = smooth(clamp(p, 0, 1));
      lid.position.y = Y1 + DIM.LIFT * e;
      for (const [i, s] of screws.entries()) s.rotation.y = (i % 2 ? -1 : 1) * p * 26;
      orreryMount.position.y = lerp(Y1 - 0.118, Y1 + 0.003, smooth(clamp((p - 0.12) / 0.88, 0, 1)));
    },
  };
  casket.setLift(0);
  return casket;
}

export { drawNameplate };
