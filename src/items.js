// Things the player can carry: their models, names and descriptions.

import * as THREE from 'three';
import { M, engraved } from './materials.js';
import { FONT_ENGRAVE, glyph } from './textures.js';
import { gearGeo, lathe, latheZ, mesh, planarUV, plate, rbox, rivet } from './geo.js';
import { TAU } from './util.js';

let mats = null;
function itemMats() {
  if (mats) return mats;
  mats = {};
  mats.circ = engraved(512, 512, (x, w) => {
    x.lineWidth = 2;
    for (const r of [0.2, 0.47]) { x.beginPath(); x.arc(w / 2, w / 2, w * r, 0, TAU); x.stroke(); }
  }, { base: 'circ', bump: 0.9 });
  mats.circBronze = mats.circ.clone();
  mats.circBronze.color.set(0xe2a67c);
  mats.circPale = mats.circ.clone();
  mats.circPale.color.set(0xfff2d2);
  mats.medBack = engraved(512, 512, (x, w) => {
    const c = w / 2;
    x.lineWidth = 4;
    x.beginPath(); x.arc(c, c, w * 0.44, 0, TAU); x.stroke();
    x.lineWidth = 2;
    x.beginPath(); x.arc(c, c, w * 0.41, 0, TAU); x.stroke();
    glyph(x, 'star', c, c - 86, 46);
    x.font = `600 84px ${FONT_ENGRAVE}`;
    const t = 'O · M';
    x.fillText(t, c - x.measureText(t).width / 2, c + 70);
    x.font = `400 34px ${FONT_ENGRAVE}`;
    const t2 = 'FECIT';
    x.fillText(t2, c - x.measureText(t2).width / 2, c + 126);
  }, { base: 'circ' });
  mats.medTop = engraved(512, 512, (x, w) => {
    const c = w / 2;
    x.lineWidth = 4;
    x.beginPath(); x.arc(c, c, w * 0.45, 0, TAU); x.stroke();
    x.lineWidth = 2;
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * TAU + Math.PI / 4;
      x.beginPath();
      x.moveTo(c + Math.cos(a) * w * 0.1, c + Math.sin(a) * w * 0.1);
      x.lineTo(c + Math.cos(a) * w * 0.44, c + Math.sin(a) * w * 0.44);
      x.stroke();
      glyph(x, 'star', c + Math.cos(a) * w * 0.3, c + Math.sin(a) * w * 0.3, 18);
    }
    x.beginPath(); x.arc(c, c, w * 0.1, 0, TAU); x.stroke();
  }, { base: 'circ' });
  return mats;
}

/** The medallion that is secretly a key. state: 'closed' | 'key'. */
export function buildMedallion(state = 'closed') {
  const m = itemMats();
  const g = new THREE.Group();
  const backGeo = latheZ([[0, -0.0052], [0.0178, -0.0052], [0.0192, -0.0044], [0.0192, -0.0034], [0.0182, -0.0026], [0, -0.0026]], 56);
  planarUV(backGeo, -0.5 / 0.0192, 0.5 / 0.0192);
  g.add(mesh(backGeo, m.medBack));
  const dark = new THREE.CircleGeometry(0.0172, 40);
  g.add(mesh(dark, M.ink, 0, 0, -0.00255));
  g.add(mesh(new THREE.TorusGeometry(0.0036, 0.0009, 8, 20), M.brass, 0, 0.0222, -0.0038));

  const top = new THREE.Group();
  const s = new THREE.Shape();
  s.absarc(0, 0, 0.0178, 0, TAU, false);
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * TAU;
    const h = new THREE.Path();
    h.absellipse(Math.cos(a) * 0.0108, Math.sin(a) * 0.0108, 0.0048, 0.0026, 0, TAU, true, a);
    s.holes.push(h);
  }
  const tg = plate(s, 0.002, 0.0003, 40);
  planarUV(tg, 0.5 / 0.0178);
  top.add(mesh(tg, m.medTop));
  top.add(mesh(lathe([[0, 0.0022], [0.0014, 0.0022], [0.0019, 0.0016], [0.0019, 0]], 12).rotateX(Math.PI / 2), M.knurl, 0.0105, 0.0105, 0.002));
  g.add(top);
  const pin = rivet(0.003, M.brassBright);
  pin.position.z = 0.002;
  g.add(pin);

  // the folded shank
  const arm = new THREE.Group();
  arm.position.set(0, -0.0152, -0.0013);
  const shank = mesh(new THREE.CylinderGeometry(0.0011, 0.0011, 0.034, 10), M.steel, 0, 0.017, 0);
  arm.add(shank);
  arm.add(mesh(new THREE.CylinderGeometry(0.002, 0.002, 0.0024, 12).rotateX(Math.PI / 2), M.brassBright, 0, 0, 0));
  const bs = new THREE.Shape();
  [[0, 0], [0.0062, 0], [0.0062, 0.003], [0.004, 0.003], [0.004, 0.0052], [0.0062, 0.0052], [0.0062, 0.009], [0, 0.009]].forEach((p, i) => bs[i ? 'lineTo' : 'moveTo'](p[0], p[1]));
  bs.closePath();
  const bit = plate(bs, 0.0013, 0.0002, 4);
  bit.translate(0.0008, 0.0245, -0.00065);
  arm.add(mesh(bit, M.steel));
  g.add(arm);

  if (state === 'key') {
    top.rotation.z = -Math.PI / 2;
    arm.rotation.z = Math.PI;
  }
  return { group: g, top, arm };
}

export function buildLens() {
  const g = new THREE.Group();
  g.add(mesh(latheZ([[0.0186, -0.002], [0.0186, 0.002], [0.0204, 0.003], [0.0232, 0.003], [0.0246, 0.0016], [0.0246, -0.0016], [0.0232, -0.003], [0.0204, -0.003]], 56), M.brass));
  g.add(mesh(new THREE.TorusGeometry(0.0246, 0.0011, 8, 56), M.knurl));
  const glass = new THREE.Mesh(new THREE.CircleGeometry(0.0188, 48), M.glass);
  glass.material = M.glass.clone();
  glass.material.side = THREE.DoubleSide;
  g.add(glass);
  const tint = new THREE.Mesh(new THREE.CircleGeometry(0.0188, 48), new THREE.MeshBasicMaterial({ color: 0x4f9cff, transparent: true, opacity: 0.16, depthWrite: false, side: THREE.DoubleSide }));
  g.add(tint);
  g.add(mesh(lathe([[0, -0.066], [0.0026, -0.066], [0.0044, -0.061], [0.0044, -0.042], [0.0031, -0.038], [0.0037, -0.034], [0.0022, -0.03], [0.003, -0.0246], [0, -0.0246]], 20), M.ebony));
  g.add(mesh(lathe([[0.0031, -0.0395], [0.0048, -0.039], [0.0048, -0.037], [0.0031, -0.0365]], 20), M.brassBright));
  g.add(mesh(lathe([[0, -0.0675], [0.0034, -0.0672], [0.0046, -0.065], [0.0046, -0.0635], [0, -0.0635]], 20), M.brassBright));
  return { group: g };
}

export function buildGear(N, matName) {
  const m = itemMats();
  const g = new THREE.Group();
  const mat = m[matName || (N >= 24 ? 'circBronze' : N <= 12 ? 'circPale' : 'circ')];
  g.add(mesh(gearGeo(N, 0.0035, 0.005, { spokes: N >= 20 ? 6 : N >= 16 ? 5 : 4, bore: 0.0021 }), mat));
  g.add(mesh(latheZ([[0.0021, -0.0036], [0.0058, -0.0036], [0.0064, -0.003], [0.0064, 0.003], [0.0058, 0.0036], [0.0021, 0.0036]], 24), M.brassBright));
  return { group: g };
}

export function buildCrank() {
  const g = new THREE.Group();
  g.add(mesh(latheZ([[0.004, 0], [0.0085, 0], [0.0092, 0.001], [0.0092, 0.007], [0.008, 0.0085], [0.004, 0.0085]], 24), M.brassBright));
  g.add(mesh(new THREE.BoxGeometry(0.0062, 0.0062, 0.0088), M.ink, 0, 0, 0.0042));
  const as = new THREE.Shape();
  as.moveTo(-0.0055, 0);
  as.lineTo(-0.0038, 0.046);
  as.absarc(0, 0.046, 0.0052, Math.PI, 0, true);
  as.lineTo(0.0055, 0);
  as.absarc(0, 0, 0.0075, 0, Math.PI, true);
  const ag = plate(as, 0.003, 0.0006, 16);
  g.add(mesh(ag, M.brass, 0, 0, 0.0055));
  g.add(mesh(latheZ([[0, 0.0085], [0.0025, 0.0085], [0.0034, 0.011], [0.0052, 0.014], [0.006, 0.022], [0.0052, 0.032], [0.0036, 0.0355], [0, 0.036]], 24), M.ebony, 0, 0.046, 0));
  g.add(mesh(latheZ([[0.0024, 0.0085], [0.0042, 0.0085], [0.0042, 0.0105], [0.0024, 0.0105]], 20), M.brassBright, 0, 0.046, 0));
  return { group: g };
}

export const ITEMS = {
  medallion: {
    name: 'Brass medallion',
    desc: 'Two leaves of brass pinned at the heart. The upper one is not quite still.',
    make: () => buildMedallion('closed'),
    size: 0.05,
    pose: [0.5, -0.5, 0],
  },
  key: {
    name: 'Folding key',
    desc: 'It was a key all along, folded between the leaves.',
    make: () => buildMedallion('key'),
    size: 0.08,
    pose: [0.3, -0.5, 0.5],
    centre: [0, -0.016, 0],
  },
  lens: {
    name: 'The Vesper Glass',
    desc: 'Cut from something that is not quite glass. It shows what was written in starlight.',
    make: buildLens,
    size: 0.1,
    pose: [0.25, -0.45, 0.35],
    centre: [0, -0.02, 0],
    tool: true,
  },
  gear12: {
    name: 'Small wheel',
    desc: 'Twelve teeth, cut by hand. The bore is worn to fit one spindle and no other.',
    make: () => buildGear(12),
    size: 0.062,
    pose: [0.6, -0.5, 0],
  },
  gear24: {
    name: 'Great wheel',
    desc: 'Twenty-four teeth in red bronze. Heavy for its size.',
    make: () => buildGear(24),
    size: 0.1,
    pose: [0.6, -0.5, 0],
  },
  crank: {
    name: 'Winding crank',
    desc: 'The square socket is worn bright with use. Someone wound this often.',
    make: buildCrank,
    size: 0.075,
    pose: [0.5, -0.7, 0.3],
    centre: [0, 0.022, 0.012],
  },
};
